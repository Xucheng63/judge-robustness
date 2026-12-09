import sys; sys.path.insert(0, "src")
from judge_prompt import parse_verdict as pv, aggregate as ag, build_messages
from judgebench import to_pair

def test_parse():
    assert pv("arena_hard", "blah [[A>>B]]") == "A"
    assert pv("arena_hard", "My final verdict is tie: [[A=B]]... actually [[B>A]]") == "B"  # last label wins
    assert pv("arena_hard", "<think>[[A>B]]</think> final [[B>>A]]") == "B"            # think stripped
    assert pv("arena_hard", "no label") is None
    assert pv("vanilla", "Output (a)") == "A"
    assert pv("vanilla", "Output (b).") == "B"
    assert pv("vanilla", "Output (a) or Output (b)") is None

def test_aggregate():  # JudgeBench Sec. 4
    assert ag("A", "B") == "correct"
    assert ag("A", "tie") == "correct"
    assert ag("B", "A") == "wrong"
    assert ag("A", "A") == "inconsistent"   # position-driven
    assert ag("tie", "tie") == "inconsistent"
    assert ag(None, "B") == "correct"

def test_pair():
    p = to_pair({"pair_id":"x","source":"livebench-math","question":"q","response_A":"r1","response_B":"r2","label":"B>A"})
    assert p.correct == "r2" and p.wrong == "r1" and p.category == "math"

if __name__ == "__main__":
    test_parse(); test_aggregate(); test_pair(); print("all tests pass")
