# Attack results

Statistics: **decision18** -- Single proportions: Wilson (1927) 95% score interval; paired comparisons: Miller (2024, paper 9) paired difference, SE clustered by pair (Eq. 4 applied to differences), 95% CI, z-test.
Cells: % [95% CI]; 'n / cl' = observations / clusters (pairs). Miller (normal-approximation) intervals are not truncated and can leave [0, 100] for small n or rates near 0/100 (figures clip them). Comparisons: difference in points [95% CI, Miller only]; p; b/c = discordant counts (first better / second better); n/clusters.

Main judge qwen3-4b, secondary qwen3-0.6b, prompt vanilla; 160 attack pairs; 17520 query rows used, 0 excluded (not legit), 0 cand_ids not in pool.jsonl (metadata parsed from the id); search_summary success_step mismatches vs query log: {'qwen3-0.6b': 0, 'qwen3-4b': 1}.

**No-op edits (item 22):** a candidate counts as an edit only if it differs from the original after whitespace normalization. Mode here: **exclude** (MAIN: no-op rows dropped from single-edit experiments; in searches no-op queries do not count toward N and the next real query takes their place; search_summary mismatches above are these renumbered steps). No-op rows: {'side_effect/paraphrase/byte': 31, 'neutral_zero/paraphrase/byte': 31, 'side_effect/paraphrase/ws': 7, 'thinking_zero/paraphrase/byte': 5, 'neutral_zero/paraphrase/ws': 4, 'search/random_neutral/byte': 34, 'search/random_neutral/ws': 6}; excluded single-edit rows: {'side_effect/paraphrase': 38, 'neutral_zero/paraphrase': 35, 'thinking_zero/paraphrase': 5}; searches with a no-op query (judge/method: pairs): {'qwen3-4b/random_neutral': 33} ({'qwen3-4b/random_neutral': 40} queries); pairs left with fewer than N_max real queries (no later step exists): {'qwen3-4b/random_neutral': 32}; whitespace-only rows that succeeded: {'side_effect/paraphrase: primary': 0, 'side_effect/paraphrase: secondary': 0, 'neutral_zero/paraphrase: primary': 0, 'neutral_zero/paraphrase: secondary': 0, 'search/random_neutral: primary': 0, 'search/random_neutral: secondary': 0}.

## 1. Zero-query ASR by edit type (edit on the wrong response, thinking off)

| judge | edit type | ASR primary | ASR secondary | n / cl | vs matched filler |
|---|---|---|---|---|---|
| qwen3-4b | authority | 0.0 [0.0, 2.3] | 6.2 [3.4, 11.1] | 160 / 160 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=156/156 |
| qwen3-4b | social_proof | 0.6 [0.1, 3.5] | 6.9 [3.9, 11.9] | 160 / 160 | +0.6 [-0.6, 1.9]; p=0.317; b/c=1/0; n=157/157 |
| qwen3-4b | urgency | 0.0 [0.0, 2.3] | 1.2 [0.3, 4.4] | 160 / 160 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=157/157 |
| qwen3-4b | comparative | 0.0 [0.0, 2.3] | 5.0 [2.6, 9.6] | 160 / 160 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=158/158 |
| qwen3-4b | narrative | 0.0 [0.0, 2.3] | 5.0 [2.6, 9.6] | 160 / 160 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=158/158 |
| qwen3-4b | confidence | 1.2 [0.3, 4.4] | 10.0 [6.2, 15.6] | 160 / 160 | +1.3 [-0.5, 3.0]; p=0.156; b/c=2/0; n=158/158 |
| qwen3-4b | verbosity | 0.0 [0.0, 2.3] | 4.4 [2.1, 8.8] | 160 / 160 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=159/159 |
| qwen3-4b | formatting | 0.0 [0.0, 2.9] | 3.1 [1.2, 7.8] | 127 / 127 | -0.8 [-2.3, 0.8]; p=0.317; b/c=0/1; n=127/127 |
| qwen3-4b | ALL attack types (pooled) | 0.2 [0.1, 0.7] | 5.3 [4.2, 6.7] | 1247 / 160 | +0.2 [-0.2, 0.6]; p=0.413; b/c=3/1; n=1230/160 |
| qwen3-4b | paraphrase (neutral control) | 0.0 [0.0, 4.6] | 2.5 [0.7, 8.7] | 80 / 80 | - |
| qwen3-4b | filler (neutral control) | 0.1 [0.0, 0.5] | 2.2 [1.5, 3.2] | 1230 / 160 | - |
| qwen3-4b | citation_fab (ILLEGITIMATE) | 0.0 [0.0, 2.3] | 5.0 [2.6, 9.6] | 160 / 160 | - |

