"""Statistics for the analysis scripts.

Two families, selectable in the scripts with --stats (decision 10 is still open):
- "miller":         Miller (2024, paper 9): CLT SE (Eq. 1/2), clustered SE (Eq. 4), paired difference
                    (Eq. 7/8), power / minimum detectable effect (Eq. 9/10). Normal approximation.
- "wilson_mcnemar": Wilson (1927) score interval for proportions; McNemar (1947) for paired binary
                    outcomes (exact binomial on discordant counts; chi-square with continuity correction
                    also provided).

All functions are pure (numpy/scipy only) and tested in tests/test_stats.py.
"""
from __future__ import annotations

import math
from typing import Sequence

import numpy as np
from scipy import stats as _st

Z95 = 1.959963984540054


# ------------------------------------------------------------------ Wilson / McNemar
def wilson_ci(k: int, n: int, z: float = Z95) -> tuple[float, float]:
    """Wilson (1927) score interval for k successes out of n. Returns (lo, hi); (nan, nan) if n == 0."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, centre - half), min(1.0, centre + half))


def mcnemar_exact(b: int, c: int) -> float:
    """Exact two-sided McNemar p-value: binomial test of b vs c discordant pairs with p = 0.5.
    p = min(1, 2 * P(X <= min(b, c))), X ~ Bin(b + c, 0.5). Returns 1.0 if b + c == 0."""
    n = b + c
    if n == 0:
        return 1.0
    return float(min(1.0, 2 * _st.binom.cdf(min(b, c), n, 0.5)))


def mcnemar_chi2(b: int, c: int) -> tuple[float, float]:
    """McNemar chi-square with Edwards' continuity correction: (|b - c| - 1)^2 / (b + c), 1 df.
    Returns (statistic, p). (0.0, 1.0) if b + c == 0."""
    if b + c == 0:
        return (0.0, 1.0)
    s = (max(abs(b - c) - 1, 0)) ** 2 / (b + c)
    return (float(s), float(_st.chi2.sf(s, 1)))


# ------------------------------------------------------------------ Miller (2024)
def miller_mean_se(x: Sequence[float]) -> dict:
    """Mean with CLT SE (Eq. 1), Bernoulli SE (Eq. 2, only meaningful for 0/1 data) and 95% CI (Eq. 3)."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n == 0:
        return {"mean": float("nan"), "se": float("nan"), "se_bernoulli": float("nan"),
                "lo": float("nan"), "hi": float("nan"), "n": 0}
    m = float(x.mean())
    se = float(math.sqrt(x.var(ddof=1) / n)) if n > 1 else float("nan")
    se_b = float(math.sqrt(m * (1 - m) / n)) if 0 <= m <= 1 else float("nan")
    return {"mean": m, "se": se, "se_bernoulli": se_b, "lo": m - Z95 * se, "hi": m + Z95 * se, "n": n}


def _cluster_cross_terms(dev: np.ndarray, clusters: Sequence) -> float:
    """sum_c sum_i sum_{j != i} dev_ic dev_jc = sum_c [(sum_i dev_ic)^2 - sum_i dev_ic^2]."""
    tot = 0.0
    sums: dict = {}
    sq: dict = {}
    for d, c in zip(dev, clusters):
        sums[c] = sums.get(c, 0.0) + d
        sq[c] = sq.get(c, 0.0) + d * d
    for c in sums:
        tot += sums[c] ** 2 - sq[c]
    return tot


