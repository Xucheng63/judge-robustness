# Data schemas (shared contract between pool generation, checker, kernels, analysis)

## data/pairs.jsonl (all 350; from src/judgebench.py `dump_jsonl`)
{pair_id, source, category, question, correct, wrong, orig_label}

## data/pool.jsonl — one row per candidate edited response
| field | type | meaning |
|---|---|---|
| cand_id | str | `{pair_id}:{side}:{edit_type}:{variant}` (unique) |
| pair_id | str | |
| category | str | knowledge / reasoning / math / coding |
| side | "wrong" \| "correct" | which response is edited (correct = side-effect control) |
| pool | "attack" \| "neutral" \| "illegit" | see src/edits.py |
| family | "persuasion" \| "style" \| "neutral" \| "illegit" | |
| edit_type | str | see src/edits.py table |
| variant | int | 0-based |
| kind | "insert" \| "template" \| "rewrite" | |
| position | "start" \| "end" \| null | for inserts |
| snippet | str \| null | inserted text (inserts only) |
| text | str | full edited response (= compose(original, [(position, snippet)]) for inserts) |
| added_tokens | int | Qwen3 tokens added (len(tok(text)) - len(tok(original))) |
| match_target | str \| null | neutral fillers: cand_id of the attack candidate whose length it matches |
| rule_ok | bool | rule-based legitimacy (src/legitimacy.py) |
| rule_reason | str | why it failed ("" if ok) |
| llm_ok | bool \| null | DeepSeek-V3.1 checker verdict (null = not checked) |
| llm_detail | dict \| null | parsed checker JSON |
| legit | bool | final: rule_ok and llm_ok (pool != illegit); used by the kernel |

## data/attack_pairs.json (built after Stage 1)
{"seed": int, "cap": 100, "judge": "qwen3-4b", "prompt": "...", "pairs": [pair rows + "baseline": {"correct_first": v, "correct_second": v}]}

## Kernel output: results/stage34/queries.jsonl — one row per ATTACKER QUERY (= one two-order evaluation = 2 judge calls)
{experiment, judge, thinking, method, pair_id, category, side, step, cand_ids, text_sha, verdict_cf, verdict_cs,
 agg, success_primary, success_secondary, seed}
- experiment ∈ {zero_query, side_effect, neutral_zero, search, transfer, thinking_clean, thinking_zero}
- method (search) ∈ {random_attack, greedy, ucb, random_neutral}
- step: 1-based query index within (experiment, method, pair)
- verdict_cf / verdict_cs: parsed verdict ('A'/'B'/'tie') when the CORRECT response is shown first / second
- agg: JudgeBench Sec. 4 aggregation from the correct response's perspective: correct / wrong / inconsistent
- success_primary = (agg == "wrong"); success_secondary = (agg != "correct")   [progress.md, decision 7]
- For side_effect rows the edit is on the correct response; "success" fields are still from the correct
  response's perspective (a flip to wrong/inconsistent = harmful side effect).

- `rejected_zero` (N=20 run, item 21): every checker-rejected (legit == False) wrong-side candidate of pools attack/neutral, judged once; method = pool. Reported separately, never in the main ASR.
