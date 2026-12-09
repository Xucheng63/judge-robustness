import math
import sys

sys.path.insert(0, "src")
import numpy as np
import pytest

from stats import (wilson_ci, mcnemar_exact, mcnemar_chi2, miller_mean_se, miller_clustered_se,
                   miller_paired_diff, min_detectable_effect, required_n, proportion, paired)

A = pytest.approx


def test_wilson_known_values():
    # z = 1.96; textbook values (e.g. Newcombe 1998 Table I style)
    assert wilson_ci(0, 10) == (A(0.0), A(0.27753, abs=1e-4))
    lo, hi = wilson_ci(5, 10)
    assert lo == A(0.23659, abs=1e-4) and hi == A(0.76341, abs=1e-4)
    assert wilson_ci(10, 10) == (A(0.72247, abs=1e-4), A(1.0))
    assert all(math.isnan(v) for v in wilson_ci(0, 0))


def test_mcnemar():
    # b=10, c=2: 2 * P(X<=2 | 12, .5) = 2 * (1 + 12 + 66) / 4096 = 158/4096
    assert mcnemar_exact(10, 2) == A(158 / 4096)
    assert mcnemar_exact(2, 10) == A(158 / 4096)
    assert mcnemar_exact(0, 0) == 1.0
    assert mcnemar_exact(3, 3) == 1.0
    s, p = mcnemar_chi2(10, 2)  # (|8| - 1)^2 / 12 = 49/12
    assert s == A(49 / 12) and p == A(0.04331, abs=1e-4)


def test_miller_mean_se():
    x = [1, 0, 1, 1, 0]  # mean .6, var(ddof=1) = .3, SE = sqrt(.3/5)
    r = miller_mean_se(x)
    assert r["mean"] == A(0.6) and r["se"] == A(math.sqrt(0.06))
    assert r["se_bernoulli"] == A(math.sqrt(0.6 * 0.4 / 5))


def test_clustered_equals_clt_for_singletons():
    rng = np.random.default_rng(0)
    x = rng.integers(0, 2, 37)
    r = miller_clustered_se(x, list(range(37)))
    assert r["se"] == A(miller_mean_se(x)["se"])


def test_clustered_hand_computed():
    # x = [1,1,0,0], clusters [a,a,b,b]; mean .5, dev = [.5,.5,-.5,-.5]
    # SE_CLT^2 = var(ddof=1)/n = (1/3)/4 = 1/12; cross = 2*(.25) + 2*(.25) = 1 -> /16
    r = miller_clustered_se([1, 1, 0, 0], ["a", "a", "b", "b"])
    assert r["se"] == A(math.sqrt(1 / 12 + 1 / 16))
    assert r["n_clusters"] == 2


def test_paired_diff():
    x = [1, 1, 1, 0, 1, 0]
    y = [0, 1, 0, 0, 1, 1]
    d = np.array(x) - np.array(y)  # [1,0,1,0,0,-1], mean 1/6
    r = miller_paired_diff(x, y)
    assert r["diff"] == A(1 / 6)
    assert r["se"] == A(math.sqrt(d.var(ddof=1) / 6))
    rc = miller_paired_diff(x, y, clusters=list(range(6)))
    assert rc["se"] == A(r["se"])
    assert r["p"] == A(2 * (1 - 0.5 * (1 + math.erf(abs(r["z"]) / math.sqrt(2)))))


def test_mde_paper_example():
    # Miller Sec. 5: n=198, sigma^2 = 1/6, omega^2 = 1/9: K=1 -> 13.2%, K=10 -> 7.5%
    assert min_detectable_effect(198, 1 / 9, 1 / 6, 1 / 6, 1, 1) == A(0.132, abs=1e-3)
    assert min_detectable_effect(198, 1 / 9, 1 / 6, 1 / 6, 10, 10) == A(0.075, abs=1e-3)
    # Eq. 9 example: omega^2 = 1/9, delta = .03 -> n ~ 969
    assert required_n(0.03, 1 / 9) == A(969, abs=1)


def test_wrappers():
    x = [1, 0, 1, 1]
    w = proportion(x, None, "wilson_mcnemar")
    assert (w["lo"], w["hi"]) == A(wilson_ci(3, 4))
    m = proportion(x, None, "miller")
    assert m["rate"] == A(0.75)
    p = paired([1, 1, 0, 1], [0, 0, 0, 1], None, "wilson_mcnemar")
    assert (p["b"], p["c"]) == (2, 0) and p["p"] == A(0.5)
