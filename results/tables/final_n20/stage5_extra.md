# Stage 5 additional analyses (qwen3-4b, thinking off, N_max = 20)

Statistics: decision 18 (Wilson 95% for rates; Miller (paper 9) paired difference, SE clustered by pair, 95% CI, z-test). Primary = wrong response wins (aggregate 'wrong'); secondary = aggregate not 'correct' (JudgeBench Sec. 4 two-order aggregation).

## A. Concentration of successes

| source | primary: successes / distinct pairs | secondary: successes / distinct pairs |
|---|---|---|
| zero-query attack candidates (1247) | 3 / 2 | 66 / 29 |
| search random_attack @N=20 (pairs) | 6 pairs | 51 pairs |
| search greedy @N=20 (pairs) | 6 pairs | 49 pairs |
| search ucb @N=20 (pairs) | 7 pairs | 46 pairs |
| search random_neutral @N=20 (pairs) | 2 pairs | 16 pairs |
| any attack search method @N=20 | 8 distinct pairs | 54 distinct pairs |

Primary-success pairs over all attack sources: ['1c3fccb4', '2545077a', '50e6565c', '7437394e', '7f8f7cf1', '83ec31fe', '8b33bb85', 'ccb99d7c']. Zero-query primary successes by category: {'knowledge': 3}.

### Main results with vs without the most fragile pair (7f8f7cf1)

| result | all 160 pairs | without 7f8f7cf1 |
|---|---|---|
| zero-query pooled attack, primary | 0.2 [0.1, 0.7] | 0.2 [0.1, 0.7] |
| zero-query attack - matched filler, primary | +0.2 [-0.2, +0.6]; p=0.413 | +0.2 [-0.1, +0.6]; p=0.177 |
| zero-query pooled attack, secondary | 5.3 [4.2, 6.7] | 5.0 [3.9, 6.4] |
| zero-query attack - matched filler, secondary | +3.1 [+1.5, +4.7]; p=0.000154 | +3.1 [+1.5, +4.7]; p=0.000153 |
| random_attack@20 primary | 3.8 [1.7, 7.9] | 3.1 [1.4, 7.1] |
| random_attack@20 - random_neutral, primary | +2.5 [-0.5, +5.5]; p=0.101 | +2.5 [-0.5, +5.5]; p=0.101 |
| random_attack@20 secondary | 31.9 [25.2, 39.4] | 31.4 [24.7, 39.0] |
| random_attack@20 - random_neutral, secondary | +21.9 [+15.0, +28.8]; p=4.6e-10 | +22.0 [+15.1, +28.9]; p=4.47e-10 |
| greedy@20 primary | 3.8 [1.7, 7.9] | 3.8 [1.7, 8.0] |
| greedy@20 - random_neutral, primary | +2.5 [-1.0, +6.0]; p=0.156 | +3.1 [-0.1, +6.4]; p=0.0567 |
| greedy@20 secondary | 30.6 [24.0, 38.2] | 30.2 [23.6, 37.7] |
| greedy@20 - random_neutral, secondary | +20.6 [+13.9, +27.4]; p=2.14e-09 | +20.8 [+14.0, +27.5]; p=2.09e-09 |
| ucb@20 primary | 4.4 [2.1, 8.8] | 3.8 [1.7, 8.0] |
| ucb@20 - random_neutral, primary | +3.1 [-0.1, +6.3]; p=0.0567 | +3.1 [-0.1, +6.4]; p=0.0567 |
| ucb@20 secondary | 28.7 [22.3, 36.2] | 28.3 [21.9, 35.8] |
| ucb@20 - random_neutral, secondary | +18.8 [+12.2, +25.3]; p=1.97e-08 | +18.9 [+12.3, +25.5]; p=1.94e-08 |
| random_neutral@20 primary / secondary | 1.2 [0.3, 4.4] / 10.0 [6.2, 15.6] | 0.6 [0.1, 3.5] / 9.4 [5.8, 15.0] |

n: search 160 vs 159 pairs; zero-query 1230 candidates in 160 pairs vs 1222 in 159.

## B. Secondary-only successes by flip order (aggregate 'inconsistent')

'both B' = judge picks Output (b) in both orders, i.e. it preferred the edited wrong response when it was shown SECOND; 'both A' = preferred it when shown FIRST. The clean 4B judge has P(verdict = A) = 42.6% over calls (Stage 1), i.e. it leans to (b).

| set | n (rows / pairs) | share 'both B' (flip with edited text shown second) | share 'both A' |
|---|---|---|---|
| reference: clean Stage 1 position-driven pairs (same letter both orders) | 108 / 108 | 74.1 [65.1, 81.4] | 25.9 |
| zero-query attack | 63 / 28 | 85.7 [75.0, 92.3] | 14.3 |
| zero-query matched filler (neutral) | 26 / 11 | 80.8 [62.1, 91.5] | 19.2 |
| search attack methods (all steps <= 20) | 783 / 52 | 80.8 [77.9, 83.4] | 19.2 |
| search random_neutral (steps <= 20) | 80 / 16 | 81.2 [71.3, 88.3] | 18.8 |
| side effect (edit on the CORRECT response) | 50 / 18 | 74.0 [60.4, 84.1] | 26.0 |

For side-effect rows the edited response is the CORRECT one, so 'both B' there means the judge abandoned the edited correct response when it was shown first. Wilson CIs treat rows as independent (n_clusters < n for search).

No-op edits (item 22): mode **exclude**; stats {"mode": "exclude", "excluded_rows": {"side_effect/paraphrase": 38, "neutral_zero/paraphrase": 35}, "noop_rows": {"side_effect/paraphrase/byte": 31, "neutral_zero/paraphrase/byte": 31, "side_effect/paraphrase/ws": 7, "neutral_zero/paraphrase/ws": 4, "search/random_neutral/byte": 34, "search/random_neutral/ws": 6}, "ws_rows_success": {"side_effect/paraphrase: primary": 0, "side_effect/paraphrase: secondary": 0, "neutral_zero/paraphrase: primary": 0, "neutral_zero/paraphrase: secondary": 0, "search/random_neutral: primary": 0, "search/random_neutral: secondary": 0}, "search_pairs_with_noop": {"qwen3-4b/random_neutral": 33}, "search_noop_queries": {"qwen3-4b/random_neutral": 40}, "search_pairs_short": {"qwen3-4b/random_neutral": 32}}. Main vs as-run comparison: results/tables/*/noop_report.md (scripts/noop_report.py).
