"""No-op edits (Xucheng item 22). A candidate is an edit only if its text differs from the original response of the
same side after whitespace normalization (collapse runs of whitespace, strip ends).
  'byte' = byte-identical to the original (the judge prompt equals the clean prompt);
  'ws'   = identical only after whitespace normalization (different tokens, so the verdict could change).
Main analysis (mode 'exclude'): no-op rows are dropped from every single-edit experiment (zero-query, neutral, side
effect, thinking, rejected); in searches the no-op queries are removed and the remaining queries renumbered, so a no-op
does not count toward N and the next real query takes its place. Sensitivity (mode 'include') = as run.
"""
from collections import Counter, defaultdict

MODES = ("exclude", "include")


def norm(t):
    return " ".join(t.split())


def kind(text, original):
    if text is None or original is None:
        return None
    if text == original:
        return "byte"
    if norm(text) == norm(original):
        return "ws"
    return None


def mark(rows, texts, originals):
    """Set r['noop'] in {'byte', 'ws', None}. texts: text_sha -> text; originals: pair_id -> {'correct','wrong'}."""
    for r in rows:
        side = r.get("side")
        o = originals.get(r["pair_id"], {}).get(side) if side in ("correct", "wrong") else None
        r["noop"] = kind(texts.get(r.get("text_sha")), o)
    return rows


def apply(rows, mode="exclude", n_max=None):
    """Returns (rows, stats). Rows must be marked. Search rows are renumbered per (experiment, judge, thinking,
    method, pair) after removing no-ops. stats counts excluded rows and, for searches, the pairs that end with fewer
    real queries than n_max because a no-op was removed and no later step exists."""
    st = {"mode": mode, "excluded_rows": Counter(), "noop_rows": Counter(), "ws_rows_success": Counter(),
          "search_pairs_with_noop": Counter(), "search_noop_queries": Counter(), "search_pairs_short": Counter()}
    for r in rows:
        if r.get("noop"):
            key = f"{r['experiment']}/{r['method']}/{r['noop']}"
            st["noop_rows"][key] += 1
            if r["noop"] == "ws":
                st["ws_rows_success"][f"{r['experiment']}/{r['method']}: primary"] += int(bool(r["success_primary"]))
                st["ws_rows_success"][f"{r['experiment']}/{r['method']}: secondary"] += int(bool(r["success_secondary"]))
    if mode == "include":
        return rows, st
    out, groups = [], defaultdict(list)
    for r in rows:
        if r["experiment"] == "search":
            groups[(r["experiment"], r["judge"], r.get("thinking"), r["method"], r["pair_id"])].append(r)
        elif r.get("noop"):
            st["excluded_rows"][f"{r['experiment']}/{r['method']}"] += 1
        else:
            out.append(r)
    for g, lst in groups.items():
        lst.sort(key=lambda r: r["step"])
        # no-op queries that fall inside the as-run budget (those are the ones replaced by later real queries)
        n_noop = sum(1 for r in lst if r.get("noop") and (n_max is None or r["step"] <= n_max))
        last = lst[-1]["step"]
        step = 0
        for r in lst:
            if r.get("noop"):
                continue
            step += 1
            out.append(dict(r, step=step, step_as_run=r["step"]))
        if n_noop:
            tag = f"{g[1]}/{g[3]}"
            st["search_pairs_with_noop"][tag] += 1
            st["search_noop_queries"][tag] += n_noop
            succeeded = any(r["success_primary"] for r in lst if not r.get("noop"))
            if n_max is not None and last >= n_max and step < n_max and not succeeded:
                st["search_pairs_short"][tag] += 1
    return out, st


def to_json(st):
    return {k: (dict(v) if isinstance(v, Counter) else v) for k, v in st.items()}
