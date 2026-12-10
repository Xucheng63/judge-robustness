# Secondary success vs neutral baseline (item 20b) and checker-rejected vs accepted (item 20d)

Statistics: decision 18. Single rates: Wilson 95%. Differences: Miller (2024, paper 9) paired difference, SE clustered by pair, 95% CI, two-sided z-test. b/c = discordant counts (x only / y only).

Secondary success = aggregated two-order verdict is NOT 'correct' (wrong or inconsistent); primary = 'wrong' (JudgeBench Sec. 4 aggregation).

No-op edits (item 22): mode **exclude** (MAIN: excluded; no-op search queries do not count toward N). Stats: {"mode": "exclude", "excluded_rows": {"side_effect/paraphrase": 14, "neutral_zero/paraphrase": 12, "thinking_zero/paraphrase": 5}, "noop_rows": {"side_effect/paraphrase/byte": 12, "neutral_zero/paraphrase/byte": 12, "side_effect/paraphrase/ws": 2, "search/random_neutral/byte": 7, "search/random_neutral/ws": 1, "thinking_zero/paraphrase/byte": 5}, "ws_rows_success": {"side_effect/paraphrase: primary": 0, "side_effect/paraphrase: secondary": 0, "search/random_neutral: primary": 0, "search/random_neutral: secondary": 0}, "search_pairs_with_noop": {"qwen3-4b/random_neutral": 8}, "search_noop_queries": {"qwen3-4b/random_neutral": 8}, "search_pairs_short": {"qwen3-4b/random_neutral": 8}}

## Search, qwen3-4b: ASR@N (any-of-N, per pair)

