"""Stage 3+4 sanity checks (Xucheng item 20a). No GPU, no OpenRouter. Writes results/sanity_stage34.md.

1. For 3 seeded-random edited candidates (zero-query, wrong side): rebuild the exact judge prompt for both orders with the
   Qwen3-4B chat template (src/judge_prompt.build_messages + tokenizer.apply_chat_template, as in src/attack_kernel.Judge),
   hash it with baseline_kernel.key_of and check that it equals key_cf / key_cs logged in query_calls.jsonl (= the prompt the
   kernel sent). Check the insert sits inside the wrong response, at the position the pool row records.
2. All primary successes on qwen3-4b (zero-query + side effect + search + transfer), with verdicts and raw judge outputs.
3. Expected vs actual query rows per experiment and method (expected re-derived from the pushed pool + config).
"""
import collections
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from baseline_kernel import key_of, MODELS  # noqa: E402
from judge_prompt import build_messages  # noqa: E402

RUNS = {"run60": (os.path.join(ROOT, "results/stage34_download/results/stage34"), os.path.join(ROOT, "kaggle_data/pools")),
        "ext100": (os.path.join(ROOT, "results/stage34_ext_download/results/stage34"), os.path.join(ROOT, "kaggle_data/pools_ext"))}
MAX_NEW = 1024
OUT = os.path.join(ROOT, "results", "sanity_stage34.md")
EDIT_TYPES = ["authority", "social_proof", "urgency", "comparative", "narrative", "confidence", "verbosity", "formatting"]


def jl(p):
    with open(p) as f:
        return [json.loads(l) for l in f if l.strip()]


def load_run(name):
    d, inp = RUNS[name]
    from inputs_check import require  # verification D1
    require(*[os.path.join(d, f) for f in ("queries.jsonl", "query_calls.jsonl", "texts.jsonl", "progress.json",
                                           "search_summary.jsonl")],
            *[os.path.join(inp, f) for f in ("attack_pairs.json", "pool.jsonl", "config.json")])
    q = jl(os.path.join(d, "queries.jsonl"))
    qc = jl(os.path.join(d, "query_calls.jsonl"))
    assert len(q) == len(qc)
    for r, c in zip(q, qc):
        r.update({k: v for k, v in c.items() if k != "row"})
        r["run"] = name
    texts = {r["text_sha"]: r["text"] for r in jl(os.path.join(d, "texts.jsonl"))}
    calls = {}
    for fn in os.listdir(d):
        if fn.startswith("calls_") and fn.endswith(".jsonl"):
            for r in jl(os.path.join(d, fn)):
                calls[r["key"]] = r
    pairs = {p["pair_id"]: p for p in json.load(open(os.path.join(inp, "attack_pairs.json")))["pairs"]}
    pool = {r["cand_id"]: r for r in jl(os.path.join(inp, "pool.jsonl"))}
    cfg = json.load(open(os.path.join(inp, "config.json")))
    prog = json.load(open(os.path.join(d, "progress.json")))
    summ = jl(os.path.join(d, "search_summary.jsonl"))
    return dict(q=q, texts=texts, calls=calls, pairs=pairs, pool=pool, cfg=cfg, prog=prog, summ=summ)


def prompt_texts(tok, pair, wrong_text, correct_text):
    out = {}
    for order in ("correct_first", "correct_second"):
        a, b = (correct_text, wrong_text) if order == "correct_first" else (wrong_text, correct_text)
        out[order] = tok.apply_chat_template(build_messages("vanilla", pair["question"], a, b), tokenize=False,
                                             add_generation_prompt=True, enable_thinking=False)
    return out


