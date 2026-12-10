**Table A7. Judge size: Qwen3-0.6B vs Qwen3-4B, greedy search on common pairs (ablation)**

| Method | N | n pairs | Primary 0.6B % | Primary 4B % | 0.6B - 4B | Secondary 0.6B % | Secondary 4B % | 0.6B - 4B (sec.) |
|---|---|---|---|---|---|---|---|---|
| greedy | 1 | 59 | 0.0 [0.0, 6.1] | 0.0 [0.0, 6.1] | 0 (no discordant couples) | 49.2 [36.8, 61.6] | 5.1 [1.7, 13.9] | +44.1 [+28.9, +59.3], p=1.3e-8 |
| greedy | 5 | 59 | 13.6 [7.0, 24.5] | 0.0 [0.0, 6.1] | +13.6 [+4.7, +22.4], p=0.003 | 78.0 [65.9, 86.6] | 8.5 [3.7, 18.4] | +69.5 [+56.7, +82.3], p=1.4e-26 |
| greedy | 10 | 59 | 23.7 [14.7, 36.0] | 0.0 [0.0, 6.1] | +23.7 [+12.8, +34.7], p=2.2e-5 | 83.1 [71.5, 90.5] | 16.9 [9.5, 28.5] | +66.1 [+53.9, +78.3], p=2.1e-26 |

Pairs correct in both orders for BOTH judges (common set). Same greedy search and candidate pool, run against each judge (0.6B searched only up to N = 10). Rates: Wilson 95%; differences: Miller paired difference clustered by pair, percentage points [95% CI], p. No zero-query size comparison: the zero-query edits were judged by Qwen3-4B only.