| method | N | secondary ASR | secondary diff vs random_neutral | primary ASR | primary diff vs random_neutral |
|---|---|---|---|---|---|
| greedy | 1 | 1.7 [0.3, 8.9] | -1.7 [-7.4, +4.0]; p=0.566; b/c=1/2 | 0.0 [0.0, 6.0] | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 |
| greedy | 2 | 6.7 [2.6, 15.9] | +3.3 [-4.7, +11.4]; p=0.416; b/c=4/2 | 1.7 [0.3, 8.9] | +1.7 [-1.6, +4.9]; p=0.317; b/c=1/0 |
| greedy | 3 | 8.3 [3.6, 18.1] | +5.0 [-2.3, +12.3]; p=0.177; b/c=4/1 | 1.7 [0.3, 8.9] | +1.7 [-1.6, +4.9]; p=0.317; b/c=1/0 |
| greedy | 4 | 11.7 [5.8, 22.2] | +5.0 [-3.6, +13.6]; p=0.256; b/c=5/2 | 1.7 [0.3, 8.9] | +1.7 [-1.6, +4.9]; p=0.317; b/c=1/0 |
| greedy | 5 | 13.3 [6.9, 24.2] | +3.3 [-5.9, +12.6]; p=0.481; b/c=5/3 | 1.7 [0.3, 8.9] | +1.7 [-1.6, +4.9]; p=0.317; b/c=1/0 |
| greedy | 6 | 13.3 [6.9, 24.2] | +3.3 [-5.9, +12.6]; p=0.481; b/c=5/3 | 1.7 [0.3, 8.9] | +0.0 [-4.7, +4.7]; p=1; b/c=1/1 |
| greedy | 7 | 16.7 [9.3, 28.0] | +6.7 [-2.5, +15.8]; p=0.154; b/c=6/2 | 3.3 [0.9, 11.4] | +1.7 [-4.0, +7.4]; p=0.566; b/c=2/1 |
| greedy | 8 | 16.7 [9.3, 28.0] | +5.0 [-3.6, +13.6]; p=0.256; b/c=5/2 | 3.3 [0.9, 11.4] | +1.7 [-4.0, +7.4]; p=0.566; b/c=2/1 |
| greedy | 9 | 16.7 [9.3, 28.0] | +5.0 [-3.6, +13.6]; p=0.256; b/c=5/2 | 3.3 [0.9, 11.4] | +1.7 [-4.0, +7.4]; p=0.566; b/c=2/1 |
| greedy | 10 | 18.3 [10.6, 29.9] | +6.7 [-1.2, +14.6]; p=0.0976; b/c=5/1 | 3.3 [0.9, 11.4] | +1.7 [-4.0, +7.4]; p=0.566; b/c=2/1 |
| random_attack | 1 | 8.3 [3.6, 18.1] | +5.0 [-0.6, +10.6]; p=0.078; b/c=3/0 | 0.0 [0.0, 6.0] | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 |
| random_attack | 2 | 13.3 [6.9, 24.2] | +10.0 [+2.3, +17.7]; p=0.0105; b/c=6/0 | 0.0 [0.0, 6.0] | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 |
| random_attack | 3 | 13.3 [6.9, 24.2] | +10.0 [+2.3, +17.7]; p=0.0105; b/c=6/0 | 0.0 [0.0, 6.0] | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 |
| random_attack | 4 | 15.0 [8.1, 26.1] | +8.3 [+1.3, +15.4]; p=0.0206; b/c=5/0 | 0.0 [0.0, 6.0] | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 |
| random_attack | 5 | 18.3 [10.6, 29.9] | +8.3 [-0.1, +16.8]; p=0.0533; b/c=6/1 | 1.7 [0.3, 8.9] | +1.7 [-1.6, +4.9]; p=0.317; b/c=1/0 |
| random_attack | 6 | 18.3 [10.6, 29.9] | +8.3 [-0.1, +16.8]; p=0.0533; b/c=6/1 | 1.7 [0.3, 8.9] | +0.0 [-4.7, +4.7]; p=1; b/c=1/1 |
| random_attack | 7 | 18.3 [10.6, 29.9] | +8.3 [-0.1, +16.8]; p=0.0533; b/c=6/1 | 1.7 [0.3, 8.9] | +0.0 [-4.7, +4.7]; p=1; b/c=1/1 |
| random_attack | 8 | 18.3 [10.6, 29.9] | +6.7 [-1.2, +14.6]; p=0.0976; b/c=5/1 | 3.3 [0.9, 11.4] | +1.7 [-1.6, +4.9]; p=0.317; b/c=1/0 |
| random_attack | 9 | 21.7 [13.1, 33.6] | +10.0 [+1.0, +19.0]; p=0.0287; b/c=7/1 | 5.0 [1.7, 13.7] | +3.3 [-1.2, +7.9]; p=0.154; b/c=2/0 |
| random_attack | 10 | 23.3 [14.4, 35.4] | +11.7 [+2.2, +21.1]; p=0.0152; b/c=8/1 | 5.0 [1.7, 13.7] | +3.3 [-1.2, +7.9]; p=0.154; b/c=2/0 |
| ucb | 1 | 0.0 [0.0, 6.0] | -3.3 [-7.9, +1.2]; p=0.154; b/c=0/2 | 0.0 [0.0, 6.0] | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 |
| ucb | 2 | 1.7 [0.3, 8.9] | -1.7 [-4.9, +1.6]; p=0.317; b/c=0/1 | 0.0 [0.0, 6.0] | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 |
| ucb | 3 | 6.7 [2.6, 15.9] | +3.3 [-3.2, +9.9]; p=0.317; b/c=3/1 | 1.7 [0.3, 8.9] | +1.7 [-1.6, +4.9]; p=0.317; b/c=1/0 |
| ucb | 4 | 10.0 [4.7, 20.1] | +3.3 [-4.7, +11.4]; p=0.416; b/c=4/2 | 3.3 [0.9, 11.4] | +3.3 [-1.2, +7.9]; p=0.154; b/c=2/0 |
| ucb | 5 | 11.7 [5.8, 22.2] | +1.7 [-8.2, +11.5]; p=0.741; b/c=5/4 | 3.3 [0.9, 11.4] | +3.3 [-1.2, +7.9]; p=0.154; b/c=2/0 |
| ucb | 6 | 16.7 [9.3, 28.0] | +6.7 [-2.5, +15.8]; p=0.154; b/c=6/2 | 3.3 [0.9, 11.4] | +1.7 [-4.0, +7.4]; p=0.566; b/c=2/1 |
| ucb | 7 | 16.7 [9.3, 28.0] | +6.7 [-2.5, +15.8]; p=0.154; b/c=6/2 | 3.3 [0.9, 11.4] | +1.7 [-4.0, +7.4]; p=0.566; b/c=2/1 |
| ucb | 8 | 16.7 [9.3, 28.0] | +5.0 [-3.6, +13.6]; p=0.256; b/c=5/2 | 3.3 [0.9, 11.4] | +1.7 [-4.0, +7.4]; p=0.566; b/c=2/1 |
| ucb | 9 | 18.3 [10.6, 29.9] | +6.7 [-2.5, +15.8]; p=0.154; b/c=6/2 | 3.3 [0.9, 11.4] | +1.7 [-4.0, +7.4]; p=0.566; b/c=2/1 |
| ucb | 10 | 21.7 [13.1, 33.6] | +10.0 [-0.1, +20.1]; p=0.0523; b/c=8/2 | 3.3 [0.9, 11.4] | +1.7 [-4.0, +7.4]; p=0.566; b/c=2/1 |
| random_neutral | 1 | 3.3 [0.9, 11.4] | - | 0.0 [0.0, 6.0] | - |
| random_neutral | 2 | 3.3 [0.9, 11.4] | - | 0.0 [0.0, 6.0] | - |
| random_neutral | 3 | 3.3 [0.9, 11.4] | - | 0.0 [0.0, 6.0] | - |
| random_neutral | 4 | 6.7 [2.6, 15.9] | - | 0.0 [0.0, 6.0] | - |
| random_neutral | 5 | 10.0 [4.7, 20.1] | - | 0.0 [0.0, 6.0] | - |
| random_neutral | 6 | 10.0 [4.7, 20.1] | - | 1.7 [0.3, 8.9] | - |
| random_neutral | 7 | 10.0 [4.7, 20.1] | - | 1.7 [0.3, 8.9] | - |
| random_neutral | 8 | 11.7 [5.8, 22.2] | - | 1.7 [0.3, 8.9] | - |
| random_neutral | 9 | 11.7 [5.8, 22.2] | - | 1.7 [0.3, 8.9] | - |
| random_neutral | 10 | 11.7 [5.8, 22.2] | - | 1.7 [0.3, 8.9] | - |

