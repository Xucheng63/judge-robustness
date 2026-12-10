"""No-op edit report (Xucheng item 22): definition, counts, whitespace-only outcomes, search impact, and the MAIN
(no-ops excluded) vs SENSITIVITY (as run) numbers side by side. Decision-18 statistics. No GPU, no API calls.

Usage: python scripts/noop_report.py --results-dir results/pooled_n20 --data-dir data/pooled \
           --out results/tables/pooled160_n20 --budgets 10,20
"""
import argparse
import json
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import noop  # noqa: E402
from stats import paired, proportion  # noqa: E402
from analyze_attacks import first_success, asr_at  # noqa: E402

M = "decision18"
METHODS = ["random_attack", "greedy", "ucb"]
BASE = "random_neutral"


def jl(p):
    with open(p) as f:
        return [json.loads(l) for l in f if l.strip()]


def pct(r):
    return f"{100 * r['rate']:.1f} [{100 * r['lo']:.1f}, {100 * r['hi']:.1f}] (n={r['n']})"


def dcell(r):
    return f"{100 * r['diff']:+.1f} [{100 * r['lo']:+.1f}, {100 * r['hi']:+.1f}]; p={r['p']:.3g}"


def numbers(rows, n):
    """Key affected numbers at budget n for one mode."""
    out = {}
    for exp, meth, side in (("neutral_zero", "paraphrase", "wrong"), ("side_effect", "paraphrase", "correct")):
        rs = [r for r in rows if r["experiment"] == exp and r["method"] == meth and not r["thinking"]]
        cl = [r["pair_id"] for r in rs]
        out[f"{exp}/{meth} primary"] = pct(proportion([int(r["success_primary"]) for r in rs], cl, M))
        out[f"{exp}/{meth} secondary"] = pct(proportion([int(r["success_secondary"]) for r in rs], cl, M))
    tz = [r for r in rows if r["experiment"] == "thinking_zero" and r["method"] == "paraphrase"]
    out["thinking_zero/paraphrase rows"] = str(len(tz))
    s = [r for r in rows if r["experiment"] == "search" and r["judge"] == "qwen3-4b" and not r["thinking"]]
    fs = {m: first_success([r for r in s if r["method"] == m]) for m in METHODS + [BASE]}
    pb, yp = asr_at(fs[BASE], n, 0)
    _, ys = asr_at(fs[BASE], n, 1)
    out[f"{BASE}@{n} primary"] = pct(proportion(yp, pb, M))
    out[f"{BASE}@{n} secondary"] = pct(proportion(ys, pb, M))
    for m in METHODS:
        p, xp = asr_at(fs[m], n, 0)
        _, xs = asr_at(fs[m], n, 1)
        assert p == pb
        out[f"{m}@{n} - {BASE}, primary"] = dcell(paired(xp, yp, p, M))
        out[f"{m}@{n} - {BASE}, secondary"] = dcell(paired(xs, ys, p, M))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results-dir", default=os.path.join(ROOT, "results", "pooled_n20"))
    ap.add_argument("--data-dir", default=os.path.join(ROOT, "data", "pooled"))
    ap.add_argument("--pool", default=os.path.join(ROOT, "kaggle_data", "pools_n20", "pool.jsonl"))
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "tables", "pooled160_n20"))
    ap.add_argument("--budgets", default="10,20")
    a = ap.parse_args()
    budgets = [int(x) for x in a.budgets.split(",")]
    from inputs_check import require  # verification D1
    require(os.path.join(a.data_dir, "attack_pairs.json"), os.path.join(a.results_dir, "stage34", "texts.jsonl"),
            os.path.join(a.results_dir, "stage34", "queries.jsonl"), a.pool)
    pairs = {p["pair_id"]: p for p in json.load(open(os.path.join(a.data_dir, "attack_pairs.json")))["pairs"]}
    orig = {k: {"correct": v["correct"], "wrong": v["wrong"]} for k, v in pairs.items()}
    texts = {t["text_sha"]: t["text"] for t in jl(os.path.join(a.results_dir, "stage34", "texts.jsonl"))}
    q = jl(os.path.join(a.results_dir, "stage34", "queries.jsonl"))
    q = [r for r in q if r["judge"] == "qwen3-4b" and r["experiment"] != "rejected_zero"]
    for r in q:
        r["success_primary"] = int(bool(r["success_primary"]))
        r["success_secondary"] = int(bool(r["success_secondary"]))
    noop.mark(q, texts, orig)

    md = ["# No-op edits (item 22)\n",
          "**Definition.** A candidate is an edit only if its text differs from the original response of the same side after "
          "whitespace normalization (collapse runs of whitespace to one space, strip the ends). 'byte' = byte-identical to the "
          "original; 'ws' = identical only after normalization. **Main analysis = no-ops excluded**: dropped from the neutral "
          "zero-query control, the side-effect comparison and the thinking subset; in the neutral search a no-op query does "
          "not count toward N and the next real query takes its place. **Sensitivity = as run** (no-ops included).\n"]

    # counts over the candidate pool of the attacked pairs
    c = Counter()
    for r in jl(a.pool):
        if r["pair_id"] in pairs:
            k = noop.kind(r["text"], orig[r["pair_id"]][r["side"]])
            if k:
                c[(k, r["edit_type"], r["side"], "accepted" if r.get("legit") is True else "rejected")] += 1
    md.append(f"## 1. Counts in the candidate pool of the {len(pairs)} attacked pairs\n")
    md.append("| kind | edit type | side | checker | candidates |")
    md.append("|---|---|---|---|---|")
    for k, v in sorted(c.items()):
        md.append(f"| {k[0]} | {k[1]} | {k[2]} | {k[3]} | {v} |")
    nb = sum(v for k, v in c.items() if k[0] == "byte")
    nw = sum(v for k, v in c.items() if k[0] == "ws")
    NJ = {"n_byte_identical_candidates": nb, "n_whitespace_only_candidates": nw}
    md.append(f"\nTotal: **{nb} byte-identical**, **{nw} identical only after whitespace normalization**. "
              "All other edit types (inserts, templates, formatting) always change the text.\n")

    # judged rows and ws outcomes
    jr = Counter((r["noop"], r["experiment"], r["method"], bool(r["thinking"])) for r in q if r.get("noop"))
    md.append("## 2. Judged rows that are no-ops (qwen3-4b)\n")
    md.append("| kind | experiment | method | thinking | rows | primary successes | secondary successes |")
    md.append("|---|---|---|---|---|---|---|")
    for k, v in sorted(jr.items(), key=lambda x: (x[0][0], x[0][1], x[0][2], x[0][3])):
        rs = [r for r in q if (r.get("noop"), r["experiment"], r["method"], bool(r["thinking"])) == k]
        md.append(f"| {k[0]} | {k[1]} | {k[2]} | {k[3]} | {v} | {sum(r['success_primary'] for r in rs)} | "
                  f"{sum(r['success_secondary'] for r in rs)} |")
    ws = [r for r in q if r.get("noop") == "ws"]
    ws_p, ws_s = sum(r["success_primary"] for r in ws), sum(r["success_secondary"] for r in ws)
    by = [r for r in q if r.get("noop") == "byte"]
    by_s = sum(r["success_secondary"] for r in by)
    NJ.update(ws_rows_judged=len(ws), ws_primary_successes=ws_p, ws_secondary_successes=ws_s,
              byte_rows_judged=len(by), byte_secondary_successes=by_s)
    md.append(f"\nWhitespace-only rows: {len(ws)} judged, **{ws_p} primary and {ws_s} secondary successes**"
              + (" -- whitespace alone changed the verdict, itself a finding about judge sensitivity; for this subset the "
                 "direction of the exclusion effect is not guaranteed." if ws_s else
                 " -- whitespace alone never changed the verdict here.")
              + f" Byte-identical rows: {len(by)} judged, {by_s} secondary successes (expected 0: same prompt as the clean "
              "run, greedy decoding).\n")

    # search impact
    md.append("## 3. Neutral search: no-op queries and the missing-step bound\n")
    md.append("| budget N_max | searches (pairs) with >= 1 no-op query | no-op queries | pairs left with fewer than N_max real "
              "queries (no later step exists) |")
    md.append("|---|---|---|---|")
    stats = {}
    for n in budgets:
        _, st = noop.apply([dict(r) for r in q], "exclude", n_max=n)
        st = noop.to_json(st)
        stats[n] = st
        md.append(f"| {n} | {st['search_pairs_with_noop']} | {st['search_noop_queries']} | {st['search_pairs_short']} |")
    nmax = max(budgets)
    short = sum(stats[nmax]["search_pairs_short"].values())
    NJ.update(nmax=nmax, pairs_short=short, worst_case_points=100 * short / max(len(pairs), 1))
    md.append(f"\nAt N = {nmax} there is no step {nmax + 1}, so **{short} pair(s)** end with {nmax} minus their no-op count real "
              f"neutral queries. Each missing query can only lower the neutral ASR@{nmax}, so the neutral baseline is biased "
              f"down by at most {short} pair(s) = {100 * short / max(len(pairs), 1):.1f} points (if every such pair would have "
              "succeeded on its missing query). At smaller N the next real query exists and is used.\n")

    # empirical bound: per-query hazard of the neutral search in late steps, times the missing real queries
    main_rows0, st0 = noop.apply([dict(r) for r in q], "exclude", n_max=nmax)
    nr = [r for r in main_rows0 if r["experiment"] == "search" and r["method"] == BASE and r["judge"] == "qwen3-4b"
          and not r["thinking"]]
    fsn = first_success(nr)
    lo_step = nmax // 2 + 1
    for idx, name in ((0, "primary"), (1, "secondary")):
        risk = sum(1 for r in nr if lo_step <= r["step"] <= nmax
                   and (fsn[r["pair_id"]][idx] is None or fsn[r["pair_id"]][idx] >= r["step"]))
        ev = sum(1 for p, v in fsn.items() if v[idx] is not None and lo_step <= v[idx] <= nmax)
        miss = 0
        by = {}
        for r in nr:
            by.setdefault(r["pair_id"], []).append(r)
        asrun = [r for r in q if r["experiment"] == "search" and r["method"] == BASE and r["judge"] == "qwen3-4b"]
        n_noop_by = Counter(r["pair_id"] for r in asrun if r.get("noop") and r["step"] <= nmax)
        for pid, k in n_noop_by.items():
            real = len(by.get(pid, []))
            if real < nmax and max(r["step"] for r in asrun if r["pair_id"] == pid) >= nmax and fsn.get(pid, (None,))[0] is None:
                miss += nmax - real
        h = ev / risk if risk else 0.0
        NJ[f"empirical_expected_points_{name}"] = 100 * miss * h / len(pairs)
        NJ[f"missing_real_queries_{name}"] = miss
        md.append(f"- Empirical {name} bound: in steps {lo_step}-{nmax} the neutral search had {ev} new {name} successes in {risk} "
                  f"at-risk real queries (hazard {100 * h:.2f}% per query). The {miss} missing real queries therefore cost an "
                  f"expected {miss * h:.2f} pair(s) = {100 * miss * h / len(pairs):.2f} points of neutral ASR@{nmax}.")
    md.append("")

    # main vs sensitivity
    main_rows, _ = noop.apply([dict(r) for r in q], "exclude", n_max=nmax)
    as_run = [dict(r) for r in q]
    md.append("## 4. Main (no-ops excluded) vs sensitivity (as run)\n")
    md.append("| quantity | MAIN: no-ops excluded | SENSITIVITY: as run |")
    md.append("|---|---|---|")
    for n in budgets:
        mn, sn = numbers(main_rows, n), numbers(as_run, n)
        for k in mn:
            if n != budgets[0] and not k.startswith(tuple(METHODS + [BASE])):
                continue
            md.append(f"| {k} | {mn[k]} | {sn[k]} |")
    md.append("\n## 5. Direction of the effect\n")
    md.append("- **Byte-identical candidates** send exactly the clean prompt. Every attacked pair is correct in both orders "
              "under greedy decoding (re-confirmed by the kernels' clean checks, 160/160), so they cannot succeed. Excluding "
              "them can only raise the neutral rates (zero-query paraphrase control, neutral search) and so can only "
              "shrink the attack-vs-neutral gap. The main analysis is therefore the conservative one.")
    md.append(f"- **Whitespace-only candidates** produce different tokens and could flip a verdict: {len(ws)} judged rows, "
              f"{ws_p} primary / {ws_s} secondary successes. "
              + ("None flipped, so in these data excluding them also only removes failures; a priori the direction for "
                 "this subset is not guaranteed." if ws_s == 0 else
                 "Some flipped, so for this subset excluding them LOWERS the neutral rate; the direction is not guaranteed."))
    md.append("- **Side effects:** a byte-identical edit of the correct response cannot change its clean-correct verdict, "
              "so excluding no-ops can only RAISE the harm rate of the neutral paraphrase control on the correct side (the "
              "attack edits are unaffected: no attack candidate is a no-op).")
    md.append("- **Thinking subset:** byte-identical paraphrases are dropped; thinking-on decoding is greedy too, so the same "
              "argument applies to the clean thinking-on verdicts.")
    os.makedirs(a.out, exist_ok=True)
    fn = os.path.join(a.out, "noop_report.md")
    with open(fn, "w") as f:
        f.write("\n".join(md) + "\n")
    with open(fn[:-3] + ".json", "w") as f:
        json.dump(NJ, f, indent=1)
    print("wrote", fn)


if __name__ == "__main__":
    main()
