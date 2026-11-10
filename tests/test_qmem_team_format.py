"""Physical sweep in the team format, reading the Steane and surface records, and the compare command."""

import copy
import importlib.util
import json

import pytest

pytest.importorskip("stim")

from qmem.analysis import analyze
from qmem.cli import main
from qmem.reference import physical_failure, steane_failure, uncorrected_failure
from qmem.run_physical import main as run_physical_main
from qmem.schema import validate_record
from qmem.synthetic import synthetic_rate
from qmem.team_format import from_team_record, grid_from_sweeps, load_results, load_sweep, sweep_settings

HAVE_MPL = importlib.util.find_spec("matplotlib") is not None

# First records of data/steane/results.jsonl and data/surface/results.jsonl, as committed.
STEANE = {"accepted_shots": 10000, "ancilla_qubit_count": 1, "basis": "Z", "ci95_high": 0.00038399837067659573,
          "ci95_low": 0, "ci_method": "wilson", "circuit_depth": 54, "code": "steane_7_1_3",
          "conditional_gate_counts_static": {"x": 7, "z": 7}, "config_id": "df047d1a84aa79db", "correction": True,
          "cx_count": 33, "data_qubit_count": 7,
          "gate_counts": {"cx": 33, "h": 9, "measure": 13, "quantum_channel": 7, "reset": 6},
          "logical_error_rate": 0, "logical_failures": 0, "logical_value": 0, "mean_executed_correction_gates": 0.0091,
          "noise_model": "independent_data_pauli_I=1-p_X=Y=Z=p/3", "p": 0.001, "protocol": "steane-ideal-check-v1",
          "qiskit_version": "2.6.2", "qubit_count": 8, "raw_counts_file": "raw/df047d1a84aa79db.json", "rounds": 1,
          "schema_version": 1, "seed": 569, "shots": 10000, "simulation_method": "stabilizer",
          "simulator": "qiskit-aer", "simulator_version": "0.18.2"}
SURFACE = {"accepted_shots": 10000, "ancilla_qubit_count": 8, "basis": "Z", "ci95_high": 0.00038399837067659573,
           "ci95_low": 0, "ci_method": "wilson", "circuit_depth": 8, "code": "rotated_surface_d3",
           "config_id": "4e7cb70cd6eaaa73", "correction": True, "cx_count": 24, "data_qubit_count": 9,
           "decoder": "pymatching", "decoder_prior_p": 0.001, "decoder_version": "2.4.0", "detector_count": 8,
           "distance": 3, "gate_counts": {"cx": 24, "depolarize1": 9, "h": 8, "m": 9, "mr": 8, "r": 17},
           "logical_error_rate": 0, "logical_failures": 0, "logical_support": ["D0", "D1", "D2"], "logical_value": 0,
           "noise_model": "independent_data_pauli_I=1-p_X=Y=Z=p/3", "nonzero_syndrome_shots": 59, "observable": "Z_L",
           "p": 0.001, "protocol": "surface-ideal-check-v1", "qubit_count": 17,
           "raw_counts_file": "raw/4e7cb70cd6eaaa73.json", "rounds": 1, "schema_version": 1, "seed": 569,
           "shots": 10000, "simulation_method": "stim detector sampler (stabilizer)", "simulator": "stim",
           "simulator_version": "1.16.0"}

SWEEP = {"bases": ["Z", "X"], "rounds": [1, 3], "p_values": [0.003, 0.03], "correction_modes": [True, False],
         "shots": 4000, "seed": 569}


def test_team_records_convert_without_changes():
    for rec, code, weight, decoder in ((STEANE, "steane", 7, "lookup"), (SURFACE, "surface_d3", 3, "pymatching")):
        before = copy.deepcopy(rec)
        out, problems = from_team_record(rec)
        assert rec == before  # input untouched
        assert problems == []
        assert validate_record(out) == ([], [])
        assert out["code"] == code and out["readout_weight"] == weight and out["decoder"] == decoder
        assert "quantum_channel" not in out["gate_counts"] and "depolarize1" not in out["gate_counts"]
        assert out["num_data_qubits"] == rec["data_qubit_count"]


def test_problems_are_reported():
    bad = dict(STEANE, accepted_shots=9999)
    assert any("accepted_shots" in m for m in from_team_record(bad)[1])
    bad = dict(SURFACE, noise_model="depolarizing_error(p)")
    assert any("noise_model" in m for m in from_team_record(bad)[1])
    off = dict(STEANE, correction=False)
    assert from_team_record(off)[0]["decoder"] == "none"


def test_seeds_follow_the_team_rule(tmp_path):
    path = tmp_path / "s.json"
    path.write_text(json.dumps(SWEEP))
    settings = sweep_settings(load_sweep(path))
    assert [s["seed"] for s in settings] == list(range(569, 569 + 16))
    assert (settings[0]["basis"], settings[0]["correction"], settings[1]["correction"]) == ("Z", True, False)