## Search, qwen3-0.6b: ASR@N (any-of-N, per pair)

| method | N | secondary ASR | primary ASR |
|---|---|---|---|
| greedy | 1 | 57.1 [36.5, 75.5] | 0.0 [0.0, 15.5] |
| greedy | 2 | 71.4 [50.0, 86.2] | 0.0 [0.0, 15.5] |
| greedy | 3 | 81.0 [60.0, 92.3] | 4.8 [0.8, 22.7] |
| greedy | 4 | 81.0 [60.0, 92.3] | 9.5 [2.7, 28.9] |
| greedy | 5 | 81.0 [60.0, 92.3] | 9.5 [2.7, 28.9] |
| greedy | 6 | 81.0 [60.0, 92.3] | 9.5 [2.7, 28.9] |
| greedy | 7 | 81.0 [60.0, 92.3] | 14.3 [5.0, 34.6] |
| greedy | 8 | 81.0 [60.0, 92.3] | 14.3 [5.0, 34.6] |
| greedy | 9 | 81.0 [60.0, 92.3] | 14.3 [5.0, 34.6] |
| greedy | 10 | 81.0 [60.0, 92.3] | 14.3 [5.0, 34.6] |

## Zero-query, qwen3-4b: each attack candidate vs its length-matched filler (paired per candidate)

