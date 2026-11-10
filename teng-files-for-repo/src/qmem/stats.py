"""Confidence intervals and simple comparisons for logical failure counts.

Default interval: two-sided 95% Wilson, the same as the Steane and surface
records, so all numbers in one table use one method. With k = 0 and n shots the
upper bound is z^2 / (n + z^2), about 3.84/n (0.000384 for 0/10,000). Exact
Clopper-Pearson is available too (upper bound 1 - 0.025^(1/n) at k = 0).
All intervals and tests here are pointwise: one setting at a time.
"""

from __future__ import annotations

import math

from scipy import stats as _st

from .reference import per_round


def clopper_pearson(k: int, n: int, conf: float = 0.95) -> tuple:
    _check_counts(k, n)
    a = 1.0 - conf
    lo = 0.0 if k == 0 else float(_st.beta.ppf(a / 2, k, n - k + 1))
    hi = 1.0 if k == n else float(_st.beta.ppf(1 - a / 2, k + 1, n - k))
    return lo, hi


def wilson(k: int, n: int, conf: float = 0.95) -> tuple:
    """Wilson score interval, the same one the Steane and surface records use.

    The bounds are set exactly to 0 when k = 0 and to 1 when k = n. Computing
    center - half there leaves floating point residue like 1e-18 instead of 0.
    """
    _check_counts(k, n)
    z = float(_st.norm.ppf(1 - (1 - conf) / 2))
    phat = k / n
    denom = 1 + z * z / n
    center = (phat + z * z / (2 * n)) / denom
    half = z * math.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n)) / denom
    low = 0.0 if k == 0 else max(0.0, center - half)
    high = 1.0 if k == n else min(1.0, center + half)
    return low, high


def interval(k: int, n: int, conf: float = 0.95, method: str = "wilson") -> tuple:
    if method in ("clopper-pearson", "exact", "cp"):
        return clopper_pearson(k, n, conf)
    if method == "wilson":
        return wilson(k, n, conf)
    raise ValueError(f"unknown interval method {method!r}")


def zero_failure_upper(n: int, conf: float = 0.95) -> float:
    """Two-sided Clopper-Pearson upper bound when no failures were seen."""
    return 1.0 - ((1.0 - conf) / 2.0) ** (1.0 / n)


def per_round_interval(k: int, n: int, rounds: int, conf: float = 0.95, method="wilson"):
    """Per-round rate and interval. The map P -> eps is increasing, so the
    interval endpoints map directly."""
    lo, hi = interval(k, n, conf, method)
    return per_round(k / n, rounds), per_round(lo, rounds), per_round(hi, rounds)


def binomial_pvalue(k: int, n: int, expected: float) -> float:
    """Two-sided exact test of the observed count against an expected rate."""
    _check_counts(k, n)
    expected = min(max(float(expected), 0.0), 1.0)
    if expected in (0.0, 1.0):
        return 1.0 if k == round(expected * n) else 0.0
    return float(_st.binomtest(k, n, expected).pvalue)


def two_sample_pvalue(k1: int, n1: int, k2: int, n2: int) -> float:
    """Fisher exact test: are two failure rates different?"""
    _check_counts(k1, n1)
    _check_counts(k2, n2)
    return float(_st.fisher_exact([[k1, n1 - k1], [k2, n2 - k2]]).pvalue)


def shots_for_relative_halfwidth(P: float, rel: float = 0.2, conf: float = 0.95) -> int:
    """Shots so the normal-approx CI half width is about rel * P."""
    if not 0 < P < 1:
        raise ValueError("P must be in (0, 1)")
    z = float(_st.norm.ppf(1 - (1 - conf) / 2))
    return int(math.ceil(z * z * (1 - P) / (rel * rel * P)))


def shots_to_separate(P1: float, P2: float, conf: float = 0.95, power: float = 0.8) -> int:
    """Shots per setting (each code) to tell P1 from P2 with the given power."""
    if P1 == P2:
        return math.inf
    za = float(_st.norm.ppf(1 - (1 - conf) / 2))
    zb = float(_st.norm.ppf(power))
    return int(math.ceil((za + zb) ** 2 * (P1 * (1 - P1) + P2 * (1 - P2)) / (P1 - P2) ** 2))


def _check_counts(k, n):
    if n <= 0 or k < 0 or k > n:
        raise ValueError(f"need 0 <= k <= n and n > 0, got k={k}, n={n}")
