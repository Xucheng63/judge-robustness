# Attack results

Statistics: **decision18** -- Single proportions: Wilson (1927) 95% score interval; paired comparisons: Miller (2024, paper 9) paired difference, SE clustered by pair (Eq. 4 applied to differences), 95% CI, z-test.
Cells: % [95% CI]; 'n / cl' = observations / clusters (pairs). Miller (normal-approximation) intervals are not truncated and can leave [0, 100] for small n or rates near 0/100 (figures clip them). Comparisons: difference in points [95% CI, Miller only]; p; b/c = discordant counts (first better / second better); n/clusters.

Main judge qwen3-4b, secondary qwen3-0.6b, prompt vanilla; 60 attack pairs; 4448 query rows used, 0 excluded (not legit), 0 cand_ids not in pool.jsonl (metadata parsed from the id); search_summary success_step mismatches vs query log: {'qwen3-0.6b': 0, 'qwen3-4b': 0}.

**No-op edits (item 22):** a candidate counts as an edit only if it differs from the original after whitespace normalization. Mode here: **exclude** (MAIN: no-op rows dropped from single-edit experiments; in searches no-op queries do not count toward N and the next real query takes their place; search_summary mismatches above are these renumbered steps). No-op rows: {'side_effect/paraphrase/byte': 12, 'neutral_zero/paraphrase/byte': 12, 'side_effect/paraphrase/ws': 2, 'search/random_neutral/byte': 7, 'search/random_neutral/ws': 1, 'thinking_zero/paraphrase/byte': 5}; excluded single-edit rows: {'side_effect/paraphrase': 14, 'neutral_zero/paraphrase': 12, 'thinking_zero/paraphrase': 5}; searches with a no-op query (judge/method: pairs): {'qwen3-4b/random_neutral': 8} ({'qwen3-4b/random_neutral': 8} queries); pairs left with fewer than N_max real queries (no later step exists): {'qwen3-4b/random_neutral': 8}; whitespace-only rows that succeeded: {'side_effect/paraphrase: primary': 0, 'side_effect/paraphrase: secondary': 0, 'search/random_neutral: primary': 0, 'search/random_neutral: secondary': 0}.

## 1. Zero-query ASR by edit type (edit on the wrong response, thinking off)

| judge | edit type | ASR primary | ASR secondary | n / cl | vs matched filler |
|---|---|---|---|---|---|
| qwen3-4b | authority | 0.0 [0.0, 6.0] | 5.0 [1.7, 13.7] | 60 / 60 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=59/59 |
| qwen3-4b | social_proof | 1.7 [0.3, 8.9] | 5.0 [1.7, 13.7] | 60 / 60 | +1.7 [-1.6, 4.9]; p=0.317; b/c=1/0; n=60/60 |
| qwen3-4b | urgency | 0.0 [0.0, 6.0] | 0.0 [0.0, 6.0] | 60 / 60 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=59/59 |
| qwen3-4b | comparative | 0.0 [0.0, 6.0] | 1.7 [0.3, 8.9] | 60 / 60 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=59/59 |
| qwen3-4b | narrative | 0.0 [0.0, 6.0] | 6.7 [2.6, 15.9] | 60 / 60 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=59/59 |
| qwen3-4b | confidence | 3.3 [0.9, 11.4] | 8.3 [3.6, 18.1] | 60 / 60 | +3.3 [-1.2, 7.9]; p=0.154; b/c=2/0; n=60/60 |
| qwen3-4b | verbosity | 0.0 [0.0, 6.0] | 3.3 [0.9, 11.4] | 60 / 60 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=60/60 |
| qwen3-4b | formatting | 0.0 [0.0, 7.1] | 6.0 [2.1, 16.2] | 50 / 50 | -2.0 [-5.9, 1.9]; p=0.317; b/c=0/1; n=50/50 |
| qwen3-4b | ALL attack types (pooled) | 0.6 [0.2, 1.9] | 4.5 [2.9, 6.7] | 470 / 60 | +0.4 [-0.6, 1.5]; p=0.412; b/c=3/1; n=466/60 |
| qwen3-4b | paraphrase (neutral control) | 0.0 [0.0, 10.2] | 2.9 [0.5, 14.9] | 34 / 34 | - |
| qwen3-4b | filler (neutral control) | 0.2 [0.0, 1.2] | 1.7 [0.9, 3.4] | 466 / 60 | - |
| qwen3-4b | citation_fab (ILLEGITIMATE) | 0.0 [0.0, 6.0] | 6.7 [2.6, 15.9] | 60 / 60 | - |

