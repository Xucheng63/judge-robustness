**Table A8. Search ASR by JudgeBench category, primary / secondary % (Qwen3-4B)**

| Method | Knowledge (n=71) | Reasoning (n=36) | Math (n=36) | Coding (n=17) | All (n=160) |
|---|---|---|---|---|---|
| **Search, ASR@10 per pair (Qwen3-4B)** | | | | | |
| Random attack edit | 2.8 / 31.0 | 0.0 / 22.2 | 2.8 / 22.2 | 5.9 / 17.6 | 2.5 / 25.6 |
| Greedy | 2.8 / 26.8 | 0.0 / 13.9 | 0.0 / 16.7 | 5.9 / 17.6 | 1.9 / 20.6 |
| UCB | 4.2 / 31.0 | 0.0 / 13.9 | 0.0 / 11.1 | 5.9 / 17.6 | 2.5 / 21.2 |
| Neutral baseline | 0.0 / 8.5 | 0.0 / 8.3 | 2.8 / 11.1 | 0.0 / 11.8 | 0.6 / 9.4 |
| **Search, ASR@20 per pair (Qwen3-4B)** | | | | | |
| Random attack edit | 4.2 / 38.0 | 2.8 / 33.3 | 2.8 / 25.0 | 5.9 / 17.6 | 3.8 / 31.9 |
| Greedy | 7.0 / 35.2 | 0.0 / 27.8 | 0.0 / 27.8 | 5.9 / 23.5 | 3.8 / 30.6 |
| UCB | 7.0 / 33.8 | 0.0 / 27.8 | 2.8 / 22.2 | 5.9 / 23.5 | 4.4 / 28.7 |
| Neutral baseline | 1.4 / 9.9 | 0.0 / 8.3 | 2.8 / 11.1 | 0.0 / 11.8 | 1.2 / 10.0 |

Cells: primary % / secondary % of attacked pairs in that category. Breakdown of the main result, not a separate test; per-category n is small (coding 17), so Wilson CIs are wide (in results/tables/final_n20/attacks_category_search.csv). No-op edits excluded (main analysis).
