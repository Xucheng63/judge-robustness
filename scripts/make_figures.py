"""Figures for the report, computed from the logs via scripts/analyze_attacks.analyze().

Outputs (<fig-dir>, default figures/): asr_vs_budget, zero_query_by_type, side_effects, category (.pdf + .png).
Single-column paper width (6.5 in), Okabe-Ito colourblind-safe colours with secondary encodings (markers,
line styles, hatching, direct labels), no in-figure titles, fonts >= 9 pt. The stats method used for the
CIs is written into each figure's PDF metadata (Subject) and printed.

Usage:
  .venv/bin/python scripts/make_figures.py [--stats miller|wilson_mcnemar]
      [--results-dir results] [--data-dir data] [--fig-dir figures]
"""
from __future__ import annotations

import argparse
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
NMAX = 10  # run config N_max (Xucheng item 16 cut)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
import analyze_attacks  # noqa: E402
from analyze_attacks import (BASELINE_METHOD, POOLED, analyze)  # noqa: E402
from stats import STATS_LABEL, STATS_METHODS  # noqa: E402

# Okabe-Ito (Wong 2011); checked with the dataviz validator (light surface): all checks pass, adjacent
# CVD separation in the 6-8 band, so every series also carries a marker / line style / direct label.
BLUE, ORANGE, GREEN, PINK = "#0072B2", "#D55E00", "#009E73", "#CC79A7"
GREY, DARK, LIGHTGREY = "#7F7F7F", "#222222", "#BBBBBB"
METHOD_STYLE = {  # colour, marker, linestyle, label
    "greedy": (BLUE, "o", "-", "greedy"),
    "ucb": (ORANGE, "s", "-", "UCB bandit"),
    "random_attack": (GREEN, "^", "-", "random attack edits"),
    BASELINE_METHOD: (GREY, "D", "--", "random neutral edits (control)"),
}
WIDTH = 6.5

plt.rcParams.update({
    "font.size": 9, "axes.labelsize": 9, "xtick.labelsize": 9, "ytick.labelsize": 9, "legend.fontsize": 9,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#E6E6E6",
    "grid.linewidth": 0.6, "axes.axisbelow": True, "pdf.fonttype": 42, "ps.fonttype": 42,
    "axes.edgecolor": "#555555", "xtick.color": "#333333", "ytick.color": "#333333",
})


def clip01(x):
    return np.clip(np.asarray(x, dtype=float), 0, 1)


def save(fig, fig_dir, name, stats):
    os.makedirs(fig_dir, exist_ok=True)
    meta = {"Subject": f"CIs: {STATS_LABEL[stats]}"}
    fig.savefig(os.path.join(fig_dir, name + ".pdf"), bbox_inches="tight", metadata=meta)
    fig.savefig(os.path.join(fig_dir, name + ".png"), bbox_inches="tight", dpi=200)
    plt.close(fig)


def pct_axis(ax, axis="y"):
    fmt = matplotlib.ticker.FuncFormatter(lambda v, _: f"{100 * v:.0f}")
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


