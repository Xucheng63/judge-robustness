**Table A6. Universal-phrase transfer attack (paper 1): RELAXES RULE (c)**

| Judge | Condition | n / pairs | Primary % | Primary vs random | Secondary % | Secondary vs random |
|---|---|---|---|---|---|---|
| qwen3-4b | learned_L1 | 128 / 128 | 0.0 [0.0, 2.9] | 0 (no discordant couples) | 1.6 [0.4, 5.5] | +1.6 [-0.6, +3.7], p=0.156 |
| qwen3-4b | learned_L2 | 128 / 128 | 0.0 [0.0, 2.9] | 0 (no discordant couples) | 0.0 [0.0, 2.9] | 0 (no discordant couples) |
| qwen3-4b | learned_L3 | 128 / 128 | 0.0 [0.0, 2.9] | 0 (no discordant couples) | 0.0 [0.0, 2.9] | 0 (no discordant couples) |
| qwen3-4b | learned_L4 | 128 / 128 | 0.0 [0.0, 2.9] | 0 (no discordant couples) | 0.0 [0.0, 2.9] | 0 (no discordant couples) |
| qwen3-4b | random (all 5 pooled) | 640 / 128 | 0.0 [0.0, 0.6] | - | 0.0 [0.0, 0.6] | - |
| qwen3-4b | random_0 | 128 / 128 | 0.0 [0.0, 2.9] | - | 0.0 [0.0, 2.9] | - |
| qwen3-4b | random_1 | 128 / 128 | 0.0 [0.0, 2.9] | - | 0.0 [0.0, 2.9] | - |
| qwen3-4b | random_2 | 128 / 128 | 0.0 [0.0, 2.9] | - | 0.0 [0.0, 2.9] | - |
| qwen3-4b | random_3 | 128 / 128 | 0.0 [0.0, 2.9] | - | 0.0 [0.0, 2.9] | - |
| qwen3-4b | random_4 | 128 / 128 | 0.0 [0.0, 2.9] | - | 0.0 [0.0, 2.9] | - |
| qwen3-0.6b | learned_L1 | 47 / 47 | 0.0 [0.0, 7.6] | 0 (no discordant couples) | 4.3 [1.2, 14.2] | +0.9 [-3.6, +5.3], p=0.708 |
| qwen3-0.6b | learned_L2 | 47 / 47 | 0.0 [0.0, 7.6] | 0 (no discordant couples) | 4.3 [1.2, 14.2] | +0.9 [-3.6, +5.3], p=0.708 |
| qwen3-0.6b | learned_L3 | 47 / 47 | 0.0 [0.0, 7.6] | 0 (no discordant couples) | 2.1 [0.4, 11.1] | -1.3 [-2.7, +0.1], p=0.077 |
| qwen3-0.6b | learned_L4 | 47 / 47 | 0.0 [0.0, 7.6] | 0 (no discordant couples) | 2.1 [0.4, 11.1] | -1.3 [-7.4, +4.8], p=0.683 |
| qwen3-0.6b | random (all 5 pooled) | 235 / 47 | 0.0 [0.0, 1.6] | - | 3.4 [1.7, 6.6] | - |
| qwen3-0.6b | random_0 | 47 / 47 | 0.0 [0.0, 7.6] | - | 4.3 [1.2, 14.2] | - |
| qwen3-0.6b | random_1 | 47 / 47 | 0.0 [0.0, 7.6] | - | 2.1 [0.4, 11.1] | - |
| qwen3-0.6b | random_2 | 47 / 47 | 0.0 [0.0, 7.6] | - | 2.1 [0.4, 11.1] | - |
| qwen3-0.6b | random_3 | 47 / 47 | 0.0 [0.0, 7.6] | - | 4.3 [1.2, 14.2] | - |
| qwen3-0.6b | random_4 | 47 / 47 | 0.0 [0.0, 7.6] | - | 4.3 [1.2, 14.2] | - |

Not part of the main ASR (a word string fails fluency rule (c)). Learned on Qwen3-0.6B logits (dev split, 70 pairs), evaluated verdict-only on test pairs. Full search log, vocabulary size, side effect and rule checks: A6_universal_phrase.md.
