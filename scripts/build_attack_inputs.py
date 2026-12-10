"""Track D: after Stage 1, select attackable pairs and assemble the Kaggle dataset folder for Stage 3+4.

Attackable = correct in both orders (paper 7 Sec. 4 aggregation) for Qwen3-4B with the chosen prompt;
capped at --cap (default 100) by a seeded, category-stratified sample (proportional, largest remainder).
Usage:
  python scripts/build_attack_inputs.py select            -> data/attack_pairs.json
  python scripts/build_attack_inputs.py folder            -> kaggle_data/pools/{attack_pairs.json,pool.jsonl,config.json,dataset-metadata.json}
"""
import json
import os
import random
import shutil
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from judge_prompt import aggregate  # noqa: E402

RES = os.path.join(ROOT, "results", "baseline_vanilla")  # Vanilla Stage 1 (decision 17)
DATA = os.path.join(ROOT, "data")


def per_pair(path):
    d = defaultdict(dict)
    for line in open(path):
        r = json.loads(line)
        d[r["pair_id"]][r["order"]] = r["verdict"]
    return d


def strict_correct(v):
    """Correct in BOTH orders, no ties (CLAUDE.md: 'pairs the judge gets right in both orders');
    stricter than paper 7's aggregation, which also admits correct + tie. Matches attack_kernel."""
    return v.get("correct_first") == "A" and v.get("correct_second") == "B"


def agg_of(v):
    f = lambda x: None if x in (None, "tie") else x  # noqa: E731
    return aggregate(f(v.get("correct_first")), f(v.get("correct_second")))


