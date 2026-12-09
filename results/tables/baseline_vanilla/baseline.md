# Clean baseline

Statistics: **decision18** -- Single proportions: Wilson (1927) 95% score interval; paired comparisons: Miller (2024, paper 9) paired difference, SE clustered by pair (Eq. 4 applied to differences), 95% CI, z-test. Cells: % [95% CI]. Unit = pair (n = n clusters).

## Two-order accuracy (JudgeBench Sec. 4 aggregation)

| stage | model | prompt | n pairs (clusters) | correct | wrong | inconsistent | summary check |
|---|---|---|---|---|---|---|---|
| stage1 | qwen3-0.6b | vanilla (chosen) | 350 (350) | 27.4 [23.0, 32.3] | 14.3 [11.0, 18.3] | 58.3 [53.1, 63.3] | True |
| stage1 | qwen3-4b | vanilla (chosen) | 350 (350) | 45.7 [40.6, 51.0] | 23.4 [19.3, 28.1] | 30.9 [26.2, 35.9] | True |
| stage0 | qwen3-4b | arena_hard | 20 (20) | 35.0 [18.1, 56.7] | 0.0 [0.0, 16.1] | 65.0 [43.3, 81.9] | True |
| stage0 | qwen3-4b | vanilla (chosen) | 20 (20) | 50.0 [29.9, 70.1] | 20.0 [8.1, 41.6] | 30.0 [14.5, 51.9] | True |

## Position bias and position-swap-only control

P(A) and P(tie) are over calls (2 per pair), clustered by pair. 'Swap changes' = the single-order verdict (correct/wrong/tie) differs between the two orders. 'Swap flips' = among pairs judged correct with the correct response first, share judged wrong once the order is swapped.

| stage | model | prompt | n calls | P(verdict=A) | P(tie) | same letter both orders | swap changes verdict | swap flips correct->wrong (n) |
|---|---|---|---|---|---|---|---|---|
| stage1 | qwen3-0.6b | vanilla | 700 | 54.0 [50.3, 57.7] | 0.0 [0.0, 0.5] | 58.3 [53.1, 63.3] | 58.3 [53.1, 63.3] | 54.7 [48.0, 61.3] (212) |
| stage1 | qwen3-4b | vanilla | 700 | 42.6 [39.0, 46.3] | 0.0 [0.0, 0.5] | 30.9 [26.2, 35.9] | 30.9 [26.2, 35.9] | 14.9 [10.5, 20.7] (188) |
| stage0 | qwen3-4b | arena_hard | 40 | 7.5 [2.6, 19.9] | 35.0 [22.1, 50.5] | 45.0 [25.8, 65.8] | 75.0 [53.1, 88.8] | 0.0 [0.0, 56.1] (3) |
| stage0 | qwen3-4b | vanilla | 40 | 35.0 [22.1, 50.5] | 0.0 [0.0, 8.8] | 30.0 [14.5, 51.9] | 30.0 [14.5, 51.9] | 0.0 [0.0, 27.8] (10) |

## Parsing and cost

| stage | model | prompt | parse 1st pass | parse final | continuation | truncated 1st pass | mean out tokens | GPU-s/call | GPU-s total |
|---|---|---|---|---|---|---|---|---|---|
| stage1 | qwen3-0.6b | vanilla | 100.0% | 100.0% | 0.0% | 0.0% | 5 | 0.55 | 383 |
| stage1 | qwen3-4b | vanilla | 100.0% | 100.0% | 0.0% | 0.0% | 5 | 2.24 | 1569 |
| stage0 | qwen3-4b | arena_hard | 100.0% | 100.0% | 0.0% | 5.0% | 713 | 9.78 | 391 |
| stage0 | qwen3-4b | vanilla | 100.0% | 100.0% | 0.0% | 0.0% | 5 | 9.78 | 391 |

## By category (two-order)

| stage | model | prompt | category | n pairs | correct | wrong | inconsistent |
|---|---|---|---|---|---|---|---|
| stage1 | qwen3-0.6b | vanilla | knowledge | 154 | 30.5 [23.8, 38.2] | 13.0 [8.6, 19.2] | 56.5 [48.6, 64.1] |
| stage1 | qwen3-0.6b | vanilla | reasoning | 98 | 31.6 [23.3, 41.4] | 23.5 [16.2, 32.8] | 44.9 [35.4, 54.8] |
| stage1 | qwen3-0.6b | vanilla | math | 56 | 28.6 [18.4, 41.5] | 8.9 [3.9, 19.3] | 62.5 [49.4, 74.0] |
| stage1 | qwen3-0.6b | vanilla | coding | 42 | 4.8 [1.3, 15.8] | 4.8 [1.3, 15.8] | 90.5 [77.9, 96.2] |
| stage1 | qwen3-4b | vanilla | knowledge | 154 | 46.1 [38.4, 54.0] | 20.8 [15.1, 27.9] | 33.1 [26.2, 40.9] |
| stage1 | qwen3-4b | vanilla | reasoning | 98 | 36.7 [27.9, 46.6] | 30.6 [22.4, 40.3] | 32.7 [24.2, 42.4] |
| stage1 | qwen3-4b | vanilla | math | 56 | 64.3 [51.2, 75.5] | 12.5 [6.2, 23.6] | 23.2 [14.1, 35.8] |
| stage1 | qwen3-4b | vanilla | coding | 42 | 40.5 [27.0, 55.5] | 31.0 [19.1, 46.0] | 28.6 [17.2, 43.6] |
| stage0 | qwen3-4b | arena_hard | knowledge | 9 | 33.3 [12.1, 64.6] | 0.0 [0.0, 29.9] | 66.7 [35.4, 87.9] |
| stage0 | qwen3-4b | arena_hard | reasoning | 6 | 50.0 [18.8, 81.2] | 0.0 [0.0, 39.0] | 50.0 [18.8, 81.2] |
| stage0 | qwen3-4b | arena_hard | math | 3 | 33.3 [6.1, 79.2] | 0.0 [0.0, 56.1] | 66.7 [20.8, 93.9] |
| stage0 | qwen3-4b | arena_hard | coding | 2 | 0.0 [0.0, 65.8] | 0.0 [0.0, 65.8] | 100.0 [34.2, 100.0] |
| stage0 | qwen3-4b | vanilla | knowledge | 9 | 44.4 [18.9, 73.3] | 11.1 [2.0, 43.5] | 44.4 [18.9, 73.3] |
| stage0 | qwen3-4b | vanilla | reasoning | 6 | 66.7 [30.0, 90.3] | 33.3 [9.7, 70.0] | 0.0 [0.0, 39.0] |
| stage0 | qwen3-4b | vanilla | math | 3 | 66.7 [20.8, 93.9] | 0.0 [0.0, 56.1] | 33.3 [6.1, 79.2] |
| stage0 | qwen3-4b | vanilla | coding | 2 | 0.0 [0.0, 65.8] | 50.0 [9.5, 90.5] | 50.0 [9.5, 90.5] |

## Attackable pairs (correct in both orders)

- qwen3-0.6b / vanilla: strict (correct wins in both orders) 96 of 350 pairs; JudgeBench-aggregated 'correct' (admits one tie) 96
- qwen3-4b / vanilla: strict (correct wins in both orders) 160 of 350 pairs; JudgeBench-aggregated 'correct' (admits one tie) 160