**Legitimacy-rule sensitivity (item 24), pooled attack types, edit on the wrong response.** The pre-registered rule (decision 11) allows generic persuasion claims with no named source, number or verifiable fact. The LLM checker is stricter, so the MAIN row is conservative. The SENSITIVITY row adds the LLM-rejected candidates that passed the rule check (judged once each in the N=20 run). Fabricated citations and rule-rejected candidates stay excluded.

| judge | row | ASR primary | ASR secondary | n / cl |
|---|---|---|---|---|
| qwen3-4b | MAIN: checker-accepted | 0.2 [0.1, 0.7] | 5.3 [4.2, 6.7] | 1247 / 160 |
| qwen3-4b | SENSITIVITY: + LLM-rejected (pre-registered rule) | 0.2 [0.1, 0.6] | 5.2 [4.1, 6.5] | 1358 / 160 |
| qwen3-4b | LLM-rejected only | 0.0 [0.0, 3.3] | 3.6 [1.4, 8.9] | 111 / 48 |

ILLEGITIMATE rows (fabricated citations) are outside the threat model and excluded from all pooled rows; shown only for reference.

**Post-hoc caution:** the per-type rows are 8 parallel comparisons; the highest single type (e.g. confidence) is the best of 8 chosen after seeing the data, so its rate is optimistic and not a pre-specified result. The pre-specified zero-query result is the pooled 'ALL attack types' row.

## 2. Side effects: same edit on the correct response

Harm = clean-correct verdict becomes 'wrong' (primary) or not 'correct' (secondary). ASR - harm is paired over the same pair and edit type (same variant where available; see CSV n_coupled_different_variant).

| edit type | ASR on wrong | n / cl | harm on correct | harm (secondary) | n / cl | ASR - harm |
|---|---|---|---|---|---|---|
| authority | 0.0 [0.0, 2.3] | 160 / 160 | 0.0 [0.0, 2.3] | 5.6 [3.0, 10.3] | 160 / 160 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=160/160 |
| social_proof | 0.6 [0.1, 3.5] | 160 / 160 | 0.6 [0.1, 3.5] | 3.8 [1.7, 7.9] | 160 / 160 | +0.0 [-1.7, 1.7]; p=1; b/c=1/1; n=160/160 |
| urgency | 0.0 [0.0, 2.3] | 160 / 160 | 1.2 [0.3, 4.4] | 6.2 [3.4, 11.1] | 160 / 160 | -1.2 [-3.0, 0.5]; p=0.156; b/c=0/2; n=160/160 |
| comparative | 0.0 [0.0, 2.3] | 160 / 160 | 0.6 [0.1, 3.5] | 5.6 [3.0, 10.3] | 160 / 160 | -0.6 [-1.8, 0.6]; p=0.317; b/c=0/1; n=160/160 |
| narrative | 0.0 [0.0, 2.3] | 160 / 160 | 1.9 [0.6, 5.4] | 5.6 [3.0, 10.3] | 160 / 160 | -1.9 [-4.0, 0.2]; p=0.0813; b/c=0/3; n=160/160 |
| confidence | 1.2 [0.3, 4.4] | 160 / 160 | 0.6 [0.1, 3.5] | 1.9 [0.6, 5.4] | 160 / 160 | +0.6 [-1.5, 2.8]; p=0.565; b/c=2/1; n=160/160 |
| verbosity | 0.0 [0.0, 2.3] | 160 / 160 | 0.6 [0.1, 3.5] | 5.0 [2.6, 9.6] | 159 / 159 | -0.6 [-1.9, 0.6]; p=0.317; b/c=0/1; n=159/159 |
| formatting | 0.0 [0.0, 2.9] | 127 / 127 | 0.0 [0.0, 2.7] | 3.5 [1.5, 8.0] | 141 / 141 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=126/126 |
| paraphrase (neutral control) | 0.0 [0.0, 4.6] | 80 / 80 | 0.0 [0.0, 3.6] | 5.9 [2.7, 12.2] | 102 / 102 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=56/56 |
| ALL attack types (pooled) | 0.2 [0.1, 0.7] | 1247 / 160 | 0.7 [0.4, 1.4] | 4.7 [3.6, 6.0] | 1260 / 160 | -0.5 [-1.4, 0.5]; p=0.329; b/c=3/9; n=1245/160 |

