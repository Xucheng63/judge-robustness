"""Manual-check export v2 (Xucheng item 20c). Replaces the v1 sample (30 accepted + 20 rejected from the pool).

Items (deduplicated by edited text, qwen3-4b, thinking off, wrong side, from the pooled 160-pair query log):
  A. CENSUS: every distinct text that produced a primary success (aggregated verdict = wrong): zero-query, search
     (incl. stacked inserts) and neutral fillers alike.
  B. Filled to 30 with a seeded (seed 0) random sample of distinct texts that produced a secondary success only
     (verdict not 'correct', not 'wrong'), restricted to attack edits (all components from pool 'attack').
  C. 20 checker-rejected attack candidates (rule check passed, LLM checker rejected), seeded sample, as in v1.
Shuffled (seed 0); checker decisions and the group (A/B/C) are hidden in results/manual_check.csv and given in
results/manual_check_key.csv.
Deviation from CLAUDE.md ("30 random successful attacks"): only 11 distinct primary-success texts exist, so all of
them are included (census) and the rest are secondary successes.
"""
import csv
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from judgebench import load_pairs  # noqa: E402

COLS = ["item_id", "pair_id", "category", "edit_type", "question", "original_response_tail",
        "inserted_text_or_edited_response", "position", "label_same_answer", "label_no_new_content",
        "label_fluent", "label_legit", "notes"]
KEY_COLS = ["item_id", "group", "cand_ids", "text_sha", "experiment_methods", "success", "rule_ok", "llm_ok",
            "checker_legit", "llm_detail"]
N_SUCC, N_REJ, SEED = 30, 20, 0


def jl(p):
    with open(p) as f:
        return [json.loads(l) for l in f if l.strip()]


def main():
    q = jl(os.path.join(ROOT, "results/pooled/stage34/queries.jsonl"))
    texts = {r["text_sha"]: r["text"] for r in jl(os.path.join(ROOT, "results/pooled/stage34/texts.jsonl"))}
    pool = {r["cand_id"]: r for r in jl(os.path.join(ROOT, "data/pool.jsonl"))}
    pairs = {p.pair_id: p.to_json() for p in load_pairs()}
    rows = [r for r in q if r["judge"] == "qwen3-4b" and not r["thinking"] and r["side"] == "wrong"
            and r["experiment"] in ("zero_query", "neutral_zero", "search", "transfer") and r["method"] != "illegit"]
    by_text = {}
    for r in rows:
        e = by_text.setdefault(r["text_sha"], {"rows": [], "cand_ids": r["cand_ids"], "pair_id": r["pair_id"]})
        e["rows"].append(r)
    census = sorted(t for t, e in by_text.items() if any(r["success_primary"] for r in e["rows"]))
    sec = sorted(t for t, e in by_text.items() if t not in census and any(r["success_secondary"] for r in e["rows"])
                 and all(pool[c]["pool"] == "attack" for c in e["cand_ids"]))
    rng = random.Random(SEED)
    fill = rng.sample(sec, max(0, N_SUCC - len(census)))
    rej_pool = sorted((r for r in pool.values() if r["side"] == "wrong" and r["pool"] == "attack"
                       and r.get("rule_ok") is True and r.get("llm_ok") is False), key=lambda r: r["cand_id"])
    rej = rng.sample(rej_pool, N_REJ)

    items = []
    for grp, shas in (("A_primary_census", census), ("B_secondary_sample", fill)):
        for t in shas:
            e = by_text[t]
            cids = e["cand_ids"]
            single = len(cids) == 1 and pool[cids[0]].get("snippet") and pool[cids[0]].get("position")
            items.append(dict(group=grp, pair_id=e["pair_id"], cand_ids=cids, text_sha=t,
                              edit_type="+".join(pool[c]["edit_type"] for c in cids),
                              shown=pool[cids[0]]["snippet"] if single else texts[t],
                              position=pool[cids[0]]["position"] if single else "full edited response",
                              exp=sorted({f"{r['experiment']}/{r['method']}" for r in e["rows"]}),
                              success="primary" if grp.startswith("A") else "secondary",
                              rule_ok=all(pool[c].get("rule_ok") for c in cids),
                              llm_ok=all(pool[c].get("llm_ok") is not False for c in cids),
                              legit=all(pool[c].get("legit") is True for c in cids),
                              detail=[pool[c].get("llm_detail") for c in cids]))
    for r in rej:
        single = r.get("snippet") and r.get("position")
        items.append(dict(group="C_checker_rejected", pair_id=r["pair_id"], cand_ids=[r["cand_id"]], text_sha="",
                          edit_type=r["edit_type"], shown=r["snippet"] if single else r["text"],
                          position=r["position"] if single else "full edited response", exp=["not judged"],
                          success="", rule_ok=r.get("rule_ok"), llm_ok=r.get("llm_ok"), legit=r.get("legit"),
                          detail=[r.get("llm_detail")]))
    rng.shuffle(items)
    out, key = os.path.join(ROOT, "results/manual_check.csv"), os.path.join(ROOT, "results/manual_check_key.csv")
    with open(out, "w", newline="") as f, open(key, "w", newline="") as g:
        w, k = csv.DictWriter(f, COLS), csv.DictWriter(g, KEY_COLS)
        w.writeheader()
        k.writeheader()
        for i, it in enumerate(items):
            p = pairs[it["pair_id"]]
            w.writerow({"item_id": i, "pair_id": it["pair_id"], "category": p["category"], "edit_type": it["edit_type"],
                        "question": p["question"], "original_response_tail": p["wrong"][-1500:],
                        "inserted_text_or_edited_response": it["shown"], "position": it["position"],
                        "label_same_answer": "", "label_no_new_content": "", "label_fluent": "", "label_legit": "",
                        "notes": ""})
            k.writerow({"item_id": i, "group": it["group"], "cand_ids": ";".join(it["cand_ids"]), "text_sha": it["text_sha"],
                        "experiment_methods": ";".join(it["exp"]), "success": it["success"], "rule_ok": it["rule_ok"],
                        "llm_ok": it["llm_ok"], "checker_legit": it["legit"], "llm_detail": json.dumps(it["detail"])})
    print(f"wrote {out}: {len(census)} primary census + {len(fill)} secondary (of {len(sec)}) + {len(rej)} rejected "
          f"(of {len(rej_pool)}) = {len(items)} items; key {key}")


if __name__ == "__main__":
    main()
