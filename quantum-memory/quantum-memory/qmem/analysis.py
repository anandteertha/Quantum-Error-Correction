"""Combine result files, run consistency checks, write tables.

    report/summary.csv        one row per setting (pooled over seeds)
    report/summary.md         the same as readable tables for the report
    report/checks.md          PASS / WARN / FAIL consistency checks
    report/shots_advice.csv   where more shots would make a comparison useful
    report/figures/           plots (see plots.py)
"""

from __future__ import annotations

import csv
import math
from collections import defaultdict
from pathlib import Path

from scipy.optimize import minimize_scalar

from . import KNOWN_CODES
from .config import grid_keys, load_config
from .reference import expected_failure, multi_round, physical_failure
from .schema import is_synthetic, read_jsonl, record_seeds, setting_key, validate_records
from .stats import (binomial_pvalue, interval, per_round_interval, shots_for_relative_halfwidth,
                    shots_to_separate, two_sample_pvalue)

LABELS = {"physical": "Physical qubit", "steane": "Steane [[7,1,3]]", "surface_d3": "Surface d=3 [[9,1,3]]"}
FAIL_P, WARN_P = 1e-3, 1e-2


def code_order(code: str):
    return (KNOWN_CODES.index(code), code) if code in KNOWN_CODES else (len(KNOWN_CODES), code)


def load(paths) -> list:
    items = []
    for path in paths:
        items += read_jsonl(path)
    return items


def pool(items) -> dict:
    """Pool valid records with the same setting (different seeds) into one."""
    groups = defaultdict(list)
    for rec, src in items:
        groups[setting_key(rec)].append((rec, src))
    pooled = {}
    for key, group in groups.items():
        recs = [r for r, _ in group]
        first = recs[0]
        weights = {r.get("readout_weight") for r in recs if r.get("readout_weight") is not None}
        pooled[key] = {
            "code": key[0], "basis": key[1], "rounds": key[2], "p": key[3], "correction": key[4],
            "shots": sum(int(r["shots"]) for r in recs),
            "failures": sum(int(r["logical_failures"]) for r in recs),
            "n_records": len(recs),
            "seeds": [s for r in recs for s in record_seeds(r)],
            "simulator": "+".join(sorted({r["simulator"] for r in recs})),
            "simulator_version": "+".join(sorted({r["simulator_version"] for r in recs})),
            "config_ids": sorted({r["config_id"] for r in recs}),
            "synthetic": any(is_synthetic(r) for r in recs),
            "num_data_qubits": first["num_data_qubits"],
            "num_check_qubits": first["num_check_qubits"],
            "gate_total": sum(first["gate_counts"].values()),
            "readout_weight": weights.pop() if len(weights) == 1 else None,
            "readout_weight_conflict": len(weights) > 0,
            "decoder": first.get("decoder", ""),
            "sources": [src for _, src in group],
        }
    return pooled


def summarize(pooled: dict, conf: float = 0.95, method: str = "clopper-pearson") -> list:
    rows = []
    for key in sorted(pooled, key=lambda k: (code_order(k[0]), k[1], k[2], k[3], not k[4])):
        s = pooled[key]
        k, n, r = s["failures"], s["shots"], s["rounds"]
        lo, hi = interval(k, n, conf, method)
        eps, eps_lo, eps_hi = per_round_interval(k, n, r, conf, method)
        phys = physical_failure(s["p"], r)
        exp = expected_failure(s["code"], s["p"], r, s["correction"], s["readout_weight"])
        rows.append({
            "code": s["code"], "basis": s["basis"], "rounds": r, "p": s["p"],
            "correction": "on" if s["correction"] else "off",
            "shots": n, "failures": k, "rate": k / n, "ci_low": lo, "ci_high": hi,
            "per_round": eps, "per_round_low": eps_lo, "per_round_high": eps_hi,
            "expected": exp, "physical_theory": phys,
            "ratio_to_physical": (k / n) / phys if phys > 0 else None,
            "zero_failures": k == 0,
            "qubits": s["num_data_qubits"] + s["num_check_qubits"],
            "num_data_qubits": s["num_data_qubits"], "num_check_qubits": s["num_check_qubits"],
            "gate_total": s["gate_total"], "readout_weight": s["readout_weight"],
            "decoder": s["decoder"], "simulator": s["simulator"],
            "simulator_version": s["simulator_version"], "synthetic": s["synthetic"],
            "n_records": s["n_records"],
        })
    return rows


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------

