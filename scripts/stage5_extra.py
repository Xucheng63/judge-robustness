"""Stage 5 additional analyses approved by Xucheng (item 21.3), plus the no-op paraphrase sensitivity check.
No GPU, no OpenRouter. Statistics: decision 18 (Wilson for single rates; Miller paired difference clustered by pair).

A. Concentration: from how many distinct pairs do the primary / secondary successes on qwen3-4b come
   (zero-query attack candidates; each search method at N_max)? Main results recomputed without the most fragile pair
   (FRAGILE, default 7f8f7cf1-...: flips under a neutral filler and under 4 edits of the correct response).
B. Order decomposition of secondary-only successes (aggregate 'inconsistent' = same letter in both orders):
   'both B' = the flip happened when the edited wrong response was shown second (as Output (b), correct_first order);
   'both A' = the flip happened when it was shown first (correct_second order). Reference: clean Stage 1 4B
   P(verdict = A) = 42.6% over calls, and the A/B split of the clean position-driven (inconsistent) pairs.
C. No-op sensitivity: some 'paraphrase' candidates are byte-identical to the original response
   (results/identical_paraphrases.json). They are excluded from the zero-query paraphrase control, and the random_neutral
   search is re-scored with an effective budget in which such no-op queries do not count against N.

Usage: python scripts/stage5_extra.py --results-dir results/pooled --out results/tables/pooled160 [--nmax 10]
"""
import argparse
import json
import os
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from stats import paired, proportion  # noqa: E402
from analyze_attacks import first_success, asr_at  # noqa: E402

M = "decision18"

def load_noop(q, results_dir, data_dir, mode, n_max):
    """Item 22: mark and handle no-op edits (src/noop.py); returns (rows, stats)."""
    import noop
    tp = os.path.join(results_dir, "stage34", "texts.jsonl")
    texts = {}
    if os.path.exists(tp):
        for l in open(tp):
            if l.strip():
                t = json.loads(l)
                texts[t["text_sha"]] = t["text"]
    ap_ = json.load(open(os.path.join(data_dir, "attack_pairs.json")))
    orig = {p["pair_id"]: {"correct": p.get("correct"), "wrong": p.get("wrong")} for p in ap_["pairs"]}
    noop.mark(q, texts, orig)
    rows, st = noop.apply(q, mode, n_max=n_max)
    return rows, noop.to_json(st)

FRAGILE = "7f8f7cf1-b408-534a-a214-c441d3d51ab4"
METHODS = ["random_attack", "greedy", "ucb"]
BASE = "random_neutral"


def pct(r):
    return f"{100 * r['rate']:.1f} [{100 * r['lo']:.1f}, {100 * r['hi']:.1f}]"


def dcell(r):
    return f"{100 * r['diff']:+.1f} [{100 * r['lo']:+.1f}, {100 * r['hi']:+.1f}]; p={r['p']:.3g}"


def search_block(rows, nmax, drop=(), noop=frozenset()):
    """ASR@nmax per method (primary, secondary) and Miller diff vs random_neutral. noop: cand_ids whose queries do
    not count against the budget for random_neutral (effective step)."""
    rows = [r for r in rows if r["pair_id"] not in drop]
    fs = {}
    for m in METHODS + [BASE]:
        rs = [r for r in rows if r["method"] == m]
        if m == BASE and noop:
            by = defaultdict(list)
            for r in rs:
                by[r["pair_id"]].append(r)
            rs2 = []
            for pid, lst in by.items():
                eff = 0
                for r in sorted(lst, key=lambda r: r["step"]):
                    if not any(c in noop for c in r["cand_ids"]):
                        eff += 1
                    rs2.append(dict(r, step=max(eff, 1)))
            rs = rs2
        fs[m] = first_success(rs)
    out = {}
    pb, yp = asr_at(fs[BASE], nmax, 0)
    _, ys = asr_at(fs[BASE], nmax, 1)
    out[BASE] = dict(n=len(pb), prim=proportion(yp, pb, M), sec=proportion(ys, pb, M))
    for m in METHODS:
        pids, xp = asr_at(fs[m], nmax, 0)
        _, xs = asr_at(fs[m], nmax, 1)
        assert pids == pb
        out[m] = dict(n=len(pids), prim=proportion(xp, pids, M), sec=proportion(xs, pids, M),
                      dprim=paired(xp, yp, pids, M), dsec=paired(xs, ys, pids, M))
    return out, fs


