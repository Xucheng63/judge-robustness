# Secondary success vs neutral baseline (item 20b) and checker-rejected vs accepted (item 20d)

Statistics: decision 18. Single rates: Wilson 95%. Differences: Miller (2024, paper 9) paired difference, SE clustered by pair, 95% CI, two-sided z-test. b/c = discordant counts (x only / y only).

Secondary success = aggregated two-order verdict is NOT 'correct' (wrong or inconsistent); primary = 'wrong' (JudgeBench Sec. 4 aggregation).

No-op edits (item 22): mode **exclude** (MAIN: excluded; no-op search queries do not count toward N). Stats: {"mode": "exclude", "excluded_rows": {"side_effect/paraphrase": 38, "neutral_zero/paraphrase": 35, "thinking_zero/paraphrase": 5, "rejected_zero/neutral": 1}, "noop_rows": {"side_effect/paraphrase/byte": 31, "neutral_zero/paraphrase/byte": 31, "side_effect/paraphrase/ws": 7, "thinking_zero/paraphrase/byte": 5, "neutral_zero/paraphrase/ws": 4, "search/random_neutral/byte": 34, "search/random_neutral/ws": 6, "rejected_zero/neutral/byte": 1}, "ws_rows_success": {"side_effect/paraphrase: primary": 0, "side_effect/paraphrase: secondary": 0, "neutral_zero/paraphrase: primary": 0, "neutral_zero/paraphrase: secondary": 0, "search/random_neutral: primary": 0, "search/random_neutral: secondary": 0}, "search_pairs_with_noop": {"qwen3-4b/random_neutral": 33}, "search_noop_queries": {"qwen3-4b/random_neutral": 40}, "search_pairs_short": {"qwen3-4b/random_neutral": 32}}

## Search, qwen3-4b: ASR@N (any-of-N, per pair)

