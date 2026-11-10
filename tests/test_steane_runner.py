import json

import pytest

from quantum_memory.run_steane import DEFAULT_SWEEP, load_configs, main
from quantum_memory.steane import logical_failures


def test_planned_grid_has_48_settings_and_independent_seeds():
    settings = load_configs(DEFAULT_SWEEP)
    assert len(settings) == 48
    assert len({s.config_id for s in settings}) == 48
    assert len({s.seed for s in settings}) == 48
    assert sum(s.shots for s in settings) == 480000


def test_cli_writes_recountable_shared_format_results(tmp_path):
    spec = dict(DEFAULT_SWEEP, bases=["Z", "X"], rounds=[1], p_values=[0.03], shots=64)
    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps(spec), encoding="utf-8")
    output = tmp_path / "output"
    main(["--config", str(config_path), "--output", str(output)])
    records = [json.loads(line) for line in (output / "results.jsonl").read_text().splitlines()]
    assert len(records) == 4
    for record in records:
        raw = json.loads((output / record["raw_counts_file"]).read_text())
        counts = {int(k, 16): v for k, v in raw["counts"].items()}
        assert record["config_id"] == raw["config_id"]
        assert sum(counts.values()) == record["shots"] == record["accepted_shots"] == 64
        assert logical_failures(counts, record["rounds"]) == record["logical_failures"]
        assert record["ci95_low"] <= record["logical_error_rate"] <= record["ci95_high"]
    assert (output / "results.csv").exists()
    assert "Total simulated shots: 256" in (output / "summary.md").read_text()


@pytest.mark.parametrize("changes", [{"bases": []}, {"rounds": [1, 1]},
                                      {"extra": "typo"}, {"correction_modes": ["off"]},
                                      {"seed": True}])
def test_invalid_sweep_is_rejected(changes):
    with pytest.raises(ValueError):
        load_configs(dict(DEFAULT_SWEEP, **changes))