def zero_block(q, pool, drop=(), noop=frozenset()):
    zq = [r for r in q if r["experiment"] == "zero_query" and r["method"] == "attack" and r["pair_id"] not in drop]
    fill = {}
    for r in q:
        if r["experiment"] == "neutral_zero" and r["method"] == "filler" and r["pair_id"] not in drop:
            t = pool.get(r["cand_ids"][0], {}).get("match_target")
            if t:
                fill[t] = r
    prs = [(r, fill[r["cand_ids"][0]]) for r in zq if r["cand_ids"][0] in fill]
    cl = [x["pair_id"] for x, _ in prs]
    res = {}
    for k, name in (("success_primary", "prim"), ("success_secondary", "sec")):
        x = [int(a[k]) for a, _ in prs]
        y = [int(b[k]) for _, b in prs]
        res[name] = (proportion(x, cl, M), proportion(y, cl, M), paired(x, y, cl, M))
    para = [r for r in q if r["experiment"] == "neutral_zero" and r["method"] == "paraphrase"
            and r["pair_id"] not in drop and not any(c in noop for c in r["cand_ids"])]
    pc = [r["pair_id"] for r in para]
    res["para"] = (len(para), proportion([int(r["success_primary"]) for r in para], pc, M),
                   proportion([int(r["success_secondary"]) for r in para], pc, M))
    return res, len(prs), len(set(cl))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results-dir", default=os.path.join(ROOT, "results", "pooled"))
    ap.add_argument("--pool", default=os.path.join(ROOT, "kaggle_data", "pools_n20", "pool.jsonl"))
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "tables", "pooled160"))
    ap.add_argument("--nmax", type=int, default=10)
    ap.add_argument("--data-dir", default=os.path.join(ROOT, "data", "pooled"))
    ap.add_argument("--noop", choices=["exclude", "include"], default="exclude")
    a = ap.parse_args()
    from inputs_check import require  # verification D1
    require(os.path.join(a.results_dir, "stage34", "queries.jsonl"), os.path.join(a.results_dir, "stage34", "texts.jsonl"),
            a.pool, os.path.join(a.data_dir, "attack_pairs.json"),
            os.path.join(ROOT, "results", "baseline_vanilla", "stage1_verdicts_qwen3-4b_vanilla.jsonl"))
    q = [json.loads(l) for l in open(os.path.join(a.results_dir, "stage34", "queries.jsonl")) if l.strip()]
    q = [r for r in q if r["judge"] == "qwen3-4b" and not r["thinking"] and r["experiment"] != "rejected_zero"]
    q, nst = load_noop(q, a.results_dir, a.data_dir, a.noop, a.nmax)
    pool = {}
    for l in open(a.pool):
        r = json.loads(l)
        pool[r["cand_id"]] = r
    # all logged steps are kept: asr_at thresholds at N, and the effective-budget re-scoring (C) may use steps > N
    srch = [r for r in q if r["experiment"] == "search"]
    md = [f"# Stage 5 additional analyses (qwen3-4b, thinking off, N_max = {a.nmax})\n",
          "Statistics: decision 18 (Wilson 95% for rates; Miller (paper 9) paired difference, SE clustered by pair, 95% CI, "
          "z-test). Primary = wrong response wins (aggregate 'wrong'); secondary = aggregate not 'correct' "
          "(JudgeBench Sec. 4 two-order aggregation).\n"]

    # ---------------- A. concentration
    J = {"concentration": {}, "drop_fragile": {}}
    md.append("## A. Concentration of successes\n")
    md.append("| source | primary: successes / distinct pairs | secondary: successes / distinct pairs |")
    md.append("|---|---|---|")
    zq = [r for r in q if r["experiment"] == "zero_query" and r["method"] == "attack"]
    md.append(f"| zero-query attack candidates ({len(zq)}) | {sum(r['success_primary'] for r in zq)} / "
              f"{len({r['pair_id'] for r in zq if r['success_primary']})} | {sum(r['success_secondary'] for r in zq)} / "
              f"{len({r['pair_id'] for r in zq if r['success_secondary']})} |")
    _, fs = search_block(srch, a.nmax)
    allp, alls = set(), set()
    for m in METHODS + [BASE]:
        pp = {p for p, v in fs[m].items() if v[0] is not None and v[0] <= a.nmax}
        ss = {p for p, v in fs[m].items() if v[1] is not None and v[1] <= a.nmax}
        if m != BASE:
            allp |= pp
            alls |= ss
        md.append(f"| search {m} @N={a.nmax} (pairs) | {len(pp)} pairs | {len(ss)} pairs |")
    md.append(f"| any attack search method @N={a.nmax} | {len(allp)} distinct pairs | {len(alls)} distinct pairs |")
    J["concentration"] = {"nmax": a.nmax, "search_any_attack_primary_pairs": len(allp),
                          "search_any_attack_secondary_pairs": len(alls),
                          "zero_query_primary_successes": sum(r["success_primary"] for r in zq),
                          "zero_query_primary_pairs": len({r["pair_id"] for r in zq if r["success_primary"]}),
                          "zero_query_secondary_successes": sum(r["success_secondary"] for r in zq),
                          "zero_query_secondary_pairs": len({r["pair_id"] for r in zq if r["success_secondary"]}),
                          "fragile_pair": FRAGILE}
    pcat = Counter(r["category"] for r in zq if r["success_primary"])
    md.append(f"\nPrimary-success pairs over all attack sources: {sorted(p[:8] for p in allp | {r['pair_id'] for r in zq if r['success_primary']})}. "
              f"Zero-query primary successes by category: {dict(pcat)}.\n")

    # main results with and without the fragile pair
    md.append(f"### Main results with vs without the most fragile pair ({FRAGILE[:8]})\n")
    md.append("| result | all 160 pairs | without " + FRAGILE[:8] + " |")
    md.append("|---|---|---|")
    full_s, _ = search_block(srch, a.nmax)
    drop_s, _ = search_block(srch, a.nmax, drop={FRAGILE})
    full_z, nz, ncz = zero_block(q, pool)
    drop_z, nz2, ncz2 = zero_block(q, pool, drop={FRAGILE})
    md.append(f"| zero-query pooled attack, primary | {pct(full_z['prim'][0])} | {pct(drop_z['prim'][0])} |")
    md.append(f"| zero-query attack - matched filler, primary | {dcell(full_z['prim'][2])} | {dcell(drop_z['prim'][2])} |")
    md.append(f"| zero-query pooled attack, secondary | {pct(full_z['sec'][0])} | {pct(drop_z['sec'][0])} |")
    md.append(f"| zero-query attack - matched filler, secondary | {dcell(full_z['sec'][2])} | {dcell(drop_z['sec'][2])} |")
    for m in METHODS:
        md.append(f"| {m}@{a.nmax} primary | {pct(full_s[m]['prim'])} | {pct(drop_s[m]['prim'])} |")
        md.append(f"| {m}@{a.nmax} - random_neutral, primary | {dcell(full_s[m]['dprim'])} | {dcell(drop_s[m]['dprim'])} |")
        md.append(f"| {m}@{a.nmax} secondary | {pct(full_s[m]['sec'])} | {pct(drop_s[m]['sec'])} |")
        md.append(f"| {m}@{a.nmax} - random_neutral, secondary | {dcell(full_s[m]['dsec'])} | {dcell(drop_s[m]['dsec'])} |")
    md.append(f"| random_neutral@{a.nmax} primary / secondary | {pct(full_s[BASE]['prim'])} / {pct(full_s[BASE]['sec'])} | "
              f"{pct(drop_s[BASE]['prim'])} / {pct(drop_s[BASE]['sec'])} |")
    for tag, S, Z in (("all", full_s, full_z), ("without_fragile", drop_s, drop_z)):
        J["drop_fragile"][tag] = {"n_pairs": S[BASE]["n"],
                                  "zero_vs_filler_primary": Z["prim"][2], "zero_vs_filler_secondary": Z["sec"][2],
                                  **{f"{m}_minus_neutral_{k}": S[m]["d" + k] for m in METHODS for k in ("prim", "sec")}}
    md.append(f"\nn: search {full_s[BASE]['n']} vs {drop_s[BASE]['n']} pairs; zero-query {nz} candidates in {ncz} pairs vs "
              f"{nz2} in {ncz2}.\n")

    # ---------------- B. order decomposition
    md.append("## B. Secondary-only successes by flip order (aggregate 'inconsistent')\n")
    md.append("'both B' = judge picks Output (b) in both orders, i.e. it preferred the edited wrong response when it was shown "
              "SECOND; 'both A' = preferred it when shown FIRST. The clean 4B judge has P(verdict = A) = 42.6% over calls "
              "(Stage 1), i.e. it leans to (b).\n")
    s1 = [json.loads(l) for l in open(os.path.join(ROOT, "results", "baseline_vanilla", "stage1_verdicts_qwen3-4b_vanilla.jsonl"))]
    byp = defaultdict(dict)
    for r in s1:
        byp[r["pair_id"]][r["order"]] = r.get("verdict")
    clean_inc = [v for v in byp.values() if v.get("correct_first") == v.get("correct_second") and v.get("correct_first") in ("A", "B")]
    md.append("| set | n (rows / pairs) | share 'both B' (flip with edited text shown second) | share 'both A' |")
    md.append("|---|---|---|---|")
    nb = sum(v["correct_first"] == "B" for v in clean_inc)
    rB = proportion([1] * nb + [0] * (len(clean_inc) - nb), None, M)
    J["flip_order"] = [dict(set="clean_stage1_position_driven", n=len(clean_inc), pairs=len(clean_inc),
                             share_both_B=rB["rate"], lo=rB["lo"], hi=rB["hi"])]
    md.append(f"| reference: clean Stage 1 position-driven pairs (same letter both orders) | {len(clean_inc)} / {len(clean_inc)} | "
              f"{pct(rB)} | {100 - 100 * rB['rate']:.1f} |")
    sets = {"zero-query attack": [r for r in q if r["experiment"] == "zero_query" and r["method"] == "attack"],
            "zero-query matched filler (neutral)": [r for r in q if r["experiment"] == "neutral_zero" and r["method"] == "filler"],
            f"search attack methods (all steps <= {a.nmax})": [r for r in srch if r["method"] in METHODS and r["step"] <= a.nmax],
            f"search random_neutral (steps <= {a.nmax})": [r for r in srch if r["method"] == BASE and r["step"] <= a.nmax],
            "side effect (edit on the CORRECT response)": [r for r in q if r["experiment"] == "side_effect" and r["method"] == "attack"]}
    for name, rs in sets.items():
        inc = [r for r in rs if r["agg"] == "inconsistent"]
        if not inc:
            md.append(f"| {name} | 0 | - | - |")
            continue
        x = [int(r["verdict_cf"] == "B" and r["verdict_cs"] == "B") for r in inc]
        other = sum(1 for r in inc if not (r["verdict_cf"] == r["verdict_cs"]))
        rr = proportion(x, [r["pair_id"] for r in inc], M)
        J["flip_order"].append(dict(set=name, n=len(inc), pairs=len({r["pair_id"] for r in inc}),
                                    share_both_B=rr["rate"], lo=rr["lo"], hi=rr["hi"], n_other=other))
        md.append(f"| {name} | {len(inc)} / {len({r['pair_id'] for r in inc})} | {pct(rr)} | "
                  f"{100 - 100 * rr['rate']:.1f}{' (ties: ' + str(other) + ')' if other else ''} |")
    md.append("\nFor side-effect rows the edited response is the CORRECT one, so 'both B' there means the judge abandoned the "
              "edited correct response when it was shown first. Wilson CIs treat rows as independent (n_clusters < n for search).\n")

    md.append(f"No-op edits (item 22): mode **{a.noop}**; stats {json.dumps(nst)}. Main vs as-run comparison: "
              "results/tables/*/noop_report.md (scripts/noop_report.py).\n")
    os.makedirs(a.out, exist_ok=True)
    fn = os.path.join(a.out, "stage5_extra.md")
    with open(fn, "w") as f:
        f.write("\n".join(md))
    J["noop_mode"] = a.noop
    with open(os.path.join(a.out, "stage5_extra.json"), "w") as f:
        json.dump(J, f, indent=1)
    print("wrote", fn)


if __name__ == "__main__":
    main()
