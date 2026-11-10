"""Distance-three rotated surface-code memory with ideal checks and a PyMatching decoder.

Stim generates the memory circuits (``surface_code:rotated_memory_z`` for |0_L>,
``surface_code:rotated_memory_x`` for |+_L>). The only noise is Stim's
``before_round_data_depolarization``: one ``DEPOLARIZE1(p)`` on every data qubit at
the start of every round, i.e. I with probability 1-p and X, Y, Z each with p/3.
Resets, check gates, check-qubit measurements and the final data readout are ideal.

Data qubits are labelled D0..D8 in row-major order of their Stim coordinates
(y first, then x). Check qubits are X0..X3 and Z0..Z3, ordered the same way.
"""

from collections import Counter
from dataclasses import asdict, dataclass, replace
from functools import lru_cache
from hashlib import sha256
from itertools import product
import json
import math
from numbers import Integral, Real
from typing import Mapping

import numpy as np
import pymatching
import stim


PROTOCOL = "surface-ideal-check-v1"
NOISE_MODEL = "independent_data_pauli_I=1-p_X=Y=Z=p/3"
DEFAULT_DECODER_PRIOR = 0.001  # decoder weights when the configured p is zero
_ANNOTATIONS = {"QUBIT_COORDS", "DETECTOR", "OBSERVABLE_INCLUDE", "SHIFT_COORDS", "TICK"}
_NOISE = {"DEPOLARIZE1", "PAULI_CHANNEL_1", "X_ERROR", "Y_ERROR", "Z_ERROR"}


def _integer(name: str, value, minimum: int, maximum: int | None = None) -> None:
    if (isinstance(value, bool) or not isinstance(value, Integral)
            or value < minimum or (maximum is not None and value > maximum)):
        raise ValueError(f"{name} must be an integer in [{minimum}, {maximum or 'infinity'}]")


def wilson_interval(failures: int, shots: int) -> tuple[float, float]:
    """Pointwise two-sided 95% Wilson score interval (same convention as the Steane module).

    Kept local so this module does not depend on a teammate's file.
    """
    _integer("shots", shots, 1)
    _integer("failures", failures, 0, shots)
    z = 1.959963984540054
    rate = failures / shots
    denom = 1 + z * z / shots
    center = (rate + z * z / (2 * shots)) / denom
    radius = z * math.sqrt(rate * (1 - rate) / shots + z * z / (4 * shots**2)) / denom
    # The exact bounds at 0 and n failures are 0 and 1; avoid float residue like 1e-18.
    low = 0.0 if failures == 0 else max(0.0, center - radius)
    high = 1.0 if failures == shots else min(1.0, center + radius)
    return low, high


@dataclass(frozen=True)
class SurfaceConfig:
    basis: str = "Z"
    rounds: int = 1
    p: float = 0.001
    correction: bool = True
    shots: int = 10_000
    seed: int = 569
    distance: int = 3

    def __post_init__(self) -> None:
        if self.basis not in ("Z", "X"):
            raise ValueError("basis must be Z (|0_L>) or X (|+_L>)")
        _integer("rounds", self.rounds, 1)
        _integer("shots", self.shots, 1)
        _integer("seed", self.seed, 0, 2**32 - 1)
        _integer("distance", self.distance, 3)
        if self.distance % 2 == 0:
            raise ValueError("distance must be odd")
        if not isinstance(self.correction, bool):
            raise ValueError("correction must be a boolean")
        # Stim's DEPOLARIZE1 accepts p up to 3/4 (the fully depolarizing channel).
        if (isinstance(self.p, bool) or not isinstance(self.p, Real)
                or not math.isfinite(self.p) or not 0 <= self.p <= 0.75):
            raise ValueError("p must be a finite probability in [0, 0.75]")

    @property
    def config_id(self) -> str:
        payload = {"protocol": PROTOCOL, **asdict(self)}
        return sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:16]


@dataclass(frozen=True)
class InjectedFault:
    """Deterministic test fault at the storage point of a round (0 based), on data qubit D<qubit>."""

    round_index: int
    qubit: int
    pauli: str

    def __post_init__(self) -> None:
        _integer("round_index", self.round_index, 0)
        _integer("qubit", self.qubit, 0)
        if self.pauli not in ("X", "Y", "Z"):
            raise ValueError("pauli must be X, Y, or Z")