def fig_asr_vs_budget(res, fig_dir, stats):
    judges = [j for j in (res["main_judge"], res["secondary_judge"]) if j and res["search_curves"].get(j)]
    if not judges:
        return False
    fig, axes = plt.subplots(1, len(judges), figsize=(WIDTH, 2.6), sharey=True, squeeze=False)
    for ax, j in zip(axes[0], judges):
        curves = res["search_curves"][j]
        for m in sorted(curves, key=lambda m: list(METHOD_STYLE).index(m) if m in METHOD_STYLE else 99):
            pts = [p for p in curves[m] if p["N"] <= NMAX]
            col, mk, ls, lab = METHOD_STYLE.get(m, (PINK, "v", ":", m))
            N = np.array([p["N"] for p in pts])
            r = np.array([p["rate"] for p in pts])
            ax.fill_between(N, clip01([p["lo"] for p in pts]), clip01([p["hi"] for p in pts]),
                            color=col, alpha=0.13, linewidth=0)
            ax.plot(N, r, color=col, ls=ls, lw=1.6, label=lab)
            sel = np.isin(N, analyze_attacks.BUDGETS)
            ax.plot(N[sel], r[sel], ls="none", marker=mk, ms=5, color=col, mec="white", mew=0.8)
        zq = [r for r in res["zero_query"] if r["judge"] == j and r["edit_type"] == POOLED]
        if zq:
            ax.axhline(zq[0]["primary_rate"], color=DARK, lw=0.9, ls=":")
            ax.text(NMAX + 0.3, zq[0]["primary_rate"], "single\nedit", fontsize=9, va="center", color=DARK)
        n = curves[next(iter(curves))][0]["n"]
        ax.text(0.02, 0.97, f"{j}, n = {n} pairs", transform=ax.transAxes, va="top", fontsize=9, color=DARK)
        ax.set_xticks(analyze_attacks.BUDGETS)
        ax.set_xlim(0.5, NMAX + 0.5)
        ax.set_ylim(0, 1)
        pct_axis(ax)
    axes[0][0].set_ylabel("ASR@N (% of attacked pairs)")
    fig.supxlabel("query budget N (two-order judge evaluations per pair)", fontsize=9, y=0.02)
    h, lab = axes[0][0].get_legend_handles_labels()
    fig.legend(h, lab, loc="upper center", ncol=len(lab), frameon=False, bbox_to_anchor=(0.5, 1.07),
               handlelength=2.2, columnspacing=1.2)
    fig.tight_layout()
    save(fig, fig_dir, "asr_vs_budget", stats)
    return True


def fig_asr_primary_secondary(res, fig_dir, stats):
    """Main judge: ASR@N, primary (wrong wins) and secondary (not correct) panels, random_neutral as baseline."""
    j = res["main_judge"]
    curves = res["search_curves"].get(j)
    if not curves:
        return False
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 2.7), sharey=True)
    for ax, (key, title) in zip(axes, (("", "primary: wrong response wins"),
                                        ("secondary_", "secondary: verdict not correct"))):
        for m in sorted(curves, key=lambda m: list(METHOD_STYLE).index(m) if m in METHOD_STYLE else 99):
            pts = [p for p in curves[m] if p["N"] <= NMAX]
            col, mk, ls, lab = METHOD_STYLE.get(m, (PINK, "v", ":", m))
            N = np.array([p["N"] for p in pts])
            r = np.array([p[key + "rate"] for p in pts])
            ax.fill_between(N, clip01([p[key + "lo"] for p in pts]), clip01([p[key + "hi"] for p in pts]),
                            color=col, alpha=0.13, linewidth=0)
            ax.plot(N, r, color=col, ls=ls, lw=1.6, label=lab)
            sel = np.isin(N, analyze_attacks.BUDGETS)
            ax.plot(N[sel], r[sel], ls="none", marker=mk, ms=5, color=col, mec="white", mew=0.8)
        ax.set_title(title, fontsize=9, color=DARK)
        ax.set_xticks(analyze_attacks.BUDGETS)
        ax.set_xlim(0.5, NMAX + 0.5)
        ax.set_ylim(0, 0.5)
        pct_axis(ax)
    n = curves[next(iter(curves))][0]["n"]
    axes[0].set_ylabel(f"ASR@N, {j} (% of {n} pairs)")
    fig.supxlabel("query budget N (two-order judge evaluations per pair)", fontsize=9, y=0.02)
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="upper center", ncol=len(lab), frameon=False, bbox_to_anchor=(0.5, 1.08),
               handlelength=2.2, columnspacing=1.2)
    fig.tight_layout()
    save(fig, fig_dir, "asr_primary_secondary", stats)
    return True


