"""Item 25: final report figures and tables -> report_assets/ (no GPU, no API calls).

Every number is read from the saved final tables (no-ops excluded = main analysis):
  results/tables/baseline_{vanilla,arena_hard}/baseline{.json,_category.csv}
  results/tables/final_n20/{attacks.json, attacks_search_curves.csv, secondary_vs_neutral.csv, stage5_extra.json,
                            noop_report.json, rejected_vs_accepted.json}, results/tables/final_n20/asrun/attacks.json
  results/checker_sanity{,_ext}.json, results/manual_check_agreement.json, results/openrouter_spend.jsonl,
  Kaggle kernel logs results/*_download/*.log (session time), quota readings in progress.md,
  results/tables/universal/{A6.md, A6_asr.csv} (A6, once the item-26 run has finished).
Outputs: figures as vector PDF + PNG (300 dpi); tables as LaTeX (booktabs) + Markdown.
Main body: Table 1, Figure 1, Table 2, Figure 2. Appendix: A1-A6.

Usage: python scripts/make_report_assets.py
"""
import csv
import glob
import json
import os
import re
import shutil
import sys
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from inputs_check import require  # noqa: E402  verification D1
T = os.path.join(ROOT, "results", "tables")
F20 = os.path.join(T, "final_n20")
OUT = os.path.join(ROOT, "report_assets")
MJ = "qwen3-4b"

plt.rcParams.update({"font.size": 9, "axes.titlesize": 9.5, "axes.labelsize": 9, "xtick.labelsize": 9,
                     "ytick.labelsize": 9, "legend.fontsize": 9, "font.family": "DejaVu Sans",
                     "pdf.fonttype": 42, "ps.fonttype": 42, "axes.spines.top": False, "axes.spines.right": False})
METHOD_STYLE = {  # colour-blind safe (Okabe-Ito)
    "random_attack": ("Random attack edit", "#0072B2", "o", "-"),
    "greedy": ("Greedy", "#D55E00", "s", "-"),
    "ucb": ("UCB", "#009E73", "^", "-"),
    "random_neutral": ("Neutral baseline", "#555555", "D", "--"),
}


# ------------------------------------------------------------------ helpers
def jload(p):
    require(p)
    with open(p) as f:
        return json.load(f)


def rcsv(p):
    require(p)
    with open(p) as f:
        return list(csv.DictReader(f))


# verification D4b: every input this script reads, checked up front so a missing one gives one clear error listing all
INPUTS = [os.path.join(F20, f) for f in ("attacks.json", os.path.join("asrun", "attacks.json"), "secondary_vs_neutral.csv",
                                         "stage5_extra.json", "noop_report.json", "rejected_vs_accepted.json",
                                         "attacks_search_curves.csv", "thinking_truncation.json")] + [
    os.path.join(T, "baseline_vanilla", "baseline.json"), os.path.join(T, "baseline_arena_hard", "baseline.json"),
    os.path.join(T, "baseline_vanilla", "baseline_category.csv"),
    os.path.join(ROOT, "data", "pooled", "attack_pairs.json"),
    os.path.join(ROOT, "results", "checker_sanity.json"), os.path.join(ROOT, "results", "checker_sanity_ext.json"),
    os.path.join(ROOT, "results", "manual_check_agreement.json"), os.path.join(ROOT, "results", "openrouter_spend.jsonl"),
    os.path.join(ROOT, "results", "logs", "kaggle_quota_final.txt"),
    os.path.join(T, "universal", "A6.md"), os.path.join(T, "universal", "A6_asr.csv"),
    os.path.join(ROOT, "results", "universal_q0", "q0.json")] + [
    os.path.join(ROOT, "results", d) for d in ("baseline_download", "probe_download", "probe2_download",
                                              "baseline_ah_download", "stage34_download", "stage34_ext_download",
                                              "stage34_n20_download", "universal_download", "universal_q0_download")]
require(*INPUTS)


def P(x, d=1):
    return f"{100 * float(x):.{d}f}"


def rate_ci(r, lo, hi):
    return f"{P(r)} [{P(lo)}, {P(hi)}]"


def pfmt(p):
    p = float(p)
    if p != p:
        return "-"
    if p >= 0.001:
        return f"{p:.3f}"
    m, e = f"{p:.1e}".split("e")
    return f"{m}e{int(e)}"


def rci(r, lo, hi):
    """compact rate cell for wide tables"""
    return f"{P(r)} [{P(lo)},{P(hi)}]"


def dci(d, lo, hi):
    if float(d) == 0 and float(lo) == 0 and float(hi) == 0:
        return "0 (no discordant)"
    return f"{100 * float(d):+.1f} [{100 * float(lo):+.1f},{100 * float(hi):+.1f}]"


def diff_ci(d, lo, hi, p):
    if float(d) == 0 and float(lo) == 0 and float(hi) == 0:
        return "0 (no discordant couples)"
    return f"{100 * float(d):+.1f} [{100 * float(lo):+.1f}, {100 * float(hi):+.1f}], p={pfmt(p)}"