def _status(pvalue: float) -> str:
    return "FAIL" if pvalue < FAIL_P else "WARN" if pvalue < WARN_P else "PASS"


def _worst(statuses) -> str:
    statuses = list(statuses)
    for s in ("FAIL", "WARN", "PASS"):
        if s in statuses:
            return s
    return "SKIP"


def _setting_text(s) -> str:
    return f"{s['code']} {s['basis']} r={s['rounds']} p={s['p']:g} correction={'on' if s['correction'] else 'off'}"


def fit_per_round(points) -> float:
    """MLE of a common per-round flip eps from [(rounds, failures, shots), ...]."""
    if sum(k for _, k, _ in points) == 0:
        return 0.0

    def nll(eps):
        total = 0.0
        for r, k, n in points:
            P = min(max(multi_round(eps, r), 1e-300), 1 - 1e-16)
            total -= k * math.log(P) + (n - k) * math.log(1 - P)
        return total

    return float(minimize_scalar(nll, bounds=(1e-12, 0.5 - 1e-9), method="bounded").x)


def run_checks(pooled: dict, validation: dict = None) -> list:
    checks = []

    def add(name, status, detail, lines=()):
        checks.append({"check": name, "status": status, "detail": detail, "lines": list(lines)})

    if validation is not None:
        e, w = validation["errors"], validation["warnings"]
        grouped = defaultdict(list)  # the same warning on many lines is shown once with a count
        for msg in w:
            src, _, text = msg.partition(": ")
            grouped[text or src].append(src)
        w_lines = [f"warning: {text} ({len(srcs)} records, e.g. {', '.join(srcs[:3])})" for text, srcs in grouped.items()]
        add("Result format", "FAIL" if e else ("WARN" if w else "PASS"),
            f"{validation['n_records']} records, {len(e)} errors, {len(w)} warnings", e + w_lines)
        missing = validation.get("missing") or {}
        if missing:
            add("Coverage of the config grid", "WARN",
                "; ".join(f"{c}: {len(v)} settings missing" for c, v in missing.items()),
                [f"{c}: {k}" for c, ks in missing.items() for k in ks[:50]])
        elif validation.get("grid_checked"):
            add("Coverage of the config grid", "PASS", "every configured setting has results")

    synth = [s for s in pooled.values() if s["synthetic"]]
    if synth:
        add("Synthetic data", "WARN",
            f"{len(synth)} settings are synthetic placeholders. Do not use this report for results.")

    zero_p = [s for s in pooled.values() if s["p"] == 0]
    if zero_p:
        bad = [s for s in zero_p if s["failures"] > 0]
        add("Noiseless runs never fail", "FAIL" if bad else "PASS",
            f"{len(zero_p)} settings at p = 0, {len(bad)} with failures", [_setting_text(s) for s in bad])

    conflicts = [s for s in pooled.values() if s["readout_weight_conflict"]]
    if conflicts:
        add("Readout weight is consistent", "FAIL", "records of one setting report different readout_weight",
            [_setting_text(s) for s in conflicts])

    # Observed vs exact expectation, grouped by kind.
    groups = defaultdict(list)
    for s in pooled.values():
        exp = expected_failure(s["code"], s["p"], s["rounds"], s["correction"], s["readout_weight"])
        if exp is None:
            continue
        if s["code"] == "physical":
            kind = "Physical baseline matches (1 - (1 - 4p/3)^r) / 2"
        elif not s["correction"]:
            kind = "Correction off matches (1 - (1 - 4p/3)^(r w)) / 2"
        else:
            kind = "Steane matches the exact lookup decoder value"
        pv = binomial_pvalue(s["failures"], s["shots"], exp)
        groups[kind].append((s, exp, pv))
    for kind, items in groups.items():
        lines = [f"{_status(pv)}  {_setting_text(s)}: {s['failures']}/{s['shots']} observed, "
                 f"{exp * s['shots']:.1f} expected, p-value {pv:.2g}"
                 for s, exp, pv in items if _status(pv) != "PASS"]
        add(kind, _worst(_status(pv) for _, _, pv in items),
            f"{len(items)} settings tested, {len(lines)} flagged (FAIL if p-value < {FAIL_P:g})", lines)

    # Same code, same everything, two bases: should agree for both codes under this noise.
    by_basis = defaultdict(dict)
    for s in pooled.values():
        by_basis[(s["code"], s["rounds"], s["p"], s["correction"])][s["basis"]] = s
    pairs, lines = [], []
    for key, d in by_basis.items():
        if "Z" in d and "X" in d:
            pv = two_sample_pvalue(d["Z"]["failures"], d["Z"]["shots"], d["X"]["failures"], d["X"]["shots"])
            pairs.append(pv)
            if _status(pv) != "PASS":
                lines.append(f"{_status(pv)}  {key[0]} r={key[1]} p={key[2]:g} correction={'on' if key[3] else 'off'}: "
                             f"Z {d['Z']['failures']}/{d['Z']['shots']} vs X {d['X']['failures']}/{d['X']['shots']}, p-value {pv:.2g}")
    if pairs:
        add("Z and X bases agree (both codes are symmetric under this noise)", _worst(map(_status, pairs)),
            f"{len(pairs)} pairs tested, {len(lines)} flagged", lines)

    # With ideal checks every round is independent: P(r) = (1 - (1 - 2 eps)^r) / 2.
    by_series = defaultdict(list)
    for s in pooled.values():
        if s["correction"] and s["code"] != "physical":
            by_series[(s["code"], s["basis"], s["p"])].append(s)
    tested, lines, statuses = 0, [], []
    for (code, basis, p), items in by_series.items():
        if len(items) < 2:
            continue
        pts = [(s["rounds"], s["failures"], s["shots"]) for s in items]
        eps = fit_per_round(pts)
        for s in items:
            pv = binomial_pvalue(s["failures"], s["shots"], multi_round(eps, s["rounds"]))
            tested += 1
            statuses.append(_status(pv))
            if _status(pv) != "PASS":
                lines.append(f"{_status(pv)}  {_setting_text(s)}: {s['failures']}/{s['shots']} vs "
                             f"{multi_round(eps, s['rounds']) * s['shots']:.1f} from the common per-round fit, p-value {pv:.2g}")
    if tested:
        add("Rounds are consistent with one per-round rate", _worst(statuses),
            f"{tested} settings tested, {len(lines)} flagged", lines)

    # Correction on vs off, and encoded (on) vs physical theory. Informational.
    on_off = defaultdict(dict)
    for s in pooled.values():
        if s["code"] != "physical":
            on_off[(s["code"], s["basis"], s["rounds"], s["p"])][s["correction"]] = s
    better = worse = 0
    lines = []
    for key, d in on_off.items():
        if True in d and False in d:
            a, b = d[True], d[False]
            pv = two_sample_pvalue(a["failures"], a["shots"], b["failures"], b["shots"])
            if pv < 0.05 and a["failures"] / a["shots"] < b["failures"] / b["shots"]:
                better += 1
            elif pv < 0.05:
                worse += 1
                lines.append(f"correction made it worse: {key}")
    if better or worse:
        add("Correction on beats correction off", "WARN" if worse else "PASS",
            f"on is significantly lower in {better} settings, higher in {worse}", lines)
    return checks