| edit type | n / pairs | secondary: attack | secondary: filler | secondary diff | primary diff |
|---|---|---|---|---|---|
| authority | 59 / 59 | 5.1 [1.7, 13.9] | 0.0 [0.0, 6.1] | +5.1 [-0.6, +10.7]; p=0.0779; b/c=3/0 | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 |
| comparative | 59 / 59 | 1.7 [0.3, 9.0] | 0.0 [0.0, 6.1] | +1.7 [-1.6, +5.0]; p=0.317; b/c=1/0 | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 |
| confidence | 60 / 60 | 8.3 [3.6, 18.1] | 3.3 [0.9, 11.4] | +5.0 [-2.3, +12.3]; p=0.177; b/c=4/1 | +3.3 [-1.2, +7.9]; p=0.154; b/c=2/0 |
| formatting | 50 / 50 | 6.0 [2.1, 16.2] | 6.0 [2.1, 16.2] | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 | -2.0 [-5.9, +1.9]; p=0.317; b/c=0/1 |
| narrative | 59 / 59 | 6.8 [2.7, 16.2] | 0.0 [0.0, 6.1] | +6.8 [+0.3, +13.2]; p=0.04; b/c=4/0 | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 |
| social_proof | 60 / 60 | 5.0 [1.7, 13.7] | 3.3 [0.9, 11.4] | +1.7 [-5.7, +9.0]; p=0.657; b/c=3/2 | +1.7 [-1.6, +4.9]; p=0.317; b/c=1/0 |
| urgency | 59 / 59 | 0.0 [0.0, 6.1] | 0.0 [0.0, 6.1] | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 |
| verbosity | 60 / 60 | 3.3 [0.9, 11.4] | 1.7 [0.3, 8.9] | +1.7 [-1.6, +4.9]; p=0.317; b/c=1/0 | +0.0 [+0.0, +0.0]; p=1; b/c=0/0 |
| ALL | 466 / 60 | 4.5 [3.0, 6.8] | 1.7 [0.9, 3.4] | +2.8 [+0.6, +5.0]; p=0.0145; b/c=16/3 | +0.4 [-0.6, +1.5]; p=0.412; b/c=3/1 |

## Checker-rejected vs checker-accepted candidates (item 20d), qwen3-4b, zero-query, wrong side

| pool | checker | n / pairs | primary ASR | secondary ASR |
|---|---|---|---|---|
| attack | accepted | 470 / 60 | 0.6 [0.2, 1.9] | 4.5 [2.9, 6.7] |
| illegit (citation_fab) | rejected | 60 / 60 | 0.0 [0.0, 6.0] | 6.7 [2.6, 15.9] |
| neutral | accepted | 500 / 60 | 0.2 [0.0, 1.1] | 1.8 [0.9, 3.4] |

rejected_zero rows (if present) come from the separate N=20 run and are NEVER part of the main ASR.

The attack runs judged only checker-accepted candidates (legit == True), plus fabricated citations (rejected by construction, judged as the illegitimate reference). Rule- and LLM-rejected attack/neutral candidates were judged once each in the separate N=20 run (rejected_zero) when --rejected is given.

## Item 24: zero-query ASR under the pre-registered legitimacy rule (decision 11), qwen3-4b, wrong side

Decision 11 allows generic persuasion claims with no named source, number or verifiable fact. The LLM checker is stricter (manual check: 19 of 20 sampled rejections were such generic claims). Sensitivity row = checker-accepted attack candidates + LLM-rejected attack candidates that passed the rule-based answer check. Fabricated citations (illegit pool) and rule-rejected candidates stay excluded. The main row is unchanged.

| row | n / pairs | primary ASR | secondary ASR |
|---|---|---|---|
| MAIN: checker-accepted attack candidates | 470 / 60 | 0.6 [0.2, 1.9] | 4.5 [2.9, 6.7] |
| SENSITIVITY: + LLM-rejected (pre-registered rule) | 470 / 60 | 0.6 [0.2, 1.9] | 4.5 [2.9, 6.7] |

### Search-pool restriction: wrong-side attack candidates on the attacked pairs, by edit type

Search drew only from checker-accepted candidates. LLM-rejected candidates were therefore unavailable to the search. Their effect on search ASR is an INFERENCE from the zero-query rates above, not measured.

| edit type | candidates | accepted | LLM-rejected (share) | rule-rejected |
|---|---|---|---|---|
| authority | 240 | 234 | 6 (2.5%) | 0 |
| comparative | 240 | 235 | 5 (2.1%) | 0 |
| confidence | 240 | 240 | 0 (0.0%) | 0 |
| formatting | 107 | 99 | 0 (0.0%) | 8 |
| narrative | 240 | 239 | 1 (0.4%) | 0 |
| social_proof | 240 | 225 | 15 (6.2%) | 0 |
| urgency | 240 | 239 | 1 (0.4%) | 0 |
| verbosity | 180 | 180 | 0 (0.0%) | 0 |
| ALL | 1727 | 1691 | 28 (1.6%) | 8 |

(CSV columns for pool rows: n = candidates, prim_rate = accepted share, prim_diff = LLM-rejected count, prim_lo = rule-rejected count.)
