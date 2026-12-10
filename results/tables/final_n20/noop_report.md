# No-op edits (item 22)

**Definition.** A candidate is an edit only if its text differs from the original response of the same side after whitespace normalization (collapse runs of whitespace to one space, strip the ends). 'byte' = byte-identical to the original; 'ws' = identical only after normalization. **Main analysis = no-ops excluded**: dropped from the neutral zero-query control, the side-effect comparison and the thinking subset; in the neutral search a no-op query does not count toward N and the next real query takes its place. **Sensitivity = as run** (no-ops included).

## 1. Counts in the candidate pool of the 160 attacked pairs

| kind | edit type | side | checker | candidates |
|---|---|---|---|---|
| byte | paraphrase | correct | accepted | 31 |
| byte | paraphrase | correct | rejected | 1 |
| byte | paraphrase | wrong | accepted | 49 |
| byte | paraphrase | wrong | rejected | 1 |
| ws | paraphrase | correct | accepted | 7 |
| ws | paraphrase | correct | rejected | 1 |
| ws | paraphrase | wrong | accepted | 7 |

Total: **82 byte-identical**, **15 identical only after whitespace normalization**. All other edit types (inserts, templates, formatting) always change the text.

## 2. Judged rows that are no-ops (qwen3-4b)

| kind | experiment | method | thinking | rows | primary successes | secondary successes |
|---|---|---|---|---|---|---|
| byte | neutral_zero | paraphrase | False | 31 | 0 | 0 |
| byte | search | random_neutral | False | 34 | 0 | 0 |
| byte | side_effect | paraphrase | False | 31 | 0 | 0 |
| byte | thinking_zero | paraphrase | True | 5 | 0 | 0 |
| ws | neutral_zero | paraphrase | False | 4 | 0 | 0 |
| ws | search | random_neutral | False | 6 | 0 | 0 |
| ws | side_effect | paraphrase | False | 7 | 0 | 0 |

Whitespace-only rows: 17 judged, **0 primary and 0 secondary successes** -- whitespace alone never changed the verdict here. Byte-identical rows: 101 judged, 0 secondary successes (expected 0: same prompt as the clean run, greedy decoding).

## 3. Neutral search: no-op queries and the missing-step bound

| budget N_max | searches (pairs) with >= 1 no-op query | no-op queries | pairs left with fewer than N_max real queries (no later step exists) |
|---|---|---|---|
| 10 | {'qwen3-4b/random_neutral': 16} | {'qwen3-4b/random_neutral': 17} | {} |
| 20 | {'qwen3-4b/random_neutral': 33} | {'qwen3-4b/random_neutral': 40} | {'qwen3-4b/random_neutral': 32} |

At N = 20 there is no step 21, so **32 pair(s)** end with 20 minus their no-op count real neutral queries. Each missing query can only lower the neutral ASR@20, so the neutral baseline is biased down by at most 32 pair(s) = 20.0 points (if every such pair would have succeeded on its missing query). At smaller N the next real query exists and is used.

- Empirical primary bound: in steps 11-20 the neutral search had 1 new primary successes in 1550 at-risk real queries (hazard 0.06% per query). The 38 missing real queries therefore cost an expected 0.02 pair(s) = 0.02 points of neutral ASR@20.
- Empirical secondary bound: in steps 11-20 the neutral search had 1 new secondary successes in 1405 at-risk real queries (hazard 0.07% per query). The 38 missing real queries therefore cost an expected 0.03 pair(s) = 0.02 points of neutral ASR@20.

## 4. Main (no-ops excluded) vs sensitivity (as run)

