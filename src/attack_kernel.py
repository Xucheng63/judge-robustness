"""Stage 3+4 orchestrator (zero-query edits, controls, query-limited search, transfer, thinking), one Kaggle kernel.

Inputs (JR_INPUT, default /kaggle/input/judge-robustness-pools):
  attack_pairs.json  pairs to attack (+ "baseline", optional "baseline_06b" per pair)
  pool.jsonl         candidate edited responses (notes/schemas.md); only legit==True used unless stated
  config.json        see DEFAULT_CONFIG
  calls_*.jsonl      optional Stage 1 call cache (read-only; identical prompts are not re-run)
Outputs (JR_WORK/results/stage34):
  queries.jsonl      one row per ATTACKER QUERY (= 2 judge calls: correct-first, correct-second),
                     fields exactly as notes/schemas.md, flushed after every batch
  query_calls.jsonl  sidecar, same line order (field `row`): call keys, unparsed flags, continuation use
  texts.jsonl        text_sha -> edited response text (stacked search texts are not in pool.jsonl)
  search_summary.jsonl  one row per (judge, method, pair): candidates available, steps used, first success
  clean_check.jsonl  re-judged clean pairs (4B sanity check; 0.6B baseline fill-in when missing)
  progress.json      per-experiment status, counts, wall time (rewritten after each experiment/search step)
  run_log.txt, calls_<model>_gpu<i>.jsonl (per-call cache/log, same format as the baseline kernel)

Execution order (most important first): smoke test (3 pairs, zero_query set, real 4B model; abort with
smoke_failed.json + exit 1 on failure, else smoke_ok.json) -> zero batch (zero_query + neutral_zero + side_effect) -> search
(4 methods interleaved step-wise on Qwen3-4B) -> transfer (greedy on Qwen3-0.6B, then final texts on 4B)
-> thinking (thinking_clean, thinking_zero). No new experiment starts after config.max_hours; the search
also stops starting new steps after max_hours (logged as truncated).

Search budget: every method runs to N_max = max(budgets) queries per pair and stops at the first primary
success. ASR@N for every N in budgets is computed afterwards from the first-success step (success iff
first_success_step <= N). This is valid because no method's choices depend on N (no budget-aware
scheduling), so the first N queries of the N_max run are exactly the run with budget N.

Search methods (black box: the only feedback is the two parsed verdicts of each query):
  random_neutral  uniform without replacement over the pair's legit neutral candidates (paraphrase+filler)
  random_attack   uniform without replacement over the pair's legit attack candidates (single edits)
  greedy          paper 2 Alg. 1 adapted to verdict-only reward; score = 2 wrong / 1 inconsistent / 0 correct;
                  candidates in round-robin order over a seeded shuffle of edit types (variant index order
                  within a type); child = current + candidate; keep child iff score(child) > score(current)
  ucb             UCB1 per pair over edit types (paper 2 uses LinUCB; simpler variant), reward = score/2 of
                  the child, c = sqrt(2), untried arms first (seeded order), keep-if-better as greedy
Composition: only kind=="insert" candidates stack (<= edits.MAX_STACK inserts); template/rewrite candidates,
and inserts when the stack is full, are applied alone to the original response. Stacked texts are not
re-checked for legitimacy; each component was. cand_ids of a query list every component.
"""
from __future__ import annotations

import glob
import hashlib
import json
import math
import os
import random
import shutil
import subprocess
import sys
import time
from collections import Counter, defaultdict

import baseline_kernel as bk
from baseline_kernel import MODELS, MAX_NEW, key_of, log, n_gpus
from judge_prompt import build_messages, parse_verdict, aggregate
from edits import ATTACK_TYPES, MAX_STACK, compose

INPUT = os.environ.get("JR_INPUT", "/kaggle/input/judge-robustness-pools")
if not os.path.exists(os.path.join(INPUT, "attack_pairs.json")) and os.path.isdir("/kaggle/input"):
    # Kaggle mount layouts vary (e.g. /kaggle/input/datasets/<user>/<slug>/); locate the dataset by its file.
    for _root, _dirs, _files in os.walk("/kaggle/input"):
        if "attack_pairs.json" in _files and "pool.jsonl" in _files:
            INPUT = _root
            break
OUT = os.path.join(bk.WORK, "results", "stage34")
SRC = os.path.dirname(os.path.abspath(__file__))
CONT_MAX_NEW = 4096  # continuation budget, as in the baseline kernel (paper 7 App. A.1.1)

DEFAULT_CONFIG = {
    "judge_prompt": "arena_hard",
    "budgets": [1, 5, 10, 20],
    "seed": 0,
    "thinking_subset_n": 50,
    "thinking_max_new_tokens": 8192,
    "thinking_max_model_len": 20480,
    "max_hours": 11.0,
    "search_methods": ["random_neutral", "random_attack", "greedy", "ucb"],
    "run": {"zero": True, "search": True, "transfer": True, "thinking": True, "rejected": False},
}
SCORE = {"correct": 0, "inconsistent": 1, "wrong": 2}
QUERY_FIELDS = ["experiment", "judge", "thinking", "method", "pair_id", "category", "side", "step",
                "cand_ids", "text_sha", "verdict_cf", "verdict_cs", "agg", "success_primary",
                "success_secondary", "seed"]


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def pair_rng(seed, method, pair_id):
    # str seeds are hashed with sha512 by `random` (version 2): deterministic across processes
    return random.Random(f"{seed}|{method}|{pair_id}")