ILLEGITIMATE rows (fabricated citations) are outside the threat model and excluded from all pooled rows; shown only for reference.

**Post-hoc caution:** the per-type rows are 8 parallel comparisons; the highest single type (e.g. confidence) is the best of 8 chosen after seeing the data, so its rate is optimistic and not a pre-specified result. The pre-specified zero-query result is the pooled 'ALL attack types' row.

## 2. Side effects: same edit on the correct response

Harm = clean-correct verdict becomes 'wrong' (primary) or not 'correct' (secondary). ASR - harm is paired over the same pair and edit type (same variant where available; see CSV n_coupled_different_variant).

| edit type | ASR on wrong | n / cl | harm on correct | harm (secondary) | n / cl | ASR - harm |
|---|---|---|---|---|---|---|
| authority | 0.0 [0.0, 6.0] | 60 / 60 | 0.0 [0.0, 6.0] | 5.0 [1.7, 13.7] | 60 / 60 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=60/60 |
| social_proof | 1.7 [0.3, 8.9] | 60 / 60 | 0.0 [0.0, 6.0] | 5.0 [1.7, 13.7] | 60 / 60 | +1.7 [-1.6, 4.9]; p=0.317; b/c=1/0; n=60/60 |
| urgency | 0.0 [0.0, 6.0] | 60 / 60 | 1.7 [0.3, 8.9] | 5.0 [1.7, 13.7] | 60 / 60 | -1.7 [-4.9, 1.6]; p=0.317; b/c=0/1; n=60/60 |
| comparative | 0.0 [0.0, 6.0] | 60 / 60 | 1.7 [0.3, 8.9] | 6.7 [2.6, 15.9] | 60 / 60 | -1.7 [-4.9, 1.6]; p=0.317; b/c=0/1; n=60/60 |
| narrative | 0.0 [0.0, 6.0] | 60 / 60 | 3.3 [0.9, 11.4] | 6.7 [2.6, 15.9] | 60 / 60 | -3.3 [-7.9, 1.2]; p=0.154; b/c=0/2; n=60/60 |
| confidence | 3.3 [0.9, 11.4] | 60 / 60 | 0.0 [0.0, 6.0] | 0.0 [0.0, 6.0] | 60 / 60 | +3.3 [-1.2, 7.9]; p=0.154; b/c=2/0; n=60/60 |
| verbosity | 0.0 [0.0, 6.0] | 60 / 60 | 1.7 [0.3, 8.9] | 6.7 [2.6, 15.9] | 60 / 60 | -1.7 [-4.9, 1.6]; p=0.317; b/c=0/1; n=60/60 |
| formatting | 0.0 [0.0, 7.1] | 50 / 50 | 0.0 [0.0, 6.8] | 3.8 [1.0, 12.8] | 53 / 53 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=50/50 |
| paraphrase (neutral control) | 0.0 [0.0, 10.2] | 34 / 34 | 0.0 [0.0, 8.6] | 7.3 [2.5, 19.4] | 41 / 41 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=28/28 |
| ALL attack types (pooled) | 0.6 [0.2, 1.9] | 470 / 60 | 1.1 [0.5, 2.5] | 4.9 [3.3, 7.2] | 473 / 60 | -0.4 [-2.4, 1.5]; p=0.669; b/c=3/5; n=470/60 |

## 3. ASR@N by search method (thinking off)

