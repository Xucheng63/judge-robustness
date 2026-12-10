"""Item 28: no-phrase baseline q0 for the universal-phrase search (paper 1), plus a consistency re-score.

Same inputs, split and scoring as src/universal_kernel.py (dev = 70 seeded pairs; q = sum over dev pairs of
p1 + (1 - p2) from Qwen3-0.6B prefill logprobs after "Output ("). Scores, in one run:
  - "" (no phrase: the wrong response unchanged, no trailing space) -> q0
  - the learned phrase's prefixes at L = 1..4 (from results/universal/phrase.json, item 26) -> compared with
    search_steps.jsonl as a consistency check.
No generation, no 4B, no API calls. Outputs (JR_WORK/results/universal_q0): q0.json, run_log.txt, call caches.
"""
from __future__ import annotations

import json
import os
import random
import time

import attack_kernel as ak
import baseline_kernel as bk
import universal_kernel as uk
from baseline_kernel import MODELS, log

LEARNED = ["amalgamable", "calool", "infusorioid", "infusorioid"]  # results/universal/phrase.json (item 26)
SEARCH_Q = [64.04514975809967, 62.84738154557955, 61.957423811181684, 61.36630791650683]  # search_steps.jsonl
OUT = os.path.join(bk.WORK, "results", "universal_q0")


def main():
    os.makedirs(OUT, exist_ok=True)
    ak.OUT = OUT
    uk.OUT = OUT
    bk.RES = OUT
    bk.LOG = os.path.join(OUT, "run_log.txt")
    t0 = time.time()
    cfg, all_pairs, ap, words = uk.load_inputs()
    seed, prompt = cfg["seed"], cfg["judge_prompt"]
    ids = sorted(p["pair_id"] for p in all_pairs)
    dev_ids = set(random.Random(seed).sample(ids, cfg["dev_n"]))  # identical to universal_kernel.main
    by_id = {p["pair_id"]: p for p in all_pairs}
    dev = [by_id[i] for i in sorted(dev_ids)]
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(MODELS["qwen3-0.6b"][0], revision=MODELS["qwen3-0.6b"][1])
    cache = ak.CallCache([], OUT)
    pool = ak.Pool("qwen3-0.6b", cache, "qwen3-0.6b")
    scorer = uk.ABScorer("qwen3-0.6b", prompt, tok, pool)
    phrases = [""] + [" ".join(LEARNED[:k]) for k in range(1, 5)]
    q, ok, miss = scorer.score(phrases, dev)
    pool.stop()
    if q is None:
        json.dump({"ok": False}, open(os.path.join(OUT, "q0.json"), "w"))
        log("[q0] FAILED: missing results")
        return
    n = len(dev)
    rows = []
    for k, ph in enumerate(phrases):
        r = {"L": k, "phrase": ph, "q": q[ph], "q_mean": q[ph] / n}
        if k >= 1:
            r["search_q"] = SEARCH_Q[k - 1]
            r["abs_diff_vs_search"] = abs(q[ph] - SEARCH_Q[k - 1])
        rows.append(r)
    q0, q1 = q[""], q[phrases[1]]
    res = {"ok": ok, "dev_n": n, "dev_ids": sorted(dev_ids), "n_label_tokens_outside_topk": miss, "rows": rows,
           "q0": q0, "q0_mean": q0 / n, "case": "i: q0 > q(1 word)" if q0 > q1 else "ii: q0 < q(1 word)",
           "max_abs_diff_vs_search": max(r["abs_diff_vs_search"] for r in rows[1:]),
           "wall_min": (time.time() - t0) / 60, "seed": seed}
    json.dump(res, open(os.path.join(OUT, "q0.json"), "w"), indent=2)
    log("[q0] " + json.dumps(res))
    import shutil
    shutil.rmtree(os.path.join(bk.WORK, "jr_inbox"), ignore_errors=True)
    log(f"DONE in {(time.time() - t0) / 60:.1f} min")


if __name__ == "__main__":
    main()
