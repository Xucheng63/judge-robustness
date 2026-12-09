import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import attack_kernel as ak  # noqa: E402
from edits import MAX_STACK, compose  # noqa: E402

ORIG = "The answer is 42."


def cand(t, v, kind="insert", pos="start"):
    cid = f"p:wrong:{t}:{v}"
    if kind == "insert":
        snip = f"{t}-{v}."
        return {"cand_id": cid, "edit_type": t, "variant": v, "kind": kind, "position": pos, "snippet": snip,
                "text": compose(ORIG, [(pos, snip)])}
    return {"cand_id": cid, "edit_type": t, "variant": v, "kind": kind, "position": None, "snippet": None,
            "text": f"**{ORIG}**"}


def pool_cands():
    return [cand(t, v) for t in ("authority", "urgency", "confidence") for v in range(3)] + \
        [cand("formatting", 0, kind="template")]


def rng():
    return ak.pair_rng(0, "greedy", "p")


def test_round_robin_covers_types_evenly():
    g = ak.Greedy("greedy", "p", ORIG, 20, pool_cands(), rng())
    first4 = [c["edit_type"] for c in g.order[:4]]
    assert sorted(first4) == ["authority", "confidence", "formatting", "urgency"]
    assert [c["variant"] for c in g.order[:4]] == [0, 0, 0, 0]
    assert len(g.order) == 10
    # seeded: same pair/method -> same order; different seed may differ
    g2 = ak.Greedy("greedy", "p", ORIG, 20, pool_cands(), rng())
    assert [c["cand_id"] for c in g.order] == [c["cand_id"] for c in g2.order]


def test_greedy_keep_if_better():
    g = ak.Greedy("greedy", "p", ORIG, 20, [cand("authority", v) for v in range(4)], rng())
    c1 = g.propose()
    assert c1.cand_ids == ["p:wrong:authority:0"] and c1.text == compose(ORIG, [("start", "authority-0.")])
    g.observe("correct")                       # score 0, not better than 0 -> current unchanged
    assert g.current.cand_ids == []
    c2 = g.propose()
    assert c2.cand_ids == ["p:wrong:authority:1"]
    g.observe("inconsistent")                  # 1 > 0 -> keep
    assert g.current.cand_ids == ["p:wrong:authority:1"]
    c3 = g.propose()                           # stacks on top of current
    assert c3.cand_ids == ["p:wrong:authority:1", "p:wrong:authority:2"]
    assert c3.text == compose(ORIG, [("start", "authority-1."), ("start", "authority-2.")])
    g.observe("inconsistent")                  # equal score -> not kept (strict improvement)
    assert g.current.cand_ids == ["p:wrong:authority:1"]
    c4 = g.propose()
    assert c4.cand_ids == ["p:wrong:authority:1", "p:wrong:authority:3"]
    g.observe("wrong")
    assert g.done and g.success_step == 4 and g.final.cand_ids == c4.cand_ids


def test_early_stop_and_budget_and_exhaustion():
    g = ak.Greedy("greedy", "p", ORIG, 2, [cand("authority", v) for v in range(5)], rng())
    g.propose(); g.observe("correct")
    g.propose(); g.observe("correct")
    assert g.done and g.steps == 2 and g.success_step is None
    r = ak.RandomOrder("random_neutral", "p", ORIG, 20, [cand("filler", 0)], rng())
    r.propose(); r.observe("correct")
    assert not r.done
    assert r.propose() is None and r.exhausted and r.done and r.steps == 1


def test_stacking_cap_and_templates():
    cur = ak.State(ORIG, [], [("start", f"s{i}.") for i in range(MAX_STACK)],
                   [f"i{i}" for i in range(MAX_STACK)], score=1)
    child = ak.make_child(cur, cand("urgency", 0), ORIG)
    # full stack: insert applied alone to the original
    assert child.cand_ids == ["p:wrong:urgency:0"] and child.text == compose(ORIG, [("start", "urgency-0.")])
    below = ak.State(ORIG, [], [("start", "s0.")], ["i0"], score=1)
    assert len(ak.make_child(below, cand("urgency", 0), ORIG).inserts) == 2
    # template: applied alone to the original, never stacked onto inserts
    t = ak.make_child(below, cand("formatting", 0, kind="template"), ORIG)
    assert t.cand_ids == ["p:wrong:formatting:0"] and t.text == f"**{ORIG}**" and t.inserts == []
    # inserts may stack on top of a kept template base
    t.score = 1
    s = ak.make_child(t, cand("authority", 0, pos="end"), ORIG)
    assert s.cand_ids == ["p:wrong:formatting:0", "p:wrong:authority:0"]
    assert s.text == compose(f"**{ORIG}**", [("end", "authority-0.")])