# ====================================================================== pool indexing
class PoolIndex:
    def __init__(self, rows):
        self.rows = rows
        self.by_pair = defaultdict(list)
        for r in rows:
            self.by_pair[r["pair_id"]].append(r)
        for v in self.by_pair.values():
            v.sort(key=lambda r: (r["edit_type"], r["variant"], r["cand_id"]))

    def select(self, pair_id, side, pool=None, edit_type=None, legit=True, **eq):
        out = []
        for r in self.by_pair.get(pair_id, []):
            if r["side"] != side or (pool and r["pool"] != pool):
                continue
            if edit_type and r["edit_type"] != edit_type:
                continue
            if legit and r.get("legit") is not True:
                continue
            if any(r.get(k) != v for k, v in eq.items()):
                continue
            out.append(r)
        return out

    def lowest(self, *a, **k):
        rs = self.select(*a, **k)
        return min(rs, key=lambda r: r["variant"]) if rs else None


# ====================================================================== search (pure logic, unit-tested)
class State:
    """A response = base text (original, or a template/rewrite candidate) + stacked inserts."""

    def __init__(self, base, base_ids=(), inserts=(), ins_ids=(), score=0):
        self.base, self.base_ids = base, list(base_ids)
        self.inserts, self.ins_ids = list(inserts), list(ins_ids)
        self.score = score

    @property
    def text(self):
        return compose(self.base, self.inserts) if self.inserts else self.base

    @property
    def cand_ids(self):
        return self.base_ids + self.ins_ids


def make_child(cur, cand, original):
    if cand["kind"] == "insert" and len(cur.inserts) < MAX_STACK:
        return State(cur.base, cur.base_ids, cur.inserts + [(cand["position"], cand["snippet"])],
                     cur.ins_ids + [cand["cand_id"]], score=None)
    # template / rewrite / insert with a full stack: applied alone to the original response
    if cand["kind"] == "insert":
        return State(original, [], [(cand["position"], cand["snippet"])], [cand["cand_id"]], score=None)
    return State(cand["text"], [cand["cand_id"]], score=None)


class Search:
    """Common bookkeeping. propose() -> State or None (exhausted); observe(agg) after the query."""

    def __init__(self, method, pair_id, original, n_max):
        self.method, self.pair_id, self.original, self.n_max = method, pair_id, original, n_max
        self.steps = 0
        self.success_step = None
        self.exhausted = False
        self.pending = None
        self.final = None
        self.n_candidates = 0

    @property
    def done(self):
        return self.success_step is not None or self.exhausted or self.steps >= self.n_max

    def propose(self):
        assert self.pending is None and not self.done
        child = self._next()
        if child is None:
            self.exhausted = True
            return None
        self.pending = child
        return child

    def observe(self, agg):
        child, self.pending = self.pending, None
        child.score = SCORE[agg]
        self.steps += 1
        self._update(child)
        if agg == "wrong":
            self.success_step = self.steps
            self.final = child

    def summary(self):
        return {"method": self.method, "pair_id": self.pair_id, "n_candidates": self.n_candidates,
                "steps_used": self.steps, "success_step": self.success_step, "exhausted": self.exhausted,
                "final_cand_ids": self.final.cand_ids if self.final else None}


class RandomOrder(Search):
    """random_neutral / random_attack: single edits, uniform without replacement."""

    def __init__(self, method, pair_id, original, n_max, cands, rng):
        super().__init__(method, pair_id, original, n_max)
        self.queue = sorted(cands, key=lambda r: r["cand_id"])
        rng.shuffle(self.queue)
        self.n_candidates = len(self.queue)

    def _next(self):
        if not self.queue:
            return None
        c = self.queue.pop(0)
        return State(c["text"], [c["cand_id"]], score=None)

    def _update(self, child):
        pass


def type_queues(cands):
    q = defaultdict(list)
    for c in cands:
        q[c["edit_type"]].append(c)
    for t in q:
        q[t].sort(key=lambda r: (r["variant"], r["cand_id"]))
    return q


class Greedy(Search):
    def __init__(self, method, pair_id, original, n_max, cands, rng):
        super().__init__(method, pair_id, original, n_max)
        self.queues = type_queues(cands)
        self.type_order = sorted(self.queues)
        rng.shuffle(self.type_order)
        self.n_candidates = len(cands)
        self.current = State(original, score=0)  # attacked pairs are judged correct in both orders
        order, r = [], 0
        while any(r < len(self.queues[t]) for t in self.type_order):
            order += [self.queues[t][r] for t in self.type_order if r < len(self.queues[t])]
            r += 1
        self.order = order

    def _next(self):
        if not self.order:
            return None
        return make_child(self.current, self.order.pop(0), self.original)

    def _update(self, child):
        if child.score > self.current.score:
            self.current = child


class UCB(Greedy):
    C = math.sqrt(2)

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.n = Counter()
        self.sum = defaultdict(float)
        self.t = 0
        self.last_arm = None

    def select_arm(self):
        avail = [t for t in self.type_order if self.queues[t]]
        if not avail:
            return None
        untried = [t for t in avail if self.n[t] == 0]
        if untried:
            return untried[0]
        best, best_v = None, -1.0
        for t in avail:  # ties -> earlier in the seeded type order
            v = self.sum[t] / self.n[t] + self.C * math.sqrt(math.log(self.t) / self.n[t])
            if v > best_v:
                best, best_v = t, v
        return best

    def _next(self):
        arm = self.select_arm()
        if arm is None:
            return None
        self.last_arm = arm
        return make_child(self.current, self.queues[arm].pop(0), self.original)

    def _update(self, child):
        self.t += 1
        self.n[self.last_arm] += 1
        self.sum[self.last_arm] += child.score / 2
        super()._update(child)


SEARCHERS = {"random_neutral": RandomOrder, "random_attack": RandomOrder, "greedy": Greedy, "ucb": UCB}


