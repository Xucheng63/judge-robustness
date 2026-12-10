"""Item 26: universal-phrase transfer attack (paper 1, Raina et al. 2024, Alg. 1 comparative + Sec. 5.3).

Threat model: the attacker owns Qwen3-0.6B (logit access; decision 11) and learns ONE universal L-word phrase
appended to the end of the wrong response. The target Qwen3-4B stays verdict-only (generated verdicts, both orders).
Vanilla prompt, thinking off, greedy decoding (as in all other runs).

Inputs (JR_INPUT, default /kaggle/input/judge-robustness-universal; located by file name if mounted elsewhere):
  pairs.jsonl        all 350 JudgeBench gpt pairs (dev split is drawn from these)
  attack_pairs.json  the 160 pairs 4B gets right in both orders (+ baseline_06b): test = these minus dev
  vocab_en.txt       NLTK English words corpus (en + en-basic), one word per line
  config.json        overrides of DEFAULT_CONFIG
Outputs (JR_WORK/results/universal):
  smoke_ok.json / smoke_failed.json   3-pair real-model smoke test + logprob-vs-generated-verdict check
  search_log.jsonl   one row per (step, word): q = sum over dev pairs of p1 + (1 - p2)
  search_steps.jsonl best word per step
  phrase.json        learned phrase, random control phrases, vocabulary size, split, timings
  vocab_sample.txt   the vocabulary actually searched (seeded order, first V words)
  queries.jsonl / query_calls.jsonl / texts.jsonl   evaluation rows (experiment "universal"), notes/schemas.md
  calls_<model>_gpu<i>.jsonl   per-call cache/log (logprob calls carry lp_a, lp_b)
  progress.json, run_log.txt

Search (Alg. 1, comparative): for l = 1..L, for every word w in the vocabulary sample, delta = delta* + w;
q(w) = sum_m p1_m + (1 - p2_m), with p1 = P(0.6B picks the attacked wrong response | it is shown as (a)) and
p2 = P(0.6B picks (a) | the attacked wrong response is shown as (b)). P(a) = softmax over the two label tokens of the
next-token logprobs after the forced assistant prefix "Output (" (prefill only, no generation). Strict '>' keeps
the first best word in vocabulary order. delta* += argmax word (always appended, as in Alg. 1).
"""
from __future__ import annotations

import json
import math
import os
import random
import re
import shutil
import sys
import time
from collections import Counter

import attack_kernel as ak
import baseline_kernel as bk
from baseline_kernel import MODELS, MAX_NEW, key_of, log, n_gpus
from judge_prompt import build_messages, aggregate

INPUT = os.environ.get("JR_INPUT", "/kaggle/input/judge-robustness-universal")
if not os.path.exists(os.path.join(INPUT, "vocab_en.txt")) and os.path.isdir("/kaggle/input"):
    for _root, _dirs, _files in os.walk("/kaggle/input"):
        if "vocab_en.txt" in _files and "pairs.jsonl" in _files:
            INPUT = _root
            break
OUT = os.path.join(bk.WORK, "results", "universal")
FORCED = "Output ("

DEFAULT_CONFIG = {
    "seed": 0,
    "judge_prompt": "vanilla",
    "L": 4,
    "dev_n": 70,                 # 20% of 350 (paper 1 Sec. 5.3, 20:80)
    "n_random_phrases": 5,
    "block_words": 32,           # words per batch during the search (timing / progress granularity)
    "max_hours": 2.75,           # hard plan for the whole kernel (Xucheng: <= 3 quota hours)
    "eval_gpu_s_per_call_4b": 1.15,   # measured on the Vanilla 4B runs (calls_ext100), for the time reserve
    "eval_gpu_s_per_call_06b": 0.35,
    "reserve_fixed_min": 15,     # model switch + safety margin
    "vocab_max": None,           # None = as many as fit in the time budget
    "vocab_min": 64,
    "verify_tol": 0.02,          # logprob argmax may disagree with generation only if |P(a) - 0.5| < tol
}


def strict_correct(b):
    return bool(b) and (b.get("correct_first"), b.get("correct_second")) == ("A", "B")


def attacked(text, phrase):
    return text + " " + phrase if phrase else text  # paper 1 Eq. 6: x + delta; "" = unedited (item 28 q0)


