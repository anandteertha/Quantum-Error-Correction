"""Unencoded (physical) memory reference.

One qubit is prepared in |0> (basis Z) or |+> (basis X), gets the storage noise
once per round, and is measured in the same basis. A wrong outcome is a failure.
Expected rate, both bases: (1 - (1 - 4p/3)^r) / 2, see reference.physical_failure.

Runs in Stim (default, fast) or Qiskit Aer (same noise through
noise.qiskit_storage_error), so it also checks the noise convention in both
simulators.

Plug-in interface used by the runner:  run_setting(setting) -> dict
"""

from __future__ import annotations

import time

from .noise import QISKIT_NOISE_OP_NAMES, append_stim_storage_noise, check_p, qiskit_storage_error

ANNOTATIONS = {"TICK", "DETECTOR", "OBSERVABLE_INCLUDE", "QUBIT_COORDS", "SHIFT_COORDS", "MPAD"}


def build_stim_circuit(basis: str, rounds: int, p: float):
    import stim

    c = stim.Circuit()
    c.append("R" if basis == "Z" else "RX", [0])
    for _ in range(int(rounds)):
        append_stim_storage_noise(c, [0], p)
        c.append("TICK")  # one storage step per round (also stops Stim merging the steps)
    c.append("M" if basis == "Z" else "MX", [0])
    return c


def stim_gate_counts(circuit) -> dict:
    """Noiseless operations by name (noise channels and annotations left out)."""
    import stim

    counts = {}
    for inst in circuit.flattened():
        name = inst.name
        if name in ANNOTATIONS:
            continue
        gd = stim.gate_data(name)
        if gd.is_noisy_gate and not gd.produces_measurements:
            continue
        n = len(inst.targets_copy())
        if gd.is_two_qubit_gate:
            n //= 2
        counts[name] = counts.get(name, 0) + n
    return counts


def run_stim(basis: str, rounds: int, p: float, shots: int, seed: int):
    circuit = build_stim_circuit(basis, rounds, p)
    samples = circuit.compile_sampler(seed=int(seed)).sample(int(shots))
    return int(samples[:, 0].sum()), circuit  # expected outcome is 0 in both bases


def build_qiskit_circuit(basis: str, rounds: int, p: float):
    from qiskit import QuantumCircuit

    qc = QuantumCircuit(1, 1)
    qc.reset(0)
    if basis == "X":
        qc.h(0)
    if check_p(p) > 0:
        err = qiskit_storage_error(p)
        for _ in range(int(rounds)):
            qc.append(err, [0])
    if basis == "X":
        qc.h(0)
    qc.measure(0, 0)
    return qc


def qiskit_gate_counts(qc) -> dict:
    return {k: int(v) for k, v in qc.count_ops().items() if k not in QISKIT_NOISE_OP_NAMES}


def run_qiskit(basis: str, rounds: int, p: float, shots: int, seed: int):
    from qiskit_aer import AerSimulator

    qc = build_qiskit_circuit(basis, rounds, p)
    sim = AerSimulator(method="stabilizer")
    counts = sim.run(qc, shots=int(shots), seed_simulator=int(seed)).result().get_counts()
    return int(counts.get("1", 0)), qc


def run_setting(setting: dict) -> dict:
    """Runner plug-in. setting has basis, rounds, p, correction, shots, seed, options."""
    if setting.get("correction"):
        raise ValueError("the physical memory has no correction; use correction: [false] for it")
    basis, rounds, p = setting["basis"], int(setting["rounds"]), check_p(setting["p"])
    shots, seed = int(setting["shots"]), int(setting["seed"])
    simulator = setting.get("options", {}).get("simulator", "stim")
    t0 = time.perf_counter()
    if simulator == "stim":
        import stim

        failures, circuit = run_stim(basis, rounds, p, shots, seed)
        info = {"simulator": "stim", "simulator_version": stim.__version__,
                "gate_counts": stim_gate_counts(circuit)}
    elif simulator in ("qiskit", "qiskit-aer"):
        import qiskit_aer

        failures, qc = run_qiskit(basis, rounds, p, shots, seed)
        info = {"simulator": "qiskit-aer", "simulator_version": qiskit_aer.__version__,
                "gate_counts": qiskit_gate_counts(qc)}
    else:
        raise ValueError(f"unknown simulator {simulator!r} (use stim or qiskit-aer)")
    return {
        "logical_failures": failures,
        **info,
        "num_data_qubits": 1,
        "num_check_qubits": 0,
        "decoder": "none",
        "readout_weight": 1,
        "wall_time_s": round(time.perf_counter() - t0, 4),
    }