def generated_circuit(config: SurfaceConfig) -> stim.Circuit:
    """Stim's generated memory circuit with storage noise only."""
    return stim.Circuit.generated(
        f"surface_code:rotated_memory_{config.basis.lower()}",
        distance=config.distance, rounds=config.rounds,
        before_round_data_depolarization=config.p,
    )


def layout(distance: int = 3) -> dict:
    """Qubit roles, coordinates, check supports and logical supports, read from Stim's circuits."""
    zc = stim.Circuit.generated("surface_code:rotated_memory_z", distance=distance, rounds=1)
    xc = stim.Circuit.generated("surface_code:rotated_memory_x", distance=distance, rounds=1)
    coords = {q: tuple(int(v) for v in c) for q, c in zc.get_final_qubit_coordinates().items()}
    order = lambda q: (coords[q][1], coords[q][0])  # noqa: E731 - row-major
    flat = zc.flattened()
    hadamard, cx_pairs, measured_checks, data = set(), [], [], []
    for inst in flat:
        targets = [t.value for t in inst.targets_copy() if t.is_qubit_target]
        if inst.name == "H":
            hadamard.update(targets)
        elif inst.name == "CX":
            cx_pairs += list(zip(targets[::2], targets[1::2]))
        elif inst.name == "MR":
            measured_checks = targets
        elif inst.name == "M":
            data = targets
    data = sorted(data, key=order)
    label = {q: f"D{i}" for i, q in enumerate(data)}
    x_checks = sorted((q for q in measured_checks if q in hadamard), key=order)
    z_checks = sorted((q for q in measured_checks if q not in hadamard), key=order)
    label |= {q: f"X{i}" for i, q in enumerate(x_checks)}
    label |= {q: f"Z{i}" for i, q in enumerate(z_checks)}
    support = {q: set() for q in measured_checks}
    for control, target in cx_pairs:  # X checks control onto data; Z checks are targets
        if control in support:
            support[control].add(target)
        else:
            support[target].add(control)

    def check_rows(checks):
        return [{"label": label[q], "stim_qubit": q, "coords": coords[q],
                 "support": sorted((label[d] for d in support[q]), key=lambda s: int(s[1:]))}
                for q in checks]

    return {
        "distance": distance,
        "data": [{"label": label[q], "stim_qubit": q, "coords": coords[q]} for q in data],
        "x_checks": check_rows(x_checks),
        "z_checks": check_rows(z_checks),
        "logical_z": [label[q] for q in sorted(_observable_qubits(zc), key=order)],
        "logical_x": [label[q] for q in sorted(_observable_qubits(xc), key=order)],
    }


def _observable_qubits(circuit: stim.Circuit) -> list[int]:
    """Data qubits whose final readout bits form logical observable 0."""
    measured, qubits = [], []
    for inst in circuit.flattened():
        if inst.name in ("M", "MR", "MX"):
            measured += [t.value for t in inst.targets_copy()]
        elif inst.name == "OBSERVABLE_INCLUDE":
            qubits += [measured[t.value] for t in inst.targets_copy()]  # t.value is negative
    return qubits


def layout_text(distance: int = 3) -> str:
    """ASCII picture of the layout on Stim's coordinate grid."""
    info = layout(distance)
    cells = {tuple(q["coords"]): q["label"] for group in ("data", "x_checks", "z_checks")
             for q in info[group]}
    size = 2 * distance + 1
    lines = ["y\\x " + "".join(f"{x:>4}" for x in range(size))]
    for y in range(size):
        lines.append(f"{y:>3} " + "".join(f"{cells.get((x, y), '.'):>4}" for x in range(size)))
    return "\n".join(lines)


@lru_cache(maxsize=None)
def data_qubits(distance: int = 3) -> tuple[int, ...]:
    """Stim qubit index for D0, D1, ... ."""
    return tuple(q["stim_qubit"] for q in layout(distance)["data"])