def _write_team_folder(folder, template, code, seed0=569):
    """Fake Steane / surface folder in the team format, sampled from the exact expectations."""
    import numpy as np

    folder.mkdir(parents=True)
    lines = []
    for s in sweep_settings(dict(SWEEP, seed=seed0)):
        if code == "steane":
            rate = steane_failure(s["p"], s["rounds"]) if s["correction"] else uncorrected_failure(s["p"], s["rounds"], 7)
        else:
            rate = synthetic_rate("surface_d3", s["rounds"], s["p"], s["correction"])
        k = int(np.random.default_rng(s["seed"]).binomial(s["shots"], rate))
        rec = dict(template, basis=s["basis"], rounds=s["rounds"], p=s["p"], correction=s["correction"],
                   shots=s["shots"], accepted_shots=s["shots"], logical_failures=k, seed=s["seed"],
                   config_id=f"{code}{s['seed']}")
        if code == "surface_d3":
            rec["decoder"] = "pymatching" if s["correction"] else "none"
            rec["logical_support"] = ["D0", "D1", "D2"] if s["basis"] == "Z" else ["D0", "D3", "D6"]
        lines.append(json.dumps(rec, sort_keys=True))
    (folder / "results.jsonl").write_text("\n".join(lines) + "\n")


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "configs").mkdir()
    for name in ("steane_sweep.json", "surface_sweep.json"):
        (tmp_path / "configs" / name).write_text(json.dumps(SWEEP))
    (tmp_path / "configs" / "physical_sweep.json").write_text(json.dumps(dict(SWEEP, correction_modes=[False])))
    _write_team_folder(tmp_path / "data" / "steane", STEANE, "steane")
    _write_team_folder(tmp_path / "data" / "surface", SURFACE, "surface_d3")
    return tmp_path


def test_physical_sweep_writes_team_records(repo):
    run_physical_main(["--config", "configs/physical_sweep.json", "--output", "data/physical"])
    out = repo / "data" / "physical"
    for f in ("results.jsonl", "results.csv", "summary.md", "sweep_config.json"):
        assert (out / f).exists(), f
    recs = [json.loads(line) for line in (out / "results.jsonl").read_text().splitlines()]
    assert len(recs) == 8
    assert [r["seed"] for r in recs] == list(range(569, 577))
    common = set(STEANE) & set(SURFACE)  # every field both teammates' records have
    missing = common - set(recs[0]) - {"conditional_gate_counts_static", "raw_counts_file"}
    assert not missing, missing
    for r in recs:
        assert r["accepted_shots"] == r["shots"] and r["ci_method"] == "wilson"
        assert r["expected_failure_rate"] == pytest.approx(physical_failure(r["p"], r["rounds"]))
        if r["logical_failures"] == 0:
            assert r["ci95_low"] == 0.0
    items = load_results(out)
    assert all(validate_record(rec)[0] == [] and not probs for rec, _, probs in items)


def test_physical_sweep_refuses_correction(repo):
    with pytest.raises(SystemExit):
        run_physical_main(["--config", "configs/steane_sweep.json", "--output", "data/x"])


def test_compare_is_one_command(repo):
    run_physical_main(["--config", "configs/physical_sweep.json", "--output", "data/physical"])
    with pytest.raises(SystemExit) as exit_info:
        main(["compare"] + ([] if HAVE_MPL else ["--no-plots"]))
    assert exit_info.value.code == 0
    out = repo / "report" / "comparison"
    checks = (out / "checks.md").read_text()
    assert "[FAIL]" not in checks
    for name in ("Team records read as they are", "Coverage of the config grid", "Physical baseline matches",
                 "Steane matches the exact lookup decoder value", "Correction off matches"):
        assert f"] {name}" in checks, name
    summary = (out / "summary.md").read_text()
    assert "Wilson" in summary and "pointwise" in summary
    assert "reads weight 7" in summary and "reads weight 3" in summary
    if HAVE_MPL:
        assert (out / "figures" / "ler_vs_p.png").exists()
    # the teammates' files are read, never written
    assert (repo / "data" / "steane" / "results.jsonl").read_text().count("\n") == 16


def test_compare_flags_a_changed_team_record(repo):
    path = repo / "data" / "steane" / "results.jsonl"
    lines = path.read_text().splitlines()
    rec = json.loads(lines[0])
    rec["accepted_shots"] = rec["shots"] - 1
    lines[0] = json.dumps(rec)
    path.write_text("\n".join(lines) + "\n")
    result = analyze(["data/steane", "data/surface"], out_dir="report/x", plots=False, grid=grid_from_sweeps("."))
    team = next(c for c in result["checks"] if c["check"].startswith("Team records"))
    assert team["status"] == "FAIL"
    assert result["status"] == "FAIL"
    assert sum(r["shots"] for r in result["rows"] if r["code"] == "steane") == 15 * 4000  # bad record left out
