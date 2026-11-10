"""End to end: config -> runner -> modules -> results -> analysis -> report and plots.

Fake Steane / surface modules stand in for the real ones. They sample from the
exact expectations, so the checks should pass, and a module with the wrong
noise convention (Aer's depolarizing_error(p) = p/4 per Pauli) should fail.
"""

import importlib.util
import sys

import pytest

pytest.importorskip("stim")

from qmem.analysis import analyze
from qmem.cli import main
from qmem.config import config_id, load_config
from qmem.runner import ModuleMissing, run_all
from qmem.schema import read_jsonl

FAKE = '''
import numpy as np
from qmem.reference import steane_failure, uncorrected_failure
from qmem.synthetic import synthetic_rate

SCALE = {scale}

def run_setting(s):
    rng = np.random.default_rng(s["seed"])
    p = s["p"] * SCALE
    if "{code}" == "steane":
        rate = steane_failure(p, s["rounds"]) if s["correction"] else uncorrected_failure(p, s["rounds"], 3)
    else:
        rate = synthetic_rate("surface_d3", s["rounds"], p, s["correction"])
    return {{"logical_failures": int(rng.binomial(s["shots"], rate)), "simulator": "fake",
             "simulator_version": "0", "num_data_qubits": {nd}, "num_check_qubits": {nc},
             "gate_counts": {{"cx": 1}}, "decoder": "lookup" if s["correction"] else "none",
             "readout_weight": 3}}
'''

CONFIG = """{{
  "name": "test", "base_seed": 7, "shots": {shots},
  "grid": {{"basis": ["Z", "X"], "rounds": [1, 3], "p": [0.0, 0.01, 0.03], "correction": [true, false]}},
  "adaptive": {{"enabled": {adaptive}, "target_failures": 200, "max_shots": 200000}},
  "codes": {{
    "physical": {{"module": "qmem.baseline:run_setting", "correction": [false]}},
    "steane": {{"module": "steane_memory:run_setting"}},
    "surface_d3": {{"module": "surface_memory:run_setting"}}
  }},
  "results_dir": "results", "report_dir": "report"
}}
"""

HAVE_MPL = importlib.util.find_spec("matplotlib") is not None


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "src").mkdir()
    saved_path = list(sys.path)
    for m in ("steane_memory", "surface_memory"):
        sys.modules.pop(m, None)

    def make(steane_scale=1.0, surface=True, steane=True, shots=6000, adaptive=False):
        if steane:
            (tmp_path / "src" / "steane_memory.py").write_text(FAKE.format(scale=steane_scale, code="steane", nd=7, nc=6))
        if surface:
            (tmp_path / "src" / "surface_memory.py").write_text(FAKE.format(scale=1.0, code="surface_d3", nd=9, nc=8))
        cfg = tmp_path / "config.json"
        cfg.write_text(CONFIG.format(shots=shots, adaptive=str(adaptive).lower()))
        return cfg

    yield make
    sys.path[:] = saved_path
    for m in ("steane_memory", "surface_memory"):
        sys.modules.pop(m, None)


def test_one_command_produces_everything(project, tmp_path):
    cfg = project()
    with pytest.raises(SystemExit) as exit_info:
        main(["all", str(cfg)] + ([] if HAVE_MPL else ["--no-plots"]))
    assert exit_info.value.code == 0
    files = ["summary.csv", "summary.md", "checks.md", "shots_advice.csv"]
    if HAVE_MPL:
        files += ["figures/ler_vs_p.png", "figures/ler_vs_p.pdf", "figures/per_round.png"]
    for f in files:
        assert (tmp_path / "report" / f).exists(), f
    recs = [r for r, _ in read_jsonl(tmp_path / "results" / "steane.jsonl")]
    assert len(recs) == 2 * 2 * 3 * 2
    assert all(r["config_id"] == config_id(load_config(cfg)) for r in recs)
    checks = (tmp_path / "report" / "checks.md").read_text()
    assert "[FAIL]" not in checks
    assert "Steane matches the exact lookup decoder value" in checks
    assert "Physical baseline matches" in checks
    assert "Noiseless runs never fail" in checks


def test_wrong_qiskit_noise_convention_is_caught(project, tmp_path):
    cfg = project(steane_scale=0.75, shots=20000)  # depolarizing_error(p) is the same as our p' = 3p/4
    run_all(cfg)
    files = sorted((tmp_path / "results").glob("*.jsonl"))
    result = analyze(files, config_path=cfg, out_dir=tmp_path / "report", plots=False)
    steane_check = next(c for c in result["checks"] if c["check"].startswith("Steane matches"))
    assert steane_check["status"] == "FAIL"


def test_missing_module_is_skipped_or_strict(project, tmp_path):
    cfg = project(surface=False)
    done = run_all(cfg)
    assert done["surface_d3"] is None and done["steane"] is not None
    with pytest.raises(ModuleMissing):
        run_all(cfg, strict=True)


def test_existing_results_are_used_when_module_is_not_here(project, tmp_path):
    cfg = project()
    run_all(cfg)  # Dimitri ran his module and shared results/surface_d3.jsonl
    (tmp_path / "src" / "surface_memory.py").unlink()
    sys.modules.pop("surface_memory", None)
    with pytest.raises(SystemExit):
        main(["all", str(cfg), "--no-plots"])
    summary = (tmp_path / "report" / "summary.csv").read_text()
    assert "surface_d3" in summary


def test_append_adds_new_seeds_and_analysis_pools_them(project, tmp_path):
    cfg = project(shots=3000)
    run_all(cfg, codes=["steane"])
    run_all(cfg, codes=["steane"], append=True)
    recs = [r for r, _ in read_jsonl(tmp_path / "results" / "steane.jsonl")]
    assert len(recs) == 2 * 24
    result = analyze([tmp_path / "results" / "steane.jsonl"], out_dir=tmp_path / "report", plots=False)
    assert result["validation"]["errors"] == []
    assert all(r["shots"] == 6000 for r in result["rows"])


def test_adaptive_shots_reach_target(project, tmp_path):
    cfg = project(shots=2000, adaptive=True)
    run_all(cfg, codes=["steane"])
    recs = [r for r, _ in read_jsonl(tmp_path / "results" / "steane.jsonl")]
    for r in recs:
        if r["p"] > 0:
            assert r["logical_failures"] >= 200 or r["shots"] >= 200000
            if r["shots"] > 2000:
                assert len(r["seeds"]) > 1 and r["seeds"][0] == r["seed"]


def test_synthetic_fallback_is_flagged(project, tmp_path):
    cfg = project(steane=False, surface=False)
    with pytest.raises(SystemExit):
        main(["all", str(cfg), "--synthetic-fallback", "--no-plots"])
    md = (tmp_path / "report" / "summary.md").read_text()
    assert "synthetic" in md.lower()
    assert "[WARN] Synthetic data" in (tmp_path / "report" / "checks.md").read_text()


def test_module_must_return_required_fields(project, tmp_path):
    cfg = project()
    (tmp_path / "src" / "steane_memory.py").write_text("def run_setting(s):\n    return {'logical_failures': 0}\n")
    sys.modules.pop("steane_memory", None)
    with pytest.raises(ValueError, match="missing"):
        run_all(cfg, codes=["steane"])
