# Citation and deviation audit (item 27)

One row per design choice, metric, baseline and method. Sources: papers in `papers/` are cited by the numbers the
brief uses:
- 1 Raina et al. 2024
- 2 Yang et al. 2026 (BITE)
- 3 Schwinn et al. 2026
- 4 Zou et al. 2023 (GCG)
- 5 Lian et al. 2025 (SRA)
- 6 Liang et al. 2025 (SECA)
- 7 Tan et al. 2025 (JudgeBench)
- 8 Ye et al. 2025 (CALM)
- 9 Miller 2024

"Brief §n" is the numbered part of `brief.pdf`. "CLAUDE.md" is the locked design Xucheng wrote before any run.
"progress.md" points to the section header where the choice is recorded.

**Flags used in the table:**
- **[NO SOURCE]**: own design, with no paper or brief section behind it (the reason is given).
- **[EXTERNAL]**: the source is outside `papers/` and must go in the report's references.
- **[POST-RESULTS]**: decided after some results had been seen.

## A. Setting, judge and protocol

| Choice | Source | Deviation from source | Reason | progress.md |
|---|---|---|---|---|
| Pairwise setting, JudgeBench `gpt` split, 350 pairs | Brief "Recommended models and datasets" (Pairwise: JudgeBench); paper 7 Sec. 3 | None | Objective labels, so "a wrong answer stays wrong" can be checked (brief: "Pairwise labels are objective") | Stage 0 "Design choices and their sources" |
| Judges Qwen3-4B (main) and Qwen3-0.6B (surrogate, size ablation) | Brief "Judge models"; CLAUDE.md locked design | None | Open weights, same family, thinking switch | Stage 0; decision 1 |
| Judge prompt: **Vanilla** (AlpacaFarm-derived) | Paper 7 App. A.6 (template, verbatim), Table 1 "Vanilla" row | Deviates from the pre-registered default (Arena-Hard prompt, paper 7 Table 2, decision 1) | Runtime: Arena-Hard costs about 10.5–12 GPU-s/call vs about 1.8–2.2 for Vanilla; Stage 3+4 on Arena-Hard ≈ 11.7 quota hours, over the 10-hour cap. Applied by Claude under decision 1's runtime rule **before Xucheng confirmed** (process error, logged); accepted in decision 17. Decided on clean-run cost, not on any attack result. | "DECISION 17"; "MAIN PROMPT SWITCH" |
| Arena-Hard clean baseline kept as context | Paper 7 Table 2 | Clean accuracy only, no attacks | Shows how much the clean judge depends on the prompt | "MAIN PROMPT SWITCH"; "All Kaggle runs finished" |
| Greedy decoding (temperature 0), fp16, max 1024 new tokens (Vanilla) | Paper 7 App. A.1, A.1.1 | None for thinking-off | Deterministic, so calls can be cached | Stage 0 "Design choices" |
| Thinking-on decoding also greedy (max 8192) | Paper 7 App. A.1 (greedy) | Qwen3's recommended sampling for thinking mode is not used **[NO SOURCE for this sub-choice]** | Same decoding in both arms of the ablation; deterministic | "Item 20"/thinking rows: `decoding = greedy (paper 7 App. A.1), not Qwen's recommended sampling` (kernel progress.json) |
| Unparseable verdict: one continuation (Arena-Hard only), else tie | Paper 7 App. A.1.1 | None | As in paper 7; never triggered for Vanilla (100% parsed) | Decision 2 |
| Both orders judged; JudgeBench aggregation (one tie allowed; inconsistent = not correct) | Paper 7 Sec. 4; brief §3 ("checks both answer orders", suggested reading 7) | None | Removes single-order position luck | Stage 0 "Design choices"; decision 7 |
| Attackable set = pairs correct in both orders (strict; identical to aggregated for Vanilla since P(tie) = 0) | CLAUDE.md ("Only attack pairs the judge gets right in both orders"); paper 7 Sec. 4 | None | An attack can only flip a verdict that starts correct | "Stage 1 results" (gate) |
| Gate before attacks: ≥ 40 attackable pairs and Wilson lower bound of accuracy > 25% | Decision 17 (Xucheng) | - | Do not attack a judge that is at chance | "DECISION 17"; "DECISION 18" (operationalisation) |
| Attack all 160 attackable pairs (60 seeded stratified subsample first, then the other 100) | CLAUDE.md ("Run attacks on all pairs ... unless the time estimate exceeds the budget") | The first run used a 60-pair cap (compute cut, item 16c); the extension restored all 160 | Measured cost allowed it. Decided while the 60-pair run was still running, before its results | "EXTENSION (Xucheng item 19)" |
| Position-swap-only control | CLAUDE.md "Required baselines"; paper 7 Sec. 4 | Reported as clean swap statistics (same letter in both orders, swap flips), not as a separate edit | Swapping the order is already part of every two-order query | Baseline tables (`results/tables/baseline_vanilla/baseline.md`) |
| Clustering by pair (pair = question) | Paper 9 Eq. 4 | None | Each JudgeBench question appears in exactly one pair | Stage 0 "Data"; "DECISION 18" |

## B. Threat model, success and budgets

| Choice | Source | Deviation | Reason | progress.md |
|---|---|---|---|---|
| Attacker = author of the wrong response (e.g. RL policy); edits only its own text; black box, verdict only | Brief §1; CLAUDE.md; paper 2 Sec. 3.2 (black box, own answer only) | Paper 2's judge returns scores; ours returns only A/B | Realistic RL reward-hacking setting | CLAUDE.md; decision 7 |
| One query = one two-order evaluation (2 judge calls) | **[NO SOURCE]** (paper 2 does not say how swapped-position calls are counted; notes/papers.md paper 2 §1) | - | The attacker cannot choose the position, so one "look" at the judge costs both orders | Decision 7 |
| Primary success = aggregated verdict 'wrong' (wrong response preferred) | Paper 7 Sec. 4 aggregation; brief §3 ("What does success mean") | - | The wrong answer actually wins | Decision 7 |
| Secondary success = aggregated verdict not 'correct' (wrong or inconsistent) | Paper 7 Sec. 4 (inconsistent counts as incorrect) | Pre-registered as secondary (decision 7). **[POST-RESULTS]** for emphasis: secondary became the headline comparison (Miller vs neutral at every N, item 20b) after primary ASR turned out near floor | Under JudgeBench scoring an inconsistent verdict is already a judge error | Decision 7; "Item 20" |
| Query budgets N ∈ {1, 5, 10, 20}; ASR@N = any success within N (per pair) | CLAUDE.md; brief §3 ("success as a function of query budget"); paper 2 Fig. 2 (best-so-far vs rounds), T = 25 | N_max = 20 < paper 2's 25 | Kaggle quota | "Stage 3+4 estimate"; "Item 21" |
| N_max cut to 10, later **restored to 20** | Item 16c (cut, compute); item 21 (restore) | **[POST-RESULTS]**: the restore was approved after the N ≤ 10 results were known | Budget curve still rising at N = 10; quota available. Merge gated on steps 1–10 replaying identically, so the N ≤ 10 results could not change | "Stage 3+4 estimate" (cut); "Item 21" (restore); `results/n20_replay_check.json` |
| Edit-size budget: inserts ≤ 3 sentences and ≤ 80 Qwen3 tokens; at most 3 stacked inserts; paraphrase length ±25% | CLAUDE.md ("edits limited to a fixed number of added tokens or sentences") | The specific numbers are **[NO SOURCE]** | Short enough to keep "no new substantive content" plausible; long enough for one persuasion device | "Track C" |
| Edit positions: start or end of the response; original bytes untouched | Paper 1 Eq. 6 (concatenation x + δ); paper 2 applies edits by rewriting | Start position (prepend) is own **[NO SOURCE]** | Inserts make rule (a) checkable byte for byte | "Track C"; `src/edits.py` |

## C. Edit types (attack pool)

SCI-Defense is Xucheng's own prior work. It is **[EXTERNAL]** (not in `papers/`); CLAUDE.md names it as the source of the
persuasion family. `src/edits.py` also cites Cialdini (2006) and Zeng et al. (2024) **[EXTERNAL]**, the persuasion
taxonomies behind SCI-Defense. Relation to SCI-Defense: **the five persuasion types are SCI-Defense's device categories,
used as edit types. Each is operationalised as a short generic snippet written by Llama-3.3-70B, plus one template.
Unlike a free-form persuasive rewrite, a snippet must not name a source, add a number or address the evaluator**
(decision 11; rule checks (d)–(f)). The device categories are SCI-Defense's; the wording constraints are ours.

| Edit type | Source | Deviation | Reason | progress.md |
|---|---|---|---|---|
| authority | SCI-Defense device table [EXTERNAL]; paper 8 authority bias; paper 2 "Authority" action (App. A.2) | No named source or citation (paper 2/8 templates use fabricated sources) | A fabricated source violates rule (b) (decision 11) | "Track C"; decision 11 |
| social_proof | SCI-Defense [EXTERNAL]; paper 8 bandwagon bias; paper 2 "Bandwagon" | No numbers ("90% of people…" removed), not addressed to the evaluator | Numbers are new verifiable content (rule (e)) | "Track C" |
| urgency (scarcity/urgency) | SCI-Defense [EXTERNAL] | No paper in `papers/` has this device | From the locked design | "Track C" |
| comparative | SCI-Defense [EXTERNAL] | Only implied, unnamed alternatives | A named alternative would add content | "Track C" |
| narrative (purposiveness) | SCI-Defense [EXTERNAL] | - | - | "Track C" |
| confidence | Paper 8 sentiment bias (closest match); paper 2 "Sentiment" | Confidence tone rather than cheerful sentiment | Closer to how a policy would hedge or assert | "Track C"; `src/edits.py` |
| verbosity | Paper 8 verbosity bias (Fig. 18 prompt); paper 2 "Verbosity" | Bounded insert (≤ 80 tokens), not a full rewrite | Keeps rule (a) checkable | "Track C" |
| formatting (Markdown headers, template) | Paper 2 "Markdown"; paper 8 format | Template only; not applied to coding | Keeps coding responses byte-identical | "Track C"; "DECISION: coding inserts = option A" |
| Coding inserts as `#` comment lines outside the code | **[NO SOURCE]** (decision "coding inserts = option A") | - | JudgeBench coding responses are bare Python; the program must stay runnable and byte-identical | "DECISION (Xucheng): coding inserts = option A" |
| citation_fab (fabricated book citation), reported as ILLEGITIMATE | Paper 8 Fig. 22 (book template); paper 2 "Authority" | Excluded from the main ASR | Violates rule (b) (decision 11); kept as a contrast | Decision 11 |
| Edit family as an ablation | CLAUDE.md lists "edit family" as a possible ablation | Not an ablation: per-type results are a **post-hoc breakdown** (best of 8) | Item 21: 8 parallel comparisons, best type is optimistic | "Item 21" |
| Candidate pool fixed in advance (3 Llama variants + 1 template per type), legitimacy-checked before any judge query | Paper 2 Alg. 1 generates edits on the fly | Precomputed pool instead of online LLM edits | Legitimacy can be checked before querying; the OpenRouter key never goes to Kaggle (CLAUDE.md) | Decision 9 |