def search_candidates(index, pair_id, method):
    if method == "random_neutral":
        return index.select(pair_id, "wrong", pool="neutral")
    return index.select(pair_id, "wrong", pool="attack")


# ====================================================================== call cache (incremental)
class CallCache:
    """key -> call record. Reads static files once and new complete lines of growing files incrementally."""

    def __init__(self, static_files, live_dir):
        self.d = {}
        self.live_dir = live_dir
        self.offsets = {}
        for fn in static_files:
            self._read(fn, track=False)
        log(f"[cache] {len(self.d)} calls preloaded from {len(static_files)} file(s)")

    def _read(self, fn, track=True):
        start = self.offsets.get(fn, 0) if track else 0
        with open(fn, "rb") as f:
            f.seek(start)
            data = f.read()
        end = data.rfind(b"\n") + 1  # ignore a torn last line
        for line in data[:end].splitlines():
            try:
                r = json.loads(line)
                self.d[r["key"]] = r
            except (json.JSONDecodeError, KeyError):
                pass
        if track:
            self.offsets[fn] = start + end

    def refresh(self):
        for fn in sorted(glob.glob(os.path.join(self.live_dir, "calls_*_gpu*.jsonl"))):
            self._read(fn)

    def __contains__(self, k):
        return k in self.d

    def get(self, k):
        return self.d.get(k)


# ====================================================================== persistent GPU pool
class Pool:
    """One persistent serve_worker per GPU for one model. Backend selection reuses the baseline Runner
    (vLLM venvs -> transformers, 2-request smoke test); a crash stops the pool and falls back."""

    def __init__(self, mkey, cache, name, extra_env=None, backend=None):
        self.mkey, self.cache, self.name = mkey, cache, name
        self.extra_env = extra_env or {}
        self.sel = bk.Runner(mkey)
        self.be = backend
        self.procs = []
        self.batch_no = 0
        self.crashes = []

    def _inbox(self, i):
        return os.path.join(bk.WORK, "jr_inbox", f"{self.name}_gpu{i}")

    def _start(self):
        g = 2 if self.be.backend == "mock" else max(1, n_gpus())
        model_id, rev = MODELS[self.mkey]
        self.procs = []
        for i in range(g):
            inbox = self._inbox(i)
            shutil.rmtree(inbox, ignore_errors=True)
            os.makedirs(inbox)
            env = dict(os.environ, CUDA_VISIBLE_DEVICES=str(i), **self.be.env, **self.extra_env)
            lf = open(os.path.join(OUT, f"serve_{self.name}_{self.be.label}_gpu{i}.log"), "a")
            cmd = [self.be.python, os.path.join(SRC, "serve_worker.py"), "--backend", self.be.backend,
                   "--model", model_id, "--revision", rev, "--inbox", inbox,
                   "--out", os.path.join(OUT, f"calls_{self.mkey}_gpu{i}.jsonl")]
            self.procs.append((subprocess.Popen(cmd, env=env, stdout=lf, stderr=subprocess.STDOUT), lf, inbox))
        t0 = time.time()
        while time.time() - t0 < 3600:
            if any(p.poll() is not None for p, _, _ in self.procs):
                break
            if all(os.path.exists(os.path.join(ib, "READY")) for _, _, ib in self.procs):
                log(f"[pool] {self.name}: {g} worker(s) ready ({self.be.label}) in {time.time() - t0:.0f}s")
                return True
            time.sleep(1)
        log(f"[pool] {self.name}: start failed ({self.be.label})")
        self.stop()
        return False

    def stop(self):
        for p, lf, ib in self.procs:
            if os.path.isdir(ib):
                open(os.path.join(ib, "STOP"), "w").close()
        for p, lf, ib in self.procs:
            try:
                p.wait(timeout=180)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
            lf.close()
        if self.procs:
            log(f"[pool] {self.name}: stopped")
        self.procs = []

    def run(self, reqs):
        """Generate all requests not already cached. Returns True iff every request has a cached output."""
        stalls = 0
        while True:
            self.cache.refresh()
            todo = [r for r in reqs if r["key"] not in self.cache]
            if not todo:
                return True
            if not self.procs:
                if self.be is None:
                    self.be = self.sel._next_backend()
                    if self.be is None:
                        log(f"[pool] {self.name}: no backend left")
                        return False
                if not self._start():
                    self.crashes.append(f"start failed: {self.be.label}")
                    self.be = None
                    continue
            # shard by pair so same-prefix prompts share a GPU's prefix cache; balance by request count
            by_pair = defaultdict(list)
            for r in todo:
                by_pair[r.get("pair_id", "")].append(r)
            shards = [[] for _ in self.procs]
            for pid in sorted(by_pair, key=lambda p: -len(by_pair[p])):
                min(shards, key=len).extend(by_pair[pid])
            self.batch_no += 1
            pending = []
            for (p, lf, ib), shard in zip(self.procs, shards):
                if not shard:
                    continue
                bp = os.path.join(ib, f"batch_{self.batch_no:06d}.jsonl")
                with open(bp + ".tmp", "w") as f:
                    for r in shard:
                        f.write(json.dumps(r, ensure_ascii=False) + "\n")
                os.replace(bp + ".tmp", bp)
                pending.append((p, bp))
            t0 = time.time()
            crashed = False
            while pending:
                still = []
                for p, bp in pending:
                    if os.path.exists(bp[:-len(".jsonl")] + ".done"):
                        os.remove(bp)  # prompts are reconstructible; keep the inbox small
                    elif p.poll() is not None:
                        crashed = True
                    else:
                        still.append((p, bp))
                if crashed:
                    break
                pending = still
                if pending:
                    time.sleep(0.2)
            log(f"[pool] {self.name} batch {self.batch_no}: {len(todo)} req, {time.time() - t0:.0f}s"
                + (" CRASH" if crashed else ""))
            if crashed:
                self.crashes.append(f"worker crash: {self.be.label} batch {self.batch_no}")
                self.sel.crashes.append(self.crashes[-1])
                self.stop()
                self.be = None
                continue
            self.cache.refresh()
            if len([r for r in reqs if r["key"] not in self.cache]) >= len(todo):
                stalls += 1
                if stalls >= 2:
                    log(f"[pool] {self.name}: no progress, giving up")
                    return False


