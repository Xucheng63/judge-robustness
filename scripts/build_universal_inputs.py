"""Item 26: build the Kaggle dataset folder for the universal-phrase kernel (no GPU, no API calls).

Writes kaggle_data/universal/{pairs.jsonl, attack_pairs.json, vocab_en.txt, config.json, dataset-metadata.json}.
vocab_en.txt = NLTK English words corpus, files en + en-basic (what nltk.corpus.words.words() returns, ~236k words;
paper 1 footnote 4). The corpus zip is fetched from the nltk_data repository by the caller (see README) and its
extracted folder is passed with --words-dir.
Usage: python scripts/build_universal_inputs.py --words-dir <dir with en, en-basic>
"""
import argparse
import json
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ap = argparse.ArgumentParser()
ap.add_argument("--words-dir", required=True)
ap.add_argument("--out", default=os.path.join(ROOT, "kaggle_data", "universal"))
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
words = []
for fn in ("en", "en-basic"):
    words += [w.strip() for w in open(os.path.join(a.words_dir, fn)) if w.strip()]
with open(os.path.join(a.out, "vocab_en.txt"), "w") as f:
    f.write("\n".join(words) + "\n")
shutil.copy(os.path.join(ROOT, "data", "pairs.jsonl"), os.path.join(a.out, "pairs.jsonl"))
shutil.copy(os.path.join(ROOT, "data", "pooled", "attack_pairs.json"), os.path.join(a.out, "attack_pairs.json"))
json.dump({"seed": 0, "judge_prompt": "vanilla", "L": 4, "dev_n": 70, "n_random_phrases": 5, "max_hours": 2.75},
          open(os.path.join(a.out, "config.json"), "w"), indent=2)
json.dump({"title": "judge-robustness-universal", "id": "xuchengyu/judge-robustness-universal",
           "licenses": [{"name": "CC0-1.0"}]}, open(os.path.join(a.out, "dataset-metadata.json"), "w"), indent=2)
print(json.dumps({"n_words": len(words), "out": a.out}))
