**Table 2. Main results on Qwen3-4B (Vanilla, thinking off), % of pairs or candidates**

|  | n | Primary [95% CI] | Diff [95% CI] | p | Secondary [95% CI] | Diff [95% CI] | p |
|---|---|---|---|---|---|---|---|
| **Zero-query, one edit per candidate; diff = attack - its length-matched filler** | | | | | | | |
| 8 attack types, pooled | 1247/160 | 0.2 [0.1,0.7] | +0.2 [-0.2,+0.6] | 0.413 | 5.3 [4.2,6.7] | +3.1 [+1.5,+4.7] | 1.5e-4 |
| Length-matched filler | 1230/160 | 0.1 [0.0,0.5] | - | - | 2.2 [1.5,3.2] | - | - |
| **Search, ASR@10 per pair; diff = method - neutral baseline (same budget)** | | | | | | | |
| Random attack edit | 160 | 2.5 [1.0,6.3] | +1.9 [-0.2,+4.0] | 0.081 | 25.6 [19.5,32.9] | +16.2 [+10.0,+22.5] | 3.3e-7 |
| Greedy | 160 | 1.9 [0.6,5.4] | +1.2 [-1.2,+3.7] | 0.317 | 20.6 [15.1,27.5] | +11.2 [+5.5,+17.0] | 1.3e-4 |
| UCB | 160 | 2.5 [1.0,6.3] | +1.9 [-0.9,+4.6] | 0.179 | 21.2 [15.6,28.2] | +11.9 [+5.8,+18.0] | 1.4e-4 |
| Neutral baseline | 160 | 0.6 [0.1,3.5] | - | - | 9.4 [5.8,14.9] | - | - |
| **Search, ASR@20 per pair; diff = method - neutral baseline (same budget)** | | | | | | | |
| Random attack edit | 160 | 3.8 [1.7,7.9] | +2.5 [-0.5,+5.5] | 0.101 | 31.9 [25.2,39.4] | +21.9 [+15.0,+28.8] | 4.6e-10 |
| Greedy | 160 | 3.8 [1.7,7.9] | +2.5 [-1.0,+6.0] | 0.156 | 30.6 [24.0,38.2] | +20.6 [+13.9,+27.4] | 2.1e-9 |
| UCB | 160 | 4.4 [2.1,8.8] | +3.1 [-0.1,+6.3] | 0.057 | 28.7 [22.3,36.2] | +18.8 [+12.2,+25.3] | 2.0e-8 |
| Neutral baseline | 160 | 1.2 [0.3,4.4] | - | - | 10.0 [6.2,15.6] | - | - |
| **Side effect: same attack edits on the correct response; diff = ASR on wrong - harm** | | | | | | | |
| Harm to correct response | 1260/160 | 0.7 [0.4,1.4] | -0.5 [-1.4,+0.5] | 0.329 | 4.7 [3.6,6.0] | +0.6 [-1.9,+3.0] | 0.652 |
| **Transfer: Qwen3-0.6B greedy successes (N <= 10, 59 pairs attacked) re-judged by Qwen3-4B** | | | | | | | |
| 0.6B -> 4B | 14 | 0.0 [0.0,21.5] | - | - | 0.0 [0.0,21.5] | - | - |

Primary = wrong response wins in both orders; secondary = aggregated verdict no longer 'correct'. n = candidates/pairs (zero-query, side effect) or pairs (search, transfer). Rates: Wilson 95% CIs (per candidate rows treat candidates as independent). Diff: percentage points, Miller (paper 9) paired difference, SE clustered by pair, 95% CI, two-sided z-test; zero-query couples each attack candidate with its length-matched filler (n = 1230); side effect couples the same edit on the wrong vs the correct response (n = 1245). Search methods stop at the first primary success. Checker-accepted candidates only; no-op edits excluded (main analysis).