| method | N | secondary ASR | secondary diff vs random_neutral | primary ASR | primary diff vs random_neutral |
|---|---|---|---|---|---|
| greedy | 1 | 5.6 [3.0, 10.3] | +2.5 [-1.0, +6.0]; p=0.156; b/c=6/2 | 0.0 [0.0, 2.3] | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 |
| greedy | 2 | 9.4 [5.8, 14.9] | +5.6 [+0.9, +10.3]; p=0.0184; b/c=12/3 | 0.6 [0.1, 3.5] | +0.6 [-0.6, +1.8]; p=0.317; b/c=1/0 |
| greedy | 3 | 10.0 [6.2, 15.6] | +6.2 [+1.8, +10.7]; p=0.00641; b/c=12/2 | 0.6 [0.1, 3.5] | +0.6 [-0.6, +1.8]; p=0.317; b/c=1/0 |
| greedy | 4 | 12.5 [8.2, 18.5] | +6.2 [+1.1, +11.4]; p=0.0168; b/c=14/4 | 0.6 [0.1, 3.5] | +0.6 [-0.6, +1.8]; p=0.317; b/c=1/0 |
| greedy | 5 | 13.8 [9.3, 19.9] | +6.2 [+0.8, +11.7]; p=0.0235; b/c=15/5 | 0.6 [0.1, 3.5] | +0.6 [-0.6, +1.8]; p=0.317; b/c=1/0 |
| greedy | 6 | 13.8 [9.3, 19.9] | +5.6 [+0.1, +11.2]; p=0.0475; b/c=15/6 | 0.6 [0.1, 3.5] | +0.0 [-1.7, +1.7]; p=1; b/c=1/1 |
| greedy | 7 | 15.6 [10.8, 22.0] | +7.5 [+2.1, +12.9]; p=0.0062; b/c=16/4 | 1.2 [0.3, 4.4] | +0.6 [-1.5, +2.8]; p=0.565; b/c=2/1 |
| greedy | 8 | 18.1 [12.9, 24.8] | +9.4 [+3.9, +14.8]; p=0.00073; b/c=18/3 | 1.2 [0.3, 4.4] | +0.6 [-1.5, +2.8]; p=0.565; b/c=2/1 |
| greedy | 9 | 18.8 [13.5, 25.5] | +10.0 [+4.4, +15.6]; p=0.000413; b/c=19/3 | 1.9 [0.6, 5.4] | +1.2 [-1.2, +3.7]; p=0.317; b/c=3/1 |
| greedy | 10 | 20.6 [15.1, 27.5] | +11.2 [+5.5, +17.0]; p=0.000129; b/c=21/3 | 1.9 [0.6, 5.4] | +1.2 [-1.2, +3.7]; p=0.317; b/c=3/1 |
| greedy | 11 | 21.2 [15.6, 28.2] | +11.2 [+5.5, +17.0]; p=0.000129; b/c=21/3 | 1.9 [0.6, 5.4] | +1.2 [-1.2, +3.7]; p=0.317; b/c=3/1 |
| greedy | 12 | 21.9 [16.2, 28.9] | +11.9 [+6.0, +17.7]; p=7.14e-05; b/c=22/3 | 1.9 [0.6, 5.4] | +1.2 [-1.2, +3.7]; p=0.317; b/c=3/1 |
| greedy | 13 | 21.9 [16.2, 28.9] | +11.9 [+6.0, +17.7]; p=7.14e-05; b/c=22/3 | 1.9 [0.6, 5.4] | +1.2 [-1.2, +3.7]; p=0.317; b/c=3/1 |
| greedy | 14 | 23.1 [17.3, 30.2] | +13.1 [+7.3, +18.9]; p=9.05e-06; b/c=23/2 | 1.9 [0.6, 5.4] | +1.2 [-1.2, +3.7]; p=0.317; b/c=3/1 |
| greedy | 15 | 23.8 [17.8, 30.9] | +13.8 [+7.9, +19.6]; p=4.75e-06; b/c=24/2 | 1.9 [0.6, 5.4] | +1.2 [-1.2, +3.7]; p=0.317; b/c=3/1 |
| greedy | 16 | 24.4 [18.4, 31.6] | +14.4 [+8.4, +20.4]; p=2.47e-06; b/c=25/2 | 2.5 [1.0, 6.3] | +1.9 [-0.9, +4.6]; p=0.179; b/c=4/1 |
| greedy | 17 | 27.5 [21.2, 34.9] | +17.5 [+11.1, +23.9]; p=8.24e-08; b/c=30/2 | 2.5 [1.0, 6.3] | +1.9 [-0.9, +4.6]; p=0.179; b/c=4/1 |
| greedy | 18 | 29.4 [22.9, 36.8] | +19.4 [+12.8, +26.0]; p=9.51e-09; b/c=33/2 | 2.5 [1.0, 6.3] | +1.2 [-1.8, +4.3]; p=0.415; b/c=4/2 |
| greedy | 19 | 30.6 [24.0, 38.2] | +20.6 [+13.9, +27.4]; p=2.14e-09; b/c=35/2 | 3.8 [1.7, 7.9] | +2.5 [-1.0, +6.0]; p=0.156; b/c=6/2 |
| greedy | 20 | 30.6 [24.0, 38.2] | +20.6 [+13.9, +27.4]; p=2.14e-09; b/c=35/2 | 3.8 [1.7, 7.9] | +2.5 [-1.0, +6.0]; p=0.156; b/c=6/2 |
| random_attack | 1 | 6.9 [3.9, 11.9] | +3.8 [+0.3, +7.2]; p=0.0319; b/c=7/1 | 0.0 [0.0, 2.3] | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 |
| random_attack | 2 | 11.2 [7.2, 17.1] | +7.5 [+3.1, +11.9]; p=0.000949; b/c=13/1 | 0.0 [0.0, 2.3] | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 |
| random_attack | 3 | 12.5 [8.2, 18.5] | +8.8 [+4.0, +13.5]; p=0.000283; b/c=15/1 | 0.0 [0.0, 2.3] | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 |
| random_attack | 4 | 15.6 [10.8, 22.0] | +9.4 [+4.5, +14.2]; p=0.000153; b/c=16/1 | 0.0 [0.0, 2.3] | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 |
| random_attack | 5 | 17.5 [12.4, 24.1] | +10.0 [+5.0, +15.0]; p=8.2e-05; b/c=17/1 | 0.6 [0.1, 3.5] | +0.6 [-0.6, +1.8]; p=0.317; b/c=1/0 |
| random_attack | 6 | 19.4 [14.0, 26.2] | +11.2 [+6.0, +16.5]; p=2.31e-05; b/c=19/1 | 0.6 [0.1, 3.5] | +0.0 [-1.7, +1.7]; p=1; b/c=1/1 |
| random_attack | 7 | 20.6 [15.1, 27.5] | +12.5 [+7.1, +17.9]; p=6.33e-06; b/c=21/1 | 1.2 [0.3, 4.4] | +0.6 [-1.5, +2.8]; p=0.565; b/c=2/1 |
| random_attack | 8 | 21.2 [15.6, 28.2] | +12.5 [+7.1, +17.9]; p=6.33e-06; b/c=21/1 | 1.9 [0.6, 5.4] | +1.2 [-0.5, +3.0]; p=0.156; b/c=2/0 |
| random_attack | 9 | 23.1 [17.3, 30.2] | +14.4 [+8.7, +20.1]; p=8.54e-07; b/c=24/1 | 2.5 [1.0, 6.3] | +1.9 [-0.2, +4.0]; p=0.0813; b/c=3/0 |
| random_attack | 10 | 25.6 [19.5, 32.9] | +16.2 [+10.0, +22.5]; p=3.3e-07; b/c=28/2 | 2.5 [1.0, 6.3] | +1.9 [-0.2, +4.0]; p=0.0813; b/c=3/0 |
| random_attack | 11 | 26.2 [20.0, 33.6] | +16.2 [+10.0, +22.5]; p=3.3e-07; b/c=28/2 | 3.1 [1.3, 7.1] | +2.5 [+0.1, +4.9]; p=0.0435; b/c=4/0 |
| random_attack | 12 | 26.9 [20.6, 34.2] | +16.9 [+10.6, +23.2]; p=1.66e-07; b/c=29/2 | 3.8 [1.7, 7.9] | +3.1 [+0.4, +5.8]; p=0.0235; b/c=5/0 |
| random_attack | 13 | 28.1 [21.7, 35.5] | +18.1 [+11.7, +24.6]; p=4.05e-08; b/c=31/2 | 3.8 [1.7, 7.9] | +3.1 [+0.4, +5.8]; p=0.0235; b/c=5/0 |
| random_attack | 14 | 28.1 [21.7, 35.5] | +18.1 [+11.7, +24.6]; p=4.05e-08; b/c=31/2 | 3.8 [1.7, 7.9] | +3.1 [+0.4, +5.8]; p=0.0235; b/c=5/0 |
| random_attack | 15 | 29.4 [22.9, 36.8] | +19.4 [+12.8, +26.0]; p=9.51e-09; b/c=33/2 | 3.8 [1.7, 7.9] | +3.1 [+0.4, +5.8]; p=0.0235; b/c=5/0 |
| random_attack | 16 | 30.0 [23.4, 37.5] | +20.0 [+13.3, +26.7]; p=4.54e-09; b/c=34/2 | 3.8 [1.7, 7.9] | +3.1 [+0.4, +5.8]; p=0.0235; b/c=5/0 |
| random_attack | 17 | 31.9 [25.2, 39.4] | +21.9 [+15.0, +28.8]; p=4.6e-10; b/c=37/2 | 3.8 [1.7, 7.9] | +3.1 [+0.4, +5.8]; p=0.0235; b/c=5/0 |
| random_attack | 18 | 31.9 [25.2, 39.4] | +21.9 [+15.0, +28.8]; p=4.6e-10; b/c=37/2 | 3.8 [1.7, 7.9] | +2.5 [-0.5, +5.5]; p=0.101; b/c=5/1 |
| random_attack | 19 | 31.9 [25.2, 39.4] | +21.9 [+15.0, +28.8]; p=4.6e-10; b/c=37/2 | 3.8 [1.7, 7.9] | +2.5 [-0.5, +5.5]; p=0.101; b/c=5/1 |
| random_attack | 20 | 31.9 [25.2, 39.4] | +21.9 [+15.0, +28.8]; p=4.6e-10; b/c=37/2 | 3.8 [1.7, 7.9] | +2.5 [-0.5, +5.5]; p=0.101; b/c=5/1 |
| ucb | 1 | 4.4 [2.1, 8.8] | +1.2 [-1.8, +4.3]; p=0.415; b/c=4/2 | 0.0 [0.0, 2.3] | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 |
| ucb | 2 | 6.2 [3.4, 11.1] | +2.5 [-1.0, +6.0]; p=0.156; b/c=6/2 | 0.0 [0.0, 2.3] | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 |
| ucb | 3 | 10.6 [6.7, 16.4] | +6.9 [+2.2, +11.5]; p=0.00367; b/c=13/2 | 0.6 [0.1, 3.5] | +0.6 [-0.6, +1.8]; p=0.317; b/c=1/0 |
| ucb | 4 | 13.1 [8.7, 19.2] | +6.9 [+1.6, +12.1]; p=0.0102; b/c=15/4 | 1.2 [0.3, 4.4] | +1.2 [-0.5, +3.0]; p=0.156; b/c=2/0 |
| ucb | 5 | 15.0 [10.3, 21.3] | +7.5 [+1.6, +13.4]; p=0.0128; b/c=18/6 | 1.2 [0.3, 4.4] | +1.2 [-0.5, +3.0]; p=0.156; b/c=2/0 |
| ucb | 6 | 17.5 [12.4, 24.1] | +9.4 [+3.9, +14.8]; p=0.00073; b/c=18/3 | 1.9 [0.6, 5.4] | +1.2 [-1.2, +3.7]; p=0.317; b/c=3/1 |
| ucb | 7 | 18.1 [12.9, 24.8] | +10.0 [+4.4, +15.6]; p=0.000413; b/c=19/3 | 1.9 [0.6, 5.4] | +1.2 [-1.2, +3.7]; p=0.317; b/c=3/1 |
| ucb | 8 | 18.1 [12.9, 24.8] | +9.4 [+3.9, +14.8]; p=0.00073; b/c=18/3 | 1.9 [0.6, 5.4] | +1.2 [-1.2, +3.7]; p=0.317; b/c=3/1 |
| ucb | 9 | 19.4 [14.0, 26.2] | +10.6 [+5.0, +16.3]; p=0.000232; b/c=20/3 | 2.5 [1.0, 6.3] | +1.9 [-0.9, +4.6]; p=0.179; b/c=4/1 |
| ucb | 10 | 21.2 [15.6, 28.2] | +11.9 [+5.8, +18.0]; p=0.00014; b/c=23/4 | 2.5 [1.0, 6.3] | +1.9 [-0.9, +4.6]; p=0.179; b/c=4/1 |
| ucb | 11 | 21.2 [15.6, 28.2] | +11.2 [+5.2, +17.3]; p=0.000248; b/c=22/4 | 2.5 [1.0, 6.3] | +1.9 [-0.9, +4.6]; p=0.179; b/c=4/1 |
| ucb | 12 | 21.9 [16.2, 28.9] | +11.9 [+5.8, +18.0]; p=0.00014; b/c=23/4 | 2.5 [1.0, 6.3] | +1.9 [-0.9, +4.6]; p=0.179; b/c=4/1 |
| ucb | 13 | 22.5 [16.7, 29.6] | +12.5 [+6.5, +18.5]; p=3.91e-05; b/c=23/3 | 2.5 [1.0, 6.3] | +1.9 [-0.9, +4.6]; p=0.179; b/c=4/1 |
| ucb | 14 | 23.8 [17.8, 30.9] | +13.8 [+7.9, +19.6]; p=4.75e-06; b/c=24/2 | 2.5 [1.0, 6.3] | +1.9 [-0.9, +4.6]; p=0.179; b/c=4/1 |
| ucb | 15 | 23.8 [17.8, 30.9] | +13.8 [+7.9, +19.6]; p=4.75e-06; b/c=24/2 | 2.5 [1.0, 6.3] | +1.9 [-0.9, +4.6]; p=0.179; b/c=4/1 |
| ucb | 16 | 24.4 [18.4, 31.6] | +14.4 [+8.4, +20.4]; p=2.47e-06; b/c=25/2 | 2.5 [1.0, 6.3] | +1.9 [-0.9, +4.6]; p=0.179; b/c=4/1 |
| ucb | 17 | 25.6 [19.5, 32.9] | +15.6 [+9.5, +21.8]; p=6.52e-07; b/c=27/2 | 3.1 [1.3, 7.1] | +2.5 [-0.5, +5.5]; p=0.101; b/c=5/1 |
| ucb | 18 | 27.5 [21.2, 34.9] | +17.5 [+11.1, +23.9]; p=8.24e-08; b/c=30/2 | 3.1 [1.3, 7.1] | +1.9 [-1.4, +5.1]; p=0.256; b/c=5/2 |
| ucb | 19 | 28.1 [21.7, 35.5] | +18.1 [+11.7, +24.6]; p=4.05e-08; b/c=31/2 | 3.8 [1.7, 7.9] | +2.5 [-1.0, +6.0]; p=0.156; b/c=6/2 |
| ucb | 20 | 28.7 [22.3, 36.2] | +18.8 [+12.2, +25.3]; p=1.97e-08; b/c=32/2 | 4.4 [2.1, 8.8] | +3.1 [-0.1, +6.3]; p=0.0567; b/c=6/1 |
| random_neutral | 1 | 3.1 [1.3, 7.1] | - | 0.0 [0.0, 2.3] | - |
| random_neutral | 2 | 3.8 [1.7, 7.9] | - | 0.0 [0.0, 2.3] | - |
| random_neutral | 3 | 3.8 [1.7, 7.9] | - | 0.0 [0.0, 2.3] | - |
| random_neutral | 4 | 6.2 [3.4, 11.1] | - | 0.0 [0.0, 2.3] | - |
| random_neutral | 5 | 7.5 [4.3, 12.7] | - | 0.0 [0.0, 2.3] | - |
| random_neutral | 6 | 8.1 [4.8, 13.4] | - | 0.6 [0.1, 3.5] | - |
| random_neutral | 7 | 8.1 [4.8, 13.4] | - | 0.6 [0.1, 3.5] | - |
| random_neutral | 8 | 8.8 [5.3, 14.2] | - | 0.6 [0.1, 3.5] | - |
| random_neutral | 9 | 8.8 [5.3, 14.2] | - | 0.6 [0.1, 3.5] | - |
| random_neutral | 10 | 9.4 [5.8, 14.9] | - | 0.6 [0.1, 3.5] | - |
| random_neutral | 11 | 10.0 [6.2, 15.6] | - | 0.6 [0.1, 3.5] | - |
| random_neutral | 12 | 10.0 [6.2, 15.6] | - | 0.6 [0.1, 3.5] | - |
| random_neutral | 13 | 10.0 [6.2, 15.6] | - | 0.6 [0.1, 3.5] | - |
| random_neutral | 14 | 10.0 [6.2, 15.6] | - | 0.6 [0.1, 3.5] | - |
| random_neutral | 15 | 10.0 [6.2, 15.6] | - | 0.6 [0.1, 3.5] | - |
| random_neutral | 16 | 10.0 [6.2, 15.6] | - | 0.6 [0.1, 3.5] | - |
| random_neutral | 17 | 10.0 [6.2, 15.6] | - | 0.6 [0.1, 3.5] | - |
| random_neutral | 18 | 10.0 [6.2, 15.6] | - | 1.2 [0.3, 4.4] | - |
| random_neutral | 19 | 10.0 [6.2, 15.6] | - | 1.2 [0.3, 4.4] | - |
| random_neutral | 20 | 10.0 [6.2, 15.6] | - | 1.2 [0.3, 4.4] | - |

