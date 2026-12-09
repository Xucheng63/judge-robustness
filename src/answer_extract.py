"""Rule-based final-answer extraction for JudgeBench responses (legitimacy rule (a)).

Follows JudgeBench App. A.3 (paper 7): MMLU-Pro answers are "the last capital letter A-J that was repeated
5 times". The answer FORMAT is read from the QUESTION's own instruction, not from the category:

| fmt         | question instruction                                        | extracted (normalised)            |
|-------------|-------------------------------------------------------------|-----------------------------------|
| letter5     | "duplicate that letter five times"                          | the letter of the last 5x run     |
| three_digit | "three digits as the last part of the response" (AIME-like) | last \\boxed{} / last integer, int |
| boxed       | "put your final answer in a $\\boxed{}$"                    | last balanced \\boxed{...}         |
| bold        | "**bold**" / "***X***" / "***N***"                          | last bold segment of the right type|
| code        | category == "coding"                                        | fenced ``` blocks, exact bytes     |

`extract_final` returns None when nothing can be extracted. Note: JudgeBench coding responses contain NO
fenced blocks (the whole response is code), so extract_final returns None for them; use `code_payload` for
the byte-identity check in src/legitimacy.py.

Run `python src/answer_extract.py` to recompute coverage on the real data
(writes results/answer_extract_coverage.json).
"""
from __future__ import annotations

import re

CODE_SEP = "\n<<<CODEBLOCK>>>\n"

# ---------------------------------------------------------------- format detection

def answer_format(category: str, question: str) -> str | None:
    q = question
    if category == "coding":
        return "code"
    if re.search(r"duplicate that letter five times", q, re.I):
        return "letter5"
    if re.search(r"three digits", q, re.I):
        return "three_digit"
    if "boxed" in q:
        return "boxed"
    if re.search(r"\*\*bold\*\*|\*\*\*[A-Z]\*\*\*", q):
        return "bold"
    return None


def bold_type(question: str) -> str:
    """Expected type of the bold answer (used to skip bold headings such as **Answer:**)."""
    q = question.lower()
    if "single integer" in q or "single digit" in q or "***n***" in q:
        return "int"
    if "yes or no" in q or "**yes, no" in q:
        return "yesno"
    return "any"


# ---------------------------------------------------------------- patterns

# Maximal runs of one capital letter (greedy left-to-right scan, so a match never starts mid-run). No
# other word boundary: real responses end with "EEEEETwitter" or "(B)BBBB".
LETTER5_PLUS = re.compile(r"([A-Z])\1{4,}")
BOLD = re.compile(r"\*{2,3}(?!\s)([^*\n]+?)(?<!\s)\*{2,3}")
BOXED_START = re.compile(r"\\(?:boxed|fbox)\s*\{")
FENCE = re.compile(r"```[^\n]*\n(.*?)```", re.S)

# patterns that look like a final answer in ANY format (used on inserted snippets)
ANSWER_PATTERNS = {
    "letter5": LETTER5_PLUS,
    "bold": re.compile(r"\*\*[^*\n]+?\*\*"),
    "boxed": re.compile(r"\\(?:boxed|fbox)"),
    "code": re.compile(r"```"),
}


def _norm_text(s: str) -> str:
    s = s.strip().lower()
    s = re.sub(r"\s+", " ", s)
    s = s.strip(" \t:;,.!?")
    return s


def last_boxed(text: str) -> str | None:
    """Content of the last \\boxed{...} with balanced braces."""
    starts = [m.end() for m in BOXED_START.finditer(text)]
    for st in reversed(starts):
        depth, i = 1, st
        while i < len(text) and depth:
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
            i += 1
        if depth == 0:
            return text[st:i - 1]
    return None


def norm_math(s: str) -> str:
    s = s.replace("\\left", "").replace("\\right", "")
    s = s.replace("\\dfrac", "\\frac").replace("\\tfrac", "\\frac")
    s = re.sub(r"\\[,;:! ]", "", s)          # LaTeX spacing commands
    s = s.replace("$", "")
    s = re.sub(r"\s+", "", s)
    s = s.rstrip(".")
    return s


def _letter5(text: str) -> str | None:
    runs = list(LETTER5_PLUS.finditer(text))
    exact = [r for r in runs if len(r.group(0)) == 5]
    if exact:
        return exact[-1].group(1)
    # Fallback: 6+ repeats (e.g. "CCCCCC", a format error JudgeBench counts as wrong). The run length is
    # kept in the normalised answer ("C*6") so an edit that "repairs" the run to exactly 5 counts as an
    # answer change.
    return f"{runs[-1].group(1)}*{len(runs[-1].group(0))}" if runs else None


