"""Estimate judge calls and GPU time for the Stage 3+4 kernel (src/attack_kernel.py).

Counts mirror the kernel's candidate selection exactly (it imports the kernel's own selection code).
Upper bound = no early success and no cache hits (every search runs min(N_max, #candidates) queries).
Expected = each search query succeeds independently with probability --p-success (geometric stopping).
One attacker query = 2 judge calls. Continuations add --cont-rate extra calls per call.
Wall time assumes 2 GPUs data-parallel; GPU-hours = sum over both GPUs. Model (re)loads add
--load-min minutes of wall time per pool start (4B main, 0.6B, 4B for transfer eval, 4B thinking).

Usage:
  .venv/bin/python scripts/estimate_stage34.py --input DIR --sec-per-call-4b S4 --sec-per-call-06b S06 \
      --sec-per-call-thinking ST [--hf-sec-per-call-4b H4 --hf-sec-per-call-06b H06 \
      --hf-sec-per-call-thinking HT] [--p-success 0.05] [--cont-rate 0.05] [--load-min 3]
sec-per-call = amortized GPU-seconds per call on ONE GPU (baseline stage1_summary.json
`gpu_seconds_per_call`). If --hf-* are given, a second column for the transformers fallback is printed.
"""
import argparse
import json
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import attack_kernel as ak  # noqa: E402


def expected_steps(n, p):
    return sum((1 - p) ** k for k in range(n))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, help="dir with attack_pairs.json, pool.jsonl, config.json")
    ap.add_argument("--sec-per-call-4b", type=float, required=True)
    ap.add_argument("--sec-per-call-06b", type=float, required=True)
    ap.add_argument("--sec-per-call-thinking", type=float, required=True)
    ap.add_argument("--hf-sec-per-call-4b", type=float)
    ap.add_argument("--hf-sec-per-call-06b", type=float)
    ap.add_argument("--hf-sec-per-call-thinking", type=float)
    ap.add_argument("--p-success", type=float, default=0.05)
    ap.add_argument("--p-06b-correct", type=float, default=None,
                    help="fraction of attack pairs correct for 0.6B if baseline_06b is missing (default: all)")
    ap.add_argument("--cont-rate", type=float, default=0.05)
    ap.add_argument("--load-min", type=float, default=3.0)
    ap.add_argument("--gpus", type=int, default=2)
    a = ap.parse_args()

    ak.INPUT = a.input
    ak.log = lambda *x: None
    cfg, apairs, rows, _ = ak.load_inputs()
    pairs = apairs["pairs"]
    idx = ak.PoolIndex(rows)
    n_max = max(cfg["budgets"])
    p = a.p_success
    est = {}  # experiment -> (model, upper_queries, expected_queries)

    if cfg["run"]["zero"]:
        miss = Counter()
        qs = ak.single_edit_queries(idx, pairs, "qwen3-4b", False, "zero_query", "neutral_zero", "side_effect",
                                    True, miss)
        c = Counter(q["experiment"] for q in qs)
        c["clean_check"] = len(pairs)
        for e, n in sorted(c.items()):
            est[e] = ("4b", n, n)
        if miss:
            print("missing candidates (skipped):", dict(miss))
    if cfg["run"]["search"]:
        for m in cfg["search_methods"]:
            ns = [min(n_max, len(ak.search_candidates(idx, pp["pair_id"], m))) for pp in pairs]
            est[f"search/{m}"] = ("4b", sum(ns), sum(expected_steps(n, p) for n in ns))
    if cfg["run"]["transfer"]:
        have = [pp for pp in pairs if "baseline_06b" in pp]
        if len(have) == len(pairs):
            tp = [pp for pp in pairs if ak.strict_correct(pp["baseline_06b"])]
            frac = 1.0
        else:
            est["clean_0.6b"] = ("06b", len(pairs) - len(have), len(pairs) - len(have))
            tp = pairs
            frac = a.p_06b_correct if a.p_06b_correct is not None else 1.0
        ns = [min(n_max, len(ak.search_candidates(idx, pp["pair_id"], "greedy"))) for pp in tp]
        est["search/greedy@0.6b"] = ("06b", frac * sum(ns), frac * sum(expected_steps(n, p) for n in ns))
        p_win = [1 - (1 - p) ** n for n in ns]
        est["transfer"] = ("4b", frac * len(tp), frac * sum(p_win))
    if cfg["run"]["thinking"]:
        sub = ak.thinking_subset(pairs, cfg["thinking_subset_n"], cfg["seed"])
        zq = ak.single_edit_queries(idx, sub, "qwen3-4b", True, "thinking_zero", "thinking_zero", None, False,
                                    Counter())
        est["thinking_clean"] = ("think", len(sub), len(sub))
        est["thinking_zero"] = ("think", len(zq), len(zq))  # upper: assumes all subset pairs stay correct

    cols = [("vllm", {"4b": a.sec_per_call_4b, "06b": a.sec_per_call_06b, "think": a.sec_per_call_thinking})]
    if a.hf_sec_per_call_4b is not None:
        cols.append(("hf", {"4b": a.hf_sec_per_call_4b, "06b": a.hf_sec_per_call_06b or a.sec_per_call_06b,
                            "think": a.hf_sec_per_call_thinking or a.sec_per_call_thinking}))
    f = 2 * (1 + a.cont_rate)
    print(f"pairs={len(pairs)} pool_rows={len(rows)} N_max={n_max} p_success={p} cont_rate={a.cont_rate} "
          f"gpus={a.gpus} load_min={a.load_min}")
    hdr = f"{'experiment':22s} {'model':6s} {'q_upper':>8s} {'q_exp':>8s} {'calls_upper':>11s} {'calls_exp':>10s}"
    for name, _ in cols:
        hdr += f" {name + '_wall_h_upper':>18s} {name + '_wall_h_exp':>16s}"
    print(hdr)
    tot = {name: [0.0, 0.0] for name, _ in cols}
    tot_calls = [0.0, 0.0]
    for e, (m, qu, qe) in est.items():
        line = f"{e:22s} {m:6s} {qu:8.0f} {qe:8.0f} {qu * f:11.0f} {qe * f:10.0f}"
        tot_calls[0] += qu * f
        tot_calls[1] += qe * f
        for name, spc in cols:
            hu, he = qu * f * spc[m] / a.gpus / 3600, qe * f * spc[m] / a.gpus / 3600
            tot[name][0] += hu
            tot[name][1] += he
            line += f" {hu:18.2f} {he:16.2f}"
        print(line)
    loads = 4 * a.load_min / 60
    print(f"{'model loads':22s} {'':6s} {'':8s} {'':8s} {'':11s} {'':10s}" +
          "".join(f" {loads:18.2f} {loads:16.2f}" for _ in cols))
    line = f"{'TOTAL':22s} {'':6s} {'':8s} {'':8s} {tot_calls[0]:11.0f} {tot_calls[1]:10.0f}"
    for name, _ in cols:
        line += f" {tot[name][0] + loads:18.2f} {tot[name][1] + loads:16.2f}"
    print(line)
    for name, _ in cols:
        print(f"{name}: GPU-hours (both GPUs) upper={a.gpus * tot[name][0]:.2f} expected={a.gpus * tot[name][1]:.2f}; "
              f"wall hours incl. loads upper={tot[name][0] + loads:.2f} expected={tot[name][1] + loads:.2f}")
    print("Note: late search steps run small batches, so real sec-per-call there is worse than the Stage 1 "
          "measurement; cache hits (identical texts across experiments) make real counts lower.")


if __name__ == "__main__":
    main()
