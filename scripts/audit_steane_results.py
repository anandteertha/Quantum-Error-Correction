"""Recount the saved Steane sweep and compare with ideal-channel predictions.

Run from the repo root after installation:
  python scripts/audit_steane_results.py data/steane
"""

import argparse
from dataclasses import asdict
import json
import math
from pathlib import Path
import platform

from quantum_memory.run_steane import load_configs
from quantum_memory.steane import SteaneConfig, wilson_interval


def audit(directory: Path) -> dict:
    records = [json.loads(line) for line in (directory / "results.jsonl").read_text(encoding="utf-8").splitlines()]
    spec = json.loads((directory / "sweep_config.json").read_text(encoding="utf-8"))
    settings = load_configs(spec)
    if len(records) != len(settings):
        raise ValueError("Incomplete sweep")
    max_standardized_deviation = 0.0
    checked = []
    for record, expected_config in zip(records, settings):
        config = SteaneConfig(**{key: record[key] for key in asdict(expected_config)})
        if config != expected_config or record["config_id"] != config.config_id:
            raise ValueError("Record configuration does not match the planned sweep")
        raw = json.loads((directory / record["raw_counts_file"]).read_text(encoding="utf-8"))
        if raw["config_id"] != config.config_id or raw["configuration"] != asdict(config):
            raise ValueError("Raw count provenance mismatch")
        counts = {int(key, 16): value for key, value in raw["counts"].items()}
        if any(isinstance(n, bool) or not isinstance(n, int) or n <= 0 for n in counts.values()):
            raise ValueError("Invalid raw counts")
        width = 6 * config.rounds + 7
        if any(outcome < 0 or outcome >= 2**width for outcome in counts):
            raise ValueError("Outcome exceeds the circuit's classical register width")
        if sum(counts.values()) != config.shots or record["accepted_shots"] != config.shots:
            raise ValueError("Shot denominator mismatch")
        # Independently extract the final register and XOR its seven data bits.
        failures = 0
        for outcome, n in counts.items():
            parity = 0
            for bit in range(7):
                parity ^= (outcome >> (6 * config.rounds + bit)) & 1
            failures += n * (parity != config.logical_value)
        if failures != record["logical_failures"] or record["logical_error_rate"] != failures / config.shots:
            raise ValueError("Failure count mismatch")
        low, high = wilson_interval(failures, config.shots)
        if (low, high) != (record["ci95_low"], record["ci95_high"]):
            raise ValueError("Confidence interval mismatch")
        if record["qubit_count"] != 8 or record["cx_count"] != 9 + 24 * config.rounds:
            raise ValueError("Circuit resource mismatch")
        if record["gate_counts"].get("quantum_channel", 0) != (7 * config.rounds if config.p else 0):
            raise ValueError("Incorrect number of storage-noise locations")
        e = 2 * config.p / 3
        if config.correction:
            multiplicities = (0, 0, 21, 7, 28, 0, 7, 1)
            q = sum(n * e**w * (1 - e)**(7 - w) for w, n in enumerate(multiplicities))
            probability = (1 - (1 - 2 * q)**config.rounds) / 2
        else:
            probability = (1 - (1 - 2 * e)**(7 * config.rounds)) / 2
        sd = math.sqrt(config.shots * probability * (1 - probability))
        deviation = abs(failures - config.shots * probability) / sd if sd else 0.0
        max_standardized_deviation = max(max_standardized_deviation, deviation)
        # A broad diagnostic, not a hypothesis test or simultaneous confidence band.
        if sd and deviation > 6:
            raise ValueError("Sample is more than six binomial standard deviations from the ideal model")
        checked.append({"config_id": config.config_id, "logical_failures": failures,
                        "predicted_logical_error_rate": probability,
                        "absolute_standardized_deviation": deviation})
    return {
        "status": "passed", "settings": len(records),
        "shots": sum(r["shots"] for r in records),
        "raw_count_shots_recounted": sum(r["shots"] for r in records),
        "max_absolute_standardized_deviation": max_standardized_deviation,
        "python_version": platform.python_version(),
        "checks": "grid, config IDs, raw provenance, retained shots, logical parity, Wilson intervals, resources, analytic noise diagnostic",
        "analytic_diagnostic_note": "six-standard-deviation diagnostic; not a formal grid-wide significance claim",
        "records": checked,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=Path("data/steane"))
    args = parser.parse_args()
    report = audit(args.directory)
    (args.directory / "audit.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {report['settings']} settings and independently recounted {report['shots']:,} shots.")
    print(f"Maximum deviation from ideal-channel prediction: {report['max_absolute_standardized_deviation']:.3f} binomial SD.")
