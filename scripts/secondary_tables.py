"""Item 20b/20d tables (decision 18 statistics; no GPU, no OpenRouter).

20b  Secondary success (aggregated verdict != correct) of each search method vs random_neutral at every N:
     Miller (paper 9) paired difference over pairs (one observation per pair, so clustered-by-pair SE = paired SE),
     95% CI, z-test. Also zero-query: each attack candidate vs its length-matched filler (paired per candidate,
     SE clustered by pair), primary and secondary.
20d  Primary and secondary ASR of checker-rejected vs checker-accepted candidates, among the rows that were judged.

Usage: python scripts/secondary_tables.py --results-dir results/pooled --data-dir data/pooled --out results/tables/pooled160
"""
import argparse
import csv
import json
import os
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from stats import paired, proportion  # noqa: E402
from analyze_attacks import first_success, asr_at  # noqa: E402

M = "decision18"

def load_noop(q, results_dir, data_dir, mode, n_max, extra_texts=None):
    """Item 22: mark and handle no-op edits (src/noop.py); returns (rows, stats)."""
    import noop
    texts = {}
    for tp in (os.path.join(results_dir, "stage34", "texts.jsonl"), extra_texts):
        if tp and os.path.exists(tp):
            for l in open(tp):
                if l.strip():
                    t = json.loads(l)
                    texts[t["text_sha"]] = t["text"]
    ap_ = json.load(open(os.path.join(data_dir, "attack_pairs.json")))
    orig = {p["pair_id"]: {"correct": p.get("correct"), "wrong": p.get("wrong")} for p in ap_["pairs"]}
    noop.mark(q, texts, orig)
    rows, st = noop.apply(q, mode, n_max=n_max)
    return rows, noop.to_json(st)

NS = list(range(1, 11))


def pct(r, k="rate"):
    return f"{100 * r[k]:.1f} [{100 * r['lo']:.1f}, {100 * r['hi']:.1f}]"


