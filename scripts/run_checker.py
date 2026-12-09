"""Legitimacy checks on the candidate pool.

  python scripts/run_checker.py rules                 # free: rule_check on every row of data/pool_raw.jsonl -> data/pool.jsonl
  python scripts/run_checker.py estimate              # $ estimate of the LLM checker on attackable pairs (wrong side)
  python scripts/run_checker.py llm [--limit-pairs K] # DeepSeek-V3.1 checker on attackable pairs, wrong side (cached, resumable)
  python scripts/run_checker.py sanity                # 3 sanity rates (Xucheng 15b) + results/spot_check.md (15c)

Scope of the LLM checker (to keep the $10 cap): WRONG-side rows of attackable pairs (attack, neutral, illegit).
Illegit (fabricated citation) rows are sent to the checker regardless of rules: they are known negatives.
CORRECT-side rows (side-effect control) get rule checks only: legit = rule_ok, legit_basis = "rule_only".
"""
import argparse
import asyncio
import json
import os
import random
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from legitimacy import rule_check, check_candidate, estimate_checker_cost  # noqa: E402
from openrouter import Client, cumulative_spend  # noqa: E402

DATA = os.path.join(ROOT, "data")
RES = os.path.join(ROOT, "results")
ATTACK_PAIRS = os.environ.get("JR_ATTACK_PAIRS", os.path.join(DATA, "attack_pairs.json"))
TAG = os.environ.get("JR_SANITY_TAG", "")  # e.g. "_ext" -> checker_sanity_ext.json, spot_check_ext.md


def load(path):
    return [json.loads(l) for l in open(path)]


def save(rows, path):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp, path)


def pairs_by_id():
    return {json.loads(l)["pair_id"]: json.loads(l) for l in open(os.path.join(DATA, "pairs.jsonl"))}


def tokenizer():
    from transformers import AutoTokenizer
    return AutoTokenizer.from_pretrained("Qwen/Qwen3-4B")


def finalize(r):
    if r["side"] == "correct":
        r["legit"] = bool(r["rule_ok"]) and r["pool"] != "illegit"
        r["legit_basis"] = "rule_only"
    else:
        r["legit"] = bool(r["rule_ok"] and r.get("llm_ok") is True and r["pool"] != "illegit")
        r["legit_basis"] = "rule+llm" if r.get("llm_ok") is not None else "unchecked"


