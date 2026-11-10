import itertools

import numpy as np
import pytest

from qmem.reference import (STEANE_LOGICAL_SUPPORT, expected_failure, multi_round, physical_failure,
                            steane_failing_counts, steane_parity_matrix, steane_round_failure,
                            steane_syndrome_table, uncorrected_failure)


def test_physical_formula_limits():
    assert physical_failure(0.0, 5) == 0.0
    for r in (1, 3, 5):
        assert physical_failure(0.75, r) == pytest.approx(0.5)  # fully depolarizing
    assert physical_failure(0.03, 1) == pytest.approx(0.02)  # 2p/3
    assert physical_failure(0.03, 5) == pytest.approx((1 - (1 - 0.04) ** 5) / 2)


def test_uncorrected_is_parity_of_w_independent_qubits():
    p, r, w = 0.01, 3, 3
    q = physical_failure(p, r)  # each qubit's net flip after r rounds
    odd = sum(np.prod([q if b else 1 - q for b in bits]) for bits in itertools.product((0, 1), repeat=w) if sum(bits) % 2)
    assert uncorrected_failure(p, r, w) == pytest.approx(odd, rel=1e-12)


def test_steane_failing_patterns():
    # every weight-2 X pattern fails, weight-3 only when it is a logical, etc.
    assert steane_failing_counts() == (0, 0, 21, 7, 28, 0, 7, 1)


def test_steane_leading_order_and_values():
    for p in (1e-4, 1e-3):
        q = 2 * p / 3
        assert steane_round_failure(p) == pytest.approx(21 * q * q, rel=0.02)
    assert steane_round_failure(0.001) == pytest.approx(9.30e-6, rel=0.01)
    assert steane_round_failure(0.01) == pytest.approx(9.05e-4, rel=0.01)


def test_steane_code_definition():
    H = steane_parity_matrix()
    logical = np.zeros(7, dtype=int)
    logical[[q - 1 for q in STEANE_LOGICAL_SUPPORT]] = 1
    assert not (H @ logical % 2).any()  # logical commutes with the checks
    assert logical.sum() == 3
    cols = {tuple(H[:, j]) for j in range(7)}
    assert len(cols) == 7 and (0, 0, 0) not in cols  # every single error has its own syndrome


def test_steane_table_has_21_distinct_syndromes():
    table = steane_syndrome_table()
    assert len(table) == 21
    assert len({(z, x) for _, z, x, _ in table}) == 21
    assert all((z, x) != ("000", "000") for _, z, x, _ in table)


def test_expected_dispatch():
    assert expected_failure("physical", 0.01, 3, False) == physical_failure(0.01, 3)
    assert expected_failure("steane", 0.01, 3, True) == pytest.approx(multi_round(steane_round_failure(0.01), 3))
    assert expected_failure("surface_d3", 0.01, 3, True) is None
    assert expected_failure("surface_d3", 0.01, 3, False) is None
    assert expected_failure("surface_d3", 0.01, 3, False, readout_weight=3) == uncorrected_failure(0.01, 3, 3)
