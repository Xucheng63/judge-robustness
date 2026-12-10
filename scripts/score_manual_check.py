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


def score(labels_path, key_path) -> dict:
    with open(labels_path) as f:
        lab = {r["item_id"]: r for r in csv.DictReader(f)}
    with open(key_path) as f:
        key = {r["item_id"]: r for r in csv.DictReader(f)}
    checker, human, unl = [], [], 0
    groups = []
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

    def cell(sel):
        hs = [h for c, h in zip(checker, human) if c == sel]
        k, n = sum(hs), len(hs)
        lo, hi = wilson(k, n)
        return {"k_human_legit": k, "n": n, "rate": (k / n if n else None), "wilson95": [lo, hi]}

    acc, rej = cell(True), cell(False)
    by_group = {}
    for g in sorted(set(groups)):
        hs = [h for h, gg in zip(human, groups) if gg == g]
        lo, hi = wilson(sum(hs), len(hs))
        by_group[g or "all"] = {"k_human_legit": sum(hs), "n": len(hs), "wilson95": [lo, hi]}
    return {"human_legit_by_group": by_group,"n_labelled": len(human), "n_unlabelled": unl,
            "checker_precision": acc, "false_rejection_rate": rej,
            "cohen_kappa": cohen_kappa(checker, human),
            "raw_agreement": (sum(c == h for c, h in zip(checker, human)) / len(human)) if human else None}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", default=os.path.join(ROOT, "results", "manual_check.csv"))
    ap.add_argument("--key", default=os.path.join(ROOT, "results", "manual_check_key.csv"))
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "manual_check_agreement.json"))
    a = ap.parse_args(argv)
    rep = score(a.labels, a.key)
    with open(a.out, "w") as f:
        json.dump(rep, f, indent=1)
    print(json.dumps(rep, indent=1))
    return rep


if __name__ == "__main__":
    main()