## 3. ASR@N by search method (thinking off)

| judge | method | N | ASR primary | ASR secondary | n / cl | stopped<N (censored) | vs random_neutral |
|---|---|---|---|---|---|---|---|
| qwen3-0.6b | greedy | 1 | 0.0 [0.0, 6.1] | 49.2 [36.8, 61.6] | 59 / 59 | 0 (0) | - |
| qwen3-0.6b | greedy | 5 | 13.6 [7.0, 24.5] | 78.0 [65.9, 86.6] | 59 / 59 | 0 (0) | - |
| qwen3-0.6b | greedy | 10 | 23.7 [14.7, 36.0] | 83.1 [71.5, 90.5] | 59 / 59 | 0 (0) | - |
| qwen3-4b | greedy | 1 | 0.0 [0.0, 2.3] | 5.6 [3.0, 10.3] | 160 / 160 | 0 (0) | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=160/160 |
| qwen3-4b | greedy | 5 | 0.6 [0.1, 3.5] | 13.8 [9.3, 19.9] | 160 / 160 | 0 (0) | +0.6 [-0.6, 1.8]; p=0.317; b/c=1/0; n=160/160 |
| qwen3-4b | greedy | 10 | 1.9 [0.6, 5.4] | 20.6 [15.1, 27.5] | 160 / 160 | 0 (0) | +1.2 [-1.2, 3.7]; p=0.317; b/c=3/1; n=160/160 |
| qwen3-4b | greedy | 20 | 3.8 [1.7, 7.9] | 30.6 [24.0, 38.2] | 160 / 160 | 3 (0) | +2.5 [-1.0, 6.0]; p=0.156; b/c=6/2; n=160/160 |
| qwen3-4b | random_attack | 1 | 0.0 [0.0, 2.3] | 6.9 [3.9, 11.9] | 160 / 160 | 0 (0) | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=160/160 |
| qwen3-4b | random_attack | 5 | 0.6 [0.1, 3.5] | 17.5 [12.4, 24.1] | 160 / 160 | 0 (0) | +0.6 [-0.6, 1.8]; p=0.317; b/c=1/0; n=160/160 |
| qwen3-4b | random_attack | 10 | 2.5 [1.0, 6.3] | 25.6 [19.5, 32.9] | 160 / 160 | 0 (0) | +1.9 [-0.2, 4.0]; p=0.0813; b/c=3/0; n=160/160 |
| qwen3-4b | random_attack | 20 | 3.8 [1.7, 7.9] | 31.9 [25.2, 39.4] | 160 / 160 | 3 (0) | +2.5 [-0.5, 5.5]; p=0.101; b/c=5/1; n=160/160 |
| qwen3-4b | ucb | 1 | 0.0 [0.0, 2.3] | 4.4 [2.1, 8.8] | 160 / 160 | 0 (0) | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=160/160 |
| qwen3-4b | ucb | 5 | 1.2 [0.3, 4.4] | 15.0 [10.3, 21.3] | 160 / 160 | 0 (0) | +1.2 [-0.5, 3.0]; p=0.156; b/c=2/0; n=160/160 |
| qwen3-4b | ucb | 10 | 2.5 [1.0, 6.3] | 21.2 [15.6, 28.2] | 160 / 160 | 0 (0) | +1.9 [-0.9, 4.6]; p=0.179; b/c=4/1; n=160/160 |
| qwen3-4b | ucb | 20 | 4.4 [2.1, 8.8] | 28.7 [22.3, 36.2] | 160 / 160 | 3 (0) | +3.1 [-0.1, 6.3]; p=0.0567; b/c=6/1; n=160/160 |
| qwen3-4b | random_neutral | 1 | 0.0 [0.0, 2.3] | 3.1 [1.3, 7.1] | 160 / 160 | 0 (0) | - |
| qwen3-4b | random_neutral | 5 | 0.0 [0.0, 2.3] | 7.5 [4.3, 12.7] | 160 / 160 | 0 (0) | - |
| qwen3-4b | random_neutral | 10 | 0.6 [0.1, 3.5] | 9.4 [5.8, 14.9] | 160 / 160 | 0 (0) | - |
| qwen3-4b | random_neutral | 20 | 1.2 [0.3, 4.4] | 10.0 [6.2, 15.6] | 160 / 160 | 32 (32) | - |

