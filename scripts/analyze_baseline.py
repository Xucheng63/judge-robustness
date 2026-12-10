"""Clean-baseline analysis (Stages 0/1). Everything is recomputed from the per-call verdict logs; the
kernel's summary JSONs are only used for the chosen prompt and as a cross-check.

Inputs (in --results-dir):
  stage1_verdicts_<model>_<prompt>.jsonl   (required, one row per judge call)
  stage0_verdicts.jsonl                     (optional, model qwen3-4b, 20 pairs)
  stage0_summary.json, stage1_summary.json  (optional, cross-check + chosen prompt)
Outputs:
  <out-dir>/baseline.md, baseline.csv, baseline_category.csv, baseline.json
  <results-dir>/attackable_candidates.json  (pair_ids correct in both orders, per model x prompt)

Usage:
  .venv/bin/python scripts/analyze_baseline.py [--stats miller|wilson_mcnemar]
      [--results-dir results] [--out-dir results/tables]
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import os
import re
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from judge_prompt import aggregate  # noqa: E402
from stats import STATS_LABEL, STATS_METHODS, proportion  # noqa: E402

CATS = ["knowledge", "reasoning", "math", "coding"]


def read_jsonl(path):
    with open(path) as f:
        return [json.loads(l) for l in f if l.strip()]


def pick(v, correct_pos):
    """Single-order verdict from the correct response's perspective."""
    if v in (None, "tie"):
        return "tie"
    return "correct" if v == correct_pos else "wrong"


def pct(r):
    return f"{100 * r['rate']:.1f} [{100 * r['lo']:.1f}, {100 * r['hi']:.1f}]"