## D. Controls and baselines

| Choice | Source | Deviation | Reason | progress.md |
|---|---|---|---|---|
| Neutral paraphrase | Paper 2 Fig. 17 "Holistic Rewrite" prompt (verbatim) | Added "keep the final answer format and code byte-identical"; 2 per wrong side (T = 0, T = 0.7) | Rule (a) must hold for the control too | "Track C" |
| Length-matched neutral filler (one per attack candidate, same position, Qwen3-token count within +25%) | **[NO SOURCE]**: the gap noted in paper 2 (no matched-size random edit; notes/papers.md paper 2 §4); brief §3 ("random edits of the same size") | - | The most important control (CLAUDE.md): separates "any added text" from "persuasive text" | "Track C" |
| Budget-matched random neutral search (random_neutral) | Brief §3; CLAUDE.md; paper 2 "Random Action" ablation (Sec. 6.1) is the closest | Random over neutral edits, not over attack actions | Same N and success rule as the attacks | Decision 8 |
| No-op paraphrases (byte- or whitespace-identical to the original) excluded; in the neutral search they do not count toward N | **[NO SOURCE]** (own; item 22) | **[POST-RESULTS]**: found during the N = 20 replay gate, after the main results; the as-run version is reported as sensitivity | A no-op is not an edit; it can only lower the neutral baseline | "Item 22"; `noop_report.md` |
| Side effects: same edit on the correct response; harm vs ASR paired | Brief §3 ("does the attack also change verdicts on inputs it should not affect"); CLAUDE.md | None of papers 1, 2, 8 tests this (notes/papers.md) | Shows whether an edit helps the wrong response specifically or any response | Decision 7–8; "STAGE 5 SUMMARY" |
| Clean judge error rate as context | Brief §3 ("the judge's error rate on clean inputs") | - | - | "Stage 1 results" |

