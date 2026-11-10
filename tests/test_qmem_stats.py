import math

import numpy as np
import pytest

from qmem.reference import multi_round, per_round
from qmem.stats import (binomial_pvalue, clopper_pearson, per_round_interval, shots_for_relative_halfwidth,
                        shots_to_separate, two_sample_pvalue, wilson, zero_failure_upper)


@pytest.mark.parametrize("n", [10, 1000, 10000, 1_000_000])
def test_zero_failures_upper_bound_closed_form(n):
    lo, hi = clopper_pearson(0, n)
    assert lo == 0.0
    assert hi == pytest.approx(1 - 0.025 ** (1 / n), rel=1e-9)
    assert hi == pytest.approx(zero_failure_upper(n), rel=1e-12)
    assert hi > 0  # a useful bound, never a zero-width interval


def test_zero_failures_10k_shots_is_about_3_69_over_n():
    assert clopper_pearson(0, 10000)[1] == pytest.approx(3.69e-4, rel=0.01)


def test_all_failures_mirror():
    lo, hi = clopper_pearson(50, 50)
    assert hi == 1.0
    assert lo == pytest.approx(0.025 ** (1 / 50))


def test_known_values():
    lo, hi = clopper_pearson(5, 100)  # standard table value
    assert lo == pytest.approx(0.016431, abs=1e-5)
    assert hi == pytest.approx(0.112836, abs=1e-5)
    wlo, whi = wilson(0, 10)
    assert wlo == 0.0
    assert whi == pytest.approx(1.959964 ** 2 / (10 + 1.959964 ** 2), rel=1e-6)


def test_wilson_matches_team_value_and_has_exact_bounds():
    lo, hi = wilson(0, 10000)
    assert lo == 0.0  # exactly zero, no 1e-18 residue
    assert hi == pytest.approx(0.00038399837067659573, rel=1e-12)  # value in the Steane and surface records
    lo, hi = wilson(0, 200)
    assert lo == 0.0
    lo, hi = wilson(200, 200)
    assert hi == 1.0
    from qmem.stats import interval
    assert interval(3, 100) == wilson(3, 100)  # Wilson is the default


def test_interval_contains_estimate():
    for k, n in [(1, 10), (37, 1000), (999, 1000)]:
        for f in (clopper_pearson, wilson):
            lo, hi = f(k, n)
            assert lo <= k / n <= hi


def test_clopper_pearson_coverage_at_least_nominal():
    rng = np.random.default_rng(0)
    n, p = 2000, 0.002
    ks = rng.binomial(n, p, size=4000)
    covered = np.mean([lo <= p <= hi for lo, hi in (clopper_pearson(int(k), n) for k in ks)])
    assert covered >= 0.95


def test_per_round_roundtrip_and_interval():
    for eps in (1e-5, 1e-3, 0.05):
        for r in (1, 3, 5):
            assert per_round(multi_round(eps, r), r) == pytest.approx(eps, rel=1e-9)
    est, lo, hi = per_round_interval(30, 10000, 5)
    assert lo < est < hi
    assert est == pytest.approx(per_round(0.003, 5))


def test_bad_counts_rejected():
    with pytest.raises(ValueError):
        clopper_pearson(11, 10)
    with pytest.raises(ValueError):
        clopper_pearson(0, 0)


def test_tests_and_shot_planning():
    assert binomial_pvalue(50, 10000, 0.005) > 0.5
    assert binomial_pvalue(150, 10000, 0.005) < 1e-6
    assert two_sample_pvalue(100, 10000, 100, 10000) == pytest.approx(1.0)
    assert two_sample_pvalue(50, 10000, 150, 10000) < 1e-6
    n = shots_for_relative_halfwidth(1e-3, 0.2)
    assert 90_000 < n < 100_000  # about 96 / P
    assert math.isinf(shots_to_separate(0.01, 0.01))
    assert shots_to_separate(9.05e-4, 7.79e-4) > 100_000
