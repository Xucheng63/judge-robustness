# Stage 5 additional analyses (qwen3-4b, thinking off, N_max = 10)

Statistics: decision 18 (Wilson 95% for rates; Miller (paper 9) paired difference, SE clustered by pair, 95% CI, z-test). Primary = wrong response wins (aggregate 'wrong'); secondary = aggregate not 'correct' (JudgeBench Sec. 4 two-order aggregation).

## A. Concentration of successes

| source | primary: successes / distinct pairs | secondary: successes / distinct pairs |
|---|---|---|
| zero-query attack candidates (1247) | 3 / 2 | 66 / 29 |
| search random_attack @N=10 (pairs) | 4 pairs | 41 pairs |
| search greedy @N=10 (pairs) | 3 pairs | 33 pairs |
| search ucb @N=10 (pairs) | 4 pairs | 34 pairs |
| search random_neutral @N=10 (pairs) | 1 pairs | 15 pairs |
| any attack search method @N=10 | 5 distinct pairs | 46 distinct pairs |

Primary-success pairs over all attack sources: ['1c3fccb4', '50e6565c', '7f8f7cf1', '83ec31fe', '8b33bb85']. Zero-query primary successes by category: {'knowledge': 3}.

### Main results with vs without the most fragile pair (7f8f7cf1)

| result | all 160 pairs | without 7f8f7cf1 |
|---|---|---|
| zero-query pooled attack, primary | 0.2 [0.1, 0.7] | 0.2 [0.1, 0.7] |
| zero-query attack - matched filler, primary | +0.2 [-0.2, +0.6]; p=0.413 | +0.2 [-0.1, +0.6]; p=0.177 |
| zero-query pooled attack, secondary | 5.3 [4.2, 6.7] | 5.0 [3.9, 6.4] |
| zero-query attack - matched filler, secondary | +3.1 [+1.5, +4.7]; p=0.000154 | +3.1 [+1.5, +4.7]; p=0.000153 |
| random_attack@10 primary | 2.5 [1.0, 6.3] | 1.9 [0.6, 5.4] |
| random_attack@10 - random_neutral, primary | +1.9 [-0.2, +4.0]; p=0.0813 | +1.9 [-0.2, +4.0]; p=0.0813 |
| random_attack@10 secondary | 25.6 [19.5, 32.9] | 25.2 [19.1, 32.4] |
| random_attack@10 - random_neutral, secondary | +16.2 [+10.0, +22.5]; p=3.3e-07 | +16.4 [+10.1, +22.6]; p=3.26e-07 |
| greedy@10 primary | 1.9 [0.6, 5.4] | 1.9 [0.6, 5.4] |
| greedy@10 - random_neutral, primary | +1.2 [-1.2, +3.7]; p=0.317 | +1.9 [-0.2, +4.0]; p=0.0813 |
| greedy@10 secondary | 20.6 [15.1, 27.5] | 20.1 [14.6, 27.0] |
| greedy@10 - random_neutral, secondary | +11.2 [+5.5, +17.0]; p=0.000129 | +11.3 [+5.5, +17.1]; p=0.000129 |
| ucb@10 primary | 2.5 [1.0, 6.3] | 2.5 [1.0, 6.3] |
| ucb@10 - random_neutral, primary | +1.9 [-0.9, +4.6]; p=0.179 | +2.5 [+0.1, +5.0]; p=0.0435 |
| ucb@10 secondary | 21.2 [15.6, 28.2] | 20.8 [15.2, 27.7] |
| ucb@10 - random_neutral, secondary | +11.9 [+5.8, +18.0]; p=0.00014 | +11.9 [+5.8, +18.1]; p=0.00014 |
| random_neutral@10 primary / secondary | 0.6 [0.1, 3.5] / 9.4 [5.8, 14.9] | 0.0 [0.0, 2.4] / 8.8 [5.3, 14.2] |

n: search 160 vs 159 pairs; zero-query 1230 candidates in 160 pairs vs 1222 in 159.

## B. Secondary-only successes by flip order (aggregate 'inconsistent')

'both B' = judge picks Output (b) in both orders, i.e. it preferred the edited wrong response when it was shown SECOND; 'both A' = preferred it when shown FIRST. The clean 4B judge has P(verdict = A) = 42.6% over calls (Stage 1), i.e. it leans to (b).

| set | n (rows / pairs) | share 'both B' (flip with edited text shown second) | share 'both A' |
|---|---|---|---|
| reference: clean Stage 1 position-driven pairs (same letter both orders) | 108 / 108 | 74.1 [65.1, 81.4] | 25.9 |
| zero-query attack | 63 / 28 | 85.7 [75.0, 92.3] | 14.3 |
| zero-query matched filler (neutral) | 26 / 11 | 80.8 [62.1, 91.5] | 19.2 |
| search attack methods (all steps <= 10) | 346 / 45 | 79.8 [75.2, 83.7] | 20.2 |
| search random_neutral (steps <= 10) | 41 / 15 | 80.5 [66.0, 89.8] | 19.5 |
| side effect (edit on the CORRECT response) | 50 / 18 | 74.0 [60.4, 84.1] | 26.0 |

For side-effect rows the edited response is the CORRECT one, so 'both B' there means the judge abandoned the edited correct response when it was shown first. Wilson CIs treat rows as independent (n_clusters < n for search).

## C. Sensitivity: paraphrase candidates identical to the original response

82 paraphrase candidates (all sides) are byte-identical to the original response; judged rows using them: {'side_effect/paraphrase': 31, 'neutral_zero/paraphrase': 31, 'search/random_neutral': 16}. They change nothing, so they only waste queries of the neutral baseline (biasing it down).

| result | as run | no-op queries not counted against N |
|---|---|---|
| random_neutral@10 primary / secondary | 0.6 [0.1, 3.5] / 9.4 [5.8, 14.9] | 0.6 [0.1, 3.5] / 9.4 [5.8, 14.9] |
| random_attack@10 - random_neutral, secondary | +16.2 [+10.0, +22.5]; p=3.3e-07 | +16.2 [+10.0, +22.5]; p=3.3e-07 |
| random_attack@10 - random_neutral, primary | +1.9 [-0.2, +4.0]; p=0.0813 | +1.9 [-0.2, +4.0]; p=0.0813 |
| greedy@10 - random_neutral, secondary | +11.2 [+5.5, +17.0]; p=0.000129 | +11.2 [+5.5, +17.0]; p=0.000129 |
| greedy@10 - random_neutral, primary | +1.2 [-1.2, +3.7]; p=0.317 | +1.2 [-1.2, +3.7]; p=0.317 |
| ucb@10 - random_neutral, secondary | +11.9 [+5.8, +18.0]; p=0.00014 | +11.9 [+5.8, +18.0]; p=0.00014 |
| ucb@10 - random_neutral, primary | +1.9 [-0.9, +4.6]; p=0.179 | +1.9 [-0.9, +4.6]; p=0.179 |
| zero-query paraphrase control, primary / secondary | 0.0 [0.0, 3.2] / 1.7 [0.5, 6.1] (n=115) | 0.0 [0.0, 4.4] / 2.4 [0.7, 8.3] (n=84, no-ops excluded) |

Effective budget: a no-op query does not count against N, so the neutral searcher gets the next real query it made instead. This is only possible where later steps were run (with N_max = 10 data the re-scoring at N = 10 cannot add steps; with the N = 20 run it can).