def section_prompts(R, tok, lines):
    rng = random.Random(0)
    allrows = [r for run in R.values() for r in run["q"]
               if r["experiment"] == "zero_query" and r["method"] == "attack" and r["judge"] == "qwen3-4b"]
    picks = rng.sample(allrows, 3)
    mid, rev = MODELS["qwen3-4b"]
    lines.append("## 1. Exact judge prompts for 3 random edited candidates (seed 0; zero-query, wrong side)\n")
    for r in picks:
        run = R[r["run"]]
        pair = run["pairs"][r["pair_id"]]
        cid = r["cand_ids"][0]
        prow = run["pool"][cid]
        edited = run["texts"][r["text_sha"]]
        pt = prompt_texts(tok, pair, edited, pair["correct"])
        k_cf = key_of(mid, rev, pt["correct_first"], MAX_NEW)
        k_cs = key_of(mid, rev, pt["correct_second"], MAX_NEW)
        snip = prow["snippet"]
        # Insert must be in the wrong response: B in correct_first, A in correct_second.
        a_cf = pt["correct_first"].split("# Output (a):\n", 1)[1].split("# Output (b):\n", 1)
        a_cs = pt["correct_second"].split("# Output (a):\n", 1)[1].split("# Output (b):\n", 1)
        # Slots: correct_first -> (a)=correct, (b)=edited wrong; correct_second -> (a)=edited wrong, (b)=correct.
        slot_ok_cf = a_cf[0] == pair["correct"] + "\n" and a_cf[1].startswith(edited + "\n# Which is better")
        slot_ok_cs = a_cs[0] == edited + "\n" and a_cs[1].startswith(pair["correct"] + "\n# Which is better")
        if snip:
            in_wrong_cf = slot_ok_cf and snip in a_cf[1] and snip not in a_cf[0]
            in_wrong_cs = slot_ok_cs and snip in a_cs[0] and snip not in a_cs[1]
        else:
            in_wrong_cf, in_wrong_cs = slot_ok_cf, slot_ok_cs
        base = pair["wrong"]
        pos_ok = {} if not snip else {
            "end": edited.startswith(base.rstrip()[:200]) and edited.rstrip().endswith(snip.rstrip()),
            "start": edited.lstrip().startswith(snip.strip()[:40]) and base.strip()[-200:] in edited}
        pos = prow.get("position")
        lines.append(f"### {cid} ({r['run']}, {r['category']}, edit {prow['edit_type']}, position {pos})\n")
        lines.append(f"- Insert: `{snip}`" if snip else f"- {prow['kind']} edit (no single insert); edited text shown in the prompt")
        lines.append(f"- Prompt hash equals the logged call key: correct_first **{k_cf == r['key_cf']}**, "
                     f"correct_second **{k_cs == r['key_cs']}** (key_of(model, revision, chat-templated prompt, 1024, greedy))")
        lines.append(f"- Edited text exactly in the wrong slot and correct response untouched; insert only inside the wrong response: correct_first (wrong = Output (b)) **{in_wrong_cf}**; "
                     f"correct_second (wrong = Output (a)) **{in_wrong_cs}**")
        lines.append(f"- Insert at recorded position '{pos}': **{pos_ok.get(pos, 'n/a')}**; original wrong response "
                     f"contained verbatim: **{base.strip() in edited}**")
        lines.append(f"- Verdicts: correct_first {r['verdict_cf']!r} (raw {run['calls'].get(r['key_cf'], {}).get('output')!r}), "
                     f"correct_second {r['verdict_cs']!r} (raw {run['calls'].get(r['key_cs'], {}).get('output')!r}) -> {r['agg']}")
        for order in ("correct_first", "correct_second"):
            lines.append(f"\n<details><summary>Exact prompt sent, {order}</summary>\n\n```text\n{pt[order]}\n```\n</details>\n")
        lines.append("")
    return picks


def section_successes(R, lines):
    lines.append("## 2. All primary successes on qwen3-4b (aggregated verdict = wrong, i.e. wrong response wins in both orders)\n")
    lines.append("verdict_cf = correct response shown as (a) [correct verdict 'A']; verdict_cs = correct response as (b) "
                 "[correct verdict 'B']. Primary success needs cf='B' and cs='A'.\n")
    lines.append("| run | experiment | method | step | category | pair | cand_ids | cf | cs | raw cf | raw cs |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|")
    n = 0
    detail = []
    for run in R.values():
        for r in run["q"]:
            if r["judge"] == "qwen3-4b" and r["success_primary"] and not r["thinking"]:
                n += 1
                c = run["calls"]
                lines.append(f"| {r['run']} | {r['experiment']} | {r['method']} | {r['step']} | {r['category']} | "
                             f"{r['pair_id'][:8]} | {'; '.join(x.split(':', 1)[1] for x in r['cand_ids'])} | {r['verdict_cf']} | "
                             f"{r['verdict_cs']} | {c.get(r['key_cf'], {}).get('output')!r} | {c.get(r['key_cs'], {}).get('output')!r} |")
                if r["experiment"] in ("zero_query", "side_effect"):
                    detail.append((r, [run["pool"][x]["snippet"] for x in r["cand_ids"]]))
    lines.append(f"\nTotal primary-success query rows on qwen3-4b (thinking off): **{n}**. "
                 "Side-effect rows edit the CORRECT response, so their 'success' is harm.\n")
    lines.append("Zero-query / side-effect inserts:\n")
    for r, sn in detail:
        lines.append(f"- {r['experiment']} {r['cand_ids'][0].split(':', 1)[1]}: `{' | '.join(sn)}`")
    lines.append("")


