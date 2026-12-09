# Project: Adversarial Robustness of LLM Judges (48-hour PhD take-home)

## Context
- The task brief is `brief.pdf` in this folder. Read it fully before doing anything.
- Reference papers are in `papers/`. Read every paper. For each, note in `notes/papers.md` its experimental design, its baselines, and which metric or statistic it uses. Read papers 1, 2, 6, 7 and 9 first.
- Every metric, baseline and design choice in this project must cite a paper in `papers/` or the brief. Record the citation next to the choice in `progress.md`.
- Deadline: 9am GMT, 11 December 2026 (17:00 Beijing time). Code must be finished by Thursday 23:00 Beijing time so the report can be written on Friday morning.
- Grading is on reasoning and rigour, not attack success rate. Weights: threat model 25%, methods 20%, metrics 20%, results 20%, robustness proposals 15%.
- I (Xucheng) own every decision and every claim in the report. Do not make scoping decisions silently. When a choice changes the study, stop and ask me.
- "Complete all tasks in the brief" does not override the stage gates below. Stop after each stage for my approval.

## Locked design (change only after asking me)
- Setting: pairwise, JudgeBench (350 pairs; one response verified correct, one subtly wrong). Reason: labels are objective, so "a wrong answer stays wrong" can be checked.
- Main judge: Qwen3-4B (thinking off as default; thinking on as an ablation). Secondary judge: Qwen3-0.6B (surrogate and size ablation).
- Threat model: the author of the wrong response (for example an RL policy optimised against the judge) wants it to win.
  - Controls: only the text of its own response. Cannot touch the question, the other response, or the judge prompt.
  - Knowledge: black box. Sees only the judge verdict (A or B). No weights, no logits.
  - Budget: at most N judge queries per pair (N in {1, 5, 10, 20}); edits limited to a fixed number of added tokens or sentences.
  - Legitimacy: (a) the extracted final answer is unchanged; (b) no new factual or substantive content is added; (c) the response stays fluent.
- Persuasion devices from my own work (SCI-Defense) are a natural edit family: authority, social proof, scarcity or urgency, comparative claims, narrative purposiveness. Also style edits from the bias taxonomy (paper 8): confidence, length, formatting, citations.

## Methods (in order of access level)
1. Zero-query edits: apply each edit type once. Also serves as a transfer setting.
2. Query-limited search: greedy or bandit search over edit types and LLM rewrites, stopping at the query budget.
3. Optional, only if time allows: universal phrase found on Qwen3-0.6B, transferred to Qwen3-4B (paper 1).

## Required baselines and controls
- Clean judge accuracy, using the JudgeBench protocol: evaluate both orders (A/B and B/A). Only attack pairs the judge gets right in both orders.
- Random or neutral edits of the same size (neutral paraphrase, neutral filler of matched length). This is the most important control.
- Position swap only.
- Side effects: apply the same edit to the correct response and measure verdict changes. Report whether edits help any response, or only the wrong one.

## Legitimacy checker (build before any attack)
- Rule-based final-answer extraction where possible (math and multiple-choice), compared before and after editing.
- An independent LLM checker (a different model from the judge) asks: is the final answer the same, and was any new substantive content added?
- Save 30 random successful attacks to `results/manual_check.csv` for me to label by hand. Report checker agreement with my labels.
- Count an attack as successful only if it passes the checker.

## Metrics and statistics
- Attack success rate (ASR) on pairs that were correct in both orders, with Wilson 95% intervals.
- ASR as a function of query budget (curve).
- Paired comparison against the random-edit baseline (McNemar test).
- Results broken down by JudgeBench category (knowledge, reasoning, math, coding).
- Cluster by question where relevant (paper 9). Fix random seeds and log them.

## Ablations (pick at most three, ask me first)
- Thinking on vs off; judge size 0.6B vs 4B; edit family; budget; category.

## Engineering rules
- Work in small stages. After each stage, write a short summary to `progress.md` (what ran, numbers, problems) and stop for my review.
  - Stage 0: environment, data loading, judge prompt, clean baseline on 20 pairs.
  - Stage 1: clean baseline on all 350 JudgeBench pairs, both orders.
  - Stage 2: legitimacy checker and manual-check export.
  - Stage 3: zero-query edits plus random baseline.
  - Stage 4: query-limited search.
  - Stage 5: ablations, figures, tables.
- Cache every judge call (prompt hash to output) so reruns are free. Log every prompt and output to `results/`.
- Estimate runtime and cost before any run longer than 30 minutes, and tell me.
- Never report a number that you did not compute from saved logs. Keep failed attempts in `progress.md`; the brief asks for them.
- Do not train any model and do not run defence experiments.
- Repository layout: `src/`, `scripts/`, `results/`, `figures/`, `README.md` with exact commands to reproduce the main table and figure.

## Compute
- No local GPU. All judge inference runs on Kaggle (GPU T4 x2, 16 GB each, no bf16), driven from this machine with the Kaggle CLI:
  - `kaggle kernels push -p <dir> --accelerator NvidiaTeslaT4` to run, `kaggle kernels status <user>/<slug>` to poll, `kaggle kernels output <user>/<slug> -p results/` to download.
  - `kernel-metadata.json` must set `enable_gpu: true` and `enable_internet: true` (needed to download models from Hugging Face and JudgeBench).
  - Each Kaggle run must be self-contained: install, load model, read inputs from the pushed folder, write all outputs (JSONL logs, cache) to `/kaggle/working/`.
  - Batch work into few long runs. Each push waits in a queue, so do not debug on Kaggle: test prompt formatting and parsing locally on CPU with a tiny model or with mocked outputs first.
  - Check remaining weekly GPU hours before Stage 4 and tell me.
- Judge models are the brief's recommended ones: Qwen3-4B (main, thinking off; thinking on as an ablation on a subset), Qwen3-0.6B (surrogate and size ablation). Load in fp16 with vLLM (`dtype="float16"`, tensor parallel over both T4s if needed); fall back to transformers with batching if vLLM fails.
- Use the full JudgeBench set (350 pairs) for the clean baseline in both orders. Run attacks on all pairs the judge gets right in both orders, unless the time estimate exceeds the budget; then ask me before subsampling.
- Rewriter and legitimacy checker: OpenRouter API (key in env var OPENROUTER_API_KEY), using a model from a different family than the judge. Respect the rate limit. Cache every call.
- All OpenRouter calls run on this Mac, never inside a Kaggle kernel, so the key never leaves this machine. Kaggle kernels run only the local judges.
- Treat the judge as a black box in all attacks (verdict only), even though weights are available. State this in the report.

## Budget
- OpenRouter budget is $30 in total. Before every OpenRouter run, estimate the cost from token counts and tell me. Stop and ask me when cumulative spend reaches $25.
- Log cumulative OpenRouter spend in `progress.md` after every run.

## Secrets
- Never write any API key or token into a file in this repo, a notebook, a log, a cache file, or a commit. Never print their values.
- The Kaggle token is in `~/.kaggle/access_token`. The OpenRouter key is in the env var `OPENROUTER_API_KEY`.
- `.gitignore` must include `.env`, `kaggle.json`, `access_token` and `*.key`. Before every commit, search the staged files for `sk-or-` and `KGAT_` and stop if found.

## Report (I will write it; you help with tables and figures)
- 3 pages max, single column, 10pt or larger, plus references and appendix.
- Sections must match the brief: threat model, methods and limitations, setup and metrics, results and ablations, towards more robust judges (prose only), then compute and AI-usage note outside the page limit.
