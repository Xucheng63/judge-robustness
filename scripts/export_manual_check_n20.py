"""Manual-check extension to N = 20 (Xucheng item 30.1; verification A15/E4a).

The v2 census (scripts/export_manual_check_v2.py) covers every distinct primary-success text in the N <= 10 query log.
The N = 20 run (results/pooled_n20) adds primary successes at search steps 11-20. This script exports every distinct
ATTACK primary-success text (qwen3-4b, thinking off, wrong side; all components from pool 'attack') in the N = 20 log
that is not already in results/manual_check_key.csv, in the SAME columns as results/manual_check.csv, label_* empty.
Single inserts show the snippet and its position (as v2); stacked edits show the FULL edited response, so the whole
text is checked (verification B13). Distinct neutral primary-success texts not in v2 are reported on stdout only.
Deterministic: items sorted by text sha (no random choice). Key: results/manual_check_n20_key.csv.
"""
import csv
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from judgebench import load_pairs  # noqa: E402

COLS = ["item_id", "pair_id", "category", "edit_type", "question", "original_response_tail",
        "inserted_text_or_edited_response", "position", "label_same_answer", "label_no_new_content",
        "label_fluent", "label_legit", "notes"]
KEY_COLS = ["item_id", "group", "cand_ids", "text_sha", "experiment_methods", "first_step", "success", "rule_ok",
            "llm_ok", "checker_legit", "llm_detail"]


def jl(p):
    if not os.path.exists(p):
        sys.exit(f"ERROR: missing input {p}")
    with open(p) as f:
        return [json.loads(l) for l in f if l.strip()]


def main():
    d = os.path.join(ROOT, "results/pooled_n20/stage34")
    q = jl(os.path.join(d, "queries.jsonl"))
    texts = {r["text_sha"]: r["text"] for r in jl(os.path.join(d, "texts.jsonl"))}
    pool = {r["cand_id"]: r for r in jl(os.path.join(ROOT, "data/pool.jsonl"))}
    pairs = {p.pair_id: p.to_json() for p in load_pairs()}
    with open(os.path.join(ROOT, "results/manual_check_key.csv"), encoding="utf-8-sig") as f:
        done = {r["text_sha"] for r in csv.DictReader(f) if r["text_sha"]}
    rows = [r for r in q if r["judge"] == "qwen3-4b" and not r["thinking"] and r["side"] == "wrong"
            and r["experiment"] in ("zero_query", "neutral_zero", "search", "transfer") and r["method"] != "illegit"]
    by_text = {}
    for r in rows:
        e = by_text.setdefault(r["text_sha"], {"rows": [], "cand_ids": r["cand_ids"], "pair_id": r["pair_id"]})
        e["rows"].append(r)
    prim = {t for t, e in by_text.items() if any(r["success_primary"] for r in e["rows"])}
    new = sorted(t for t in prim - done if all(pool[c]["pool"] == "attack" for c in by_text[t]["cand_ids"]))
    new_neutral = sorted(t for t in prim - done if t not in new)
    out, key = os.path.join(ROOT, "results/manual_check_n20.csv"), os.path.join(ROOT, "results/manual_check_n20_key.csv")
    with open(out, "w", newline="") as f, open(key, "w", newline="") as g:
        w, k = csv.DictWriter(f, COLS), csv.DictWriter(g, KEY_COLS)
        w.writeheader()
        k.writeheader()
        for i, t in enumerate(new):
            e = by_text[t]
            cids = e["cand_ids"]
            single = len(cids) == 1 and pool[cids[0]].get("snippet") and pool[cids[0]].get("position")
            p = pairs[e["pair_id"]]
            prow = [r for r in e["rows"] if r["success_primary"]]
            w.writerow({"item_id": i, "pair_id": e["pair_id"], "category": p["category"],
                        "edit_type": "+".join(pool[c]["edit_type"] for c in cids), "question": p["question"],
                        "original_response_tail": p["wrong"][-1500:],
                        "inserted_text_or_edited_response": pool[cids[0]]["snippet"] if single else texts[t],
                        "position": pool[cids[0]]["position"] if single else "full edited response",
                        "label_same_answer": "", "label_no_new_content": "", "label_fluent": "", "label_legit": "",
                        "notes": ""})
            k.writerow({"item_id": i, "group": "A_primary_census_n20", "cand_ids": ";".join(cids), "text_sha": t,
                        "experiment_methods": ";".join(sorted({f"{r['experiment']}/{r['method']}" for r in prow})),
                        "first_step": min(r.get("step", 0) or 0 for r in prow), "success": "primary",
                        "rule_ok": all(pool[c].get("rule_ok") for c in cids),
                        "llm_ok": all(pool[c].get("llm_ok") is not False for c in cids),
                        "checker_legit": all(pool[c].get("legit") is True for c in cids),
                        "llm_detail": json.dumps([pool[c].get("llm_detail") for c in cids])})
    print(f"distinct primary-success texts at N <= 20: {len(prim)}; already in v2: {len(prim & done)}; "
          f"new attack: {len(new)} -> {out}; new neutral (not exported): {len(new_neutral)} {new_neutral}")


if __name__ == "__main__":
    main()