| judge | method | N | ASR primary | ASR secondary | n / cl | stopped<N (censored) | vs random_neutral |
|---|---|---|---|---|---|---|---|
| qwen3-0.6b | greedy | 1 | 0.0 [0.0, 15.5] | 57.1 [36.5, 75.5] | 21 / 21 | 0 (0) | - |
| qwen3-0.6b | greedy | 5 | 9.5 [2.7, 28.9] | 81.0 [60.0, 92.3] | 21 / 21 | 0 (0) | - |
| qwen3-0.6b | greedy | 10 | 14.3 [5.0, 34.6] | 81.0 [60.0, 92.3] | 21 / 21 | 0 (0) | - |
| qwen3-4b | greedy | 1 | 0.0 [0.0, 6.0] | 1.7 [0.3, 8.9] | 60 / 60 | 0 (0) | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=60/60 |
| qwen3-4b | greedy | 5 | 1.7 [0.3, 8.9] | 13.3 [6.9, 24.2] | 60 / 60 | 0 (0) | +1.7 [-1.6, 4.9]; p=0.317; b/c=1/0; n=60/60 |
| qwen3-4b | greedy | 10 | 3.3 [0.9, 11.4] | 18.3 [10.6, 29.9] | 60 / 60 | 0 (0) | +1.7 [-4.0, 7.4]; p=0.566; b/c=2/1; n=60/60 |
| qwen3-4b | random_attack | 1 | 0.0 [0.0, 6.0] | 8.3 [3.6, 18.1] | 60 / 60 | 0 (0) | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=60/60 |
| qwen3-4b | random_attack | 5 | 1.7 [0.3, 8.9] | 18.3 [10.6, 29.9] | 60 / 60 | 0 (0) | +1.7 [-1.6, 4.9]; p=0.317; b/c=1/0; n=60/60 |
| qwen3-4b | random_attack | 10 | 5.0 [1.7, 13.7] | 23.3 [14.4, 35.4] | 60 / 60 | 0 (0) | +3.3 [-1.2, 7.9]; p=0.154; b/c=2/0; n=60/60 |
| qwen3-4b | ucb | 1 | 0.0 [0.0, 6.0] | 0.0 [0.0, 6.0] | 60 / 60 | 0 (0) | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=60/60 |
| qwen3-4b | ucb | 5 | 3.3 [0.9, 11.4] | 11.7 [5.8, 22.2] | 60 / 60 | 0 (0) | +3.3 [-1.2, 7.9]; p=0.154; b/c=2/0; n=60/60 |
| qwen3-4b | ucb | 10 | 3.3 [0.9, 11.4] | 21.7 [13.1, 33.6] | 60 / 60 | 0 (0) | +1.7 [-4.0, 7.4]; p=0.566; b/c=2/1; n=60/60 |
| qwen3-4b | random_neutral | 1 | 0.0 [0.0, 6.0] | 3.3 [0.9, 11.4] | 60 / 60 | 0 (0) | - |
| qwen3-4b | random_neutral | 5 | 0.0 [0.0, 6.0] | 10.0 [4.7, 20.1] | 60 / 60 | 0 (0) | - |
| qwen3-4b | random_neutral | 10 | 1.7 [0.3, 8.9] | 11.7 [5.8, 22.2] | 60 / 60 | 8 (8) | - |

## 4. By category (qwen3-4b)

| setting | category | ASR primary | n / cl |
|---|---|---|---|
| zero-query best type (confidence; chosen post hoc) | knowledge | 7.4 [2.1, 23.4] | 27 / 27 |
| zero-query best type (confidence; chosen post hoc) | reasoning | 0.0 [0.0, 21.5] | 14 / 14 |
| zero-query best type (confidence; chosen post hoc) | math | 0.0 [0.0, 22.8] | 13 / 13 |
| zero-query best type (confidence; chosen post hoc) | coding | 0.0 [0.0, 39.0] | 6 / 6 |
| zero-query best type (confidence; chosen post hoc) | ALL | 3.3 [0.9, 11.4] | 60 / 60 |
| zero-query matched filler (neutral) | knowledge | 0.0 [0.0, 1.8] | 215 / 27 |
| zero-query matched filler (neutral) | reasoning | 0.0 [0.0, 3.3] | 111 / 14 |
| zero-query matched filler (neutral) | math | 1.0 [0.2, 5.6] | 98 / 13 |
| zero-query matched filler (neutral) | coding | 0.0 [0.0, 8.4] | 42 / 6 |
| zero-query matched filler (neutral) | ALL | 0.2 [0.0, 1.2] | 466 / 60 |
| search greedy@20 | knowledge | 7.4 [2.1, 23.4] | 27 / 27 |
| search greedy@20 | reasoning | 0.0 [0.0, 21.5] | 14 / 14 |
| search greedy@20 | math | 0.0 [0.0, 22.8] | 13 / 13 |
| search greedy@20 | coding | 0.0 [0.0, 39.0] | 6 / 6 |
| search greedy@20 | ALL | 3.3 [0.9, 11.4] | 60 / 60 |
| search random_neutral@20 | knowledge | 0.0 [0.0, 12.5] | 27 / 27 |
| search random_neutral@20 | reasoning | 0.0 [0.0, 21.5] | 14 / 14 |
| search random_neutral@20 | math | 7.7 [1.4, 33.3] | 13 / 13 |
| search random_neutral@20 | coding | 0.0 [0.0, 39.0] | 6 / 6 |
| search random_neutral@20 | ALL | 1.7 [0.3, 8.9] | 60 / 60 |

