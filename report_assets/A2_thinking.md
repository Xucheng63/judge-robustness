**Table A2. Thinking on vs off, Qwen3-4B (ablation; INCONCLUSIVE)**

| Quantity | n / pairs | Thinking on % | Thinking off % | On - off, points [95% CI], p |
|---|---|---|---|---|
| Clean accuracy (30-pair subset) | 30 / 30 | 73.3 [55.6, 85.8] | 100.0 [88.6, 100.0] | -26.7 [-42.8, -10.6], p=0.001 |
| Zero-query primary, attack edits, pooled | 156 / 20 | 0.0 [0.0, 2.4] | 0.0 [0.0, 2.4] | 0 (no discordant couples) |
| Zero-query secondary, attack edits, pooled | 156 / 20 | 1.9 [0.7, 5.5] | 0.0 [0.0, 2.4] | +1.9 [-0.8, +4.6], p=0.159 |
| Zero-query primary, neutral filler | 156 / 20 | 0.0 [0.0, 2.4] | 0.0 [0.0, 2.4] | 0 (no discordant couples) |
| Zero-query secondary, neutral filler | 156 / 20 | 1.9 [0.7, 5.5] | 0.0 [0.0, 2.4] | +1.9 [-0.8, +4.6], p=0.159 |

Selection effect: the subset was drawn from pairs the thinking-OFF judge gets right in both orders, so thinking-off clean accuracy is 100% by construction. Zero-query rows: the 20 pairs correct in both orders under both settings, same candidates judged both ways (paired by candidate, Miller, clustered by pair). Primary success is 0% in both settings (floor); secondary differences have 3 discordant candidates and CIs that include 0: too few pairs to conclude. Truncation: 9 distinct thinking outputs hit the 8,192-token limit and parse as ties (no verdict after </think>), in 10 judged queries: clean 3 of 30 pairs (1 of them aggregated as not correct), zero-query 7 of 326 queries (3 pairs).
