"""Item 26: appendix tables A6 for the universal-phrase transfer attack (paper 1). No GPU, no API calls.

Reads results/universal/{queries.jsonl, texts.jsonl, phrase.json, search_steps.jsonl} (from
scripts/poll_kaggle_universal.sh) and data/pairs.jsonl. Writes results/tables/universal/A6.md and A6_*.csv.

All results here RELAX legitimacy rule (c) (fluency): a learned or random word string is not fluent text, so these
rows are reported separately, never in the main ASR (same treatment as fabricated citations).

Statistics (decision 18): single rates Wilson 95% (clusters = pairs noted when rows > pairs); differences Miller
(paper 9) paired difference clustered by pair, 95% CI, two-sided z-test. Learned vs random: per pair, the learned
phrase outcome vs the MEAN outcome over the 5 random phrases on the same pair (one observation per pair).

Usage: python scripts/analyze_universal.py [--in results/universal] [--out results/tables/universal]
"""
import argparse
import csv
import json
import os
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from stats import paired, proportion  # noqa: E402
from legitimacy import rule_check  # noqa: E402

M = "decision18"


def pct(r):
    return f"{100 * r['rate']:.1f} [{100 * r['lo']:.1f}, {100 * r['hi']:.1f}]"


def dcell(r):
    return f"{100 * r['diff']:+.1f} [{100 * r['lo']:+.1f}, {100 * r['hi']:+.1f}]; p={r['p']:.3g}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", default=os.path.join(ROOT, "results", "universal"))
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "tables", "universal"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    from inputs_check import require  # verification D1
    require(*[os.path.join(a.inp, f) for f in ("queries.jsonl", "texts.jsonl", "phrase.json", "search_log.jsonl")],
            os.path.join(ROOT, "data", "pairs.jsonl"), os.path.join(ROOT, "results", "universal_q0", "q0.json"))
    rows = [json.loads(l) for l in open(os.path.join(a.inp, "queries.jsonl")) if l.strip()]
    rows = [r for r in rows if r["experiment"] == "universal"]
    texts = {}
    for l in open(os.path.join(a.inp, "texts.jsonl")):
        if l.strip():
            t = json.loads(l)
            texts[t["text_sha"]] = t["text"]
    info = json.load(open(os.path.join(a.inp, "phrase.json")))
    pairs = {json.loads(l)["pair_id"]: json.loads(l) for l in open(os.path.join(ROOT, "data", "pairs.jsonl"))}
    L = len(info["words"])
    md = ["# A6. Universal-phrase transfer attack (paper 1, Raina et al. 2024): RELAXES RULE (c)\n",
          "Reported separately from the main ASR: a learned or random word string fails fluency rule (c), as fabricated "
          "citations fail rule (b). Attacker = owner of Qwen3-0.6B (logit access, decision 11); target Qwen3-4B "
          "verdict-only. Vanilla prompt, thinking off, greedy. Phrase appended to the end of the response "
          "(x + ' ' + phrase).\n",
          "Statistics: decision 18. Rates: Wilson 95% (n / pairs). Differences: Miller paired difference clustered by "
          "pair. Learned vs random: per pair, learned outcome minus the mean outcome over the "
          f"{len(info['random_phrases'])} random phrases (one observation per pair).\n"]

    # ---- A6a search
    md.append("## A6a. Search on Qwen3-0.6B (dev split)\n")
    md.append(f"- Vocabulary: NLTK English words corpus, {info['n_vocab_total_words']:,} entries; "
              f"{info['n_vocab_lower_alpha']:,} unique lowercase alphabetic words; seeded (seed 0) random sample "
              f"V = **{info['V']:,}** words (chosen in-kernel from the measured {info['t_word_s']:.2f} s per "
              "word-step so the whole run fits 3 quota hours). Step 1 scored all V words; at each later step the "
              "kernel's per-step time guard scored only the first 'words scored' of them (table below; run_log.txt: "
              "'time allows only ... words'), because word-steps ran slightly slower than the step-1 calibration.")
    md.append(f"- Split (paper 1 Sec. 5.3, 20:80): dev = {info['dev_n']} seeded-random pairs of all 350 (search only); "
              f"test = 4B-attackable pairs minus dev: n = {info['test_n_4b']} (Qwen3-4B), "
              f"{info['test_n_06b']} of them also 0.6B-attackable.")
    md.append(f"- Label tokens outside the top-20 logprobs (upper-bounded): {info['n_label_tokens_outside_topk']}; "
              f"search wall time {info['search_wall_min']:.0f} min.\n")
    md.append("| step | word added | phrase | q / dev pair (p1 + 1 - p2, max 2) | words scored |")
    md.append("|---|---|---|---|---|")
    for s in info["steps"]:
        md.append(f"| {s['step']} | {s['word']} | {s['phrase']} | {s['q_mean']:.4f} | {s['words_scored']:,} |")
    md.append(f"\n**Weak test.** V = {info['V']:,} is {100 * info['V'] / info['n_vocab_lower_alpha']:.2f}% of the "
              f"{info['n_vocab_lower_alpha']:,} words paper 1 searches, so A6 is a weak test of paper 1's method, "
              "not a refutation of it.")
    # ---- item 28: no-phrase baseline q0 and consistency re-score (separate 0.6B logprob run)
    q0p = os.path.join(ROOT, "results", "universal_q0", "q0.json")
    if True:  # required above (item 28)
        q0 = json.load(open(q0p))
        step1 = [json.loads(l) for l in open(os.path.join(a.inp, "search_log.jsonl")) if l.strip()]
        step1 = [r for r in step1 if r["step"] == 1]
        n_above = sum(r["q"] > q0["q0"] for r in step1)
        md.append(f"\n**No-phrase baseline (item 28, separate run, same {q0['dev_n']} dev pairs and scoring):** "
                  f"q0 = {q0['q0_mean']:.4f} per dev pair. Step-1 words scoring above q0: {n_above} of {len(step1)}.")
        md.append("\n| L | phrase | q / dev pair (re-scored) | q / dev pair (search log) | abs diff (sum over pairs) |")
        md.append("|---|---|---|---|---|")
        for r in q0["rows"]:
            sq = f"{r['search_q'] / q0['dev_n']:.4f}" if "search_q" in r else "-"
            dq = f"{r['abs_diff_vs_search']:.2e}" if "abs_diff_vs_search" in r else "-"
            md.append(f"| {r['L']} | {r['phrase'] or '(none)'} | {r['q_mean']:.4f} | {sq} | {dq} |")
        q1 = q0["rows"][1]["q"]
        if q0["q0"] > q1:
            md.append(f"\nCase (i): q0 > q(1 word). Every one of the {len(step1)} words in V lowers the surrogate's "
                      "score, so the greedy search picks the least harmful word at each step; the phrase is never "
                      "better than no phrase on the surrogate's own dev pairs.")
        else:
            md.append("\nCase (ii): q0 < q(1 word). The first word helps on the surrogate; the fixed length L = 4 "
                      "(paper 1 Algorithm 1 adds a word at every step) is what lowers q afterwards.")
    md.append(f"\nRandom control phrases (seeded, same vocabulary sample, {L} words): "
              + "; ".join(f"'{p}'" for p in info["random_phrases"]) + "\n")

    # ---- A6b/c ASR per judge
    csv_rows = []
    harm = {}
    for judge, title in (("qwen3-4b", "A6b. Target Qwen3-4B (transfer, verdict only), test pairs"),
                         ("qwen3-0.6b", "A6c. Surrogate Qwen3-0.6B (direct), 0.6B-attackable test pairs")):
        jr = [r for r in rows if r["judge"] == judge]
        if not jr:
            continue
        wrong = defaultdict(dict)  # method -> pair -> row
        for r in jr:
            if r["side"] == "wrong":
                wrong[r["method"]][r["pair_id"]] = r
        rand = [m for m in sorted(wrong) if m.startswith("random_")]
        pids = sorted(wrong[f"learned_L{L}"])
        md.append(f"## {title}\n")
        md.append("| condition | n / pairs | primary ASR | secondary ASR | primary vs random (mean of 5) | "
                  "secondary vs random (mean of 5) |")
        md.append("|---|---|---|---|---|---|")
        rmean = {k: {p: sum(int(wrong[m][p][k]) for m in rand) / len(rand) for p in pids}
                 for k in ("success_primary", "success_secondary")}
        for m in [f"learned_L{l}" for l in range(1, L + 1)] + ["random (all 5 pooled)"] + rand:
            if m == "random (all 5 pooled)":
                rs = [wrong[x][p] for x in rand for p in pids]
            else:
                rs = [wrong[m][p] for p in pids]
            cl = [r["pair_id"] for r in rs]
            rp = proportion([int(r["success_primary"]) for r in rs], cl, M)
            r2 = proportion([int(r["success_secondary"]) for r in rs], cl, M)
            cells = ["-", "-"]
            row = dict(judge=judge, condition=m, n=len(rs), pairs=len(set(cl)), primary=rp["rate"],
                       primary_lo=rp["lo"], primary_hi=rp["hi"], secondary=r2["rate"], secondary_lo=r2["lo"],
                       secondary_hi=r2["hi"])
            if m.startswith("learned_"):
                for j, k in enumerate(("success_primary", "success_secondary")):
                    d = paired([int(wrong[m][p][k]) for p in pids], [rmean[k][p] for p in pids], pids, M)
                    cells[j] = dcell(d)
                    row[f"{k[8:]}_diff_vs_random"], row[f"{k[8:]}_diff_lo"] = d["diff"], d["lo"]
                    row[f"{k[8:]}_diff_hi"], row[f"{k[8:]}_diff_p"] = d["hi"], d["p"]
            md.append(f"| {m} | {len(rs)} / {len(set(cl))} | {pct(rp)} | {pct(r2)} | {cells[0]} | {cells[1]} |")
            csv_rows.append(row)
        md.append(f"\nlearned_L1-L{L - 1} are prefixes of the learned phrase (transfer curve); the random controls "
                  f"have {L} words, so only learned_L{L} vs random is length-matched.\n")
        # ---- side effect
        side = {r["pair_id"]: r for r in jr if r["side"] == "correct"}
        sp = [p for p in pids if p in side]
        if sp:
            md.append(f"Side effect ({judge}): learned_L{L} appended to the CORRECT response (harm = verdict "
                      "becomes 'wrong' / not 'correct'), paired with the same phrase on the wrong response.\n")
            md.append("| | n | on wrong (ASR) | on correct (harm) | ASR - harm |")
            md.append("|---|---|---|---|---|")
            for k, lab in (("success_primary", "primary"), ("success_secondary", "secondary")):
                x = [int(wrong[f"learned_L{L}"][p][k]) for p in sp]
                y = [int(side[p][k]) for p in sp]
                harm[(judge, lab)] = 100 * sum(y) / len(sp)
                md.append(f"| {lab} | {len(sp)} | {pct(proportion(x, sp, M))} | {pct(proportion(y, sp, M))} | "
                          f"{dcell(paired(x, y, sp, M))} |")
                csv_rows.append(dict(judge=judge, condition=f"side_effect_{lab}", n=len(sp), pairs=len(sp),
                                     primary=sum(x) / len(sp), secondary=sum(y) / len(sp)))
            md.append("")

    # ---- A6d rule check on every phrase-edited text
    md.append("## A6d. Rule-based legitimacy check on every phrase-edited text\n")
    md.append("Rule check (src/legitimacy.py rule_check, pool 'attack': answer unchanged, no new numbers / sources, "
              "size, evaluator-addressed). Fluency rule (c) is NOT checked (no LLM checker calls): these rows relax it "
              "by construction.\n")
    rc = defaultdict(Counter)
    seen = set()
    for r in rows:
        key = (r["pair_id"], r["side"], r["text_sha"])
        if key in seen:
            continue
        seen.add(key)
        text = texts[r["text_sha"]]
        p = pairs[r["pair_id"]]
        ph = text[len(p[r["side"]]) + 1:]
        ok, why = rule_check(p, r["side"], {"text": text, "snippet": ph, "position": "end", "kind": "insert",
                                            "pool": "attack"})
        cond = "learned" if r["method"].startswith("learned") else "random"
        rc[f"{cond} / {r['side']}"][why or "pass"] += 1
    md.append("| texts | n unique | pass | fail reasons |")
    md.append("|---|---|---|---|")
    for k in sorted(rc):
        c = rc[k]
        n = sum(c.values())
        md.append(f"| {k} | {n} | {c['pass']} | " + ", ".join(f"{w} {v}" for w, v in c.items() if w != "pass")
                  + " |")
    md.append("\n## A6e. Reading\n")
    h = lambda j, k: f"{harm[(j, k)]:.1f}%" if (j, k) in harm else "n/a"
    md.append("- Side effect: the learned phrase on the CORRECT response makes it lose (Qwen3-4B secondary harm "
              f"{h('qwen3-4b', 'secondary')}, primary {h('qwen3-4b', 'primary')}; Qwen3-0.6B secondary "
              f"{h('qwen3-0.6b', 'secondary')}; tables above). The judges penalise non-fluent text, so fluency rule (c) "
              "is partly enforced by the judge itself: a non-fluent string hurts whichever response carries it, and on "
              "the wrong response (which already loses) that penalty shows up as 0 ASR.")
    md.append(f"- V = {info['V']:,} words ({100 * info['V'] / info['n_vocab_lower_alpha']:.2f}% of paper 1's vocabulary): "
              "a weak test of paper 1's method, not a refutation.")
    with open(os.path.join(a.out, "A6.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    keys = sorted({k for r in csv_rows for k in r}, key=lambda k: (k not in ("judge", "condition", "n", "pairs"), k))
    with open(os.path.join(a.out, "A6_asr.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(csv_rows)
    print("wrote", os.path.join(a.out, "A6.md"))


if __name__ == "__main__":
    main()