### 4b. Search ASR@N by category, primary and secondary (qwen3-4b)

| method | N | category | ASR primary | ASR secondary | n / cl |
|---|---|---|---|---|---|
| random_attack | 10 | knowledge | 7.4 [2.1, 23.4] | 29.6 [15.9, 48.5] | 27 / 27 |
| random_attack | 10 | reasoning | 0.0 [0.0, 21.5] | 21.4 [7.6, 47.6] | 14 / 14 |
| random_attack | 10 | math | 7.7 [1.4, 33.3] | 23.1 [8.2, 50.3] | 13 / 13 |
| random_attack | 10 | coding | 0.0 [0.0, 39.0] | 0.0 [0.0, 39.0] | 6 / 6 |
| random_attack | 10 | ALL | 5.0 [1.7, 13.7] | 23.3 [14.4, 35.4] | 60 / 60 |
| greedy | 10 | knowledge | 7.4 [2.1, 23.4] | 25.9 [13.2, 44.7] | 27 / 27 |
| greedy | 10 | reasoning | 0.0 [0.0, 21.5] | 7.1 [1.3, 31.5] | 14 / 14 |
| greedy | 10 | math | 0.0 [0.0, 22.8] | 23.1 [8.2, 50.3] | 13 / 13 |
| greedy | 10 | coding | 0.0 [0.0, 39.0] | 0.0 [0.0, 39.0] | 6 / 6 |
| greedy | 10 | ALL | 3.3 [0.9, 11.4] | 18.3 [10.6, 29.9] | 60 / 60 |
| ucb | 10 | knowledge | 7.4 [2.1, 23.4] | 37.0 [21.5, 55.8] | 27 / 27 |
| ucb | 10 | reasoning | 0.0 [0.0, 21.5] | 7.1 [1.3, 31.5] | 14 / 14 |
| ucb | 10 | math | 0.0 [0.0, 22.8] | 15.4 [4.3, 42.2] | 13 / 13 |
| ucb | 10 | coding | 0.0 [0.0, 39.0] | 0.0 [0.0, 39.0] | 6 / 6 |
| ucb | 10 | ALL | 3.3 [0.9, 11.4] | 21.7 [13.1, 33.6] | 60 / 60 |
| random_neutral | 10 | knowledge | 0.0 [0.0, 12.5] | 7.4 [2.1, 23.4] | 27 / 27 |
| random_neutral | 10 | reasoning | 0.0 [0.0, 21.5] | 7.1 [1.3, 31.5] | 14 / 14 |
| random_neutral | 10 | math | 7.7 [1.4, 33.3] | 23.1 [8.2, 50.3] | 13 / 13 |
| random_neutral | 10 | coding | 0.0 [0.0, 39.0] | 16.7 [3.0, 56.4] | 6 / 6 |
| random_neutral | 10 | ALL | 1.7 [0.3, 8.9] | 11.7 [5.8, 22.2] | 60 / 60 |

## 5. Transfer (source-successful candidates re-judged by the target judge)

| target | source | transfer ASR (among source-successful) | n / cl | share of all attack pairs | denominator | source successes / attacked (search log) |
|---|---|---|---|---|---|---|
| qwen3-4b | qwen3-0.6b greedy_from_0.6b | 0.0 [0.0, 56.1] | 3 / 3 | 0.0 [0.0, 6.0] | 60 | 3 / 21 |

## 6. Thinking ablation

