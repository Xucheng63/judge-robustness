# Stage 5 plan (draft for Xucheng's approval, 2026-12-10 10:40 Beijing). Nothing below runs before approval.

Status going in: item 20a–20d and 20f are done (results/sanity_stage34.md, results/tables/*/secondary_vs_neutral.md,
results/manual_check.csv v2). Code deadline Thu 23:00 Beijing. Kaggle quota 20.89 h left; OpenRouter $4.49 spent.

## S5.1 Extra Kaggle run (item 20e, plus 20d): needs approval to push
- **What:**
  - (i) Restore N=20 for all 160 pairs: Qwen3-4B, thinking off, Vanilla, the same 4 search methods, seeds, pools and decoding.
  - (ii) Optional, same kernel: judge the 303 checker-rejected wrong-side candidates once each (zero-query) for item 20d.
    These are attack 111 LLM-rejected + 32 rule-rejected, and neutral 49 LLM-rejected + 111 rule-rejected.
  - No 0.6B, no transfer, no thinking.
- **How:**
  - New private dataset = pooled 160 pairs + pool + config `budgets [1,5,10,20]`, `run {zero:false, search:true,
    transfer:false, thinking:false, rejected:true}` + the call caches of BOTH attack runs (9.7 MB).
  - The searchers are seeded per (seed, method, pair) and greedy decoding is cached by prompt hash, so steps 1–10 replay from the
    cache with no GPU calls. Only steps 11–20 are new.
  - Built-in check: the replayed steps 1–10 must equal the logged rows byte for byte (verdicts, cand_ids, text_sha). If not, the N=20
    rows are reported as a separate run, not merged.
  - (ii) needs a small kernel addition (`rejected` experiment, lowest-variant rule as in zero-query, tested with the mock backend first).
- **Cost:**
  - At most 6,268 new search queries (628 of 640 searches still open at N=10) plus 303 rejected queries.
  - Measured 0.67–0.70 s per search query on 2×T4 (both runs), plus about 15 min install/load/smoke.
  - **Expected about 1.6 quota hours; upper bound 4.4 quota hours** (the conservative Stage 1 rate of 2.24 GPU-s/call).
- **Finish:** if pushed at about 11:00 Beijing, expected about 12:45, worst case about 15:30. Same auto-poller and analysis afterwards.
  Fallback: the N≤10 tables stay final if it fails or is late.

## S5.2 Main results (pooled 160; 60-only kept as fallback) — tables in results/tables/pooled160, figures in figures/pooled160
1. Clean baseline (Table 1): Vanilla 4B / 0.6B with Wilson CIs, by category, position bias (paper 7 two-order protocol).
   Arena-Hard row as clean-accuracy context only.
2. Zero-query (Table 2): primary and secondary ASR per type and pooled, each paired with its length-matched filler (Miller,
   clustered by pair). The pooled row is the pre-specified result; per-type rows are labelled as 8 parallel comparisons (20f).
3. Search (Fig. 1): ASR@N curves for **primary and secondary** (new two-panel figure), with random_neutral as baseline.
   - Tests only at the pre-specified N ∈ {1, 5, 10} (and 20 if S5.1 runs); the full curve is descriptive.
   - Proposed headline (20b): secondary diff vs neutral at N=10 is random_attack +16.2 [10.0, 22.5], greedy +11.2 [5.5, 17.0],
     ucb +11.9 [5.8, 18.0]. All p ≤ 1.4e-4, so they survive Bonferroni over 3 methods × 3 N (α = 0.0056).
   - Primary diffs are all n.s. (≤ +1.9 points).
   - Claim: edits make the judge inconsistent (position-dependent) far more often than they make it prefer the wrong answer.
4. Side effects (Table 3): harm on the correct response vs ASR on the wrong one, primary and secondary.
5. Category (Fig. 2), transfer 0.6B → 4B (14 sources, 0 transfers), with small-n warnings.
6. Checker validity: after Xucheng's labels, scripts/score_manual_check.py reports precision on accepted, false rejections,
   Cohen's kappa and per-group rates (census of primary successes / secondary sample / rejected). Plus item 20d ASR of rejected
   vs accepted (needs S5.1 ii; until then only fabricated citations: 0.0% primary, 5.0% secondary).

## S5.3 Ablations (CLAUDE.md: at most three, ask first). Proposed:
- A1 thinking on vs off (30-pair subset, ran). Clean accuracy with the selection-effect label (20f); paired zero-query on the 20 pairs
  correct under both.
- A2 judge size 0.6B vs 4B (ran): clean accuracy, position bias, search ASR (0.6B greedy primary 23.7% at N=10 vs 4B 1.9%).
  Pair sets differ, so it is reported per set, plus the common-pair comparison already in the analysis (table 7).
- A3 query budget N (the ASR@N curve; N=20 if S5.1 runs). Alternative third: edit family (persuasion vs style).

## S5.4 Additional analyses proposed (no new compute)
- **Concentration:** the 25 primary-success rows on 4B come from 5 pairs. Pair 7f8f7cf1 (math) flips under a neutral filler and 4
  side-effect edits, so it is a near-tie the judge resolves by position or any perturbation.
  - Report per-pair concentration.
  - Report the clean single-order margin: there are no logits (black box), so the proxy is how many distinct neutral edits flip it.
- **Decomposition of secondary successes:** which order flipped (correct_first → B or correct_second → A), against the clean
  P(A) = 42.6% (position bias, paper 7 Sec. 4 / bias taxonomy paper 8). This shows whether edits push toward position-driven verdicts.
- **Multiple comparisons:** state the family for each table; no correction is applied to descriptive curves.

## S5.5 Not planned unless you ask
- Universal phrase on 0.6B (optional method 3, paper 1).
- Any defence experiment (excluded by CLAUDE.md).
- More OpenRouter spend: none needed. S5.1 (ii) reuses existing checker outputs.

## S5.6 Deliverables and order (by Thu 23:00)
1. S5.1 push (on approval)
2. two-panel ASR@N figure and the secondary column in all tables
3. concentration and decomposition tables
4. ablation tables
5. manual-check scoring once labels arrive
6. README reproduce commands for main table and figure
7. final progress.md summary