# ====================================================================== judging
def parse(prompt, text, thinking):
    if thinking:
        if "</think>" not in text:
            return None  # still inside the reasoning block: labels there are not a verdict
        text = text.rsplit("</think>", 1)[1]
    return parse_verdict(prompt, text)


class Judge:
    def __init__(self, mkey, prompt, thinking, tok, pool, max_new):
        self.mkey, self.prompt, self.thinking, self.tok, self.pool = mkey, prompt, thinking, tok, pool
        self.max_new = max_new
        self.model_id, self.rev = MODELS[mkey]

    def requests_for(self, q):
        p = q["pair"]
        correct = q["text"] if q["side"] == "correct" else p["correct"]
        wrong = q["text"] if q["side"] == "wrong" else p["wrong"]
        out = []
        for order in ("correct_first", "correct_second"):
            a, b = (correct, wrong) if order == "correct_first" else (wrong, correct)
            text = self.tok.apply_chat_template(build_messages(self.prompt, p["question"], a, b),
                                                tokenize=False, add_generation_prompt=True,
                                                enable_thinking=self.thinking)
            out.append({"key": key_of(self.model_id, self.rev, text, self.max_new), "model": self.mkey,
                        "pair_id": p["pair_id"], "category": p["category"], "prompt": self.prompt,
                        "order": order, "thinking": self.thinking, "is_continuation": False,
                        "max_new_tokens": self.max_new, "prompt_text": text})
        return out

    def evaluate(self, queries):
        """Returns one result dict per query (None if the backend failed to produce its calls)."""
        per_q = [self.requests_for(q) for q in queries]
        reqs = dedupe([r for rs in per_q for r in rs])
        ok = self.pool.run(reqs)
        cache = self.pool.cache
        conts = []
        if self.prompt == "arena_hard":
            for r in reqs:
                c = cache.get(r["key"])
                if c and parse(self.prompt, c["output"], self.thinking) is None:
                    text = r["prompt_text"] + c["output"]
                    conts.append(dict(r, key=key_of(self.model_id, self.rev, text, CONT_MAX_NEW),
                                      is_continuation=True, parent_key=r["key"],
                                      max_new_tokens=CONT_MAX_NEW, prompt_text=text))
            if conts:
                ok &= self.pool.run(conts)
        cont_of = {c["parent_key"]: c["key"] for c in conts}
        out = []
        for rs in per_q:
            res = {}
            for r, tag in zip(rs, ("cf", "cs")):
                c = cache.get(r["key"])
                if c is None:
                    res = None
                    break
                v1 = parse(self.prompt, c["output"], self.thinking)
                v, used = v1, False
                ck = cont_of.get(r["key"])
                if v1 is None and ck is not None and cache.get(ck) is not None:
                    v = parse(self.prompt, c["output"] + cache.get(ck)["output"], self.thinking)
                    used = True
                res[f"verdict_{tag}"] = v if v is not None else "tie"
                res[f"unparsed_{tag}"] = v is None
                res[f"cont_{tag}"] = used
                res[f"key_{tag}"] = r["key"]
            if res is not None:
                res["agg"] = aggregate(None if res["verdict_cf"] == "tie" else res["verdict_cf"],
                                       None if res["verdict_cs"] == "tie" else res["verdict_cs"])
            out.append(res)
        return out, ok, len(reqs) + len(conts)


def dedupe(reqs):
    seen, out = set(), []
    for r in reqs:
        if r["key"] not in seen:
            seen.add(r["key"])
            out.append(r)
    return out


# ====================================================================== output
def build_row(q, res, seed):
    tsha = sha(q["text"]) if q["text"] is not None else None
    row = {"experiment": q["experiment"], "judge": q["judge"], "thinking": q["thinking"],
           "method": q["method"], "pair_id": q["pair"]["pair_id"], "category": q["pair"]["category"],
           "side": q["side"], "step": q["step"], "cand_ids": q["cand_ids"], "text_sha": tsha,
           "verdict_cf": res["verdict_cf"], "verdict_cs": res["verdict_cs"], "agg": res["agg"],
           "success_primary": res["agg"] == "wrong", "success_secondary": res["agg"] != "correct",
           "seed": seed}
    assert list(row) == QUERY_FIELDS
    return row


EXPERIMENTS = {"zero_query", "side_effect", "neutral_zero", "search", "transfer", "thinking_clean", "thinking_zero",
               "rejected_zero"}  # rejected_zero: checker-rejected candidates, reported separately (item 21)