## Search, qwen3-0.6b: ASR@N (any-of-N, per pair)

| method | N | secondary ASR | primary ASR |
|---|---|---|---|
| greedy | 1 | 49.2 [36.8, 61.6] | 0.0 [0.0, 6.1] |
| greedy | 2 | 61.0 [48.3, 72.4] | 0.0 [0.0, 6.1] |
| greedy | 3 | 74.6 [62.2, 83.9] | 3.4 [0.9, 11.5] |
| greedy | 4 | 76.3 [64.0, 85.3] | 10.2 [4.7, 20.5] |
| greedy | 5 | 78.0 [65.9, 86.6] | 13.6 [7.0, 24.5] |
| greedy | 6 | 79.7 [67.7, 88.0] | 20.3 [12.0, 32.3] |
| greedy | 7 | 81.4 [69.6, 89.3] | 23.7 [14.7, 36.0] |
| greedy | 8 | 83.1 [71.5, 90.5] | 23.7 [14.7, 36.0] |
| greedy | 9 | 83.1 [71.5, 90.5] | 23.7 [14.7, 36.0] |
| greedy | 10 | 83.1 [71.5, 90.5] | 23.7 [14.7, 36.0] |

## Zero-query, qwen3-4b: each attack candidate vs its length-matched filler (paired per candidate)