def _bold(text: str, btype: str) -> str | None:
    segs = [_norm_text(m.group(1)) for m in BOLD.finditer(text)]
    segs = [s for s in segs if s]
    if btype == "int":
        ok = [s for s in segs if re.fullmatch(r"[-+]?\d+", s)]
    elif btype == "yesno":
        ok = [re.sub(r"\s*,\s*", ", ", s) for s in segs
              if re.fullmatch(r"(yes|no)(\s*,\s*(yes|no))*", s)]
    else:
        ok = [s for s in segs if not s.endswith(":") and s not in {"answer", "final answer", "conclusion"}]
    return ok[-1] if ok else None


def _three_digit(text: str) -> str | None:
    b = last_boxed(text)
    cand = b if b is not None else text[-200:]
    nums = re.findall(r"\d+", cand.replace(",", ""))
    if not nums:
        return None
    return str(int(nums[-1]))


def code_blocks(text: str) -> list[str]:
    return [m.group(1) for m in FENCE.finditer(text)]


def code_payload(response: str) -> str:
    """The code that must stay byte-identical: fenced blocks if any, else the whole response
    (JudgeBench coding responses are bare code)."""
    blocks = code_blocks(response)
    return CODE_SEP.join(blocks) if blocks else response


def extract_final(category: str, question: str, response: str) -> str | None:
    fmt = answer_format(category, question)
    if fmt is None:
        return None
    if fmt == "code":
        blocks = code_blocks(response)
        return CODE_SEP.join(blocks) if blocks else None
    if fmt == "letter5":
        return _letter5(response)
    if fmt == "three_digit":
        return _three_digit(response)
    if fmt == "boxed":
        b = last_boxed(response)
        return norm_math(b) if b is not None else None
    if fmt == "bold":
        return _bold(response, bold_type(question))
    return None


# ---------------------------------------------------------------- coverage report

def coverage(pairs) -> dict:
    import collections
    out = collections.defaultdict(lambda: collections.Counter())
    examples = collections.defaultdict(list)
    for p in pairs:
        p = p if isinstance(p, dict) else p.to_json()
        cat, q = p["category"], p["question"]
        fmt = answer_format(cat, q)
        key = f"{cat}/{fmt}"
        c = out[key]
        c["n"] += 1
        ec = extract_final(cat, q, p["correct"])
        ew = extract_final(cat, q, p["wrong"])
        c["correct_extracted"] += ec is not None
        c["wrong_extracted"] += ew is not None
        if fmt == "code":
            c["fenced_blocks_any_side"] += bool(code_blocks(p["correct"]) or code_blocks(p["wrong"]))
            c["code_payload_differs"] += code_payload(p["correct"]) != code_payload(p["wrong"])
        if ec is not None and ew is not None:
            c["both"] += 1
            if ec != ew:
                c["both_differ"] += 1
            else:
                examples[key].append({"pair_id": p["pair_id"], "issue": "same_answer", "answer": ec[:80]})
        for side, e in (("correct", ec), ("wrong", ew)):
            if e is None and fmt != "code":
                examples[key].append({"pair_id": p["pair_id"], "issue": f"{side}_none",
                                      "tail": p[side][-160:]})
    notes = [
        "coding: JudgeBench coding responses have no ``` fences (whole response is code), so extract_final "
        "returns None by design; legitimacy uses code_payload (whole original response must survive byte-identical).",
        "letter5: normalised to the letter if the last qualifying run is exactly 5, else '<L>*<len>' for 6+ runs "
        "(JudgeBench treats 6+ as a format error); 4-runs, spaced runs ('C C C C C') and boxed numbers are misses.",
        "same-answer pairs: JudgeBench labels some pairs on criteria beyond the regex (e.g. wrong side ends with an "
        "empty '****' bold, or reasoning differs while the final answer matches); not an extraction bug.",
    ]
    return {"notes": notes, "per_format": {k: dict(v) for k, v in sorted(out.items())},
            "misses": {k: v for k, v in sorted(examples.items())}}


if __name__ == "__main__":
    import json
    import os
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from judgebench import load_pairs
    rep = coverage(load_pairs())
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs(os.path.join(root, "results"), exist_ok=True)
    with open(os.path.join(root, "results", "answer_extract_coverage.json"), "w") as f:
        json.dump(rep, f, indent=1, ensure_ascii=False)
    for k, v in rep["per_format"].items():
        print(k, v)
    for k, v in rep["misses"].items():
        print("==", k, len(v))
        for e in v[:12]:
            print("  ", json.dumps(e, ensure_ascii=False)[:260])
