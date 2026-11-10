"""Generic experiment runner (optional; the sweeps in data/ come from each
owner's own command, and qmem.run_physical for the baseline).

A module can be connected by naming it in a runner config:

    "codes": {"steane": {"module": "my_module:run_setting"}}

The runner imports that function and calls it once per setting with a dict:

    {code, basis, rounds, p, correction, shots, seed, config_id, options}

and the function returns a dict with at least

    logical_failures, simulator, simulator_version,
    num_data_qubits, num_check_qubits, gate_counts

(optional: decoder, readout_weight, wall_time_s, notes). The runner adds the
setting fields, seed and config id, validates the record and writes one JSON
line per setting to results/<code>.jsonl. Run it from the repo root; the root
and src/ are put on the import path.
"""

from __future__ import annotations

import datetime as _dt
import importlib
import importlib.util
import sys
import time
from pathlib import Path

from .config import config_id, derive_seed, load_config, settings_for
from .schema import read_jsonl, record_seeds, setting_key, validate_record, write_jsonl

RETURN_REQUIRED = ("logical_failures", "simulator", "simulator_version",
                   "num_data_qubits", "num_check_qubits", "gate_counts")


class ModuleMissing(Exception):
    pass


def add_import_paths(root=None) -> None:
    root = Path(root or Path.cwd()).resolve()
    for p in (root / "src", root):
        if p.is_dir() and str(p) not in sys.path:
            sys.path.insert(0, str(p))


def load_function(spec: str):
    """'package.module:function' -> callable. Raises ModuleMissing if the file does not exist yet."""
    mod_name, _, func_name = spec.partition(":")
    func_name = func_name or "run_setting"
    if importlib.util.find_spec(mod_name) is None:
        raise ModuleMissing(f"module {mod_name!r} not found")
    module = importlib.import_module(mod_name)  # real import errors inside the module still show
    try:
        return getattr(module, func_name)
    except AttributeError:
        raise ModuleMissing(f"{mod_name} has no function {func_name!r}") from None


def call_module(func, setting: dict, shots: int, seed: int, options: dict, cid: str) -> dict:
    call = {**setting, "shots": int(shots), "seed": int(seed), "config_id": cid, "options": dict(options)}
    out = func(dict(call))
    if not isinstance(out, dict):
        raise TypeError(f"{setting['code']}: module returned {type(out).__name__}, expected dict")
    missing = [k for k in RETURN_REQUIRED if k not in out]
    if missing:
        raise ValueError(f"{setting['code']}: module result is missing {missing}")
    for k in ("code", "basis", "rounds", "p", "correction", "seed"):
        if k in out and out[k] != call[k]:
            raise ValueError(f"{setting['code']}: module changed {k} from {call[k]!r} to {out[k]!r}")
    rec = {**setting, "shots": int(out.get("shots", shots)), "seed": int(seed), "config_id": cid}
    for k, v in out.items():
        if k not in rec:
            rec[k] = v
    return rec


def run_setting(func, setting: dict, cfg: dict, spec: dict, cid: str, batch_start: int = 0,
                shots: int = None) -> dict:
    """Run one setting, adding batches if adaptive shots are on. Batches are pooled."""
    n = int(shots or spec.get("shots") or cfg["shots"])
    adaptive = {**cfg["adaptive"], **(spec.get("adaptive") or {})}
    total_shots = total_fail = 0
    seeds, first, batch = [], None, batch_start
    t0 = time.perf_counter()
    while True:
        seed = derive_seed(cfg["base_seed"], setting, batch)
        rec = call_module(func, setting, n, seed, spec.get("options", {}), cid)
        first = first or rec
        seeds.append(seed)
        total_shots += rec["shots"]
        total_fail += int(rec["logical_failures"])
        batch += 1
        if not adaptive.get("enabled"):
            break
        if total_fail >= adaptive["target_failures"] or total_shots >= adaptive["max_shots"]:
            break
        if total_fail > 0:
            need = int(total_shots * adaptive["target_failures"] / total_fail) - total_shots
        else:
            need = 9 * total_shots
        n = max(1, min(need, int(adaptive["max_shots"]) - total_shots))
    rec = dict(first)
    rec.update(shots=total_shots, logical_failures=total_fail, seed=seeds[0])
    if len(seeds) > 1:
        rec["seeds"] = seeds
    rec["wall_time_s"] = round(time.perf_counter() - t0, 3)
    rec["created_at"] = _dt.datetime.now().isoformat(timespec="seconds")
    return rec


def run_code(cfg: dict, code: str, out_dir, append: bool = False, shots: int = None, log=print):
    spec = cfg["codes"][code]
    func = load_function(spec["module"])
    cid = config_id(cfg)
    path = Path(out_dir) / f"{code}.jsonl"
    used = {}
    if append and path.exists():
        for rec, _ in read_jsonl(path):
            used[setting_key(rec)] = used.get(setting_key(rec), 0) + len(record_seeds(rec))
    records = []
    for s in settings_for(cfg, code):
        rec = run_setting(func, s, cfg, spec, cid, batch_start=used.get(setting_key(s), 0), shots=shots)
        errors, _ = validate_record(rec)
        if errors:
            raise ValueError(f"{code} {s}: invalid record: {errors}")
        records.append(rec)
        log(f"  {code:<10} {s['basis']}  r={s['rounds']}  p={s['p']:<6g} "
            f"correction={'on ' if s['correction'] else 'off'}  failures {rec['logical_failures']}/{rec['shots']}")
    write_jsonl(path, records, append=append)
    return path


def run_all(config_path, codes=None, out_dir=None, append=False, shots=None, strict=False, log=print) -> dict:
    """Run every code in the config whose module exists. Returns {code: path or None}."""
    add_import_paths()
    cfg = load_config(config_path)
    out_dir = Path(out_dir or cfg["results_dir"])
    log(f"config {config_path}  id {config_id(cfg)}")
    done = {}
    for code in codes or list(cfg["codes"]):
        if code not in cfg["codes"]:
            raise KeyError(f"code {code!r} is not in the config")
        try:
            done[code] = run_code(cfg, code, out_dir, append=append, shots=shots, log=log)
        except ModuleMissing as exc:
            if strict:
                raise
            log(f"  {code:<10} skipped: {exc} (its owner connects it in the config)")
            done[code] = None
    return done