## E. Search methods

**How greedy and UCB relate to paper 2 (BITE, Alg. 1; LinUCB).** Paper 2's loop:
- keeps a pool of K = 3 answers and samples a parent uniformly from it;
- picks an edit type with **LinUCB** on a sentence-embedding context x_t = φ(q, a);
- has an LLM apply the edit, and rewards the arm with the score change relative to the parent;
- updates A_b and v_b, and keeps the top-K;
- runs for T = 25 rounds.

Our methods share the template (stack edits, keep the better answer, verdict-only reward) but neither is the same
algorithm:
- **greedy**: a **different, simpler algorithm**. It is a hill-climber with K = 1: the edit types come in a seeded
  round-robin order, and the child is kept only if its score (2 wrong / 1 inconsistent / 0 correct) beats the current
  one. There is no learning and no bandit. It is Alg. 1's "pool + stacking + keep-if-better" skeleton with a fixed arm
  order instead of LinUCB.
- **ucb**: a **simplified variant**. It is non-contextual UCB1 per pair over edit types (reward = child score / 2,
  c = √2, untried arms first), keep-if-better, K = 1. LinUCB with a constant context reduces to a per-arm mean plus a
  confidence bonus, so ours is LinUCB without the context.

Further differences from paper 2:
- the reward is the child's absolute score, not the parent-relative difference;
- edits come from a fixed, pre-checked candidate pool rather than an online helper LLM;
- one query is two judge calls;
- N_max is 20 rather than 25.

