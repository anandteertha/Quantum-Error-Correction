import pytest

pytest.importorskip("stim")

from qmem.baseline import build_qiskit_circuit, build_stim_circuit, run_qiskit, run_setting, run_stim
from qmem.noise import pauli_probabilities, qiskit_storage_error
from qmem.reference import physical_failure
from qmem.stats import binomial_pvalue

SIMULATORS = {"stim": run_stim, "qiskit-aer": run_qiskit}


@pytest.mark.parametrize("sim", SIMULATORS)
@pytest.mark.parametrize("basis", ["Z", "X"])
def test_noiseless_never_fails(sim, basis):
    failures, _ = SIMULATORS[sim](basis, 5, 0.0, 5000, seed=3)
    assert failures == 0


@pytest.mark.parametrize("sim", SIMULATORS)
@pytest.mark.parametrize("basis", ["Z", "X"])
@pytest.mark.parametrize("rounds,p", [(1, 0.03), (5, 0.03), (3, 0.3)])
def test_matches_pauli_noise_theory(sim, basis, rounds, p):
    shots = 100_000 if sim == "stim" else 40_000
    failures, _ = SIMULATORS[sim](basis, rounds, p, shots, seed=11)
    assert binomial_pvalue(failures, shots, physical_failure(p, rounds)) > 1e-4


@pytest.mark.parametrize("sim", SIMULATORS)
def test_fully_depolarizing_gives_half(sim):
    failures, _ = SIMULATORS[sim]("X", 3, 0.75, 20000, seed=5)
    assert abs(failures / 20000 - 0.5) < 0.02


def test_which_paulis_flip_which_basis():
    # Z readout is flipped by X and Y, X readout by Z and Y.
    import stim

    for basis, flips in (("Z", {"X", "Y"}), ("X", {"Z", "Y"})):
        for pauli in "XYZ":
            c = stim.Circuit()
            c.append("R" if basis == "Z" else "RX", [0])
            c.append(f"{pauli}_ERROR", [0], 1.0)
            c.append("M" if basis == "Z" else "MX", [0])
            outcome = int(c.compile_sampler(seed=1).sample(1)[0, 0])
            assert outcome == (pauli in flips)


def test_qiskit_noise_is_p_over_3_not_aer_depolarizing():
    from qiskit_aer.noise import depolarizing_error

    p = 0.03
    ours = dict(zip([str(c.data[0].operation.name) for c in qiskit_storage_error(p).circuits],
                    qiskit_storage_error(p).probabilities))
    assert ours["x"] == pytest.approx(p / 3) and ours["y"] == pytest.approx(p / 3) and ours["z"] == pytest.approx(p / 3)
    aer = depolarizing_error(p, 1).probabilities
    assert sorted(aer)[0] == pytest.approx(p / 4)  # the trap: Aer's own depolarizing_error(p) is p/4 each
    assert pauli_probabilities(p)["I"] == pytest.approx(0.97)


def test_stim_and_qiskit_agree():
    shots = 60_000
    a, _ = run_stim("Z", 3, 0.03, shots, seed=21)
    b, _ = run_qiskit("Z", 3, 0.03, shots, seed=21)
    from qmem.stats import two_sample_pvalue

    assert two_sample_pvalue(a, shots, b, shots) > 1e-3


def test_run_setting_record_fields():
    out = run_setting({"basis": "X", "rounds": 3, "p": 0.01, "correction": False, "shots": 1000, "seed": 1})
    assert out["simulator"] == "stim" and out["num_data_qubits"] == 1 and out["num_check_qubits"] == 0
    assert out["gate_counts"] == {"RX": 1, "MX": 1}
    out = run_setting({"basis": "X", "rounds": 3, "p": 0.01, "correction": False, "shots": 1000, "seed": 1,
                       "options": {"simulator": "qiskit-aer"}})
    assert out["simulator"] == "qiskit-aer"
    assert out["gate_counts"] == {"reset": 1, "h": 2, "measure": 1}
    with pytest.raises(ValueError):
        run_setting({"basis": "Z", "rounds": 1, "p": 0.01, "correction": True, "shots": 10, "seed": 1})


def test_seed_reproducible():
    assert run_stim("Z", 5, 0.03, 20000, seed=9)[0] == run_stim("Z", 5, 0.03, 20000, seed=9)[0]
    assert run_qiskit("Z", 5, 0.03, 5000, seed=9)[0] == run_qiskit("Z", 5, 0.03, 5000, seed=9)[0]


def test_circuits_have_one_noise_step_per_round():
    assert str(build_stim_circuit("Z", 4, 0.01)).count("DEPOLARIZE1") == 4
    qc = build_qiskit_circuit("Z", 4, 0.01)
    assert dict(qc.count_ops()).get("quantum_channel") == 4