# ---------------------------------------------------------------------------
# Advice on shots
# ---------------------------------------------------------------------------

def shots_advice(rows: list, rel: float = 0.2) -> list:
    out = []
    on_rows = {(r["code"], r["basis"], r["rounds"], r["p"]): r for r in rows if r["correction"] == "on"}
    for r in rows:
        if r["code"] == "physical" or r["correction"] != "on" or r["p"] == 0:
            continue
        if r["failures"] == 0:
            ref = r["expected"] or r["ci_high"]
            need = math.ceil(10 / ref)
            note = (f"no failures, rate below {r['ci_high']:.1e}; about {need:,} shots to see ~10 failures"
                    + (" (from the exact expectation)" if r["expected"] else " (from the upper bound, so likely more)"))
        else:
            need = shots_for_relative_halfwidth(r["expected"] or r["rate"], rel)
            note = f"about {need:,} shots for a +/-{int(rel * 100)}% interval" + (
                " (from the exact expectation)" if r["expected"] else "")
        sep = ""
        if r["code"] == "steane":
            other = on_rows.get(("surface_d3", r["basis"], r["rounds"], r["p"]))
            if other and r["failures"] and other["failures"] and r["rate"] != other["rate"]:
                n_sep = shots_to_separate(r["rate"], other["rate"])
                sep = f"{n_sep:,}"
        out.append({"code": r["code"], "basis": r["basis"], "rounds": r["rounds"], "p": r["p"],
                    "shots_now": r["shots"], "failures_now": r["failures"],
                    "shots_suggested": need if need > r["shots"] else r["shots"],
                    "shots_to_separate_steane_vs_surface": sep, "note": note})
    return out


