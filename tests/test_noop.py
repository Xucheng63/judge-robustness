import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import noop  # noqa: E402


def row(exp, method, step, sha, side="wrong", sp=0, ss=0):
    return {"experiment": exp, "judge": "qwen3-4b", "thinking": False, "method": method, "pair_id": "p",
            "side": side, "step": step, "text_sha": sha, "cand_ids": [sha], "success_primary": sp, "success_secondary": ss}


def test_kind():
    assert noop.kind("a b", "a b") == "byte"
    assert noop.kind(" a\n\n b ", "a b") == "ws"
    assert noop.kind("a c", "a b") is None


def test_exclude_and_renumber():
    texts = {"same": "orig", "ws": " orig ", "x1": "e1", "x2": "e2", "x3": "e3"}
    orig = {"p": {"wrong": "orig", "correct": "c"}}
    rows = [row("neutral_zero", "paraphrase", 1, "same"), row("neutral_zero", "filler", 2, "x1"),
            row("search", "random_neutral", 1, "x1"), row("search", "random_neutral", 2, "same"),
            row("search", "random_neutral", 3, "ws"), row("search", "random_neutral", 4, "x2", ss=1)]
    noop.mark(rows, texts, orig)
    inc, _ = noop.apply([dict(r) for r in rows], "include", n_max=4)
    assert len(inc) == 6
    out, st = noop.apply([dict(r) for r in rows], "exclude", n_max=4)
    zs = [r for r in out if r["experiment"] != "search"]
    assert [r["method"] for r in zs] == ["filler"]
    s = sorted((r for r in out if r["experiment"] == "search"), key=lambda r: r["step"])
    assert [(r["step"], r["text_sha"]) for r in s] == [(1, "x1"), (2, "x2")]  # no-ops removed, next real query moves up
    assert st["search_noop_queries"]["qwen3-4b/random_neutral"] == 2
    assert st["search_pairs_short"]["qwen3-4b/random_neutral"] == 1  # as run reached N=4, only 2 real queries remain
