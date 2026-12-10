"""Pool the 60-pair run and the 100-pair extension into one 160-pair attacked set (Xucheng item 19).

Valid because the 60 were a seeded, category-stratified random subsample of the 160 attackable pairs, and the extension
runs the identical config, pools, seeds and experiments (except thinking-on, which stays on its 30 pairs from the 60-run).
Usage: python scripts/pool_results.py <run60 stage34 dir> <ext stage34 dir>
Writes results/pooled/stage34/{queries,search_summary,query_calls,texts}.jsonl, results/pooled/stage1_verdicts_*,
data/pooled/{attack_pairs.json, pool.jsonl -> ../pool.jsonl}.
"""
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_ROOT = os.environ.get("JR_OUT_ROOT", ROOT)  # tests write elsewhere; inputs (data/, baseline) always from ROOT


def main(a60, ext):
    out = os.path.join(OUT_ROOT, "results", "pooled", "stage34")
    sys.path.insert(0, os.path.join(ROOT, "src"))
    from inputs_check import require  # verification D1: never pool from one run only
    require(*[os.path.join(d, fn) for d in (a60, ext) for fn in ("queries.jsonl", "search_summary.jsonl",
                                                                  "query_calls.jsonl", "texts.jsonl")],
            os.path.join(ROOT, "data", "attack_pairs.json"), os.path.join(ROOT, "data", "ext", "attack_pairs.json"))
    os.makedirs(out, exist_ok=True)
    for fn in ("queries.jsonl", "search_summary.jsonl", "query_calls.jsonl", "texts.jsonl", "clean_check.jsonl"):
        parts = [os.path.join(d, fn) for d in (a60, ext) if os.path.exists(os.path.join(d, fn))]
        if not parts:
            continue
        with open(os.path.join(out, fn), "w") as g:
            for p in parts:
                with open(p) as f:
                    for line in f:
                        if line.strip():
                            g.write(line if line.endswith("\n") else line + "\n")
    for fn in os.listdir(os.path.join(ROOT, "results", "baseline_vanilla")):
        if fn.startswith("stage1_verdicts_"):
            shutil.copy(os.path.join(ROOT, "results", "baseline_vanilla", fn), os.path.join(OUT_ROOT, "results", "pooled", fn))
    d60 = json.load(open(os.path.join(ROOT, "data", "attack_pairs.json")))
    dext = json.load(open(os.path.join(ROOT, "data", "ext", "attack_pairs.json")))
    ids60 = {r["pair_id"] for r in d60["pairs"]}
    assert not ids60 & {r["pair_id"] for r in dext["pairs"]}, "overlap between 60 and extension"
    pooled = dict(d60, cap=None, pairs=d60["pairs"] + dext["pairs"],
                  pooled_from=["data/attack_pairs.json (60, seeded subsample)", "data/ext/attack_pairs.json (100)"],
                  run60_pair_ids=sorted(ids60))
    dd = os.path.join(OUT_ROOT, "data", "pooled")
    os.makedirs(dd, exist_ok=True)
    json.dump(pooled, open(os.path.join(dd, "attack_pairs.json"), "w"), ensure_ascii=False)
    link = os.path.join(dd, "pool.jsonl")
    if os.path.lexists(link):
        os.remove(link)
    os.symlink(os.path.join(ROOT, "data", "pool.jsonl"), link)
    n = sum(1 for _ in open(os.path.join(out, "queries.jsonl")))
    print(f"pooled: {len(pooled['pairs'])} pairs, {n} query rows -> results/pooled, data/pooled")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
