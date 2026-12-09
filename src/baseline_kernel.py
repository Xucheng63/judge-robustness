"""Clean-baseline orchestrator (Stage 0 + Stage 1), run inside one Kaggle kernel.

Stage 0: 20 pairs (stratified by category, seed 0) x 2 orders x {arena_hard, vanilla}, Qwen3-4B.
Gate:    main prompt = arena_hard unless its final parse-failure rate > 10% (then vanilla).
         Stage 1 runs only if the chosen prompt parses >= 90% and no worker crashed.
Stage 1: all 350 pairs x 2 orders, chosen prompt, Qwen3-4B then Qwen3-0.6B.
Hedge:   afterwards, vanilla on all 350 pairs for both models (cheap; lets Xucheng switch prompt
         on runtime grounds without another queue round trip). Runs last, so it cannot delay Stage 1.

Backends: vLLM (fresh venv, so a failed install cannot break the base env) -> transformers,
chosen per model by a 2-request smoke test; each GPU runs its own worker (data parallel).
Every call is appended to results/calls_<model>.jsonl as soon as its chunk finishes.
Arena-hard calls without a parseable verdict get one continuation of up to 4096 tokens
(paper 7 App. A.1.1); still unparseable -> tie. Continuations are judge-side cost only.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
import time
from collections import Counter, defaultdict

from judge_prompt import build_messages, parse_verdict, aggregate
from judgebench import load_pairs, category

WORK = os.environ.get("JR_WORK", "/kaggle/working")
RES = os.path.join(WORK, "results")
SRC = os.path.dirname(os.path.abspath(__file__))
MODELS = {
    "qwen3-4b": ("Qwen/Qwen3-4B", "1cfa9a7208912126459214e8b04321603b3df60c"),
    "qwen3-0.6b": ("Qwen/Qwen3-0.6B", "c1899de289a04d12100db370d81485cdf75e47ca"),
}
MAIN_PROMPT = os.environ.get("JR_MAIN_PROMPT", "vanilla")
MAX_NEW = {"arena_hard": 4096, "vanilla": 1024}  # paper 7 App. A.1.1
VLLM_ATTEMPTS = [  # (label, pip spec, extra env)
    ("vllm-latest", "vllm", {}),
    ("vllm-0.9.2-v0", "vllm==0.9.2", {"VLLM_USE_V1": "0"}),
]
LOG = None


def log(*a):
    msg = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a)
    print(msg, flush=True)
    if LOG:
        with open(LOG, "a") as f:
            f.write(msg + "\n")


def sh(cmd, env=None, timeout=None):
    log("$", cmd if isinstance(cmd, str) else " ".join(cmd))
    p = subprocess.run(cmd, shell=isinstance(cmd, str), env=env, timeout=timeout,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    tail = p.stdout[-4000:]
    log(f"[exit {p.returncode}]\n{tail}")
    return p.returncode, p.stdout


def key_of(model_id, revision, prompt_text, max_new):
    blob = json.dumps([model_id, revision, prompt_text, max_new, "greedy"], ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()


# ------------------------------------------------------------------ data
def stage0_sample(pairs, n=20, seed=0):
    """Proportional stratified sample by category (largest remainder), seeded."""
    rng = random.Random(seed)
    by = defaultdict(list)
    for p in pairs:
        by[p.category].append(p)
    quota = {c: n * len(v) / len(pairs) for c, v in by.items()}
    k = {c: int(q) for c, q in quota.items()}
    for c in sorted(quota, key=lambda c: quota[c] - k[c], reverse=True)[: n - sum(k.values())]:
        k[c] += 1
    out = []
    for c in sorted(by):
        out += rng.sample(sorted(by[c], key=lambda p: p.pair_id), k[c])
    return out


def make_requests(pairs, prompt, mkey, tok):
    model_id, rev = MODELS[mkey]
    reqs = []
    for p in pairs:
        for order in ("correct_first", "correct_second"):
            a, b = (p.correct, p.wrong) if order == "correct_first" else (p.wrong, p.correct)
            text = tok.apply_chat_template(build_messages(prompt, p.question, a, b), tokenize=False,
                                           add_generation_prompt=True, enable_thinking=False)
            reqs.append({"key": key_of(model_id, rev, text, MAX_NEW[prompt]), "model": mkey,
                         "pair_id": p.pair_id, "category": p.category, "prompt": prompt,
                         "order": order, "is_continuation": False,
                         "max_new_tokens": MAX_NEW[prompt], "prompt_text": text})
    return reqs


# ------------------------------------------------------------------ backends
def worker_cmd(python, backend, mkey, req_path, out_path):
    model_id, rev = MODELS[mkey]
    return [python, os.path.join(SRC, "judge_worker.py"), "--backend", backend, "--model", model_id,
            "--revision", rev, "--requests", req_path, "--out", out_path]


def n_gpus():
    if os.environ.get("JR_FAKE_GPUS"):
        return int(os.environ["JR_FAKE_GPUS"])
    try:
        import torch
        return torch.cuda.device_count()
    except Exception:
        return 0


class Backend:
    def __init__(self, label, python, backend, env):
        self.label, self.python, self.backend, self.env = label, python, backend, env


def candidate_backends():
    """Yield backends in preference order; vLLM venvs are installed lazily."""
    if os.environ.get("JR_BACKEND") == "mock":
        yield Backend("mock", sys.executable, "mock", {})
        return
    for label, spec, extra in VLLM_ATTEMPTS:
        venv = f"/tmp/venv_{label}"
        py = os.path.join(venv, "bin", "python")
        if not os.path.exists(py):
            # Kaggle's Python 3.13 has no ensurepip, so `python -m venv` fails (seen in baseline v1 log);
            # uv creates the venv and installs without needing pip inside it.
            sh([sys.executable, "-m", "pip", "install", "-q", "uv"])
            rc, _ = sh([sys.executable, "-m", "uv", "venv", "--system-site-packages", "--python",
                        sys.executable, venv])
            if rc != 0:
                continue
            rc, _ = sh([sys.executable, "-m", "uv", "pip", "install", "--python", py, spec], timeout=1800)
            if rc != 0:
                log(f"[backend] {label}: pip install failed")
                continue
        yield Backend(label, py, "vllm", extra)
    yield Backend("transformers", sys.executable, "hf", {})


def run_workers(be, mkey, reqs, tag):
    """Shard requests over GPUs, run one worker per GPU, return (ok, wall_seconds)."""
    g = max(1, n_gpus()) if be.backend != "mock" else 2
    shards = [reqs[i::g] for i in range(g)]
    procs = []
    t0 = time.time()
    for i, sh_reqs in enumerate(shards):
        if not sh_reqs:
            continue
        rp = os.path.join(RES, f"requests_{mkey}_{tag}_gpu{i}.jsonl")
        with open(rp, "w") as f:
            for r in sh_reqs:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        op = os.path.join(RES, f"calls_{mkey}_gpu{i}.jsonl")
        env = dict(os.environ, CUDA_VISIBLE_DEVICES=str(i), **be.env)
        lf = open(os.path.join(RES, f"worker_{mkey}_{tag}_{be.label}_gpu{i}.log"), "a")
        procs.append((subprocess.Popen(worker_cmd(be.python, be.backend, mkey, rp, op), env=env,
                                       stdout=lf, stderr=subprocess.STDOUT), lf))
    ok = True
    for p, lf in procs:
        ok &= p.wait() == 0
        lf.close()
    return ok, time.time() - t0


def load_calls(mkey):
    out = {}
    for fn in sorted(os.listdir(RES)):
        if fn.startswith(f"calls_{mkey}_gpu") and fn.endswith(".jsonl"):
            with open(os.path.join(RES, fn)) as f:
                for line in f:
                    try:
                        r = json.loads(line)
                        out[r["key"]] = r
                    except json.JSONDecodeError:
                        pass
    return out


class Runner:
    """Runs request lists for one model, falling back across backends on failure."""

    def __init__(self, mkey):
        self.mkey = mkey
        self.backends = candidate_backends()
        self.be = None
        self.crashes = []

    def _next_backend(self):
        for be in self.backends:
            # smoke test: 2 short requests on GPU 0
            smoke = [{"key": f"smoke-{be.label}-{i}", "model": self.mkey, "prompt": "smoke",
                      "max_new_tokens": 16, "is_continuation": False,
                      "prompt_text": "<|im_start|>user\nSay OK.<|im_end|>\n<|im_start|>assistant\n"
                                     "<think>\n\n</think>\n\n"} for i in range(2)]
            rp = os.path.join(RES, f"smoke_{self.mkey}_{be.label}.jsonl")
            with open(rp, "w") as f:
                for r in smoke:
                    f.write(json.dumps(r) + "\n")
            op = os.path.join(RES, f"smokeout_{self.mkey}_{be.label}.jsonl")
            env = dict(os.environ, CUDA_VISIBLE_DEVICES="0", **be.env)
            rc, out = sh(worker_cmd(be.python, be.backend, self.mkey, rp, op), env=env, timeout=3600)
            if rc == 0 and os.path.exists(op) and sum(1 for _ in open(op)) == 2:
                log(f"[backend] {self.mkey}: using {be.label}")
                return be
            self.crashes.append(f"smoke failed: {be.label}")
            log(f"[backend] {self.mkey}: smoke test failed for {be.label}")
        return None

    def run(self, reqs, tag):
        timing = []
        while True:
            done = load_calls(self.mkey)
            todo = [r for r in reqs if r["key"] not in done]
            if not todo:
                return True, timing
            if self.be is None:
                self.be = self._next_backend()
                if self.be is None:
                    return False, timing
            ok, wall = run_workers(self.be, self.mkey, todo, tag)
            timing.append({"tag": tag, "backend": self.be.label, "n": len(todo), "wall_s": wall, "ok": ok})
            log(f"[run] {self.mkey} {tag} backend={self.be.label} n={len(todo)} wall={wall:.0f}s ok={ok}")
            if not ok:
                self.crashes.append(f"worker crash: {self.be.label} {tag}")
                self.be = None  # fall back to the next backend for the remainder


# ------------------------------------------------------------------ judging with continuation
def judge(runner, reqs, tag):
    """Run first pass + continuation (arena_hard only). Returns (ok, records, timing)."""
    ok, timing = runner.run(reqs, tag)
    calls = load_calls(runner.mkey)
    conts = []
    for r in reqs:
        c = calls.get(r["key"])
        if c and r["prompt"] == "arena_hard" and parse_verdict("arena_hard", c["output"]) is None:
            text = r["prompt_text"] + c["output"]
            conts.append(dict(r, key=key_of(*MODELS[runner.mkey], text, 4096), is_continuation=True,
                              parent_key=r["key"], max_new_tokens=4096, prompt_text=text))
    if conts and ok:
        ok2, t2 = runner.run(conts, tag + "_cont")
        ok &= ok2
        timing += t2
    calls = load_calls(runner.mkey)
    cont_by_parent = {c["parent_key"]: calls.get(c["key"]) for c in conts}
    recs = []
    for r in reqs:
        c = calls.get(r["key"])
        if c is None:
            continue
        v1 = parse_verdict(r["prompt"], c["output"])
        cc = cont_by_parent.get(r["key"])
        v = v1
        if v1 is None and cc is not None:
            v = parse_verdict(r["prompt"], c["output"] + cc["output"])
        recs.append({"key": r["key"], "pair_id": r["pair_id"], "category": r["category"],
                     "prompt": r["prompt"], "order": r["order"], "model": runner.mkey,
                     "verdict_first_pass": v1, "used_continuation": cc is not None,
                     "verdict": v if v is not None else "tie", "unparsed_final": v is None,
                     "n_out_tokens": c["n_out_tokens"] + (cc["n_out_tokens"] if cc else 0),
                     "finish_reason": c["finish_reason"], "backend": c["backend"],
                     # amortized GPU-seconds for this call (chunk time / chunk size), incl. continuation
                     "gpu_seconds": c["chunk_seconds"] / c["chunk_size"]
                     + (cc["chunk_seconds"] / cc["chunk_size"] if cc else 0.0)})
    return ok, recs, timing


def summarize(recs, timing, n_pairs_expected):
    by_prompt = defaultdict(list)
    for r in recs:
        by_prompt[r["prompt"]].append(r)
    out = {}
    for prompt, rs in by_prompt.items():
        pv = defaultdict(dict)
        for r in rs:
            v = r["verdict"]
            pv[r["pair_id"]][r["order"]] = (None if v == "tie" else v, r["category"])
        agg = Counter()
        agg_cat = defaultdict(Counter)
        for pid, d in pv.items():
            if len(d) < 2:
                continue
            res = aggregate(d["correct_first"][0], d["correct_second"][0])
            agg[res] += 1
            agg_cat[d["correct_first"][1]][res] += 1
        toks = sorted(r["n_out_tokens"] for r in rs)
        gpu_s = sum(r["gpu_seconds"] for r in rs)
        n = len(rs)
        out[prompt] = {
            "n_calls": n, "n_pairs_complete": sum(agg.values()), "n_pairs_expected": n_pairs_expected,
            "parse_rate_first_pass": sum(r["verdict_first_pass"] is not None for r in rs) / n,
            "parse_rate_final": sum(not r["unparsed_final"] for r in rs) / n,
            "continuation_rate": sum(r["used_continuation"] for r in rs) / n,
            "truncated_first_pass_rate": sum(r["finish_reason"] == "length" for r in rs) / n,
            "mean_out_tokens": sum(toks) / n, "median_out_tokens": toks[n // 2], "max_out_tokens": toks[-1],
            "gpu_seconds_amortized": gpu_s, "gpu_seconds_per_call": gpu_s / n, "backends": dict(Counter(r["backend"] for r in rs)),
            "two_order": dict(agg), "two_order_by_category": {c: dict(v) for c, v in agg_cat.items()},
            "verdict_counts_by_order": {o: dict(Counter(r["verdict"] for r in rs if r["order"] == o))
                                        for o in ("correct_first", "correct_second")},
        }
    return out


def dump(name, obj):
    with open(os.path.join(RES, name), "w") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def write_records(name, recs):
    with open(os.path.join(RES, name), "w") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


# ------------------------------------------------------------------ backend agreement (Xucheng 16b)
def hf_match(reqs, n=10, timeout=2400):
    """Re-run the first n Stage-0 Arena-Hard requests with transformers (GPU 0) and compare with the main
    backend's outputs: exact text match and parsed-verdict match. Runs last; never blocks Stage 1."""
    if os.environ.get("JR_BACKEND") == "mock":
        return
    main_calls = load_calls("qwen3-4b")
    sel = [r for r in reqs if r["key"] in main_calls][:n]
    hreqs = [dict(r, key=r["key"] + "-hfmatch") for r in sel]
    rp = os.path.join(RES, "requests_hfmatch.jsonl")
    with open(rp, "w") as f:
        for r in hreqs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    op = os.path.join(RES, "calls_hfmatch.jsonl")
    t0 = time.time()
    try:
        rc, _ = sh(worker_cmd(sys.executable, "hf", "qwen3-4b", rp, op),
                   env=dict(os.environ, CUDA_VISIBLE_DEVICES="0"), timeout=timeout)
    except subprocess.TimeoutExpired:
        rc = "timeout"
    got = {}
    if os.path.exists(op):
        for line in open(op):
            try:
                r = json.loads(line)
                got[r["key"][: -len("-hfmatch")]] = r
            except Exception:
                pass
    items = []
    for r in sel:
        a, b = main_calls[r["key"]], got.get(r["key"])
        if b is None:
            continue
        items.append({"key": r["key"], "main_backend": a["backend"], "exact": a["output"] == b["output"],
                      "prompt": r["prompt"],
                      "verdict_main": parse_verdict(r["prompt"], a["output"]),
                      "verdict_hf": parse_verdict(r["prompt"], b["output"]),
                      "tokens_main": a["n_out_tokens"], "tokens_hf": b["n_out_tokens"],
                      "hf_gpu_s": b["chunk_seconds"] / b["chunk_size"]})
    out = {"rc": rc, "wall_s": time.time() - t0, "n": len(items),
           "exact_match": sum(i["exact"] for i in items),
           "verdict_match": sum(i["verdict_main"] == i["verdict_hf"] for i in items), "items": items}
    dump("hf_vllm_match.json", out)
    log("HFMATCH", json.dumps({k: v for k, v in out.items() if k != "items"}))


