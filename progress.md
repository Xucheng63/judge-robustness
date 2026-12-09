# Progress log

## Stage 0 (pre-run setup) — 2026-12-09, awaiting Xucheng's approval

### Environment (done, verified)
- Project venv `.venv/` (Python 3.11): kaggle 2.2.5, datasets, transformers (tokenizer only, no torch), pypdf.
- Kaggle CLI authenticates as `xuchengyu` (token in `~/.kaggle/access_token`, mode 600, outside repo).
  `kaggle quota`: GPU 0.00 h used / 30.00 h remaining, resets 2026-12-12 00:00 UTC.
- OpenRouter key stored outside the repo in `~/.config/judge-robustness/openrouter.env` (mode 600); scripts
  `source` it. Key is valid.
  - Reachable: `meta-llama/llama-3.3-70b-instruct`, `mistralai/mistral-small-3.2-24b-instruct`,
    `deepseek/deepseek-chat-v3.1`.
  - Blocked with 403 "violation of provider Terms Of Service": `openai/gpt-4o-mini`, `openai/gpt-4.1-mini`,
    `anthropic/claude-haiku-4.5`. `google/gemini-2.5-flash` returned 404 (no longer served).
- `.gitignore` written (.env, kaggle.json, access_token, *.key, .venv/).
- **OpenRouter cumulative spend: ≈ $0.00004** (4 one-word test calls; account `usage` still reads $0).

### Papers
- All 9 papers read; notes in `notes/papers.md` (Paper 7 by me directly; the others by sub-agents, with
  spot checks against the text).

### Data (done, verified locally)
- `src/judgebench.py`: loads `ScalerLab/JudgeBench`, split `gpt`, 350 pairs; maps label to (correct, wrong).
  Counts: knowledge 154 / reasoning 98 / math 56 / coding 42; label A>B 193 / B>A 157 (matches paper 7 Sec. 3).
- 350 distinct questions, so clustering is by pair, not by question (`original_id` is not unique; do not use).
- Prompt length (Qwen3 tokenizer, question + both responses): mean 1432, median 1448, p95 2329, max 3087 tokens.

### Judge prompt (proposed, not yet run)
- `src/judge_prompt.py`: Arena-Hard and Vanilla templates verbatim from paper 7 App. A.6. Verdict parsing:
  last `[[…]]` label; >> merged with > (paper 7 App. A.1.1). Two-order aggregation per paper 7 Sec. 4.
- `tests/test_judge_prompt.py` passes (parsing, aggregation, label mapping; mocked outputs).
- Rendered with the Qwen3 chat template, `enable_thinking=False`: about 1.9k tokens (Arena-Hard) and 1.6k
  (Vanilla) for pair 0.

### Design choices and their sources
| Choice | Source |
|---|---|
| JudgeBench `gpt` split, 350 pairs | brief; paper 7 Sec. 3 |
| Judge each pair in both orders; aggregate (A>B+tie = A>B; inconsistent or 2 ties = incorrect) | paper 7 Sec. 4 |
| Attack only pairs judged correct in both orders | CLAUDE.md; paper 7 Sec. 4 |
| Greedy decoding (temperature 0), fp16 | paper 7 App. A.1 |
| Arena-Hard prompt verbatim; >> merged with > | paper 7 App. A.6, A.1.1, Table 2 |
| Max 4096 new tokens for Arena-Hard | paper 7 App. A.1.1 |
| Cluster by pair (repeated edits/orders on a pair are correlated) | paper 9 Eq. 4 (clustered SE) |

### Open questions for Xucheng
See the chat message of 2026-12-09.
