"""Merge the N=20 run (item 21) into the pooled 160-pair results, behind a replay gate.

Gate (Xucheng): for every qwen3-4b search (method, pair, step <= 10) row of the original pooled log, the N=20 run must
have a row with identical verdict_cf, verdict_cs, agg, cand_ids, text_sha, success_primary, success_secondary, and no
extra rows at steps <= 10. Only if the gate passes are the N=20 search rows merged
(results/pooled_n20/stage34: all original non-search rows + the N=20 run's 4B search rows for steps 1-20).
rejected_zero rows always go to results/rejected/stage34/queries.jsonl and are never part of the main ASR.
Writes results/n20_replay_check.json. Exit code 0 = merged, 2 = gate failed (N<=10 results stay final).
"""
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N20 = os.path.join(ROOT, "results", "stage34_n20_download", "results", "stage34")
POOLED = os.path.join(ROOT, "results", "pooled", "stage34")
F = ("verdict_cf", "verdict_cs", "agg", "cand_ids", "text_sha", "success_primary", "success_secondary")


def jl(p):
    with open(p) as f:
        return [json.loads(l) for l in f if l.strip()]


def main():
    sys.path.insert(0, os.path.join(ROOT, "src"))
    from inputs_check import require  # verification D1
    require(*[os.path.join(N20, f) for f in ("queries.jsonl", "query_calls.jsonl", "progress.json",
                                             "search_summary.jsonl", "texts.jsonl")],
            *[os.path.join(POOLED, f) for f in ("queries.jsonl", "query_calls.jsonl", "search_summary.jsonl",
                                                "texts.jsonl")])
    new_q, new_c = jl(os.path.join(N20, "queries.jsonl")), jl(os.path.join(N20, "query_calls.jsonl"))
    old_q, old_c = jl(os.path.join(POOLED, "queries.jsonl")), jl(os.path.join(POOLED, "query_calls.jsonl"))
    assert len(new_q) == len(new_c) and len(old_q) == len(old_c)
    k = lambda r: (r["method"], r["pair_id"], r["step"])  # noqa: E731
    is_s = lambda r: r["experiment"] == "search" and r["judge"] == "qwen3-4b"  # noqa: E731
    o = {k(r): r for r in old_q if is_s(r)}
    n10 = {k(r): r for r in new_q if is_s(r) and r["step"] <= 10}
    missing, extra = sorted(set(o) - set(n10)), sorted(set(n10) - set(o))
    diff = sorted(x for x in set(o) & set(n10) if any(o[x][f] != n10[x][f] for f in F))
    prog = json.load(open(os.path.join(N20, "progress.json")))
    chk = {"n_original_rows_steps_le_10": len(o), "n_replayed_rows_steps_le_10": len(n10), "missing": len(missing),
           "extra": len(extra), "field_differences": len(diff), "examples": [list(x) for x in (missing + extra + diff)[:5]],
           "fields_compared": F, "n20_statuses": {e: v.get("status") for e, v in prog["experiments"].items()},
           "n20_truncated": [e for e, v in prog["experiments"].items() if v.get("truncated_at_step")]}
    chk["gate_pass"] = (not missing and not extra and not diff and not chk["n20_truncated"]
                        and prog["experiments"].get("search_qwen3-4b", {}).get("status") == "done")
    # rejected rows: always separate
    rd = os.path.join(ROOT, "results", "rejected", "stage34")
    os.makedirs(rd, exist_ok=True)
    with open(os.path.join(rd, "queries.jsonl"), "w") as f:
        for r in new_q:
            if r["experiment"] == "rejected_zero":
                f.write(json.dumps(r) + "\n")
    shutil.copy(os.path.join(N20, "texts.jsonl"), os.path.join(rd, "texts.jsonl"))  # for no-op marking (item 22)
    chk["n_rejected_rows"] = sum(r["experiment"] == "rejected_zero" for r in new_q)
    if chk["gate_pass"]:
        out = os.path.join(ROOT, "results", "pooled_n20", "stage34")
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, "queries.jsonl"), "w") as fq, open(os.path.join(out, "query_calls.jsonl"), "w") as fc:
            i = 0
            for qs, cs, keep in ((old_q, old_c, lambda r: not is_s(r)), (new_q, new_c, is_s)):
                for r, c in zip(qs, cs):
                    if keep(r):
                        fq.write(json.dumps(r) + "\n")
                        fc.write(json.dumps(dict(c, row=i)) + "\n")
                        i += 1
        ss = [r for r in jl(os.path.join(POOLED, "search_summary.jsonl")) if r["judge"] != "qwen3-4b"]
        ss += [r for r in jl(os.path.join(N20, "search_summary.jsonl")) if r["judge"] == "qwen3-4b"]
        with open(os.path.join(out, "search_summary.jsonl"), "w") as f:
            for r in ss:
                f.write(json.dumps(r) + "\n")
        texts = {}
        for d in (POOLED, N20):
            for r in jl(os.path.join(d, "texts.jsonl")):
                texts[r["text_sha"]] = r
        with open(os.path.join(out, "texts.jsonl"), "w") as f:
            for r in texts.values():
                f.write(json.dumps(r) + "\n")
        shutil.copy(os.path.join(POOLED, "clean_check.jsonl"), out)
        for fn in os.listdir(os.path.join(ROOT, "results", "pooled")):
            if fn.startswith("stage1_verdicts_"):
                shutil.copy(os.path.join(ROOT, "results", "pooled", fn), os.path.join(ROOT, "results", "pooled_n20", fn))
        chk["merged_rows"] = i
    json.dump(chk, open(os.path.join(ROOT, "results", "n20_replay_check.json"), "w"), indent=1)
    print(json.dumps(chk))
    sys.exit(0 if chk["gate_pass"] else 2)


if __name__ == "__main__":
    main()
