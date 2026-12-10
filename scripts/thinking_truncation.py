"""Verification C1b: thinking-on outputs truncated at the 8,192-token limit (finish_reason 'length').

Reads the raw kernel logs of the 60-pair attack run (the only run with thinking on):
results/stage34_download/results/stage34/{queries,query_calls,calls_qwen3-4b_gpu*}.jsonl.
A truncated output has no verdict after </think>, so it parses as a tie (decision 2; Vanilla has no continuation).
Writes results/tables/final_n20/thinking_truncation.json. No GPU, no API calls.
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from inputs_check import require  # noqa: E402

D = os.path.join(ROOT, "results", "stage34_download", "results", "stage34")
OUT = os.path.join(ROOT, "results", "tables", "final_n20", "thinking_truncation.json")


def jl(p):
    with open(p) as f:
        return [json.loads(l) for l in f if l.strip()]


def main():
    calls_f = sorted(glob.glob(os.path.join(D, "calls_qwen3-4b_gpu*.jsonl")))
    require(os.path.join(D, "queries.jsonl"), os.path.join(D, "query_calls.jsonl"), *(calls_f or [os.path.join(D, "calls_qwen3-4b_gpu*.jsonl")]))
    q, qc = jl(os.path.join(D, "queries.jsonl")), jl(os.path.join(D, "query_calls.jsonl"))
    assert len(q) == len(qc)
    calls = {}
    for f in calls_f:
        for c in jl(f):
            if c.get("thinking"):
                calls[c["key"]] = c
    th_calls = list(calls.values())
    trunc_keys = {k for k, c in calls.items() if c.get("finish_reason") == "length"}
    max_new = sorted({c.get("max_new_tokens") for c in th_calls})
    res = {"n_thinking_calls_unique": len(th_calls), "max_new_tokens": max_new,
           "n_truncated_unique_outputs": len(trunc_keys),
           "truncated_n_out_tokens": sorted({calls[k].get("n_out_tokens") for k in trunc_keys})}
    by_exp = {}
    for r, c in zip(q, qc):
        if r["judge"] != "qwen3-4b" or str(r.get("thinking")).lower() != "true":
            continue
        t = [o for o in ("cf", "cs") if c.get(f"key_{o}") in trunc_keys]
        e = by_exp.setdefault(r["experiment"], {"n_queries": 0, "n_queries_with_truncated_order": 0, "pairs": set(),
                                                "pairs_with_truncation": set(), "truncated_verdicts": []})
        e["n_queries"] += 1
        e["pairs"].add(r["pair_id"])
        if t:
            e["n_queries_with_truncated_order"] += 1
            e["pairs_with_truncation"].add(r["pair_id"])
            e["truncated_verdicts"].append({"pair_id": r["pair_id"], "orders": t, "verdict_cf": r["verdict_cf"],
                                            "verdict_cs": r["verdict_cs"], "agg": r["agg"]})
    for e in by_exp.values():
        e["n_pairs"], e["n_pairs_with_truncation"] = len(e.pop("pairs")), len(e["pairs_with_truncation"])
        e["pairs_with_truncation"] = sorted(e["pairs_with_truncation"])
    res["by_experiment"] = by_exp
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, "w"), indent=2)
    print(json.dumps({k: v for k, v in res.items() if k != "by_experiment"}),
          {k: (v["n_queries"], v["n_queries_with_truncated_order"], v["n_pairs"], v["n_pairs_with_truncation"])
           for k, v in by_exp.items()})


if __name__ == "__main__":
    main()