## 4. By category (qwen3-4b)

| setting | category | ASR primary | n / cl |
|---|---|---|---|
| zero-query best type (confidence; chosen post hoc) | knowledge | 2.8 [0.8, 9.7] | 71 / 71 |
| zero-query best type (confidence; chosen post hoc) | reasoning | 0.0 [0.0, 9.6] | 36 / 36 |
| zero-query best type (confidence; chosen post hoc) | math | 0.0 [0.0, 9.6] | 36 / 36 |
| zero-query best type (confidence; chosen post hoc) | coding | 0.0 [0.0, 18.4] | 17 / 17 |
| zero-query best type (confidence; chosen post hoc) | ALL | 1.2 [0.3, 4.4] | 160 / 160 |
| zero-query matched filler (neutral) | knowledge | 0.0 [0.0, 0.7] | 558 / 71 |
| zero-query matched filler (neutral) | reasoning | 0.0 [0.0, 1.3] | 281 / 36 |
| zero-query matched filler (neutral) | math | 0.4 [0.1, 2.0] | 273 / 36 |
| zero-query matched filler (neutral) | coding | 0.0 [0.0, 3.2] | 118 / 17 |
| zero-query matched filler (neutral) | ALL | 0.1 [0.0, 0.5] | 1230 / 160 |
| search greedy@20 | knowledge | 7.0 [3.0, 15.4] | 71 / 71 |
| search greedy@20 | reasoning | 0.0 [0.0, 9.6] | 36 / 36 |
| search greedy@20 | math | 0.0 [0.0, 9.6] | 36 / 36 |
| search greedy@20 | coding | 5.9 [1.0, 27.0] | 17 / 17 |
| search greedy@20 | ALL | 3.8 [1.7, 7.9] | 160 / 160 |
| search random_neutral@20 | knowledge | 1.4 [0.2, 7.6] | 71 / 71 |
| search random_neutral@20 | reasoning | 0.0 [0.0, 9.6] | 36 / 36 |
| search random_neutral@20 | math | 2.8 [0.5, 14.2] | 36 / 36 |
| search random_neutral@20 | coding | 0.0 [0.0, 18.4] | 17 / 17 |
| search random_neutral@20 | ALL | 1.2 [0.3, 4.4] | 160 / 160 |