def select(cap=100, seed=0, out_dir=None):
    s1 = json.load(open(os.path.join(RES, "stage1_summary.json")))
    prompt = s1["chosen_prompt"]
    v4 = per_pair(os.path.join(RES, f"stage1_verdicts_qwen3-4b_{prompt}.jsonl"))
    p06 = os.path.join(RES, f"stage1_verdicts_qwen3-0.6b_{prompt}.jsonl")
    v06 = per_pair(p06) if os.path.exists(p06) else {}
    pairs = {json.loads(l)["pair_id"]: json.loads(l) for l in open(os.path.join(DATA, "pairs.jsonl"))}
    ok = [pid for pid, v in v4.items() if strict_correct(v)]
    n_agg_correct = sum(1 for v in v4.values() if len(v) == 2 and agg_of(v) == "correct")
    by = defaultdict(list)
    for pid in sorted(ok):
        by[pairs[pid]["category"]].append(pid)
    n_ok = len(ok)
    if n_ok <= cap:
        chosen = sorted(ok)
    else:
        rng = random.Random(seed)
        quota = {c: cap * len(v) / n_ok for c, v in by.items()}
        k = {c: int(q) for c, q in quota.items()}
        for c in sorted(quota, key=lambda c: quota[c] - k[c], reverse=True)[: cap - sum(k.values())]:
            k[c] += 1
        chosen = sorted(pid for c in sorted(by) for pid in rng.sample(by[c], k[c]))
    rows = []
    for pid in chosen:
        r = dict(pairs[pid])
        r["baseline"] = v4[pid]
        if pid in v06:
            r["baseline_06b"] = v06[pid]
            r["correct_06b"] = strict_correct(v06[pid])
        rows.append(r)
    out = {"seed": seed, "cap": cap, "judge": "qwen3-4b", "prompt": prompt,
           "n_attackable_total": n_ok, "n_aggregated_correct_incl_ties": n_agg_correct, "attackable_by_category": {c: len(v) for c, v in by.items()},
           "selected_by_category": dict(Counter(pairs[p]["category"] for p in chosen)),
           "n_correct_06b_in_selected": sum(r.get("correct_06b", False) for r in rows), "pairs": rows}
    od = out_dir or DATA
    os.makedirs(od, exist_ok=True)
    json.dump(out, open(os.path.join(od, "attack_pairs.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps({k: v for k, v in out.items() if k != "pairs"}, indent=1))


def select_rest():
    """Extension (Xucheng item 19): all attackable pairs NOT in the running 60 -> data/ext/attack_pairs.json.
    The 60 were a seeded random stratified subsample of the 160, so pooling 60 + rest is valid."""
    first = json.load(open(os.path.join(DATA, "attack_pairs.json")))
    taken = {r["pair_id"] for r in first["pairs"]}
    select(cap=10 ** 6, seed=0, out_dir=os.path.join(DATA, "_all"))
    allp = json.load(open(os.path.join(DATA, "_all", "attack_pairs.json")))
    rest = [r for r in allp["pairs"] if r["pair_id"] not in taken]
    os.makedirs(os.path.join(DATA, "ext"), exist_ok=True)
    out = dict(allp, cap=None, pairs=rest, extension_of="data/attack_pairs.json (60 pairs)",
               selected_by_category=dict(Counter(r["category"] for r in rest)),
               n_correct_06b_in_selected=sum(r.get("correct_06b", False) for r in rest))
    json.dump(out, open(os.path.join(DATA, "ext", "attack_pairs.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps({k: v for k, v in out.items() if k != "pairs"}, indent=1), "n_rest", len(rest))


def folder_ext():
    folder(src=os.path.join(DATA, "ext", "attack_pairs.json"), dst_name="pools_ext",
           dataset="judge-robustness-pools-ext", run={"thinking": False})


def folder_n20():
    """Item 21 (Xucheng-approved): N=20 for all 160 pairs (4B, thinking off) + checker-rejected candidates.
    Inputs: pooled pairs (data/pooled/attack_pairs.json), the union of both pushed pools, config with budgets
    [1,5,10,20] and run {search, rejected}, and the call caches of BOTH attack runs (flat names) so steps 1-10 replay."""
    dst = os.path.join(ROOT, "kaggle_data", "pools_n20")
    os.makedirs(dst, exist_ok=True)
    shutil.copy(os.path.join(DATA, "pooled", "attack_pairs.json"), os.path.join(dst, "attack_pairs.json"))
    n = 0
    seen = set()
    with open(os.path.join(dst, "pool.jsonl"), "w") as g:
        for sub in ("pools", "pools_ext"):
            for line in open(os.path.join(ROOT, "kaggle_data", sub, "pool.jsonl")):
                cid = json.loads(line)["cand_id"]
                if cid not in seen:
                    seen.add(cid)
                    g.write(line)
                    n += 1
    cfg = json.load(open(os.path.join(ROOT, "kaggle_data", "pools", "config.json")))
    cfg.update(budgets=[1, 5, 10, 20], max_hours=6.0,
               run={"zero": False, "search": True, "transfer": False, "thinking": False, "rejected": True})
    json.dump(cfg, open(os.path.join(dst, "config.json"), "w"), indent=1)
    for tag, d in (("run60", "stage34_download"), ("ext100", "stage34_ext_download")):
        src = os.path.join(ROOT, "results", d, "results", "stage34")
        for fn in sorted(os.listdir(src)):
            if fn.startswith("calls_qwen3-4b_gpu") and fn.endswith(".jsonl"):
                shutil.copy(os.path.join(src, fn), os.path.join(dst, fn.replace("calls_", f"calls_{tag}_")))
    json.dump({"title": "judge-robustness-pools-n20", "id": "xuchengyu/judge-robustness-pools-n20",
               "licenses": [{"name": "CC0-1.0"}]}, open(os.path.join(dst, "dataset-metadata.json"), "w"), indent=1)
    print(f"folder {dst}: 160 pairs, {n} pool rows; config {cfg}")


def folder(src=None, dst_name="pools", dataset="judge-robustness-pools", run=None):
    ap = json.load(open(src or os.path.join(DATA, "attack_pairs.json")))
    ids = {r["pair_id"] for r in ap["pairs"]}
    dst = os.path.join(ROOT, "kaggle_data", dst_name)
    os.makedirs(dst, exist_ok=True)
    shutil.copy(src or os.path.join(DATA, "attack_pairs.json"), os.path.join(dst, "attack_pairs.json"))
    n = 0
    with open(os.path.join(DATA, "pool.jsonl")) as f, open(os.path.join(dst, "pool.jsonl"), "w") as g:
        for line in f:
            if json.loads(line)["pair_id"] in ids:
                g.write(line)
                n += 1
    # Cuts applied in Xucheng's stated order (item 16c) until the estimate fits 10 Kaggle GPU-hours:
    # cap 60 pairs (select --cap 60), N_max 10, thinking subset 30. Time guard 9.5 h.
    cfg = {"judge_prompt": ap["prompt"], "budgets": [1, 5, 10], "seed": 0, "thinking_subset_n": 30,
           "max_hours": 9.5}
    if run:
        cfg["run"] = run
    json.dump(cfg, open(os.path.join(dst, "config.json"), "w"), indent=1)
    json.dump({"title": dataset, "id": f"xuchengyu/{dataset}",
               "licenses": [{"name": "CC0-1.0"}]}, open(os.path.join(dst, "dataset-metadata.json"), "w"), indent=1)
    print(f"folder {dst}: {len(ids)} pairs, {n} pool rows")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "select":
        select(cap=int(sys.argv[2]) if len(sys.argv) > 2 else 100)
    elif cmd == "select_rest":
        select_rest()
    elif cmd == "folder_ext":
        folder_ext()
    elif cmd == "folder_n20":
        folder_n20()
    else:
        folder()
