"""Test logical information, syndrome extraction, and statistical noise behavior."""

from dataclasses import replace
from itertools import product
import math

import pytest
from qiskit import QuantumCircuit
from qiskit.quantum_info import Pauli, Statevector

from quantum_memory.steane import (
    CHECK_SUPPORTS, LOGICAL_X, LOGICAL_Z, STABILIZERS, SYNDROME_TO_QUBIT,
    InjectedFault, SteaneConfig, build_memory, decode_syndrome, logical_failures,
    make_simulator, prepare_logical, run_experiment, wilson_interval,
)


def run_counts(circuit, shots=16):
    result = make_simulator().run(circuit, shots=shots, seed_simulator=1234).result()
    assert result.success
    return result.get_counts().int_outcomes()


def test_stabilizer_algebra_and_lookup_table():
    generators = [Pauli(p) for p in STABILIZERS]
    assert all(a.commutes(b) for a in generators for b in generators)
    # Six independent generators give a two-dimensional code space.
    group = {"IIIIIII"}
    for generator in generators:
        group |= {Pauli(p).compose(generator).to_label() for p in list(group)}
    assert len(group) == 64
    assert Pauli(LOGICAL_X).anticommutes(Pauli(LOGICAL_Z))
    assert all(Pauli(logical).commutes(g) for logical in (LOGICAL_X, LOGICAL_Z)
               for g in generators)
    # Literal reference table fixes the bit/qubit convention independently.
    assert SYNDROME_TO_QUBIT == {7: 0, 3: 1, 5: 2, 1: 3, 6: 4, 2: 5, 4: 6}
    assert decode_syndrome(0) is None


@pytest.mark.parametrize("basis,value", list(product(("Z", "X"), (0, 1))))
def test_encoded_states_with_independent_statevector(basis, value):
    circuit = QuantumCircuit(7)
    prepare_logical(circuit, basis, value)
    state = Statevector.from_instruction(circuit)
    for stabilizer in STABILIZERS:
        assert state.expectation_value(Pauli(stabilizer)).real == pytest.approx(1)
    logical = LOGICAL_Z if basis == "Z" else LOGICAL_X
    assert state.expectation_value(Pauli(logical)).real == pytest.approx((-1)**value)


@pytest.mark.parametrize("basis,rounds,correction,value",
                         list(product(("Z", "X"), (1, 3, 5), (True, False), (0, 1))))
def test_noiseless_memories(basis, rounds, correction, value):
    config = SteaneConfig(basis=basis, rounds=rounds, correction=correction,
                          p=0, shots=16, logical_value=value)
    record, counts = run_experiment(config)
    assert record["logical_failures"] == 0
    assert record["accepted_shots"] == record["shots"] == sum(counts.values()) == 16
    assert all((outcome & ((1 << (6 * rounds)) - 1)) == 0 for outcome in counts)
    assert record["cx_count"] == 9 + 24 * rounds
    assert record["qubit_count"] == 8


SINGLE_FAULTS = list(product(("Z", "X"), range(7), ("X", "Y", "Z")))


@pytest.mark.parametrize("basis,qubit,pauli", SINGLE_FAULTS)
@pytest.mark.parametrize("correction", [True, False])
def test_all_21_single_pauli_errors_in_both_bases(basis, qubit, pauli, correction):
    config = SteaneConfig(basis=basis, p=0, correction=correction, shots=16)
    counts = run_counts(build_memory(config, (InjectedFault(0, qubit, pauli),)))
    # Every X/Y flips Z logical parity; every Z/Y flips X logical parity.
    flips = pauli in ("X", "Y") if basis == "Z" else pauli in ("Z", "Y")
    assert logical_failures(counts, 1) == (16 if flips and not correction else 0)
    expected_syndrome = sum((qubit in support) << i for i, support in enumerate(CHECK_SUPPORTS))
    for outcome in counts:
        assert outcome & 7 == (expected_syndrome if pauli in ("X", "Y") else 0)
        assert (outcome >> 3) & 7 == (expected_syndrome if pauli in ("Z", "Y") else 0)


