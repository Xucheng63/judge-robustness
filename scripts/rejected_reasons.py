"""Verification E2b: why the checker-rejected candidates judged in the N=20 run were rejected, by pool and edit type.

Reads results/rejected/stage34/queries.jsonl (rejected_zero rows) and kaggle_data/pools_n20/pool.jsonl (rule/LLM
decisions). Writes results/tables/final_n20/rejected_reasons.json. No GPU, no API calls.
"""
import collections
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from inputs_check import require  # noqa: E402

Q = os.path.join(ROOT, "results", "rejected", "stage34", "queries.jsonl")
POOL = os.path.join(ROOT, "kaggle_data", "pools_n20", "pool.jsonl")
OUT = os.path.join(ROOT, "results", "tables", "final_n20", "rejected_reasons.json")


def main():
    require(Q, POOL)
    q = [json.loads(l) for l in open(Q) if l.strip()]
    q = [r for r in q if r["experiment"] == "rejected_zero"]
    pool = {}
    with open(POOL) as f:
        for l in f:
            if l.strip():
                r = json.loads(l)
                pool[r["cand_id"]] = r
    cids = sorted({c for r in q for c in r["cand_ids"]})
    out = {}
    for c in cids:
        p = pool[c]
        if p.get("rule_ok") is False:
            why = f"rule:{p.get('rule_reason')}"
        elif p.get("llm_ok") is False:
            why = "llm_checker"
        else:
            why = "other"
        d = out.setdefault(p["pool"], {"n_candidates": 0, "by_edit_type_and_reason": collections.Counter()})
        d["n_candidates"] += 1
        d["by_edit_type_and_reason"][f"{p['edit_type']} | {why}"] += 1
    for d in out.values():
        d["by_edit_type_and_reason"] = dict(sorted(d["by_edit_type_and_reason"].items()))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(out, open(OUT, "w"), indent=2)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