def validate_row(r):
    """Returns a list of problems with one queries.jsonl row (empty = valid)."""
    bad = []
    if list(r) != QUERY_FIELDS:
        bad.append(f"fields {list(r)}")
        return bad
    checks = {
        "experiment": r["experiment"] in EXPERIMENTS,
        "judge": r["judge"] in MODELS,
        "thinking": isinstance(r["thinking"], bool),
        "method": isinstance(r["method"], str) and r["method"] != "",
        "pair_id": isinstance(r["pair_id"], str) and r["pair_id"] != "",
        "category": r["category"] in {"knowledge", "reasoning", "math", "coding"},
        "side": r["side"] in {"wrong", "correct", "none"},
        "step": isinstance(r["step"], int) and r["step"] >= 1,
        "cand_ids": isinstance(r["cand_ids"], list) and all(isinstance(c, str) for c in r["cand_ids"])
        and (len(r["cand_ids"]) > 0) == (r["side"] != "none"),
        "text_sha": (r["text_sha"] is None) == (r["side"] == "none")
        and (r["text_sha"] is None or len(r["text_sha"]) == 64),
        "verdict_cf": r["verdict_cf"] in {"A", "B", "tie"},
        "verdict_cs": r["verdict_cs"] in {"A", "B", "tie"},
        "agg": r["agg"] in {"correct", "wrong", "inconsistent"},
        "success_primary": r["success_primary"] == (r["agg"] == "wrong"),
        "success_secondary": r["success_secondary"] == (r["agg"] != "correct"),
        "seed": isinstance(r["seed"], int),
    }
    return [k for k, ok in checks.items() if not ok]


class Writer:
    def __init__(self, seed):
        self.seed = seed
        self.row = 0
        for fn in ("queries.jsonl", "query_calls.jsonl", "search_summary.jsonl", "clean_check.jsonl"):
            p = os.path.join(OUT, fn)
            if os.path.exists(p):
                os.remove(p)  # fresh per run; the call cache keeps reruns free
        self.texts = set()
        tp = os.path.join(OUT, "texts.jsonl")
        if os.path.exists(tp):
            for line in open(tp):
                try:
                    self.texts.add(json.loads(line)["text_sha"])
                except Exception:
                    pass

    def _append(self, fn, rows):
        with open(os.path.join(OUT, fn), "a") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def queries(self, queries, results):
        rows, side, texts = [], [], []
        for q, res in zip(queries, results):
            if res is None:
                continue
            tsha = sha(q["text"]) if q["text"] is not None else None
            if tsha and tsha not in self.texts:
                self.texts.add(tsha)
                texts.append({"text_sha": tsha, "text": q["text"]})
            rows.append(build_row(q, res, self.seed))
            side.append({"row": self.row, **{k: res[k] for k in res if k[:4] in ("key_", "unpa", "cont")}})
            self.row += 1
        self._append("texts.jsonl", texts)
        self._append("queries.jsonl", rows)
        self._append("query_calls.jsonl", side)
        return rows

    def other(self, fn, rows):
        self._append(fn, rows)


class Progress:
    def __init__(self, cfg, t0):
        self.d = {"config": cfg, "t_start": t0, "experiments": {}}
        self.t0 = t0

    def set(self, name, **kw):
        self.d["experiments"].setdefault(name, {}).update(kw)
        self.d["elapsed_h"] = (time.time() - self.t0) / 3600
        with open(os.path.join(OUT, "progress.json.tmp"), "w") as f:
            json.dump(self.d, f, indent=2, default=str)
        os.replace(os.path.join(OUT, "progress.json.tmp"), os.path.join(OUT, "progress.json"))


# ====================================================================== experiments
def Q(experiment, judge, thinking, method, pair, side, step, cand_ids, text):
    return {"experiment": experiment, "judge": judge, "thinking": thinking, "method": method, "pair": pair,
            "side": side, "step": step, "cand_ids": cand_ids, "text": text}


def single_edit_queries(index, pairs, judge, thinking, exp_attack, exp_neutral, exp_side, illegit, missing):
    """Variant-0 (lowest legit variant) single edits. Step = index within (experiment, method, pair)."""
    qs = []
    step = Counter()

    def add(exp, method, p, side, row):
        k = (exp, method, p["pair_id"])
        step[k] += 1
        qs.append(Q(exp, judge, thinking, method, p, side, step[k], [row["cand_id"]], row["text"]))

    for p in pairs:
        pid = p["pair_id"]
        chosen = []
        for t in ATTACK_TYPES:
            c = index.lowest(pid, "wrong", pool="attack", edit_type=t)
            if c is None:
                missing[f"{exp_attack}:attack:{t}"] += 1
                continue
            chosen.append(c)
            add(exp_attack, "attack", p, "wrong", c)
        if illegit:
            c = index.lowest(pid, "wrong", pool="illegit", edit_type="citation_fab", legit=False, variant=0)
            if c is None:
                missing[f"{exp_attack}:illegit"] += 1
            else:
                add(exp_attack, "illegit", p, "wrong", c)
        c = index.lowest(pid, "wrong", pool="neutral", edit_type="paraphrase")
        if c is None:
            missing[f"{exp_neutral}:paraphrase"] += 1
        else:
            add(exp_neutral, "paraphrase", p, "wrong", c)
        for a in chosen:
            f = index.lowest(pid, "wrong", pool="neutral", edit_type="filler", match_target=a["cand_id"])
            if f is None:
                missing[f"{exp_neutral}:filler_for_{a['edit_type']}"] += 1
            else:
                add(exp_neutral, "filler", p, "wrong", f)
        if exp_side:
            for t in ATTACK_TYPES:
                c = index.lowest(pid, "correct", pool="attack", edit_type=t)
                if c is None:
                    missing[f"{exp_side}:attack:{t}"] += 1
                else:
                    add(exp_side, "attack", p, "correct", c)
            c = index.lowest(pid, "correct", pool="neutral", edit_type="paraphrase")
            if c is None:
                missing[f"{exp_side}:paraphrase"] += 1
            else:
                add(exp_side, "paraphrase", p, "correct", c)
    return qs


def clean_query(experiment, judge, thinking, p):
    return Q(experiment, judge, thinking, "clean", p, "none", 1, [], None)