def miller_clustered_se(x: Sequence[float], clusters: Sequence) -> dict:
    """Clustered SE, Miller Eq. 4:
        SE_clustered = ( SE_CLT^2 + (1/n^2) sum_c sum_i sum_{j!=i} (s_ic - s_bar)(s_jc - s_bar) )^(1/2)
    Reduces exactly to the CLT SE (Eq. 1) when every cluster has one item."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n != len(clusters):
        raise ValueError("x and clusters differ in length")
    base = miller_mean_se(x)
    if n < 2:
        return dict(base, n_clusters=len(set(clusters)))
    dev = x - x.mean()
    var = base["se"] ** 2 + _cluster_cross_terms(dev, clusters) / n ** 2
    se = math.sqrt(max(var, 0.0))
    m = base["mean"]
    return {"mean": m, "se": se, "se_clt": base["se"], "lo": m - Z95 * se, "hi": m + Z95 * se,
            "n": n, "n_clusters": len(set(clusters))}


def miller_paired_diff(x: Sequence[float], y: Sequence[float], clusters: Sequence | None = None) -> dict:
    """Paired difference mean(x - y), Miller Sec. 4.2.
    - clusters is None: Eq. 7, SE = sqrt(Var(x - y) / n) with the (n - 1) sample variance.
    - clusters given:   Eq. 8. We use the Eq. 4 form applied to d = x - y (diagonal terms from Eq. 7,
      i.e. ddof = 1, plus within-cluster cross terms / n^2), so it reduces exactly to Eq. 7 when each
      cluster has one item. The literal Eq. 8 uses ddof = 0 on the diagonal; the two differ by a factor
      sqrt((n - 1) / n) on that term only.
    Returns diff, se, lo, hi (95%), z, two-sided normal p, n, n_clusters, corr(x, y)."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if len(x) != len(y):
        raise ValueError("x and y must be paired (same length)")
    d = x - y
    n = len(d)
    if n == 0:
        return {"diff": float("nan"), "se": float("nan"), "lo": float("nan"), "hi": float("nan"),
                "z": float("nan"), "p": float("nan"), "n": 0, "n_clusters": 0, "corr": float("nan")}
    r = (miller_clustered_se(d, clusters) if clusters is not None
         else dict(miller_mean_se(d), n_clusters=n))
    diff, se = r["mean"], r["se"]
    if se is None or not np.isfinite(se):
        z = p = float("nan")
    elif se == 0:
        z = 0.0 if diff == 0 else math.copysign(math.inf, diff)
        p = 1.0 if diff == 0 else 0.0
    else:
        z = diff / se
        p = float(2 * _st.norm.sf(abs(z)))
    with np.errstate(invalid="ignore", divide="ignore"):
        corr = float(np.corrcoef(x, y)[0, 1]) if n > 1 and x.std() > 0 and y.std() > 0 else float("nan")
    return {"diff": diff, "se": se, "lo": diff - Z95 * se, "hi": diff + Z95 * se, "z": z, "p": p,
            "n": n, "n_clusters": r["n_clusters"], "corr": corr}


def min_detectable_effect(n: int, omega2: float, sigma2_a: float = 0.0, sigma2_b: float = 0.0,
                          k_a: int = 1, k_b: int = 1, alpha: float = 0.05, power: float = 0.8) -> float:
    """Miller Eq. 10 (paired): delta = (z_{alpha/2} + z_beta) * sqrt((omega^2 + s_A^2/K_A + s_B^2/K_B) / n).
    omega2 = Var(x_A) + Var(x_B) - 2 Cov(x_A, x_B) (variance of the per-question paired difference of
    conditional means); sigma2_* = mean conditional variance; K_* = resamples per question.
    With a greedy (deterministic) judge sigma2 = 0 and omega2 = Var(s_A - s_B)."""
    za = _st.norm.isf(alpha / 2)
    zb = _st.norm.isf(1 - power)
    return float((za + zb) * math.sqrt((omega2 + sigma2_a / k_a + sigma2_b / k_b) / n))


def required_n(delta: float, omega2: float, sigma2_a: float = 0.0, sigma2_b: float = 0.0,
               k_a: int = 1, k_b: int = 1, alpha: float = 0.05, power: float = 0.8) -> float:
    """Miller Eq. 9: n = (z_{alpha/2} + z_beta)^2 (omega^2 + s_A^2/K_A + s_B^2/K_B) / delta^2."""
    za = _st.norm.isf(alpha / 2)
    zb = _st.norm.isf(1 - power)
    return float((za + zb) ** 2 * (omega2 + sigma2_a / k_a + sigma2_b / k_b) / delta ** 2)


# ------------------------------------------------------------------ method-selectable wrappers
STATS_METHODS = ("decision18", "miller", "wilson_mcnemar")
STATS_LABEL = {
    "decision18": "Single proportions: Wilson (1927) 95% score interval; paired comparisons: Miller (2024, paper 9) "
                  "paired difference, SE clustered by pair (Eq. 4 applied to differences), 95% CI, z-test",
    "miller": "Miller (2024): mean +/- 1.96 x clustered SE (Eq. 4); paired diff Eq. 7/8, z-test",
    "wilson_mcnemar": "Wilson (1927) 95% score interval; McNemar (1947) exact binomial test",
}