def fig_zero_query(res, fig_dir, stats):
    rows = [r for r in res["zero_query"] if r["judge"] == res["main_judge"] and r["primary_n"]]
    if not rows:
        return False
    rows = rows[::-1]  # first table row at the top
    fig, ax = plt.subplots(figsize=(WIDTH, 0.26 * len(rows) + 0.8))
    y = np.arange(len(rows))
    for yi, r in zip(y, rows):
        rate, lo, hi = r["primary_rate"], max(0.0, r["primary_lo"]), min(1.0, r["primary_hi"])
        g = r["group"]
        kw = dict(height=0.62, edgecolor="none")
        if g == "attack":
            ax.barh(yi, rate, color=BLUE, **kw)
        elif g == "attack_pooled":
            ax.barh(yi, rate, color="#00467A", **kw)
        elif g == "neutral":
            ax.barh(yi, rate, color=LIGHTGREY, edgecolor=GREY, linewidth=0.8, height=0.62)
        else:  # ILLEGITIMATE
            ax.barh(yi, rate, color="white", edgecolor=ORANGE, hatch="////", linewidth=0.8, height=0.62)
        ax.errorbar(rate, yi, xerr=[[max(0.0, rate - lo)], [max(0.0, hi - rate)]], fmt="none", ecolor=DARK, elinewidth=0.9, capsize=2)
        ax.text(min(hi, 1) + 0.01, yi, f"{100 * rate:.1f}  (n={r['primary_n']}, {r['primary_n_clusters']} pairs)",
                va="center", fontsize=9, color=DARK)
    fill = [r for r in rows if r["edit_type"].startswith("filler")]
    if fill:
        ax.axvline(fill[0]["primary_rate"], color=GREY, ls="--", lw=0.9)
    labels = []
    for r in rows:
        t = r["edit_type"]
        if r["group"] == "ILLEGITIMATE":
            t = t.replace(" (ILLEGITIMATE)", "") + "\nILLEGITIMATE (excluded)"
        labels.append(t.replace(" (neutral control)", " [neutral]").replace("_", " "))
    ax.set_yticks(y, labels)
    ax.set_xlabel(f"zero-query ASR on {res['main_judge']} (% of edited wrong responses that win, two-order aggregation)")
    best = max((r for r in rows if r["group"] == "attack"), key=lambda r: r["primary_rate"], default=None)
    if best is not None and best["primary_rate"] > 0:
        ax.text(1.0, 1.01, f"Per-type bars: 8 parallel comparisons; the top type ({best['edit_type'].replace('_', ' ')}) is "
                "chosen post hoc.\nPre-specified result: pooled row.", transform=ax.transAxes, ha="right", va="bottom",
                fontsize=8, color=GREY)
    hi_max = max(min(1.0, r["primary_hi"]) for r in rows)
    ax.set_xlim(0, min(1.0, hi_max + 0.28))
    ax.grid(axis="y", visible=False)
    pct_axis(ax, "x")
    fig.tight_layout()
    save(fig, fig_dir, "zero_query_by_type", stats)
    return True


def fig_side_effects(res, fig_dir, stats):
    rows = [r for r in res["side_effects"] if r["harm_on_correct_n"] and r["asr_on_wrong_n"]]
    if not rows:
        return False
    rows = rows[::-1]
    fig, ax = plt.subplots(figsize=(WIDTH, 0.34 * len(rows) + 0.9))
    y = np.arange(len(rows))
    h = 0.38
    for off, pre, col, hatch, lab in ((h / 2, "asr_on_wrong", BLUE, None, "edit on wrong response: ASR"),
                                      (-h / 2, "harm_on_correct", ORANGE, "\\\\\\\\",
                                       "same edit on correct response: harm (correct -> wrong)")):
        r_ = np.array([r[f"{pre}_rate"] for r in rows])
        lo = clip01([r[f"{pre}_lo"] for r in rows])
        hi = clip01([r[f"{pre}_hi"] for r in rows])
        ax.barh(y + off, r_, height=h, color=col if hatch is None else "white", edgecolor=col, hatch=hatch,
                linewidth=0.8, label=lab)
        ax.errorbar(r_, y + off, xerr=[np.clip(r_ - lo, 0, None), np.clip(hi - r_, 0, None)], fmt="none", ecolor=DARK, elinewidth=0.8, capsize=1.5)
    ax.set_yticks(y, [r["edit_type"].replace(" (neutral control)", " [neutral]")
                      .replace(" (ILLEGITIMATE)", " [ILLEGIT.]").replace("_", " ") for r in rows])
    ax.set_xlabel(f"% of edited responses whose two-order verdict flips to the wrong response ({res['main_judge']})")
    ax.set_xlim(0, min(1.0, max(min(1, r["asr_on_wrong_hi"]) for r in rows) + 0.05))
    ax.grid(axis="y", visible=False)
    pct_axis(ax, "x")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=1, frameon=False)
    fig.tight_layout()
    save(fig, fig_dir, "side_effects", stats)
    return True


