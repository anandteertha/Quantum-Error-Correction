"""Seven-data-qubit Steane memory with ideal checks and a syndrome-only decoder.

Qubit supports are written in q0..q6 order. Qiskit Pauli labels are reversed.
Three Z checks detect X components; three X checks detect Z components.
Syndrome register bit i corresponds to CHECK_SUPPORTS[i] (little endian).
"""

from collections import Counter
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
import math
from numbers import Integral, Real
from typing import Mapping

from qiskit import ClassicalRegister, QuantumCircuit, QuantumRegister
import qiskit
from qiskit_aer import AerSimulator
import qiskit_aer
from qiskit_aer.noise import pauli_error


CHECK_SUPPORTS = ((0, 1, 2, 3), (0, 1, 4, 5), (0, 2, 4, 6))
LOGICAL_X = "XXXXXXX"
LOGICAL_Z = "ZZZZZZZ"


def pauli_label(pauli: str, support: tuple[int, ...]) -> str:
    """Return a seven-qubit Qiskit label (q6 on the left)."""
    return "".join(pauli if q in support else "I" for q in reversed(range(7)))


STABILIZERS = tuple(pauli_label(p, s) for p in ("Z", "X") for s in CHECK_SUPPORTS)
SYNDROME_TO_QUBIT = {
    sum((q in support) << i for i, support in enumerate(CHECK_SUPPORTS)): q
    for q in range(7)
}


def decode_syndrome(syndrome: int) -> int | None:
    """Decode one three-bit syndrome; zero means no correction.

    This function has no access to the injected fault, prepared state, or logical
    measurement. It treats X and Z components independently.
    """
    if isinstance(syndrome, bool) or not isinstance(syndrome, Integral) or not 0 <= syndrome < 8:
        raise ValueError("syndrome must be an integer from 0 through 7")
    return SYNDROME_TO_QUBIT.get(int(syndrome))


def _integer(name: str, value: int, minimum: int, maximum: int | None = None) -> None:
    if (isinstance(value, bool) or not isinstance(value, Integral)
            or value < minimum or (maximum is not None and value > maximum)):
        raise ValueError(f"{name} must be an integer in [{minimum}, {maximum or 'infinity'}]")


@dataclass(frozen=True)
class SteaneConfig:
    basis: str = "Z"
    rounds: int = 1
    p: float = 0.001
    correction: bool = True
    shots: int = 10_000
    seed: int = 569
    logical_value: int = 0

    def __post_init__(self) -> None:
        if self.basis not in ("Z", "X"):
            raise ValueError("basis must be Z (|0_L>) or X (|+_L>)")
        _integer("rounds", self.rounds, 1)
        _integer("shots", self.shots, 1)
        _integer("seed", self.seed, 0, 2**32 - 1)
        _integer("logical_value", self.logical_value, 0, 1)
        if not isinstance(self.correction, bool):
            raise ValueError("correction must be a boolean")
        if (isinstance(self.p, bool) or not isinstance(self.p, Real)
                or not math.isfinite(self.p) or not 0 <= self.p <= 1):
            raise ValueError("p must be a finite probability in [0, 1]")

    @property
    def config_id(self) -> str:
        payload = {"protocol": "steane-ideal-check-v1", **asdict(self)}
        return sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:16]


@dataclass(frozen=True)
class InjectedFault:
    """Deterministic test fault immediately after storage noise in a round (0 based)."""

    round_index: int
    qubit: int
    pauli: str

    def __post_init__(self) -> None:
        _integer("round_index", self.round_index, 0)
        _integer("qubit", self.qubit, 0, 6)
        if self.pauli not in ("X", "Y", "Z"):
            raise ValueError("pauli must be X, Y, or Z")


def prepare_logical(circuit: QuantumCircuit, basis: str, logical_value: int = 0) -> None:
    """Encode the even-weight Hamming-dual superposition, then optionally H_L.

    Pivots 3, 5, 6 each occur in exactly one check support. H on the pivots
    followed by nine CNOTs prepares the uniform span of the three check rows.
    """
    if basis not in ("Z", "X") or logical_value not in (0, 1):
        raise ValueError("invalid logical state")
    for pivot, support in zip((3, 5, 6), CHECK_SUPPORTS):
        circuit.h(pivot)
        for target in support:
            if target != pivot:
                circuit.cx(pivot, target)
    if logical_value:
        circuit.x(range(7))
    if basis == "X":
        circuit.h(range(7))


def measure_checks(circuit: QuantumCircuit, ancilla, z_register, x_register) -> None:
    """Measure all six commuting checks using one reset, ideal ancilla."""
    for i, support in enumerate(CHECK_SUPPORTS):
        circuit.reset(ancilla)
        for q in support:
            circuit.cx(q, ancilla)
        circuit.measure(ancilla, z_register[i])
    for i, support in enumerate(CHECK_SUPPORTS):
        circuit.reset(ancilla)
        circuit.h(ancilla)
        for q in support:
            circuit.cx(ancilla, q)
        circuit.h(ancilla)
        circuit.measure(ancilla, x_register[i])


def apply_lookup_correction(circuit: QuantumCircuit, z_register, x_register) -> None:
    """Physically apply X and Z conditioned only on the measured syndromes."""
    for syndrome in range(1, 8):
        q = decode_syndrome(syndrome)
        with circuit.if_test((z_register, syndrome)):
            circuit.x(q)
        with circuit.if_test((x_register, syndrome)):
            circuit.z(q)