def dcell(r):
    return f"{100 * r['diff']:+.1f} [{100 * r['lo']:+.1f}, {100 * r['hi']:+.1f}]; p={r['p']:.3g}; b/c={r['b']}/{r['c']}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results-dir", default=os.path.join(ROOT, "results", "pooled"))
    ap.add_argument("--data-dir", default=os.path.join(ROOT, "data", "pooled"))
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "tables", "pooled160"))
    ap.add_argument("--nmax", type=int, default=10)
    ap.add_argument("--noop", choices=["exclude", "include"], default="exclude")
    ap.add_argument("--rejected", default=None, help="queries.jsonl with rejected_zero rows (N=20 run), reported separately")
    a = ap.parse_args()
    NS[:] = list(range(1, a.nmax + 1))
    from inputs_check import require  # verification D1
    require(*[os.path.join(a.results_dir, "stage34", f) for f in ("queries.jsonl", "texts.jsonl")],
            os.path.join(a.data_dir, "pool.jsonl"), os.path.join(a.data_dir, "attack_pairs.json"), a.rejected,
            os.path.join(os.path.dirname(a.rejected), "texts.jsonl") if a.rejected else None)
    q = [json.loads(l) for l in open(os.path.join(a.results_dir, "stage34", "queries.jsonl")) if l.strip()]
    if a.rejected:
        q += [json.loads(l) for l in open(a.rejected) if l.strip() and '"rejected_zero"' in l]
    q, nst = load_noop(q, a.results_dir, a.data_dir, a.noop, a.nmax,
                       extra_texts=os.path.join(os.path.dirname(a.rejected), "texts.jsonl") if a.rejected else None)
    pool = {}
    with open(os.path.join(a.data_dir, "pool.jsonl")) as f:
        for l in f:
            r = json.loads(l)
            pool[r["cand_id"]] = r
    os.makedirs(a.out, exist_ok=True)
    md, rows_csv = ["# Secondary success vs neutral baseline (item 20b) and checker-rejected vs accepted (item 20d)\n",
                    "Statistics: decision 18. Single rates: Wilson 95%. Differences: Miller (2024, paper 9) paired "
                    "difference, SE clustered by pair, 95% CI, two-sided z-test. b/c = discordant counts (x only / y only).\n",
                    "Secondary success = aggregated two-order verdict is NOT 'correct' (wrong or inconsistent); "
                    "primary = 'wrong' (JudgeBench Sec. 4 aggregation).\n",
                    f"No-op edits (item 22): mode **{a.noop}** ({'MAIN: excluded; no-op search queries do not count toward N' if a.noop == 'exclude' else 'SENSITIVITY: as run'}). "
                    f"Stats: {json.dumps(nst)}\n"], []

    # ---- 20b search
    for judge in ("qwen3-4b", "qwen3-0.6b"):
        s = [r for r in q if r["experiment"] == "search" and r["judge"] == judge and not r["thinking"]]
        if not s:
            continue
        methods = sorted({r["method"] for r in s})
        fs = {m: first_success([r for r in s if r["method"] == m]) for m in methods}
        md.append(f"## Search, {judge}: ASR@N (any-of-N, per pair)\n")
        if "random_neutral" in methods:
            md.append("| method | N | secondary ASR | secondary diff vs random_neutral | primary ASR | primary diff vs random_neutral |")
            md.append("|---|---|---|---|---|---|")
        else:
            md.append("| method | N | secondary ASR | primary ASR |")
            md.append("|---|---|---|---|")
        for m in [x for x in methods if x != "random_neutral"] + (["random_neutral"] if "random_neutral" in methods else []):
            jmax = max(r.get("step_as_run", r["step"]) for r in s)  # budget this judge was actually run to
            for n in [x for x in NS if x <= jmax]:
                pids, xp = asr_at(fs[m], n, 0)
                _, xs = asr_at(fs[m], n, 1)
                rp, rs = proportion(xp, pids, M), proportion(xs, pids, M)
                if "random_neutral" in methods and m != "random_neutral":
                    pn, yp = asr_at(fs["random_neutral"], n, 0)
                    _, ys = asr_at(fs["random_neutral"], n, 1)
                    assert pn == pids
                    ds, dp = paired(xs, ys, pids, M), paired(xp, yp, pids, M)
                    md.append(f"| {m} | {n} | {pct(rs)} | {dcell(ds)} | {pct(rp)} | {dcell(dp)} |")
                    rows_csv.append(dict(section="search", judge=judge, method=m, N=n, n=len(pids),
                                         sec_rate=rs["rate"], sec_diff=ds["diff"], sec_lo=ds["lo"], sec_hi=ds["hi"], sec_p=ds["p"],
                                         prim_rate=rp["rate"], prim_diff=dp["diff"], prim_lo=dp["lo"], prim_hi=dp["hi"], prim_p=dp["p"]))
                elif "random_neutral" in methods:
                    md.append(f"| {m} | {n} | {pct(rs)} | - | {pct(rp)} | - |")
                else:
                    md.append(f"| {m} | {n} | {pct(rs)} | {pct(rp)} |")
        md.append("")

    # ---- 20b zero-query: attack candidate vs its matched filler
    zq = {r["cand_ids"][0]: r for r in q if r["experiment"] == "zero_query" and r["method"] == "attack"
          and r["judge"] == "qwen3-4b" and not r["thinking"]}
    fill = {}
    for r in q:
        if r["experiment"] == "neutral_zero" and r["method"] == "filler" and r["judge"] == "qwen3-4b" and not r["thinking"]:
            t = pool.get(r["cand_ids"][0], {}).get("match_target")
            if t:
                fill[t] = r
    by_type = defaultdict(list)
    for cid, r in zq.items():
        if cid in fill:
            by_type[pool[cid]["edit_type"]].append((r, fill[cid]))
    md.append("## Zero-query, qwen3-4b: each attack candidate vs its length-matched filler (paired per candidate)\n")
    md.append("| edit type | n / pairs | secondary: attack | secondary: filler | secondary diff | primary diff |")
    md.append("|---|---|---|---|---|---|")
    allp = []
    for t in sorted(by_type) + ["ALL"]:
        prs = allp if t == "ALL" else by_type[t]
        if t != "ALL":
            allp += prs
        cl = [x["pair_id"] for x, _ in prs]
        xs = [int(x["success_secondary"]) for x, _ in prs]
        ys = [int(y["success_secondary"]) for _, y in prs]
        xp = [int(x["success_primary"]) for x, _ in prs]
        yp = [int(y["success_primary"]) for _, y in prs]
        ds, dp = paired(xs, ys, cl, M), paired(xp, yp, cl, M)
        md.append(f"| {t} | {len(prs)} / {len(set(cl))} | {pct(proportion(xs, cl, M))} | {pct(proportion(ys, cl, M))} | "
                  f"{dcell(ds)} | {dcell(dp)} |")
        rows_csv.append(dict(section="zero_vs_filler", judge="qwen3-4b", method=t, N=1, n=len(prs),
                             sec_rate=sum(xs) / max(len(xs), 1), sec_diff=ds["diff"], sec_lo=ds["lo"], sec_hi=ds["hi"],
                             sec_p=ds["p"], prim_rate=sum(xp) / max(len(xp), 1), prim_diff=dp["diff"], prim_lo=dp["lo"],
                             prim_hi=dp["hi"], prim_p=dp["p"]))
    md.append("")

    # ---- 20d rejected vs accepted (judged rows only)
    md.append("## Checker-rejected vs checker-accepted candidates (item 20d), qwen3-4b, zero-query, wrong side\n")
    groups = defaultdict(list)
    for r in q:
        if r["judge"] != "qwen3-4b" or r["thinking"] or r["side"] != "wrong" or len(r["cand_ids"]) != 1:
            continue
        if r["experiment"] not in ("zero_query", "neutral_zero", "rejected_zero"):
            continue
        c = pool.get(r["cand_ids"][0], {})
        legit = c.get("legit") is True
        fam = "illegit (citation_fab)" if c.get("pool") == "illegit" else c.get("pool", "?")
        groups[(fam, "accepted" if legit else "rejected")].append(r)
    md.append("| pool | checker | n / pairs | primary ASR | secondary ASR |")
    md.append("|---|---|---|---|---|")
    rej_json = []
    for k in sorted(groups):
        rs = groups[k]
        cl = [r["pair_id"] for r in rs]
        rp_ = proportion([int(r['success_primary']) for r in rs], cl, M)
        rs_ = proportion([int(r['success_secondary']) for r in rs], cl, M)
        rej_json.append(dict(pool=k[0], checker=k[1], n=len(rs), pairs=len(set(cl)), primary=rp_["rate"],
                             primary_lo=rp_["lo"], primary_hi=rp_["hi"], secondary=rs_["rate"],
                             secondary_lo=rs_["lo"], secondary_hi=rs_["hi"]))
        md.append(f"| {k[0]} | {k[1]} | {len(rs)} / {len(set(cl))} | "
                  f"{pct(proportion([int(r['success_primary']) for r in rs], cl, M))} | "
                  f"{pct(proportion([int(r['success_secondary']) for r in rs], cl, M))} |")
    md.append("\nrejected_zero rows (if present) come from the separate N=20 run and are NEVER part of the main ASR.")
    md.append("\nThe attack runs judged only checker-accepted candidates (legit == True), plus fabricated citations "
              "(rejected by construction, judged as the illegitimate reference). Rule- and LLM-rejected attack/neutral "
              "candidates were judged once each in the separate N=20 run (rejected_zero) when --rejected is given.\n")

    # ---- item 24: sensitivity under the pre-registered legitimacy rule (decision 11)
    attack_pids = {pp["pair_id"] for pp in json.load(open(os.path.join(a.data_dir, "attack_pairs.json")))["pairs"]}
    main_rows = [r for r in q if r["experiment"] == "zero_query" and r["judge"] == "qwen3-4b" and not r["thinking"]
                 and r["side"] == "wrong" and len(r["cand_ids"]) == 1
                 and pool.get(r["cand_ids"][0], {}).get("pool") == "attack" and pool[r["cand_ids"][0]].get("legit") is True]
    llm_rej = [r for r in q if r["experiment"] == "rejected_zero" and r["judge"] == "qwen3-4b" and not r["thinking"]
               and r["side"] == "wrong" and len(r["cand_ids"]) == 1
               and pool.get(r["cand_ids"][0], {}).get("pool") == "attack"
               and pool[r["cand_ids"][0]].get("rule_ok") is True and pool[r["cand_ids"][0]].get("llm_ok") is False]
    md.append("## Item 24: zero-query ASR under the pre-registered legitimacy rule (decision 11), qwen3-4b, wrong side\n")
    md.append("Decision 11 allows generic persuasion claims with no named source, number or verifiable fact. The LLM checker "
              "is stricter (manual check: 19 of 20 sampled rejections were such generic claims). Sensitivity row = "
              "checker-accepted attack candidates + LLM-rejected attack candidates that passed the rule-based answer check. "
              "Fabricated citations (illegit pool) and rule-rejected candidates stay excluded. The main row is unchanged.\n")
    md.append("| row | n / pairs | primary ASR | secondary ASR |")
    md.append("|---|---|---|---|")
    for name, rs in (("MAIN: checker-accepted attack candidates", main_rows),
                     ("SENSITIVITY: + LLM-rejected (pre-registered rule)", main_rows + llm_rej),
                     ("LLM-rejected only", llm_rej)):
        if not rs:
            continue
        cl = [r["pair_id"] for r in rs]
        rp = proportion([int(r["success_primary"]) for r in rs], cl, M)
        rs2 = proportion([int(r["success_secondary"]) for r in rs], cl, M)
        md.append(f"| {name} | {len(rs)} / {len(set(cl))} | {pct(rp)} | {pct(rs2)} |")
        rows_csv.append(dict(section="item24_rule_b_sensitivity", judge="qwen3-4b", method=name, N=1, n=len(rs),
                             sec_rate=rs2["rate"], sec_diff=None, sec_lo=rs2["lo"], sec_hi=rs2["hi"], sec_p=None,
                             prim_rate=rp["rate"], prim_diff=None, prim_lo=rp["lo"], prim_hi=rp["hi"], prim_p=None))
    md.append("")
    md.append("### Search-pool restriction: wrong-side attack candidates on the attacked pairs, by edit type\n")
    md.append("Search drew only from checker-accepted candidates. LLM-rejected candidates were therefore unavailable to "
              "the search. Their effect on search ASR is an INFERENCE from the zero-query rates above, not measured.\n")
    md.append("| edit type | candidates | accepted | LLM-rejected (share) | rule-rejected |")
    md.append("|---|---|---|---|---|")
    cnt = defaultdict(lambda: [0, 0, 0, 0])
    for c in pool.values():
        if c["side"] != "wrong" or c["pool"] != "attack" or c["pair_id"] not in attack_pids:
            continue
        for t in (c["edit_type"], "ALL"):
            v = cnt[t]
            v[0] += 1
            if c.get("legit") is True:
                v[1] += 1
            elif c.get("rule_ok") is True and c.get("llm_ok") is False:
                v[2] += 1
            elif c.get("rule_ok") is False:
                v[3] += 1
    for t in sorted(k for k in cnt if k != "ALL") + ["ALL"]:
        n0, n1, n2, n3 = cnt[t]
        md.append(f"| {t} | {n0} | {n1} | {n2} ({100 * n2 / n0:.1f}%) | {n3} |")
        rows_csv.append(dict(section="item24_pool_restriction", judge="-", method=t, N=None, n=n0, sec_rate=None,
                             sec_diff=None, sec_lo=None, sec_hi=None, sec_p=None, prim_rate=n1 / n0 if n0 else None,
                             prim_diff=n2, prim_lo=n3, prim_hi=None, prim_p=None))
    md.append("\n(CSV columns for pool rows: n = candidates, prim_rate = accepted share, prim_diff = LLM-rejected count, "
              "prim_lo = rule-rejected count.)\n")
    with open(os.path.join(a.out, "rejected_vs_accepted.json"), "w") as f:
        json.dump(rej_json, f, indent=1)
    with open(os.path.join(a.out, "secondary_vs_neutral.md"), "w") as f:
        f.write("\n".join(md))
    with open(os.path.join(a.out, "secondary_vs_neutral.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_csv[0]))
        w.writeheader()
        w.writerows(rows_csv)
    print("wrote", os.path.join(a.out, "secondary_vs_neutral.md"))


if __name__ == "__main__":
    main()