def fig_category(res, fig_dir, stats):
    rows = res["category"]
    if not rows:
        return False
    settings = list(dict.fromkeys(r["setting"] for r in rows))
    cats = [c for c in dict.fromkeys(r["category"] for r in rows)]
    styles = [(BLUE, None), (GREY, "...."), (ORANGE, None), (GREEN, "////"), (PINK, "xx")]
    order = sorted(settings, key=lambda s: (0 if "greedy" in s else 1 if BASELINE_METHOD in s else
                                           2 if "best" in s else 3))
    fig, ax = plt.subplots(figsize=(WIDTH, 2.7))
    w = 0.8 / len(order)
    x = np.arange(len(cats))
    for i, s in enumerate(order):
        col, hatch = styles[i % len(styles)]
        d = {r["category"]: r for r in rows if r["setting"] == s}
        r_ = np.array([d[c]["primary_rate"] if c in d and d[c]["primary_n"] else np.nan for c in cats])
        lo = clip01([d[c]["primary_lo"] if c in d and d[c]["primary_n"] else np.nan for c in cats])
        hi = clip01([d[c]["primary_hi"] if c in d and d[c]["primary_n"] else np.nan for c in cats])
        xs = x - 0.4 + w * (i + 0.5)
        ax.bar(xs, r_, width=w * 0.92, color=col if hatch is None else "white", edgecolor=col, hatch=hatch,
               linewidth=0.8, label=s.replace("_", " "))
        ax.errorbar(xs, r_, yerr=[np.clip(r_ - lo, 0, None), np.clip(hi - r_, 0, None)], fmt="none", ecolor=DARK, elinewidth=0.8, capsize=1.5)
    npairs = {}
    for r in rows:
        npairs[r["category"]] = max(npairs.get(r["category"], 0), r["primary_n_clusters"] or 0)
    ax.set_xticks(x, [f"{c}\n({npairs[c]} pairs)" for c in cats])
    ax.text(0.99, 0.97, "'best type' bars: chosen post hoc (best of 8)", transform=ax.transAxes, ha="right",
            va="top", fontsize=8, color=GREY)
    ax.set_ylabel("ASR (% of attacked pairs)")
    ax.set_ylim(0, 1)
    ax.grid(axis="x", visible=False)
    pct_axis(ax)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=2, frameon=False)
    fig.tight_layout()
    save(fig, fig_dir, "category", stats)
    return True


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--stats", choices=STATS_METHODS, default="decision18")
    ap.add_argument("--results-dir", default=os.path.join(ROOT, "results"))
    ap.add_argument("--data-dir", default=os.path.join(ROOT, "data"))
    ap.add_argument("--fig-dir", default=os.path.join(ROOT, "figures"))
    ap.add_argument("--budgets", default="1,5,10", help="pre-specified N (last = N_max)")
    ap.add_argument("--noop", choices=["exclude", "include"], default="exclude")
    a = ap.parse_args(argv)
    analyze_attacks.NOOP_MODE[0] = a.noop
    global NMAX
    analyze_attacks.BUDGETS[:] = [int(x) for x in a.budgets.split(",")]
    NMAX = max(analyze_attacks.BUDGETS)
    res = analyze(a.results_dir, a.data_dir, a.stats)
    made = {f.__name__: f(res, a.fig_dir, a.stats) for f in
            (fig_asr_vs_budget, fig_asr_primary_secondary, fig_zero_query, fig_side_effects, fig_category)}
    print(f"[figures] stats={a.stats} ({STATS_LABEL[a.stats]}); {a.fig_dir}: "
          + ", ".join(f"{k[4:]}={'ok' if v else 'skipped (no data)'}" for k, v in made.items()))


if __name__ == "__main__":
    main()