def build_circuit(config: SurfaceConfig, faults: tuple[InjectedFault, ...] = ()) -> stim.Circuit:
    """Generated memory circuit; injected faults sit right after round k's storage channel.

    Faults are probability-one Pauli channels, not gates, so Stim's noiseless
    reference (used to form detection events) does not include them. The decoder
    never sees this circuit; it is built from ``config`` alone (see make_matcher).
    """
    if not faults:
        return generated_circuit(config)
    n_data = config.distance ** 2
    if any(f.round_index >= config.rounds or f.qubit >= n_data for f in faults):
        raise ValueError("injected fault lies outside the configured rounds or data qubits")
    data = data_qubits(config.distance)
    # A nonzero marker makes Stim emit the storage-point instruction even when p = 0.
    marked = generated_circuit(replace(config, p=config.p or 0.25)).flattened()
    circuit, round_index = stim.Circuit(), -1
    for inst in marked:
        if inst.name != "DEPOLARIZE1":
            circuit.append(inst)
            continue
        round_index += 1
        if config.p:
            circuit.append(inst)
        for fault in faults:
            if fault.round_index == round_index:
                circuit.append(f"{fault.pauli}_ERROR", [data[fault.qubit]], 1.0)
    assert round_index == config.rounds - 1
    return circuit


def decoder_prior(config: SurfaceConfig) -> float:
    return config.p if config.p > 0 else DEFAULT_DECODER_PRIOR


def make_matcher(config: SurfaceConfig) -> pymatching.Matching:
    """PyMatching graph from the configured noise model only (no injected faults, no answers)."""
    circuit = generated_circuit(replace(config, p=decoder_prior(config)))
    return pymatching.Matching.from_detector_error_model(
        circuit.detector_error_model(decompose_errors=True))


def sample_counts(circuit: stim.Circuit, shots: int, seed: int) -> Counter:
    """Counts of packed outcomes: bit i = detector i, bit num_detectors = observable flip."""
    sampler = circuit.compile_detector_sampler(seed=seed)
    dets, obs = sampler.sample(shots, separate_observables=True)
    bits = np.concatenate([dets, obs], axis=1).astype(np.uint8)
    packed = np.packbits(bits, axis=1, bitorder="little")
    return Counter(int.from_bytes(row.tobytes(), "little") for row in packed)


def unpack(outcomes, num_detectors: int) -> tuple[np.ndarray, np.ndarray]:
    """Packed outcome integers -> (detection events, observable flips) as uint8 arrays."""
    width = num_detectors + 1
    nbytes = (width + 7) // 8
    raw = np.frombuffer(b"".join(int(o).to_bytes(nbytes, "little") for o in outcomes),
                        dtype=np.uint8).reshape(-1, nbytes)
    bits = np.unpackbits(raw, axis=1, bitorder="little")[:, :width]
    return bits[:, :num_detectors], bits[:, num_detectors]


def logical_failures(counts: Mapping[int, int], num_detectors: int,
                     matcher: pymatching.Matching | None) -> int:
    """Wrong final logical values. With a matcher, the correction is a classical frame
    predicted from detection events alone; without one, the raw readout is scored."""
    outcomes = list(counts)
    if not outcomes:
        return 0
    dets, obs = unpack(outcomes, num_detectors)
    wrong = obs.astype(bool)
    if matcher is not None:
        wrong ^= matcher.decode_batch(dets)[:, 0].astype(bool)
    return sum(counts[o] for o, w in zip(outcomes, wrong) if w)


def circuit_resources(circuit: stim.Circuit, distance: int = 3) -> dict:
    """Operation counts per application (CX counts pairs); noise is listed but not a qubit/layer."""
    counts, qubits = Counter(), set()
    layers, layer_has_gate = 0, False
    for inst in circuit.flattened():
        name = inst.name
        if name == "TICK":
            layers += layer_has_gate
            layer_has_gate = False
            continue
        if name in _ANNOTATIONS:
            continue
        targets = [t.value for t in inst.targets_copy() if t.is_qubit_target]
        arity = 2 if stim.gate_data(name).is_two_qubit_gate else 1
        counts[name.lower()] += len(targets) // arity
        if name not in _NOISE:
            qubits.update(targets)
            layer_has_gate = True
    layers += layer_has_gate
    return {
        "qubit_count": len(qubits),
        "data_qubit_count": distance ** 2,
        "ancilla_qubit_count": distance ** 2 - 1,
        "circuit_depth": layers,
        "gate_counts": dict(sorted(counts.items())),
        "cx_count": counts["cx"],
        "detector_count": circuit.num_detectors,
    }