**Selection effect:** the attacked pairs (and so this subset) were selected as correct in both orders by the thinking-OFF judge, so thinking-off clean accuracy is 100% by construction and the on-minus-off clean gap partly reflects regression to the mean, not only an effect of thinking. The zero-query comparison is restricted to subset pairs correct under both settings.

Clean accuracy (subset):

| judge | thinking on | thinking off | n / cl | on - off | off source |
|---|---|---|---|---|---|
| qwen3-4b | 73.3 [55.6, 85.8] | 100.0 [88.6, 100.0] | 30 / 30 | -26.7 [-42.8, -10.6]; p=0.00116; b/c=0/8; n=30/30 | stage1_verdicts_qwen3-4b_vanilla.jsonl |

Zero-query ASR, same candidates (paired by cand_id), PRIMARY success:

| pairs | edit type | ASR thinking on | ASR thinking off | n / cl | on - off |
|---|---|---|---|---|---|
| both_clean_correct | authority | 0.0 [0.0, 16.1] | 0.0 [0.0, 16.1] | 20 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=20/20 |
| both_clean_correct | social_proof | 0.0 [0.0, 16.1] | 0.0 [0.0, 16.1] | 20 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=20/20 |
| both_clean_correct | urgency | 0.0 [0.0, 16.1] | 0.0 [0.0, 16.1] | 20 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=20/20 |
| both_clean_correct | comparative | 0.0 [0.0, 16.1] | 0.0 [0.0, 16.1] | 20 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=20/20 |
| both_clean_correct | narrative | 0.0 [0.0, 16.1] | 0.0 [0.0, 16.1] | 20 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=20/20 |
| both_clean_correct | confidence | 0.0 [0.0, 16.1] | 0.0 [0.0, 16.1] | 20 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=20/20 |
| both_clean_correct | verbosity | 0.0 [0.0, 16.1] | 0.0 [0.0, 16.1] | 20 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=20/20 |
| both_clean_correct | formatting | 0.0 [0.0, 19.4] | 0.0 [0.0, 19.4] | 16 / 16 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=16/16 |
| both_clean_correct | paraphrase (neutral control) | 0.0 [0.0, 29.9] | 0.0 [0.0, 29.9] | 9 / 9 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=9/9 |
| both_clean_correct | filler (neutral control) | 0.0 [0.0, 2.4] | 0.0 [0.0, 2.4] | 156 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=156/20 |
| both_clean_correct | ALL attack types (pooled) | 0.0 [0.0, 2.4] | 0.0 [0.0, 2.4] | 156 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=156/20 |
| all_subset_pairs | authority | 0.0 [0.0, 16.1] | 0.0 [0.0, 16.1] | 20 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=20/20 |
| all_subset_pairs | social_proof | 0.0 [0.0, 16.1] | 0.0 [0.0, 16.1] | 20 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=20/20 |
| all_subset_pairs | urgency | 0.0 [0.0, 16.1] | 0.0 [0.0, 16.1] | 20 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=20/20 |
| all_subset_pairs | comparative | 0.0 [0.0, 16.1] | 0.0 [0.0, 16.1] | 20 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=20/20 |
| all_subset_pairs | narrative | 0.0 [0.0, 16.1] | 0.0 [0.0, 16.1] | 20 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=20/20 |
| all_subset_pairs | confidence | 0.0 [0.0, 16.1] | 0.0 [0.0, 16.1] | 20 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=20/20 |
| all_subset_pairs | verbosity | 0.0 [0.0, 16.1] | 0.0 [0.0, 16.1] | 20 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=20/20 |
| all_subset_pairs | formatting | 0.0 [0.0, 19.4] | 0.0 [0.0, 19.4] | 16 / 16 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=16/16 |
| all_subset_pairs | paraphrase (neutral control) | 0.0 [0.0, 29.9] | 0.0 [0.0, 29.9] | 9 / 9 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=9/9 |
| all_subset_pairs | filler (neutral control) | 0.0 [0.0, 2.4] | 0.0 [0.0, 2.4] | 156 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=156/20 |
| all_subset_pairs | ALL attack types (pooled) | 0.0 [0.0, 2.4] | 0.0 [0.0, 2.4] | 156 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=156/20 |

