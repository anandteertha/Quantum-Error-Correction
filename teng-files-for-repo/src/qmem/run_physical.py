"""Physical (unencoded) memory sweep.

Same grid, shots, seeding rule and record fields as the Steane and surface
sweeps, so all three data folders can be read the same way:

    python -m qmem.run_physical --config configs/physical_sweep.json --output data/physical

One qubit is prepared in |0> (basis Z) or |+> (basis X), gets the agreed storage
channel once per round (I = 1-p, X = Y = Z = p/3) and is measured in the same
basis. There is nothing to correct, so correction_modes must be [false].
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from .baseline import ANNOTATIONS, run_qiskit, run_stim
from .reference import physical_failure
from .stats import wilson
from .team_format import NOISE_MODEL, PHYSICAL_PROTOCOL, load_sweep, physical_config_id, sweep_settings

DEFAULT_SWEEP = {"bases": ["Z", "X"], "rounds": [1, 3, 5], "p_values": [0.001, 0.003, 0.01, 0.03],
                 "correction_modes": [False], "shots": 10_000, "seed": 569}


def _stim_ops(circuit) -> dict:
    """Operations per target, lower case like the surface records (noise locations included)."""
    counts = {}
    for inst in circuit.flattened():
        if inst.name in ANNOTATIONS:
            continue
        name = inst.name.lower()
        counts[name] = counts.get(name, 0) + len(inst.targets_copy())
    return dict(sorted(counts.items()))


def run_one(setting: dict, simulator: str = "stim") -> dict:
    basis, rounds, p = setting["basis"], setting["rounds"], setting["p"]
    shots, seed = setting["shots"], setting["seed"]
    if setting["correction"]:
        raise ValueError("the physical memory has no correction; use correction_modes [false]")
    if simulator == "stim":
        import stim

        failures, circuit = run_stim(basis, rounds, p, shots, seed)
        info = {"simulator": "stim", "simulator_version": stim.__version__,
                "simulation_method": "stim measurement sampler (stabilizer)",
                "gate_counts": _stim_ops(circuit), "circuit_depth": 2}
    elif simulator == "qiskit-aer":
        import qiskit
        import qiskit_aer

        failures, qc = run_qiskit(basis, rounds, p, shots, seed)
        info = {"simulator": "qiskit-aer", "simulator_version": qiskit_aer.__version__,
                "qiskit_version": qiskit.__version__, "simulation_method": "stabilizer",
                "gate_counts": {k: int(v) for k, v in sorted(qc.count_ops().items())}, "circuit_depth": qc.depth()}
    else:
        raise ValueError("simulator must be stim or qiskit-aer")
    low, high = wilson(failures, shots)
    return {
        "schema_version": 1, "protocol": PHYSICAL_PROTOCOL, "code": "physical_qubit",
        "basis": basis, "rounds": rounds, "p": p, "correction": False, "logical_value": 0,
        "shots": shots, "accepted_shots": shots,
        "logical_failures": failures, "logical_error_rate": failures / shots,
        "ci95_low": low, "ci95_high": high, "ci_method": "wilson",
        "expected_failure_rate": physical_failure(p, rounds),
        "seed": seed, "config_id": physical_config_id(setting, simulator),
        "noise_model": NOISE_MODEL,
        "qubit_count": 1, "data_qubit_count": 1, "ancilla_qubit_count": 0, "cx_count": 0,
        "observable": basis, "logical_support": ["q0"],
        **info,
    }


def write_summary(records: list, path: Path) -> None:
    lines = ["# Physical memory sweep", "",
             "One unencoded qubit, same storage noise as the Steane and surface sweeps. All shots kept.",
             "Pointwise 95% Wilson intervals. Theory: (1 - (1 - 4p/3)^r) / 2 in both bases.", "",
             "| Basis | Rounds | p | Failures / shots | Logical error rate | 95% CI | Theory |",
             "|:--|--:|--:|--:|--:|:--|--:|"]
    for r in records:
        lines.append(f"| {r['basis']} | {r['rounds']} | {r['p']} | {r['logical_failures']} / {r['shots']} | "
                     f"{r['logical_error_rate']:.6f} | [{r['ci95_low']:.6f}, {r['ci95_high']:.6f}] | "
                     f"{r['expected_failure_rate']:.6f} |")
    lines += ["", f"Settings: {len(records)}. Total simulated shots: {sum(r['shots'] for r in records):,}.", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", type=Path, help="JSON sweep file (default: the agreed grid)")
    parser.add_argument("--output", type=Path, default=Path("data/physical"))
    parser.add_argument("--shots", type=int, help="override shots per setting")
    parser.add_argument("--seed", type=int, help="override base seed")
    parser.add_argument("--simulator", choices=["stim", "qiskit-aer"], default="stim")
    args = parser.parse_args(argv)
    spec = load_sweep(args.config) if args.config else dict(DEFAULT_SWEEP)
    if args.shots is not None:
        spec["shots"] = args.shots
    if args.seed is not None:
        spec["seed"] = args.seed
    if any(spec["correction_modes"]):
        parser.error("the physical memory has no correction; correction_modes must be [false]")
    settings = sweep_settings(spec)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "sweep_config.json").write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    records = []
    with (args.output / "results.jsonl").open("w", encoding="utf-8") as stream:
        for i, setting in enumerate(settings, 1):
            record = run_one(setting, args.simulator)
            stream.write(json.dumps(record, sort_keys=True) + "\n")
            stream.flush()
            records.append(record)
            print(f"[{i}/{len(settings)}] {setting['basis']} r={setting['rounds']} p={setting['p']}: "
                  f"{record['logical_failures']}/{setting['shots']} "
                  f"(theory {record['expected_failure_rate'] * setting['shots']:.1f})", flush=True)
    with (args.output / "results.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=sorted(records[0]))
        writer.writeheader()
        for r in records:
            writer.writerow({k: json.dumps(v, sort_keys=True) if isinstance(v, (dict, list)) else v
                             for k, v in r.items()})
    write_summary(records, args.output / "summary.md")


if __name__ == "__main__":
    main()
