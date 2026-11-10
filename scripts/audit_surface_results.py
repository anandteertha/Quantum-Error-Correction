"""Recount the saved surface-code sweep and compare it with an independent prediction.

Run from the repo root after installation:
  python scripts/audit_surface_results.py data/surface
"""

import argparse
from dataclasses import asdict
import json
import math
from pathlib import Path
import platform

from quantum_memory.run_surface import load_configs
from quantum_memory.surface import (
    SurfaceConfig, build_circuit, logical_failures, make_matcher, predicted_logical_error_rate,
    wilson_interval,
)


def audit(directory: Path) -> dict:
    records = [json.loads(line) for line in (directory / "results.jsonl").read_text(encoding="utf-8").splitlines()]
    settings = load_configs(json.loads((directory / "sweep_config.json").read_text(encoding="utf-8")))
    if len(records) != len(settings):
        raise ValueError("Incomplete sweep")
    max_deviation, checked = 0.0, []
    for record, expected in zip(records, settings):
        config = SurfaceConfig(**{key: record[key] for key in asdict(expected)})
        if config != expected or record["config_id"] != config.config_id:
            raise ValueError("Record configuration does not match the planned sweep")
        raw = json.loads((directory / record["raw_counts_file"]).read_text(encoding="utf-8"))
        if raw["config_id"] != config.config_id or raw["configuration"] != asdict(config):
            raise ValueError("Raw count provenance mismatch")
        circuit = build_circuit(config)
        if raw["num_detectors"] != circuit.num_detectors:
            raise ValueError("Detector count mismatch")
        counts = {int(key, 16): n for key, n in raw["counts"].items()}
        if any(isinstance(n, bool) or not isinstance(n, int) or n <= 0 for n in counts.values()):
            raise ValueError("Invalid raw counts")
        if any(o < 0 or o >= 2 ** (circuit.num_detectors + 1) for o in counts):
            raise ValueError("Outcome wider than detectors + observable")
        if sum(counts.values()) != config.shots or record["accepted_shots"] != config.shots:
            raise ValueError("Shot denominator mismatch")
        # Recount with a freshly built decoder (or the raw readout when correction is off).
        failures = logical_failures(counts, circuit.num_detectors,
                                    make_matcher(config) if config.correction else None)
        if failures != record["logical_failures"] or record["logical_error_rate"] != failures / config.shots:
            raise ValueError("Failure count mismatch")
        if wilson_interval(failures, config.shots) != (record["ci95_low"], record["ci95_high"]):
            raise ValueError("Confidence interval mismatch")
        if (record["qubit_count"] != 17 or record["cx_count"] != 24 * config.rounds
                or record["gate_counts"].get("depolarize1", 0) != (9 * config.rounds if config.p else 0)):
            raise ValueError("Circuit resource mismatch")
        probability = predicted_logical_error_rate(config)
        sd = math.sqrt(config.shots * probability * (1 - probability))
        deviation = abs(failures - config.shots * probability) / sd if sd else 0.0
        max_deviation = max(max_deviation, deviation)
        if sd and deviation > 6:  # broad diagnostic, not a significance test
            raise ValueError("Sample is more than six binomial standard deviations from the prediction")
        checked.append({"config_id": config.config_id, "logical_failures": failures,
                        "predicted_logical_error_rate": probability,
                        "absolute_standardized_deviation": deviation})
    return {
        "status": "passed", "settings": len(records),
        "shots": sum(r["shots"] for r in records),
        "max_absolute_standardized_deviation": max_deviation,
        "python_version": platform.python_version(),
        "checks": "grid, config IDs, raw provenance, retained shots, re-decoded failures, "
                  "Wilson intervals, resources, enumeration-based prediction",
        "prediction_note": "exact enumeration of one-round error patterns through the same decoder, "
                           "combined over independent rounds; six-SD diagnostic, not a grid-wide test",
        "records": checked,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=Path("data/surface"))
    args = parser.parse_args()
    report = audit(args.directory)
    (args.directory / "audit.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {report['settings']} settings and recounted {report['shots']:,} shots.")
    print(f"Maximum deviation from prediction: {report['max_absolute_standardized_deviation']:.3f} binomial SD.")