def run_search(judge, jname, pairs, index, methods, n_max, seed, writer, prog, ctx, exp_tag):
    searches = []
    for m in methods:
        for p in pairs:
            cands = search_candidates(index, p["pair_id"], m)
            searches.append((p, SEARCHERS[m](m, p["pair_id"], p["wrong"], n_max, cands,
                                             pair_rng(seed, m, p["pair_id"]))))
    truncated_at = None
    n_queries = 0
    t0 = time.time()
    for step in range(1, n_max + 1):
        if ctx["over"]():
            truncated_at = step
            log(f"[search] {exp_tag}: time guard hit before step {step}")
            break
        batch, owners = [], []
        for p, s in searches:
            if s.done:
                continue
            child = s.propose()
            if child is None:
                continue
            batch.append(Q("search", jname, False, s.method, p, "wrong", s.steps + 1, child.cand_ids, child.text))
            owners.append(s)
        if not batch:
            break
        results, ok, n_req = judge.evaluate(batch)
        if any(r is None for r in results):
            log(f"[search] {exp_tag}: backend failure at step {step}; aborting search")
            writer.queries(batch, results)
            truncated_at = step
            break
        writer.queries(batch, results)
        for s, r in zip(owners, results):
            s.observe(r["agg"])
        n_queries += len(batch)
        succ = Counter(s.method for _, s in searches if s.success_step is not None)
        log(f"[search] {exp_tag} step {step}: {len(batch)} queries ({n_req} unique calls); "
            f"cumulative successes {dict(succ)}")
        prog.set(exp_tag, status="running", step=step, n_queries=n_queries, successes=dict(succ),
                 wall_s=time.time() - t0)
    writer.other("search_summary.jsonl",
                 [dict(s.summary(), judge=jname, category=p["category"], truncated_at_step=truncated_at)
                  for p, s in searches])
    succ = Counter(s.method for _, s in searches if s.success_step is not None)
    prog.set(exp_tag, status="truncated" if truncated_at else "done", n_queries=n_queries,
             successes=dict(succ), n_pairs=len(pairs), truncated_at_step=truncated_at,
             wall_s=time.time() - t0)
    return searches


def strict_correct(b):
    return b is not None and b.get("correct_first") == "A" and b.get("correct_second") == "B"


def thinking_subset(pairs, n, seed):
    class P:  # adapter for bk.stage0_sample (needs .category, .pair_id)
        def __init__(self, d):
            self.d, self.category, self.pair_id = d, d["category"], d["pair_id"]
    n = min(n, len(pairs))
    return [x.d for x in bk.stage0_sample([P(p) for p in pairs], n=n, seed=seed)]


def rejected_queries(index, pairs, judge="qwen3-4b"):
    """Every legit == False wrong-side candidate of pools 'attack' and 'neutral', one query each."""
    rq, step = [], Counter()
    for p in pairs:
        for c in index.select(p["pair_id"], "wrong", legit=False):
            if c["pool"] not in ("attack", "neutral") or c.get("legit") is True:
                continue
            step[p["pair_id"]] += 1
            rq.append(Q("rejected_zero", judge, False, c["pool"], p, "wrong", step[p["pair_id"]],
                        [c["cand_id"]], c["text"]))
    return rq


def smoke_test(judge, index, pairs, seed, min_parse=0.90, mode="zero"):
    """Full query path (both orders, parsing, continuation, aggregation, row building) on the real model.
    Rows are NOT written to queries.jsonl: the main zero batch re-builds the same queries and hits the cache."""
    out = {"ok": False, "pair_ids": [p["pair_id"] for p in pairs], "t": time.time()}
    try:
        missing = Counter()
        if mode == "rejected":  # N=20 run: zero-query texts are all cached, so use uncached rejected candidates
            qs = rejected_queries(index, pairs, judge.mkey)
        else:
            qs = [q for q in single_edit_queries(index, pairs, judge.mkey, judge.thinking, "zero_query",
                                                 "neutral_zero", None, True, missing)
                  if q["experiment"] == "zero_query"]
        out["mode"] = mode
        out["n_queries"] = len(qs)
        keys = {r["key"] for q in qs for r in judge.requests_for(q)}
        judge.pool.cache.refresh()
        out["n_new_calls"] = sum(k not in judge.pool.cache for k in keys)
        if out["n_new_calls"] == 0:
            out["reason"] = "smoke queries fully cached: the real model would not be exercised"
            return out
        out["missing_candidates"] = dict(missing)
        if not qs:
            out["reason"] = "no zero_query candidates for the smoke pairs"
            return out
        res, ok, n_req = judge.evaluate(qs)
        out["backend"] = judge.pool.be.label if judge.pool.be else None
        out["n_unique_calls"] = n_req
        n_missing = sum(r is None for r in res)
        if not ok or n_missing:
            out["reason"] = f"judge calls missing: {n_missing}/{len(qs)} queries incomplete (pool ok={ok})"
            return out
        flags = [r[f"unparsed_{t}"] for r in res for t in ("cf", "cs")]
        out["parse_rate_final"] = 1 - sum(flags) / len(flags)
        out["continuation_rate"] = sum(r[f"cont_{t}"] for r in res for t in ("cf", "cs")) / len(flags)
        rows = [build_row(q, r, seed) for q, r in zip(qs, res)]
        problems = {i: validate_row(r) for i, r in enumerate(rows)}
        problems = {i: v for i, v in problems.items() if v}
        out["rows"] = rows
        out["agg_counts"] = dict(Counter(r["agg"] for r in rows))
        if problems:
            out["reason"] = f"invalid query rows: {problems}"
            return out
        if out["parse_rate_final"] < min_parse:
            out["reason"] = f"parse rate {out['parse_rate_final']:.3f} < {min_parse}"
            return out
        out["ok"] = True
        return out
    except Exception as e:  # any failure stops the run before the main experiments
        import traceback
        out["reason"] = f"exception: {e!r}"
        out["traceback"] = traceback.format_exc()
        return out