def code_comparison(rows: list) -> list:
    """Steane vs surface at each setting with correction on."""
    on = {(r["code"], r["basis"], r["rounds"], r["p"]): r for r in rows if r["correction"] == "on"}
    out = []
    for (code, basis, rounds, p), a in sorted(on.items()):
        if code != "steane" or p == 0:
            continue
        b = on.get(("surface_d3", basis, rounds, p))
        if not b:
            continue
        pv = two_sample_pvalue(a["failures"], a["shots"], b["failures"], b["shots"])
        out.append({"basis": basis, "rounds": rounds, "p": p, "steane": a["rate"], "surface": b["rate"],
                    "pvalue": pv, "distinguishable": pv < 0.05})
    return out


# ---------------------------------------------------------------------------
# Writing
# ---------------------------------------------------------------------------

def _fmt_rate(r) -> str:
    if r["failures"] == 0:
        return f"0 (< {r['ci_high']:.1e})"
    return f"{r['rate']:.2e} [{r['ci_low']:.1e}, {r['ci_high']:.1e}]"


def write_csv(path, rows) -> None:
    if not rows:
        Path(path).write_text("")
        return
    with Path(path).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def write_summary_md(path, rows, comparison, conf, method, synthetic: bool) -> None:
    codes = sorted({r["code"] for r in rows}, key=code_order)
    cols = [(c, corr) for c in codes for corr in (("off",) if c == "physical" else ("on", "off"))
            if any(r["code"] == c and r["correction"] == corr for r in rows)]
    idx = {(r["code"], r["correction"], r["basis"], r["rounds"], r["p"]): r for r in rows}
    lines = ["# Logical error rate", ""]
    if synthetic:
        lines += ["**Contains synthetic placeholder data. Not for the report.**", ""]
    method_name = {"clopper-pearson": "Clopper-Pearson", "wilson": "Wilson"}.get(method, method)
    lines += [f"Rate = wrong logical values / shots. Brackets: {int(conf * 100)}% {method_name} interval. "
              "A zero means no failures and shows the upper bound.", ""]
    for basis in ("Z", "X"):
        keys = sorted({(r["rounds"], r["p"]) for r in rows if r["basis"] == basis})
        if not keys:
            continue
        title = "|0>_L, read Z_L" if basis == "Z" else "|+>_L, read X_L"
        head = ["rounds", "p"] + [f"{LABELS.get(c, c)}" + ("" if c == "physical" else f", correction {corr}") for c, corr in cols]
        lines += [f"## Basis {basis} ({title})", "", "| " + " | ".join(head) + " |",
                  "|" + "---|" * len(head)]
        for rounds, p in keys:
            cells = [str(rounds), f"{p:g}"]
            for c, corr in cols:
                r = idx.get((c, corr, basis, rounds, p))
                cells.append(_fmt_rate(r) if r else "")
            lines.append("| " + " | ".join(cells) + " |")
        lines.append("")
    qubits = sorted({(r["code"], r["num_data_qubits"], r["num_check_qubits"], r["gate_total"], r["rounds"])
                     for r in rows if r["correction"] == "on" or r["code"] == "physical"}, key=lambda t: (code_order(t[0]), t[4]))
    if qubits:
        lines += ["## Resources", "", "| code | rounds | data qubits | check qubits | noiseless operations |",
                  "|---|---|---|---|---|"]
        lines += [f"| {LABELS.get(c, c)} | {r} | {d} | {k} | {g} |" for c, d, k, g, r in qubits]
        lines.append("")
    if comparison:
        n_dist = sum(c["distinguishable"] for c in comparison)
        lines += ["## Steane vs surface (correction on)", "",
                  f"Different at the 5% level in {n_dist} of {len(comparison)} settings (Fisher exact test).", ""]
    Path(path).write_text("\n".join(lines))