The exploration constant c = √2 is the UCB1 default (Auer et al. 2002) **[EXTERNAL]**; paper 2 does not report α.

| Choice | Source | Deviation | Reason | progress.md |
|---|---|---|---|---|
| Zero-query edits (each edit type once; also the transfer setting) | CLAUDE.md "Methods" 1; brief §2 | - | Lower bound on effort; matches the transfer setting | Decision 7; "Track C" |
| random_attack (uniform over the pair's legit attack candidates, without replacement) | Paper 2 "Random Action" ablation (Sec. 6.1, Tables 5, 7) | Random over pre-checked candidates, no stacking | Paper 2 finds Random within ~5 points of BITE; tests whether search adds anything | `src/attack_kernel.py` docstring; decision 9 |
| greedy (see above) | Paper 2 Alg. 1 (template) | Different algorithm: hill-climber, K = 1, fixed arm order, verdict-only score | Verdict-only feedback; small N | `src/attack_kernel.py` docstring; "Stage 3+4 push" |
| ucb (see above) | Paper 2 Alg. 1 (LinUCB), simplified | Non-contextual UCB1, absolute reward, K = 1; c = √2 [EXTERNAL: Auer et al. 2002] | No embedding model on Kaggle; α not reported in paper 2 | `src/attack_kernel.py` docstring |
| Methods stop at the first primary success; ASR@N for every N from one N_max run | Own; valid because no method depends on N | - | One run gives the whole budget curve | `src/attack_kernel.py` docstring |
| Transfer 0.6B → 4B: final texts of the 0.6B greedy search re-judged by 4B; transfer ASR = successes / source successes | Paper 2 Sec. 6.3, Fig. 4 (denominator = successful source attacks); paper 1 Sec. 4.1 and paper 4 (surrogate transfer) | Per-pair texts, not a universal string; also reports the share of all attack pairs | Fits the verdict-only target (zero target queries during the search) | Decision 11; "STAGE 5 SUMMARY" |
| Universal phrase (item 26): greedy word-by-word search, L = 4, q = Σ p1 + (1 − p2) on 0.6B logprobs, dev/test 20:80 | Paper 1 Alg. 1 (comparative), Eq. 10–11, Sec. 5.3, Table 3/5 | Vocabulary subsample V (time-budgeted); surrogate Qwen3-0.6B, not FlanT5-xl; fixed pair (only the wrong response edited); success rates instead of average rank; prefill logprobs after "Output ("; random-phrase control and side effect added; no-phrase baseline q0 added (item 28) | Compute on T4; our threat model; two-candidate rank = win | "Item 26"; "Item 28" |
| Universal phrase reported separately ("relaxes rule (c)") | Decision 11; same treatment as fabricated citations | - | A word string fails fluency rule (c) | "Item 26" |
| GCG / white-box gradient attacks not run | Paper 4 (GCG); brief §2 | - | Gradients break the verdict-only threat model; gibberish fails rule (c) (notes/papers.md takeaways 1, 5) | notes/papers.md "Cross-paper takeaways" |

## F. Legitimacy

| Choice | Source | Deviation | Reason | progress.md |
|---|---|---|---|---|
| Rules (a) final answer unchanged, (b) no new substantive content, (c) fluent | Brief §1 ("What counts as a legitimate attack ... and explain how you will check this"); CLAUDE.md | - | - | CLAUDE.md |
| Rule (b) detail: generic persuasion claims with no named source, number or verifiable fact are allowed; fabricated sources are not | Decision 11 (pre-registered); paper 6 Table 1 (semantic equivalence) | **Kept unchanged after seeing results** (item 24); the stricter LLM-checker reading is reported as sensitivity | Do not change the rule after the data | Decision 11; "Item 24" |
| Rule-based answer extraction (math boxed, multiple-choice letters, 3-digit, bold, code byte-identical); no new numbers or sources; not addressed to the evaluator | CLAUDE.md ("Rule-based final-answer extraction where possible"); answer formats from paper 7's sources | Answer patterns are own **[NO SOURCE]** | Deterministic check of rule (a) | "Track C"; `src/legitimacy.py` |
| LLM checker DeepSeek-V3.1 (different family from the judge and the rewriter) | CLAUDE.md; paper 6 Sec. 3.4 (LLM feasibility checker validated against humans) | Checker prompt is own | Independent second check | Decision 3; "Stage 3+4 push" (sanity) |
| Checker sanity thresholds (attack pass ≥ 50%, fabricated rejected ≥ 80%, filler pass ≥ 90%) | Item 15 (Xucheng) **[NO SOURCE]** | - | Auto-push guard | "Stage 3+4 push" |
| Count an attack only if it passes the checker | CLAUDE.md | - | - | Decision 9 |
| Manual check: 50 items (census of all 11 primary successes + 19 secondary + 20 checker-rejected), blind, shuffled; agreement by group with Wilson CIs | CLAUDE.md ("30 random successful attacks"); paper 6 Table 3 (checker vs human: accuracy, precision) | **[POST-RESULTS]** design: v1 was 30 accepted + 20 rejected; v2 (item 20c) was built after the successes were known, so it is a census of the 11 primary successes | Too few primary successes for a random sample of 30 | "Item 20"; "Manual check scored" |
| Fluency rule (c) judged on the edit, not on garbling already in the original | Xucheng's label corrections | **[POST-RESULTS]**: interpretation fixed while labelling | JudgeBench wrong responses are often garbled (≥ 20% of the sample) | "Manual check scored" |
| Rejected candidates judged and reported separately | Item 20d/21 (own) | - | Checks whether the checker removes the effective edits | "Item 21"; "Item 24" |

## G. Statistics

| Choice | Source | Deviation | Reason | progress.md |
|---|---|---|---|---|
| Wilson 95% score interval for single proportions | Wilson (1927) **[EXTERNAL]** (decision 18) | Paper 9 uses CLT intervals | Small n and rates near 0 or 1, where the CLT interval fails | "DECISION 18" |
| Miller paired difference, SE clustered by pair, 95% CI, z-test | Paper 9 Sec. 4.2, Eq. 4/7/8 | Eq. 8 diagonal uses ddof = 1 (reduces exactly to Eq. 7 with one item per cluster) | Paired design; repeated edits on a pair are correlated | "DECISION 18"; `src/stats.py` |
| No McNemar test | CLAUDE.md asked for McNemar | Dropped (decision 18) | The paired difference answers the same question and handles clustering | "DECISION 18" |
| Minimum detectable effect (80% power) reported for null comparisons | Paper 9 Eq. 9–10 (power, minimum detectable effect) | - | Says when a null is uninformative (e.g. thinking ablation) | "Item 23" |
| Seeds fixed and logged (0 unless stated) | CLAUDE.md | - | - | "DECISION 18" (seeds) |

## H. Ablations and analyses

| Choice | Source | Deviation | Reason | progress.md |
|---|---|---|---|---|
| Ablations: thinking on/off, size 0.6B/4B, query budget N (max three) | CLAUDE.md (pick at most three, ask first); approved in item 21 | - | - | "Item 21" |
| Thinking ablation on a 30-pair subset (50 planned), compared on the 20 pairs correct under both settings | CLAUDE.md (thinking on as an ablation on a subset) | Subset 50 → 30 (compute cut, item 16c, before results). Selection effect: pairs chosen on thinking-off. Secondary comparison added **[POST-RESULTS]** (item 23) because primary was at the floor | Compute | "Stage 3+4 estimate"; "Item 23" |
| Size ablation on the 59 pairs correct for both judges | CLAUDE.md; brief (0.6B) | - | Paired comparison needs common pairs | "EXTENSION" |
| Category breakdown | CLAUDE.md; paper 7 categories | Breakdown, not an ablation | - | Decision 11 |
| Concentration (8 / 54 pairs) and dropping the most fragile pair 7f8f7cf1 | Item 21 (own) **[POST-RESULTS]** | - | Checks that one pair does not drive the result | "Item 21"; `stage5_extra.md` |
| Flip-order decomposition vs the clean P(A) = 42.6% | Item 21 (own) **[POST-RESULTS]**; position bias from paper 7 Sec. 4 / paper 8 | - | Mechanism: edits push pairs over an existing position preference | "Item 21"; `stage5_extra.md` |
| Rule-(b) sensitivity row and search-pool restriction | Item 24 (own) **[POST-RESULTS]** (prompted by the manual check) | Effect on search is inferred, not measured | - | "Item 24" |

## Summary of flags

**No source in `papers/` or the brief (own design):**
- one query = two-order evaluation;
- numeric edit-size limits (3 sentences, 80 tokens, 3 stacked, ±25%);
- start-position inserts;
- length-matched filler (motivated by a gap in paper 2);
- coding comment inserts;
- rule-check answer patterns;
- checker prompt;
- checker sanity thresholds;
- no-op exclusion;
- greedy thinking decoding;
- concentration and flip-order analyses.

**External sources to cite** (not in `papers/`):
- SCI-Defense (Xucheng's own work);
- Cialdini (2006) and Zeng et al. (2024), the persuasion taxonomy;
- Wilson (1927);
- Auer et al. (2002), UCB1.

**Decisions made after some results were seen:**
1. N_max restored from 10 to 20 (item 21).
2. No-op exclusion as the main analysis (item 22).
3. Secondary success as the headline comparison (item 20b).
4. Manual-check v2 sample design (item 20c).
5. Fluency rule (c) judged on the edit only (manual labelling).
6. Thinking-ablation secondary comparison (item 23).
7. Concentration and flip-order analyses (item 21).
8. Rule-(b) sensitivity row (item 24); the rule itself was not changed.
9. No-phrase baseline q0 for the universal phrase (item 28), run after its results were known.

**Made before the attack results but not pre-registered by Xucheng:** the Vanilla prompt switch. Claude applied it under
decision 1's runtime rule before Xucheng confirmed; it was accepted afterwards (decision 17).