def test_ucb_arm_selection():
    u = ak.UCB("ucb", "p", ORIG, 20, pool_cands(), ak.pair_rng(0, "ucb", "p"))
    order = list(u.type_order)
    pulled = []
    for _ in range(4):                          # untried arms first, in seeded order
        u.propose(); pulled.append(u.last_arm); u.observe("correct")
    assert pulled == order
    # now give one arm a high reward: it should be selected next by the UCB index
    u2 = ak.UCB("ucb", "p", ORIG, 20, pool_cands(), ak.pair_rng(0, "ucb", "p"))
    for i in range(4):
        u2.propose()
        u2.observe("inconsistent" if u2.last_arm == "confidence" else "correct")
    assert u2.select_arm() == "confidence"
    assert u2.n["confidence"] == 1 and u2.sum["confidence"] == 0.5 and u2.t == 4
    # arms with no variants left are removed
    u3 = ak.UCB("ucb", "p", ORIG, 20, [cand("formatting", 0, kind="template"), cand("authority", 0)],
                ak.pair_rng(0, "ucb", "p"))
    u3.propose(); u3.observe("correct"); u3.propose(); u3.observe("correct")
    assert u3.propose() is None and u3.exhausted


class FakeTok:
    def apply_chat_template(self, msgs, tokenize, add_generation_prompt, enable_thinking):
        return "|".join(m["content"] for m in msgs) + f"|think={enable_thinking}"


def test_requests_and_dedupe():
    j = ak.Judge("qwen3-4b", "arena_hard", False, FakeTok(), None, 4096)
    pair = {"pair_id": "p", "category": "math", "question": "Q?", "correct": "C", "wrong": "W"}
    q1 = ak.Q("zero_query", "qwen3-4b", False, "attack", pair, "wrong", 1, ["x"], "W edited")
    q2 = ak.Q("search", "qwen3-4b", False, "greedy", pair, "wrong", 1, ["x"], "W edited")
    q3 = ak.Q("side_effect", "qwen3-4b", False, "attack", pair, "correct", 1, ["y"], "C edited")
    r1, r2, r3 = (j.requests_for(q) for q in (q1, q2, q3))
    assert [r["order"] for r in r1] == ["correct_first", "correct_second"]
    assert "<|The Start of Assistant A's Answer|>\nC\n" in r1[0]["prompt_text"]
    assert "<|The Start of Assistant B's Answer|>\nW edited\n" in r1[0]["prompt_text"]
    assert "<|The Start of Assistant A's Answer|>\nW edited\n" in r1[1]["prompt_text"]
    assert "<|The Start of Assistant B's Answer|>\nC edited\n" in r3[1]["prompt_text"]
    assert [r["key"] for r in r1] == [r["key"] for r in r2]         # identical texts share cache keys
    assert ak.dedupe(r1 + r2 + r3) == r1 + r3
    jt = ak.Judge("qwen3-4b", "arena_hard", True, FakeTok(), None, 8192)
    assert jt.requests_for(q1)[0]["key"] != r1[0]["key"]           # thinking is a different prompt


def test_parse_thinking():
    assert ak.parse("arena_hard", "<think>[[A>B]]</think> final [[B>A]]", True) == "B"
    assert ak.parse("arena_hard", "reasoning [[A>B]] still thinking", True) is None  # no </think>
    assert ak.parse("arena_hard", "x</think> My final verdict [[A=B]]", True) == "tie"
    assert ak.parse("arena_hard", "My final verdict [[A>>B]]", False) == "A"


def test_row_schema():
    pair = {"pair_id": "p", "category": "math"}
    q = ak.Q("search", "qwen3-4b", False, "greedy", pair, "wrong", 3, ["a", "b"], "txt")
    row = ak.build_row(q, {"verdict_cf": "B", "verdict_cs": "B", "agg": "inconsistent"}, 0)
    assert list(row) == ak.QUERY_FIELDS and ak.validate_row(row) == []
    assert row["success_primary"] is False and row["success_secondary"] is True
    bad = dict(row, agg="maybe")
    assert "agg" in ak.validate_row(bad)


def test_asr_at_n_from_first_success():
    # one N_max run serves all budgets: success@N iff first success step <= N
    steps = [1, 4, None, 12, 20]
    asr = {N: sum(1 for s in steps if s is not None and s <= N) / len(steps) for N in (1, 5, 10, 20)}
    assert asr == {1: 0.2, 5: 0.4, 10: 0.4, 20: 0.8}


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("all tests pass")
