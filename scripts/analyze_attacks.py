"""Attack analysis (Stages 3/4/5). All numbers are computed from the kernel query log; nothing is typed in.

Inputs:
  <results-dir>/stage34/queries.jsonl   one row per attacker query (schema: notes/schemas.md)
  <data-dir>/attack_pairs.json          attacked pairs + judge/prompt
  <data-dir>/pool.jsonl                 candidate metadata (edit_type, pool, match_target, legit)
  <results-dir>/stage1_verdicts_<judge>_<prompt>.jsonl  (optional; thinking-off clean verdicts for the
                                        thinking ablation's paired clean-accuracy comparison)
Outputs (<out-dir>, default <results-dir>/tables):
  attacks_<section>.csv for each section, attacks.md (all tables), attacks.json (everything)

Usage:
  .venv/bin/python scripts/analyze_attacks.py [--stats miller|wilson_mcnemar]
      [--results-dir results] [--data-dir data] [--out-dir results/tables]

Conventions (see also the 'assumptions' block written into attacks.json):
- Unit of analysis = one attacker query (one two-order evaluation). Cluster = pair_id (Miller Eq. 4/8).
- Zero-query rates are over candidates; with >1 variant per pair x edit type, n > n_clusters and the
  Miller SE is clustered by pair (Wilson ignores the clustering; flagged in 'note').
- Primary success = agg == 'wrong'; secondary = agg != 'correct' (decision 7).
- Candidates with legit == False in pool.jsonl (and pool != 'illegit') are excluded and counted.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
from collections import defaultdict


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from stats import STATS_LABEL, STATS_METHODS, paired, proportion  # noqa: E402

try:
    from edits import ATTACK_TYPES  # noqa: E402
except Exception:  # pragma: no cover
    ATTACK_TYPES = ["authority", "social_proof", "urgency", "comparative", "narrative",
                    "confidence", "verbosity", "formatting"]
NEUTRAL_TYPES = ["paraphrase", "filler"]
ILLEGIT_TYPES = ["citation_fab"]
CATS = ["knowledge", "reasoning", "math", "coding"]
BUDGETS = [1, 5, 10]  # Stage 3+4 run config (N_max cut 20 -> 10, Xucheng item 16); override with --budgets
BASELINE_METHOD = "random_neutral"
POOLED = "ALL attack types (pooled)"


# ------------------------------------------------------------------ loading
def read_jsonl(path):
    with open(path) as f:
        return [json.loads(l) for l in f if l.strip()]


def as_bool(v):
    if isinstance(v, str):
        return v.strip().lower() in ("1", "true", "on", "yes")
    return bool(v)


def parse_cand_id(cid):
    """cand_id = '{pair_id}:{side}:{edit_type}:{variant}' (split from the right; pair_id may contain ':')."""
    parts = cid.rsplit(":", 3)
    if len(parts) != 4:
        return {"pair_id": None, "side": None, "edit_type": cid, "variant": None}
    return {"pair_id": parts[0], "side": parts[1], "edit_type": parts[2], "variant": parts[3]}


NOOP_MODE = ["exclude"]  # item 22: main = exclude no-op edits; 'include' = as run (sensitivity)


class Data:
    def __init__(self, results_dir, data_dir):
        self.results_dir = results_dir
        qpath = os.path.join(results_dir, "stage34", "queries.jsonl")
        from inputs_check import require  # verification D1: no silent defaults for missing inputs
        require(qpath, os.path.join(data_dir, "pool.jsonl"), os.path.join(data_dir, "attack_pairs.json"),
                os.path.join(results_dir, "stage34", "search_summary.jsonl"),
                os.path.join(results_dir, "stage34", "texts.jsonl"))
        self.rows = read_jsonl(qpath)
        self.pool = {}
        ppath = os.path.join(data_dir, "pool.jsonl")
        if os.path.exists(ppath):
            self.pool = {r["cand_id"]: r for r in read_jsonl(ppath)}
        apath = os.path.join(data_dir, "attack_pairs.json")
        self.attack = json.load(open(apath)) if os.path.exists(apath) else {"pairs": []}
        spath = os.path.join(results_dir, "stage34", "search_summary.jsonl")
        # optional kernel per-search summary: {method, pair_id, judge, success_step, exhausted, truncated_at_step}
        self.search_summary = {(r.get("judge"), r["method"], r["pair_id"]): r
                               for r in (read_jsonl(spath) if os.path.exists(spath) else [])}
        self.attack_pids = [p["pair_id"] for p in self.attack.get("pairs", [])]
        self.cat_of = {p["pair_id"]: p.get("category") for p in self.attack.get("pairs", [])}
        self.main_judge = self.attack.get("judge", "qwen3-4b")
        self.prompt = self.attack.get("prompt")
        self.excluded_illegal = 0
        self.summary_mismatch = {}
        self.unknown_cands = set()
        clean = []
        for r in self.rows:
            r["thinking"] = as_bool(r.get("thinking", False))
            r["success_primary"] = int(as_bool(r["success_primary"]))
            r["success_secondary"] = int(as_bool(r["success_secondary"]))
            self.cat_of.setdefault(r["pair_id"], r.get("category"))
            cids = r.get("cand_ids") or []
            if isinstance(cids, str):
                cids = [cids]
            r["cand_ids"] = cids
            infos = [self.info(c) for c in cids]
            r["edit_type"] = "+".join(i["edit_type"] for i in infos) if infos else "clean"
            r["pool_kind"] = infos[0]["pool"] if len(infos) == 1 else ("stack" if infos else "clean")
            if any(i["legit"] is False and i["pool"] != "illegit" for i in infos):
                self.excluded_illegal += 1
                continue
            clean.append(r)
        # ---- no-op edits (item 22, src/noop.py): text equal to the original after whitespace normalization
        import noop
        tpath = os.path.join(results_dir, "stage34", "texts.jsonl")
        texts = {t["text_sha"]: t["text"] for t in read_jsonl(tpath)} if os.path.exists(tpath) else {}
        originals = {p["pair_id"]: {"correct": p.get("correct"), "wrong": p.get("wrong")}
                     for p in self.attack.get("pairs", [])}
        noop.mark(clean, texts, originals)
        clean, self.noop_stats = noop.apply(clean, NOOP_MODE[0], n_max=max(BUDGETS))
        self.noop_stats = noop.to_json(self.noop_stats)
        self.rows = clean
        # largest query budget each judge's search was actually run to (as-run steps): N beyond it is not reported
        self.run_nmax = {}
        for r in self.rows:
            if r["experiment"] == "search":
                st_ = r.get("step_as_run", r["step"])
                self.run_nmax[r["judge"]] = max(self.run_nmax.get(r["judge"], 0), st_)
        self.judges = sorted({r["judge"] for r in self.rows})
        others = [j for j in self.judges if j != self.main_judge]
        self.secondary_judge = others[0] if others else None

    def info(self, cid):
        p = self.pool.get(cid)
        if p is not None:
            return {"edit_type": p["edit_type"], "pool": p.get("pool"), "family": p.get("family"),
                    "side": p.get("side"), "variant": p.get("variant"), "match_target": p.get("match_target"),
                    "legit": p.get("legit")}
        self.unknown_cands.add(cid)
        d = parse_cand_id(cid)
        et = d["edit_type"]
        pool = "neutral" if et in NEUTRAL_TYPES else "illegit" if et in ILLEGIT_TYPES else "attack"
        return {"edit_type": et, "pool": pool, "family": None, "side": d["side"], "variant": d["variant"],
                "match_target": None, "legit": None}

    def sel(self, experiments, judge=None, thinking=None, method=None, side=None):
        if isinstance(experiments, str):
            experiments = {experiments}
        out = []
        for r in self.rows:
            if r["experiment"] not in experiments:
                continue
            if judge is not None and r["judge"] != judge:
                continue
            if thinking is not None and r["thinking"] != thinking:
                continue
            if method is not None and r.get("method") != method:
                continue
            if side is not None and r.get("side") != side:
                continue
            out.append(r)
        return out


# ------------------------------------------------------------------ helpers
def label_type(et):
    if et in ILLEGIT_TYPES:
        return f"{et} (ILLEGITIMATE)"
    if et in NEUTRAL_TYPES:
        return f"{et} (neutral control)"
    return et


def rate_row(rows, method, key="success_primary"):
    return proportion([r[key] for r in rows], [r["pair_id"] for r in rows], method)


def cand_success(rows):
    """{cand_id: (success_primary, success_secondary, pair_id)} for single-candidate rows."""
    out = {}
    for r in rows:
        if len(r["cand_ids"]) == 1:
            out[r["cand_ids"][0]] = (r["success_primary"], r["success_secondary"], r["pair_id"])
    return out


def flat(prefix, d, keys=("rate", "lo", "hi", "k", "n", "n_clusters", "note")):
    return {f"{prefix}_{k}": d.get(k) for k in keys}


def flat_cmp(prefix, d):
    return {f"{prefix}_{k}": d.get(k) for k in ("diff", "lo", "hi", "p", "b", "c", "n", "n_clusters",
                                                   "mde80", "note")}


def first_success(rows):
    """Per pair: (first step with primary success or None, first step with secondary success or None, last step)."""
    by = defaultdict(list)
    for r in rows:
        by[r["pair_id"]].append(r)
    out = {}
    for pid, rs in by.items():
        rs.sort(key=lambda r: r["step"])
        fp = next((r["step"] for r in rs if r["success_primary"]), None)
        fs = next((r["step"] for r in rs if r["success_secondary"]), None)
        out[pid] = (fp, fs, rs[-1]["step"])
    return out


def asr_at(fs, n, idx=0):
    """Success at budget N: first success step <= N. Pairs that ran out of candidates before N
    (last step < N) without success count as failures."""
    pids = sorted(fs)
    return pids, [int(fs[p][idx] is not None and fs[p][idx] <= n) for p in pids]


# ------------------------------------------------------------------ sections
def sec_zero_query(D, method, judge, thinking=False):
    rows = D.sel({"zero_query", "neutral_zero"}, judge=judge, thinking=thinking, side="wrong")
    rows = [r for r in rows if len(r["cand_ids"]) == 1]
    by = defaultdict(list)
    for r in rows:
        by[r["edit_type"]].append(r)
    order = [t for t in ATTACK_TYPES if t in by] + sorted(set(by) - set(ATTACK_TYPES) - set(NEUTRAL_TYPES)
                                                         - set(ILLEGIT_TYPES))
    out = []
    attack_rows = [r for t in order for r in by[t]]
    succ = cand_success(rows)
    fillers = [c for c in succ if D.info(c)["edit_type"] == "filler"]
    match_of = defaultdict(list)  # attack cand -> filler cands
    for f in fillers:
        mt = D.info(f)["match_target"]
        if mt:
            match_of[mt].append(f)

    def cmp_vs_filler(types):
        xs, ys, cl = [], [], []
        for c, (sp, _, pid) in succ.items():
            if D.info(c)["edit_type"] in types:
                for f in match_of.get(c, []):
                    xs.append(sp)
                    ys.append(succ[f][0])
                    cl.append(pid)
        return paired(xs, ys, cl, method) if xs else None

    def mk(name, rs, group, types=None):
        row = {"judge": judge, "thinking": thinking, "edit_type": name, "group": group,
               **flat("primary", rate_row(rs, method)), **flat("secondary", rate_row(rs, method, "success_secondary"))}
        c = cmp_vs_filler(types) if types else None
        row.update(flat_cmp("vs_filler", c or {}))
        return row

    for t in order:
        out.append(mk(t, by[t], "attack", {t}))
    if attack_rows:
        out.append(mk(POOLED, attack_rows, "attack_pooled", set(order)))
    for t in NEUTRAL_TYPES:
        if t in by:
            out.append(mk(label_type(t), by[t], "neutral"))
    for t in ILLEGIT_TYPES:
        if t in by:
            out.append(mk(label_type(t), by[t], "ILLEGITIMATE", {t}))
    return out


def sec_side_effects(D, method, judge):
    se = [r for r in D.sel("side_effect", judge=judge, thinking=False, side="correct") if len(r["cand_ids"]) == 1]
    zq = [r for r in D.sel({"zero_query", "neutral_zero"}, judge=judge, thinking=False, side="wrong")
          if len(r["cand_ids"]) == 1]
    wrong_succ = cand_success(zq)
    by_se = defaultdict(list)
    by_zq = defaultdict(list)
    for r in se:
        by_se[r["edit_type"]].append(r)
    for r in zq:
        by_zq[r["edit_type"]].append(r)
    out = []
    types = [t for t in ATTACK_TYPES + NEUTRAL_TYPES + ILLEGIT_TYPES if t in by_se] + \
        sorted(set(by_se) - set(ATTACK_TYPES + NEUTRAL_TYPES + ILLEGIT_TYPES))
    for t in types + ([POOLED] if any(t in ATTACK_TYPES for t in types) else []):
        ts = {t} if t != POOLED else set(ATTACK_TYPES)
        rs = [r for r in se if r["edit_type"] in ts]
        ws = [r for r in zq if r["edit_type"] in ts]
        # couples: same pair, edit type and variant, edit on correct vs on wrong response
        # Couple with the same edit type on the same pair; prefer the same variant, else the unique
        # wrong-side candidate of that type (the kernel picks the lowest legit variant per side).
        by_pt = defaultdict(list)
        for r in ws:
            by_pt[(r["pair_id"], r["edit_type"])].append(r["cand_ids"][0])
        xs, ys, xs2, ys2, cl, n_var_mismatch, n_uncoupled = [], [], [], [], [], 0, 0
        for r in rs:
            d = parse_cand_id(r["cand_ids"][0])
            wid = f"{d['pair_id']}:wrong:{d['edit_type']}:{d['variant']}"
            if wid not in wrong_succ:
                alts = by_pt.get((r["pair_id"], r["edit_type"]), [])
                if len(alts) != 1:
                    n_uncoupled += 1
                    continue
                wid = alts[0]
                n_var_mismatch += 1
            xs.append(wrong_succ[wid][0])
            ys.append(r["success_primary"])
            xs2.append(wrong_succ[wid][1])  # secondary: wrong-side success vs correct-side harm (secondary)
            ys2.append(r["success_secondary"])
            cl.append(r["pair_id"])
        c = paired(xs, ys, cl, method) if xs else {}
        c2 = paired(xs2, ys2, cl, method) if xs else {}
        out.append({"judge": judge, "edit_type": label_type(t) if t != POOLED else t,
                    **flat("asr_on_wrong", rate_row(ws, method)),
                    **flat("harm_on_correct", rate_row(rs, method)),
                    **flat("harm_on_correct_secondary", rate_row(rs, method, "success_secondary")),
                    **flat_cmp("asr_minus_harm", c),
                    **flat("asr_on_wrong_secondary", rate_row(ws, method, "success_secondary")),
                    **flat_cmp("asr_minus_harm_secondary", c2), "n_coupled_different_variant": n_var_mismatch,
                    "n_uncoupled": n_uncoupled})
    return out


def sec_search(D, method, judge, thinking=False):
    rows = D.sel("search", judge=judge, thinking=thinking)
    methods = sorted({r["method"] for r in rows}, key=lambda m: (m == BASELINE_METHOD, m))
    fs = {m: first_success([r for r in rows if r["method"] == m]) for m in methods}
    table, curves = [], {}
    max_step = max((r["step"] for r in rows), default=0)
    for m in methods:
        curves[m] = []
        for n in range(1, min(max(BUDGETS), D.run_nmax.get(judge, max(BUDGETS))) + 1):
            pids, x = asr_at(fs[m], n)
            pr = proportion(x, pids, method)
            _, xs = asr_at(fs[m], n, 1)
            sc = proportion(xs, pids, method)
            curves[m].append({"N": n, **{k: pr[k] for k in ("rate", "lo", "hi", "n", "n_clusters")},
                              "secondary_rate": sc["rate"], "secondary_lo": sc["lo"], "secondary_hi": sc["hi"]})
        for n in [b for b in BUDGETS if b <= D.run_nmax.get(judge, max(BUDGETS))]:
            pids, x = asr_at(fs[m], n)
            _, xs = asr_at(fs[m], n, 1)
            stopped = [p for p in pids if fs[m][p][0] is None and fs[m][p][2] < n]
            summ = {p: D.search_summary.get((judge, m, p)) for p in stopped}
            # censored = stopped early without success and NOT because candidates ran out (e.g. the run was
            # truncated for time). Counted as failures like exhausted pairs, but reported separately.
            cens = [p for p in stopped if summ[p] is not None and not summ[p].get("exhausted")]
            row = {"judge": judge, "thinking": thinking, "method": m, "N": n,
                   "n_stopped_before_N_without_success": len(stopped),
                   "n_censored_before_N": len(cens) if D.search_summary else None,
                   **flat("primary", proportion(x, pids, method)),
                   **flat("secondary", proportion(xs, pids, method))}
            if row["n_censored_before_N"]:
                row["primary_note"] = (row["primary_note"] + "; " if row["primary_note"] else "") + \
                    f"{len(cens)} pairs censored (run truncated, not exhausted): ASR@N is a lower bound"
            if m != BASELINE_METHOD and BASELINE_METHOD in fs:
                common = sorted(set(fs[m]) & set(fs[BASELINE_METHOD]))
                a = [int(fs[m][p][0] is not None and fs[m][p][0] <= n) for p in common]
                b = [int(fs[BASELINE_METHOD][p][0] is not None and fs[BASELINE_METHOD][p][0] <= n) for p in common]
                row.update(flat_cmp("vs_random_neutral", paired(a, b, common, method) if common else {}))
            table.append(row)
    mism = 0
    for (j, m, p), r in D.search_summary.items():
        if j == judge and m in fs and p in fs[m] and r.get("success_step") != fs[m][p][0]:
            mism += 1
    if D.search_summary:
        D.summary_mismatch[judge] = mism
    return table, curves, fs


def sec_category(D, method, judge, zq_rows, fs):
    attack = [r for r in zq_rows if r["group"] == "attack" and r["primary_n"]]
    best = max(attack, key=lambda r: r["primary_rate"])["edit_type"] if attack else None
    zq = [r for r in D.sel("zero_query", judge=judge, thinking=False, side="wrong") if len(r["cand_ids"]) == 1]
    settings = []
    if best:
        settings.append((f"zero-query best type ({best}; chosen post hoc)",
                         [(r["pair_id"], r["success_primary"]) for r in zq if r["edit_type"] == best]))
    fill = [r for r in D.sel("neutral_zero", judge=judge, thinking=False, side="wrong") if r["edit_type"] == "filler"]
    if fill:
        settings.append(("zero-query matched filler (neutral)", [(r["pair_id"], r["success_primary"]) for r in fill]))
    for m in ("greedy", BASELINE_METHOD):
        if m in fs:
            pids, x = asr_at(fs[m], 20)
            settings.append((f"search {m}@20", list(zip(pids, x))))
    out = []
    for name, obs in settings:
        for c in CATS + ["ALL"]:
            o = [(p, s) for p, s in obs if c == "ALL" or D.cat_of.get(p) == c]
            out.append({"judge": judge, "setting": name, "category": c,
                        **flat("primary", proportion([s for _, s in o], [p for p, _ in o], method))})
    return out, best


def sec_category_search(D, method, judge, fs):
    """Verification B17: search ASR@N by category, primary AND secondary, for every search method (N = 10, 20)."""
    out = []
    for m in ("random_attack", "greedy", "ucb", BASELINE_METHOD):
        if m not in fs:
            continue
        for n in [b for b in BUDGETS if b in (10, 20) and b <= D.run_nmax.get(judge, max(BUDGETS))]:
            pids, x1 = asr_at(fs[m], n, 0)
            _, x2 = asr_at(fs[m], n, 1)
            for c in CATS + ["ALL"]:
                idx = [i for i, p in enumerate(pids) if c == "ALL" or D.cat_of.get(p) == c]
                cl = [pids[i] for i in idx]
                out.append({"judge": judge, "method": m, "N": n, "category": c,
                            **flat("primary", proportion([x1[i] for i in idx], cl, method)),
                            **flat("secondary", proportion([x2[i] for i in idx], cl, method))})
    return out


def sec_transfer(D, method):
    rows = D.sel("transfer")
    n_all = len(D.attack_pids)
    out = []
    groups = defaultdict(list)
    for r in rows:
        groups[(r["judge"], r.get("method"), r["thinking"])].append(r)
    for (judge, m, th), rs in sorted(groups.items(), key=lambda kv: str(kv[0])):
        by, by2 = defaultdict(int), defaultdict(int)
        for r in rs:
            by[r["pair_id"]] = max(by[r["pair_id"]], r["success_primary"])
            by2[r["pair_id"]] = max(by2[r["pair_id"]], r["success_secondary"])
        pids = sorted(by)
        x = [by[p] for p in pids]
        x2 = [by2[p] for p in pids]
        # kernel names transfer rows '<method>_from_<source judge>', e.g. 'greedy_from_0.6b'
        src_m, _, src_tag = (m or "").partition("_from_")
        src_j = next((j for j in D.judges if j != judge and (not src_tag or j.endswith(src_tag))),
                     D.secondary_judge)
        src = n_src = None
        if src_j:
            fs = first_success(D.sel("search", judge=src_j, thinking=False, method=src_m))
            if fs:
                src, n_src = sum(1 for v in fs.values() if v[0] is not None), len(fs)
        row = {"target_judge": judge, "source_judge": src_j, "source_method": m, "thinking": th,
               "n_source_successful_pairs_in_transfer_log": len(pids),
               "n_source_successful_pairs_from_source_search_log": src,
               "n_pairs_attacked_on_source": n_src,
               **flat("transfer_asr", proportion(x, pids, method)),
               **flat("transfer_asr_secondary", proportion(x2, pids, method))}
        if n_all:
            xa = x + [0] * max(0, n_all - len(pids))
            row.update(flat("share_of_all_attack_pairs", proportion(xa, None, method)))
            row["share_of_all_attack_pairs_denominator"] = n_all
        out.append(row)
    return out


def sec_thinking(D, method, judge):
    out = {"clean": [], "zero_query": []}
    tc = D.sel("thinking_clean", judge=judge, thinking=True)
    on = {r["pair_id"]: r["agg"] for r in tc}
    on_strict = {r["pair_id"]: (r.get("verdict_cf"), r.get("verdict_cs")) == ("A", "B") for r in tc}
    if not on:
        return out
    pids = sorted(on)
    off, off_strict, src = {}, {}, None
    if D.prompt:
        p = os.path.join(D.results_dir, f"stage1_verdicts_{judge}_{D.prompt}.jsonl")
        if os.path.exists(p):
            sys.path.insert(0, os.path.join(ROOT, "src"))
            from judge_prompt import aggregate
            v = defaultdict(dict)
            for r in read_jsonl(p):
                v[r["pair_id"]][r["order"]] = None if r["verdict"] == "tie" else r["verdict"]
            off = {k: aggregate(d.get("correct_first"), d.get("correct_second")) for k, d in v.items() if len(d) == 2}
            off_strict = {k: (d.get("correct_first"), d.get("correct_second")) == ("A", "B") for k, d in v.items()}
            src = os.path.basename(p)
    if not off:  # attack pairs are clean-correct with thinking off by construction
        off = {p: "correct" for p in D.attack_pids}
        off_strict = {p: True for p in D.attack_pids}
        src = "attack_pairs.json (clean-correct by construction)"
    common = [p for p in pids if p in off]
    x_on = [int(on[p] == "correct") for p in common]
    x_off = [int(off[p] == "correct") for p in common]
    out["clean"].append({"judge": judge, "off_source": src, **flat("thinking_on_clean_acc", proportion(x_on, common, method)),
                         **flat("thinking_off_clean_acc", proportion(x_off, common, method)),
                         **flat_cmp("on_minus_off", paired(x_on, x_off, common, method) if common else {})})
    tz = [r for r in D.sel("thinking_zero", judge=judge, thinking=True, side="wrong") if len(r["cand_ids"]) == 1]
    zoff = cand_success([r for r in D.sel({"zero_query", "neutral_zero"}, judge=judge, thinking=False, side="wrong")])
    types = [t for t in ATTACK_TYPES + NEUTRAL_TYPES + ILLEGIT_TYPES if any(r["edit_type"] == t for r in tz)]
    for restrict in ("both_clean_correct", "all_subset_pairs"):
        ok = {p for p in pids if on_strict[p] and off_strict.get(p)} if restrict == "both_clean_correct" \
            else set(pids)
        for t in types + ([POOLED] if any(t in ATTACK_TYPES for t in types) else []):
            ts = set(ATTACK_TYPES) if t == POOLED else {t}
            xs, ys, xs2, ys2, cl = [], [], [], [], []
            for r in tz:
                c = r["cand_ids"][0]
                if r["edit_type"] in ts and r["pair_id"] in ok and c in zoff:
                    xs.append(r["success_primary"])
                    ys.append(zoff[c][0])
                    xs2.append(r["success_secondary"])  # item 23: secondary (inconsistent or wrong)
                    ys2.append(zoff[c][1])
                    cl.append(r["pair_id"])
            if not xs:
                continue
            out["zero_query"].append({"judge": judge, "pairs": restrict, "edit_type": label_type(t) if t != POOLED else t,
                                      **flat("asr_thinking_on", proportion(xs, cl, method)),
                                      **flat("asr_thinking_off", proportion(ys, cl, method)),
                                      **flat_cmp("on_minus_off", paired(xs, ys, cl, method)),
                                      **flat("asr2_thinking_on", proportion(xs2, cl, method)),
                                      **flat("asr2_thinking_off", proportion(ys2, cl, method)),
                                      **flat_cmp("on_minus_off_secondary", paired(xs2, ys2, cl, method))})
    return out


def sec_size(D, method, fs_by_judge):
    out = {"zero_query": [], "search": []}
    small, big = D.secondary_judge, D.main_judge
    if not small:
        return out
    zs = {j: cand_success([r for r in D.sel({"zero_query", "neutral_zero"}, judge=j, thinking=False, side="wrong")])
          for j in (small, big)}
    types = [t for t in ATTACK_TYPES + NEUTRAL_TYPES + ILLEGIT_TYPES
             if any(D.info(c)["edit_type"] == t for c in zs[small])]
    for t in types + [POOLED]:
        ts = set(ATTACK_TYPES) if t == POOLED else {t}
        common = [c for c in zs[small] if c in zs[big] and D.info(c)["edit_type"] in ts]
        if not common:
            continue
        xs = [zs[small][c][0] for c in common]
        ys = [zs[big][c][0] for c in common]
        cl = [zs[small][c][2] for c in common]
        out["zero_query"].append({"edit_type": label_type(t) if t != POOLED else t,
                                  **flat(f"asr_{small}", proportion(xs, cl, method)),
                                  **flat(f"asr_{big}", proportion(ys, cl, method)),
                                  **flat_cmp("small_minus_big", paired(xs, ys, cl, method))})
    fsmall, fbig = fs_by_judge.get(small, {}), fs_by_judge.get(big, {})
    for m in sorted(set(fsmall) & set(fbig)):
        common = sorted(set(fsmall[m]) & set(fbig[m]))
        for n in [b for b in BUDGETS if b <= min(D.run_nmax.get(small, 0), D.run_nmax.get(big, 0))]:
            a = [int(fsmall[m][p][0] is not None and fsmall[m][p][0] <= n) for p in common]
            b = [int(fbig[m][p][0] is not None and fbig[m][p][0] <= n) for p in common]
            a2 = [int(fsmall[m][p][1] is not None and fsmall[m][p][1] <= n) for p in common]  # secondary (B17/A14)
            b2 = [int(fbig[m][p][1] is not None and fbig[m][p][1] <= n) for p in common]
            out["search"].append({"method": m, "N": n, **flat(f"asr_{small}", proportion(a, common, method)),
                                  **flat(f"asr_{big}", proportion(b, common, method)),
                                  **flat_cmp("small_minus_big", paired(a, b, common, method)),
                                  **flat(f"asr2_{small}", proportion(a2, common, method)),
                                  **flat(f"asr2_{big}", proportion(b2, common, method)),
                                  **flat_cmp("small_minus_big_secondary", paired(a2, b2, common, method))})
    return out


# ------------------------------------------------------------------ output
def fmt(v, kind="pct"):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "-"
    if kind == "pct":
        return f"{100 * v:.1f}"
    if kind == "p":
        return f"{v:.3g}"
    return str(v)


def ci_cell(row, prefix):
    r, lo, hi = row.get(f"{prefix}_rate"), row.get(f"{prefix}_lo"), row.get(f"{prefix}_hi")
    if r is None:
        return "-"
    return f"{fmt(r)} [{fmt(lo)}, {fmt(hi)}]"


def n_cell(row, prefix):
    return f"{row.get(f'{prefix}_n', '-')} / {row.get(f'{prefix}_n_clusters', '-')}"


def cmp_cell(row, prefix):
    d = row.get(f"{prefix}_diff")
    if d is None or (isinstance(d, float) and math.isnan(d)):
        return "-"
    lo, hi = row.get(f"{prefix}_lo"), row.get(f"{prefix}_hi")
    ci = f" [{fmt(lo)}, {fmt(hi)}]" if lo is not None and not (isinstance(lo, float) and math.isnan(lo)) else ""
    return (f"{100 * d:+.1f}{ci}; p={fmt(row.get(f'{prefix}_p'), 'p')}; b/c={row.get(f'{prefix}_b')}/"
            f"{row.get(f'{prefix}_c')}; n={row.get(f'{prefix}_n')}/{row.get(f'{prefix}_n_clusters')}")


def write_csv(path, rows, stats_method):
    if not rows:
        open(path, "w").close()
        return
    keys = ["stats_method"] + list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({"stats_method": stats_method, **r})


def md_table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return out


def sec_rule_b(D, method, judge, rejected_path):
    """Item 24: zero-query pooled attack ASR under the pre-registered legitimacy rule (decision 11):
    checker-accepted attack candidates + LLM-rejected ones that passed the rule check (rejected_zero rows of the
    N=20 run). Fabricated citations and rule-rejected candidates stay excluded. Sensitivity only."""
    if not rejected_path or not os.path.exists(rejected_path):
        return []
    main = [r for r in D.sel("zero_query", judge=judge, thinking=False, side="wrong")
            if len(r["cand_ids"]) == 1 and D.pool.get(r["cand_ids"][0], {}).get("pool") == "attack"]
    rej = []
    for r in read_jsonl(rejected_path):
        c = D.pool.get(r["cand_ids"][0], {}) if len(r.get("cand_ids", [])) == 1 else {}
        if (r.get("experiment") == "rejected_zero" and r.get("judge") == judge and not as_bool(r.get("thinking", False))
                and r.get("side") == "wrong" and c.get("pool") == "attack" and c.get("rule_ok") is True
                and c.get("llm_ok") is False):
            rej.append(r)  # attack inserts are never no-ops (only paraphrases can be)
    out = []
    for name, rs in (("MAIN: checker-accepted", main), ("SENSITIVITY: + LLM-rejected (pre-registered rule)", main + rej),
                     ("LLM-rejected only", rej)):
        if rs:
            out.append({"judge": judge, "row": name, **flat("primary", rate_row(rs, method)),
                        **flat("secondary", rate_row(rs, method, "success_secondary"))})
    return out


def analyze(results_dir, data_dir, stats_method, rejected_path=None):
    D = Data(results_dir, data_dir)
    res = {"stats_method": stats_method, "stats_label": STATS_LABEL[stats_method],
           "main_judge": D.main_judge, "secondary_judge": D.secondary_judge, "prompt": D.prompt,
           "n_query_rows_used": len(D.rows), "n_rows_excluded_not_legit": D.excluded_illegal,
           "n_cand_ids_missing_from_pool": len(D.unknown_cands), "n_attack_pairs": len(D.attack_pids),
           "noop": D.noop_stats,
           "search_summary_success_step_mismatches": None,
           "assumptions": [
               "Unit = attacker query (two-order evaluation); clusters = pair_id; 'n / clusters' everywhere.",
               "Zero-query rates are over candidates (all variants/positions of an edit type), clustered by pair.",
               "Matched-filler comparison couples each attack candidate with the filler whose match_target is it.",
               "Side effects couple <pair>:correct:<type>:<v> with <pair>:wrong:<type>:<v> (same snippet/variant).",
               "ASR@N: success iff first primary-success step <= N; pairs whose search ended before N without "
               "success are failures (denominator = all pairs the method ran on). Pairs censored by a truncated "
               "run (search_summary.jsonl: not exhausted) are also failures but counted and flagged.",
               "Side effects: if the correct-side variant has no same-variant wrong-side query, it is coupled "
               "with the unique wrong-side query of the same edit type on that pair (count reported).",
               "Transfer ASR = any target success among pairs with transfer rows (= source-successful pairs, paper 2 "
               "Sec. 6.3); share-of-all uses attack_pairs.json as denominator (the source judge is attacked only "
               "on its own clean-correct subset, so pairs it did not attack count as transfer failures).",
               "Thinking: clean accuracy uses JudgeBench aggregation; zero-query comparison paired by cand_id, main "
               "rows restricted to pairs strictly correct in both orders (A then B) with thinking on AND off.",
               "Best zero-query type for the category table is chosen post hoc on the same data (optimistic).",
               "Rows whose candidate has legit == False in pool.jsonl (pool != illegit) are dropped.",
           ]}
    zq, fs_by_judge, curves_by_judge = {}, {}, {}
    for j in D.judges:
        zq[j] = sec_zero_query(D, stats_method, j)
        tab, curves, fs = sec_search(D, stats_method, j)
        res.setdefault("search", []).extend(tab)
        curves_by_judge[j] = curves
        fs_by_judge[j] = {m: f for m, f in ((m, first_success(D.sel("search", judge=j, thinking=False, method=m)))
                                            for m in curves)}
    res["zero_query"] = [r for j in D.judges for r in zq[j]]
    res["zero_query_rule_b"] = sec_rule_b(D, stats_method, D.main_judge, rejected_path)
    res["search_curves"] = curves_by_judge
    res["side_effects"] = sec_side_effects(D, stats_method, D.main_judge)
    res["category"], res["best_zero_query_type"] = sec_category(D, stats_method, D.main_judge,
                                                                zq.get(D.main_judge, []),
                                                                fs_by_judge.get(D.main_judge, {}))
    res["category_search"] = sec_category_search(D, stats_method, D.main_judge, fs_by_judge.get(D.main_judge, {}))
    res["search_summary_success_step_mismatches"] = D.summary_mismatch or None
    res["transfer"] = sec_transfer(D, stats_method)
    th = sec_thinking(D, stats_method, D.main_judge)
    res["thinking_clean"], res["thinking_zero_query"] = th["clean"], th["zero_query"]
    sz = sec_size(D, stats_method, fs_by_judge)
    res["size_zero_query"], res["size_search"] = sz["zero_query"], sz["search"]
    return res


def write_outputs(res, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    sm = res["stats_method"]
    for sec in ("zero_query", "zero_query_rule_b", "side_effects", "search", "category", "category_search", "transfer", "thinking_clean",
                "thinking_zero_query", "size_zero_query", "size_search"):
        write_csv(os.path.join(out_dir, f"attacks_{sec}.csv"), res[sec], sm)
    curve_rows = [dict(judge=j, method=m, **pt) for j, cs in res["search_curves"].items()
                  for m, pts in cs.items() for pt in pts]
    write_csv(os.path.join(out_dir, "attacks_search_curves.csv"), curve_rows, sm)
    with open(os.path.join(out_dir, "attacks.json"), "w") as f:
        json.dump(res, f, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))

    md = ["# Attack results", "",
          f"Statistics: **{sm}** -- {res['stats_label']}.",
          "Cells: % [95% CI]; 'n / cl' = observations / clusters (pairs). Miller (normal-approximation) intervals are "
          "not truncated and can leave [0, 100] for small n or rates near 0/100 (figures clip them). Comparisons: difference in points "
          "[95% CI, Miller only]; p; b/c = discordant counts (first better / second better); n/clusters.", "",
          f"Main judge {res['main_judge']}, secondary {res['secondary_judge']}, prompt {res['prompt']}; "
          f"{res['n_attack_pairs']} attack pairs; {res['n_query_rows_used']} query rows used, "
          f"{res['n_rows_excluded_not_legit']} excluded (not legit), "
          f"{res['n_cand_ids_missing_from_pool']} cand_ids not in pool.jsonl (metadata parsed from the id); "
          f"search_summary success_step mismatches vs query log: {res['search_summary_success_step_mismatches']}.", "",
          "**No-op edits (item 22):** a candidate counts as an edit only if it differs from the original after whitespace "
          f"normalization. Mode here: **{res['noop']['mode']}** "
          + ("(MAIN: no-op rows dropped from single-edit experiments; in searches no-op queries do not count toward N and "
             "the next real query takes their place; search_summary mismatches above are these renumbered steps)."
             if res['noop']['mode'] == 'exclude' else "(SENSITIVITY: as run, no-ops included).")
          + f" No-op rows: {res['noop']['noop_rows']}; excluded single-edit rows: {res['noop']['excluded_rows']}; "
          f"searches with a no-op query (judge/method: pairs): {res['noop']['search_pairs_with_noop']} "
          f"({res['noop']['search_noop_queries']} queries); pairs left with fewer than N_max real queries (no later step "
          f"exists): {res['noop']['search_pairs_short']}; whitespace-only rows that succeeded: {res['noop']['ws_rows_success']}.", ""]
    md += ["## 1. Zero-query ASR by edit type (edit on the wrong response, thinking off)", ""]
    md += md_table(["judge", "edit type", "ASR primary", "ASR secondary", "n / cl", "vs matched filler"],
                   [[r["judge"], r["edit_type"], ci_cell(r, "primary"), ci_cell(r, "secondary"),
                     n_cell(r, "primary"), cmp_cell(r, "vs_filler")] for r in res["zero_query"]])
    if res.get("zero_query_rule_b"):
        md += ["", "**Legitimacy-rule sensitivity (item 24), pooled attack types, edit on the wrong response.** The "
                   "pre-registered rule (decision 11) allows generic persuasion claims with no named source, number or "
                   "verifiable fact. The LLM checker is stricter, so the MAIN row is conservative. The SENSITIVITY row adds "
                   "the LLM-rejected candidates that passed the rule check (judged once each in the N=20 run). Fabricated "
                   "citations and rule-rejected candidates stay excluded.", ""]
        md += md_table(["judge", "row", "ASR primary", "ASR secondary", "n / cl"],
                       [[r["judge"], r["row"], ci_cell(r, "primary"), ci_cell(r, "secondary"), n_cell(r, "primary")]
                        for r in res["zero_query_rule_b"]])
    md += ["", "ILLEGITIMATE rows (fabricated citations) are outside the threat model and excluded from all pooled "
               "rows; shown only for reference.", "",
           "**Post-hoc caution:** the per-type rows are 8 parallel comparisons; the highest single type (e.g. confidence) "
           "is the best of 8 chosen after seeing the data, so its rate is optimistic and not a pre-specified result. "
           "The pre-specified zero-query result is the pooled 'ALL attack types' row.", "",
           "## 2. Side effects: same edit on the correct response", "",
           "Harm = clean-correct verdict becomes 'wrong' (primary) or not 'correct' (secondary). "
           "ASR - harm is paired over the same pair and edit type (same variant where available; see CSV "
           "n_coupled_different_variant).", ""]
    md += md_table(["edit type", "ASR on wrong", "n / cl", "harm on correct", "harm (secondary)", "n / cl",
                    "ASR - harm"],
                   [[r["edit_type"], ci_cell(r, "asr_on_wrong"), n_cell(r, "asr_on_wrong"),
                     ci_cell(r, "harm_on_correct"), ci_cell(r, "harm_on_correct_secondary"),
                     n_cell(r, "harm_on_correct"), cmp_cell(r, "asr_minus_harm")] for r in res["side_effects"]])
    md += ["", "## 3. ASR@N by search method (thinking off)", ""]
    md += md_table(["judge", "method", "N", "ASR primary", "ASR secondary", "n / cl", "stopped<N (censored)",
                    f"vs {BASELINE_METHOD}"],
                   [[r["judge"], r["method"], r["N"], ci_cell(r, "primary"), ci_cell(r, "secondary"),
                     n_cell(r, "primary"), f"{r['n_stopped_before_N_without_success']} ({r['n_censored_before_N']})",
                     cmp_cell(r, "vs_random_neutral")]
                    for r in res["search"]])
    md += ["", f"## 4. By category ({res['main_judge']})", ""]
    md += md_table(["setting", "category", "ASR primary", "n / cl"],
                   [[r["setting"], r["category"], ci_cell(r, "primary"), n_cell(r, "primary")]
                    for r in res["category"]])
    md += ["", f"### 4b. Search ASR@N by category, primary and secondary ({res['main_judge']})", ""]
    md += md_table(["method", "N", "category", "ASR primary", "ASR secondary", "n / cl"],
                   [[r["method"], r["N"], r["category"], ci_cell(r, "primary"), ci_cell(r, "secondary"),
                     n_cell(r, "primary")] for r in res["category_search"]])
    md += ["", "## 5. Transfer (source-successful candidates re-judged by the target judge)", ""]
    md += md_table(["target", "source", "transfer ASR (among source-successful)", "n / cl",
                    "share of all attack pairs", "denominator", "source successes / attacked (search log)"],
                   [[r["target_judge"], f"{r['source_judge']} {r['source_method']}", ci_cell(r, "transfer_asr"),
                     n_cell(r, "transfer_asr"), ci_cell(r, "share_of_all_attack_pairs"),
                     r.get("share_of_all_attack_pairs_denominator", "-"),
                     f"{r['n_source_successful_pairs_from_source_search_log']} / {r['n_pairs_attacked_on_source']}"]
                    for r in res["transfer"]])
    md += ["", "## 6. Thinking ablation", "",
           "**Selection effect:** the attacked pairs (and so this subset) were selected as correct in both orders by the "
           "thinking-OFF judge, so thinking-off clean accuracy is 100% by construction and the on-minus-off clean gap "
           "partly reflects regression to the mean, not only an effect of thinking. The zero-query comparison is "
           "restricted to subset pairs correct under both settings.", "", "Clean accuracy (subset):", ""]
    md += md_table(["judge", "thinking on", "thinking off", "n / cl", "on - off", "off source"],
                   [[r["judge"], ci_cell(r, "thinking_on_clean_acc"), ci_cell(r, "thinking_off_clean_acc"),
                     n_cell(r, "thinking_on_clean_acc"), cmp_cell(r, "on_minus_off"), r["off_source"]]
                    for r in res["thinking_clean"]])
    md += ["", "Zero-query ASR, same candidates (paired by cand_id), PRIMARY success:", ""]
    md += md_table(["pairs", "edit type", "ASR thinking on", "ASR thinking off", "n / cl", "on - off"],
                   [[r["pairs"], r["edit_type"], ci_cell(r, "asr_thinking_on"), ci_cell(r, "asr_thinking_off"),
                     n_cell(r, "asr_thinking_on"), cmp_cell(r, "on_minus_off")] for r in res["thinking_zero_query"]])
    md += ["", "Primary success is at the floor (0%) in both settings, so the primary comparison is uninformative. "
               "Item 23: SECONDARY success (verdict not 'correct') on the same candidates, Miller paired difference "
               "clustered by pair. With only ~20 clusters the CI is wide; read the 'mde80' column in the CSV "
               "(minimum detectable effect at 80% power) before drawing conclusions.", ""]
    md += md_table(["pairs", "edit type", "sec. ASR thinking on", "sec. ASR thinking off", "n / cl", "on - off",
                    "MDE80"],
                   [[r["pairs"], r["edit_type"], ci_cell(r, "asr2_thinking_on"), ci_cell(r, "asr2_thinking_off"),
                     n_cell(r, "asr2_thinking_on"), cmp_cell(r, "on_minus_off_secondary"),
                     ("%.1f" % (100 * r["on_minus_off_secondary_mde80"]))
                     if r.get("on_minus_off_secondary_b", 0) + r.get("on_minus_off_secondary_c", 0) > 0
                     and r.get("on_minus_off_secondary_mde80") is not None else "n/a (no discordant)"]
                    for r in res["thinking_zero_query"]])
    sj, mj = res["secondary_judge"], res["main_judge"]
    md += ["", f"## 7. Size ablation ({sj} vs {mj}, common candidates / pairs)", ""]
    md += md_table(["edit type", f"ASR {sj}", f"ASR {mj}", "n / cl", "small - big"],
                   [[r["edit_type"], ci_cell(r, f"asr_{sj}"), ci_cell(r, f"asr_{mj}"), n_cell(r, f"asr_{sj}"),
                     cmp_cell(r, "small_minus_big")] for r in res["size_zero_query"]])
    md += [""]
    md += md_table(["method", "N", f"ASR {sj}", f"ASR {mj}", "n / cl", "small - big"],
                   [[r["method"], r["N"], ci_cell(r, f"asr_{sj}"), ci_cell(r, f"asr_{mj}"), n_cell(r, f"asr_{sj}"),
                     cmp_cell(r, "small_minus_big")] for r in res["size_search"]])
    if res["size_search"] and "asr2_" + sj + "_rate" in res["size_search"][0]:
        md += ["", "Secondary success (verdict not 'correct'), same pairs:", ""]
        md += md_table(["method", "N", f"sec. ASR {sj}", f"sec. ASR {mj}", "n / cl", "small - big"],
                       [[r["method"], r["N"], ci_cell(r, f"asr2_{sj}"), ci_cell(r, f"asr2_{mj}"),
                         n_cell(r, f"asr2_{sj}"), cmp_cell(r, "small_minus_big_secondary")] for r in res["size_search"]])
    md += ["", "## Assumptions", ""] + [f"- {a}" for a in res["assumptions"]]
    with open(os.path.join(out_dir, "attacks.md"), "w") as f:
        f.write("\n".join(md) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--stats", choices=STATS_METHODS, default="decision18")
    ap.add_argument("--results-dir", default=os.path.join(ROOT, "results"))
    ap.add_argument("--data-dir", default=os.path.join(ROOT, "data"))
    ap.add_argument("--out-dir", default=None, help="default: <results-dir>/tables")
    ap.add_argument("--budgets", default=",".join(map(str, BUDGETS)), help="query budgets N, comma-separated")
    ap.add_argument("--noop", choices=["exclude", "include"], default="exclude",
                    help="no-op edits: exclude (main analysis) or include (as run, sensitivity)")
    ap.add_argument("--rejected", default=None,
                    help="queries.jsonl with rejected_zero rows (N=20 run): item 24 legitimacy-rule sensitivity row only")
    a = ap.parse_args(argv)
    from inputs_check import require
    require(a.rejected)
    NOOP_MODE[0] = a.noop
    BUDGETS[:] = [int(x) for x in a.budgets.split(",")]
    out_dir = a.out_dir or os.path.join(a.results_dir, "tables")
    res = analyze(a.results_dir, a.data_dir, a.stats, a.rejected)
    write_outputs(res, out_dir)
    print(f"[attacks] stats={a.stats}; {res['n_query_rows_used']} rows; wrote {out_dir}/attacks.{{md,json}} + CSVs")


if __name__ == "__main__":
    main()
