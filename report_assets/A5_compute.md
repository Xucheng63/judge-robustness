**Table A5. Compute and AI usage**

| Item | Amount |
|---|---|
| **Kaggle GPU runs (2x Tesla T4, fp16, vLLM 0.35.0; session hours from the kernel log)** | |
| judge-robustness-baseline v2 (Stage 0+1, Vanilla; vLLM) | 0.54 h |
| judge-robustness-vllm-probe v1 | 0.25 h |
| judge-robustness-vllm-probe v2 | 0.69 h |
| judge-robustness-baseline-ah (Arena-Hard clean baseline) | 1.64 h |
| judge-robustness-attack (60 pairs, N <= 10, transfer, thinking) | 3.32 h |
| judge-robustness-attack-ext (100 pairs, N <= 10) | 1.66 h |
| judge-robustness-attack-n20 (N = 11-20 + rejected candidates) | 1.47 h |
| judge-robustness-universal-phrase (item 26) | 2.34 h |
| judge-robustness-universal-q0 (item 28) | 0.13 h |
| Sum of logged sessions | 12.04 h |
| Kaggle quota used, final reading 2026-12-10 13:52:43 UTC (results/logs/kaggle_quota_final.txt; includes boot/queue overhead and the stopped transformers v1 run) | 13.05 h of 30 |
| **OpenRouter API (Mac only; key never sent to Kaggle)** | |
| Attack/filler snippet generation (meta-llama/llama-3.3-70b-instruct) | $0.69 |
| Neutral paraphrases (meta-llama/llama-3.3-70b-instruct) | $0.94 |
| LLM legitimacy checker (deepseek/deepseek-chat-v3.1) | $2.86 |
| Total OpenRouter spend (budget $30) | $4.49 |
| **Models** | |
| Judges: Qwen/Qwen3-4B (rev 1cfa9a7), Qwen/Qwen3-0.6B (rev c1899de); greedy, fp16 | - |
| Rewriter: meta-llama/llama-3.3-70b-instruct; checker: deepseek/deepseek-chat-v3.1 | - |
| AI assistant: Claude Code (Anthropic Claude) for code, analysis scripts, tables and figures; all decisions and claims by Xucheng | - |
| **Failed attempts (kept, per the brief)** | |
| Baseline v1 on transformers: vLLM venv failed (no ensurepip on Kaggle Python 3.13); fell back to transformers, too slow (Stage 0 unfinished after 27 min); stopped, no outputs | about 0.7 h (shared with probe v1) |
| First vLLM install: fixed by creating the venv with uv | - |
| Arena-Hard baseline queued behind the attack kernels (2-session limit): cancelled before start, re-pushed after the attacks | 0 h |
| N = 20 replay gate: 156 calls missing until the Stage 1 caches were added (byte-identical paraphrases); led to the no-op exclusion (item 22) | - |

Kaggle counts session hours (2xT4 for 1 h = 1 quota hour). All judge calls are cached by sha256(model, revision, prompt, max_new_tokens, greedy); reruns are free.