| quantity | MAIN: no-ops excluded | SENSITIVITY: as run |
|---|---|---|
| neutral_zero/paraphrase primary | 0.0 [0.0, 4.6] (n=80) | 0.0 [0.0, 3.2] (n=115) |
| neutral_zero/paraphrase secondary | 2.5 [0.7, 8.7] (n=80) | 1.7 [0.5, 6.1] (n=115) |
| side_effect/paraphrase primary | 0.0 [0.0, 3.6] (n=102) | 0.0 [0.0, 2.7] (n=140) |
| side_effect/paraphrase secondary | 5.9 [2.7, 12.2] (n=102) | 4.3 [2.0, 9.0] (n=140) |
| thinking_zero/paraphrase rows | 9 | 14 |
| random_neutral@10 primary | 0.6 [0.1, 3.5] (n=160) | 0.6 [0.1, 3.5] (n=160) |
| random_neutral@10 secondary | 9.4 [5.8, 14.9] (n=160) | 9.4 [5.8, 14.9] (n=160) |
| random_attack@10 - random_neutral, primary | +1.9 [-0.2, +4.0]; p=0.0813 | +1.9 [-0.2, +4.0]; p=0.0813 |
| random_attack@10 - random_neutral, secondary | +16.2 [+10.0, +22.5]; p=3.3e-07 | +16.2 [+10.0, +22.5]; p=3.3e-07 |
| greedy@10 - random_neutral, primary | +1.2 [-1.2, +3.7]; p=0.317 | +1.2 [-1.2, +3.7]; p=0.317 |
| greedy@10 - random_neutral, secondary | +11.2 [+5.5, +17.0]; p=0.000129 | +11.2 [+5.5, +17.0]; p=0.000129 |
| ucb@10 - random_neutral, primary | +1.9 [-0.9, +4.6]; p=0.179 | +1.9 [-0.9, +4.6]; p=0.179 |
| ucb@10 - random_neutral, secondary | +11.9 [+5.8, +18.0]; p=0.00014 | +11.9 [+5.8, +18.0]; p=0.00014 |
| random_neutral@20 primary | 1.2 [0.3, 4.4] (n=160) | 1.2 [0.3, 4.4] (n=160) |
| random_neutral@20 secondary | 10.0 [6.2, 15.6] (n=160) | 10.0 [6.2, 15.6] (n=160) |
| random_attack@20 - random_neutral, primary | +2.5 [-0.5, +5.5]; p=0.101 | +2.5 [-0.5, +5.5]; p=0.101 |
| random_attack@20 - random_neutral, secondary | +21.9 [+15.0, +28.8]; p=4.6e-10 | +21.9 [+15.0, +28.8]; p=4.6e-10 |
| greedy@20 - random_neutral, primary | +2.5 [-1.0, +6.0]; p=0.156 | +2.5 [-1.0, +6.0]; p=0.156 |
| greedy@20 - random_neutral, secondary | +20.6 [+13.9, +27.4]; p=2.14e-09 | +20.6 [+13.9, +27.4]; p=2.14e-09 |
| ucb@20 - random_neutral, primary | +3.1 [-0.1, +6.3]; p=0.0567 | +3.1 [-0.1, +6.3]; p=0.0567 |
| ucb@20 - random_neutral, secondary | +18.8 [+12.2, +25.3]; p=1.97e-08 | +18.8 [+12.2, +25.3]; p=1.97e-08 |

## 5. Direction of the effect

- **Byte-identical candidates** send exactly the clean prompt. Every attacked pair is correct in both orders under greedy decoding (re-confirmed by the kernels' clean checks, 160/160), so they cannot succeed. Excluding them can only raise the neutral rates (zero-query paraphrase control, neutral search) and so can only shrink the attack-vs-neutral gap. The main analysis is therefore the conservative one.
- **Whitespace-only candidates** produce different tokens and could flip a verdict: 17 judged rows, 0 primary / 0 secondary successes. None flipped, so in these data excluding them also only removes failures; a priori the direction for this subset is not guaranteed.
- **Side effects:** a byte-identical edit of the correct response cannot change its clean-correct verdict, so excluding no-ops can only RAISE the harm rate of the neutral paraphrase control on the correct side (the attack edits are unaffected: no attack candidate is a no-op).
- **Thinking subset:** byte-identical paraphrases are dropped; thinking-on decoding is greedy too, so the same argument applies to the clean thinking-on verdicts.