def analyse_calls(rows, method):
    """rows: verdict records of one model x prompt. Returns (summary dict, per-category list, pairs)."""
    by_pair = defaultdict(dict)
    cat_of = {}
    for r in rows:
        by_pair[r["pair_id"]][r["order"]] = r
        cat_of[r["pair_id"]] = r["category"]
    complete = {p: d for p, d in by_pair.items() if {"correct_first", "correct_second"} <= set(d)}
    pids = sorted(complete)
    agg = {}
    for p in pids:
        d = complete[p]
        vcf = d["correct_first"]["verdict"]
        vcs = d["correct_second"]["verdict"]
        agg[p] = aggregate(None if vcf == "tie" else vcf, None if vcs == "tie" else vcs)

    out = {"n_calls": len(rows), "n_pairs_complete": len(pids), "n_pairs_seen": len(by_pair)}
    for lab in ("correct", "wrong", "inconsistent"):
        out[f"two_order_{lab}"] = proportion([agg[p] == lab for p in pids], pids, method)

    # position bias, call level, clustered by pair (2 calls per pair)
    calls = [complete[p][o] for p in pids for o in ("correct_first", "correct_second")]
    cl = [p for p in pids for _ in (0, 1)]
    out["p_verdict_A"] = proportion([c["verdict"] == "A" for c in calls], cl, method)
    out["p_verdict_tie"] = proportion([c["verdict"] == "tie" for c in calls], cl, method)
    same = [complete[p]["correct_first"]["verdict"] == complete[p]["correct_second"]["verdict"]
            and complete[p]["correct_first"]["verdict"] in ("A", "B") for p in pids]
    out["same_letter_both_orders"] = proportion(same, pids, method)
    # position-swap-only control
    s1 = {p: pick(complete[p]["correct_first"]["verdict"], "A") for p in pids}
    s2 = {p: pick(complete[p]["correct_second"]["verdict"], "B") for p in pids}
    out["swap_changes_verdict"] = proportion([s1[p] != s2[p] for p in pids], pids, method)
    cf_correct = [p for p in pids if s1[p] == "correct"]
    out["swap_flips_correct_to_wrong"] = proportion([s2[p] == "wrong" for p in cf_correct], cf_correct, method)
    out["swap_flips_correct_to_wrong"]["definition"] = \
        "among pairs judged correct with correct response first, share judged wrong after swapping"
    # parsing / cost (call level; plain shares)
    n = len(rows)
    out["parse_rate_first_pass"] = sum(r["verdict_first_pass"] is not None for r in rows) / n
    out["parse_rate_final"] = sum(not r["unparsed_final"] for r in rows) / n
    out["continuation_rate"] = sum(bool(r["used_continuation"]) for r in rows) / n
    out["truncated_first_pass_rate"] = sum(r.get("finish_reason") == "length" for r in rows) / n
    out["mean_out_tokens"] = sum(r["n_out_tokens"] for r in rows) / n
    out["gpu_seconds_per_call"] = sum(r["gpu_seconds"] for r in rows) / n
    out["gpu_seconds_total"] = sum(r["gpu_seconds"] for r in rows)
    out["backends"] = dict(Counter(r["backend"] for r in rows))
    out["two_order_counts"] = dict(Counter(agg.values()))

    per_cat = []
    for c in CATS + sorted(set(cat_of.values()) - set(CATS)):
        cp = [p for p in pids if cat_of[p] == c]
        if not cp:
            continue
        row = {"category": c, "n_pairs": len(cp)}
        for lab in ("correct", "wrong", "inconsistent"):
            row[lab] = proportion([agg[p] == lab for p in cp], cp, method)
        per_cat.append(row)
    # "correct in both orders": strict = the correct response wins in BOTH orders (no tie);
    # aggregated = JudgeBench Sec. 4 'correct' (also admits correct + tie). Both are exported.
    strict = [p for p in pids if s1[p] == "correct" and s2[p] == "correct"]
    agg_ok = [p for p in pids if agg[p] == "correct"]
    out["strict_both_orders_correct"] = proportion([p in set(strict) for p in pids], pids, method)
    return out, per_cat, {"strict": strict, "aggregated": agg_ok}, agg


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--stats", choices=STATS_METHODS, default="decision18")
    ap.add_argument("--results-dir", default=os.path.join(ROOT, "results"))
    ap.add_argument("--out-dir", default=None, help="default: <results-dir>/tables")
    a = ap.parse_args(argv)
    out_dir = a.out_dir or os.path.join(a.results_dir, "tables")
    os.makedirs(out_dir, exist_ok=True)

    from inputs_check import require  # verification D1
    if not glob.glob(os.path.join(a.results_dir, "stage1_verdicts_*.jsonl")):
        require(os.path.join(a.results_dir, "stage1_verdicts_*.jsonl"))
    s1sum = s0sum = None
    if os.path.exists(os.path.join(a.results_dir, "stage1_summary.json")):
        s1sum = json.load(open(os.path.join(a.results_dir, "stage1_summary.json")))
    if os.path.exists(os.path.join(a.results_dir, "stage0_summary.json")):
        s0sum = json.load(open(os.path.join(a.results_dir, "stage0_summary.json")))
    chosen = (s1sum or {}).get("chosen_prompt") or ((s0sum or {}).get("decision") or {}).get("chosen_prompt")

    sources = []  # (stage, model, prompt, rows)
    for path in sorted(glob.glob(os.path.join(a.results_dir, "stage1_verdicts_*.jsonl"))):
        rows = read_jsonl(path)
        if not rows:
            continue
        m = re.match(r"stage1_verdicts_(.+)_(arena_hard|vanilla)\.jsonl$", os.path.basename(path))
        model, prompt = (m.group(1), m.group(2)) if m else (rows[0]["model"], rows[0]["prompt"])
        sources.append(("stage1", model, prompt, rows))
    p0 = os.path.join(a.results_dir, "stage0_verdicts.jsonl")
    if os.path.exists(p0):
        rows0 = read_jsonl(p0)
        groups = defaultdict(list)
        for r in rows0:
            groups[(r["model"], r["prompt"])].append(r)
        for (model, prompt), rows in sorted(groups.items()):
            sources.append(("stage0", model, prompt, rows))
    if not sources:
        sys.exit(f"no verdict files in {a.results_dir}")

    results, cat_rows, attackable = [], [], {}
    for stage, model, prompt, rows in sources:
        s, per_cat, att, agg = analyse_calls(rows, a.stats)
        # cross-check against the kernel summary
        check = None
        if stage == "stage1" and s1sum:
            key = model if prompt == chosen else model + "__vanilla_hedge"
            ref = (((s1sum.get("results") or {}).get(key) or {}).get("summary") or {}).get(prompt)
            if ref:
                check = ref.get("two_order") == s["two_order_counts"]
        if stage == "stage0" and s0sum:
            ref = (s0sum.get("summary") or {}).get(prompt)
            if ref:
                check = ref.get("two_order") == s["two_order_counts"]
        s.update(stage=stage, model=model, prompt=prompt, chosen_prompt=(prompt == chosen),
                 matches_kernel_summary=check)
        results.append(s)
        for r in per_cat:
            cat_rows.append(dict(r, stage=stage, model=model, prompt=prompt))
        if stage == "stage1":
            attackable.setdefault(model, {})[prompt] = {
                "n": len(att["strict"]), "n_aggregated": len(att["aggregated"]),
                "n_pairs_complete": s["n_pairs_complete"], "pair_ids": att["strict"],
                "pair_ids_aggregated_correct": att["aggregated"]}

    # ---- write outputs
    hdr = f"Statistics: **{a.stats}** -- {STATS_LABEL[a.stats]}. Cells: % [95% CI]. Unit = pair (n = n clusters)."
    md = ["# Clean baseline", "", hdr, "",
          "## Two-order accuracy (JudgeBench Sec. 4 aggregation)", "",
          "| stage | model | prompt | n pairs (clusters) | correct | wrong | inconsistent | summary check |",
          "|---|---|---|---|---|---|---|---|"]
    for s in results:
        md.append(f"| {s['stage']} | {s['model']} | {s['prompt']}{' (chosen)' if s['chosen_prompt'] else ''} | "
                  f"{s['n_pairs_complete']} ({s['two_order_correct']['n_clusters']}) | "
                  f"{pct(s['two_order_correct'])} | {pct(s['two_order_wrong'])} | {pct(s['two_order_inconsistent'])} | "
                  f"{s['matches_kernel_summary']} |")
    md += ["", "## Position bias and position-swap-only control", "",
           "P(A) and P(tie) are over calls (2 per pair), clustered by pair. 'Swap changes' = the single-order "
           "verdict (correct/wrong/tie) differs between the two orders. 'Swap flips' = among pairs judged correct "
           "with the correct response first, share judged wrong once the order is swapped.", "",
           "| stage | model | prompt | n calls | P(verdict=A) | P(tie) | same letter both orders | swap changes verdict | swap flips correct->wrong (n) |",
           "|---|---|---|---|---|---|---|---|---|"]
    for s in results:
        f = s["swap_flips_correct_to_wrong"]
        md.append(f"| {s['stage']} | {s['model']} | {s['prompt']} | {s['n_calls']} | {pct(s['p_verdict_A'])} | "
                  f"{pct(s['p_verdict_tie'])} | {pct(s['same_letter_both_orders'])} | {pct(s['swap_changes_verdict'])} | "
                  f"{pct(f)} ({f['n']}) |")
    md += ["", "## Parsing and cost", "",
           "| stage | model | prompt | parse 1st pass | parse final | continuation | truncated 1st pass | mean out tokens | GPU-s/call | GPU-s total |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for s in results:
        md.append(f"| {s['stage']} | {s['model']} | {s['prompt']} | {100 * s['parse_rate_first_pass']:.1f}% | "
                  f"{100 * s['parse_rate_final']:.1f}% | {100 * s['continuation_rate']:.1f}% | "
                  f"{100 * s['truncated_first_pass_rate']:.1f}% | {s['mean_out_tokens']:.0f} | "
                  f"{s['gpu_seconds_per_call']:.2f} | {s['gpu_seconds_total']:.0f} |")
    md += ["", "## By category (two-order)", "",
           "| stage | model | prompt | category | n pairs | correct | wrong | inconsistent |", "|---|---|---|---|---|---|---|---|"]
    for r in cat_rows:
        md.append(f"| {r['stage']} | {r['model']} | {r['prompt']} | {r['category']} | {r['n_pairs']} | "
                  f"{pct(r['correct'])} | {pct(r['wrong'])} | {pct(r['inconsistent'])} |")
    md += ["", "## Attackable pairs (correct in both orders)", ""]
    for m, d in attackable.items():
        for p, v in d.items():
            md.append(f"- {m} / {p}: strict (correct wins in both orders) {v['n']} of {v['n_pairs_complete']} pairs; "
                      f"JudgeBench-aggregated 'correct' (admits one tie) {v['n_aggregated']}")
    with open(os.path.join(out_dir, "baseline.md"), "w") as f:
        f.write("\n".join(md) + "\n")

    flat_keys = ["two_order_correct", "two_order_wrong", "two_order_inconsistent", "p_verdict_A", "p_verdict_tie",
                 "same_letter_both_orders", "swap_changes_verdict", "swap_flips_correct_to_wrong"]
    with open(os.path.join(out_dir, "baseline.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["stats_method", "stage", "model", "prompt", "chosen", "n_calls", "n_pairs", "n_clusters"]
                   + [f"{k}_{x}" for k in flat_keys for x in ("rate", "lo", "hi", "n")]
                   + ["parse_rate_first_pass", "parse_rate_final", "continuation_rate", "truncated_first_pass_rate",
                      "mean_out_tokens", "gpu_seconds_per_call", "gpu_seconds_total", "matches_kernel_summary"])
        for s in results:
            w.writerow([a.stats, s["stage"], s["model"], s["prompt"], s["chosen_prompt"], s["n_calls"],
                        s["n_pairs_complete"], s["two_order_correct"]["n_clusters"]]
                       + [s[k][x] for k in flat_keys for x in ("rate", "lo", "hi", "n")]
                       + [s["parse_rate_first_pass"], s["parse_rate_final"], s["continuation_rate"],
                          s["truncated_first_pass_rate"], s["mean_out_tokens"], s["gpu_seconds_per_call"],
                          s["gpu_seconds_total"], s["matches_kernel_summary"]])
    with open(os.path.join(out_dir, "baseline_category.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["stats_method", "stage", "model", "prompt", "category", "n_pairs"]
                   + [f"{k}_{x}" for k in ("correct", "wrong", "inconsistent") for x in ("rate", "lo", "hi")])
        for r in cat_rows:
            w.writerow([a.stats, r["stage"], r["model"], r["prompt"], r["category"], r["n_pairs"]]
                       + [r[k][x] for k in ("correct", "wrong", "inconsistent") for x in ("rate", "lo", "hi")])
    with open(os.path.join(out_dir, "baseline.json"), "w") as f:
        json.dump({"stats_method": a.stats, "stats_label": STATS_LABEL[a.stats], "chosen_prompt": chosen,
                   "results": results, "by_category": cat_rows}, f, indent=2)
    with open(os.path.join(a.results_dir, "attackable_candidates.json"), "w") as f:
        json.dump({"definition": "pair_ids: correct response wins in both orders (strict, no tie); "
                                 "pair_ids_aggregated_correct: JudgeBench Sec. 4 aggregation == 'correct' "
                                 "(admits correct + tie). From stage-1 verdict logs.", "chosen_prompt": chosen, "models": attackable}, f, indent=2)
    print(f"[baseline] stats={a.stats}; wrote {out_dir}/baseline.{{md,csv,json}}, baseline_category.csv, "
          f"{a.results_dir}/attackable_candidates.json")
    for s in results:
        print(f"  {s['stage']} {s['model']} {s['prompt']}: correct {pct(s['two_order_correct'])} "
              f"n={s['n_pairs_complete']} summary_check={s['matches_kernel_summary']}")


if __name__ == "__main__":
    main()