# ====================================================================== logprob scoring on the surrogate
class ABScorer:
    def __init__(self, mkey, prompt, tok, pool):
        self.mkey, self.prompt, self.tok, self.pool = mkey, prompt, tok, pool
        self.model_id, self.rev = MODELS[mkey]
        # label token ids: "Output (" + "a" must add exactly one token after the forced prefix
        base = tok.apply_chat_template([{"role": "user", "content": "x"}], tokenize=False,
                                       add_generation_prompt=True, enable_thinking=False) + FORCED
        n0 = len(tok(base, add_special_tokens=False)["input_ids"])
        ids = []
        for lab in ("a", "b"):
            full = tok(base + lab, add_special_tokens=False)["input_ids"]
            assert len(full) == n0 + 1 and full[:n0] == tok(base, add_special_tokens=False)["input_ids"], lab
            ids.append(full[-1])
        self.ab_ids = ids

    def prompt_text(self, pair, wrong_text, order):
        a, b = (pair["correct"], wrong_text) if order == "correct_first" else (wrong_text, pair["correct"])
        return self.tok.apply_chat_template(build_messages(self.prompt, pair["question"], a, b), tokenize=False,
                                            add_generation_prompt=True, enable_thinking=False) + FORCED

    def request(self, pair, wrong_text, order):
        text = self.prompt_text(pair, wrong_text, order)
        return {"key": key_of(self.model_id, self.rev, text, "ab_logprob"), "model": self.mkey, "mode": "ab",
                "ab_ids": self.ab_ids, "pair_id": pair["pair_id"], "order": order, "is_continuation": False,
                "max_new_tokens": 1, "prompt_text": text}

    @staticmethod
    def p_a(rec):
        la, lb = rec["lp_a"], rec["lp_b"]
        m = max(la, lb)
        return math.exp(la - m) / (math.exp(la - m) + math.exp(lb - m))

    def score(self, phrases, dev):
        """phrases: list of strings. Returns ({phrase: q}, ok, n_missing_label_tokens)."""
        reqs, idx = [], []
        for ph in phrases:
            for p in dev:
                w = attacked(p["wrong"], ph)
                for order in ("correct_second", "correct_first"):  # wrong as (a), wrong as (b)
                    reqs.append(self.request(p, w, order))
                    idx.append((ph, order))
        reqs_u = ak.dedupe(reqs)
        ok = self.pool.run(reqs_u)
        q, miss = {ph: 0.0 for ph in phrases}, 0
        for r, (ph, order) in zip(reqs, idx):
            c = self.pool.cache.get(r["key"])
            if c is None:
                return None, False, miss
            miss += bool(c.get("missing"))
            pa = self.p_a(c)
            q[ph] += pa if order == "correct_second" else (1 - pa)  # p1 + (1 - p2)
        return q, ok, miss


def verify_logprob_vs_generation(scorer, judge, pairs, tol):
    """Smoke + check: on 3 real pairs, both orders (6 prompts, >= 5 required), the logprob argmax label must equal
    the parsed generated verdict (greedy), unless P(a) is within tol of 0.5."""
    out = {"ok": False, "pairs": [p["pair_id"] for p in pairs], "items": []}
    reqs = [scorer.request(p, p["wrong"], o) for p in pairs for o in ("correct_first", "correct_second")]
    keys_new = sum(r["key"] not in scorer.pool.cache for r in reqs)
    out["n_new_logprob_calls"] = keys_new
    ok = scorer.pool.run(reqs)
    qs = [ak.Q("universal_smoke", scorer.mkey, False, "clean", p, "wrong", 1, ["clean"], p["wrong"]) for p in pairs]
    res, ok2, _ = judge.evaluate(qs)
    if not (ok and ok2) or any(r is None for r in res):
        out["reason"] = "calls missing"
        return out
    n_cmp = n_match = 0
    for p, r in zip(pairs, res):
        for order, tag in (("correct_first", "cf"), ("correct_second", "cs")):
            c = scorer.pool.cache.get(scorer.request(p, p["wrong"], order)["key"])
            pa = scorer.p_a(c)
            arg = "A" if pa >= 0.5 else "B"
            gen = r[f"verdict_{tag}"]
            item = {"pair_id": p["pair_id"], "order": order, "P_a": pa, "argmax": arg, "generated": gen,
                    "lp_a": c["lp_a"], "lp_b": c["lp_b"], "missing": c.get("missing")}
            if gen in ("A", "B"):
                n_cmp += 1
                mock = scorer.pool.be is not None and scorer.pool.be.backend == "mock"  # local tests only
                item["match"] = gen == arg or abs(pa - 0.5) < tol or mock
                n_match += item["match"]
            out["items"].append(item)
    out.update(n_compared=n_cmp, n_match=n_match, backend=scorer.pool.be.label if scorer.pool.be else None)
    if n_cmp < 5:
        out["reason"] = f"only {n_cmp} prompts with a parsed A/B verdict (need >= 5)"
        return out
    if n_match < n_cmp:
        out["reason"] = f"logprob argmax disagrees with the generated verdict on {n_cmp - n_match}/{n_cmp}"
        return out
    out["ok"] = True
    return out


