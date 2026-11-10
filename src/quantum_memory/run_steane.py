"""Run the Anand-owned sweep without depending on teammates' modules."""

import argparse
import csv
from dataclasses import asdict
from itertools import product
import json
from pathlib import Path

from .steane import SteaneConfig, run_experiment


DEFAULT_SWEEP = {
    "bases": ["Z", "X"], "rounds": [1, 3, 5],
    "p_values": [0.001, 0.003, 0.01, 0.03],
    "correction_modes": [True, False], "shots": 10_000, "seed": 569,
}


def load_configs(spec: dict) -> list[SteaneConfig]:
    if set(spec) != set(DEFAULT_SWEEP):
        raise ValueError(f"sweep must contain exactly {sorted(DEFAULT_SWEEP)}")
    axes = ("bases", "rounds", "p_values", "correction_modes")
    if any(not isinstance(spec[k], list) or not spec[k] for k in axes):
        raise ValueError("all sweep axes must be nonempty lists")
    # Validate before arithmetic so a boolean base seed cannot silently become 1.
    SteaneConfig(shots=spec["shots"], seed=spec["seed"])
    settings = [SteaneConfig(basis=b, rounds=r, p=p, correction=c,
                            shots=spec["shots"], seed=spec["seed"] + i)
                for i, (b, r, p, c) in enumerate(product(*(spec[k] for k in axes)))]
    keys = [(s.basis, s.rounds, s.p, s.correction) for s in settings]
    if len(set(keys)) != len(keys):
        raise ValueError("duplicate sweep settings are not allowed")
    return settings


def write_summary(records: list[dict], path: Path) -> None:
    """A compact human-readable table generated solely from observed counts."""
    lines = ["# Steane memory sweep", "",
             "All shots retained. Pointwise 95% Wilson intervals; ideal checks, data noise only.", "",
             "| Basis | Rounds | p | Correction | Failures / shots | Logical error rate | 95% CI |",
             "|:--|--:|--:|:--|--:|--:|:--|"]
    for r in records:
        lines.append(f"| {r['basis']} | {r['rounds']} | {r['p']} | "
                     f"{'on' if r['correction'] else 'off'} | "
                     f"{r['logical_failures']} / {r['shots']} | {r['logical_error_rate']:.6f} | "
                     f"[{r['ci95_low']:.6f}, {r['ci95_high']:.6f}] |")
    lines += ["", f"Settings: {len(records)}. Total simulated shots: {sum(r['shots'] for r in records):,}.",
              "", "No surface-code or physical-baseline comparisons are included in this Anand-owned sweep.", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, help="JSON sweep specification")
    parser.add_argument("--output", type=Path, default=Path("data/steane"))
    parser.add_argument("--shots", type=int, help="override shots per setting")
    parser.add_argument("--seed", type=int, help="override base seed")
    args = parser.parse_args(argv)
    spec = json.loads(args.config.read_text(encoding="utf-8")) if args.config else dict(DEFAULT_SWEEP)
    if args.shots is not None:
        spec["shots"] = args.shots
    if args.seed is not None:
        spec["seed"] = args.seed
    settings = load_configs(spec)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "raw").mkdir(exist_ok=True)
    (args.output / "sweep_config.json").write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    records = []
    # Flush each result so an interrupted sweep retains completed observations.
    with (args.output / "results.jsonl").open("w", encoding="utf-8") as stream:
        for i, config in enumerate(settings, 1):
            record, counts = run_experiment(config)
            raw_path = Path("raw") / f"{config.config_id}.json"
            raw = {
                "config_id": config.config_id, "configuration": asdict(config),
                "classical_bit_order": "least significant: sz0[0:3], sx0[0:3], ..., readout[0:7]",
                "outcome_encoding": "hex integer; bit 0 is the first classical bit",
                "counts": {hex(k): v for k, v in sorted(counts.items())},
            }
            (args.output / raw_path).write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
            record["raw_counts_file"] = raw_path.as_posix()
            stream.write(json.dumps(record, sort_keys=True) + "\n")
            stream.flush()
            records.append(record)
            print(f"[{i}/{len(settings)}] {config.basis} r={config.rounds} p={config.p} "
                  f"correction={config.correction}: {record['logical_failures']}/{config.shots}", flush=True)
    with (args.output / "results.csv").open("w", newline="", encoding="utf-8") as stream:
        fields = list(records[0])
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for r in records:
            writer.writerow({k: json.dumps(v, sort_keys=True) if isinstance(v, dict) else v
                             for k, v in r.items()})
    write_summary(records, args.output / "summary.md")


if __name__ == "__main__":
    main()