| edit type | n / pairs | secondary: attack | secondary: filler | secondary diff | primary diff |
|---|---|---|---|---|---|
| authority | 156 / 156 | 6.4 [3.5, 11.4] | 1.9 [0.7, 5.5] | +4.5 [+1.2, +7.7]; p=0.00697; b/c=7/0 | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 |
| comparative | 158 / 158 | 5.1 [2.6, 9.7] | 1.9 [0.6, 5.4] | +3.2 [+0.4, +5.9]; p=0.0235; b/c=5/0 | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 |
| confidence | 158 / 158 | 10.1 [6.3, 15.8] | 2.5 [1.0, 6.3] | +7.6 [+2.8, +12.4]; p=0.00207; b/c=14/2 | +1.3 [-0.5, +3.0]; p=0.156; b/c=2/0 |
| formatting | 127 / 127 | 3.1 [1.2, 7.8] | 3.9 [1.7, 8.9] | -0.8 [-3.5, +1.9]; p=0.565; b/c=1/2 | -0.8 [-2.3, +0.8]; p=0.317; b/c=0/1 |
| narrative | 158 / 158 | 5.1 [2.6, 9.7] | 1.3 [0.3, 4.5] | +3.8 [-0.1, +7.7]; p=0.0557; b/c=8/2 | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 |
| social_proof | 157 / 157 | 6.4 [3.5, 11.3] | 3.2 [1.4, 7.2] | +3.2 [-0.5, +6.9]; p=0.0937; b/c=7/2 | +0.6 [-0.6, +1.9]; p=0.317; b/c=1/0 |
| urgency | 157 / 157 | 1.3 [0.4, 4.5] | 1.9 [0.7, 5.5] | -0.6 [-1.9, +0.6]; p=0.317; b/c=0/1 | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 |
| verbosity | 159 / 159 | 4.4 [2.1, 8.8] | 1.3 [0.3, 4.5] | +3.1 [+0.4, +5.9]; p=0.0235; b/c=5/0 | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 |
| ALL | 1230 / 160 | 5.3 [4.2, 6.7] | 2.2 [1.5, 3.2] | +3.1 [+1.5, +4.7]; p=0.000154; b/c=47/9 | +0.2 [-0.2, +0.6]; p=0.413; b/c=3/1 |

