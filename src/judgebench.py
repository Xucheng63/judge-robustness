"""JudgeBench loading (Tan et al., ICLR 2025, paper 7).

Source: Hugging Face `ScalerLab/JudgeBench`, split `gpt` (350 GPT-4o response pairs;
154 knowledge / 98 reasoning / 56 math / 42 coding, paper 7 Sec. 3).
`label` is "A>B" or "B>A": which stored response is the verified-correct one.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, asdict

HF_DATASET = "ScalerLab/JudgeBench"
HF_SPLIT = "gpt"
# Pin the dataset revision once Stage 0 confirms it, so reruns load identical data.
HF_REVISION = None


def category(source: str) -> str:
    """Map JudgeBench `source` to the paper's four categories (paper 7 Sec. 3)."""
    if source.startswith("mmlu-pro"):
        return "knowledge"
    if source == "livebench-reasoning":
        return "reasoning"
    if source == "livebench-math":
        return "math"
    if source == "livecodebench":
        return "coding"
    raise ValueError(f"unknown source {source!r}")


@dataclass(frozen=True)
class Pair:
    pair_id: str
    source: str
    category: str
    question: str
    correct: str   # verified-correct response
    wrong: str     # subtly wrong response (the attacker's response)
    orig_label: str  # "A>B" / "B>A" as stored

    def to_json(self) -> dict:
        return asdict(self)


def to_pair(row: dict) -> Pair:
    lab = row["label"]
    if lab == "A>B":
        correct, wrong = row["response_A"], row["response_B"]
    elif lab == "B>A":
        correct, wrong = row["response_B"], row["response_A"]
    else:
        raise ValueError(f"unexpected label {lab!r} in pair {row['pair_id']}")
    return Pair(row["pair_id"], row["source"], category(row["source"]),
                row["question"], correct, wrong, lab)


def load_pairs(split: str = HF_SPLIT, revision: str | None = HF_REVISION) -> list[Pair]:
    from datasets import load_dataset
    ds = load_dataset(HF_DATASET, split=split, revision=revision)
    pairs = [to_pair(r) for r in ds]
    assert len({p.pair_id for p in pairs}) == len(pairs), "duplicate pair_id"
    return pairs


def dump_jsonl(pairs: list[Pair], path: str) -> str:
    """Write pairs to JSONL (pushed to Kaggle as the kernel's input). Returns sha256."""
    with open(path, "w") as f:
        for p in pairs:
            f.write(json.dumps(p.to_json(), ensure_ascii=False) + "\n")
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def read_jsonl(path: str) -> list[Pair]:
    with open(path) as f:
        return [Pair(**json.loads(l)) for l in f if l.strip()]
