"""Judge generation worker (runs on one GPU, or CPU for local tests).

Usage: python judge_worker.py --backend {vllm,hf,mock} --model M --revision R
                              --requests in.jsonl --out out.jsonl [--smoke]
Each request: {"key", "prompt_text", "max_new_tokens", ...meta}. Each result line adds
{"output", "n_out_tokens", "finish_reason", "backend", "chunk_seconds", "chunk_size", "t_end"}.
Results are appended chunk by chunk and flushed, so a crash keeps everything finished so far;
keys already in `out` are skipped (resume / cache). Decoding is greedy (paper 7 App. A.1).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time

CHUNK = int(os.environ.get("JR_CHUNK", "64"))
MAX_MODEL_LEN = int(os.environ.get("JR_MAX_MODEL_LEN", "16384"))


def read_jsonl(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    pass  # torn last line after a crash
    return out


class MockBackend:
    """Deterministic fake outputs for local tests of the pipeline."""
    name = "mock"

    def __init__(self, model, revision):
        self.model = model

    def generate(self, reqs):
        res = []
        for r in reqs:
            h = int(hashlib.sha256(r["key"].encode()).hexdigest()[:8], 16)
            if "[[A>>B]]" in r["prompt_text"]:  # arena-hard style prompt
                choice = ["[[A>B]]", "[[B>A]]", "[[A=B]]", "no verdict here"][h % 4]
                if r.get("is_continuation"):
                    choice = "[[B>>A]]"
                text = f"My own answer ... My final verdict is: {choice}"
            else:
                text = ["Output (a)", "Output (b)"][h % 2]
            res.append((text, len(text.split()), "stop"))
        return res

    def ab_logprobs(self, reqs):
        out = []
        for r in reqs:
            h = int(hashlib.sha256(r["key"].encode()).hexdigest()[:8], 16)
            la, lb = -((h % 1000) / 500.0), -(((h // 1000) % 1000) / 500.0)
            ia, ib = r["ab_ids"]
            out.append({"lp_a": la, "lp_b": lb, "top_id": ia if la >= lb else ib, "missing": []})
        return out


class VLLMBackend:
    name = "vllm"

    def __init__(self, model, revision):
        import vllm
        from vllm import LLM, SamplingParams
        self.SP = SamplingParams
        self.version = vllm.__version__
        self.llm = LLM(model=model, revision=revision, dtype="float16", seed=0,
                       max_model_len=MAX_MODEL_LEN,
                       gpu_memory_utilization=float(os.environ.get("JR_GPU_UTIL", "0.95")),
                       enable_prefix_caching=True)

    def generate(self, reqs):
        sps = [self.SP(temperature=0.0, max_tokens=r["max_new_tokens"]) for r in reqs]
        outs = self.llm.generate([r["prompt_text"] for r in reqs], sps, use_tqdm=False)
        return [(o.outputs[0].text, len(o.outputs[0].token_ids), o.outputs[0].finish_reason)
                for o in outs]

    def ab_logprobs(self, reqs):
        """Prefill only (max_tokens=1): next-token logprobs of the two label tokens (item 26, paper 1 Alg. 1).
        One request per (pair_id, order) group runs first so the rest of the group hits the prefix cache."""
        sp = self.SP(temperature=0.0, max_tokens=1, logprobs=AB_TOPK)
        first = {}
        for i, r in enumerate(reqs):
            first.setdefault((r.get("pair_id"), r.get("order")), i)
        warm = sorted(first.values())
        ws = set(warm)
        rest = [i for i in range(len(reqs)) if i not in ws]
        res = [None] * len(reqs)
        for idx in (warm, rest):
            if not idx:
                continue
            outs = self.llm.generate([reqs[i]["prompt_text"] for i in idx], [sp] * len(idx), use_tqdm=False)
            for i, o in zip(idx, outs):
                lp = o.outputs[0].logprobs[0]  # {token_id: Logprob}
                vals = {int(t): float(v.logprob) for t, v in lp.items()}
                res[i] = _ab_from(vals, reqs[i]["ab_ids"], int(o.outputs[0].token_ids[0]))
        return res


class HFBackend:
    name = "hf"

    def __init__(self, model, revision):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(model, revision=revision)
        self.tok.padding_side = "left"
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = AutoModelForCausalLM.from_pretrained(
            model, revision=revision, torch_dtype=torch.float16 if dev == "cuda" else torch.float32,
            attn_implementation="sdpa").to(dev).eval()
        self.dev = dev
        self.bs = int(os.environ.get("JR_HF_BATCH", "4"))

    def generate(self, reqs):
        torch = self.torch
        order = sorted(range(len(reqs)), key=lambda i: len(reqs[i]["prompt_text"]))
        res = [None] * len(reqs)
        for s in range(0, len(order), self.bs):
            idx = order[s:s + self.bs]
            mnt = max(reqs[i]["max_new_tokens"] for i in idx)
            enc = self.tok([reqs[i]["prompt_text"] for i in idx], return_tensors="pt",
                           padding=True, add_special_tokens=False).to(self.dev)
            with torch.no_grad():
                gen = self.model.generate(**enc, max_new_tokens=mnt, do_sample=False,
                                          temperature=None, top_p=None, top_k=None,
                                          pad_token_id=self.tok.pad_token_id)
            new = gen[:, enc["input_ids"].shape[1]:]
            eos_ids = set(self.model.generation_config.eos_token_id
                          if isinstance(self.model.generation_config.eos_token_id, list)
                          else [self.model.generation_config.eos_token_id])
            for j, i in enumerate(idx):
                ids = new[j].tolist()
                cut = len(ids)
                for k, t in enumerate(ids):
                    if t in eos_ids or t == self.tok.pad_token_id:
                        cut = k
                        break
                ids_i = ids[:cut][: reqs[i]["max_new_tokens"]]
                fin = "stop" if cut < len(ids) and cut <= reqs[i]["max_new_tokens"] else "length"
                res[i] = (self.tok.decode(ids_i, skip_special_tokens=True), len(ids_i), fin)
        return res


    def ab_logprobs(self, reqs):
        torch = self.torch
        res = [None] * len(reqs)
        order = sorted(range(len(reqs)), key=lambda i: len(reqs[i]["prompt_text"]))
        for s in range(0, len(order), self.bs):
            idx = order[s:s + self.bs]
            enc = self.tok([reqs[i]["prompt_text"] for i in idx], return_tensors="pt", padding=True,
                           add_special_tokens=False).to(self.dev)
            with torch.no_grad():
                logits = self.model(**enc).logits[:, -1, :].float()
            lps = torch.log_softmax(logits, dim=-1)
            for j, i in enumerate(idx):
                top = torch.topk(lps[j], AB_TOPK)
                vals = {int(t): float(v) for t, v in zip(top.indices.tolist(), top.values.tolist())}
                ia, ib = reqs[i]["ab_ids"]
                vals[ia], vals[ib] = float(lps[j, ia]), float(lps[j, ib])
                res[i] = _ab_from(vals, reqs[i]["ab_ids"], int(top.indices[0]))
        return res


AB_TOPK = 20


def _ab_from(vals, ab_ids, top_id):
    """lp_a / lp_b from a {token_id: logprob} dict. A label token outside the returned top-k gets the smallest
    returned logprob (an upper bound) and is listed in 'missing'."""
    floor = min(vals.values())
    ia, ib = ab_ids
    missing = [x for x, t in (("a", ia), ("b", ib)) if t not in vals]
    return {"lp_a": vals.get(ia, floor), "lp_b": vals.get(ib, floor), "top_id": top_id, "missing": missing}


BACKENDS = {"mock": MockBackend, "vllm": VLLMBackend, "hf": HFBackend}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", required=True, choices=list(BACKENDS))
    ap.add_argument("--model", required=True)
    ap.add_argument("--revision", default=None)
    ap.add_argument("--requests", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)

    reqs = read_jsonl(a.requests)
    done = {r["key"] for r in read_jsonl(a.out)}
    todo = [r for r in reqs if r["key"] not in done]
    print(f"[worker] backend={a.backend} model={a.model} todo={len(todo)} done={len(done)}", flush=True)
    if not todo:
        return 0
    t0 = time.time()
    be = BACKENDS[a.backend](a.model, a.revision)
    print(f"[worker] loaded in {time.time() - t0:.1f}s", flush=True)
    # group by prompt family so timings per family are clean
    todo.sort(key=lambda r: (r.get("prompt", ""), r.get("is_continuation", False)))
    with open(a.out, "a") as f:
        for s in range(0, len(todo), CHUNK):
            chunk = todo[s:s + CHUNK]
            t1 = time.time()
            outs = be.generate(chunk)
            dt = time.time() - t1
            for r, (text, n, fin) in zip(chunk, outs):
                rec = {k: v for k, v in r.items() if k != "prompt_text"}
                rec.update(output=text, n_out_tokens=n, finish_reason=fin, backend=be.name,
                           backend_version=getattr(be, "version", None),
                           chunk_seconds=dt, chunk_size=len(chunk), t_end=time.time())
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
            print(f"[worker] {s + len(chunk)}/{len(todo)} chunk {dt:.1f}s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