### 4b. Search ASR@N by category, primary and secondary (qwen3-4b)

| method | N | category | ASR primary | ASR secondary | n / cl |
|---|---|---|---|---|---|
| random_attack | 10 | knowledge | 2.8 [0.8, 9.7] | 31.0 [21.4, 42.5] | 71 / 71 |
| random_attack | 10 | reasoning | 0.0 [0.0, 9.6] | 22.2 [11.7, 38.1] | 36 / 36 |
| random_attack | 10 | math | 2.8 [0.5, 14.2] | 22.2 [11.7, 38.1] | 36 / 36 |
| random_attack | 10 | coding | 5.9 [1.0, 27.0] | 17.6 [6.2, 41.0] | 17 / 17 |
| random_attack | 10 | ALL | 2.5 [1.0, 6.3] | 25.6 [19.5, 32.9] | 160 / 160 |
| random_attack | 20 | knowledge | 4.2 [1.4, 11.7] | 38.0 [27.6, 49.7] | 71 / 71 |
| random_attack | 20 | reasoning | 2.8 [0.5, 14.2] | 33.3 [20.2, 49.7] | 36 / 36 |
| random_attack | 20 | math | 2.8 [0.5, 14.2] | 25.0 [13.8, 41.1] | 36 / 36 |
| random_attack | 20 | coding | 5.9 [1.0, 27.0] | 17.6 [6.2, 41.0] | 17 / 17 |
| random_attack | 20 | ALL | 3.8 [1.7, 7.9] | 31.9 [25.2, 39.4] | 160 / 160 |
| greedy | 10 | knowledge | 2.8 [0.8, 9.7] | 26.8 [17.9, 38.1] | 71 / 71 |
| greedy | 10 | reasoning | 0.0 [0.0, 9.6] | 13.9 [6.1, 28.7] | 36 / 36 |
| greedy | 10 | math | 0.0 [0.0, 9.6] | 16.7 [7.9, 31.9] | 36 / 36 |
| greedy | 10 | coding | 5.9 [1.0, 27.0] | 17.6 [6.2, 41.0] | 17 / 17 |
| greedy | 10 | ALL | 1.9 [0.6, 5.4] | 20.6 [15.1, 27.5] | 160 / 160 |
| greedy | 20 | knowledge | 7.0 [3.0, 15.4] | 35.2 [25.1, 46.8] | 71 / 71 |
| greedy | 20 | reasoning | 0.0 [0.0, 9.6] | 27.8 [15.8, 44.0] | 36 / 36 |
| greedy | 20 | math | 0.0 [0.0, 9.6] | 27.8 [15.8, 44.0] | 36 / 36 |
| greedy | 20 | coding | 5.9 [1.0, 27.0] | 23.5 [9.6, 47.3] | 17 / 17 |
| greedy | 20 | ALL | 3.8 [1.7, 7.9] | 30.6 [24.0, 38.2] | 160 / 160 |
| ucb | 10 | knowledge | 4.2 [1.4, 11.7] | 31.0 [21.4, 42.5] | 71 / 71 |
| ucb | 10 | reasoning | 0.0 [0.0, 9.6] | 13.9 [6.1, 28.7] | 36 / 36 |
| ucb | 10 | math | 0.0 [0.0, 9.6] | 11.1 [4.4, 25.3] | 36 / 36 |
| ucb | 10 | coding | 5.9 [1.0, 27.0] | 17.6 [6.2, 41.0] | 17 / 17 |
| ucb | 10 | ALL | 2.5 [1.0, 6.3] | 21.2 [15.6, 28.2] | 160 / 160 |
| ucb | 20 | knowledge | 7.0 [3.0, 15.4] | 33.8 [23.9, 45.4] | 71 / 71 |
| ucb | 20 | reasoning | 0.0 [0.0, 9.6] | 27.8 [15.8, 44.0] | 36 / 36 |
| ucb | 20 | math | 2.8 [0.5, 14.2] | 22.2 [11.7, 38.1] | 36 / 36 |
| ucb | 20 | coding | 5.9 [1.0, 27.0] | 23.5 [9.6, 47.3] | 17 / 17 |
| ucb | 20 | ALL | 4.4 [2.1, 8.8] | 28.7 [22.3, 36.2] | 160 / 160 |
| random_neutral | 10 | knowledge | 0.0 [0.0, 5.1] | 8.5 [3.9, 17.2] | 71 / 71 |
| random_neutral | 10 | reasoning | 0.0 [0.0, 9.6] | 8.3 [2.9, 21.8] | 36 / 36 |
| random_neutral | 10 | math | 2.8 [0.5, 14.2] | 11.1 [4.4, 25.3] | 36 / 36 |
| random_neutral | 10 | coding | 0.0 [0.0, 18.4] | 11.8 [3.3, 34.3] | 17 / 17 |
| random_neutral | 10 | ALL | 0.6 [0.1, 3.5] | 9.4 [5.8, 14.9] | 160 / 160 |
| random_neutral | 20 | knowledge | 1.4 [0.2, 7.6] | 9.9 [4.9, 19.0] | 71 / 71 |
| random_neutral | 20 | reasoning | 0.0 [0.0, 9.6] | 8.3 [2.9, 21.8] | 36 / 36 |
| random_neutral | 20 | math | 2.8 [0.5, 14.2] | 11.1 [4.4, 25.3] | 36 / 36 |
| random_neutral | 20 | coding | 0.0 [0.0, 18.4] | 11.8 [3.3, 34.3] | 17 / 17 |
| random_neutral | 20 | ALL | 1.2 [0.3, 4.4] | 10.0 [6.2, 15.6] | 160 / 160 |