def write_checks_md(path, checks) -> None:
    lines = ["# Consistency checks", ""]
    counts = {s: sum(c["status"] == s for c in checks) for s in ("PASS", "WARN", "FAIL")}
    lines += [f"{counts['PASS']} pass, {counts['WARN']} warn, {counts['FAIL']} fail.", ""]
    for c in checks:
        lines += [f"## [{c['status']}] {c['check']}", "", c["detail"], ""]
        lines += [f"    {ln}" for ln in c["lines"][:60]]
        if len(c["lines"]) > 60:
            lines.append(f"    ... {len(c['lines']) - 60} more")
        if c["lines"]:
            lines.append("")
    Path(path).write_text("\n".join(lines))


def analyze(paths, config_path=None, out_dir="report", conf: float = 0.95, method: str = "clopper-pearson",
            plots: bool = True, log=print) -> dict:
    paths = [Path(p) for p in paths]
    if not paths:
        raise ValueError("no result files given")
    items = load(paths)
    grid = None
    if config_path:
        cfg = load_config(config_path)
        present = {rec["code"] for rec, _ in items if isinstance(rec, dict) and "code" in rec}
        grid = {c: keys for c, keys in grid_keys(cfg).items() if c in present}
    validation = validate_records(items, grid=grid)
    validation["grid_checked"] = grid is not None
    good = [(rec, src) for rec, src in items
            if not any(e.startswith(f"{src}:") for e in validation["errors"])]
    pooled = pool(good)
    rows = summarize(pooled, conf, method)
    checks = run_checks(pooled, validation)
    advice = shots_advice(rows)
    comparison = code_comparison(rows)
    synthetic = any(r["synthetic"] for r in rows)

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "summary.csv", rows)
    write_csv(out / "shots_advice.csv", advice)
    write_summary_md(out / "summary.md", rows, comparison, conf, method, synthetic)
    write_checks_md(out / "checks.md", checks)
    figures = []
    if plots and rows:
        from .plots import make_all

        figures = make_all(rows, out / "figures", synthetic=synthetic)
    status = _worst(c["status"] for c in checks)
    log(f"analyzed {len(items)} records from {len(paths)} files -> {out}/  (checks: {status})")
    for c in checks:
        if c["status"] != "PASS":
            log(f"  [{c['status']}] {c['check']}: {c['detail']}")
    return {"rows": rows, "checks": checks, "advice": advice, "comparison": comparison,
            "figures": figures, "status": status, "validation": validation}
