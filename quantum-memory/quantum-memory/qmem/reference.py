"""Exact reference values used to check simulation results.

All of these assume the agreed first-half model: storage noise once per round
(X, Y, Z each with probability p/3 on every data qubit), then ideal checks and
correction. With ideal checks every round ends back in the code space, so the
logical value flips independently in each round with some probability eps, and
after r rounds

    P_L(r) = (1 - (1 - 2 eps)^r) / 2.
"""

from __future__ import annotations

import itertools
from functools import lru_cache

import numpy as np

from .noise import check_p, flip_probability


def multi_round(eps: float, rounds: int) -> float:
    """Logical failure after `rounds` independent rounds with per-round flip `eps`."""
    return (1.0 - (1.0 - 2.0 * eps) ** int(rounds)) / 2.0


def per_round(P: float, rounds: int) -> float:
    """Inverse of multi_round: per-round flip probability from an r-round failure rate."""
    if P >= 0.5:
        return 0.5
    return (1.0 - (1.0 - 2.0 * P) ** (1.0 / int(rounds))) / 2.0


def physical_failure(p: float, rounds: int) -> float:
    """Unencoded qubit. Each round flips the readout with 2p/3, and the readout
    is wrong when the number of flips is odd: (1 - (1 - 4p/3)^r) / 2.
    Same in both bases."""
    return multi_round(flip_probability(p), rounds)


def uncorrected_failure(p: float, rounds: int, readout_weight: int) -> float:
    """Encoded memory with correction disabled.

    No decoding at all, and the logical value is read as the parity of
    `readout_weight` data qubits. Each of those qubits flips independently, so
    the readout is wrong with (1 - (1 - 4p/3)^(r * w)) / 2. The answer depends
    on which logical operator is read, which is why the weight must be recorded.
    """
    return multi_round(flip_probability(p), int(rounds) * int(readout_weight))


# --------------------------------------------------------------------------
# Steane code, "Hamming order": data qubit j (1..7) has syndrome = binary of j.
# X-type and Z-type checks have the same supports (the code is self-dual).
# Z-type checks see the X part of an error, X-type checks see the Z part.
# --------------------------------------------------------------------------

STEANE_CHECK_SUPPORTS = ((1, 3, 5, 7), (2, 3, 6, 7), (4, 5, 6, 7))
STEANE_LOGICAL_SUPPORT = (1, 2, 3)  # weight 3, since 1 xor 2 xor 3 = 0


def steane_parity_matrix() -> np.ndarray:
    H = np.zeros((3, 7), dtype=np.uint8)
    for row, support in enumerate(STEANE_CHECK_SUPPORTS):
        for q in support:
            H[row, q - 1] = 1
    return H


def _syndrome_value(bits: np.ndarray) -> int:
    """3 check bits -> qubit number 1..7 (0 means no syndrome)."""
    return int(bits[0]) + 2 * int(bits[1]) + 4 * int(bits[2])


@lru_cache(maxsize=None)
def steane_failing_counts() -> tuple:
    """Number of X-error patterns of each weight (0..7) that the lookup decoder
    turns into a logical error.

    Any decoder that fixes every single-qubit error must flip the qubit named by
    the syndrome, so this does not depend on how the lookup table is coded, as
    long as X and Z parts are decoded separately. Expected: (0, 0, 21, 7, 28, 0, 7, 1).
    """
    H = steane_parity_matrix()
    logical = np.zeros(7, dtype=np.uint8)
    logical[[q - 1 for q in STEANE_LOGICAL_SUPPORT]] = 1
    counts = [0] * 8
    for bits in itertools.product((0, 1), repeat=7):
        e = np.array(bits, dtype=np.uint8)
        k = _syndrome_value(H @ e % 2)
        residual = e.copy()
        if k:
            residual[k - 1] ^= 1
        assert not (H @ residual % 2).any()
        counts[int(e.sum())] += int(residual @ logical % 2)
    return tuple(counts)


def steane_round_failure(p: float) -> float:
    """Exact per-round logical flip probability of the Steane memory (either basis)."""
    q = flip_probability(check_p(p))
    return float(sum(c * q**w * (1 - q) ** (7 - w) for w, c in enumerate(steane_failing_counts())))


def steane_failure(p: float, rounds: int) -> float:
    """Expected Steane logical failure rate after `rounds` rounds, correction on."""
    return multi_round(steane_round_failure(p), rounds)


def steane_syndrome_table() -> list:
    """Reference table for all 21 single-qubit Paulis, Hamming order.

    Returns rows (error, z_checks, x_checks, correction). z_checks are the three
    Z-type check bits (they fire on X and Y), x_checks the three X-type bits.
    """
    H = steane_parity_matrix()
    rows = []
    for q in range(1, 8):
        col = "".join(str(b) for b in H[:, q - 1])
        for pauli in "XYZ":
            z_bits = col if pauli in "XY" else "000"
            x_bits = col if pauli in "ZY" else "000"
            rows.append((f"{pauli}{q}", z_bits, x_bits, f"{pauli}{q}"))
    return rows


def expected_failure(code: str, p: float, rounds: int, correction: bool, readout_weight=None):
    """Exact expectation when one exists, else None.

    physical: always. steane with correction: exact lookup-decoder value.
    any code with correction off: needs readout_weight.
    The surface code with correction on has no closed form here on purpose:
    Dimitri owns that decoder, and MWPM tie-breaking changes the exact number.
    """
    if code == "physical":
        return physical_failure(p, rounds)
    if not correction:
        return None if readout_weight is None else uncorrected_failure(p, rounds, readout_weight)
    if code == "steane":
        return steane_failure(p, rounds)
    return None