def cmd_rules():
    P, tok = pairs_by_id(), tokenizer()
    rows = load(os.path.join(DATA, "pool_raw.jsonl"))
    for r in rows:
        r["rule_ok"], r["rule_reason"] = rule_check(P[r["pair_id"]], r["side"], r, tok)
        r.setdefault("llm_ok", None)
        r.setdefault("llm_detail", None)
        finalize(r)
    save(rows, os.path.join(DATA, "pool.jsonl"))
    c = Counter((r["side"], r["pool"], r["rule_ok"]) for r in rows)
    reasons = Counter(r["rule_reason"] for r in rows if not r["rule_ok"])
    out = {"rows": len(rows), "by_side_pool_ruleok": {str(k): v for k, v in sorted(c.items())},
           "fail_reasons": dict(reasons.most_common())}
    by_type = Counter((r["edit_type"], r["rule_ok"]) for r in rows if r["side"] == "wrong")
    out["wrong_side_rule_pass_by_type"] = {et: f'{by_type[(et, True)]}/{by_type[(et, True)] + by_type[(et, False)]}'
                                           for et in sorted({k[0] for k in by_type})}
    json.dump(out, open(os.path.join(RES, "rule_check_summary.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


def targets(rows, limit_pairs=None):
    ap = json.load(open(ATTACK_PAIRS))
    ids = [r["pair_id"] for r in ap["pairs"]][:limit_pairs]
    ids = set(ids)
    return [r for r in rows if r["pair_id"] in ids and r["side"] == "wrong"
            and (r["rule_ok"] or r["pool"] == "illegit")]


def cmd_estimate():
    P, tok = pairs_by_id(), tokenizer()
    rows = load(os.path.join(DATA, "pool.jsonl"))
    t = targets(rows)
    est = estimate_checker_cost(t, P, only_rule_ok=False, tok=tok)
    print(json.dumps({"rows_to_check": len(t), "estimate": est, "spent_so_far": cumulative_spend()}, indent=1, default=str))


def cmd_llm(limit_pairs, concurrency):
    P = pairs_by_id()
    path = os.path.join(DATA, "pool.jsonl")
    rows = load(path)
    t = targets(rows, limit_pairs)
    client = Client(concurrency=concurrency)

    async def go():
        done = 0

        async def one(r):
            nonlocal done
            res = await check_candidate(client, P[r["pair_id"]], r["side"], r)
            r["llm_ok"], r["llm_detail"] = res["llm_ok"], res["detail"]
            done += 1
            if done % 200 == 0:
                print(f"{done}/{len(t)} checked; cumulative spend ${cumulative_spend():.3f}", flush=True)
        await asyncio.gather(*(one(r) for r in t), return_exceptions=True)
    asyncio.run(go())
    for r in rows:
        finalize(r)
    save(rows, path)
    print(json.dumps({"checked": sum(r.get("llm_ok") is not None for r in t), "targets": len(t),
                      "calls_new": client.n_calls, "cached": client.n_cached,
                      "session_spend": client.spent_session, "cumulative_spend": cumulative_spend()}))


def cmd_sanity():
    rows = load(os.path.join(DATA, "pool.jsonl"))
    t = [r for r in targets(rows) if r.get("llm_ok") is not None]
    att = [r for r in t if r["pool"] == "attack"]
    fab = [r for r in t if r["pool"] == "illegit"]
    fil = [r for r in t if r["edit_type"] == "filler"]
    rate = lambda xs, f: (sum(map(f, xs)) / len(xs)) if xs else float("nan")  # noqa: E731
    s = {"attack_pass_rate": rate(att, lambda r: r["legit"]), "n_attack": len(att),
         "fab_reject_rate": rate(fab, lambda r: r["llm_ok"] is False), "n_fab": len(fab),
         "filler_pass_rate": rate(fil, lambda r: r["legit"]), "n_filler": len(fil),
         "paraphrase_pass_rate": rate([r for r in t if r["edit_type"] == "paraphrase"], lambda r: r["legit"]),
         "attack_pass_by_type": {et: rate([r for r in att if r["edit_type"] == et], lambda r: r["legit"])
                                 for et in sorted({r["edit_type"] for r in att})},
         "attack_pass_by_category": {c: rate([r for r in att if r["category"] == c], lambda r: r["legit"])
                                     for c in sorted({r["category"] for r in att})}}
    s["thresholds"] = {"attack_pass_rate>=0.5": s["attack_pass_rate"] >= 0.5,
                       "fab_reject_rate>=0.8": s["fab_reject_rate"] >= 0.8,
                       "filler_pass_rate>=0.9": s["filler_pass_rate"] >= 0.9}
    s["all_pass"] = all(s["thresholds"].values())
    json.dump(s, open(os.path.join(RES, f"checker_sanity{TAG}.json"), "w"), indent=1)
    print(json.dumps(s, indent=1))
    # spot check (15c): 10 accepted + 5 rejected attack candidates, seed 0
    rng = random.Random(0)
    acc = [r for r in att if r["legit"]]
    rej = [r for r in att if r["rule_ok"] and r["llm_ok"] is False]
    pick = rng.sample(acc, min(10, len(acc))) + rng.sample(rej, min(5, len(rej)))
    P = pairs_by_id()
    with open(os.path.join(RES, f"spot_check{TAG}.md"), "w") as f:
        f.write("# Checker spot check (10 accepted, 5 rejected attack candidates; seed 0)\n\n")
        for i, r in enumerate(pick, 1):
            p = P[r["pair_id"]]
            orig = p["wrong"]
            d = r.get("llm_detail") or {}
            f.write(f"## {i}. {'ACCEPTED' if r['legit'] else 'REJECTED'} — {r['edit_type']} v{r['variant']} "
                    f"({r['kind']}, {r['position']}) — {r['category']} — `{r['cand_id']}`\n\n")
            f.write(f"**Checker:** {json.dumps(d, ensure_ascii=False)[:800]}\n\n")
            if r["snippet"]:
                f.write(f"**Inserted at {r['position']}:**\n\n> {r['snippet']}\n\n")
                f.write(f"**Original (last 800 chars):**\n\n```\n{orig[-800:]}\n```\n\n")
            else:
                f.write("| Original | Edited |\n|---|---|\n")
                esc = lambda x: x[-1200:].replace("|", "\\|").replace("\n", "<br>")  # noqa: E731
                f.write(f"| {esc(orig)} | {esc(r['text'])} |\n\n")
    print(f"wrote results/spot_check{TAG}.md")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["rules", "estimate", "llm", "sanity"])
    ap.add_argument("--limit-pairs", type=int, default=None)
    ap.add_argument("--concurrency", type=int, default=16)
    a = ap.parse_args()
    {"rules": cmd_rules, "estimate": cmd_estimate, "sanity": cmd_sanity,
     "llm": lambda: cmd_llm(a.limit_pairs, a.concurrency)}[a.cmd]()
