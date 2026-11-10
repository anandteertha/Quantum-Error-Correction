"""Synthetic result files, so the runner, analysis and plots can be built and
tested before the Steane and surface modules exist.

Every record is marked synthetic=true and simulator="synthetic". The analysis
puts a warning on any report that contains them. Never use them for results.
"""

from __future__ import annotations

import numpy as np

from .config import config_id, derive_seed, settings_for
from .reference import multi_round, physical_failure, steane_failure, uncorrected_failure

# Failing X patterns by weight (0..9) for the d=3 rotated surface code with one
# MWPM tie-breaking (PyMatching 2.4 on Stim's generated circuit). Only used to
# make placeholders look realistic. Ties can break differently in Dimitri's
# setup, so this is not a reference to test his module against.
_SURFACE_D3_COUNTS = (0, 0, 18, 56, 57, 69, 28, 18, 9, 1)

QUBITS = {"physical": (1, 0), "steane": (7, 6), "surface_d3": (9, 8)}


def _surface_round_failure(p: float) -> float:
    q = 2 * p / 3
    return sum(c * q**w * (1 - q) ** (9 - w) for w, c in enumerate(_SURFACE_D3_COUNTS))


def synthetic_rate(code: str, rounds: int, p: float, correction: bool, readout_weight: int = 3) -> float:
    if code == "physical":
        return physical_failure(p, rounds)
    if not correction:
        return uncorrected_failure(p, rounds, readout_weight)
    if code == "steane":
        return steane_failure(p, rounds)
    if code == "surface_d3":
        return multi_round(_surface_round_failure(p), rounds)
    raise ValueError(f"no synthetic model for code {code!r}")


def generate(cfg: dict, codes=("steane", "surface_d3"), shots=None) -> list:
    cid = config_id(cfg)
    records = []
    for code in codes:
        if code not in cfg["codes"]:
            continue
        n = int(shots or cfg["codes"][code].get("shots") or cfg["shots"])
        for s in settings_for(cfg, code):
            seed = derive_seed(cfg["base_seed"], s, batch=0)
            rng = np.random.default_rng(seed)
            rate = synthetic_rate(code, s["rounds"], s["p"], s["correction"])
            data_q, check_q = QUBITS.get(code, (1, 0))
            records.append({
                **s,
                "shots": n,
                "logical_failures": int(rng.binomial(n, rate)),
                "seed": seed,
                "simulator": "synthetic",
                "simulator_version": "none",
                "config_id": cid,
                "num_data_qubits": data_q,
                "num_check_qubits": check_q,
                "gate_counts": {},
                "decoder": "none" if not s["correction"] else ("lookup" if code == "steane" else "pymatching"),
                "readout_weight": 3 if code != "physical" else 1,
                "synthetic": True,
                "notes": "placeholder, not real data",
            })
    return records