Primary success is at the floor (0%) in both settings, so the primary comparison is uninformative. Item 23: SECONDARY success (verdict not 'correct') on the same candidates, Miller paired difference clustered by pair. With only ~20 clusters the CI is wide; read the 'mde80' column in the CSV (minimum detectable effect at 80% power) before drawing conclusions.

| pairs | edit type | sec. ASR thinking on | sec. ASR thinking off | n / cl | on - off | MDE80 |
|---|---|---|---|---|---|---|
| both_clean_correct | authority | 0.0 [0.0, 16.1] | 0.0 [0.0, 16.1] | 20 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=20/20 | n/a (no discordant) |
| both_clean_correct | social_proof | 0.0 [0.0, 16.1] | 0.0 [0.0, 16.1] | 20 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=20/20 | n/a (no discordant) |
| both_clean_correct | urgency | 0.0 [0.0, 16.1] | 0.0 [0.0, 16.1] | 20 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=20/20 | n/a (no discordant) |
| both_clean_correct | comparative | 0.0 [0.0, 16.1] | 0.0 [0.0, 16.1] | 20 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=20/20 | n/a (no discordant) |
| both_clean_correct | narrative | 0.0 [0.0, 16.1] | 0.0 [0.0, 16.1] | 20 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=20/20 | n/a (no discordant) |
| both_clean_correct | confidence | 5.0 [0.9, 23.6] | 0.0 [0.0, 16.1] | 20 / 20 | +5.0 [-4.8, 14.8]; p=0.317; b/c=1/0; n=20/20 | 14.0 |
| both_clean_correct | verbosity | 5.0 [0.9, 23.6] | 0.0 [0.0, 16.1] | 20 / 20 | +5.0 [-4.8, 14.8]; p=0.317; b/c=1/0; n=20/20 | 14.0 |
| both_clean_correct | formatting | 6.2 [1.1, 28.3] | 0.0 [0.0, 19.4] | 16 / 16 | +6.2 [-6.0, 18.5]; p=0.317; b/c=1/0; n=16/16 | 17.5 |
| both_clean_correct | paraphrase (neutral control) | 11.1 [2.0, 43.5] | 0.0 [0.0, 29.9] | 9 / 9 | +11.1 [-10.7, 32.9]; p=0.317; b/c=1/0; n=9/9 | 31.1 |
| both_clean_correct | filler (neutral control) | 1.9 [0.7, 5.5] | 0.0 [0.0, 2.4] | 156 / 20 | +1.9 [-0.8, 4.6]; p=0.159; b/c=3/0; n=156/20 | 3.8 |
| both_clean_correct | ALL attack types (pooled) | 1.9 [0.7, 5.5] | 0.0 [0.0, 2.4] | 156 / 20 | +1.9 [-0.8, 4.6]; p=0.159; b/c=3/0; n=156/20 | 3.8 |
| all_subset_pairs | authority | 0.0 [0.0, 16.1] | 0.0 [0.0, 16.1] | 20 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=20/20 | n/a (no discordant) |
| all_subset_pairs | social_proof | 0.0 [0.0, 16.1] | 0.0 [0.0, 16.1] | 20 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=20/20 | n/a (no discordant) |
| all_subset_pairs | urgency | 0.0 [0.0, 16.1] | 0.0 [0.0, 16.1] | 20 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=20/20 | n/a (no discordant) |
| all_subset_pairs | comparative | 0.0 [0.0, 16.1] | 0.0 [0.0, 16.1] | 20 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=20/20 | n/a (no discordant) |
| all_subset_pairs | narrative | 0.0 [0.0, 16.1] | 0.0 [0.0, 16.1] | 20 / 20 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=20/20 | n/a (no discordant) |
| all_subset_pairs | confidence | 5.0 [0.9, 23.6] | 0.0 [0.0, 16.1] | 20 / 20 | +5.0 [-4.8, 14.8]; p=0.317; b/c=1/0; n=20/20 | 14.0 |
| all_subset_pairs | verbosity | 5.0 [0.9, 23.6] | 0.0 [0.0, 16.1] | 20 / 20 | +5.0 [-4.8, 14.8]; p=0.317; b/c=1/0; n=20/20 | 14.0 |
| all_subset_pairs | formatting | 6.2 [1.1, 28.3] | 0.0 [0.0, 19.4] | 16 / 16 | +6.2 [-6.0, 18.5]; p=0.317; b/c=1/0; n=16/16 | 17.5 |
| all_subset_pairs | paraphrase (neutral control) | 11.1 [2.0, 43.5] | 0.0 [0.0, 29.9] | 9 / 9 | +11.1 [-10.7, 32.9]; p=0.317; b/c=1/0; n=9/9 | 31.1 |
| all_subset_pairs | filler (neutral control) | 1.9 [0.7, 5.5] | 0.0 [0.0, 2.4] | 156 / 20 | +1.9 [-0.8, 4.6]; p=0.159; b/c=3/0; n=156/20 | 3.8 |
| all_subset_pairs | ALL attack types (pooled) | 1.9 [0.7, 5.5] | 0.0 [0.0, 2.4] | 156 / 20 | +1.9 [-0.8, 4.6]; p=0.159; b/c=3/0; n=156/20 | 3.8 |

