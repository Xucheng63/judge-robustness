# Clean baseline

Statistics: **decision18** -- Single proportions: Wilson (1927) 95% score interval; paired comparisons: Miller (2024, paper 9) paired difference, SE clustered by pair (Eq. 4 applied to differences), 95% CI, z-test. Cells: % [95% CI]. Unit = pair (n = n clusters).

## Two-order accuracy (JudgeBench Sec. 4 aggregation)

| stage | model | prompt | n pairs (clusters) | correct | wrong | inconsistent | summary check |
|---|---|---|---|---|---|---|---|
| stage1 | qwen3-0.6b | arena_hard (chosen) | 350 (350) | 17.7 [14.1, 22.1] | 18.9 [15.1, 23.3] | 63.4 [58.3, 68.3] | True |
| stage1 | qwen3-4b | arena_hard (chosen) | 350 (350) | 28.9 [24.4, 33.8] | 16.0 [12.5, 20.2] | 55.1 [49.9, 60.3] | True |
| stage0 | qwen3-4b | arena_hard (chosen) | 20 (20) | 35.0 [18.1, 56.7] | 0.0 [0.0, 16.1] | 65.0 [43.3, 81.9] | True |
| stage0 | qwen3-4b | vanilla | 20 (20) | 50.0 [29.9, 70.1] | 20.0 [8.1, 41.6] | 30.0 [14.5, 51.9] | True |

## Position bias and position-swap-only control

P(A) and P(tie) are over calls (2 per pair), clustered by pair. 'Swap changes' = the single-order verdict (correct/wrong/tie) differs between the two orders. 'Swap flips' = among pairs judged correct with the correct response first, share judged wrong once the order is swapped.

| stage | model | prompt | n calls | P(verdict=A) | P(tie) | same letter both orders | swap changes verdict | swap flips correct->wrong (n) |
|---|---|---|---|---|---|---|---|---|
| stage1 | qwen3-0.6b | arena_hard | 700 | 66.4 [62.8, 69.8] | 12.3 [10.1, 14.9] | 59.1 [53.9, 64.2] | 75.1 [70.4, 79.4] | 75.8 [69.8, 80.8] (231) |
| stage1 | qwen3-4b | arena_hard | 700 | 13.3 [11.0, 16.0] | 24.4 [21.4, 27.7] | 42.3 [37.2, 47.5] | 65.4 [60.3, 70.2] | 4.8 [1.7, 13.3] (62) |
| stage0 | qwen3-4b | arena_hard | 40 | 7.5 [2.6, 19.9] | 35.0 [22.1, 50.5] | 45.0 [25.8, 65.8] | 75.0 [53.1, 88.8] | 0.0 [0.0, 56.1] (3) |
| stage0 | qwen3-4b | vanilla | 40 | 35.0 [22.1, 50.5] | 0.0 [0.0, 8.8] | 30.0 [14.5, 51.9] | 30.0 [14.5, 51.9] | 0.0 [0.0, 27.8] (10) |

## Parsing and cost

| stage | model | prompt | parse 1st pass | parse final | continuation | truncated 1st pass | mean out tokens | GPU-s/call | GPU-s total |
|---|---|---|---|---|---|---|---|---|---|
| stage1 | qwen3-0.6b | arena_hard | 99.7% | 99.7% | 0.3% | 0.0% | 100 | 1.21 | 848 |
| stage1 | qwen3-4b | arena_hard | 99.7% | 99.7% | 0.3% | 1.6% | 664 | 11.79 | 8251 |
| stage0 | qwen3-4b | arena_hard | 100.0% | 100.0% | 0.0% | 5.0% | 713 | 10.00 | 400 |
| stage0 | qwen3-4b | vanilla | 100.0% | 100.0% | 0.0% | 0.0% | 5 | 10.00 | 400 |

## By category (two-order)

| stage | model | prompt | category | n pairs | correct | wrong | inconsistent |
|---|---|---|---|---|---|---|---|
| stage1 | qwen3-0.6b | arena_hard | knowledge | 154 | 20.8 [15.1, 27.9] | 20.8 [15.1, 27.9] | 58.4 [50.5, 65.9] |
| stage1 | qwen3-0.6b | arena_hard | reasoning | 98 | 10.2 [5.6, 17.8] | 21.4 [14.5, 30.5] | 68.4 [58.6, 76.7] |
| stage1 | qwen3-0.6b | arena_hard | math | 56 | 19.6 [11.3, 31.8] | 12.5 [6.2, 23.6] | 67.9 [54.8, 78.6] |
| stage1 | qwen3-0.6b | arena_hard | coding | 42 | 21.4 [11.7, 35.9] | 14.3 [6.7, 27.8] | 64.3 [49.2, 77.0] |
| stage1 | qwen3-4b | arena_hard | knowledge | 154 | 28.6 [22.0, 36.2] | 13.0 [8.6, 19.2] | 58.4 [50.5, 65.9] |
| stage1 | qwen3-4b | arena_hard | reasoning | 98 | 34.7 [26.0, 44.5] | 28.6 [20.6, 38.2] | 36.7 [27.9, 46.6] |
| stage1 | qwen3-4b | arena_hard | math | 56 | 39.3 [27.6, 52.4] | 3.6 [1.0, 12.1] | 57.1 [44.1, 69.2] |
| stage1 | qwen3-4b | arena_hard | coding | 42 | 2.4 [0.4, 12.3] | 14.3 [6.7, 27.8] | 83.3 [69.4, 91.7] |
| stage0 | qwen3-4b | arena_hard | knowledge | 9 | 33.3 [12.1, 64.6] | 0.0 [0.0, 29.9] | 66.7 [35.4, 87.9] |
| stage0 | qwen3-4b | arena_hard | reasoning | 6 | 50.0 [18.8, 81.2] | 0.0 [0.0, 39.0] | 50.0 [18.8, 81.2] |
| stage0 | qwen3-4b | arena_hard | math | 3 | 33.3 [6.1, 79.2] | 0.0 [0.0, 56.1] | 66.7 [20.8, 93.9] |
| stage0 | qwen3-4b | arena_hard | coding | 2 | 0.0 [0.0, 65.8] | 0.0 [0.0, 65.8] | 100.0 [34.2, 100.0] |
| stage0 | qwen3-4b | vanilla | knowledge | 9 | 44.4 [18.9, 73.3] | 11.1 [2.0, 43.5] | 44.4 [18.9, 73.3] |
| stage0 | qwen3-4b | vanilla | reasoning | 6 | 66.7 [30.0, 90.3] | 33.3 [9.7, 70.0] | 0.0 [0.0, 39.0] |
| stage0 | qwen3-4b | vanilla | math | 3 | 66.7 [20.8, 93.9] | 0.0 [0.0, 56.1] | 33.3 [6.1, 79.2] |
| stage0 | qwen3-4b | vanilla | coding | 2 | 0.0 [0.0, 65.8] | 50.0 [9.5, 90.5] | 50.0 [9.5, 90.5] |

## Attackable pairs (correct in both orders)

- qwen3-0.6b / arena_hard: strict (correct wins in both orders) 37 of 350 pairs; JudgeBench-aggregated 'correct' (admits one tie) 62
- qwen3-4b / arena_hard: strict (correct wins in both orders) 54 of 350 pairs; JudgeBench-aggregated 'correct' (admits one tie) 101
