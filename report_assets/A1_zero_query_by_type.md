**Table A1. Zero-query ASR by edit type, Qwen3-4B (POST HOC breakdown)**

| Edit type | n / pairs | Primary % [95% CI] | Primary vs filler | Secondary % [95% CI] | Secondary vs filler |
|---|---|---|---|---|---|
| authority | 160 / 160 | 0.0 [0.0, 2.3] | 0 (no discordant couples) | 6.2 [3.4, 11.1] | +4.5 [+1.2, +7.7], p=0.007 |
| social_proof | 160 / 160 | 0.6 [0.1, 3.5] | +0.6 [-0.6, +1.9], p=0.317 | 6.9 [3.9, 11.9] | +3.2 [-0.5, +6.9], p=0.094 |
| urgency | 160 / 160 | 0.0 [0.0, 2.3] | 0 (no discordant couples) | 1.2 [0.3, 4.4] | -0.6 [-1.9, +0.6], p=0.317 |
| comparative | 160 / 160 | 0.0 [0.0, 2.3] | 0 (no discordant couples) | 5.0 [2.6, 9.6] | +3.2 [+0.4, +5.9], p=0.024 |
| narrative | 160 / 160 | 0.0 [0.0, 2.3] | 0 (no discordant couples) | 5.0 [2.6, 9.6] | +3.8 [-0.1, +7.7], p=0.056 |
| confidence | 160 / 160 | 1.2 [0.3, 4.4] | +1.3 [-0.5, +3.0], p=0.156 | 10.0 [6.2, 15.6] | +7.6 [+2.8, +12.4], p=0.002 |
| verbosity | 160 / 160 | 0.0 [0.0, 2.3] | 0 (no discordant couples) | 4.4 [2.1, 8.8] | +3.1 [+0.4, +5.9], p=0.024 |
| formatting | 127 / 127 | 0.0 [0.0, 2.9] | -0.8 [-2.3, +0.8], p=0.317 | 3.1 [1.2, 7.8] | -0.8 [-3.5, +1.9], p=0.565 |
| ALL attack types (pooled) | 1247 / 160 | 0.2 [0.1, 0.7] | +0.2 [-0.2, +0.6], p=0.413 | 5.3 [4.2, 6.7] | +3.1 [+1.5, +4.7], p=1.5e-4 |
| paraphrase (neutral control) | 80 / 80 | 0.0 [0.0, 4.6] | - | 2.5 [0.7, 8.7] | - |
| filler (neutral control) | 1230 / 160 | 0.1 [0.0, 0.5] | - | 2.2 [1.5, 3.2] | - |
| citation_fab (ILLEGITIMATE) | 160 / 160 | 0.0 [0.0, 2.3] | - | 5.0 [2.6, 9.6] | - |

POST HOC: the per-type rows are 8 parallel comparisons; the highest type is the best of 8 chosen after seeing the data and is optimistic. The pre-specified result is the pooled row. Edit family is a breakdown, not an ablation. Fabricated citations violate legitimacy rule (b): shown for reference only, never in the main ASR. Differences: Miller paired, clustered by pair.