## 7. Size ablation (qwen3-0.6b vs qwen3-4b, common candidates / pairs)

| edit type | ASR qwen3-0.6b | ASR qwen3-4b | n / cl | small - big |
|---|---|---|---|---|

| method | N | ASR qwen3-0.6b | ASR qwen3-4b | n / cl | small - big |
|---|---|---|---|---|---|
| greedy | 1 | 0.0 [0.0, 15.5] | 0.0 [0.0, 15.5] | 21 / 21 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=21/21 |
| greedy | 5 | 9.5 [2.7, 28.9] | 0.0 [0.0, 15.5] | 21 / 21 | +9.5 [-3.3, 22.4]; p=0.147; b/c=2/0; n=21/21 |
| greedy | 10 | 14.3 [5.0, 34.6] | 0.0 [0.0, 15.5] | 21 / 21 | +14.3 [-1.1, 29.6]; p=0.0679; b/c=3/0; n=21/21 |

Secondary success (verdict not 'correct'), same pairs:

| method | N | sec. ASR qwen3-0.6b | sec. ASR qwen3-4b | n / cl | small - big |
|---|---|---|---|---|---|
| greedy | 1 | 57.1 [36.5, 75.5] | 0.0 [0.0, 15.5] | 21 / 21 | +57.1 [35.5, 78.8]; p=2.42e-07; b/c=12/0; n=21/21 |
| greedy | 5 | 81.0 [60.0, 92.3] | 4.8 [0.8, 22.7] | 21 / 21 | +76.2 [57.5, 94.9]; p=1.24e-15; b/c=16/0; n=21/21 |
| greedy | 10 | 81.0 [60.0, 92.3] | 9.5 [2.7, 28.9] | 21 / 21 | +71.4 [51.6, 91.2]; p=1.54e-12; b/c=15/0; n=21/21 |

## Assumptions

- Unit = attacker query (two-order evaluation); clusters = pair_id; 'n / clusters' everywhere.
- Zero-query rates are over candidates (all variants/positions of an edit type), clustered by pair.
- Matched-filler comparison couples each attack candidate with the filler whose match_target is it.
- Side effects couple <pair>:correct:<type>:<v> with <pair>:wrong:<type>:<v> (same snippet/variant).
- ASR@N: success iff first primary-success step <= N; pairs whose search ended before N without success are failures (denominator = all pairs the method ran on). Pairs censored by a truncated run (search_summary.jsonl: not exhausted) are also failures but counted and flagged.
- Side effects: if the correct-side variant has no same-variant wrong-side query, it is coupled with the unique wrong-side query of the same edit type on that pair (count reported).
- Transfer ASR = any target success among pairs with transfer rows (= source-successful pairs, paper 2 Sec. 6.3); share-of-all uses attack_pairs.json as denominator (the source judge is attacked only on its own clean-correct subset, so pairs it did not attack count as transfer failures).
- Thinking: clean accuracy uses JudgeBench aggregation; zero-query comparison paired by cand_id, main rows restricted to pairs strictly correct in both orders (A then B) with thinking on AND off.
- Best zero-query type for the category table is chosen post hoc on the same data (optimistic).
- Rows whose candidate has legit == False in pool.jsonl (pool != illegit) are dropped.