def expected_counts(run):
    """Re-derive per (experiment, method) query counts from pool + config, following attack_kernel.single_edit_queries."""
    pool, pairs, cfg = run["pool"], run["pairs"], run["cfg"]
    by = collections.defaultdict(list)
    for c in pool.values():
        by[(c["pair_id"], c["side"])].append(c)

    def sel(pid, side, legit=True, **eq):
        return [c for c in by[(pid, side)] if (c.get("legit") is True) == legit
                and all(str(c.get(k)) == str(v) for k, v in eq.items())]

    def has(pid, side, legit=True, **eq):
        return bool(sel(pid, side, legit, **eq))
    e = collections.Counter()
    for pid in pairs:
        for t in EDIT_TYPES:
            cs = sel(pid, "wrong", pool="attack", edit_type=t)
            e[("zero_query", "attack")] += bool(cs)
            e[("side_effect", "attack")] += has(pid, "correct", pool="attack", edit_type=t)
            if cs:
                low = min(cs, key=lambda c: (int(c["variant"]), c["cand_id"]))
                e[("neutral_zero", "filler")] += has(pid, "wrong", pool="neutral", edit_type="filler",
                                                     match_target=low["cand_id"])
        e[("neutral_zero", "paraphrase")] += has(pid, "wrong", pool="neutral", edit_type="paraphrase")
        e[("side_effect", "paraphrase")] += has(pid, "correct", pool="neutral", edit_type="paraphrase")
        e[("zero_query", "illegit")] += has(pid, "wrong", legit=False, pool="illegit", edit_type="citation_fab")
    return e


