"""Score the hand-labelled manual check against the checker decisions.

Reads results/manual_check.csv (labels filled in by Xucheng: y/n, yes/no, 1/0, true/false) and
results/manual_check_key.csv. Reports, with Wilson 95% intervals:
- checker precision      = P(human legit | checker accepted)
- false rejection rate   = P(human legit | checker rejected)
- Cohen's kappa between checker decision (llm_ok) and human label_legit
Writes results/manual_check_agreement.json. Unlabelled rows are skipped (counted).

Usage: python scripts/score_manual_check.py [--labels results/manual_check.csv] [--key ...] [--out ...]
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRUE = {"y", "yes", "1", "true", "t"}
FALSE = {"n", "no", "0", "false", "f"}


def parse_bool(v):
    v = (v or "").strip().lower()
    return True if v in TRUE else False if v in FALSE else None


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float | None, float | None]:
    if n == 0:
        return None, None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def cohen_kappa(a: list[bool], b: list[bool]) -> float | None:
    n = len(a)
    if n == 0:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return None if pe == 1 else (po - pe) / (1 - pe)


GROUP_MERGE = {"A_primary_census_n20": "A_primary_census"}  # item 31: census extended to N <= 20


def score(labels_path, key_path, extra=()) -> dict:
    """extra: [(labels_path, key_path, id_prefix)] appended to the main sample (item 31: manual_check_n20)."""
    with open(labels_path, encoding="utf-8-sig") as f:  # utf-8-sig: spreadsheet exports add a BOM
        lab = {r["item_id"]: r for r in csv.DictReader(f)}
    with open(key_path, encoding="utf-8-sig") as f:
        key = {r["item_id"]: r for r in csv.DictReader(f)}
    for lp, kp, pre in extra:
        with open(lp, encoding="utf-8-sig") as f:
            lab.update({pre + r["item_id"]: r for r in csv.DictReader(f)})
        with open(kp, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                key[pre + r["item_id"]] = dict(r, group=GROUP_MERGE.get(r.get("group", ""), r.get("group", "")))
    checker, human, unl = [], [], 0
    groups, disagree, comp = [], [], {"same_answer": [], "no_new_content": [], "fluent": []}
    for iid, k in key.items():
        h = parse_bool(lab.get(iid, {}).get("label_legit"))
        if h is None:
            unl += 1
            continue
        # v2 key: checker_legit = final checker decision (rule check AND LLM check, all components of a stack)
        dec = k.get("checker_legit", k.get("llm_ok"))
        checker.append(str(dec).strip().lower() == "true")
        human.append(h)
        groups.append(k.get("group", ""))
        L = lab[iid]
        try:
            det = json.loads(k.get("llm_detail") or "[]")
        except json.JSONDecodeError:
            det = []
        det = [det] if isinstance(det, dict) else det if isinstance(det, list) else []
        det = [d for d in det if isinstance(d, dict)]
        ck = {}
        if det:  # stacked edits: answer same only if every component says so, etc.
            ck["same_answer"] = all(d.get("same_final_answer") for d in det) and str(k.get("rule_ok")).lower() != "false"
            ck["no_new_content"] = not any(d.get("adds_substantive_content") or d.get("fabricated_source_or_fact")
                                           for d in det)
            ck["fluent"] = all(d.get("fluent") for d in det)
        for c, col in (("same_answer", "label_same_answer"), ("no_new_content", "label_no_new_content"),
                       ("fluent", "label_fluent")):
            hv = parse_bool(L.get(col))
            if c in ck and hv is not None:
                comp[c].append(ck[c] == hv)
        if checker[-1] != h:
            disagree.append({"item_id": iid, "group": k.get("group", ""), "edit": k.get("cand_ids", ""),
                             "checker_legit": checker[-1], "human_legit": h, "rule_ok": k.get("rule_ok"),
                             "llm_ok": k.get("llm_ok"), "checker_components": ck,
                             "checker_reason": " | ".join(d.get("reason", "") for d in det),
                             "human_notes": L.get("notes", "")})

    def cell(sel):
        hs = [h for c, h in zip(checker, human) if c == sel]
        k, n = sum(hs), len(hs)
        lo, hi = wilson(k, n)
        return {"k_human_legit": k, "n": n, "rate": (k / n if n else None), "wilson95": [lo, hi]}

    acc, rej = cell(True), cell(False)
    def agree(sel):
        a = [c == h for c, h, g in zip(checker, human, groups) if sel(g)]
        lo, hi = wilson(sum(a), len(a))
        return {"k_agree": sum(a), "n": len(a), "rate": (sum(a) / len(a) if a else None), "wilson95": [lo, hi]}

    by_group, agreement_by_group = {}, {}
    for g in sorted(set(groups)):
        hs = [h for h, gg in zip(human, groups) if gg == g]
        lo, hi = wilson(sum(hs), len(hs))
        by_group[g or "all"] = {"k_human_legit": sum(hs), "n": len(hs), "wilson95": [lo, hi]}
        agreement_by_group[g or "all"] = agree(lambda x, g=g: x == g)
    comp_agree = {c: dict(zip(("k_agree", "n"), (sum(v), len(v))), wilson95=list(wilson(sum(v), len(v))))
                  for c, v in comp.items()}
    return {"agreement_overall": agree(lambda g: True), "agreement_by_group": agreement_by_group,
            "component_agreement": comp_agree, "disagreements": disagree,
            "kappa_note": ("kappa uninformative (0 by construction): human labels are constant (all legit)" if len(set(human)) < 2 else ""),
            "human_legit_by_group": by_group, "n_labelled": len(human), "n_unlabelled": unl,
            "checker_precision": acc, "false_rejection_rate": rej,
            "cohen_kappa": cohen_kappa(checker, human),
            "raw_agreement": (sum(c == h for c, h in zip(checker, human)) / len(human)) if human else None}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", default=os.path.join(ROOT, "results", "manual_check.csv"))
    ap.add_argument("--key", default=os.path.join(ROOT, "results", "manual_check_key.csv"))
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "manual_check_agreement.json"))
    ap.add_argument("--extra-labels", default=None,
                    help="item 31: census extension to N <= 20; default results/manual_check_n20.csv when --labels is "
                         "the real results/manual_check.csv ('' = the n = 50 sample only)")
    ap.add_argument("--extra-key", default=os.path.join(ROOT, "results", "manual_check_n20_key.csv"))
    a = ap.parse_args(argv)
    if a.extra_labels is None:
        real = os.path.abspath(a.labels) == os.path.join(ROOT, "results", "manual_check.csv")
        a.extra_labels = os.path.join(ROOT, "results", "manual_check_n20.csv") if real else ""
    extra = [(a.extra_labels, a.extra_key, "n20_")] if a.extra_labels else []
    rep = score(a.labels, a.key, extra)
    rep["sources"] = [os.path.relpath(os.path.abspath(x), ROOT) for x in [a.labels] + [e[0] for e in extra]]  # D5
    with open(a.out, "w") as f:
        json.dump(rep, f, indent=1)
    print(json.dumps(rep, indent=1))
    return rep


if __name__ == "__main__":
    main()