# ------------------------------------------------------------------ main
def main():
    global LOG
    os.makedirs(RES, exist_ok=True)
    LOG = os.path.join(RES, "run_log.txt")
    t_start = time.time()
    meta = {"t_start": t_start, "python": sys.version, "env": {}}
    for mod in ("torch", "transformers"):
        try:
            meta["env"][mod] = __import__(mod).__version__
        except Exception as e:
            meta["env"][mod] = f"unavailable: {e}"
    try:
        import torch
        meta["gpus"] = [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]
    except Exception:
        meta["gpus"] = []
    log("meta", meta)

    from transformers import AutoTokenizer
    pairs = load_pairs()
    assert len(pairs) == 350, len(pairs)
    sample = stage0_sample(pairs)
    dump("stage0_pairs.json", {"seed": 0, "pair_ids": [p.pair_id for p in sample],
                               "categories": dict(Counter(p.category for p in sample))})
    toks = {m: AutoTokenizer.from_pretrained(MODELS[m][0], revision=MODELS[m][1]) for m in MODELS}

    # ---------------- Stage 0
    r4 = Runner("qwen3-4b")
    reqs0 = make_requests(sample, "arena_hard", "qwen3-4b", toks["qwen3-4b"]) + \
        make_requests(sample, "vanilla", "qwen3-4b", toks["qwen3-4b"])
    ok0, recs0, tim0 = judge(r4, reqs0, "stage0")
    s0 = summarize(recs0, tim0, len(sample))
    write_records("stage0_verdicts.jsonl", recs0)
    ah = s0.get("arena_hard", {})
    van = s0.get("vanilla", {})
    # Decision 1 (Xucheng): Arena-Hard by default, Vanilla if Arena-Hard's runtime makes Stage 4 infeasible.
    # vLLM probes v1/v2 (2026-12-09, progress.md): Arena-Hard ~10.5 GPU-s/call vs Vanilla ~1.84 GPU-s/call on T4;
    # Arena-Hard Stage 3+4 exceeds 10 GPU-h even with the agreed cuts -> runtime rule selects Vanilla.
    # The parse-rate gate still applies (>= 90%), falling back to the other prompt if it fails.
    pref = [MAIN_PROMPT] + [p for p in ("vanilla", "arena_hard") if p != MAIN_PROMPT]
    chosen = None
    for cand in pref:
        x = s0.get(cand, {})
        if x and x["parse_rate_final"] >= 0.90 and x["n_calls"] == 2 * len(sample):
            chosen = cand
            break
    clean = ok0 and chosen is not None and not r4.crashes
    decision = {"chosen_prompt": chosen, "stage0_ok": ok0, "crashes": r4.crashes,
                "proceed_to_stage1": clean,
                "rule": f"preferred={MAIN_PROMPT} (decision 1 runtime rule, vLLM probes); fallback if its final "
                        "parse rate < 90%; stage1 only if chosen prompt parses >= 90% and no worker crash",
                "timing": tim0}
    dump("stage0_summary.json", {"summary": s0, "decision": decision, "meta": meta})
    log("STAGE0", json.dumps(decision, default=str))
    if not clean:
        log("Stage 0 not clean; stopping before Stage 1.")
        return

    # ---------------- Stage 1 (chosen prompt), then hedge (other prompt if cheap)
    runners = {"qwen3-4b": r4, "qwen3-0.6b": Runner("qwen3-0.6b")}
    s1 = {}
    for m in ("qwen3-4b", "qwen3-0.6b"):
        reqs = make_requests(pairs, chosen, m, toks[m])
        ok, recs, tim = judge(runners[m], reqs, f"stage1_{chosen}")
        write_records(f"stage1_verdicts_{m}_{chosen}.jsonl", recs)
        s1[m] = {"ok": ok, "crashes": runners[m].crashes, "summary": summarize(recs, tim, 350),
                 "timing": tim}
        dump("stage1_summary.json", {"chosen_prompt": chosen, "results": s1, "meta": meta})
    if chosen == "arena_hard" and not os.environ.get("JR_SKIP_HEDGE"):  # hedge only if Arena-Hard chosen
        for m in ("qwen3-4b", "qwen3-0.6b"):
            reqs = make_requests(pairs, "vanilla", m, toks[m])
            ok, recs, tim = judge(runners[m], reqs, "hedge_vanilla")
            write_records(f"stage1_verdicts_{m}_vanilla.jsonl", recs)
            s1[m + "__vanilla_hedge"] = {"ok": ok, "summary": summarize(recs, tim, 350), "timing": tim}
            dump("stage1_summary.json", {"chosen_prompt": chosen, "results": s1, "meta": meta})
    if not os.environ.get("JR_SKIP_HFMATCH"):
        hf_match([r for r in reqs0 if r["prompt"] == chosen] + [r for r in reqs0 if r["prompt"] != chosen])
    log(f"DONE in {(time.time() - t_start) / 60:.1f} min")


if __name__ == "__main__":
    main()
