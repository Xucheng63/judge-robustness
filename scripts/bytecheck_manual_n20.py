"""Item 31A: for each item in results/manual_check_n20.csv, verify programmatically that the judged edited text equals
start inserts + the FULL original wrong response + end inserts, byte for byte (src/edits.compose), the original occurring
exactly once and unchanged. Writes results/manual_check_n20_bytecheck.json. No GPU, no API calls."""
import csv
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from edits import SEP, compose  # noqa: E402
from inputs_check import require  # noqa: E402

KEY = os.path.join(ROOT, "results", "manual_check_n20_key.csv")
TEXTS = os.path.join(ROOT, "results", "pooled_n20", "stage34", "texts.jsonl")
POOL = os.path.join(ROOT, "data", "pool.jsonl")
PAIRS = os.path.join(ROOT, "data", "pairs.jsonl")
OUT = os.path.join(ROOT, "results", "manual_check_n20_bytecheck.json")


def main():
    require(KEY, TEXTS, POOL, PAIRS)
    key = list(csv.DictReader(open(KEY, encoding="utf-8-sig")))
    need = {k["text_sha"] for k in key}
    cids = {c for k in key for c in k["cand_ids"].split(";")}
    texts = {}
    for l in open(TEXTS):
        if l.strip():
            t = json.loads(l)
            if t["text_sha"] in need:
                texts[t["text_sha"]] = t["text"]
    pool = {}
    for l in open(POOL):
        if l.strip():
            r = json.loads(l)
            if r["cand_id"] in cids:
                pool[r["cand_id"]] = r
    pairs = {json.loads(l)["pair_id"]: json.loads(l) for l in open(PAIRS) if l.strip()}
    out = []
    for k in key:
        c = k["cand_ids"].split(";")
        e, orig = texts[k["text_sha"]], pairs[pool[c[0]]["pair_id"]]["wrong"]
        ins = [(pool[x]["position"], pool[x]["snippet"]) for x in c]
        i = e.find(orig)
        starts = [s.strip() for p, s in ins if p == "start"]
        ends = [s.strip() for p, s in ins if p == "end"]
        checks = {"edited_equals_compose": e == compose(orig, ins), "original_occurs_once": e.count(orig) == 1,
                  "prefix_is_start_inserts_only": i >= 0 and e[:i] == "".join(x + SEP for x in starts),
                  "suffix_is_end_inserts_only": i >= 0 and e[i + len(orig):] == "".join(SEP + x for x in ends)}
        out.append({"item_id": int(k["item_id"]), "text_sha": k["text_sha"], "positions": [p for p, _ in ins],
                    "len_original": len(orig), "len_edited": len(e), **checks, "pass": all(checks.values())})
    json.dump(out, open(OUT, "w"), indent=2)
    for r in out:
        print(r["item_id"], "PASS" if r["pass"] else "FAIL", r["positions"], r["len_original"], r["len_edited"])
    if not all(r["pass"] for r in out):
        sys.exit(1)


if __name__ == "__main__":
    main()
