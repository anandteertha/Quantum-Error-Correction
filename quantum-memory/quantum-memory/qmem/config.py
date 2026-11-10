"""Experiment configuration: loading, the shared config id, settings and seeds."""

from __future__ import annotations

import copy
import hashlib
import itertools
import json
from pathlib import Path

from . import BASES

GRID_KEYS = ("basis", "rounds", "p", "correction")

DEFAULTS = {
    "name": "experiment",
    "base_seed": 0,
    "shots": 10000,
    "adaptive": {"enabled": False, "target_failures": 100, "max_shots": 1_000_000},
    "results_dir": "results",
    "report_dir": "report",
}


def load_config(path) -> dict:
    path = Path(path)
    text = path.read_text()
    if path.suffix in (".yaml", ".yml"):
        import yaml

        cfg = yaml.safe_load(text)
    else:
        cfg = json.loads(text)
    return normalize(cfg, source=str(path))


def normalize(cfg: dict, source: str = "<config>") -> dict:
    if not isinstance(cfg, dict):
        raise ValueError(f"{source}: config must be a mapping")
    out = copy.deepcopy(DEFAULTS)
    for k, v in cfg.items():
        if k == "adaptive" and isinstance(v, dict):
            out["adaptive"].update(v)
        else:
            out[k] = v
    grid = out.get("grid")
    if not isinstance(grid, dict) or any(k not in grid for k in GRID_KEYS):
        raise ValueError(f"{source}: 'grid' needs the keys {GRID_KEYS}")
    out["grid"] = _clean_grid(grid, source)
    codes = out.get("codes")
    if not isinstance(codes, dict) or not codes:
        raise ValueError(f"{source}: 'codes' must list at least one code")
    for name, spec in codes.items():
        spec = dict(spec or {})
        if "module" not in spec:
            raise ValueError(f"{source}: code {name!r} has no 'module' (like my_file:run_setting)")
        overrides = {k: spec[k] for k in GRID_KEYS if k in spec}
        spec["grid"] = _clean_grid({**out["grid"], **overrides}, source)
        spec.setdefault("options", {})
        codes[name] = spec
    out["shots"] = int(out["shots"])
    out["base_seed"] = int(out["base_seed"])
    return out


def _clean_grid(grid: dict, source: str) -> dict:
    g = {k: list(grid[k]) for k in GRID_KEYS}
    if any(b not in BASES for b in g["basis"]):
        raise ValueError(f"{source}: basis values must be in {BASES}")
    g["rounds"] = [int(r) for r in g["rounds"]]
    g["p"] = [float(p) for p in g["p"]]
    if any(not isinstance(c, bool) for c in g["correction"]):
        raise ValueError(f"{source}: correction values must be true/false")
    return g


def config_id(cfg: dict) -> str:
    """Short id for the experiment definition.

    Depends on the name, seed, shots, grid, adaptive settings and per-code
    grids/shots/options, but not on module paths or folders, so every teammate
    gets the same id from the same experiment even if their files live elsewhere.
    """
    core = {
        "name": cfg["name"],
        "base_seed": cfg["base_seed"],
        "shots": cfg["shots"],
        "grid": cfg["grid"],
        "adaptive": cfg["adaptive"],
        "codes": {
            name: {"grid": spec["grid"], "shots": spec.get("shots"), "options": spec.get("options", {})}
            for name, spec in sorted(cfg["codes"].items())
        },
    }
    digest = hashlib.sha256(json.dumps(core, sort_keys=True).encode()).hexdigest()[:8]
    return f"{cfg['name']}-{digest}"


def settings_for(cfg: dict, code: str) -> list:
    """All settings of one code, in a stable order."""
    g = cfg["codes"][code]["grid"]
    return [
        {"code": code, "basis": b, "rounds": r, "p": p, "correction": c}
        for b, r, p, c in itertools.product(g["basis"], g["rounds"], g["p"], g["correction"])
    ]


def grid_keys(cfg: dict) -> dict:
    """{code: [setting keys]} for coverage checks."""
    return {
        code: [(s["code"], s["basis"], s["rounds"], s["p"], s["correction"]) for s in settings_for(cfg, code)]
        for code in cfg["codes"]
    }


def derive_seed(base_seed: int, setting: dict, batch: int = 0) -> int:
    """Reproducible 32-bit seed per setting and batch."""
    text = "|".join(
        [str(base_seed), setting["code"], setting["basis"], str(int(setting["rounds"])),
         format(float(setting["p"]), ".12g"), str(bool(setting["correction"])), str(int(batch))]
    )
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:4], "big")