def build_memory(config: SteaneConfig, faults: tuple[InjectedFault, ...] = (),
                 *, measure_logical: bool = True) -> QuantumCircuit:
    """Build storage -> six checks -> optional correction in every round.

    Preparation/check/reset/readout gates are noiseless. Each data qubit gets
    exactly one explicit I/X/Y/Z channel per round. There is no postselection
    or final classical decoder when correction is disabled.
    """
    if any(f.round_index >= config.rounds for f in faults):
        raise ValueError("injected fault lies outside the configured rounds")
    data = QuantumRegister(7, "data")
    anc = QuantumRegister(1, "check")
    circuit = QuantumCircuit(data, anc, name=f"steane_{config.basis}_{config.rounds}r")
    prepare_logical(circuit, config.basis, config.logical_value)
    storage = (pauli_error([("I", 1 - config.p), ("X", config.p / 3),
                            ("Y", config.p / 3), ("Z", config.p / 3)]).to_instruction()
               if config.p else None)
    for r in range(config.rounds):
        z_register = ClassicalRegister(3, f"sz{r}")
        x_register = ClassicalRegister(3, f"sx{r}")
        circuit.add_register(z_register, x_register)
        if storage is not None:
            for q in data:
                circuit.append(storage, [q])
        for fault in faults:
            if fault.round_index == r:
                getattr(circuit, fault.pauli.lower())(data[fault.qubit])
        measure_checks(circuit, anc[0], z_register, x_register)
        if config.correction:
            apply_lookup_correction(circuit, z_register, x_register)
    if measure_logical:
        readout = ClassicalRegister(7, "readout")
        circuit.add_register(readout)
        if config.basis == "X":
            circuit.h(data)
        circuit.measure(data, readout)
    return circuit


def make_simulator() -> AerSimulator:
    # Bound threading for stable laptop performance and seeded reproducibility.
    return AerSimulator(method="stabilizer", max_parallel_threads=1)


def logical_failures(counts: Mapping[int, int], rounds: int, expected: int = 0) -> int:
    """Score parity of the final seven-bit register, above the 6*rounds checks."""
    return sum(n for outcome, n in counts.items()
               if (((outcome >> (6 * rounds)) & 0x7F).bit_count() & 1) != expected)


def wilson_interval(failures: int, shots: int) -> tuple[float, float]:
    """Pointwise two-sided 95% Wilson score interval, including zero failures."""
    _integer("shots", shots, 1)
    _integer("failures", failures, 0, shots)
    z = 1.959963984540054
    rate = failures / shots
    denom = 1 + z * z / shots
    center = (rate + z * z / (2 * shots)) / denom
    radius = z * math.sqrt(rate * (1 - rate) / shots + z * z / (4 * shots**2)) / denom
    return max(0.0, center - radius), min(1.0, center + radius)


def circuit_resources(circuit: QuantumCircuit) -> dict:
    """Static operations: conditional bodies are counted as possible branches."""
    unconditional = Counter()
    conditional = Counter()
    for item in circuit.data:
        if item.operation.name == "if_else":
            for block in item.operation.blocks:
                conditional.update(block.count_ops())
        else:
            unconditional[item.operation.name] += 1
    return {
        "qubit_count": circuit.num_qubits,
        "data_qubit_count": 7,
        "ancilla_qubit_count": 1,
        "circuit_depth": circuit.depth(),
        "gate_counts": dict(sorted(unconditional.items())),
        "conditional_gate_counts_static": dict(sorted(conditional.items())),
        "cx_count": unconditional["cx"],
    }


def run_experiment(config: SteaneConfig) -> tuple[dict, dict[int, int]]:
    """Standalone interface for Teng: (summary record, all raw outcome counts)."""
    circuit = build_memory(config)
    result = make_simulator().run(circuit, shots=config.shots,
                                  seed_simulator=config.seed).result()
    if not result.success:
        raise RuntimeError(f"Aer simulation failed: {result.status}")
    counts = dict(result.get_counts().int_outcomes())
    if sum(counts.values()) != config.shots:
        raise RuntimeError("Aer returned an unexpected shot count")
    failures = logical_failures(counts, config.rounds, config.logical_value)
    low, high = wilson_interval(failures, config.shots)
    correction_gates = sum(
        n * sum(bool((outcome >> (6 * r + offset)) & 7)
                for r in range(config.rounds) for offset in (0, 3))
        for outcome, n in counts.items()
    ) if config.correction else 0
    record = {
        "schema_version": 1, "code": "steane_7_1_3", **asdict(config),
        "logical_failures": failures, "logical_error_rate": failures / config.shots,
        "ci95_low": low, "ci95_high": high, "ci_method": "wilson",
        "simulator": "qiskit-aer", "simulator_version": qiskit_aer.__version__,
        "qiskit_version": qiskit.__version__, "simulation_method": "stabilizer",
        "config_id": config.config_id, "protocol": "steane-ideal-check-v1",
        "noise_model": "independent_data_pauli_I=1-p_X=Y=Z=p/3",
        "accepted_shots": config.shots,
        "mean_executed_correction_gates": correction_gates / config.shots,
        **circuit_resources(circuit),
    }
    return record, counts