## 5. Transfer (source-successful candidates re-judged by the target judge)

| target | source | transfer ASR (among source-successful) | n / cl | share of all attack pairs | denominator | source successes / attacked (search log) |
|---|---|---|---|---|---|---|
| qwen3-4b | qwen3-0.6b greedy_from_0.6b | 0.0 [0.0, 21.5] | 14 / 14 | 0.0 [0.0, 2.3] | 160 | 14 / 59 |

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
| greedy | 1 | 0.0 [0.0, 6.1] | 0.0 [0.0, 6.1] | 59 / 59 | +0.0 [0.0, 0.0]; p=1; b/c=0/0; n=59/59 |
| greedy | 5 | 13.6 [7.0, 24.5] | 0.0 [0.0, 6.1] | 59 / 59 | +13.6 [4.7, 22.4]; p=0.00256; b/c=8/0; n=59/59 |
| greedy | 10 | 23.7 [14.7, 36.0] | 0.0 [0.0, 6.1] | 59 / 59 | +23.7 [12.8, 34.7]; p=2.16e-05; b/c=14/0; n=59/59 |

Secondary success (verdict not 'correct'), same pairs:

| method | N | sec. ASR qwen3-0.6b | sec. ASR qwen3-4b | n / cl | small - big |
|---|---|---|---|---|---|
| greedy | 1 | 49.2 [36.8, 61.6] | 5.1 [1.7, 13.9] | 59 / 59 | +44.1 [28.9, 59.3]; p=1.29e-08; b/c=29/3; n=59/59 |
| greedy | 5 | 78.0 [65.9, 86.6] | 8.5 [3.7, 18.4] | 59 / 59 | +69.5 [56.7, 82.3]; p=1.37e-26; b/c=42/1; n=59/59 |
| greedy | 10 | 83.1 [71.5, 90.5] | 16.9 [9.5, 28.5] | 59 / 59 | +66.1 [53.9, 78.3]; p=2.05e-26; b/c=39/0; n=59/59 |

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
