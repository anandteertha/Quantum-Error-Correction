import json

import pytest

from quantum_memory.run_surface import DEFAULT_SWEEP, load_configs, main
from quantum_memory.surface import SurfaceConfig, logical_failures, make_matcher


def test_planned_grid_has_48_settings_and_independent_seeds():
    settings = load_configs(DEFAULT_SWEEP)
    assert len(settings) == 48
    assert len({s.config_id for s in settings}) == 48
    assert len({s.seed for s in settings}) == 48
    assert sum(s.shots for s in settings) == 480000


def test_cli_writes_recountable_shared_format_results(tmp_path):
    spec = dict(DEFAULT_SWEEP, rounds=[1, 3], p_values=[0.03], shots=200)
    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps(spec), encoding="utf-8")
    output = tmp_path / "output"
    main(["--config", str(config_path), "--output", str(output)])
    records = [json.loads(line) for line in (output / "results.jsonl").read_text().splitlines()]
    assert len(records) == 8
    for record in records:
        raw = json.loads((output / record["raw_counts_file"]).read_text())
        counts = {int(k, 16): v for k, v in raw["counts"].items()}
        config = SurfaceConfig(**raw["configuration"])
        assert record["config_id"] == raw["config_id"] == config.config_id
        assert sum(counts.values()) == record["shots"] == record["accepted_shots"] == 200
        # Recount from raw outcomes with a freshly built decoder.
        matcher = make_matcher(config) if config.correction else None
        assert logical_failures(counts, raw["num_detectors"], matcher) == record["logical_failures"]
        assert len(raw["detector_coordinates"]) == raw["num_detectors"] == record["detector_count"]
        assert record["ci95_low"] <= record["logical_error_rate"] <= record["ci95_high"]
    assert (output / "results.csv").exists()
    assert "Total simulated shots: 1,600" in (output / "summary.md").read_text()


@pytest.mark.parametrize("changes", [{"bases": []}, {"rounds": [1, 1]}, {"extra": "typo"},
                                      {"correction_modes": ["off"]}, {"seed": True}])
def test_invalid_sweep_is_rejected(changes):
    with pytest.raises(ValueError):
        load_configs(dict(DEFAULT_SWEEP, **changes))