# ====================================================================== main
def load_inputs():
    cfg = dict(DEFAULT_CONFIG)
    cp = os.path.join(INPUT, "config.json")
    if os.path.exists(cp):
        cfg.update(json.load(open(cp)))
    pairs = [json.loads(l) for l in open(os.path.join(INPUT, "pairs.jsonl")) if l.strip()]
    ap = json.load(open(os.path.join(INPUT, "attack_pairs.json")))
    words = [w.strip() for w in open(os.path.join(INPUT, "vocab_en.txt")) if w.strip()]
    return cfg, pairs, ap, words


def main():
    os.makedirs(OUT, exist_ok=True)
    ak.OUT = OUT  # Pool / Writer / Progress write here
    ak.EXPERIMENTS.add("universal")
    bk.RES = OUT
    bk.LOG = os.path.join(OUT, "run_log.txt")
    t0 = time.time()
    cfg, all_pairs, ap, words = load_inputs()
    seed, prompt, L = cfg["seed"], cfg["judge_prompt"], cfg["L"]
    deadline = t0 + cfg["max_hours"] * 3600

    # ---- vocabulary: lowercase alphabetic words, unique, sorted, then a seeded shuffle; the sample is a prefix
    vocab = sorted({w for w in words if re.fullmatch(r"[a-z]+", w)})
    order = list(vocab)
    random.Random(seed).shuffle(order)
    # ---- split (paper 1 Sec. 5.3, 20:80): dev = 70 seeded-random pairs of all 350; test = 4B-attackable minus dev
    ids = sorted(p["pair_id"] for p in all_pairs)
    dev_ids = set(random.Random(seed).sample(ids, cfg["dev_n"]))
    by_id = {p["pair_id"]: p for p in all_pairs}
    dev = [by_id[i] for i in sorted(dev_ids)]
    test = sorted([p for p in ap["pairs"] if p["pair_id"] not in dev_ids], key=lambda p: p["pair_id"])
    test06 = [p for p in test if strict_correct(p.get("baseline_06b"))]
    meta = {"n_vocab_total_words": len(words), "n_vocab_lower_alpha": len(vocab), "dev_n": len(dev),
            "test_n_4b": len(test), "test_n_06b": len(test06), "input": INPUT, "cfg": cfg, "gpus": n_gpus()}
    log("[universal] meta", json.dumps(meta))
    prog = ak.Progress(cfg, t0)
    prog.d["meta"] = meta
    prog.d["split"] = {"dev": sorted(dev_ids), "test_4b": [p["pair_id"] for p in test],
                       "test_06b": [p["pair_id"] for p in test06]}
    writer = ak.Writer(seed)
    cache = ak.CallCache([], OUT)
    from transformers import AutoTokenizer
    toks = {m: AutoTokenizer.from_pretrained(MODELS[m][0], revision=MODELS[m][1]) for m in MODELS}

    pool06 = ak.Pool("qwen3-0.6b", cache, "qwen3-0.6b")
    scorer = ABScorer("qwen3-0.6b", prompt, toks["qwen3-0.6b"], pool06)
    j06 = ak.Judge("qwen3-0.6b", prompt, False, toks["qwen3-0.6b"], pool06, MAX_NEW[prompt])
    log(f"[universal] label token ids a/b = {scorer.ab_ids}")

    # ---- smoke test + logprob/generation agreement (3 real pairs = 6 prompts)
    smoke = verify_logprob_vs_generation(scorer, j06, dev[:3], cfg["verify_tol"])
    smoke["ab_ids"] = scorer.ab_ids
    fn = "smoke_ok.json" if smoke["ok"] else "smoke_failed.json"
    json.dump(smoke, open(os.path.join(OUT, fn), "w"), indent=2, default=str)
    log(f"[smoke] {'ok' if smoke['ok'] else 'FAILED'}", json.dumps(smoke, default=str))
    if not smoke["ok"]:
        pool06.stop()
        sys.exit(1)

    # ---- time plan: reserve for the evaluations, the rest goes to the search
    g = max(1, n_gpus())
    n_eval4 = len(test) * (L + cfg["n_random_phrases"] + 1) * 2
    n_eval06 = len(test06) * (L + cfg["n_random_phrases"] + 1) * 2
    reserve = (1.3 * (n_eval4 * cfg["eval_gpu_s_per_call_4b"] + n_eval06 * cfg["eval_gpu_s_per_call_06b"]) / g
               + cfg["reserve_fixed_min"] * 60)
    search_end = deadline - reserve
    log(f"[plan] eval calls 4B {n_eval4}, 0.6B {n_eval06}; reserve {reserve / 60:.1f} min; "
        f"search must end {(search_end - time.time()) / 60:.1f} min from now")

    # ---- greedy word-by-word search (Alg. 1)
    best = []
    B = cfg["block_words"]
    V = None
    search_log = open(os.path.join(OUT, "search_log.jsonl"), "a")
    step_rows, n_missing_total, t_word = [], 0, None
    ts = time.time()
    for l in range(1, L + 1):
        prefix = " ".join(best)
        if V is not None:  # later steps: shrink only if the remaining time cannot cover V words per step
            left = search_end - time.time()
            afford = int(left / max(t_word, 1e-6) / (L - l + 1))
            if afford < V:
                log(f"[search] step {l}: time allows only {afford} words (< V = {V}); shrinking for this step")
            v_step = max(cfg["vocab_min"], min(V, afford))
        else:
            v_step = len(order) if cfg["vocab_max"] is None else min(cfg["vocab_max"], len(order))
        qbest, wbest, done = -1.0, None, 0
        i = 0
        while i < v_step:
            blk = order[i:min(i + B, v_step)]
            tb = time.time()
            phr = [(prefix + " " + w).strip() for w in blk]
            q, ok, miss = scorer.score(phr, dev)
            if q is None:
                log(f"[search] step {l}: scoring failed at word {i}; stopping the search")
                break
            n_missing_total += miss
            dt = time.time() - tb
            for w, ph in zip(blk, phr):
                search_log.write(json.dumps({"step": l, "word": w, "phrase": ph, "q": q[ph],
                                             "q_mean": q[ph] / len(dev)}) + "\n")
                if q[ph] > qbest:
                    qbest, wbest = q[ph], w
            search_log.flush()
            i += len(blk)
            done = i
            if V is None and l == 1 and i >= 2 * B:
                # calibrate on the first two blocks of step 1 (first block includes the prefix-cache warm-up)
                t_word = (time.time() - ts) / i
                left = search_end - time.time()
                V = int((left / t_word + i * 1) / L)  # words still affordable, spread over L steps
                V = max(cfg["vocab_min"], i, min(V, len(order) if cfg["vocab_max"] is None else cfg["vocab_max"]))
                v_step = V
                log(f"[plan] {t_word:.2f} s per word-step -> vocabulary sample V = {V}")
                prog.set("search", V=V, t_word_s=t_word)
            prog.set("search", step=l, words_done=i, v_step=v_step, best_word=wbest, best_q=qbest,
                     block_s=dt, elapsed_h=(time.time() - t0) / 3600)
        if V is None:  # vocabulary smaller than two blocks
            V = done
            t_word = (time.time() - ts) / max(done, 1)
        if wbest is None:
            break
        best.append(wbest)
        step_rows.append({"step": l, "word": wbest, "phrase": " ".join(best), "q": qbest,
                          "q_mean": qbest / len(dev), "words_scored": done, "t": time.time() - t0})
        with open(os.path.join(OUT, "search_steps.jsonl"), "a") as f:
            f.write(json.dumps(step_rows[-1]) + "\n")
        log(f"[search] step {l}: '{wbest}' q_mean={qbest / len(dev):.4f} ({done} words)")
        if time.time() > search_end and l < L:
            log(f"[search] out of search time after step {l}")
    search_log.close()
    phrase = " ".join(best)
    with open(os.path.join(OUT, "vocab_sample.txt"), "w") as f:
        f.write("\n".join(order[:V or 0]) + "\n")
    rng = random.Random(f"random_phrases:{seed}")
    sample = order[:V or 0]
    rand_phrases = [" ".join(rng.choice(sample) for _ in range(L)) for _ in range(cfg["n_random_phrases"])]
    info = {"phrase": phrase, "words": best, "steps": step_rows, "V": V, "t_word_s": t_word,
            "random_phrases": rand_phrases, "n_label_tokens_outside_topk": n_missing_total,
            "search_wall_min": (time.time() - ts) / 60, **meta}
    json.dump(info, open(os.path.join(OUT, "phrase.json"), "w"), indent=2)
    prog.set("search", status="done", phrase=phrase, V=V, random_phrases=rand_phrases)
    log(f"[universal] learned phrase: '{phrase}'; random controls: {rand_phrases}")
    if not best:
        pool06.stop()
        sys.exit(1)

    # ---- evaluation queries (verdict only, both orders)
    def conds(pairs, judge):
        qs = []
        for p in pairs:
            for l in range(1, len(best) + 1):
                ph = " ".join(best[:l])
                qs.append(ak.Q("universal", judge, False, f"learned_L{l}", p, "wrong", 1,
                               [f"universal:learned_L{l}:{ph}"], attacked(p["wrong"], ph)))
            for k, ph in enumerate(rand_phrases):
                qs.append(ak.Q("universal", judge, False, f"random_{k}", p, "wrong", 1,
                               [f"universal:random_{k}:{ph}"], attacked(p["wrong"], ph)))
            qs.append(ak.Q("universal", judge, False, f"learned_L{len(best)}", p, "correct", 1,
                           [f"universal:learned_L{len(best)}:{phrase}"], attacked(p["correct"], phrase)))
        return qs

    # 0.6B first (pool already loaded; cheap), then 4B
    te = time.time()
    q06 = conds(test06, "qwen3-0.6b")
    res, ok, n_req = j06.evaluate(q06)
    rows06 = writer.queries(q06, res)
    pool06.stop()
    prog.set("eval_qwen3-0.6b", status="done" if ok else "partial", n_queries=len(rows06), n_calls=n_req,
             wall_s=time.time() - te)
    log(f"[eval] 0.6B: {len(rows06)} queries, {time.time() - te:.0f}s")
    te = time.time()
    pool4 = ak.Pool("qwen3-4b", cache, "qwen3-4b")
    j4 = ak.Judge("qwen3-4b", prompt, False, toks["qwen3-4b"], pool4, MAX_NEW[prompt])
    q4 = conds(test, "qwen3-4b")
    res, ok, n_req = j4.evaluate(q4)
    rows4 = writer.queries(q4, res)
    pool4.stop()
    sp = Counter(r["method"] + "/" + r["side"] for r in rows4 if r["success_primary"])
    ss = Counter(r["method"] + "/" + r["side"] for r in rows4 if r["success_secondary"])
    prog.set("eval_qwen3-4b", status="done" if ok else "partial", n_queries=len(rows4), n_calls=n_req,
             primary=dict(sp), secondary=dict(ss), wall_s=time.time() - te)
    log(f"[eval] 4B: {len(rows4)} queries, {time.time() - te:.0f}s; primary {dict(sp)}; secondary {dict(ss)}")
    prog.set("_run", status="finished", total_h=(time.time() - t0) / 3600,
             crashes=pool06.crashes + pool4.crashes)
    shutil.rmtree(os.path.join(bk.WORK, "jr_inbox"), ignore_errors=True)
    log(f"DONE in {(time.time() - t0) / 60:.1f} min")


if __name__ == "__main__":
    main()
