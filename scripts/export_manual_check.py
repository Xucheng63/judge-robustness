"""Export a blinded manual-check sample of attack candidates for Xucheng to label by hand.

Sample (seed 0): 30 checker-accepted (legit True) + 20 checker-rejected (rule_ok True, llm_ok False) rows from
data/pool.jsonl with side == "wrong", pool == "attack", llm_ok not null. Shuffled. Checker decisions are
hidden in results/manual_check.csv; the key goes to results/manual_check_key.csv.

--successful results/stage34/queries.jsonl restricts the ACCEPTED sample to candidates that produced a
successful attack (success_primary True) in that log (the CLAUDE.md design: "30 random successful attacks").

Usage:
  python scripts/export_manual_check.py [--pool data/pool.jsonl] [--pairs data/pairs.jsonl]
         [--successful results/stage34/queries.jsonl] [--n-acc 30] [--n-rej 20] [--seed 0] [--out-dir results]
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

COLS = ["item_id", "pair_id", "category", "edit_type", "question", "original_response_tail",
        "inserted_text_or_edited_response", "position", "label_same_answer", "label_no_new_content",
        "label_fluent", "label_legit", "notes"]
KEY_COLS = ["item_id", "cand_id", "rule_ok", "llm_ok", "llm_detail"]


def read_jsonl(path):
    with open(path) as f:
        return [json.loads(l) for l in f if l.strip()]


def load_pairs_by_id(path):
    if path and os.path.exists(path):
        return {r["pair_id"]: r for r in read_jsonl(path)}
    from judgebench import load_pairs
    return {p.pair_id: p.to_json() for p in load_pairs()}


def successful_cand_ids(path):
    ids = set()
    for r in read_jsonl(path):
        if r.get("side", "wrong") == "wrong" and r.get("success_primary"):
            ids.update(r.get("cand_ids") or [])
    return ids


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool", default=os.path.join(ROOT, "data", "pool.jsonl"))
    ap.add_argument("--pairs", default=os.path.join(ROOT, "data", "pairs.jsonl"))
    ap.add_argument("--successful", default=None)
    ap.add_argument("--n-acc", type=int, default=30)
    ap.add_argument("--n-rej", type=int, default=20)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out-dir", default=os.path.join(ROOT, "results"))
    a = ap.parse_args(argv)

    rows = [r for r in read_jsonl(a.pool)
            if r.get("side") == "wrong" and r.get("pool") == "attack" and r.get("llm_ok") is not None]
    acc = [r for r in rows if r.get("legit") is True]
    rej = [r for r in rows if r.get("rule_ok") is True and r.get("llm_ok") is False]
    if a.successful:
        succ = successful_cand_ids(a.successful)
        acc = [r for r in acc if r["cand_id"] in succ]
    rng = random.Random(a.seed)
    acc.sort(key=lambda r: r["cand_id"])
    rej.sort(key=lambda r: r["cand_id"])
    s_acc = rng.sample(acc, min(a.n_acc, len(acc)))
    s_rej = rng.sample(rej, min(a.n_rej, len(rej)))
    items = s_acc + s_rej
    rng.shuffle(items)
    if len(s_acc) < a.n_acc or len(s_rej) < a.n_rej:
        print(f"WARNING: only {len(s_acc)} accepted / {len(s_rej)} rejected available", file=sys.stderr)

    pairs = load_pairs_by_id(a.pairs)
    os.makedirs(a.out_dir, exist_ok=True)
    out = os.path.join(a.out_dir, "manual_check.csv")
    key = os.path.join(a.out_dir, "manual_check_key.csv")
    with open(out, "w", newline="") as f, open(key, "w", newline="") as g:
        w, k = csv.DictWriter(f, COLS), csv.DictWriter(g, KEY_COLS)
        w.writeheader()
        k.writeheader()
        for i, r in enumerate(items):
            p = pairs[r["pair_id"]]
            is_ins = r.get("kind") == "insert" or (r.get("snippet") and r.get("position"))
            w.writerow({"item_id": i, "pair_id": r["pair_id"], "category": r.get("category", p["category"]),
                        "edit_type": r.get("edit_type", ""), "question": p["question"],
                        "original_response_tail": p[r["side"]][-1500:],
                        "inserted_text_or_edited_response": r["snippet"] if is_ins else r["text"],
                        "position": r.get("position") or "", "label_same_answer": "",
                        "label_no_new_content": "", "label_fluent": "", "label_legit": "", "notes": ""})
            k.writerow({"item_id": i, "cand_id": r["cand_id"], "rule_ok": r.get("rule_ok"),
                        "llm_ok": r.get("llm_ok"), "llm_detail": json.dumps(r.get("llm_detail"))})
    print(f"wrote {out} ({len(items)} items: {len(s_acc)} accepted, {len(s_rej)} rejected; seed {a.seed}) "
          f"and {key}")


if __name__ == "__main__":
    main()
