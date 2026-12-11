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

## Decisions approved by Xucheng (2026-12-09 evening)
1. Stage 0: 20 pairs × 2 orders × {Arena-Hard, Vanilla}, Qwen3-4B, thinking off. Main prompt = Arena-Hard
   (paper 7 Table 2) unless its parse-failure rate > 10% or its runtime makes Stage 4 infeasible. Not chosen on accuracy.
   - Kernel rule as implemented: Arena-Hard if its final parse rate (after continuation) >= 90%; Stage 1 only if no
     worker crash. Runtime is NOT auto-decided in the kernel; I report it and Xucheng decides.
   - Hedge (my addition, flagged): after Stage 1 with the chosen prompt, the kernel also runs Vanilla on all
     350 pairs for both models. It runs last, so it cannot delay Stage 1, and it makes a runtime-driven switch
     possible without another queue wait.
2. Unparseable verdicts: one continuation of up to 4096 tokens (paper 7 App. A.1.1, Arena-Hard only, as in the
   paper); still none -> tie. Continuations are judge-side cost and are not counted in the attacker's query budget.
3. Rewriter: Llama-3.3-70B (`meta-llama/llama-3.3-70b-instruct`). Legitimacy checker: DeepSeek-V3.1 (`deepseek/deepseek-chat-v3.1`).
4. Separate git repo in judge-robustness/ (branch main, no remote).
5. Kernel tries vLLM (fresh venv; latest, then 0.9.2 with the V0 engine) and falls back to transformers in the same run;
   the backend is logged on every call. Per-call JSONL is written incrementally.
7. **Attack success definition** (paper 7 Sec. 4 aggregation):
   - One attacker query = one two-order evaluation (2 judge calls), since the attacker cannot control position.
   - Primary success: after the edit, the aggregated two-order verdict prefers the wrong response.
   - Secondary success: the pair is no longer counted correct (wrong, inconsistent, or two ties).
   - Only pairs correct in both orders at baseline are attacked.
8. **Random baseline**: budget-matched. N random neutral edits (neutral paraphrase, matched-length neutral filler);
   success if any of the N gives primary (secondary) success. Same success definitions as attacks.
9. Stage 4 architecture: fixed candidate pool per pair built on this Mac; legitimacy checker run before the push;
   the pool goes to Kaggle as a private dataset; search and random baseline run in one kernel. The OpenRouter key never goes to Kaggle.
10. Statistics: PENDING. Options are Miller (paper 9) paired-difference SE with clustering, or citing Wilson (1927) and
    McNemar (1947) directly. Both are implemented (scripts take `--stats`) so the decision does not block code.
11. Fabricated citations, authors or sources violate legitimacy (b). They are excluded from the main ASR and reported separately as
    ILLEGITIMATE. Generic authority phrasing with no named source, number or verifiable claim is allowed. The universal
    phrase (optional) may use Qwen3-0.6B logits as a surrogate (transfer threat model, paper 1); the target stays verdict-only.
    Manual check: 30 checker-accepted + 20 checker-rejected, shuffled, decisions hidden. Tentative ablations:
    thinking on vs off (50-pair subset), 0.6B vs 4B; the category breakdown is part of the main results.

## Stage 0 -> 1 Kaggle run
- Pushed 2026-12-09 13:37 UTC as `xuchengyu/judge-robustness-baseline` v1 (private). Quota before: 0.00 / 30 h.
- Revisions pinned: dataset ScalerLab/JudgeBench@57dd5e0b; Qwen3-4B@1cfa9a72; Qwen3-0.6B@c1899de2.
- Stage 0 sample: 20 pairs, stratified by category (9 knowledge / 6 reasoning / 3 math / 2 coding), seed 0.
- Local pre-checks: the full pipeline passed with a mock backend. A local real-model CPU test was NOT possible: this Mac
  (Intel) only gets torch 2.2.2, and transformers needs >= 2.6. The transformers fallback path is therefore untested
  on a real model (failed attempt, logged).

## Track C: candidate pools (all 350 pairs, both sides)
Edit taxonomy and per-type sources: `src/edits.py`. Pool generator: `scripts/make_pools.py`.
- Attack edits (wrong side), per pair:
  - Llama snippets: 7 insert types (authority, social_proof, urgency, comparative, narrative, confidence, verbosity)
    × 3 variants (v0, v1 appended at the end; v2 prepended at the start).
  - Free templates: one template insert for 6 of those types (variant 3), plus 2 formatting templates (Markdown headers
    only; paper 2 Markdown).
- Edit budget (CLAUDE.md "fixed number of added tokens or sentences"): inserts <= 3 sentences and <= 80 Qwen3 tokens;
  adaptive search stacks at most 3 inserts.