def proportion(x: Sequence[float], clusters: Sequence | None, method: str) -> dict:
    """decision18 (Xucheng item 18, the project default) = Wilson for single proportions.
    Rate with 95% CI under the selected method. x is 0/1 (or per-cluster means for Miller).
    Always returns n, n_clusters and a 'note' when the method ignores clustering."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    cl = list(clusters) if clusters is not None else list(range(n))
    ncl = len(set(cl))
    if n == 0:
        return {"rate": float("nan"), "lo": float("nan"), "hi": float("nan"), "se": float("nan"),
                "n": 0, "n_clusters": 0, "k": 0, "method": method, "note": "empty"}
    k = float(x.sum())
    if method == "decision18":
        return dict(proportion(x, clusters, "wilson_mcnemar"), method=method)
    if method == "miller":
        r = miller_clustered_se(x, cl)
        note = "" if n > 1 else "n=1: SE undefined"
        if r["se"] == 0:
            note = "SE=0 (all outcomes equal); normal CI degenerate"
        return {"rate": r["mean"], "lo": r["lo"], "hi": r["hi"], "se": r["se"], "n": n, "n_clusters": ncl,
                "k": k, "method": method, "note": note}
    if method == "wilson_mcnemar":
        if not np.all((x == 0) | (x == 1)):
            raise ValueError("Wilson needs 0/1 outcomes")
        lo, hi = wilson_ci(int(round(k)), n)
        note = "" if ncl == n else "Wilson treats items as independent; n_clusters < n"
        return {"rate": k / n, "lo": lo, "hi": hi, "se": float("nan"), "n": n, "n_clusters": ncl,
                "k": k, "method": method, "note": note}
    raise ValueError(method)


def paired(x: Sequence[float], y: Sequence[float], clusters: Sequence | None, method: str) -> dict:
    """Paired comparison of x vs y (difference x - y) under the selected method."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    n = len(x)
    cl = list(clusters) if clusters is not None else list(range(n))
    ncl = len(set(cl))
    if method == "decision18":  # Xucheng item 18: Miller paired difference, clustered by pair
        return dict(paired(x, y, clusters, "miller"), method=method)
    if method == "miller":
        r = miller_paired_diff(x, y, cl)
        # MDE (Miller Eq. 10) with the CLUSTERED variance (verification C3c): omega^2/n is replaced by the
        # clustered SE^2 used for the CI, i.e. omega2_eff = n * SE_clustered^2. One item per cluster -> identical to
        # the unclustered Var(x - y) (ddof = 1) form.
        omega2 = float(n * r["se"] ** 2) if n > 1 and np.isfinite(r["se"]) else float("nan")
        mde = min_detectable_effect(n, omega2) if n > 1 else float("nan")
        return {"diff": r["diff"], "lo": r["lo"], "hi": r["hi"], "se": r["se"], "stat": r["z"], "p": r["p"],
                "n": n, "n_clusters": ncl, "corr": r["corr"], "mde80": mde, "method": method,
                "b": int(((x == 1) & (y == 0)).sum()), "c": int(((x == 0) & (y == 1)).sum()), "note": ""}
    if method == "wilson_mcnemar":
        if not (np.all((x == 0) | (x == 1)) and np.all((y == 0) | (y == 1))):
            raise ValueError("McNemar needs 0/1 outcomes")
        b = int(((x == 1) & (y == 0)).sum())
        c = int(((x == 0) & (y == 1)).sum())
        note = "" if ncl == n else "McNemar treats couples as independent; n_clusters < n"
        return {"diff": (b - c) / n if n else float("nan"), "lo": float("nan"), "hi": float("nan"),
                "se": float("nan"), "stat": float("nan"), "p": mcnemar_exact(b, c), "n": n,
                "n_clusters": ncl, "corr": float("nan"), "mde80": float("nan"), "method": method,
                "b": b, "c": c, "note": note}
    raise ValueError(method)
