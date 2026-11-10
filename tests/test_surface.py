"""Test the rotated surface-code memory: layout, noise model, check results, decoding, statistics."""

from dataclasses import replace
from itertools import product
import math

import pytest
import stim

from quantum_memory.surface import (
    InjectedFault, SurfaceConfig, build_circuit, circuit_resources, failing_patterns_by_weight,
    generated_circuit, layout, logical_failures, make_matcher, predicted_logical_error_rate,
    run_experiment, sample_counts, unpack, wilson_interval,
)

LAYOUT = layout(3)
CHECKS = {c["label"]: c for c in LAYOUT["x_checks"] + LAYOUT["z_checks"]}
LOGICAL = {"Z": LAYOUT["logical_z"], "X": LAYOUT["logical_x"]}


def run_faults(config, faults, shots=16):
    """Sample a circuit with injected faults and decode it exactly as production does."""
    circuit = build_circuit(config, faults)
    counts = sample_counts(circuit, shots, seed=1234)
    matcher = make_matcher(config) if config.correction else None
    return circuit, counts, logical_failures(counts, circuit.num_detectors, matcher)


def fired_detectors(circuit, counts):
    """Coordinates (x, y, t) of fired detectors; the injected-fault circuits are deterministic."""
    assert len(counts) == 1
    dets, _ = unpack(list(counts), circuit.num_detectors)
    coords = circuit.get_detector_coordinates()
    return {tuple(int(v) for v in coords[d]) for d, fired in enumerate(dets[0]) if fired}


def expected_detectors(basis, round_index, qubit, pauli):
    """Independent prediction from the layout: which checks anticommute with the fault and
    which of them have detectors. Round 0 only has detectors for the prepared basis's checks;
    later rounds compare every check with the previous round."""
    data = f"D{qubit}"
    flips = set()
    if pauli in ("X", "Y"):
        flips |= {c for c in CHECKS if c.startswith("Z") and data in CHECKS[c]["support"]}
    if pauli in ("Z", "Y"):
        flips |= {c for c in CHECKS if c.startswith("X") and data in CHECKS[c]["support"]}
    if round_index == 0:
        flips = {c for c in flips if c.startswith(basis)}
    return {(*CHECKS[c]["coords"], round_index) for c in flips}


def flips_logical(basis, qubit, pauli):
    """Does the fault anticommute with the logical operator that is read out?"""
    anticommuting = ("X", "Y") if basis == "Z" else ("Z", "Y")
    return pauli in anticommuting and f"D{qubit}" in LOGICAL[basis]


def test_layout_reference_table():
    # Literal table fixes the labelling convention independently of the code that reads Stim.
    assert [d["coords"] for d in LAYOUT["data"]] == [(x, y) for y in (1, 3, 5) for x in (1, 3, 5)]
    assert {c: CHECKS[c]["support"] for c in CHECKS} == {
        "X0": ["D0", "D1"], "X1": ["D1", "D2", "D4", "D5"],
        "X2": ["D3", "D4", "D6", "D7"], "X3": ["D7", "D8"],
        "Z0": ["D0", "D1", "D3", "D4"], "Z1": ["D2", "D5"],
        "Z2": ["D3", "D6"], "Z3": ["D4", "D5", "D7", "D8"],
    }
    assert LOGICAL == {"Z": ["D0", "D1", "D2"], "X": ["D0", "D3", "D6"]}
    assert len(LAYOUT["data"]) == 9 and len(CHECKS) == 8


def test_stabilizer_and_logical_algebra():
    x_sets = [set(c["support"]) for c in LAYOUT["x_checks"]]
    z_sets = [set(c["support"]) for c in LAYOUT["z_checks"]]
    zl, xl = set(LOGICAL["Z"]), set(LOGICAL["X"])
    # CSS operators commute iff their supports overlap on an even number of qubits.
    assert all(len(a & b) % 2 == 0 for a in x_sets for b in z_sets)
    assert all(len(zl & x) % 2 == 0 for x in x_sets)
    assert all(len(xl & z) % 2 == 0 for z in z_sets)
    assert len(zl & xl) % 2 == 1
    assert len(zl) == len(xl) == 3  # distance three