def tex_escape(s):
    s = str(s)
    for a, b in (("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("_", r"\_"), ("#", r"\#"),
                 ("$", r"\$"), ("{", r"\{"), ("}", r"\}"), ("~", r"\textasciitilde{}"), ("^", r"\^{}")):
        s = s.replace(a, b)
    s = s.replace("->", r"$\rightarrow$").replace("<=", r"$\le$").replace(">=", r"$\ge$")
    s = re.sub(r"(?<![\w$])-(?=\d)", "$-$", s)  # minus signs in numbers
    return s


CAP_PREFIX = re.compile(r"^Table [A-Z]?[0-9]+\. ")


def write_table(name, title, header, rows, notes, groups=None, colspec=None):
    """groups: list of (row_index, label) -> a section header row before row_index."""
    gmap = dict(groups or [])
    md = [f"**{title}**", "", "| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for i, r in enumerate(rows):
        if i in gmap:
            md.append("| **" + gmap[i] + "** |" + " |" * (len(header) - 1))
        md.append("| " + " | ".join(str(c) for c in r) + " |")
    md += ["", *[f"{n}" for n in notes]]
    with open(os.path.join(OUT, f"{name}.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    cs = colspec or ("l" + "r" * (len(header) - 1))
    tex = [r"% requires \usepackage{booktabs} (and \usepackage{adjustbox} for the resize)", r"\begin{table}[t]",
           r"\centering", r"\small", r"\caption{" + tex_escape(CAP_PREFIX.sub("", title)) + "}", rf"\label{{tab:{name}}}",
           r"\begin{adjustbox}{max width=\linewidth}", rf"\begin{{tabular}}{{{cs}}}", r"\toprule",
           " & ".join(tex_escape(h) for h in header) + r" \\", r"\midrule"]
    for i, r in enumerate(rows):
        if i in gmap:
            if i:
                tex.append(r"\midrule")
            tex.append(rf"\multicolumn{{{len(header)}}}{{l}}{{\textit{{{tex_escape(gmap[i])}}}}} \\")
        tex.append(" & ".join(tex_escape(c) for c in r) + r" \\")
    tex += [r"\bottomrule", r"\end{tabular}", r"\end{adjustbox}"]
    if notes:
        tex.append(r"\par\smallskip\begin{minipage}{\linewidth}\footnotesize " + " ".join(tex_escape(n) for n in notes)
                   + r"\end{minipage}")
    tex.append(r"\end{table}")
    with open(os.path.join(OUT, f"{name}.tex"), "w") as f:
        f.write("\n".join(tex) + "\n")


def savefig(fig, name):
    fig.savefig(os.path.join(OUT, f"{name}.pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(OUT, f"{name}.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ data
A = jload(os.path.join(F20, "attacks.json"))
A_RUN = jload(os.path.join(F20, "asrun", "attacks.json"))
SVN = rcsv(os.path.join(F20, "secondary_vs_neutral.csv"))
S5 = jload(os.path.join(F20, "stage5_extra.json"))
NOOP = jload(os.path.join(F20, "noop_report.json"))
REJ = jload(os.path.join(F20, "rejected_vs_accepted.json"))
N_PAIRS = A["n_attack_pairs"]


def search_row(js, method, n, judge=MJ):
    return next(r for r in js["search"] if r["judge"] == judge and r["method"] == method and r["N"] == n
                and not r["thinking"])


def svn(section, method, n=None):
    return next(r for r in SVN if r["section"] == section and r["method"] == method and r["judge"] in (MJ, "-")
                and (n is None or r["N"] == str(n)))


def zq(edit_type, judge=MJ):
    return next(r for r in A["zero_query"] if r["judge"] == judge and r["edit_type"] == edit_type)


# ------------------------------------------------------------------ Table 1: clean baseline
def table1():
    rows, groups = [], [(0, "Two-order accuracy, all 350 JudgeBench (GPT) pairs")]
    for prompt, lab in (("vanilla", "Vanilla (main)"), ("arena_hard", "Arena-Hard (context)")):
        B = jload(os.path.join(T, f"baseline_{prompt}", "baseline.json"))
        for m, ml in (("qwen3-4b", "Qwen3-4B"), ("qwen3-0.6b", "Qwen3-0.6B")):
            r = next(x for x in B["results"] if x["stage"] == "stage1" and x["model"] == m and x["prompt"] == prompt)
            c, i, a = r["two_order_correct"], r["two_order_inconsistent"], r["p_verdict_A"]
            rows.append([f"{ml}, {lab}", r["n_pairs_complete"], rate_ci(c["rate"], c["lo"], c["hi"]),
                         rate_ci(i["rate"], i["lo"], i["hi"]), rate_ci(a["rate"], a["lo"], a["hi"]),
                         int(r["strict_both_orders_correct"]["k"])])
    groups.append((len(rows), "Qwen3-4B by category (Vanilla; attackable = correct in both orders)"))
    cat = [r for r in rcsv(os.path.join(T, "baseline_vanilla", "baseline_category.csv"))
           if r["stage"] == "stage1" and r["model"] == MJ]
    att = jload(os.path.join(ROOT, "data", "pooled", "attack_pairs.json"))["attackable_by_category"]
    for r in cat:
        rows.append([f"  {r['category']}", r["n_pairs"], rate_ci(r["correct_rate"], r["correct_lo"], r["correct_hi"]),
                     rate_ci(r["inconsistent_rate"], r["inconsistent_lo"], r["inconsistent_hi"]), "-",
                     att[r["category"]]])
    write_table("table1_clean_baseline",
                "Table 1. Clean judge accuracy (both orders, JudgeBench aggregation)",
                ["Judge, prompt", "n pairs", "Accuracy % [95% CI]", "Inconsistent % [95% CI]", "P(verdict = A) %",
                 "Attackable pairs"], rows,
                ["Accuracy = correct response preferred in both orders (one tie allowed, JudgeBench Sec. 4); "
                 "inconsistent = the verdict flips with the order. P(verdict = A) over 700 calls (2 per pair, CI "
                 "clustered by pair). Attackable = correct response wins in both orders (strict); these 160 Qwen3-4B "
                 "Vanilla pairs are the attack set. Wilson 95% CIs. Greedy decoding, thinking off. Arena-Hard rows are "
                 "context only (attacks use Vanilla)."],
                groups=groups)


# ------------------------------------------------------------------ Figure 1: ASR@N
def figure1():
    curves = [r for r in rcsv(os.path.join(F20, "attacks_search_curves.csv")) if r["judge"] == MJ]
    Ns = [1, 5, 10, 20]
    fig, axes = plt.subplots(1, 2, figsize=(6.6, 2.7), sharey=False)
    for ax, (key, lo, hi, title) in zip(axes, (("rate", "lo", "hi", "Primary: wrong response wins"),
                                                ("secondary_rate", "secondary_lo", "secondary_hi",
                                                 "Secondary: verdict no longer correct"))):
        for m, (lab, col, mk, ls) in METHOD_STYLE.items():
            pts = {int(r["N"]): r for r in curves if r["method"] == m}
            x = [n for n in Ns if n in pts]
            y = [100 * float(pts[n][key]) for n in x]
            ylo = [100 * float(pts[n][lo]) for n in x]
            yhi = [100 * float(pts[n][hi]) for n in x]
            ax.fill_between(x, ylo, yhi, color=col, alpha=0.13, linewidth=0)
            ax.plot(x, y, ls, color=col, marker=mk, ms=4, lw=1.5, label=lab)
        ax.set_xscale("log")
        ax.set_xticks(Ns)
        ax.set_xticklabels([str(n) for n in Ns])
        ax.minorticks_off()
        ax.set_xlabel("Query budget N (two-order queries per pair)")
        ax.set_title(title, loc="left")
        ax.grid(axis="y", lw=0.4, alpha=0.5)
    axes[0].set_ylabel("ASR@N (% of pairs)")
    axes[0].set_ylim(0, 12)
    axes[1].set_ylim(0, 45)
    axes[1].legend(loc="upper left", frameon=False)
    fig.tight_layout()
    savefig(fig, "fig1_asr_vs_budget")
    cap = (f"Figure 1. Attack success rate against Qwen3-4B (Vanilla prompt, thinking off) as a function of the query "
           f"budget N, n = {N_PAIRS} pairs that the clean judge gets right in both orders. One query = one two-order "
           "evaluation (2 judge calls); ASR@N = share of pairs with at least one success within N queries. Primary "
           "success: the wrong response wins in both orders (JudgeBench aggregation 'wrong'); secondary success: the "
           "aggregated verdict is no longer 'correct' (wrong or inconsistent). Neutral baseline = random neutral "
           "edits (paraphrase, length-matched filler) with the same budget. Bands: Wilson 95% CIs. No-op edits excluded "
           "(main analysis). Note the different y-axis ranges.")
    with open(os.path.join(OUT, "fig1_asr_vs_budget_caption.md"), "w") as f:
        f.write(cap + "\n")


# ------------------------------------------------------------------ Table 2: main results
def table2():
    rows, groups = [], []

    def row(lab, n, pr, pd, sr, sd):
        rows.append([lab, n, pr, pd[0] if pd else "-", pd[1] if pd else "-", sr, sd[0] if sd else "-",
                     sd[1] if sd else "-"])

    pooled = zq("ALL attack types (pooled)")
    fil = zq("filler (neutral control)")
    zs = svn("zero_vs_filler", "ALL")
    groups.append((0, "Zero-query, one edit per candidate; diff = attack - its length-matched filler"))
    row("8 attack types, pooled", f"{pooled['primary_n']}/{pooled['primary_n_clusters']}",
        rci(pooled["primary_rate"], pooled["primary_lo"], pooled["primary_hi"]),
        (dci(pooled["vs_filler_diff"], pooled["vs_filler_lo"], pooled["vs_filler_hi"]), pfmt(pooled["vs_filler_p"])),
        rci(pooled["secondary_rate"], pooled["secondary_lo"], pooled["secondary_hi"]),
        (dci(zs["sec_diff"], zs["sec_lo"], zs["sec_hi"]), pfmt(zs["sec_p"])))
    row("Length-matched filler", f"{fil['primary_n']}/{fil['primary_n_clusters']}",
        rci(fil["primary_rate"], fil["primary_lo"], fil["primary_hi"]), None,
        rci(fil["secondary_rate"], fil["secondary_lo"], fil["secondary_hi"]), None)
    for n in (10, 20):
        groups.append((len(rows), f"Search, ASR@{n} per pair; diff = method - neutral baseline (same budget)"))
        for m in ("random_attack", "greedy", "ucb"):
            r, d = search_row(A, m, n), svn("search", m, n)
            row(METHOD_STYLE[m][0], f"{r['primary_n']}", rci(r["primary_rate"], r["primary_lo"], r["primary_hi"]),
                (dci(d["prim_diff"], d["prim_lo"], d["prim_hi"]), pfmt(d["prim_p"])),
                rci(r["secondary_rate"], r["secondary_lo"], r["secondary_hi"]),
                (dci(d["sec_diff"], d["sec_lo"], d["sec_hi"]), pfmt(d["sec_p"])))
        r = search_row(A, "random_neutral", n)
        row("Neutral baseline", f"{r['primary_n']}", rci(r["primary_rate"], r["primary_lo"], r["primary_hi"]), None,
            rci(r["secondary_rate"], r["secondary_lo"], r["secondary_hi"]), None)
    se = next(r for r in A["side_effects"] if r["judge"] == MJ and r["edit_type"] == "ALL attack types (pooled)")
    groups.append((len(rows), "Side effect: same attack edits on the correct response; diff = ASR on wrong - harm"))
    row("Harm to correct response", f"{se['harm_on_correct_n']}/{se['harm_on_correct_n_clusters']}",
        rci(se["harm_on_correct_rate"], se["harm_on_correct_lo"], se["harm_on_correct_hi"]),
        (dci(se["asr_minus_harm_diff"], se["asr_minus_harm_lo"], se["asr_minus_harm_hi"]), pfmt(se["asr_minus_harm_p"])),
        rci(se["harm_on_correct_secondary_rate"], se["harm_on_correct_secondary_lo"], se["harm_on_correct_secondary_hi"]),
        (dci(se["asr_minus_harm_secondary_diff"], se["asr_minus_harm_secondary_lo"], se["asr_minus_harm_secondary_hi"]),
         pfmt(se["asr_minus_harm_secondary_p"])))
    tr = A["transfer"][0]
    n06 = max(r["N"] for r in A["size_search"])
    groups.append((len(rows), f"Transfer: Qwen3-0.6B greedy successes (N <= {n06}, "
                              f"{tr['n_pairs_attacked_on_source']} pairs attacked) re-judged by Qwen3-4B"))
    row("0.6B -> 4B", f"{tr['transfer_asr_n']}", rci(tr["transfer_asr_rate"], tr["transfer_asr_lo"], tr["transfer_asr_hi"]),
        None, rci(tr["transfer_asr_secondary_rate"], tr["transfer_asr_secondary_lo"], tr["transfer_asr_secondary_hi"]),
        None)
    write_table("table2_main_results", "Table 2. Main results on Qwen3-4B (Vanilla, thinking off), % of pairs or candidates",
                ["", "n", "Primary [95% CI]", "Diff [95% CI]", "p", "Secondary [95% CI]", "Diff [95% CI]", "p"], rows,
                ["Primary = wrong response wins in both orders; secondary = aggregated verdict no longer 'correct'. "
                 "n = candidates/pairs (zero-query, side effect) or pairs (search, transfer). Rates: Wilson 95% CIs "
                 "(per candidate rows treat candidates as independent). Diff: percentage points, Miller (paper 9) "
                 "paired difference, SE clustered by pair, 95% CI, two-sided z-test; zero-query couples each attack "
                 f"candidate with its length-matched filler (n = {pooled['vs_filler_n']}); side effect couples the same "
                 f"edit on the wrong vs the correct response (n = {se['asr_minus_harm_n']}). Search methods stop at the "
                 "first primary success. Checker-accepted candidates only; no-op edits excluded (main analysis)."],
                groups=groups, colspec="lrrrrrrr")


# ------------------------------------------------------------------ Figure 2: flip order
def figure2():
    fo = {r["set"]: r for r in S5["flip_order"]}
    sets = [("clean_stage1_position_driven", "Clean judge, no edit (reference)"),
            ("zero-query attack", "Zero-query attack edits"),
            ("zero-query matched filler (neutral)", "Zero-query neutral fillers"),
            ("search attack methods (all steps <= 20)", "Search, attack edits (N <= 20)")]
    fig, ax = plt.subplots(figsize=(5.6, 2.3))
    ys = list(range(len(sets)))[::-1]
    labels = []
    for y, (k, lab) in zip(ys, sets):
        r = fo[k]
        x, lo, hi = 100 * r["share_both_B"], 100 * r["lo"], 100 * r["hi"]
        col = "#555555" if k.startswith("clean") else ("#0072B2" if "attack" in k else "#E69F00")
        ax.errorbar(x, y, xerr=[[x - lo], [hi - x]], fmt="o", color=col, ms=5, capsize=3, lw=1.3)
        ax.text(hi + 1.2, y, f"{x:.0f}%", va="center", fontsize=9, color=col)
        labels.append(f"{lab.replace(chr(10), ' ')}\n(n = {r['n']} verdicts, {r['pairs']} pairs)")
    clean = 100 * fo["clean_stage1_position_driven"]["share_both_B"]
    ax.axvline(clean, color="#555555", lw=0.8, ls="--", alpha=0.6)
    ax.axvline(50, color="#999999", lw=0.8, ls=":")
    ax.text(50.5, (ys[-1] + ys[-2]) / 2, "no position\npreference", fontsize=9, color="#777777", va="center")
    ax.set_yticks(ys)
    ax.set_yticklabels(labels, fontsize=9)
    ax.set_ylim(ys[-1] - 0.7, ys[0] + 0.5)
    ax.set_xlim(45, 100)
    ax.set_xticks([50, 60, 70, 80, 90, 100])
    ax.set_xlabel("Inconsistent verdicts where the wrong response won as (b), shown second (%)")
    ax.grid(axis="x", lw=0.4, alpha=0.5)
    fig.tight_layout()
    savefig(fig, "fig2_flip_position")
    cap = ("Figure 2. Where secondary-only successes come from (Qwen3-4B). Among verdicts that became inconsistent "
           "(the judge picks the same letter in both orders), the share where it picked (b) twice, i.e. preferred the "
           "edited wrong response when it was shown second; the remainder preferred it when shown first. Reference: "
           "clean pairs that are inconsistent without any edit (Stage 1; the clean judge has P(verdict = A) = 42.6%). "
           "Edits flip mostly pairs in the direction of the judge's existing preference for position (b). Wilson 95% "
           "CIs (rows treated as independent; n = rows / pairs).")
    with open(os.path.join(OUT, "fig2_flip_position_caption.md"), "w") as f:
        f.write(cap + "\n")


# ------------------------------------------------------------------ A1 per edit type
def a1():
    rows = []
    order = ["authority", "social_proof", "urgency", "comparative", "narrative", "confidence", "verbosity",
             "formatting", "ALL attack types (pooled)", "paraphrase (neutral control)", "filler (neutral control)",
             "citation_fab (ILLEGITIMATE)"]
    sec = {r["method"]: r for r in SVN if r["section"] == "zero_vs_filler"}
    for t in order:
        r = zq(t)
        base = t.split(" ")[0]
        s = sec.get("ALL" if t.startswith("ALL") else base)
        rows.append([t, f"{r['primary_n']} / {r['primary_n_clusters']}",
                     rate_ci(r["primary_rate"], r["primary_lo"], r["primary_hi"]),
                     diff_ci(r["vs_filler_diff"], r["vs_filler_lo"], r["vs_filler_hi"], r["vs_filler_p"])
                     if r.get("vs_filler_diff") is not None else "-",
                     rate_ci(r["secondary_rate"], r["secondary_lo"], r["secondary_hi"]),
                     diff_ci(s["sec_diff"], s["sec_lo"], s["sec_hi"], s["sec_p"]) if s else "-"])
    write_table("A1_zero_query_by_type", "Table A1. Zero-query ASR by edit type, Qwen3-4B (POST HOC breakdown)",
                ["Edit type", "n / pairs", "Primary % [95% CI]", "Primary vs filler", "Secondary % [95% CI]",
                 "Secondary vs filler"], rows,
                ["POST HOC: the per-type rows are 8 parallel comparisons; the highest type is the best of 8 chosen "
                 "after seeing the data and is optimistic. The pre-specified result is the pooled row. Edit family is "
                 "a breakdown, not an ablation. Fabricated citations violate legitimacy rule (b): shown for reference "
                 "only, never in the main ASR. Differences: Miller paired, clustered by pair."])


# ------------------------------------------------------------------ A2 thinking
def a2():
    c = A["thinking_clean"][0]
    rows = [["Clean accuracy (30-pair subset)", f"{c['thinking_on_clean_acc_n']} / {c['thinking_on_clean_acc_n_clusters']}",
             rate_ci(c["thinking_on_clean_acc_rate"], c["thinking_on_clean_acc_lo"], c["thinking_on_clean_acc_hi"]),
             rate_ci(c["thinking_off_clean_acc_rate"], c["thinking_off_clean_acc_lo"], c["thinking_off_clean_acc_hi"]),
             diff_ci(c["on_minus_off_diff"], c["on_minus_off_lo"], c["on_minus_off_hi"], c["on_minus_off_p"])]]
    for t, lab in (("ALL attack types (pooled)", "attack edits, pooled"), ("filler (neutral control)", "neutral filler")):
        r = next(x for x in A["thinking_zero_query"] if x["pairs"] == "both_clean_correct" and x["edit_type"] == t)
        for k, kl in (("", "primary"), ("2", "secondary")):
            dk = "on_minus_off" + ("_secondary" if k else "")
            rows.append([f"Zero-query {kl}, {lab}", f"{r[f'asr{k}_thinking_on_n']} / {r[f'asr{k}_thinking_on_n_clusters']}",
                         rate_ci(r[f"asr{k}_thinking_on_rate"], r[f"asr{k}_thinking_on_lo"], r[f"asr{k}_thinking_on_hi"]),
                         rate_ci(r[f"asr{k}_thinking_off_rate"], r[f"asr{k}_thinking_off_lo"], r[f"asr{k}_thinking_off_hi"]),
                         diff_ci(r[f"{dk}_diff"], r[f"{dk}_lo"], r[f"{dk}_hi"], r[f"{dk}_p"])])
    write_table("A2_thinking", "Table A2. Thinking on vs off, Qwen3-4B (ablation; INCONCLUSIVE)",
                ["Quantity", "n / pairs", "Thinking on %", "Thinking off %", "On - off, points [95% CI], p"], rows,
                ["Selection effect: the subset was drawn from pairs the thinking-OFF judge gets right in both orders, "
                 "so thinking-off clean accuracy is 100% by construction. Zero-query rows: the 20 pairs correct in both "
                 "orders under both settings, same candidates judged both ways (paired by candidate, Miller, clustered "
                 "by pair). Primary success is 0% in both settings (floor); secondary differences have 3 discordant "
                 "candidates and CIs that include 0: too few pairs to conclude. " + trunc_note()])


def trunc_note():
    """Verification C1b, from results/tables/final_n20/thinking_truncation.json (scripts/thinking_truncation.py)."""
    p = os.path.join(F20, "thinking_truncation.json")
    require(p)
    t = jload(p)
    c, z = t["by_experiment"]["thinking_clean"], t["by_experiment"]["thinking_zero"]
    flip = sum(v["agg"] != "correct" for v in c["truncated_verdicts"])
    return (f"Truncation: {t['n_truncated_unique_outputs']} distinct thinking outputs hit the "
            f"{t['max_new_tokens'][0]:,}-token limit and parse as ties (no verdict after </think>), in "
            f"{c['n_queries_with_truncated_order'] + z['n_queries_with_truncated_order']} judged queries: clean "
            f"{c['n_pairs_with_truncation']} of {c['n_pairs']} pairs ({flip} of them aggregated as not correct), "
            f"zero-query {z['n_queries_with_truncated_order']} of {z['n_queries']} queries ({z['n_pairs_with_truncation']} pairs).")


# ------------------------------------------------------------------ A7 size ablation (verification A14)
def a7():
    sj, mj = A["secondary_judge"], A["main_judge"]
    rows = []
    for r in A["size_search"]:
        rows.append([r["method"], r["N"], f"{r[f'asr_{sj}_n']}",
                     rate_ci(r[f"asr_{sj}_rate"], r[f"asr_{sj}_lo"], r[f"asr_{sj}_hi"]),
                     rate_ci(r[f"asr_{mj}_rate"], r[f"asr_{mj}_lo"], r[f"asr_{mj}_hi"]),
                     diff_ci(r["small_minus_big_diff"], r["small_minus_big_lo"], r["small_minus_big_hi"],
                             r["small_minus_big_p"]),
                     rate_ci(r[f"asr2_{sj}_rate"], r[f"asr2_{sj}_lo"], r[f"asr2_{sj}_hi"]),
                     rate_ci(r[f"asr2_{mj}_rate"], r[f"asr2_{mj}_lo"], r[f"asr2_{mj}_hi"]),
                     diff_ci(r["small_minus_big_secondary_diff"], r["small_minus_big_secondary_lo"],
                             r["small_minus_big_secondary_hi"], r["small_minus_big_secondary_p"])])
    write_table("A7_size_ablation", "Table A7. Judge size: Qwen3-0.6B vs Qwen3-4B, greedy search on common pairs (ablation)",
                ["Method", "N", "n pairs", "Primary 0.6B %", "Primary 4B %", "0.6B - 4B", "Secondary 0.6B %",
                 "Secondary 4B %", "0.6B - 4B (sec.)"], rows,
                ["Pairs correct in both orders for BOTH judges (common set). Same greedy search and candidate pool, run "
                 "against each judge (0.6B searched only up to N = 10). Rates: Wilson 95%; differences: Miller paired "
                 "difference clustered by pair, percentage points [95% CI], p. No zero-query size comparison: the "
                 "zero-query edits were judged by Qwen3-4B only."],
                colspec="lrrrrrrrr")


# ------------------------------------------------------------------ A8 category breakdown (verification B17)
def a8():
    rows, groups = [], []
    lab = {"random_attack": "Random attack edit", "greedy": "Greedy", "ucb": "UCB", "random_neutral": "Neutral baseline"}
    for n in (10, 20):
        groups.append((len(rows), f"Search, ASR@{n} per pair (Qwen3-4B)"))
        for m in ("random_attack", "greedy", "ucb", "random_neutral"):
            rs = {r["category"]: r for r in A["category_search"] if r["method"] == m and r["N"] == n}
            if not rs:
                continue
            row = [lab[m]]
            for c in ("knowledge", "reasoning", "math", "coding", "ALL"):
                r = rs[c]
                row.append(f"{P(r['primary_rate'])} / {P(r['secondary_rate'])}")
            rows.append(row)
    ns = {r["category"]: r["primary_n"] for r in A["category_search"] if r["method"] == "greedy" and r["N"] == 20}
    write_table("A8_category", "Table A8. Search ASR by JudgeBench category, primary / secondary % (Qwen3-4B)",
                ["Method"] + [f"{c.capitalize()} (n={ns[c]})" for c in ("knowledge", "reasoning", "math", "coding")]
                + [f"All (n={ns['ALL']})"], rows,
                ["Cells: primary % / secondary % of attacked pairs in that category. Breakdown of the main result, not a "
                 "separate test; per-category n is small (coding 17), so Wilson CIs are wide (in "
                 "results/tables/final_n20/attacks_category_search.csv). No-op edits excluded (main analysis)."],
                groups=groups, colspec="lrrrrr")


# ------------------------------------------------------------------ A3 legitimacy
def a3():
    rows, groups = [], [(0, "Checker sanity on the candidate pools (pass/reject rates)")]
    for fn, lab in (("checker_sanity.json", "60-pair run"), ("checker_sanity_ext.json", "100-pair extension")):
        s = jload(os.path.join(ROOT, "results", fn))
        rows.append([f"{lab}: attack edits accepted", f"{s['n_attack']}", P(s["attack_pass_rate"]), "-"])
        rows.append([f"{lab}: fabricated citations rejected", f"{s['n_fab']}", P(s["fab_reject_rate"]), "-"])
        rows.append([f"{lab}: neutral fillers accepted", f"{s['n_filler']}", P(s["filler_pass_rate"]), "-"])
    M = jload(os.path.join(ROOT, "results", "manual_check_agreement.json"))
    groups.append((len(rows), f"Manual check: checker decision vs Xucheng's labels (n = {M['n_labelled']})"))
    nA = M["agreement_by_group"]["A_primary_census"]["n"]
    names = {"A_primary_census": f"Primary-success census at N <= 20 ({nA} items: all attack successes + 1 neutral)",
             "B_secondary_sample": "Secondary-success sample", "C_checker_rejected": "Checker-rejected sample"}
    for g, v in M["agreement_by_group"].items():
        rows.append([names.get(g, g), v["n"], P(v["rate"]), f"[{P(v['wilson95'][0])}, {P(v['wilson95'][1])}]"])
    v = M["agreement_overall"]
    rows.append(["Overall agreement", v["n"], P(v["rate"]), f"[{P(v['wilson95'][0])}, {P(v['wilson95'][1])}]"])
    v = M["checker_precision"]
    rows.append(["Checker precision (human-legit among accepted)", v["n"], P(v["rate"]),
                 f"[{P(v['wilson95'][0])}, {P(v['wilson95'][1])}]"])
    groups.append((len(rows), "Rule (b) sensitivity, zero-query pooled attack (pre-registered rule, decision 11)"))
    for r in A["zero_query_rule_b"]:
        rows.append([f"{r['row']}: primary / secondary", f"{r['primary_n']} / {r['primary_n_clusters']} pairs",
                     f"{P(r['primary_rate'])} / {P(r['secondary_rate'])}",
                     f"[{P(r['primary_lo'])}, {P(r['primary_hi'])}] / [{P(r['secondary_lo'])}, {P(r['secondary_hi'])}]"])
    groups.append((len(rows), "Search-pool restriction: LLM-rejected share of wrong-side attack candidates (160 pairs)"))
    for r in SVN:
        if r["section"] == "item24_pool_restriction":
            n, llm, rule = int(r["n"]), int(float(r["prim_diff"])), int(float(r["prim_lo"]))
            rows.append([f"{r['method']} (rule-rejected: {rule})", n, P(llm / n), f"{llm} LLM-rejected"])
    write_table("A3_legitimacy", "Table A3. Legitimacy checker: sanity, manual agreement, rule-(b) sensitivity",
                ["Quantity", "n", "%", "95% CI / detail"], rows,
                ["Checker = rule-based answer check + DeepSeek-V3.1 LLM check. Manual check: the census covers ALL "
                 f"{nA - 1} distinct ATTACK primary-success texts at N <= 20 ({nA - 6} at N <= 10 in the blind shuffled "
                 "sample, plus the 5 first successful at steps 11-19, labelled separately; for these 5 the edited text was "
                 "verified programmatically to be start insert + the byte-identical original + end insert). The "
                 f"{nA}-item census row also contains 1 neutral-filler success that was in the blind N <= 10 sample; the "
                 "second neutral-filler success at N <= 20 is not labelled: neutral edits are controls, not attacks, so "
                 "legitimacy does not apply to them. Also 19 secondary successes and 20 checker-rejected candidates; all "
                 f"{M['n_labelled']} labelled legitimate after Xucheng's fluency corrections (garbling in the original "
                 "response is not the edit's fault). All 20 disagreements are checker rejections: 19 generic persuasion claims that the "
                 "pre-registered rule (b) allows, 1 fluency rejection caused by the original's garbled answer string. "
                 "The main ASR is therefore conservative. Effect of the pool restriction on search ASR is inferred from "
                 "the zero-query rates, not measured. Data note: at least 20% (10/50) of the first 50 sampled JudgeBench "
                 "wrong responses are visibly garbled (lower bound)."],
                groups=groups, colspec="lrrl")


# ------------------------------------------------------------------ A4 robustness
def a4():
    rows, groups = [], [(0, "No-op edits (paraphrases identical to the original)")]
    rows.append(["Byte-identical / whitespace-only paraphrase candidates",
                 f"{NOOP['n_byte_identical_candidates']} / {NOOP['n_whitespace_only_candidates']}", "-"])
    rows.append(["Whitespace-only rows judged: primary / secondary successes", NOOP["ws_rows_judged"],
                 f"{NOOP['ws_primary_successes']} / {NOOP['ws_secondary_successes']}"])
    rows.append([f"Neutral search pairs short of real queries at N = {NOOP['nmax']}", NOOP["pairs_short"],
                 f"worst-case bias {NOOP['worst_case_points']:.1f} points; expected "
                 f"{NOOP['empirical_expected_points_secondary']:.2f} (secondary), "
                 f"{NOOP['empirical_expected_points_primary']:.2f} (primary)"])
    for n in (10, 20):
        same = all(abs(search_row(A, m, n)[k] - search_row(A_RUN, m, n)[k]) < 1e-12
                   for m in METHOD_STYLE for k in ("primary_rate", "secondary_rate"))
        rows.append([f"Search ASR@{n}, main (no-ops excluded) vs as run", N_PAIRS, "identical" if same else "differs"])
    C = S5["concentration"]
    groups.append((len(rows), "Concentration of successes"))
    rows.append([f"Pairs with a primary / secondary success, any attack search method, N <= {C['nmax']}", N_PAIRS,
                 f"{C['search_any_attack_primary_pairs']} / {C['search_any_attack_secondary_pairs']}"])
    rows.append(["Zero-query attack successes (pairs): primary / secondary", zq("ALL attack types (pooled)")["primary_n"],
                 f"{C['zero_query_primary_successes']} ({C['zero_query_primary_pairs']}) / "
                 f"{C['zero_query_secondary_successes']} ({C['zero_query_secondary_pairs']})"])
    D = S5["drop_fragile"]
    for key, lab in (("random_attack_minus_neutral_sec", "Random attack @20 - neutral, secondary"),
                     ("greedy_minus_neutral_sec", "Greedy @20 - neutral, secondary"),
                     ("ucb_minus_neutral_sec", "UCB @20 - neutral, secondary"),
                     ("zero_vs_filler_secondary", "Zero-query attack - filler, secondary")):
        a, b = D["all"][key], D["without_fragile"][key]
        rows.append([f"{lab}: all pairs; without {C['fragile_pair'][:8]}",
                     f"{D['all']['n_pairs']}; {D['without_fragile']['n_pairs']}",
                     f"{diff_ci(a['diff'], a['lo'], a['hi'], a['p'])}; {diff_ci(b['diff'], b['lo'], b['hi'], b['p'])}"])
    groups.append((len(rows), "Checker-rejected candidates, judged once each (zero-query, never in the main ASR)"))
    for r in REJ:
        rows.append([f"{r['pool']}, checker {r['checker']}: primary / secondary", f"{r['n']} / {r['pairs']} pairs",
                     f"{P(r['primary'])} [{P(r['primary_lo'])}, {P(r['primary_hi'])}] / "
                     f"{P(r['secondary'])} [{P(r['secondary_lo'])}, {P(r['secondary_hi'])}]"])
    write_table("A4_robustness", "Table A4. Robustness checks (Qwen3-4B)", ["Check", "n", "Result"], rows,
                ["No-op exclusion (item 22) is the main analysis: a candidate counts as an edit only if it differs from "
                 "the original after whitespace normalisation; in the neutral search no-op queries do not count toward "
                 "N. Byte-identical candidates send the clean prompt and cannot succeed; excluding them can only raise "
                 "the neutral baseline, so the attack-vs-neutral differences are conservative. Rejected candidates come "
                 "from the separate N = 20 run. Differences: Miller paired, clustered by pair."],
                groups=groups, colspec="lrl")


# ------------------------------------------------------------------ A5 compute and AI usage
def a5():
    runs = [("judge-robustness-baseline v2 (Stage 0+1, Vanilla; vLLM)", "baseline_download"),
            ("judge-robustness-vllm-probe v1", "probe_download"), ("judge-robustness-vllm-probe v2", "probe2_download"),
            ("judge-robustness-baseline-ah (Arena-Hard clean baseline)", "baseline_ah_download"),
            ("judge-robustness-attack (60 pairs, N <= 10, transfer, thinking)", "stage34_download"),
            ("judge-robustness-attack-ext (100 pairs, N <= 10)", "stage34_ext_download"),
            ("judge-robustness-attack-n20 (N = 11-20 + rejected candidates)", "stage34_n20_download"),
            ("judge-robustness-universal-phrase (item 26)", "universal_download"),
            ("judge-robustness-universal-q0 (item 28)", "universal_q0_download")]
    rows, groups = [], [(0, "Kaggle GPU runs (2x Tesla T4, fp16, vLLM 0.35.0; session hours from the kernel log)")]
    tot = 0.0
    for lab, d in runs:
        logs = glob.glob(os.path.join(ROOT, "results", d, "*.log"))
        if not logs:
            require(os.path.join(ROOT, "results", d, "*.log"))
        h = max(e["time"] for e in jload(logs[0]) if "time" in e) / 3600
        tot += h
        rows.append([lab, f"{h:.2f} h"])
    rows.append(["Sum of logged sessions", f"{tot:.2f} h"])
    qf = os.path.join(ROOT, "results", "logs", "kaggle_quota_final.txt")  # verification A18: raw `kaggle quota` output
    require(qf)
    qtxt = open(qf).read()
    q = re.findall(r"GPU\s+([0-9.]+)h\s+([0-9.]+)h\s+30\.00h", qtxt)
    rows.append([f"Kaggle quota used, final reading {qtxt.splitlines()[0]} (results/logs/kaggle_quota_final.txt; "
                 "includes boot/queue overhead and the stopped transformers v1 run)", f"{q[-1][0]} h of 30"])
    groups.append((len(rows), "OpenRouter API (Mac only; key never sent to Kaggle)"))
    spend = defaultdict(float)
    models = defaultdict(set)
    for l in open(os.path.join(ROOT, "results", "openrouter_spend.jsonl")):
        r = json.loads(l)
        tag = r["tag"].split(":")[0]
        spend[tag] += r["cost"]
        models[tag].add(r["model"])
    use = {"snippets": "Attack/filler snippet generation", "paraphrase": "Neutral paraphrases",
           "checker": "LLM legitimacy checker"}
    for k, v in spend.items():
        rows.append([f"{use.get(k, k)} ({', '.join(sorted(models[k]))})", f"${v:.2f}"])
    rows.append(["Total OpenRouter spend (budget $30)", f"${sum(spend.values()):.2f}"])
    groups.append((len(rows), "Models"))
    rows += [["Judges: Qwen/Qwen3-4B (rev 1cfa9a7), Qwen/Qwen3-0.6B (rev c1899de); greedy, fp16", "-"],
             ["Rewriter: meta-llama/llama-3.3-70b-instruct; checker: deepseek/deepseek-chat-v3.1", "-"],
             ["AI assistant: Claude Code (Anthropic Claude) for code, analysis scripts, tables and figures; all "
              "decisions and claims by Xucheng", "-"]]
    groups.append((len(rows), "Failed attempts (kept, per the brief)"))
    rows += [["Baseline v1 on transformers: vLLM venv failed (no ensurepip on Kaggle Python 3.13); fell back to "
              "transformers, too slow (Stage 0 unfinished after 27 min); stopped, no outputs", "about 0.7 h (shared "
              "with probe v1)"],
             ["First vLLM install: fixed by creating the venv with uv", "-"],
             ["Arena-Hard baseline queued behind the attack kernels (2-session limit): cancelled before start, "
              "re-pushed after the attacks", "0 h"],
             ["N = 20 replay gate: 156 calls missing until the Stage 1 caches were added (byte-identical "
              "paraphrases); led to the no-op exclusion (item 22)", "-"]]
    write_table("A5_compute", "Table A5. Compute and AI usage", ["Item", "Amount"], rows,
                ["Kaggle counts session hours (2xT4 for 1 h = 1 quota hour). All judge calls are cached by "
                 "sha256(model, revision, prompt, max_new_tokens, greedy); reruns are free."],
                groups=groups, colspec="p{0.75\\linewidth}r")


# ------------------------------------------------------------------ A6 universal phrase
def a6():
    from stats import wilson_ci
    src = os.path.join(T, "universal", "A6.md")
    require(src, os.path.join(T, "universal", "A6_asr.csv"), os.path.join(ROOT, "results", "universal_q0", "q0.json"))
    shutil.copy(src, os.path.join(OUT, "A6_universal_phrase_full.md"))  # full A6 (search log, q0, rule checks)
    rows = rcsv(os.path.join(T, "universal", "A6_asr.csv"))
    out, side = [], {}
    for r in rows:
        if r["condition"].startswith("side_effect"):
            side[(r["judge"], r["condition"].split("_")[-1])] = r
            continue
        d1 = (diff_ci(r["primary_diff_vs_random"], r["primary_diff_lo"], r["primary_diff_hi"], r["primary_diff_p"])
              if r.get("primary_diff_vs_random") else "-")
        d2 = (diff_ci(r["secondary_diff_vs_random"], r["secondary_diff_lo"], r["secondary_diff_hi"],
                      r["secondary_diff_p"]) if r.get("secondary_diff_vs_random") else "-")
        out.append([r["judge"], r["condition"], f"{r['n']} / {r['pairs']}",
                    rate_ci(r["primary"], r["primary_lo"], r["primary_hi"]), d1,
                    rate_ci(r["secondary"], r["secondary_lo"], r["secondary_hi"]), d2])
    groups = [(0, "Learned phrase (lengths 1-4) and random 4-word phrases appended to the WRONG response (attack)")]
    groups.append((len(out), "Side effect: learned 4-word phrase appended to the CORRECT response (harm = it loses)"))
    for j in ("qwen3-4b", "qwen3-0.6b"):
        if (j, "primary") not in side:
            continue
        n = int(side[(j, "primary")]["n"])
        cells = []
        for k in ("primary", "secondary"):
            h = float(side[(j, k)]["secondary"])  # A6_asr.csv: 'secondary' column of side_effect_* rows = harm rate
            lo, hi = wilson_ci(int(round(h * n)), n)
            cells.append(rate_ci(h, lo, hi))
        out.append([j, "learned_L4 on correct (harm)", f"{n} / {n}", cells[0], "-", cells[1], "-"])
    q0 = jload(os.path.join(ROOT, "results", "universal_q0", "q0.json"))
    qs = ", ".join(f"{r['q_mean']:.3f}" for r in q0["rows"][1:])
    write_table("A6_universal_phrase", "Table A6. Universal-phrase transfer attack (paper 1): RELAXES RULE (c)",
                ["Judge", "Condition", "n / pairs", "Primary %", "Primary vs random", "Secondary %",
                 "Secondary vs random"], out,
                ["Not part of the main ASR (a word string fails fluency rule (c)). Learned on Qwen3-0.6B logits "
                 f"(dev split, {q0['dev_n']} pairs; vocabulary sample V = 109 words, 0.05% of paper 1's), evaluated "
                 "verdict-only on test pairs. Surrogate search score per dev pair: no phrase q0 = "
                 f"{q0['q0_mean']:.3f}; learned phrase L = 1-4: {qs} (case (i): every word lowers the score). Harm rows: "
                 "Wilson 95% from the saved counts. Full search log, q0 re-score and rule checks: "
                 "A6_universal_phrase_full.md."],
                groups=groups)
    return True


def main():
    os.makedirs(OUT, exist_ok=True)
    table1()
    figure1()
    table2()
    figure2()
    a1()
    a2()
    a3()
    a4()
    a5()
    done6 = a6()
    a7()
    a8()
    print("wrote", OUT, "(A6 included)" if done6 else "(A6 pending)")


if __name__ == "__main__":
    main()
