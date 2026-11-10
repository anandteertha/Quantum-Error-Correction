"""Internal record used by the analysis: one JSON object per line, one line per setting.

The data folders use the team format (schema_version 1); qmem.team_format turns
those records into this one when they are read. See docs/physical_and_comparison.md.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from . import BASES, KNOWN_CODES

# name -> (python types, description)
REQUIRED = {
    "code": ((str,), "physical | steane | surface_d3"),
    "basis": ((str,), "Z = prepare |0>_L, read Z_L.  X = prepare |+>_L, read X_L"),
    "rounds": ((int,), "storage rounds (noise once per round, then ideal checks)"),
    "p": ((float, int), "storage error probability per data qubit per round"),
    "correction": ((bool,), "true = decoder used, false = raw readout, no decoding"),
    "shots": ((int,), "number of runs"),
    "logical_failures": ((int,), "runs whose final logical value was wrong"),
    "seed": ((int,), "simulator seed (first batch if several)"),
    "simulator": ((str,), "stim | qiskit-aer | synthetic"),
    "simulator_version": ((str,), "e.g. stim 1.16.0, qiskit-aer 0.18.2"),
    "config_id": ((str,), "from the shared config, e.g. first-half-1a2b3c4d"),
    "num_data_qubits": ((int,), "7 Steane, 9 surface d3, 1 physical"),
    "num_check_qubits": ((int,), "ancillas used for checks (0 for physical)"),
    "gate_counts": ((dict,), "noiseless operations by name, noise channels excluded"),
}

OPTIONAL = {
    "decoder": ((str,), "lookup | pymatching | none"),
    "readout_weight": ((int,), "weight of the logical operator read at the end"),
    "seeds": ((list,), "all batch seeds when shots were added in batches"),
    "synthetic": ((bool,), "true for placeholder data that must not go in the report"),
    "distance": ((int,), "code distance"),
    "wall_time_s": ((float, int), "runtime in seconds"),
    "created_at": ((str,), "ISO timestamp"),
    "notes": ((str,), "free text"),
}

KEY_FIELDS = ("code", "basis", "rounds", "p", "correction")


def setting_key(rec: dict) -> tuple:
    """Identity of a setting. Records with the same key and different seeds are pooled."""
    return (rec["code"], rec["basis"], int(rec["rounds"]), float(rec["p"]), bool(rec["correction"]))


def record_seeds(rec: dict) -> list:
    seeds = rec.get("seeds")
    return list(seeds) if seeds else [rec["seed"]]


def is_synthetic(rec: dict) -> bool:
    return bool(rec.get("synthetic")) or rec.get("simulator") == "synthetic"


def _type_ok(value, types) -> bool:
    if isinstance(value, bool) and bool not in types:
        return False  # bool is an int in Python; do not accept true for an integer field
    return isinstance(value, types)


def validate_record(rec: dict) -> tuple:
    """Return (errors, warnings) for one record."""
    errors, warnings = [], []
    if not isinstance(rec, dict):
        return ["record is not a JSON object"], []
    for name, (types, _) in REQUIRED.items():
        if name not in rec:
            errors.append(f"missing field '{name}'")
        elif not _type_ok(rec[name], types):
            errors.append(f"'{name}' has type {type(rec[name]).__name__}, expected {types[0].__name__}")
    for name, (types, _) in OPTIONAL.items():
        if name in rec and rec[name] is not None and not _type_ok(rec[name], types):
            errors.append(f"'{name}' has type {type(rec[name]).__name__}, expected {types[0].__name__}")
    unknown = sorted(set(rec) - set(REQUIRED) - set(OPTIONAL))
    if unknown:
        warnings.append(f"unknown fields kept as is: {', '.join(unknown)}")
    if errors:
        return errors, warnings

    if rec["basis"] not in BASES:
        errors.append(f"basis must be one of {BASES}, got {rec['basis']!r}")
    if rec["rounds"] < 1:
        errors.append("rounds must be >= 1")
    p = float(rec["p"])
    if not (math.isfinite(p) and 0.0 <= p <= 1.0):
        errors.append(f"p must be in [0, 1], got {rec['p']}")
    if rec["shots"] < 1:
        errors.append("shots must be >= 1")
    if not 0 <= rec["logical_failures"] <= rec["shots"]:
        errors.append(f"logical_failures={rec['logical_failures']} is outside 0..shots={rec['shots']}")
    if rec["seed"] < 0:
        errors.append("seed must be >= 0")
    if not rec["simulator_version"].strip():
        errors.append("simulator_version is empty")
    if not rec["config_id"].strip():
        errors.append("config_id is empty")
    if rec["num_data_qubits"] < 1 or rec["num_check_qubits"] < 0:
        errors.append("qubit counts must be num_data_qubits >= 1 and num_check_qubits >= 0")
    bad_gates = [k for k, v in rec["gate_counts"].items() if not (isinstance(k, str) and _type_ok(v, (int,)) and v >= 0)]
    if bad_gates:
        errors.append(f"gate_counts must map names to non-negative integers (bad: {bad_gates})")
    seeds = rec.get("seeds")
    if seeds:
        if not all(_type_ok(s, (int,)) for s in seeds):
            errors.append("seeds must be integers")
        elif seeds[0] != rec["seed"]:
            errors.append("seed must equal seeds[0]")
        elif len(set(seeds)) != len(seeds):
            errors.append("seeds repeat inside one record")

    code = rec["code"]
    if code == "physical":
        if rec["correction"]:
            errors.append("physical memory has no correction, set correction=false")
        if rec["num_check_qubits"] != 0:
            errors.append("physical memory uses no check qubits")
    elif code not in KNOWN_CODES:
        warnings.append(f"code {code!r} is not one of {KNOWN_CODES}")
    if code != "physical" and not rec["correction"] and rec.get("readout_weight") is None:
        warnings.append("correction-off record has no readout_weight, so it cannot be checked against theory")
    if is_synthetic(rec):
        warnings.append("synthetic placeholder data")
    return errors, warnings


def read_jsonl(path) -> list:
    """Read records. Returns a list of (record, source) where source is 'file:line'."""
    out = []
    path = Path(path)
    with path.open() as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            try:
                out.append((json.loads(line), f"{path.name}:{i}"))
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path.name}:{i}: not valid JSON ({exc.msg})") from None
    return out


def write_jsonl(path, records, append: bool = False) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a" if append else "w") as f:
        for rec in records:
            f.write(json.dumps(rec, sort_keys=False) + "\n")


def validate_records(items, grid=None, check_config_ids: bool = True) -> dict:
    """Validate (record, source) pairs together.

    Checks each record, repeated seeds across records of the same setting (not
    independent samples), mixed config ids, and, if `grid` is given as
    {code: [setting keys]}, which settings are missing.
    """
    errors, warnings = [], []
    by_key = {}
    config_ids = set()
    for rec, src in items:
        e, w = validate_record(rec)
        errors += [f"{src}: {m}" for m in e]
        warnings += [f"{src}: {m}" for m in w]
        if e:
            continue
        config_ids.add(rec["config_id"])
        by_key.setdefault(setting_key(rec), []).append((rec, src))

    for key, group in by_key.items():
        seen = {}
        for rec, src in group:
            for s in record_seeds(rec):
                if s in seen:
                    errors.append(f"{src}: seed {s} already used for the same setting at {seen[s]}")
                seen[s] = src
    if check_config_ids and len(config_ids) > 1:
        ids = sorted(config_ids)
        warnings.append("all records: come from several configs " + (str(ids) if len(ids) <= 5 else f"({len(ids)})"))

    missing = {}
    if grid:
        for code, keys in grid.items():
            gone = [k for k in keys if k not in by_key]
            if gone:
                missing[code] = gone
    return {"errors": errors, "warnings": warnings, "missing": missing, "n_records": len(items)}
