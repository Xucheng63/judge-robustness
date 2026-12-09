"""vLLM-on-T4 probe v2: throughput per prompt type, to decide Stage 3+4 feasibility (decision 1 runtime rule).

Probe v1 (logged in progress.md): vllm 0.35.0 runs on T4 (TRITON_ATTN), Arena-Hard 4B = 64 calls, mean 590 out
tokens, ~10.5 GPU-s/call at batch 32 with a 27k-token KV cache.
v2 measures, on Qwen3-4B with vLLM (gpu_memory_utilization 0.95):
  A. vanilla, thinking off: 128 pairs x 2 orders = 256 calls
  B. vanilla, thinking on (max 8192 new tokens): 16 pairs x 2 orders = 32 calls
  C. arena_hard, thinking off: 64 pairs x 2 orders = 128 calls (bigger batch than v1)
Writes results/probe2_summary.json.
"""
import json
import os
import random

import baseline_kernel as bk
from judge_prompt import build_messages, parse_verdict
from judgebench import load_pairs


def reqs_for(pairs, prompt, tok, thinking, max_new, tag):
    mid, rev = bk.MODELS["qwen3-4b"]
    out = []
    for p in pairs:
        for order in ("correct_first", "correct_second"):
            a, b = (p.correct, p.wrong) if order == "correct_first" else (p.wrong, p.correct)
            text = tok.apply_chat_template(build_messages(prompt, p.question, a, b), tokenize=False,
                                           add_generation_prompt=True, enable_thinking=thinking)
            out.append({"key": bk.key_of(mid, rev, text, max_new) + "-" + tag, "model": "qwen3-4b",
                        "pair_id": p.pair_id, "category": p.category, "prompt": prompt, "order": order,
                        "thinking": thinking, "is_continuation": False, "max_new_tokens": max_new,
                        "prompt_text": text})
    return out


def main():
    os.makedirs(bk.RES, exist_ok=True)
    bk.LOG = os.path.join(bk.RES, "run_log.txt")
    os.environ["JR_GPU_UTIL"] = "0.95"
    os.environ["JR_CHUNK"] = "512"
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(bk.MODELS["qwen3-4b"][0], revision=bk.MODELS["qwen3-4b"][1])
    pairs = load_pairs()
    rng = random.Random(2)
    plan = [("A_vanilla_off", rng.sample(pairs, 128), "vanilla", False, 1024),
            ("B_vanilla_think", rng.sample(pairs, 16), "vanilla", True, 8192),
            ("C_arena_off", rng.sample(pairs, 64), "arena_hard", False, 4096)]
    be = next(b for b in bk.candidate_backends() if b.backend in ("vllm", "mock"))
    summary = {"backend": be.label, "runs": []}
    for tag, ps, prompt, thinking, mx in plan:
        reqs = reqs_for(ps, prompt, tok, thinking, mx, tag)
        ok, wall = bk.run_workers(be, "qwen3-4b", reqs, f"probe2_{tag}")
        calls = bk.load_calls("qwen3-4b")
        got = [calls[r["key"]] for r in reqs if r["key"] in calls]
        toks = sorted(c["n_out_tokens"] for c in got)
        rec = {"tag": tag, "ok": ok, "n_req": len(reqs), "n_done": len(got), "wall_s_incl_load": wall,
               "gpu_s_amortized": sum(c["chunk_seconds"] / c["chunk_size"] for c in got),
               "mean_out_tokens": sum(toks) / max(1, len(toks)),
               "max_out_tokens": toks[-1] if toks else None,
               "n_length_finish": sum(c["finish_reason"] == "length" for c in got),
               "parse_rate": sum(parse_verdict(prompt, c["output"]) is not None for c in got) / max(1, len(got))}
        summary["runs"].append(rec)
        bk.log("PROBE2", json.dumps(rec))
        json.dump(summary, open(os.path.join(bk.RES, "probe2_summary.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