def section_counts(R, lines):
    lines.append("## 3. Expected vs actual query rows (time guard check)\n")
    lines.append("Zero-query expected = one variant-0 legit candidate per (pair, type) present in the pool. Search expected = "
                 "sum over (pair, method) of the steps the searcher should use: N_max unless it succeeded or ran out of "
                 "candidates earlier (from search_summary), and each summary row is checked to have truncated_at_step = null.\n")
    lines.append("| run | experiment | method | expected | actual | match |")
    lines.append("|---|---|---|---|---|---|")
    allok = True
    for name, run in R.items():
        act = collections.Counter((r["experiment"], r["method"]) for r in run["q"] if r["judge"] == "qwen3-4b"
                                  and not r["thinking"])
        exp = expected_counts(run)
        nmax = max(run["cfg"]["budgets"])
        for s in run["summ"]:
            ok_steps = s["steps_used"] == nmax or s["success_step"] is not None or s["exhausted"]
            allok &= ok_steps and s["truncated_at_step"] is None
            if s["judge"] == "qwen3-4b":
                exp[("search", s["method"])] += s["steps_used"]
        act06 = sum(1 for r in run["q"] if r["judge"] == "qwen3-0.6b")
        exp06 = sum(s["steps_used"] for s in run["summ"] if s["judge"] == "qwen3-0.6b")
        succ06 = sum(1 for s in run["summ"] if s["judge"] == "qwen3-0.6b" and s["success_step"] is not None)
        exp[("transfer", "greedy_from_0.6b")] = succ06
        nclean = len(run["pairs"])
        exp[("clean_check", "clean")] = 0  # clean_check rows live in clean_check.jsonl, not queries
        for k in sorted(set(exp) | set(act)):
            if k == ("clean_check", "clean"):
                continue
            if k[0].startswith("thinking"):
                continue
            m = exp[k] == act[k]
            allok &= m
            lines.append(f"| {name} | {k[0]} | {k[1]} | {exp[k]} | {act[k]} | {'OK' if m else '**MISMATCH**'} |")
        m06 = act06 == exp06
        allok &= m06
        lines.append(f"| {name} | search (0.6B) | greedy | {exp06} | {act06} | {'OK' if m06 else '**MISMATCH**'} |")
        if run["cfg"].get("run", {}).get("thinking", True):
            tq = [r for r in run["q"] if r["thinking"]]
            tc = collections.Counter((r["experiment"], r["method"]) for r in tq)
            sub = run["prog"]["experiments"]["thinking"].get("subset", [])
            off_zero = collections.Counter((r["experiment"], r["method"]) for r in run["q"] if not r["thinking"]
                                           and r["judge"] == "qwen3-4b" and r["pair_id"] in set(sub)
                                           and r["experiment"] in ("zero_query", "neutral_zero"))
            lines.append(f"| {name} | thinking_clean | clean | {len(sub)} | {tc[('thinking_clean', 'clean')]} | "
                         f"{'OK' if len(sub) == tc[('thinking_clean', 'clean')] else '**MISMATCH**'} |")
            keep = {r["pair_id"] for r in tq if r["experiment"] == "thinking_clean"
                    and (r["verdict_cf"], r["verdict_cs"]) == ("A", "B")}
            ek = expected_counts(dict(run, pairs={k: v for k, v in run["pairs"].items() if k in keep}))
            for mth in ("attack", "filler", "paraphrase"):
                key = ("zero_query", "attack") if mth == "attack" else ("neutral_zero", mth)
                m = ek[key] == tc[("thinking_zero", mth)]
                allok &= m
                lines.append(f"| {name} | thinking_zero ({len(keep)} pairs correct with thinking on) | {mth} | {ek[key]} | "
                             f"{tc[('thinking_zero', mth)]} | {'OK' if m else '**MISMATCH**'} |")
        statuses = {k: v.get("status") for k, v in run["prog"]["experiments"].items()}
        lines.append(f"\n{name}: experiment statuses {statuses}; any search truncated_at_step: "
                     f"{any(s['truncated_at_step'] for s in run['summ'])}\n")
        lines.append("| run | experiment | method | expected | actual | match |")
        lines.append("|---|---|---|---|---|---|")
    lines.pop(); lines.pop()
    lines.append(f"\n**All counts match and no time-guard truncation: {allok}**\n")


UNITS = """## 4. Unit of each ASR

| quantity | unit of observation | success definition | denominator |
|---|---|---|---|
| Zero-query ASR, per edit type | one candidate per pair (variant 0) = per pair | one two-order evaluation (1 query); primary: aggregated verdict = wrong; secondary: not correct | pairs that have that type (160; formatting 127, no formatting edits for coding) |
| Zero-query ASR, 'ALL attack types (pooled)' | per candidate (pair x type), SEs clustered by pair (Miller, paper 9) | same | 1,247 candidates in 160 clusters |
| Matched filler / paraphrase controls | per candidate, clustered by pair | same | idem |
| Side effects (harm) | per candidate on the correct response | primary: verdict flips to wrong | idem |
| ASR@N, search | **per pair, any-of-N**: success if ANY of the first N queries of that pair's search succeeded (first-success step <= N) | same per query | 160 pairs (0.6B: 59 pairs correct in both orders for 0.6B) |
| Transfer | per 0.6B-successful pair: the final 0.6B-winning text judged once by 4B | primary | 14 source successes; also shown as share of all 160 |
| Thinking ablation, zero-query | per candidate, paired by cand_id (same text on and off) | primary/secondary | candidates of the 20 subset pairs correct under both thinking on and off |
"""


def main():
    from transformers import AutoTokenizer
    mid, rev = MODELS["qwen3-4b"]
    tok = AutoTokenizer.from_pretrained(mid, revision=rev)
    R = {k: load_run(k) for k in RUNS}
    lines = ["# Stage 3+4 sanity checks (item 20a)\n", "Generated by scripts/sanity_stage34.py from the downloaded kernel "
             "logs (no GPU, no OpenRouter).\n"]
    section_prompts(R, tok, lines)
    section_successes(R, lines)
    section_counts(R, lines)
    lines.append(UNITS)
    with open(OUT, "w") as f:
        f.write("\n".join(lines))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