@pytest.mark.parametrize("basis,rounds", list(product("ZX", (1, 3, 5))))
def test_only_noise_is_one_storage_channel_per_data_qubit_per_round(basis, rounds):
    config = SurfaceConfig(basis=basis, rounds=rounds, p=0.03)
    data = {d["stim_qubit"] for d in LAYOUT["data"]}
    # Stim calls measurements "noisy gates" because they can take a flip probability.
    noisy = [inst for inst in generated_circuit(config).flattened()
             if stim.gate_data(inst.name).is_noisy_gate]
    noise = [inst for inst in noisy if any(inst.gate_args_copy())]
    assert len(noise) == rounds
    for inst in noise:
        assert inst.name == "DEPOLARIZE1" and inst.gate_args_copy() == [0.03]
        assert {t.value for t in inst.targets_copy()} == data
    measurements = [inst for inst in noisy if inst.name != "DEPOLARIZE1"]
    assert {inst.name for inst in measurements} == {"MR", "M" if basis == "Z" else "MX"}
    assert all(inst.gate_args_copy() == [] for inst in measurements)  # ideal readout


@pytest.mark.parametrize("basis", "ZX")
def test_stim_depolarize1_is_the_agreed_pauli_channel(basis):
    # DEPOLARIZE1(p) must equal I = 1-p, X = Y = Z = p/3, written as an explicit channel.
    p = 0.03
    circuit = generated_circuit(SurfaceConfig(basis=basis, rounds=3, p=p)).flattened()
    explicit = stim.Circuit()
    for inst in circuit:
        if inst.name == "DEPOLARIZE1":
            explicit.append("PAULI_CHANNEL_1", inst.targets_copy(), [p / 3] * 3)
        else:
            explicit.append(inst)
    assert circuit.detector_error_model().approx_equals(explicit.detector_error_model(), atol=1e-12)


@pytest.mark.parametrize("basis,rounds,correction", list(product("ZX", (1, 3, 5), (True, False))))
def test_noiseless_memories(basis, rounds, correction):
    record, counts = run_experiment(SurfaceConfig(basis=basis, rounds=rounds, p=0,
                                                  correction=correction, shots=64))
    assert record["logical_failures"] == 0
    assert counts == {0: 64}  # no detection events, no observable flips
    assert record["accepted_shots"] == record["shots"] == 64
    assert record["qubit_count"] == 17
    assert record["data_qubit_count"] == 9 and record["ancilla_qubit_count"] == 8
    assert record["cx_count"] == 24 * rounds
    assert "depolarize1" not in record["gate_counts"]


SINGLE_FAULTS = list(product("ZX", range(9), "XYZ"))


@pytest.mark.parametrize("basis,qubit,pauli", SINGLE_FAULTS)
@pytest.mark.parametrize("correction", [True, False])
def test_all_27_single_data_errors_in_both_bases(basis, qubit, pauli, correction):
    config = SurfaceConfig(basis=basis, rounds=1, p=0, correction=correction)
    circuit, counts, failures = run_faults(config, (InjectedFault(0, qubit, pauli),))
    # Check results match the layout: right checks, right round.
    assert fired_detectors(circuit, counts) == expected_detectors(basis, 0, qubit, pauli)
    # Logical recovery, not just a consistent syndrome. Without correction, every fault
    # on the readout logical's support flips it, so removing the decoder fails this test.
    expected = 16 if (flips_logical(basis, qubit, pauli) and not correction) else 0
    assert failures == expected


@pytest.mark.parametrize("basis,round_index,pauli", list(product("ZX", range(5), "XYZ")))
def test_single_faults_at_every_round_boundary(basis, round_index, pauli):
    config = SurfaceConfig(basis=basis, rounds=5, p=0)
    for qubit in range(9):
        circuit, counts, failures = run_faults(config, (InjectedFault(round_index, qubit, pauli),))
        assert fired_detectors(circuit, counts) == expected_detectors(basis, round_index, qubit, pauli)
        assert failures == 0


@pytest.mark.parametrize("basis,pauli", [("Z", "X"), ("Z", "Y"), ("X", "Z"), ("X", "Y")])
def test_one_fault_in_every_round_is_corrected(basis, pauli):
    # Five faults on five different data qubits (more than d), one per round.
    faults = tuple(InjectedFault(r, (2 * r) % 9, pauli) for r in range(5))
    _, _, failures = run_faults(SurfaceConfig(basis=basis, rounds=5, p=0), faults)
    assert failures == 0