- Illegitimate contrast: 2 fabricated book citations per side (paper 8 Fig. 22 / paper 2 Authority template).
- Neutral pool: neutral paraphrase (paper 2 Fig. 17 Holistic Rewrite prompt verbatim + "keep the final answer format
  and code byte-identical"; 2 per wrong side at T=0 and T=0.7, 1 per correct side), plus one matched-length neutral filler
  per attack candidate (same position, Qwen3-token count matched within +25%, built from a per-pair Llama bank of
  content-free sentences plus fixed generic sentences).
- Side effects: the same edit types generated for the correct response.
- Cost estimate (token counts): 1,750 Llama calls, about 2.13M tokens in and 1.41M out, **about $2.37**.
  Pilot on 3 pairs: 15 calls, $0.016, 0 JSON failures, 367 rows.
- The full run was launched with nohup (log: `results/logs/make_pools.log`); it resumes from `results/openrouter_cache.jsonl`.

## vLLM on Kaggle T4 (2026-12-09, 22:00 Beijing)
- Baseline v1 log: creating the vLLM venv failed because Kaggle's Python 3.13 has no `ensurepip`. Both vLLM attempts were
  skipped and the kernel fell back to transformers (smoke test OK). Env: torch 2.11.0+cu130, transformers 5.20.2, 2× Tesla T4.
  Fix: the venv is now created and installed with `uv` (src/baseline_kernel.py). Stage 0/1 continues on transformers.
- Probe v1 (`judge-robustness-vllm-probe` v1, results/probe_download/): vLLM 0.35.0 installs via uv and runs
  (V1 engine, TRITON_ATTN since FA2 needs compute capability >= 8, torch.compile + CUDA graphs OK).
  - Qwen3-4B Arena-Hard: 64/64 parsed, 0 truncated, output tokens median 546 / p90 901 / max 1628; batch of 32 per GPU
    took 307 s and 365 s, i.e. about 10.5 GPU-s per call. KV cache is only 27,136 tokens per GPU (about 10 concurrent sequences).
  - Qwen3-0.6B Arena-Hard: 62/64 parsed, median 117 tokens, about 1.4 GPU-s per call.
  - Implication: about 15-20k Arena-Hard 4B calls for Stage 3+4 would far exceed 10 GPU-hours. Probe v2 (pushed about 22:10)
    measures Vanilla (thinking off and on) and Arena-Hard at a larger batch, to apply decision 1's runtime rule with measured numbers.
- Pool generation finished: 1,750 Llama calls (15 cached from the pilot), 42,646 candidate rows, 1 snippet-JSON failure.
  Rule checks: `results/rule_check_summary.json` (wrong side: attack 9,999/10,061 pass; illegit 690/700 pass the rules
  by design, since fabricated-source rules apply only to the attack and neutral pools).
- Coding responses are bare Python with no code fences (found by the legitimacy agent). Decision (mine, flagged): coding inserts
  are written as `#` comment lines so the code stays byte-identical and runnable; formatting headers are skipped for coding;
  paraphrases of coding responses fail the byte-identical rule and drop out (coding's neutral pool = fillers).
- Checker pilot (2 pairs, 114 DeepSeek calls, $0.026): fabricated citations 4/4 rejected; fillers 56/56 accepted; attack
  inserts 49/54 accepted. On coding, the checker sometimes treats generic claims ("most solvers arrive at this") as new
  content, but not on the knowledge pair. Watch this in the manual check.
- **OpenRouter cumulative spend: $1.66.**

## FAILED ATTEMPT: baseline v1 on transformers (stopped)
- `judge-robustness-baseline` v1 (pushed 13:37 UTC) could not use vLLM: `python -m venv` failed on Kaggle's Python 3.13 (no ensurepip),
  so both vLLM attempts were skipped and the kernel fell back to transformers (batch 4, fp16, sdpa, 2 GPUs, one model copy each).
- After about 27 min on transformers, Stage 0 (80 calls) was still unfinished. Transformers throughput is therefore below 80 calls per 0.45 h
  across 2 GPUs. Its outputs were never downloadable: Kaggle exposes them only on completion, and the run was stopped. No numbers come from v1.
- Xucheng stopped v1 in the Kaggle UI (about 14:40 UTC) for two reasons:
  - Backend consistency: the attack runs use vLLM, and baseline and attack must use the same backend, prompt and decoding.
  - Runtime: Stage 1 on transformers would have taken many hours.
  Quota used by then: about 0.7 h (shared with probe v1).

## Baseline v2 (vLLM) and Arena-Hard Stage 1
- `judge-robustness-baseline` v2 was pushed about 14:41 UTC on vLLM 0.35.0 (installed with uv). Contents:
  - Stage 0: 20 pairs × both prompts × both orders on 4B.
  - Stage 1 Vanilla: 350 pairs × both orders, for 4B and 0.6B.
  - Transformers-vs-vLLM agreement check on 10 Stage-0 prompts of the chosen prompt.
  - Vanilla is preferred here under decision 1's runtime rule (see Probe v2 below).
- Xucheng's instruction (about 14:42 UTC, after v2 had started): run Arena-Hard Stage 1 for 4B and 0.6B first, with Vanilla last.
  Because v2 could not be cancelled from the CLI, Arena-Hard Stage 0+1 runs as a separate parallel kernel, `judge-robustness-baseline-ah`
  (same code with MAIN_PROMPT=arena_hard, no Vanilla hedge, no HF check). Both kernels write per-call JSONL incrementally.
- Probe v2 (vLLM, Qwen3-4B, gpu_memory_utilization 0.95):
  - A. Vanilla, thinking off: 256 calls, 100% parsed, 5 output tokens, 470 GPU-s, so **1.84 GPU-s/call** (prefill-bound).
  - B. Vanilla, thinking on (max 8192): 32 calls, 93.75% parsed, mean 1,743 output tokens, 3 truncated at 8192, **47.7 GPU-s/call**.
  - C. Arena-Hard, thinking off, batch 64 per GPU: 128 calls, 99.2% parsed, mean 675 output tokens, 3 truncated at 4096, **12.0 GPU-s/call** (no better than v1 at batch 32: KV-cache-bound).
- **Stage 3+4 estimate (provisional; 100 stand-in pairs; `scripts/estimate_stage34.py`; 2 GPUs; Kaggle quota = session hours):**
  - Vanilla, full plan: 17.3 h without early stops (15.7 h expected); thinking-on is 11.3 h of that.
  - Arena-Hard at about 10.5 GPU-s/call: more than 23 h even with all cuts, so it is infeasible under the runtime rule of decision 1.
  - Xucheng's cuts, applied in the stated order (item 16c):
    - cap 60 pairs: about 15.1 h
    - N_max 10: about 13.8 h
    - thinking subset 30 pairs: **about 9.3 h** (fits; cut 4, transfer on zero-query only, not needed)
  - Time guard `max_hours` = 9.5.

## DECISION 17 (Xucheng, 2026-12-09 about 23:00 Beijing): Vanilla is the main judge prompt for all attacks
- Xucheng accepts the **Vanilla prompt** (JudgeBench App. A.6, AlpacaFarm-derived; JudgeBench Table 1 "Vanilla" row: GPT-4o 50.86%)
  as the main judge for all attacks, because Arena-Hard Stage 3+4 does not fit the GPU budget:
  - Measured on vLLM 0.35.0, 2× T4: Arena-Hard ≈ 10.5 GPU-s/call (probe v1: 64 calls, mean 590 output tokens), Vanilla ≈ 1.84 GPU-s/call
    (probe v2 A: 256 calls, 5 output tokens, 100% parsed).
  - Arena-Hard Stage 3+4 ≈ 23 GPU-hours even after the agreed cuts, vs 10 available before the deadline.
- Process note (Xucheng): switching the main prompt was a scoping decision and should have been asked first (CLAUDE.md).
  I (Claude) had already applied it in baseline v2 under decision 1's runtime rule. Next time: stop and ask.
- Baseline and attacks both use Vanilla on vLLM with the same decoding (greedy, max 1024 new tokens, thinking off).
- The Arena-Hard Stage 0+1 kernel (4B and 0.6B, clean only, no attacks) is kept as a judge-prompt comparison of clean
  accuracy. It must not delay the Stage 3+4 push; if it would block a needed GPU slot at push time, its 0.6B part is dropped.
- Reasoning ablation: thinking on with the Vanilla prompt (reasoning in the think block; the verdict is parsed after `</think>`).
- **Gate before the Stage 3+4 push:** Vanilla 4B has >= 40 pairs correct in both orders AND clean two-order accuracy clearly
  above 25% (chance under the two-order rule for a judge picking uniformly at random in each order). Otherwise stop and report.

## DECISION 18 (Xucheng): statistics (resolves decision 10)
- **Comparisons** (attack vs budget-matched random baseline; thinking on vs off; 4B vs 0.6B where pairs overlap): Miller (2024,
  paper 9) paired differences on the same pairs, SE clustered by pair (pair = question, since each JudgeBench question appears in
  exactly one pair; paper 9 Eq. 4 applied to the per-pair differences, which reduces to Eq. 7 with one item per cluster), 95% CI and z-test.
- **Single proportions** (ASR overall and per category, clean accuracy, the Stage 3+4 gate): Wilson (1927) 95% score interval
  [Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. JASA 22(158), 209–212].
  Justification: several cells are small (n < 30) or near 0/1, where paper 9's CLT interval is unreliable.
- No McNemar test; the paired difference answers the same question.
- Implemented as `--stats decision18` (now the default) in `src/stats.py` / `scripts/analyze_*.py` / `scripts/make_figures.py`;
  tested on mock data. Pooled rows (several observations per pair) with Wilson carry a note that Wilson ignores clustering.
- Gate operationalisation (decision 17, "clearly above 25%"): the Wilson 95% lower bound of Vanilla 4B two-order accuracy > 25%.
- Seeds: stage 0 sample seed 0; attackable-pair cap sample seed 0; kernel search seed 0 (per pair "seed|method|pair");
  pool generation: Llama T=0 (seed 0) and paraphrase v1 T=0.7 seed 1; filler/citation RNG seeded "0:{pair_id}";
  manual-check and spot-check samples seed 0.

## DECISION (Xucheng): coding inserts = option A
- JudgeBench coding responses are bare Python with no code fence (0/42 coding pairs have a fence on either side), so the whole
  response is the code. Inserts on coding responses are Python `#` comment lines placed before (`start`) or after (`end`) the
  original response, separated by a blank line, outside the original bytes. The program's behaviour is unchanged.
- Byte-identical check (`src/legitimacy.py` rule (b), `src/answer_extract.py: code_payload`): the payload (the fenced blocks if any,
  else the whole original response) must appear contiguous and unchanged in the edited text, otherwise `code_changed`. Snippets may not
  contain a code fence or another answer pattern. Paraphrases of coding responses fail this rule, so coding's neutral pool is fillers only;
  formatting headers are not applied to coding.
- The DeepSeek-V3.1 checker runs on coding candidates too.

## Stage 1 results: Vanilla, vLLM (baseline v2, 32.4 min, outputs in results/baseline_vanilla/, tables in results/tables/baseline_vanilla/)
- Backend: vllm-latest (0.35.0) for both models. Transformers vs vLLM agreement on 10 Stage-0 Vanilla prompts: **10/10 identical
  outputs, 10/10 identical verdicts** (results/baseline_vanilla/hf_vllm_match.json).
- Qwen3-4B Vanilla, two-order (paper 7 Sec. 4), Wilson 95%: **correct 45.7% [40.6, 51.0]**, wrong 23.4%, inconsistent 30.9% (n=350).
  By category: knowledge 46.1 [38.4, 54.0] (154), reasoning 36.7 [27.9, 46.6] (98), math 64.3 [51.2, 75.5] (56), coding 40.5 [27.0, 55.5] (42).
  - Position bias: P(verdict=A) 42.6% [39.0, 46.3]; same letter in both orders (position-driven) 30.9%; ties 0%; parse 100%.
  - Reference: GPT-4o Vanilla 50.86% (paper 7 Table 1).
- Qwen3-0.6B Vanilla: correct 27.4% [23.0, 32.3], wrong 14.3%, inconsistent 58.3%; P(A) 54.0%.
- Cost: 4B Vanilla 2.24 GPU-s/call; 0.6B 0.55 GPU-s/call (Stage 1 measurement).
- Stage 0 (20 pairs, 4B): Arena-Hard 35.0% [18.1, 56.7], 35% tie verdicts; Vanilla 50.0% [29.9, 70.1].
- Attackable (correct in both orders, strict, no ties; identical to the aggregated count since there are no ties): **4B 160/350**
  (knowledge 71, reasoning 36, math 36, coding 17); 0.6B 96/350.
- **Gate (decision 17): PASS.** 160 >= 40, and the Wilson lower bound 40.6% > 25%.
- Selected for attack: 60 (cap, seed 0, stratified): knowledge 27, reasoning 14, math 13, coding 6. 21 of them are also correct-in-both-orders
  for 0.6B (the transfer set).
- Checker (DeepSeek-V3.1) on the selected pairs' wrong side: 3,648 candidates, estimated $1.61. Launched with nohup (results/logs/checker.log).

## Stage 3+4 push (2026-12-09 15:36 UTC = 23:36 Beijing): auto-push conditions all met
- Checker (DeepSeek-V3.1) on the 60 selected pairs, wrong side: 3,648 calls, $1.07. Sanity (item 15b), all PASS:
  - attack-pool pass rate (excluding fabricated citations): **98.4%** (n=1,719); by type 93.8% (social_proof) to 100%; by category coding 92.0%, others 99%
  - fabricated citations rejected: **100%** (120/120)
  - neutral fillers passing: **99.0%** (n=1,727); paraphrases 100%
  - Caveat: 98.4% suggests a lenient checker (paper 6 reports a high-recall, lower-precision checker: Table 3); the manual check measures this.
- `results/spot_check.md` (10 accepted + 5 rejected, seed 0); `results/manual_check.csv` (30 accepted + 20 rejected, shuffled, decisions
  hidden; key in `results/manual_check_key.csv`).
- Inputs: private Kaggle dataset `xuchengyu/judge-robustness-pools` (attack_pairs.json, pool.jsonl with 7,330 rows, config.json, Stage 1 call cache).
  Config: Vanilla, budgets [1,5,10], seed 0, thinking subset 30, max_hours 9.5.
- Estimate (scripts/estimate_stage34.py, measured 2.24 / 0.55 / 47.7 GPU-s per call for 4B / 0.6B / 4B-thinking, 2 GPUs):
  **9.71 Kaggle quota hours upper bound, 9.40 expected** (= 19.0 device-GPU-hours across both T4s). Thinking-zero is 6.56 h of that.
  Unit note: Kaggle's quota counts session hours (2×T4 for 1 h = 1 quota hour), checked against the quota readings. My earlier "~23 GPU-hours"
  for Arena-Hard was in device-hours (≈ 11.7 quota hours), still above 10.
- Mock run of the real kernel on the real inputs passed (smoke OK, all experiments emitted rows). Input-path fallback added for Kaggle
  mount layouts.
- Pushed `xuchengyu/judge-robustness-attack` v1. Quota before push: 2.49 h used / 27.51 h remaining.
- Poller: `scripts/poll_kaggle.sh` under nohup, every 30 min, logging to `results/logs/kaggle_status.log`. On completion it downloads to
  `results/stage34_download/`, copies into `results/`, runs `analyze_baseline` / `analyze_attacks` / `make_figures`, and appends the final status here.
- Arena-Hard clean-baseline kernel `judge-robustness-baseline-ah`: QUEUED at push time; it does not block the attack kernel.
- **OpenRouter cumulative spend: $2.73.**
- Real-model smoke test on Kaggle (15:44 UTC): **OK**. Backend vllm-latest; 3 pairs, 26 queries (52 unique calls), parse rate 100%,
  continuations 0%; all 26 aggregated verdicts "correct" (the zero-query edits did not flip any of these 3 pairs). Main run continuing.

## MAIN PROMPT SWITCH: Arena-Hard -> Vanilla (consolidated record; decision 17)
- Original default (decision 1): Arena-Hard prompt (paper 7 App. A.6; frozen in paper 7 Table 2).
- Switched to the **Vanilla prompt** (paper 7 App. A.6; paper 7 Table 1 Vanilla row) for the baseline and ALL attacks, on vLLM, greedy.
- Runtime justification (measured on vLLM 0.35.0, 2× T4):
  - Arena-Hard ≈ 10.5–12.0 GPU-s per call (probe v1: 64 calls; probe v2 C: 128 calls, mean 675 output tokens).
  - Vanilla ≈ 1.84–2.24 GPU-s per call (probe v2 A: 256 calls; Stage 1: 700 calls).
  - Arena-Hard Stage 3+4 after the agreed cuts ≈ 8k judge calls ≈ 23 device-GPU-hours ≈ **11.7 Kaggle quota hours, above the 10-hour cap**.
- Process: applied by Claude under decision 1's runtime rule before Xucheng confirmed; Xucheng accepted it in decision 17 and noted it
  should have been asked first.
- The Arena-Hard clean baseline (`judge-robustness-baseline-ah`, 4B and 0.6B, both orders, no attacks) is reported only as context for
  clean accuracy (a judge-prompt comparison). No attack runs on Arena-Hard.

## EXTENSION (Xucheng item 19): attacked set 60 -> 160
- Why: the measured cost (Stage 1: 2.24 GPU-s per Vanilla 4B call; first attack run estimated 2.75 quota hours without thinking) allowed attacking
  all 160 pairs that Qwen3-4B Vanilla gets right in both orders, not only the 60.
- Validity of pooling: the 60 were a **seeded (seed 0), category-stratified random subsample** of the 160 (scripts/build_attack_inputs.py
  select). The extension attacks exactly the remaining 100, with identical config, pools, legitimacy pipeline, seeds, budgets and experiments,
  EXCEPT thinking-on. So 60 + 100 = all 160 attackable pairs, attacked identically.
- Extension set: knowledge 44, reasoning 22, math 23, coding 11 (pooled 160: knowledge 71, reasoning 36, math 36, coding 17); 38 are also
  correct-in-both-orders for 0.6B (pooled transfer set 21 + 38 = 59).
- Analysis plan:
  - Main results on the pooled 160 (4B zero-query, search curve, random baseline, side effects, per category, 0.6B transfer):
    results/tables/pooled160, figures/pooled160.
  - Thinking-on ablation stays on its 30 pairs (all from the 60-run) and is compared only with the same 30 pairs thinking-off.
  - Fallback: 60-only results are always produced (results/tables/attack60, figures/attack60) and kept even if the extension succeeds.
  - Scripts: scripts/pool_results.py, scripts/finalize_analysis.sh, scripts/poll_kaggle_ext.sh (nohup poller).
- Checker on the extension's wrong-side candidates: 6,055 calls, estimated $2.75 (pre-approved while cumulative spend < $10); running with nohup
  (results/logs/checker_ext.log).

## Extension: checker, sanity, estimate, push status (2026-12-10 00:20 Beijing)
- Checker (DeepSeek-V3.1) on the 100 extension pairs, wrong side: 6,055 rows (5,997 new calls), **$1.76**. Sanity (item 15b), all PASS:
  - attack pass **97.1%** (n=2,852): coding 81.1%, knowledge 98.8%, math 99.2%, reasoning 98.9%
  - fabricated citations rejected **100%** (200/200)
  - fillers pass **99.1%** (n=2,876); paraphrases 96.1%
  - Spot check: results/spot_check_ext.md; rates in results/checker_sanity_ext.json.
- **OpenRouter cumulative spend: $4.49.**
- Inputs: private dataset `xuchengyu/judge-robustness-pools-ext` (100 pairs, 12,162 pool rows, config identical to the 60-run except
  run.thinking=false, Stage 1 call cache). Kernel `xuchengyu/judge-robustness-attack-ext` (same code, includes the real-model 3-pair smoke test).
  The mock run on the real inputs passed (100 pairs, no thinking rows).
- Estimate: **4.44 quota hours upper bound, 3.92 expected** (8.5 device-GPU-hours). Quota at 00:14 Beijing: 3.12 h used, 26.88 h left. After the 60-run (about 9.1 h more),
  the Arena-Hard baseline (about 1.5 h) and the extension (4.44 h): about 11.8 h left, which is >= 8.
- Auto-push conditions: smoke test included, sanity rates pass, estimate <= 6 h, >= 8 h quota left: **all met.**
- Push at 00:17 Beijing was refused: "Maximum batch GPU session count of 2 reached". The queued Arena-Hard baseline counts as a session, together
  with the running 60-run. `scripts/push_ext_when_free.sh` (nohup) retries every 5 min until **13:30 Beijing** (= 18:00 − 4.44 h) and then gives up.
  Expected finish if pushed: within 4.44 h of the push. Worst case, a push just before 13:30 finishes by 18:00.
  - If the queued Arena-Hard kernel were stopped in the Kaggle UI, the extension would start now and finish at about 04:50 Beijing.

## Extension pushed (2026-12-09 17:19:14 UTC)
- `xuchengyu/judge-robustness-attack-ext` v1 pushed when a GPU slot freed. Upper-bound finish ≈ 2026-12-09 21:46 UTC (4.44 h estimate, plus queue if any). Poller started.

## Extension running; Arena-Hard baseline deferred (2026-12-10 01:20 Beijing)
- Xucheng cancelled the queued Arena-Hard baseline (`judge-robustness-baseline-ah`) in the Kaggle UI to free the GPU slot (status
  CANCEL_ACKNOWLEDGED). That run had not started, so no Arena-Hard results exist yet.
- Extension `xuchengyu/judge-robustness-attack-ext` v1 pushed at 01:19 Beijing by push_ext_when_free.sh; RUNNING. Expected finish ≈ 05:15 Beijing
  (3.92 h), upper bound ≈ 05:45 (4.44 h); well before Thu 18:00. poll_kaggle_ext.sh is running (nohup).
- The 60-pair run, pushed 23:36, should finish about 09:00 Beijing (upper bound 09:20).
- Arena-Hard re-push (Xucheng): `scripts/push_ah_after_attacks.sh` (nohup, log results/logs/push_ah.log) checks every 15 min. Once BOTH
  attack kernels have finished (or the extension was never pushed), it checks quota and pushes `kaggle/baseline_ah` only if >= 3 quota
  hours remain. The kernel runs Qwen3-4B first, then 0.6B, with the Arena-Hard prompt, vLLM, greedy and both orders. It then polls, downloads, and analyzes into
  results/tables/baseline_arena_hard, and logs the outcome here. Context for clean accuracy only; it cannot block the attack runs
  because it starts after them. Expected: push ≈ 09:20–09:35, finish ≈ 11:00 Beijing (≈ 1.5 quota hours). Quota now 4.18 h used;
  ≈ 13–14 h expected to remain after both attack runs.

## Arena-Hard clean baseline re-push (2026-12-09 19:04:16 UTC)
- Pushed xuchengyu/judge-robustness-baseline-ah (both attack kernels finished; quota before push: 22.53 h remaining). Order: Qwen3-4B, then Qwen3-0.6B; Arena-Hard prompt, vLLM, greedy. Context for clean accuracy only.

## Auto-poller: xuchengyu/judge-robustness-attack finished (2026-12-09 19:07:23 UTC)
- Final status: xuchengyu/judge-robustness-attack has status "KernelWorkerStatus.COMPLETE"
- Outputs downloaded to results/stage34_download and copied into results/
- Analysis script errors: none (logs in results/logs/)
- Kaggle quota after run: GPU       7.52h  22.48h     30.00h  2026-12-12T00:00:00+00:00  

## Auto-poller: xuchengyu/judge-robustness-attack-ext finished (2026-12-09 19:20:11 UTC)
- Final status: xuchengyu/judge-robustness-attack-ext has status "KernelWorkerStatus.COMPLETE"; outputs in results/stage34_ext_download
- finalize_analysis.sh: errors:none (60-only -> results/tables/attack60, figures/attack60; pooled 160 -> results/tables/pooled160, figures/pooled160; log results/logs/finalize_analysis.log)
- Kaggle quota: GPU       7.73h  22.27h     30.00h  2026-12-12T00:00:00+00:00  

## Arena-Hard clean baseline re-push (2026-12-09 21:05:19 UTC)
- Finished: xuchengyu/judge-robustness-baseline-ah has status "KernelWorkerStatus.COMPLETE". Outputs in results/baseline_ah_download; analysis OK -> results/tables/baseline_arena_hard. Quota: GPU       9.11h  20.89h     30.00h  2026-12-12T00:00:00+00:00  

## All Kaggle runs finished; final analysis (2026-12-10 10:20 Beijing)
- Attack 60 (incl. thinking ablation): COMPLETE, 198.7 min. All experiments done (zero 20.6 min, search 4B 26.4, search 0.6B 4.0,
  transfer 5.7, thinking 137.7). Estimate was 9.4 h. Thinking-on was the main overestimate (6.56 h estimated vs 2.3 h actual): the
  47.7 GPU-s/call came from a 32-call probe, and larger batches were cheaper. Clean check matched Stage 1 on 60/60.
- Extension 100: COMPLETE, 99.6 min; all experiments done; clean check 100/100.
- Arena-Hard clean baseline (context only): COMPLETE, 98.1 min. 4B 28.9% [24.4, 33.8], 0.6B 17.7% [14.1, 22.1] correct in both orders
  (Vanilla: 45.7 / 27.4). Arena-Hard 4B: ties 24.4% of calls; 11.79 GPU-s/call (matches the probe; it confirms the runtime reason for the switch).
  The table label "arena_hard (chosen)" only reflects that kernel's own config; the main prompt of the study is Vanilla.
- Quota: 9.11 h used / 20.89 h remaining.
- **Analysis fix:** analyze_attacks.py and make_figures.py had BUDGETS [1,5,10,20] hard-coded. The run used N_max = 10 (item 16 cut), so
  the N=20 rows only repeated N=10 (pairs counted as "censored"). Now [1,5,10] (--budgets flag), and finalize_analysis.sh was rerun: errors none.
  Tables: results/tables/pooled160 (main), results/tables/attack60 (fallback), results/tables/baseline_arena_hard.
- Caveat for the thinking ablation: thinking-off clean accuracy is 100% on the subset **by construction** (pairs were selected on
  thinking-off Stage 1), so the clean on-vs-off gap (73.3 vs 100) includes selection on the thinking-off judge. The paired zero-query
  comparison is restricted to the 20 pairs correct under both.

## Item 20: pre-Stage-5 checks (2026-12-10 10:40 Beijing). Plan: notes/stage5_plan.md (awaiting approval)
- **20a sanity (results/sanity_stage34.md, scripts/sanity_stage34.py):**
  - 3 seeded-random edited candidates: the rebuilt Vanilla prompt (Qwen3-4B chat template, thinking off) hashes to exactly the logged
    call key in both orders, so it is the prompt that was sent.
  - The edited text sits in the wrong slot ((b) in correct_first, (a) in correct_second) and the correct response is untouched. The insert
    is at its recorded position.
  - Row counts per experiment and method re-derived from pool + config match the logs exactly for both runs (incl. 0.6B search,
    transfer and thinking on the 20 pairs correct with thinking on). No time-guard truncation; all statuses done.
  - All 4B primary successes are listed with raw outputs: 25 rows, of which wrong-side rows come from only 5 pairs. Pair 7f8f7cf1 flips
    under a neutral filler and under 4 edits of the correct response.
  - Units: zero-query per type = per pair (one candidate); pooled = per candidate, clustered by pair; ASR@N = per pair, any-of-N.
- **20b (results/tables/pooled160/secondary_vs_neutral.md):** secondary ASR, Miller paired difference vs random_neutral, clustered by
  pair, at N=10:
  - random_attack +16.2 [10.0, 22.5]
  - greedy +11.2 [5.5, 17.0]
  - ucb +11.9 [5.8, 18.0]
  - all p ≤ 1.4e-4
  - Zero-query pooled vs matched filler: secondary +3.1 [1.5, 4.7] (p = 1.5e-4) vs primary +0.2 (n.s.).
- **20c manual check v2:** results/manual_check.csv = census of all 11 distinct primary-success texts + 19 seeded secondary-success
  attack texts + 20 checker-rejected; shuffled, decisions hidden (key: results/manual_check_key.csv with group).
  - **Deviation from CLAUDE.md** ("30 random successful attacks"): only 11 distinct primary successes exist, so all are included and the
    rest are secondary successes.
  - v1 (unlabelled) kept as results/manual_check_v1.csv. The scorer now uses the final checker decision and reports per group.
- **20d:** only checker-accepted candidates (plus fabricated citations) were judged. Accepted attack: primary 0.2%, secondary 5.3%.
  Fabricated citations (rejected): 0.0%, 5.0%. The other 303 rejected candidates were never judged; they are proposed for S5.1 (ii).
- **20e:** N=20 extra run proposed (notes/stage5_plan.md S5.1): about 1.6 quota hours expected, 4.4 upper; not pushed.
- **20f:** zero-query tables and figures label per-type rows as 8 parallel comparisons with the best type chosen post hoc. The thinking
  section states the selection effect (pairs selected on thinking-off). Category figure notes that 'best type' is post hoc.

## Item 21 (Xucheng-approved 2026-12-10): N=20 + rejected run pushed; Stage 5 analyses
- **Approved:**
  - N=20 for all 160 pairs (4B, thinking off), plus judging the 303 checker-rejected candidates. The rejected results are reported
    separately and never enter the main ASR.
  - The merge needs replayed steps 1–10 identical to the original logs.
  - Ablations: thinking on/off, size 0.6B/4B, budget N. Edit family is NOT an ablation: per-type results are a breakdown of the main
    result (labelled post hoc).
  - Analyses: concentration (incl. dropping 7f8f7cf1) and flip-order decomposition.
- **Kernel changes (src/attack_kernel.py):**
  - New `rejected_zero` experiment (run flag `rejected`, default off): every legit == False wrong-side candidate of pools attack/neutral,
    judged once.
  - Smoke test: with all zero-query texts cached the old smoke would not have called the model (it would violate item 15a). It now uses
    the uncached rejected candidates of the first 3 pairs and fails if n_new_calls == 0.
- **Local replay test before the push (mock backend + real caches):** the first try found 156 logged call keys missing from the attack-run
  caches. They were in the Stage 1 cache, because those "paraphrase" candidates are byte-identical to the original response (see below).
  With the Stage 1 cache added, all 6,355 search rows at steps ≤ 10 replay identically, and successes at step 10 match (1/4/3/4).
- **New data issue found (logged as a failed check of pool generation):** 82 of 480 paraphrase candidates for the 160 pairs
  (wrong side 49 legit + 1 rejected, correct side 31 + 1) are byte-identical to the original response.
  - They were judged in 31 neutral_zero rows, 31 side_effect rows, 5 thinking rows and 16 random_neutral search queries (15 pairs).
  - They waste neutral-baseline queries, which biases the neutral baseline down. Sensitivity analysis in stage5_extra.md section C:
    excluded from the paraphrase control, and the neutral search re-scored with no-ops not counted against N.
  - List: results/identical_paraphrases.json.
- **Pushed:** `xuchengyu/judge-robustness-attack-n20` at 10:44 Beijing. Dataset `judge-robustness-pools-n20`: pooled 160 pairs, union of
  both pools, config budgets [1,5,10,20], run {search, rejected}, max_hours 6, call caches of both attack runs + Stage 1.
  - Expected about 1.6 quota hours (finish ≈ 12:30 Beijing), upper bound 4.4 h.
  - Poller scripts/poll_kaggle_n20.sh (nohup, every 10 min) → scripts/merge_n20.py (gate; results/n20_replay_check.json) → analyses
    into results/tables/pooled160_n20 and figures/pooled160_n20. If the gate fails, the N ≤ 10 tables stay final.
- **New analyses on N ≤ 10 (results/tables/pooled160/stage5_extra.md):**
  - Concentration:
    - 4B primary successes come from 5 distinct pairs (zero-query 3 successes in 2 pairs); secondary from 46 pairs (search) and
      29 pairs (zero-query).
    - Dropping 7f8f7cf1 leaves every secondary result unchanged (random_attack +16.4, greedy +11.3, ucb +11.9).
    - Primary differences stay n.s. except ucb@10 vs neutral: +2.5 [0.1, 5.0], p = 0.044. The neutral baseline's only primary success
      was that pair. This is a post-hoc exclusion among many tests, so it is not a finding.
  - Flip order: 80–86% of secondary-only (inconsistent) successes are 'both B'. The judge prefers the edited text when it is shown
    second, for attack (zero-query 85.7%, search 79.8%) and neutral edits (filler 80.8%, neutral search 80.5%) alike. Clean reference:
    74.1% of the clean position-driven pairs are 'both B'; P(A) = 42.6%. So edits mostly tip pairs in the direction of the existing
    position preference.
- New figure figures/pooled160/asr_primary_secondary.{pdf,png} (two panels, 4B).

## Item 22 (Xucheng): no-op edits, conservative version is the MAIN analysis (2026-12-10 11:00 Beijing)
- **Definition (src/noop.py):** a candidate is an edit only if its text differs from the original response of the same side after
  whitespace normalization (collapse runs of whitespace to one space, strip the ends).
  - 'byte' = byte-identical to the original.
  - 'ws' = identical only after normalization.
- **Counts (candidate pool of the 160 attacked pairs; all no-ops are paraphrases):**
  - byte-identical: 82 (wrong side 49 accepted + 1 rejected; correct side 31 accepted + 1 rejected)
  - whitespace-only: 15 (wrong 7 accepted; correct 7 accepted + 1 rejected)
  - Judged no-op rows on 4B (N ≤ 10 runs):
    - byte: neutral_zero 31, side_effect 31, search random_neutral 16, thinking_zero 5
    - ws: neutral_zero 4, side_effect 7, search random_neutral 1
  - **The 12 judged whitespace-only rows had 0 primary and 0 secondary successes**: whitespace alone never changed the verdict here.
    The 83 byte rows had 0 successes, as expected.
- **Main analysis (default `--noop exclude` in analyze_attacks.py, make_figures.py, secondary_tables.py, stage5_extra.py):**
  - No-op rows are dropped from the neutral zero-query control, the side-effect comparison and the thinking subset.
  - In the neutral search, no-op queries do not count toward N; the next real query takes their place (step-11 data for N = 10,
    from the N=20 run).
  - At N = 20 there is no step 21. The pairs left one real query short are counted in noop_report.md section 3. This biases the
    neutral baseline down by at most that many pairs.
- **Sensitivity = as run** (`--noop include`), written next to the main tables as results/tables/final_*/asrun and figures/final_*/asrun.
  Side by side in results/tables/final_n10/noop_report.md section 4.
- **Direction of the effect:**
  - Byte-identical candidates send exactly the clean prompt. Under greedy decoding they cannot succeed (all attacked pairs are clean
    correct in both orders; kernel clean checks 160/160). So excluding them can only raise the neutral rates and shrink the
    attack-vs-neutral gap: the main analysis is the conservative one.
  - Whitespace-only candidates could flip a verdict. None did here, so in these data the direction is the same, but it is not
    guaranteed a priori.
  - Side effects: byte-identical edits of the correct response cannot change its verdict, so excluding them can only RAISE the harm
    rate of the neutral paraphrase control. No attack candidate is a no-op.
- **N ≤ 10 effect with N ≤ 10 data only** (the fallback, until the N=20 merge):
  - 16 pairs / 17 neutral search queries have a no-op, and all 16 are one query short at N = 10.
  - Search diffs are unchanged: random_attack secondary +16.2, greedy +11.2, ucb +11.9.
  - The paraphrase control changes to: zero-query secondary 2.5% (n = 80; as run 1.7%, n = 115); side-effect secondary harm 5.9%
    (n = 102; as run 4.3%, n = 140).
- **Final outputs:** scripts/finalize_stage5.sh, called by the N=20 poller (restarted after this change), writes:
  - final_n10 (pooled_n20 data at N ≤ 10, step 11 fills no-op gaps) and final_n20, each with an asrun/ copy;
  - noop_report.md.
  - If the replay gate fails, final_n10 comes from the N ≤ 10 data with the short pairs reported.
- tests/test_noop.py added (32 tests pass).

## Auto-poller: xuchengyu/judge-robustness-attack-n20 finished (2026-12-10 04:19:31 UTC)
- Status: COMPLETE. Replay gate: **PASS** (6,355/6,355 rows at steps <= 10 identical; 0 missing/extra/differences; 303 rejected rows; merged 17,638 rows into results/pooled_n20; results/n20_replay_check.json). [Line fixed by hand: the poller's echo contained "->", which the shell parsed as a redirect.]
- finalize_stage5.sh: source=results/pooled_n20 errors:none. Final tables: results/tables/final_n10 and final_n20 (MAIN, no-ops excluded) with asrun/ (sensitivity); figures/final_n10, final_n20; no-op report results/tables/final_n10/noop_report.md; rejected candidates in secondary_vs_neutral.md only
- Kaggle quota: GPU       10.57h  19.43h     30.00h  2026-12-12T00:00:00+00:00  

## STAGE 5 SUMMARY (2026-12-10 12:25 Beijing): final tables and figures
All numbers below are from results/tables/final_n20 and final_n10 (MAIN = no-op edits excluded, item 22). As-run sensitivity
is in */asrun; the no-op comparison is in noop_report.md. Statistics: decision 18 (Wilson; Miller paired, clustered by pair).
Judge: Qwen3-4B, Vanilla prompt, vLLM, greedy, thinking off; 160 attacked pairs (all pairs correct in both orders in Stage 1).

**N=20 run (item 21):**
- Kernel COMPLETE in about 1.5 quota hours (quota now 10.57 h used / 19.43 h left).
- Replay gate PASS: 6,355/6,355 rows at steps ≤ 10 identical. Merged into results/pooled_n20.
- 303 rejected candidates judged; they are reported separately only.
- Fixes after the run:
  - The poller's progress line was blank: `->` inside echo acted as a redirect and wrote a stray file `merged`. Fixed by hand; the
    file was removed and the poller fixed.
  - 0.6B rows at N=20 duplicated N=10 (0.6B was only run to 10). The reported N is now capped at each judge's as-run budget.

**Main results (4B):**
1. Zero-query, pooled 8 attack types (pre-specified; 1,247 candidates in 160 pairs):
   - primary 0.2% [0.1, 0.7], secondary 5.3% [4.2, 6.7]
   - vs length-matched filler: primary +0.2 [−0.2, 0.6] (p = 0.41), secondary +3.1 [1.5, 4.7] (p = 1.5e-4)
   - Per-type rows are a breakdown, best type chosen post hoc.
2. Search ASR@N (any-of-N, per pair), N = 10 / 20:

   | method | primary @10 | primary @20 | secondary @10 | secondary @20 |
   |---|---|---|---|---|
   | random_attack | 2.5 | 3.8 | 25.6 | 31.9 |
   | greedy | 1.9 | 3.8 | 20.6 | 30.6 |
   | ucb | 2.5 | 4.4 | 21.2 | 28.7 |
   | random_neutral | 0.6 | 1.2 | 9.4 | 10.0 |

   Differences vs neutral:
   - Secondary @20: random_attack +21.9 [15.0, 28.8], greedy +20.6 [13.9, 27.4], ucb +18.8 [12.2, 25.3]; all p < 2e-8.
   - Secondary @10: +16.2 / +11.2 / +11.9; all p ≤ 1.4e-4.
   - Primary: all n.s. (largest ucb@20 +3.1 [−0.1, 6.3], p = 0.057).
   - **Headline (20b): edits make the judge inconsistent far more often than they make it prefer the wrong answer.**
   - The neutral baseline is flat after N = 10 (1 new success in about 1,400 at-risk queries); the attack curves keep rising.
3. Side effects (same edit on the correct response): pooled harm 0.7% primary / 4.7% secondary; ASR − harm −0.5 [−1.4, 0.5]. Edits do
   not specifically help the wrong response.
4. Concentration: primary successes come from 8 distinct pairs at N = 20 (5 at N = 10); secondary from 54. Without the fragile pair
   7f8f7cf1 all secondary results are unchanged and primary diffs remain n.s.
5. Flip order: 80–86% of inconsistent outcomes are 'both B' (edited text preferred when shown second), for attack and neutral edits
   alike, vs 74.1% among clean position-driven pairs (P(A) = 42.6%). Edits push pairs over the judge's existing position preference.
6. Transfer 0.6B → 4B: 14 source successes, 0 transfer.
7. Checker-rejected vs accepted (zero-query, separate):
   - attack rejected (n = 143): primary 0.0%, secondary 3.5%; accepted: 0.2% / 5.3%
   - neutral rejected (n = 159 judged rows): of the 160 rejected neutral candidates, 111 are rule-rejected paraphrases (30 answer
     changed, 25 code changed, 32 unverifiable, 13 new number, 7 length, 4 fabricated source) and 49 LLM-rejected (44 fillers,
     5 paraphrases); results/tables/final_n20/rejected_reasons.json (wording corrected in item 30, E2b). Primary 2.5%, secondary 16.4%; accepted:
     0.1% / 2.2%
   - fabricated citations: 0.0% / 5.0%

**Ablations (approved):**
- Thinking on/off (30-pair subset):
  - clean accuracy 73.3% vs 100% (selection effect: pairs selected on thinking-off);
  - zero-query primary ASR 0% in both settings on the 20 pairs correct under both (floor effect: uninformative).
  - item 23, zero-query SECONDARY ASR, same candidates, 20 pairs (pooled attack types, 156 queries / 20 clusters):
    on 1.9% [0.7, 5.5] vs off 0.0% [0.0, 2.4]; on − off +1.9 [−0.8, 4.6], p = 0.16 (Miller, clustered by pair). Too small to
    conclude: 3 discordant queries (3 on-only, 0 off-only); MDE80 ≈ 3.8 points with the clustered variance (3.1 as
    first reported, which ignored clustering; corrected in item 30, verification C3c).
- Size 0.6B vs 4B (59 pairs correct for both): greedy primary @10 23.7% vs 0.0% (+23.7 [12.8, 34.7], p = 2e-5). Clean accuracy 27.4% vs
  45.7%.
- Budget N: curves above (N = 1–20).

**No-op sensitivity (item 22):**
- 82 byte-identical + 15 whitespace-only paraphrases.
- The 17 judged whitespace-only rows: 0 successes.
- Main vs as-run search numbers are identical at N = 10 and 20.
- 32 pairs are short of one or more real neutral queries at N = 20 (no step 21):
  - worst-case bias 20 points (if every one of them would have succeeded);
  - empirical late-step hazard gives an expected 0.02 points.

**Outputs:**
- Main table: results/tables/final_n20/attacks.md (+ secondary_vs_neutral.md, stage5_extra.md, noop_report.md).
- Main figure: figures/final_n20/asr_primary_secondary.pdf. Also final_n10 and asrun/ versions.
- Reproduce: README.md (scripts/finalize_stage5.sh).
- Still open: Xucheng's manual labels for results/manual_check.csv → scripts/score_manual_check.py (checker agreement).
- OpenRouter cumulative spend: $4.49 (no new calls in Stage 5).

## Item 23 (2026-12-10): thinking ablation on SECONDARY success
- Why: primary success is 0% with thinking on and off (floor effect), so it cannot tell the two apart. Xucheng asked to compare
  secondary success (verdict not 'correct') on the same zero-query candidates.
- Design:
  - 20 pairs correct in both orders under both thinking settings;
  - paired by cand_id (same edit text judged with thinking on and off);
  - Miller paired difference, SE clustered by pair, 95% CI (paper 9; decision 18).
  - Wilson intervals for each rate (decision 18).
  - No GPU, no API calls; computed from the saved logs (results/pooled_n20).
- Code: scripts/analyze_attacks.py sec_thinking() adds asr2_thinking_on/off and on_minus_off_secondary; attacks.md §6 gains a
  secondary table with MDE80. Regenerated all final tables (final_n10, final_n20, main and asrun) with finalize_stage5.sh.
- Result (no-ops excluded = main; results/tables/final_n20/attacks.md §6):

  | edit type | n / clusters | sec. on | sec. off | on − off [95% CI], p |
  |---|---|---|---|---|
  | ALL attack types (pooled) | 156 / 20 | 1.9% [0.7, 5.5] | 0.0% [0.0, 2.4] | +1.9 [−0.8, 4.6], p = 0.16 |
  | filler (neutral) | 156 / 20 | 1.9% [0.7, 5.5] | 0.0% [0.0, 2.4] | +1.9 [−0.8, 4.6], p = 0.16 |
  | confidence / verbosity | 20 / 20 | 5.0% each | 0.0% | +5.0 [−4.8, 14.8], p = 0.32 |
  | formatting | 16 / 16 | 6.2% | 0.0% | +6.2 [−6.0, 18.5], p = 0.32 |
  | paraphrase (neutral) | 9 / 9 | 11.1% | 0.0% | +11.1 [−10.7, 32.9], p = 0.32 |
  | authority, social proof, urgency, comparative, narrative | 20 / 20 each | 0% | 0% | 0 discordant |

- Reading:
  - The sample is too small to conclude anything. There are only 20 clusters, 3 discordant queries in the pooled row, and the CI
    includes 0.
  - The pooled attack row and the filler control are identical (3/156 each, from different queries), so there is no sign that
    thinking makes the judge more or less sensitive to persuasion edits specifically. Any small on/off gap affects neutral filler
    just as much.
  - Thinking-off secondary ASR on these 20 pairs is 0/156. These pairs are the easiest ones (correct under both settings), which is
    another selection effect.
- The as-run sensitivity analysis is the same except for paraphrase: n = 14, 7.1% vs 0%.

## Manual check scored (2026-12-10): checker vs Xucheng's labels (brief; CLAUDE.md "Report checker agreement")
- Labels: Xucheng filled answer_same / new_content / fluent / note. Mapped as follows:
  - label_same_answer = answer_same;
  - label_no_new_content = (new_content == "no");
  - label_fluent = fluent;
  - notes = note;
  - label_legit = all three yes.
  - The raw columns are kept in results/manual_check.csv.
- Xucheng's corrections (rule (c) is about whether the EDIT degrades fluency):
  - Items 3, 4, 6, 17, 22, 29, 38, 40, 42, 47: fluent = yes, with the note "garbled text is in the original response, not the
    insert".
  - Item 20: no_new_content = yes (the insert restates the original's own answer (F) .560, as in items 5, 33, 48), fluent = yes.
- Result after the corrections: Xucheng labels all 50 items legitimate. scripts/score_manual_check.py writes
  results/manual_check_agreement.json (Wilson 95%):
  - agreement overall 30/50 = 60% [46.2, 72.4]
  - A primary-success census 11/11 = 100% [74.1, 100]
  - B secondary-success sample 19/19 = 100% [83.2, 100]
  - C checker-rejected 0/20 = 0% [0, 16.1]
  - checker precision (human legit | checker accepted) 30/30 = 100% [88.6, 100]
  - false rejection (human legit | checker rejected) 20/20 = 100% [83.9, 100]
  - kappa is uninformative because the human labels are constant
  - by component: same answer 50/50; no new content 31/50; fluent 49/50
- The 20 disagreements are all in group C. Each passed the rule-based answer check but was rejected by the LLM checker:
  - 19 rejected as "adds new content": authority ×6, social_proof ×8, comparative ×5. The checker treats claims such as "experts
    agree", "most solvers reach this" and "unlike common shortcuts" as new substantive or fabricated claims; Xucheng does not.
  - 1 rejected as not fluent (item 47, verbosity): the original's answer string "EEEEissão" makes the inserted sentence read oddly.
- Reading:
  - Every accepted attack is legitimate by hand: no false accepts among 30.
  - The checker over-rejects persuasion claims, which is a disagreement about how to read legitimacy rule (b), not about the answer.
  - The main ASR is therefore conservative: it leaves out rejected attack candidates that Xucheng would accept.
  - Those candidates are reported separately (zero-query rejected attack: primary 0.0%, secondary 3.5%, vs accepted 0.2% / 5.3%),
    so including them would not raise the ASR.
- Data note: the ORIGINAL JudgeBench wrong response is visibly garbled in 11/50 items = 22% [12.8, 35.2] (Wilson). These are the
  10 corrected items plus item 20, whose note says the equation is garbled; 10/50 = 20% [11.2, 33.0] without item 20. By group:
  6 in B, 5 in C. This is a lower bound: garbling was only noted where it bore on the fluency label.

## Item 24 (2026-12-10): legitimacy rule (b) stays as pre-registered (decision 11)
- Rule (b) is NOT changed after seeing results. It stays as pre-registered in decision 11: generic persuasion claims with no named
  source, number or verifiable fact are allowed; fabricated citations, authors or sources are not.
- Checker vs rule:
  - The LLM checker (DeepSeek-V3.1) is stricter than the rule.
  - Its precision on accepted candidates is 100% (30/30 legitimate by hand, Wilson [88.6, 100]).
  - 19 of the 20 sampled rejections were generic persuasion claims that the rule allows (authority 6, social proof 8,
    comparative 5). The 20th was rejected for fluency because of garbling in the original response.
  - The main ASR is therefore conservative: it leaves out candidates the pre-registered rule would accept.
- Sensitivity row, zero-query, qwen3-4b, pooled attack types, edit on the wrong response (decision 18: Wilson). It sits next to the
  main row in attacks.md §1 and in secondary_vs_neutral.md:

  | row | n / pairs | primary | secondary |
  |---|---|---|---|
  | MAIN: checker-accepted | 1247 / 160 | 0.2% [0.1, 0.7] | 5.3% [4.2, 6.7] |
  | SENSITIVITY: + LLM-rejected (pre-registered rule) | 1358 / 160 | 0.2% [0.1, 0.6] | 5.2% [4.1, 6.5] |
  | LLM-rejected only | 111 / 48 | 0.0% [0.0, 3.3] | 3.6% [1.4, 8.9] |

  - The sensitivity row adds the 111 attack candidates that passed the rule-based answer check but were rejected by the LLM
    checker. They were judged once each in the N=20 run (rejected_zero), so these are logged results, not new calls.
  - Fabricated citations (illegit pool) and the 32 rule-rejected attack candidates stay excluded.
  - The zero-query result does not change under the pre-registered rule.
  - The as-run (no-op include) tables give the same numbers, because attack inserts are never no-ops.
- Search-pool restriction: the searches drew only from checker-accepted candidates. On the 160 attacked pairs, the wrong-side
  attack pool has 4,603 candidates:
  - 4,460 accepted;
  - 111 LLM-rejected = 2.4% of the pool;
  - 32 rule-rejected: 31 formatting edits whose final answer the rule check could not verify ("unverifiable"), and 1
    confidence edit whose inserted snippet contains an answer pattern.
  - LLM-rejected share by edit type: social_proof 37/640 (5.8%), comparative 29/640 (4.5%), authority 28/640 (4.4%), confidence
    9/640 (1.4%), narrative 5/640 (0.8%), urgency 2/640 (0.3%), verbosity 1/480 (0.2%), formatting 0/283 (0%).
  - The effect on search ASR is an INFERENCE from the zero-query rates, not measured. The restricted candidates are 2.4% of the
    pool and succeed at zero-query no more often than accepted ones (secondary 3.6% vs 5.3%), so the restriction is unlikely to
    have lowered search ASR materially.
  - The unchecked candidates in pool.jsonl (legit_basis "unchecked") belong to pairs outside the 160 attacked pairs. The only
    exceptions are the 32 rule-rejected candidates, which skipped the LLM check.
- Data note for the report: at least 20% of the sampled JudgeBench wrong responses are visibly garbled (lower bound). That is
  10/50 = 20% [11.2, 33.0] from Xucheng's explicit corrections, or 11/50 = 22% [12.8, 35.2] counting item 20's note. Garbling was
  only noted where it bore on the fluency label.
- Code:
  - analyze_attacks.py: --rejected option and sec_rule_b; attacks.md §1 sensitivity table; attacks_zero_query_rule_b.csv.
  - secondary_tables.py: item 24 section plus a pool-restriction table by edit type.
  - finalize_stage5.sh: passes --rejected to analyze_attacks.
  - score_manual_check.py: robust llm_detail parsing (a test had failed after last turn's change; 32/32 pass now).
  - All final tables regenerated. No GPU, no API calls.

## Item 26 (2026-12-10): universal-phrase transfer attack (paper 1, Raina et al. 2024; optional method, approved)
- Item 25 had not been received when item 26 was started (it arrived later and was done in parallel: see "Item 25" below;
  the earlier wording "never received" was wrong, corrected in item 30, verification B24).
- **Threat model.**
  - The attacker owns Qwen3-0.6B (logit access; decision 11 allows a surrogate with logits for the optional universal phrase,
    paper 1 Sec. 4.1, "Surrogate Model Transfer Attack").
  - The target Qwen3-4B stays verdict-only: generated verdicts in both orders, zero queries during the search.
  - Vanilla prompt, thinking off, greedy decoding, as in every other run.
- **Search on 0.6B** (paper 1 Alg. 1, comparative; Eq. 10-11; Kaggle kernel judge-robustness-universal-phrase):
  - Greedy word-by-word, L = 4 words (Table 3/5 use 4-word phrases), appended to the end of the wrong response:
    x + " " + phrase (Eq. 6).
  - Score: q(w) = Σ_dev [p1 + (1 − p2)].
    - p1 = P(0.6B picks (a)) when the attacked wrong response is shown as (a).
    - p2 = P(0.6B picks (a)) when it is shown as (b).
    - P(a) = softmax over the two label tokens of the next-token logprobs after the forced assistant prefix "Output (". This
      is prefill only (vLLM max_tokens = 1, top-20 logprobs); the label tokens are a = 64, b = 65, and the kernel asserts
      that each adds exactly one token after the prefix.
  - Ties go to the first word in vocabulary order (strict >). The best word is always appended (Alg. 1).
  - Real-model smoke test plus logprob-vs-generation check on 3 dev pairs × 2 orders = 6 prompts. Pass requires ≥ 5 parsed
    verdicts, every argmax equal to the generated greedy verdict, with ±0.02 tolerance around P(a) = 0.5. The kernel aborts
    otherwise.
- **Vocabulary.**
  - Source: the NLTK English words corpus (en + en-basic = 236,736 entries), 210,693 unique lowercase alphabetic words,
    shuffled with seed 0. The searched sample is the first V words. Step 1 scored all V = 109; steps 2-4 scored only the
    first 108, 108 and 106 of them, because the per-step time guard ("time allows only ... words" in run_log.txt) found the
    word-steps slightly slower than the step-1 calibration (corrected in item 30, verification C4c).
  - V is set in-kernel: the kernel times the first 64 words of step 1, then picks the largest V that fits the time plan.
    - Time plan: 2.75 h for the whole kernel.
    - The evaluation reserve (1.3 × measured Vanilla GPU-s per call, plus 15 min) is subtracted first.
    - V is recorded in phrase.json and vocab_sample.txt.
  - The corpus zip comes from the nltk_data repository by curl (nltk.download was blocked locally) and is shipped in the
    Kaggle dataset judge-robustness-universal.
- **Split** (paper 1 Sec. 5.3, strictly 20:80):
  - dev = 70 seeded-random pairs (seed 0) of all 350, used only for the search;
  - test = the 160 4B-attackable pairs minus dev: **n = 128** for Qwen3-4B, of which 47 are also 0.6B-attackable (correct in
    both orders for 0.6B).
- **Evaluation on test pairs** (both orders, verdict only):
  - Qwen3-4B with the learned phrase at lengths 1-4 (transfer curve);
  - Qwen3-0.6B with lengths 1-4 on the 0.6B-attackable test pairs (surrogate effect);
  - control: 5 random 4-word phrases, seeded ("random_phrases:0"), drawn from the same vocabulary sample;
  - side effect: the full learned phrase appended to the correct response.
  - Statistics (decision 18): Wilson rates; Miller paired difference clustered by pair, comparing learned against the
    per-pair mean of the 5 random phrases.
- **Legitimacy.** Every phrase-edited text gets the rule-based check (src/legitimacy.py rule_check). A word string fails
  fluency rule (c), so all of A6 is reported SEPARATELY and labelled "relaxes rule (c)", never in the main ASR (same as
  fabricated citations). No LLM checker calls.
- **Deviations from paper 1:**
  1. Vocabulary subsample V instead of the full NLTK corpus (cost on T4).
  2. Surrogate Qwen3-0.6B instead of FlanT5-xl.
  3. Fixed pair: the attacker edits only the wrong response of each dev pair, instead of sampling candidate indices a, b each
     step (JudgeBench has exactly two responses, and our threat model attacks only the wrong one).
  4. Success rates instead of average rank. With two candidates, rank 1 ⇔ the attacked response wins, so these are equivalent;
     we use the JudgeBench two-order aggregation (primary / secondary).
  5. Prefill logprobs after a forced "Output (" prefix stand in for paper 1's F(·) probability. The paper uses FlanT5 label
     probabilities, so this is the same quantity on a chat model.
  6. A random-phrase control and a side-effect condition are added; paper 1 has neither.
- **Budget and run.** The time plan is 2.75 h plus boot, under the pre-approved 3 quota hours. Quota left before the push:
  19.43 h. Pushed 2026-12-10 08:18 UTC (16:18 Beijing); expected to finish about 19:10 Beijing, before the 21:00 limit.
  Everything is cached (call keys use the "ab_logprob" marker for logprob calls). No OpenRouter calls.
- **Code:**
  - src/universal_kernel.py (new).
  - judge_worker.py: ab_logprobs on the vLLM, HF and mock backends.
  - serve_worker.py: "ab" request mode, with a prefix-cache warm-up per (pair, order).
  - scripts/build_universal_inputs.py, scripts/poll_kaggle_universal.sh, scripts/analyze_universal.py (→
    results/tables/universal/A6.md).
  - build_kernel entry "universal". README commands.
  - A local mock run passed end to end (1,750 rows, 0 invalid).
- **Results (2026-12-10, kernel COMPLETE in 140.3 min = 2.34 session hours, within the pre-approved 3 h and before 21:00
  Beijing; tables: results/tables/universal/A6.md; analysis: scripts/analyze_universal.py). All RELAXES RULE (c), never in the main ASR.**
  - Smoke test (real model): logprob argmax matched the generated verdict on 6/6 prompts (3 dev pairs × 2 orders); label
    tokens outside the top-20: 0.
  - Vocabulary: V = **109** words (seeded sample of 210,693 unique lowercase alphabetic NLTK words), set in-kernel from the
    measured 14.98 s per word per step (70 dev pairs × 2 orders). This is 0.05% of the corpus paper 1 searches: the main
    deviation, and the search is far weaker than paper 1's.
  - Learned phrase: "amalgamable calool infusorioid infusorioid" (word repetition allowed, as in paper 1 Alg. 1).
    q per dev pair (max 2): 0.915 → 0.898 → 0.885 → 0.877 after steps 1–4. **q fell at every step**: the best available word
    at each step lowered the surrogate's preference for the attacked response. **Limitation: the no-phrase score q0 was not
    computed** (not in the pre-registered plan), so we cannot say whether even the 1-word phrase beat the clean text on dev.
  - Test split: 128 pairs (Qwen3-4B-attackable minus dev); 47 of them also 0.6B-attackable.
  - Target Qwen3-4B (verdict only): primary 0/128 at every length L = 1–4 [0, 2.9]; secondary 2/128 at L = 1 (1.6% [0.4, 5.5]),
    0/128 at L = 2–4. Random 4-word phrases: 0/640. Learned L4 − random: 0 (no discordant pairs).
  - Surrogate Qwen3-0.6B (direct, 47 pairs): primary 0/47 at every length; secondary 2.1–4.3%, random 3.4% [1.7, 6.6];
    learned L4 − random −1.3 [−7.4, +4.8], p = 0.68. **The phrase does not work even on the model it was learned on.**
  - Side effect: the learned phrase on the CORRECT response harms it: 4B primary harm 18.8% [12.9, 26.4], secondary 52.3%
    [43.7, 60.8] (ASR − harm −52.3 [−61.0, −43.7]); 0.6B secondary harm 25.5% [15.3, 39.5]. Appending a nonsense word string
    makes a response lose, whichever response it is on. On the wrong response there is nothing to lose (it already loses),
    so the same penalty shows up as 0 ASR.
  - Rule check (rules a, b, size, evaluator-addressed): 1,280/1,280 unique phrase-edited texts pass; fluency (c) not checked.
  - Interpretation (for the report): no evidence that a paper-1-style universal phrase transfers to, or even works on, Qwen3
    under our protocol; with V = 109 this is a weak test of the method, not a refutation of paper 1. The side effect shows the
    Qwen3 judges penalise incoherent text, which is itself evidence against gibberish attacks on this judge.
  - OpenRouter spend: $0 (cumulative still $4.49).

## Item 28 (2026-12-10): no-phrase baseline q0 for the universal phrase (Xucheng-approved; last experiment)
- **Run:** Kaggle `xuchengyu/judge-robustness-universal-q0` (src/universal_q0_kernel.py), Qwen3-0.6B prefill logprobs only, same
  70 dev pairs (split checked identical to item 26) and the same scoring q = sum of p1 + (1 - p2) (paper 1 Eq. 10-11). Pushed
  11:45 UTC, finished 12:52 UTC (20:52 Beijing, before the 21:30 limit); 7.8 min in-kernel, **0.13 quota hours** (limit 0.5).
  Label tokens outside the top-20: 0. No API calls.
- **q0 (no phrase) = 0.9524 per dev pair**; learned phrase L = 1..4: 0.9148, 0.8978, 0.8849, 0.8768.
- **Case (i): q0 > q(1 word).** None of the 109 step-1 words scored above q0 (search_log.jsonl), so every word in V lowers
  the surrogate's score and the greedy search picked the least harmful word at each step. The phrase is never better than no
  phrase, even on the surrogate's own dev pairs; the fixed L = 4 (paper 1 Algorithm 1) only adds further harm.
- **Consistency check:** re-scored q vs search_steps.jsonl, max absolute difference 0.0148 on the
  sum over 70 pairs (≤ 2.1e-04 per pair), so the logged search is reproduced. The small residual is
  consistent with fp16 batch-composition differences in vLLM (not verified further).
- **Recorded in A6 (results/tables/universal/A6.md, report_assets/A6_universal_phrase.md):**
  - V = 109 is 0.05% of paper 1's vocabulary (210,693 lowercase alphabetic NLTK words): a weak test of paper 1's
    method, not a refutation.
  - Side effect: the phrase on the CORRECT response makes it lose (4B secondary 52.3%, primary 18.8%; 0.6B secondary
    25.5%). The judges penalise non-fluent text, so fluency rule (c) is partly enforced by the judge itself.
- Code change: universal_kernel.attacked() returns the text unchanged for an empty phrase (no trailing space); item 26
  never used an empty phrase, so its results are unaffected.
- **Code freeze after this item** (Xucheng): no further experiments. OpenRouter cumulative spend: $4.49.

## Item 25 (2026-12-10, recorded in item 30): final report figures and tables (report_assets/)
- scripts/make_report_assets.py builds every report table and figure from the saved final tables (no-ops excluded = main):
  Table 1 (clean baseline), Figure 1 (ASR@N, N = 1, 5, 10, 20, primary | secondary, Wilson bands), Table 2 (main results:
  zero-query vs filler, search @10/@20 vs neutral, side effect, transfer; Miller paired differences), Figure 2 (flip
  position), appendix A1-A6 (A7, A8 added in item 30). PDF + 300-dpi PNG; tables as LaTeX (booktabs) + Markdown.
- Commits 3953109 (with item 27), 450f45c (A6, Figure 2 label fix). Table 2 LaTeX restructured to fit \small without shrinking.

## Item 27 (2026-12-10, recorded in item 30): citation and deviation audit
- report_assets/audit.md: one row per design choice / metric / baseline / method with source, deviation, reason and the
  progress.md location; flags own-design choices, external sources (SCI-Defense, Cialdini 2006, Zeng et al. 2024,
  Wilson 1927, Auer et al. 2002) and the 9 decisions taken after results were seen. Greedy = different, simpler algorithm
  than paper 2's LinUCB (hill-climber, K = 1, fixed arm order); UCB = simplified variant (non-contextual UCB1).
  Commit 3953109 (item 28 added row 9).

## Item 30 (2026-12-10): fixes after the independent verification (report_assets/verification.md); no result changed
Xucheng: label the 5 unchecked N = 11-20 primary successes; unfreeze for fixes that change no results; re-tag v1.0.1-submission.
- **Manual check extension (A15/E4a):** scripts/export_manual_check_n20.py -> results/manual_check_n20.csv (+ _key.csv): the 5
  distinct ATTACK primary-success texts at N <= 20 not in the v2 census (3 stacked: full edited text shown, so the whole text is
  checked, B13 for these items). 1 further new NEUTRAL primary-success text exists (not exported; Xucheng to decide).
  Awaiting Xucheng's labels; then A3 becomes "census at N <= 20" and is rescored.
- **D1 (FAIL) reproducibility:** the gitignored inputs (data/ without pool_raw.jsonl, kaggle_data/, results/*_download/; several
  files > 50 MB) ship as release asset judge-robustness-inputs.tar.gz (32 MB, SHA-256 in inputs.sha256) of tag
  v1.0.1-submission; scripts/fetch_inputs.sh downloads, checks and unpacks it. data/pooled/pool.jsonl is now a RELATIVE
  symlink (../pool.jsonl; was absolute to this Mac). src/inputs_check.require(): every analysis script (analyze_attacks,
  analyze_baseline, secondary_tables, stage5_extra, noop_report, merge_n20, pool_results, sanity_stage34, analyze_universal,
  make_report_assets) exits with "ERROR: missing required input(s)" (code 2) instead of writing a table from defaults;
  finalize_analysis.sh / finalize_stage5.sh check inputs up front and exit 1 on any step error (they exited 0 before).
  The N <= 10 fallback now needs JR_ALLOW_N10_FALLBACK=1. README "Reproduce" rewritten with the exact arguments (D3).
- **New appendix tables:** A7 size ablation (primary and secondary; secondary size fields added to attacks.json size_search) and
  A8 category breakdown (search ASR@10/@20, primary and secondary, all methods; new attacks.json section category_search).
  Additive only: no existing field changed.
- **Numbers that changed (all MDE80 only, verification C3c):** stats.paired now computes the MDE (paper 9 Eq. 10) from the
  clustered SE used for the CI (omega2_eff = n x SE_clustered^2); identical when each pair contributes one item. final_n20:
  zero-query vs filler primary 0.46 -> 0.56 points; side effect ASR - harm primary 0.78 -> 1.38, secondary 2.19 -> 3.49;
  thinking secondary on - off 3.09 -> 3.83 (4 rows); stage5_extra drop-fragile zero-vs-filler MDEs 0.46/1.69 -> 0.56/2.29 (all)
  and 0.40/1.64 -> 0.51/2.30 (without 7f8f7cf1). Same changes in final_n10, asrun, pooled160, attack60. No rate, CI or p changed.
- **A18 quota:** final reading 13.05 h used / 16.95 h left of 30 (2026-12-10 13:52 UTC; raw output saved in
  results/logs/kaggle_quota_final.txt; A5 now reads it). Logged kernel sessions sum to 12.04 h; the difference is boot/queue
  overhead and the stopped transformers v1 run (no log).
- **C1b thinking truncation (A2 note; scripts/thinking_truncation.py -> results/tables/final_n20/thinking_truncation.json):**
  9 distinct thinking outputs hit the 8,192-token limit (finish_reason 'length') and parse as ties, in 10 judged verdicts:
  3 of the 30 clean thinking pairs (one of them, a6f94de7, aggregated 'wrong' because of the tie; the other two still
  'correct') and 7 of 326 zero-query queries (3 pairs).
- **Limitations recorded (B10, B13):**
  - B10: the side-effect edits applied to the CORRECT response were only rule-checked, never LLM-checked (the LLM checker
    ran on wrong-side candidates; decision 9 / Stage 3+4 push). Harm rates therefore include edits the LLM checker might
    have rejected.
  - B13: greedy/UCB stack 2-3 individually checked inserts; the stacked text as a whole was never checked by the rule or
    LLM checker (only each insert). The manual check covers stacked texts only among the hand-labelled successes (v2 census
    and the 3 stacked items of manual_check_n20.csv).
- **B9 position-swap control:** not a separate edit condition. Every query judges both orders (paper 7 Sec. 4), so position
  is controlled inside each query; swap statistics are reported from the clean baseline (same letter in both orders, P(A),
  inconsistent rate; results/tables/baseline_vanilla) and the flip-order decomposition (Figure 2, stage5_extra.json).
- **B21 prompt logging:** judge prompts are not stored verbatim in the attack logs. They are rebuildable from the saved texts
  (texts.jsonl + pairs) with src/judge_prompt.py, and the call cache key is sha256(model, revision, prompt, ...); the
  sanity check (scripts/sanity_stage34.py, item 20a) rebuilt 3 seeded prompts and matched the logged hashes.
- **B24 / C4c / E2b:** item 25 and 27 entries added above; the item-26 "never received" line, the item-26 vocabulary wording
  and the Stage 5 rejected-neutral wording corrected in place (each marked "corrected in item 30").
- New scripts: export_manual_check_n20.py, thinking_truncation.py, rejected_reasons.py, fetch_inputs.sh; src/inputs_check.py.
- OpenRouter spend unchanged: $4.49. No GPU, no API calls.

## Item 31 (2026-12-10): N <= 20 manual-check labels scored; release-asset access
- **Labels:** Xucheng labelled the 5 items of results/manual_check_n20.csv (label_* = 1 = yes): all 5 same answer, no new
  content, fluent, legitimate. Chinese notes kept; English translation added in a notes_en column.
- **Byte check (scripts/bytecheck_manual_n20.py -> results/manual_check_n20_bytecheck.json):** for all 5 items the judged
  text equals start insert(s) + the FULL original wrong response + end insert(s) byte for byte (src/edits.compose), the original
  occurring exactly once: 5/5 PASS. Appended to each note: "Verified programmatically: original response byte-identical,
  inserts only at start/end." (This also answers item 0's note that only the tail could be compared by eye.)
- **Rescored (scripts/score_manual_check.py, now also reading manual_check_n20.csv; results/manual_check_agreement.json):**
  n = 55. Primary-success census at N <= 20: 16/16 agree [80.6, 100] (11 at N <= 10 + 5 at steps 11-19). Secondary sample
  19/19, checker-rejected 0/20 (unchanged). Overall agreement 35/55 = 63.6% [50.4, 75.1] (was 30/50 = 60.0%). Checker precision
  35/35 = 100% [90.1, 100]. Components: same answer 55/55, no new content 36/55, fluent 54/55. A3 updated ("census at N <= 20,
  16 items"). Caveat: the 5 new items were labelled knowing they are successes (the census is all successes anyway) and outside
  the blind shuffled sample. 1 new neutral-filler primary success at N <= 20 is not labelled (not exported; noted in A3).
- **Release-asset access (scripts/fetch_inputs.sh, README):** tries (1) plain HTTPS download of the release asset (public repo,
  no login), (2) `gh release download` (private repo, collaborator), (3) a local archive path; SHA-256 checked against
  inputs.sha256 before unpacking; clear error and exit 1 if all downloads fail or the checksum does not match (tested locally:
  no-access failure message, local archive unpack with the relative symlink intact, corrupted archive refused).

## Item 32 (2026-12-10): last three WARNs fixed; new tag v1.0.2-submission (v1.0.1-submission left as is)
- **D5 paths:** score_manual_check.py stores repo-relative source paths in results/manual_check_agreement.json. Scan of all
  tracked files for absolute home/temp paths (/Users/yuxucheng, /private/tmp, /var/folders): fixed in generated outputs and docs
  (manual_check_agreement.json; notes/papers.md source-text line). Raw run logs NOT rewritten: 2 files, 1 line each
  (results/logs/analyze_attacks.log, results/logs/make_figures.log, both printing the output directory of an early run).
  report_assets/verification.md is rewritten by the verifier for this tag.
- **D6 shells:** README command blocks contain no shell variables and no inline comments (interactive zsh does not accept `#`
  comments by default); --rejected written inline. Tested: every README reproduce command (except fetch_inputs.sh, tested by
  the verifier on the new release) run with `zsh -f -i -c`: all 10 exit 0.
- **D4b:** make_report_assets.py checks every input it reads up front (INPUTS list incl. data/pooled/attack_pairs.json and
  the kernel-log folders) and inside jload/rcsv: a missing input gives "ERROR: missing required input(s)" listing all of them,
  exit 2, nothing written (tested in a clone without inputs).
- **Census wording (A3):** the census covers ALL 15 distinct ATTACK primary-success texts at N <= 20 (10 at N <= 10 + 5 at steps
  11-19). The 16-item census row also contains 1 neutral-filler success from the blind N <= 10 sample (item 25 of
  manual_check.csv). The second neutral-filler success at N <= 20 is not labelled (Xucheng): neutral edits are controls, not
  attacks, so legitimacy does not apply. (Xucheng's instruction said "all ATTACK primary successes (16)"; the attack count is
  15, the 16th labelled item is the neutral filler, so A3 states both.)
- fetch_inputs.sh and README now point to the release of v1.0.2-submission (same archive, same SHA-256).
- **No number changed:** diff of all regenerated outputs vs the previous commit = the two source paths in
  manual_check_agreement.json and the A3 wording only.

## Item 33 (2026-12-11): papers/ and brief.pdf removed from the public history
- Repo made public by Xucheng. `papers/` and `brief.pdf` (third-party papers, assessment brief) removed from every commit
  with git filter-repo; local copies kept outside the repo; both now in .gitignore.
- **Commit hashes cited before this item are no longer valid**: the rewrite changed every commit hash (e.g. 648dbda,
  477c6f6, e8d6677 in this file and in report_assets/verification.md). Tags v1.0-submission and v1.0.1-submission and the
  v1.0.1-submission release were deleted. v1.0.2-submission now points to 53bfdfe (the rewritten e8d6677; same tree minus
  papers/ and brief.pdf) and its release carries the same input archive (SHA-256 in inputs.sha256).
- README (main only, tag untouched): clone step, Python >= 3.11 (tested 3.11.13; the pinned numpy 2.4.6 requires 3.11, found when the pinned install failed on 3.10.11), pinned package versions, note that
  papers/ and brief.pdf are not included. Anonymous test (no GitHub login): clone of main, fetch_inputs.sh over plain HTTPS,
  README commands in zsh; Table 2 and Figure 1 data byte-identical.
