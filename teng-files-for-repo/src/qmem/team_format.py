"""Read and write the result records our team already uses.

Anand's Steane sweep and Dimitri's surface sweep write data/<code>/results.jsonl
with schema_version 1 (see docs/steane_integration.md and
docs/surface_integration.md). The physical baseline writes the same kind of
record, so all three folders look alike. This module turns those records into
the small internal record that qmem.analysis works with, without changing
the files.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

PHYSICAL_PROTOCOL = "physical-memory-v1"
NOISE_MODEL = "independent_data_pauli_I=1-p_X=Y=Z=p/3"  # same string as the Steane and surface records

# team code name -> qmem code name
CODE_NAMES = {"steane_7_1_3": "steane", "rotated_surface_d3": "surface_d3", "physical_qubit": "physical"}

# Steane reads Z_L / X_L on all seven data qubits (docs/steane_integration.md).
DEFAULT_READOUT_WEIGHT = {"steane-ideal-check-v1": 7}

# Noise locations that the team records list next to the real gates.
NOISE_OP_NAMES = {"quantum_channel", "depolarize1", "kraus", "superop"}

# Sweep file for each code, used to check that every setting has results.
SWEEP_FILES = {"physical": "configs/physical_sweep.json", "steane": "configs/steane_sweep.json",
               "surface_d3": "configs/surface_sweep.json"}
SWEEP_KEYS = ("bases", "rounds", "p_values", "correction_modes", "shots", "seed")


def is_team_record(rec) -> bool:
    return isinstance(rec, dict) and "schema_version" in rec and "protocol" in rec


def readout_weight(rec: dict):
    support = rec.get("logical_support")
    if isinstance(support, list) and support:
        return len(support)
    return DEFAULT_READOUT_WEIGHT.get(rec.get("protocol"))


def from_team_record(rec: dict) -> tuple:
    """Team record -> (qmem record, problems). The input dict is not changed."""
    problems = []
    if rec.get("schema_version") != 1:
        problems.append(f"unknown schema_version {rec.get('schema_version')!r}")
    if "accepted_shots" in rec and rec["accepted_shots"] != rec.get("shots"):
        problems.append(f"accepted_shots={rec['accepted_shots']} differs from shots={rec.get('shots')}")
    if rec.get("noise_model") not in (None, NOISE_MODEL):
        problems.append(f"noise_model {rec.get('noise_model')!r} is not the agreed channel")
    correction = rec.get("correction")
    decoder = rec.get("decoder")
    if not decoder:
        decoder = ("lookup" if rec.get("protocol", "").startswith("steane") else "decoder") if correction else "none"
    out = {
        "code": CODE_NAMES.get(rec.get("code"), rec.get("code")),
        "basis": rec.get("basis"),
        "rounds": rec.get("rounds"),
        "p": rec.get("p"),
        "correction": correction,
        "shots": rec.get("shots"),
        "logical_failures": rec.get("logical_failures"),
        "seed": rec.get("seed"),
        "simulator": rec.get("simulator"),
        "simulator_version": rec.get("simulator_version"),
        "config_id": rec.get("config_id"),
        "num_data_qubits": rec.get("data_qubit_count"),
        "num_check_qubits": rec.get("ancilla_qubit_count"),
        "gate_counts": {k: v for k, v in (rec.get("gate_counts") or {}).items() if k not in NOISE_OP_NAMES},
        "decoder": decoder,
        "notes": f"from {rec.get('protocol')}",
    }
    weight = readout_weight(rec)
    if weight is not None:
        out["readout_weight"] = weight
    return out, problems


def load_results(path) -> list:
    """Read a results.jsonl (or a folder that has one). Returns [(record, source, problems)].

    Team records are converted; records already in the qmem format pass through.
    """
    path = Path(path)
    if path.is_dir():
        path = path / "results.jsonl"
    label = f"{path.parent.name}/{path.name}"
    items = []
    with path.open(encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{label}:{i}: not valid JSON ({exc.msg})") from None
            if is_team_record(rec):
                rec, problems = from_team_record(rec)
            else:
                problems = []
            items.append((rec, f"{label}:{i}", problems))
    return items


# ---------------------------------------------------------------------------
# Sweep files and settings, same rule as run_steane.py and run_surface.py
# ---------------------------------------------------------------------------

def load_sweep(path) -> dict:
    spec = json.loads(Path(path).read_text(encoding="utf-8"))
    if set(spec) != set(SWEEP_KEYS):
        raise ValueError(f"{path}: sweep must contain exactly {sorted(SWEEP_KEYS)}")
    for key in ("bases", "rounds", "p_values", "correction_modes"):
        if not isinstance(spec[key], list) or not spec[key]:
            raise ValueError(f"{path}: {key} must be a nonempty list")
    if isinstance(spec["seed"], bool) or not isinstance(spec["seed"], int) or spec["seed"] < 0:
        raise ValueError(f"{path}: seed must be a nonnegative integer")
    if isinstance(spec["shots"], bool) or not isinstance(spec["shots"], int) or spec["shots"] < 1:
        raise ValueError(f"{path}: shots must be a positive integer")
    return spec


def sweep_settings(spec: dict) -> list:
    """Grid order bases, rounds, p, correction; seed = base seed + index (the team rule)."""
    out, i = [], 0
    for b in spec["bases"]:
        for r in spec["rounds"]:
            for p in spec["p_values"]:
                for c in spec["correction_modes"]:
                    out.append({"basis": b, "rounds": int(r), "p": float(p), "correction": bool(c),
                                "shots": int(spec["shots"]), "seed": int(spec["seed"]) + i})
                    i += 1
    return out


def grid_from_sweeps(root=".", codes=None) -> dict:
    """{code: [setting keys]} from the sweep files that exist, for the coverage check."""
    grid = {}
    for code, rel in SWEEP_FILES.items():
        if codes is not None and code not in codes:
            continue
        path = Path(root) / rel
        if path.exists():
            grid[code] = [(code, s["basis"], s["rounds"], s["p"], s["correction"])
                          for s in sweep_settings(load_sweep(path))]
    return grid


def physical_config_id(setting: dict, simulator: str) -> str:
    payload = {"protocol": PHYSICAL_PROTOCOL, "simulator": simulator, "logical_value": 0, **setting}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:16]