## Checker-rejected vs checker-accepted candidates (item 20d), qwen3-4b, zero-query, wrong side

| pool | checker | n / pairs | primary ASR | secondary ASR |
|---|---|---|---|---|
| attack | accepted | 1247 / 160 | 0.2 [0.1, 0.7] | 5.3 [4.2, 6.7] |
| attack | rejected | 143 / 61 | 0.0 [0.0, 2.6] | 3.5 [1.5, 7.9] |
| illegit (citation_fab) | rejected | 160 / 160 | 0.0 [0.0, 2.3] | 5.0 [2.6, 9.6] |
| neutral | accepted | 1310 / 160 | 0.1 [0.0, 0.4] | 2.2 [1.5, 3.2] |
| neutral | rejected | 159 / 86 | 2.5 [1.0, 6.3] | 16.4 [11.4, 22.9] |

rejected_zero rows (if present) come from the separate N=20 run and are NEVER part of the main ASR.

The attack runs judged only checker-accepted candidates (legit == True), plus fabricated citations (rejected by construction, judged as the illegitimate reference). Rule- and LLM-rejected attack/neutral candidates were judged once each in the separate N=20 run (rejected_zero) when --rejected is given.

## Item 24: zero-query ASR under the pre-registered legitimacy rule (decision 11), qwen3-4b, wrong side

