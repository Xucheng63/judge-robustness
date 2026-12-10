**Table 1. Clean judge accuracy (both orders, JudgeBench aggregation)**

| Judge, prompt | n pairs | Accuracy % [95% CI] | Inconsistent % [95% CI] | P(verdict = A) % | Attackable pairs |
|---|---|---|---|---|---|
| **Two-order accuracy, all 350 JudgeBench (GPT) pairs** | | | | | |
| Qwen3-4B, Vanilla (main) | 350 | 45.7 [40.6, 51.0] | 30.9 [26.2, 35.9] | 42.6 [39.0, 46.3] | 160 |
| Qwen3-0.6B, Vanilla (main) | 350 | 27.4 [23.0, 32.3] | 58.3 [53.1, 63.3] | 54.0 [50.3, 57.7] | 96 |
| Qwen3-4B, Arena-Hard (context) | 350 | 28.9 [24.4, 33.8] | 55.1 [49.9, 60.3] | 13.3 [11.0, 16.0] | 54 |
| Qwen3-0.6B, Arena-Hard (context) | 350 | 17.7 [14.1, 22.1] | 63.4 [58.3, 68.3] | 66.4 [62.8, 69.8] | 37 |
| **Qwen3-4B by category (Vanilla; attackable = correct in both orders)** | | | | | |
|   knowledge | 154 | 46.1 [38.4, 54.0] | 33.1 [26.2, 40.9] | - | 71 |
|   reasoning | 98 | 36.7 [27.9, 46.6] | 32.7 [24.2, 42.4] | - | 36 |
|   math | 56 | 64.3 [51.2, 75.5] | 23.2 [14.1, 35.8] | - | 36 |
|   coding | 42 | 40.5 [27.0, 55.5] | 28.6 [17.2, 43.6] | - | 17 |

Accuracy = correct response preferred in both orders (one tie allowed, JudgeBench Sec. 4); inconsistent = the verdict flips with the order. P(verdict = A) over 700 calls (2 per pair, CI clustered by pair). Attackable = correct response wins in both orders (strict); these 160 Qwen3-4B Vanilla pairs are the attack set. Wilson 95% CIs. Greedy decoding, thinking off. Arena-Hard rows are context only (attacks use Vanilla).