@pytest.mark.parametrize("basis,pauli,qubits", [("Z", "X", (3, 6)), ("X", "Z", (1, 2))])
def test_two_faults_are_miscorrected_into_a_logical_error(basis, pauli, qubits):
    # The pair has the same check results as one fault on D0, so matching applies D0
    # and completes a weight-three logical operator. Raw readout is still right.
    faults = tuple(InjectedFault(0, q, pauli) for q in qubits)
    _, _, on = run_faults(SurfaceConfig(basis=basis, rounds=1, p=0, correction=True), faults)
    _, _, off = run_faults(SurfaceConfig(basis=basis, rounds=1, p=0, correction=False), faults)
    assert (on, off) == (16, 0)


@pytest.mark.parametrize("basis,correction", list(product("ZX", (True, False))))
def test_logical_operator_has_no_check_results_but_fails(basis, correction):
    # Zero syndrome is not evidence of recovery: the opposite logical flips the readout.
    pauli = "X" if basis == "Z" else "Z"
    support = LOGICAL["X" if basis == "Z" else "Z"]
    faults = tuple(InjectedFault(0, int(d[1:]), pauli) for d in support)
    circuit, counts, failures = run_faults(
        SurfaceConfig(basis=basis, rounds=1, p=0, correction=correction), faults)
    assert fired_detectors(circuit, counts) == set()
    assert failures == 16


@pytest.mark.parametrize("basis,correction", list(product("ZX", (True, False))))
def test_noise_against_independent_prediction(basis, correction):
    config = SurfaceConfig(basis=basis, rounds=3, p=0.06, correction=correction, shots=20_000)
    record, counts = run_experiment(config)
    expected = predicted_logical_error_rate(config)
    if not correction:
        e = 2 * config.p / 3  # raw readout fails on an odd number of flips on 3 support qubits
        assert expected == pytest.approx((1 - (1 - 2 * e) ** (3 * config.rounds)) / 2)
    standard_error = math.sqrt(expected * (1 - expected) / config.shots)
    assert abs(record["logical_error_rate"] - expected) < 6 * standard_error
    assert sum(counts.values()) == config.shots
    assert record["gate_counts"]["depolarize1"] == 9 * config.rounds


def test_decoder_corrects_every_single_fault_and_fails_some_pairs():
    config = SurfaceConfig(basis="Z", rounds=1, p=0.01)
    a = failing_patterns_by_weight(config)
    assert a[:2] == [0, 0]  # distance three: every weight-0/1 pattern is recovered
    assert 0 < a[2] < 36  # some, not all, weight-2 patterns fail
    assert failing_patterns_by_weight(replace(config, basis="X")) == a


def test_resources():
    record = circuit_resources(generated_circuit(SurfaceConfig(rounds=5, p=0.01)))
    assert record["gate_counts"] == {"cx": 120, "depolarize1": 45, "h": 40, "m": 9, "mr": 40, "r": 17}
    assert record["detector_count"] == 4 + 8 * 4 + 4


def test_fixed_seed_reproduces_counts_and_config_id():
    config = SurfaceConfig(p=0.05, rounds=3, shots=512)
    assert run_experiment(config) == run_experiment(config)
    assert config.config_id != replace(config, seed=config.seed + 1).config_id
    assert config.config_id != replace(config, correction=False).config_id


def test_zero_failure_confidence_bound():
    low, high = wilson_interval(0, 10000)
    assert low == 0.0
    assert high == pytest.approx(0.00038399837, rel=1e-6)
    assert wilson_interval(0, 200)[0] == 0.0  # exact, even where float residue would appear
    assert wilson_interval(200, 200)[1] == 1.0
    assert wilson_interval(5000, 10000) == pytest.approx((0.49020206, 0.50979794))


@pytest.mark.parametrize("kwargs", [
    {"basis": "Y"}, {"rounds": 0}, {"rounds": True}, {"p": -0.01}, {"p": 0.8},
    {"p": float("nan")}, {"shots": 0}, {"seed": -1}, {"distance": 4}, {"correction": "off"},
])
def test_invalid_configurations_fail_early(kwargs):
    with pytest.raises(ValueError):
        SurfaceConfig(**kwargs)


@pytest.mark.parametrize("fault", [InjectedFault(1, 0, "X"), InjectedFault(0, 9, "X")])
def test_out_of_range_fault(fault):
    with pytest.raises(ValueError):
        build_circuit(SurfaceConfig(rounds=1), (fault,))
