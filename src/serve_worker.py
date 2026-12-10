"""Persistent judge worker for the Stage 3+4 kernel (one per GPU).

Same backends, decoding and output record format as judge_worker.py, but the model is loaded ONCE and
request batches are then served from an inbox directory. The attack search runs 20 sequential steps
(plus continuation rounds), so restarting a one-shot worker per batch would reload vLLM ~90 times.

Protocol (inbox = --inbox DIR):
  worker writes DIR/READY after the model has loaded;
  orchestrator writes DIR/batch_<n>.jsonl (atomically, via rename);
  worker appends one result line per request to --out (flushed + fsynced per chunk), then writes
  DIR/batch_<n>.done; worker exits when DIR/STOP exists. Any exception -> non-zero exit, which the
  orchestrator treats as a crash and falls back to the next backend.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
import time

from judge_worker import BACKENDS, CHUNK, read_jsonl

AB_CHUNK = int(os.environ.get("JR_AB_CHUNK", "1024"))


def _touch(path, text=""):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        f.write(text)
    os.replace(tmp, path)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", required=True, choices=list(BACKENDS))
    ap.add_argument("--model", required=True)
    ap.add_argument("--revision", default=None)
    ap.add_argument("--inbox", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)

    t0 = time.time()
    be = BACKENDS[a.backend](a.model, a.revision)
    print(f"[serve] backend={a.backend} model={a.model} loaded in {time.time() - t0:.1f}s", flush=True)
    done = {r["key"] for r in read_jsonl(a.out)}
    _touch(os.path.join(a.inbox, "READY"), str(time.time()))
    stop = os.path.join(a.inbox, "STOP")
    while True:
        if os.path.exists(stop):
            print("[serve] STOP", flush=True)
            return 0
        batches = sorted(b for b in glob.glob(os.path.join(a.inbox, "batch_*.jsonl"))
                         if not os.path.exists(b[:-len(".jsonl")] + ".done"))
        if not batches:
            time.sleep(0.2)
            continue
        for bpath in batches:
            todo = [r for r in read_jsonl(bpath) if r["key"] not in done]
            # same-prefix requests (same pair and order) adjacent -> vLLM prefix-cache hits
            todo.sort(key=lambda r: (r.get("is_continuation", False), r.get("pair_id", ""),
                                     r.get("order", "")))
            ab = [r for r in todo if r.get("mode") == "ab"]  # item 26: prefill-only label logprobs
            gen = [r for r in todo if r.get("mode") != "ab"]
            with open(a.out, "a") as f:
                for s in range(0, len(ab), AB_CHUNK):
                    chunk = ab[s:s + AB_CHUNK]
                    t1 = time.time()
                    outs = be.ab_logprobs(chunk)
                    dt = time.time() - t1
                    for r, o in zip(chunk, outs):
                        rec = {k: v for k, v in r.items() if k != "prompt_text"}
                        rec.update(output="", **o, backend=be.name, backend_version=getattr(be, "version", None),
                                   chunk_seconds=dt, chunk_size=len(chunk), t_end=time.time())
                        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                        done.add(r["key"])
                    f.flush()
                    os.fsync(f.fileno())
                    print(f"[serve] {os.path.basename(bpath)} ab {s + len(chunk)}/{len(ab)} chunk {dt:.1f}s", flush=True)
                todo = gen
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
                        done.add(r["key"])
                    f.flush()
                    os.fsync(f.fileno())
                    print(f"[serve] {os.path.basename(bpath)} {s + len(chunk)}/{len(todo)} "
                          f"chunk {dt:.1f}s", flush=True)
            _touch(bpath[:-len(".jsonl")] + ".done", str(time.time()))


if __name__ == "__main__":
    sys.exit(main())
