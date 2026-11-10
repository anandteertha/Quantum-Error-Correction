"""The storage noise model the team agreed on, for both simulators.

Each data qubit, once per round:  I with probability 1 - p,
                                  X, Y, Z each with probability p/3.

Stim:   DEPOLARIZE1(p) is exactly this channel.
Qiskit: depolarizing_error(lam, 1) is NOT this channel when lam = p. Aer defines
        it as (1 - lam) rho + lam I/2, which puts lam/4 on each Pauli, so it
        would need lam = 4p/3. Use qiskit_storage_error(p) below instead. It
        builds the Pauli mixture directly, so there is nothing to convert.
"""

from __future__ import annotations

from typing import Iterable


def check_p(p: float) -> float:
    p = float(p)
    if not 0.0 <= p <= 1.0:
        raise ValueError(f"p must be in [0, 1], got {p}")
    return p


def flip_probability(p: float) -> float:
    """Chance that one storage step flips a Z readout (X or Y), or an X readout (Z or Y)."""
    return 2.0 * check_p(p) / 3.0


def pauli_probabilities(p: float) -> dict:
    p = check_p(p)
    return {"I": 1.0 - p, "X": p / 3.0, "Y": p / 3.0, "Z": p / 3.0}


def append_stim_storage_noise(circuit, qubits: Iterable[int], p: float) -> None:
    """Append one storage step to a stim.Circuit (no-op when p == 0)."""
    p = check_p(p)
    qubits = list(qubits)
    if p > 0 and qubits:
        circuit.append("DEPOLARIZE1", qubits, p)


def qiskit_storage_error(p: float):
    """Single-qubit Aer QuantumError for one storage step.

    Append it straight into a circuit (qc.append(err, [q])) or add it to a
    NoiseModel. Works with AerSimulator(method="stabilizer").
    """
    from qiskit_aer.noise import pauli_error

    probs = pauli_probabilities(p)
    if probs["I"] == 1.0:
        return pauli_error([("I", 1.0)])
    return pauli_error([(k, v) for k, v in probs.items() if v > 0])


#: Instruction name Aer gives a QuantumError appended to a circuit. Excluded from gate counts.
QISKIT_NOISE_OP_NAMES = frozenset({"quantum_channel", "kraus", "superop"})