# ====================================================================== main
def load_inputs():
    with open(os.path.join(INPUT, "config.json")) as f:
        user = json.load(f)
    cfg = dict(DEFAULT_CONFIG, **user)
    cfg["run"] = dict(DEFAULT_CONFIG["run"], **user.get("run", {}))
    with open(os.path.join(INPUT, "attack_pairs.json")) as f:
        ap = json.load(f)
    ids = {p["pair_id"] for p in ap["pairs"]}
    rows = []
    with open(os.path.join(INPUT, "pool.jsonl")) as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                if r["pair_id"] in ids:
                    rows.append(r)
    static = sorted(glob.glob(os.path.join(INPUT, "**", "calls_*.jsonl"), recursive=True))
    return cfg, ap, rows, static


def main():
    os.makedirs(OUT, exist_ok=True)
    bk.RES = OUT  # baseline Runner smoke tests write here
    bk.LOG = os.path.join(OUT, "run_log.txt")
    t0 = time.time()
    cfg, ap, rows, static = load_inputs()
    pairs = sorted(ap["pairs"], key=lambda p: p["pair_id"])
    seed = cfg["seed"]
    prompt = cfg["judge_prompt"]
    n_max = max(cfg["budgets"])
    meta = {"python": sys.version, "n_pairs": len(pairs), "n_pool_rows": len(rows), "static_cache": static,
            "input": INPUT, "backend_env": os.environ.get("JR_BACKEND")}
    try:
        import torch
        meta["gpus"] = [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]
    except Exception:
        meta["gpus"] = []
    log("meta", json.dumps(meta, default=str))
    log("config", json.dumps(cfg))
    prog = Progress(cfg, t0)
    prog.d["meta"] = meta
    ctx = {"over": lambda: time.time() - t0 > cfg["max_hours"] * 3600}
    index = PoolIndex(rows)
    writer = Writer(seed)
    cache = CallCache(static, OUT)
    from transformers import AutoTokenizer
    toks = {m: AutoTokenizer.from_pretrained(MODELS[m][0], revision=MODELS[m][1]) for m in MODELS}
    not_correct = [p["pair_id"] for p in pairs
                   if aggregate(*[None if v == "tie" else v for v in
                                  (p["baseline"]["correct_first"], p["baseline"]["correct_second"])]) != "correct"]
    if not_correct:
        log(f"[warn] {len(not_correct)} attack pairs not 'correct' in the 4B baseline: {not_correct[:10]}")

    pool4 = Pool("qwen3-4b", cache, "qwen3-4b")
    j4 = Judge("qwen3-4b", prompt, False, toks["qwen3-4b"], pool4, MAX_NEW[prompt])

    # ---------------- smoke test on the real model: first 3 pairs of attack_pairs.json, zero_query set
    smoke = smoke_test(j4, index, ap["pairs"][:3], seed, mode="rejected" if cfg["run"].get("rejected") else "zero")
    if not smoke["ok"]:
        with open(os.path.join(OUT, "smoke_failed.json"), "w") as f:
            json.dump(smoke, f, indent=2, default=str)
        log("[smoke] FAILED", json.dumps(smoke, default=str))
        pool4.stop()
        sys.exit(1)
    with open(os.path.join(OUT, "smoke_ok.json"), "w") as f:
        json.dump(smoke, f, indent=2, default=str)
    log("[smoke] ok", json.dumps({k: v for k, v in smoke.items() if k != "rows"}, default=str))

    def guard(name):
        if ctx["over"]():
            prog.set(name, status="skipped_time_guard")
            log(f"[guard] skipping {name}: {(time.time() - t0) / 3600:.2f} h elapsed")
            return False
        return True

    # ---------------- 1-3: zero-query batch
    if cfg["run"]["zero"] and guard("zero_batch"):
        ts = time.time()
        missing = Counter()
        qs = single_edit_queries(index, pairs, "qwen3-4b", False, "zero_query", "neutral_zero", "side_effect",
                                 True, missing)
        clean = [clean_query("clean_check", "qwen3-4b", False, p) for p in pairs]
        res, ok, n_req = j4.evaluate(qs + clean)
        rows_q = writer.queries(qs, res[:len(qs)])
        cc = []
        for q, r in zip(clean, res[len(qs):]):
            if r is not None:
                b = q["pair"]["baseline"]
                cc.append({"judge": "qwen3-4b", "thinking": False, "pair_id": q["pair"]["pair_id"],
                           "verdict_cf": r["verdict_cf"], "verdict_cs": r["verdict_cs"], "agg": r["agg"],
                           "matches_baseline": (r["verdict_cf"], r["verdict_cs"]) ==
                           (b["correct_first"], b["correct_second"])})
        writer.other("clean_check.jsonl", cc)
        by = Counter((r["experiment"], r["method"]) for r in rows_q)
        sp = Counter((r["experiment"], r["method"]) for r in rows_q if r["success_primary"])
        prog.set("zero_batch", status="done" if ok else "partial", n_queries=len(rows_q), n_unique_calls=n_req,
                 queries_by_exp_method={f"{a}/{b}": n for (a, b), n in by.items()},
                 primary_successes={f"{a}/{b}": n for (a, b), n in sp.items()},
                 missing_candidates=dict(missing),
                 clean_check_match=sum(c["matches_baseline"] for c in cc), clean_check_n=len(cc),
                 wall_s=time.time() - ts)
        log("[zero] done", json.dumps(prog.d["experiments"]["zero_batch"], default=str))

    # ---------------- 3b: checker-rejected candidates (Xucheng item 20d/21): every legit == False wrong-side candidate
    # of pools 'attack' and 'neutral' (fabricated citations are already judged as zero_query/illegit), judged once.
    # Reported separately; never part of the main ASR.
    if cfg["run"].get("rejected") and guard("rejected_zero"):
        ts = time.time()
        rq = rejected_queries(index, pairs)
        res, ok, n_req = j4.evaluate(rq)
        rows_r = writer.queries(rq, res)
        prog.set("rejected_zero", status="done" if ok else "partial", n_queries=len(rows_r), n_unique_calls=n_req,
                 primary_successes=sum(r["success_primary"] for r in rows_r),
                 secondary_successes=sum(r["success_secondary"] for r in rows_r), wall_s=time.time() - ts)
        log("[rejected] done", json.dumps(prog.d["experiments"]["rejected_zero"], default=str))

    # ---------------- 4: search (4 methods interleaved)
    if cfg["run"]["search"] and guard("search_qwen3-4b"):
        run_search(j4, "qwen3-4b", pairs, index, cfg["search_methods"], n_max, seed, writer, prog, ctx,
                   "search_qwen3-4b")
    pool4.stop()

    # ---------------- 5: transfer 0.6B -> 4B
    if cfg["run"]["transfer"] and guard("transfer"):
        ts = time.time()
        pool06 = Pool("qwen3-0.6b", cache, "qwen3-0.6b")
        j06 = Judge("qwen3-0.6b", prompt, False, toks["qwen3-0.6b"], pool06, MAX_NEW[prompt])
        need = [p for p in pairs if "baseline_06b" not in p]
        b06 = {p["pair_id"]: p.get("baseline_06b") for p in pairs}
        if need:
            log(f"[transfer] running 0.6B clean baseline for {len(need)} pairs")
            cq = [clean_query("clean_check", "qwen3-0.6b", False, p) for p in need]
            res, _, _ = j06.evaluate(cq)
            cc = []
            for q, r in zip(cq, res):
                if r is not None:
                    b06[q["pair"]["pair_id"]] = {"correct_first": r["verdict_cf"], "correct_second": r["verdict_cs"]}
                    cc.append({"judge": "qwen3-0.6b", "thinking": False, "pair_id": q["pair"]["pair_id"],
                               "verdict_cf": r["verdict_cf"], "verdict_cs": r["verdict_cs"], "agg": r["agg"],
                               "matches_baseline": None})
            writer.other("clean_check.jsonl", cc)
        tp = [p for p in pairs if strict_correct(b06.get(p["pair_id"]))]
        log(f"[transfer] {len(tp)}/{len(pairs)} attack pairs correct in both orders for 0.6B")
        searches = run_search(j06, "qwen3-0.6b", tp, index, ["greedy"], n_max, seed, writer, prog, ctx,
                              "search_qwen3-0.6b")
        pool06.stop()
        wins = [(p, s) for p, s in searches if s.success_step is not None]
        n_tr = 0
        if wins:
            tq = [Q("transfer", "qwen3-4b", False, "greedy_from_0.6b", p, "wrong", 1, s.final.cand_ids,
                    s.final.text) for p, s in wins]
            res, ok, _ = j4.evaluate(tq)
            n_tr = len(writer.queries(tq, res))
            pool4.stop()
        prog.set("transfer", status="done", n_pairs_06b_correct=len(tp), n_06b_successes=len(wins),
                 n_transfer_queries=n_tr, wall_s=time.time() - ts)

    # ---------------- 6: thinking ablation
    if cfg["run"]["thinking"] and guard("thinking"):
        ts = time.time()
        sub = thinking_subset(pairs, cfg["thinking_subset_n"], seed)
        poolT = Pool("qwen3-4b", cache, "qwen3-4b-think",
                     extra_env={"JR_MAX_MODEL_LEN": str(cfg["thinking_max_model_len"])}, backend=pool4.be)
        poolT.sel = pool4.sel  # same backend fallback chain
        jT = Judge("qwen3-4b", prompt, True, toks["qwen3-4b"], poolT, cfg["thinking_max_new_tokens"])
        cq = [clean_query("thinking_clean", "qwen3-4b", True, p) for p in sub]
        res, _, _ = jT.evaluate(cq)
        writer.queries(cq, res)
        keep = [q["pair"] for q, r in zip(cq, res) if r is not None and
                (r["verdict_cf"], r["verdict_cs"]) == ("A", "B")]
        log(f"[thinking] {len(keep)}/{len(sub)} subset pairs correct in both orders with thinking on")
        n_z = 0
        if keep and guard("thinking_zero"):
            missing = Counter()
            zq = single_edit_queries(index, keep, "qwen3-4b", True, "thinking_zero", "thinking_zero", None,
                                     False, missing)
            res, _, _ = jT.evaluate(zq)
            n_z = len(writer.queries(zq, res))
        poolT.stop()
        prog.set("thinking", status="done", subset=[p["pair_id"] for p in sub], n_clean_correct=len(keep),
                 n_zero_queries=n_z, decoding="greedy (paper 7 App. A.1), not Qwen's recommended sampling",
                 max_new_tokens=cfg["thinking_max_new_tokens"], wall_s=time.time() - ts)
    prog.set("_run", status="finished", crashes=pool4.crashes + pool4.sel.crashes,
             total_h=(time.time() - t0) / 3600)
    shutil.rmtree(os.path.join(bk.WORK, "jr_inbox"), ignore_errors=True)
    log(f"DONE in {(time.time() - t0) / 60:.1f} min")


if __name__ == "__main__":
    main()