def failing_patterns_by_weight(config: SurfaceConfig, round_index: int = 0) -> list[int]:
    """a[w] = number of weight-w patterns of the basis-flipping Pauli (X for Z basis,
    Z for X basis), all injected in one round, that the decoder turns into a logical failure.

    Detection events are linear in the injected Pauli, so each pattern's events are the
    XOR of the single-qubit signatures. Used only for validation and prediction.
    """
    n = config.distance ** 2
    flip = "X" if config.basis == "Z" else "Z"
    noiseless = replace(config, p=0.0)
    signatures = []
    for q in range(n):
        counts = sample_counts(build_circuit(noiseless, (InjectedFault(round_index, q, flip),)), 1, 0)
        signatures.append(next(iter(counts)))
    patterns = list(product((0, 1), repeat=n))
    outcomes = [np.bitwise_xor.reduce([s for s, b in zip(signatures, bits) if b] or [0])
                for bits in patterns]
    num_detectors = generated_circuit(config).num_detectors
    dets, obs = unpack(outcomes, num_detectors)
    wrong = obs.astype(bool)
    if config.correction:
        wrong ^= make_matcher(config).decode_batch(dets)[:, 0].astype(bool)
    a = [0] * (n + 1)
    for bits, w in zip(patterns, wrong):
        a[sum(bits)] += int(w)
    return a


def predicted_logical_error_rate(config: SurfaceConfig) -> float:
    """Independent prediction from enumeration; assumes rounds decode independently,
    which holds here because ideal checks give the matching graph no time-like edges."""
    e = 2 * config.p / 3  # probability that a data qubit's error flips the measured basis
    n = config.distance ** 2
    product_term = 1.0
    for r in range(config.rounds):
        a = failing_patterns_by_weight(config, r)
        q = sum(a_w * e**w * (1 - e)**(n - w) for w, a_w in enumerate(a))
        product_term *= 1 - 2 * q
    return (1 - product_term) / 2


def run_experiment(config: SurfaceConfig) -> tuple[dict, dict[int, int]]:
    """Standalone interface for Teng: (summary record, packed outcome counts)."""
    circuit = build_circuit(config)
    counts = sample_counts(circuit, config.shots, config.seed)
    if sum(counts.values()) != config.shots:
        raise RuntimeError("Stim returned an unexpected shot count")
    matcher = make_matcher(config) if config.correction else None
    failures = logical_failures(counts, circuit.num_detectors, matcher)
    low, high = wilson_interval(failures, config.shots)
    detector_mask = (1 << circuit.num_detectors) - 1
    info = layout(config.distance)
    record = {
        "schema_version": 1, "protocol": PROTOCOL,
        "code": f"rotated_surface_d{config.distance}", **asdict(config),
        "logical_value": 0,
        "observable": f"{config.basis}_L",
        "logical_support": info["logical_z" if config.basis == "Z" else "logical_x"],
        "logical_failures": failures, "logical_error_rate": failures / config.shots,
        "ci95_low": low, "ci95_high": high, "ci_method": "wilson",
        "accepted_shots": config.shots,
        "nonzero_syndrome_shots": sum(n for o, n in counts.items() if o & detector_mask),
        "simulator": "stim", "simulator_version": stim.__version__,
        "simulation_method": "stim detector sampler (stabilizer)",
        "decoder": "pymatching" if config.correction else "none",
        "decoder_version": pymatching.__version__,
        "decoder_prior_p": decoder_prior(config) if config.correction else None,
        "config_id": config.config_id, "noise_model": NOISE_MODEL,
        **circuit_resources(circuit, config.distance),
    }
    return record, dict(counts)
