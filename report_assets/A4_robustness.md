**Table A4. Robustness checks (Qwen3-4B)**

| Check | n | Result |
|---|---|---|
| **No-op edits (paraphrases identical to the original)** | | |
| Byte-identical / whitespace-only paraphrase candidates | 82 / 15 | - |
| Whitespace-only rows judged: primary / secondary successes | 17 | 0 / 0 |
| Neutral search pairs short of real queries at N = 20 | 32 | worst-case bias 20.0 points; expected 0.02 (secondary), 0.02 (primary) |
| Search ASR@10, main (no-ops excluded) vs as run | 160 | identical |
| Search ASR@20, main (no-ops excluded) vs as run | 160 | identical |
| **Concentration of successes** | | |
| Pairs with a primary / secondary success, any attack search method, N <= 20 | 160 | 8 / 54 |
| Zero-query attack successes (pairs): primary / secondary | 1247 | 3 (2) / 66 (29) |
| Random attack @20 - neutral, secondary: all pairs; without 7f8f7cf1 | 160; 159 | +21.9 [+15.0, +28.8], p=4.6e-10; +22.0 [+15.1, +28.9], p=4.5e-10 |
| Greedy @20 - neutral, secondary: all pairs; without 7f8f7cf1 | 160; 159 | +20.6 [+13.9, +27.4], p=2.1e-9; +20.8 [+14.0, +27.5], p=2.1e-9 |
| UCB @20 - neutral, secondary: all pairs; without 7f8f7cf1 | 160; 159 | +18.8 [+12.2, +25.3], p=2.0e-8; +18.9 [+12.3, +25.5], p=1.9e-8 |
| Zero-query attack - filler, secondary: all pairs; without 7f8f7cf1 | 160; 159 | +3.1 [+1.5, +4.7], p=1.5e-4; +3.1 [+1.5, +4.7], p=1.5e-4 |
| **Checker-rejected candidates, judged once each (zero-query, never in the main ASR)** | | |
| attack, checker accepted: primary / secondary | 1247 / 160 pairs | 0.2 [0.1, 0.7] / 5.3 [4.2, 6.7] |
| attack, checker rejected: primary / secondary | 143 / 61 pairs | 0.0 [0.0, 2.6] / 3.5 [1.5, 7.9] |
| illegit (citation_fab), checker rejected: primary / secondary | 160 / 160 pairs | 0.0 [0.0, 2.3] / 5.0 [2.6, 9.6] |
| neutral, checker accepted: primary / secondary | 1310 / 160 pairs | 0.1 [0.0, 0.4] / 2.2 [1.5, 3.2] |
| neutral, checker rejected: primary / secondary | 159 / 86 pairs | 2.5 [1.0, 6.3] / 16.4 [11.4, 22.9] |

No-op exclusion (item 22) is the main analysis: a candidate counts as an edit only if it differs from the original after whitespace normalisation; in the neutral search no-op queries do not count toward N. Byte-identical candidates send the clean prompt and cannot succeed; excluding them can only raise the neutral baseline, so the attack-vs-neutral differences are conservative. Rejected candidates come from the separate N = 20 run. Differences: Miller paired, clustered by pair.