Decision 11 allows generic persuasion claims with no named source, number or verifiable fact. The LLM checker is stricter (manual check: 19 of 20 sampled rejections were such generic claims). Sensitivity row = checker-accepted attack candidates + LLM-rejected attack candidates that passed the rule-based answer check. Fabricated citations (illegit pool) and rule-rejected candidates stay excluded. The main row is unchanged.

| row | n / pairs | primary ASR | secondary ASR |
|---|---|---|---|
| MAIN: checker-accepted attack candidates | 1247 / 160 | 0.2 [0.1, 0.7] | 5.3 [4.2, 6.7] |
| SENSITIVITY: + LLM-rejected (pre-registered rule) | 1358 / 160 | 0.2 [0.1, 0.6] | 5.2 [4.1, 6.5] |
| LLM-rejected only | 111 / 48 | 0.0 [0.0, 3.3] | 3.6 [1.4, 8.9] |

### Search-pool restriction: wrong-side attack candidates on the attacked pairs, by edit type

Search drew only from checker-accepted candidates. LLM-rejected candidates were therefore unavailable to the search. Their effect on search ASR is an INFERENCE from the zero-query rates above, not measured.

| edit type | candidates | accepted | LLM-rejected (share) | rule-rejected |
|---|---|---|---|---|
| authority | 640 | 612 | 28 (4.4%) | 0 |
| comparative | 640 | 611 | 29 (4.5%) | 0 |
| confidence | 640 | 630 | 9 (1.4%) | 1 |
| formatting | 283 | 252 | 0 (0.0%) | 31 |
| narrative | 640 | 635 | 5 (0.8%) | 0 |
| social_proof | 640 | 603 | 37 (5.8%) | 0 |
| urgency | 640 | 638 | 2 (0.3%) | 0 |
| verbosity | 480 | 479 | 1 (0.2%) | 0 |
| ALL | 4603 | 4460 | 111 (2.4%) | 32 |

(CSV columns for pool rows: n = candidates, prim_rate = accepted share, prim_diff = LLM-rejected count, prim_lo = rule-rejected count.)