@pytest.mark.parametrize("basis,qubit,pauli", SINGLE_FAULTS)
def test_recovered_state_has_all_checks_and_logical_eigenvalue(basis, qubit, pauli):
    config = SteaneConfig(basis=basis, p=0)
    circuit = build_memory(config, (InjectedFault(0, qubit, pauli),), measure_logical=False)
    observables = (*STABILIZERS, LOGICAL_Z if basis == "Z" else LOGICAL_X)
    for i, observable in enumerate(observables):
        circuit.save_expectation_value(Pauli(observable), list(range(7)), label=f"obs{i}")
    result = make_simulator().run(circuit, shots=8, seed_simulator=1234).result()
    assert result.success
    for i in range(7):
        assert result.data()[f"obs{i}"] == pytest.approx(1)


@pytest.mark.parametrize("basis,round_index,pauli", list(product(("Z", "X"), range(5), ("X", "Y", "Z"))))
def test_faults_at_each_storage_boundary_and_repeated_correction(basis, round_index, pauli):
    config = SteaneConfig(basis=basis, rounds=5, p=0)
    # One fault per round is correctable, even at different data positions.
    faults = tuple(InjectedFault(r, (r + round_index) % 7, pauli) for r in range(5))
    counts = run_counts(build_memory(config, faults))
    assert logical_failures(counts, 5) == 0


@pytest.mark.parametrize("basis,pauli", [("Z", "X"), ("X", "Z")])
def test_zero_syndrome_does_not_imply_logical_recovery(basis, pauli):
    # Two faults at 0 and 1 cause correction at 6: a weight-three logical error.
    config = SteaneConfig(basis=basis, rounds=2, p=0)
    faults = (InjectedFault(0, 0, pauli), InjectedFault(0, 1, pauli))
    counts = run_counts(build_memory(config, faults))
    assert logical_failures(counts, 2) == 16
    assert all(((outcome >> 6) & 63) == 0 for outcome in counts)


@pytest.mark.parametrize("basis,correction", list(product(("Z", "X"), (True, False))))
def test_noise_channel_against_independent_classical_hamming_prediction(basis, correction):
    config = SteaneConfig(basis=basis, rounds=3, p=0.12, correction=correction, shots=8192)
    record, counts = run_experiment(config)
    e = 2 * config.p / 3  # probability of a component that anticommutes with readout
    if correction:
        # Exhaustive binary Hamming enumerator by error weight. It is independent
        # of Aer and includes miscorrection of multiple data errors.
        multiplicities = (0, 0, 21, 7, 28, 0, 7, 1)
        q = sum(a * e**w * (1 - e)**(7 - w) for w, a in enumerate(multiplicities))
        expected = (1 - (1 - 2 * q)**config.rounds) / 2
    else:
        expected = (1 - (1 - 2 * e)**(7 * config.rounds)) / 2
    standard_error = math.sqrt(expected * (1 - expected) / config.shots)
    assert abs(record["logical_error_rate"] - expected) < 6 * standard_error
    assert sum(counts.values()) == config.shots
    assert record["gate_counts"]["quantum_channel"] == 7 * config.rounds


def test_fixed_seed_reproduces_raw_counts_and_config_id():
    config = SteaneConfig(p=0.1, rounds=3, shots=256)
    record1, counts1 = run_experiment(config)
    record2, counts2 = run_experiment(config)
    assert record1 == record2
    assert counts1 == counts2
    assert config.config_id != replace(config, seed=config.seed + 1).config_id
    assert config.config_id != replace(config, correction=False).config_id


def test_zero_failure_confidence_bound_and_extreme_cases():
    low, high = wilson_interval(0, 10000)
    assert low == pytest.approx(0, abs=1e-15)
    assert high == pytest.approx(0.00038399837, rel=1e-6)
    assert wilson_interval(10000, 10000) == pytest.approx((1 - high, 1))
    assert wilson_interval(5000, 10000) == pytest.approx((0.49020206, 0.50979794))


@pytest.mark.parametrize("kwargs", [
    {"basis": "Y"}, {"rounds": 0}, {"rounds": True}, {"rounds": 1.5},
    {"p": -0.01}, {"p": 1.01}, {"p": float("nan")}, {"p": True},
    {"shots": 0}, {"seed": -1}, {"seed": 2**32}, {"logical_value": 2},
    {"correction": "off"},
])
def test_invalid_configurations_fail_early(kwargs):
    with pytest.raises(ValueError):
        SteaneConfig(**kwargs)


@pytest.mark.parametrize("syndrome", [-1, 8, 1.5, True])
def test_invalid_syndromes(syndrome):
    with pytest.raises(ValueError):
        decode_syndrome(syndrome)


def test_out_of_range_fault():
    with pytest.raises(ValueError):
        build_memory(SteaneConfig(), (InjectedFault(1, 0, "X"),))
