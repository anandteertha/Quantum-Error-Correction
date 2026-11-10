"""Command line:  python -m qmem <command> ...

  all CONFIG                run every connected module, then analyze (the one command)
  run CONFIG                run modules only, write results/<code>.jsonl
  analyze FILES...          tables, checks and plots from result files
  validate FILES...         check result files against the shared format
  synthetic CONFIG          placeholder results for Steane and surface (testing only)
  config-id CONFIG          print the shared config id
  expected                  exact expected failure rate for one setting
  check-code                check stabilizers and print the syndrome table (for reviews)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .analysis import analyze
from .config import config_id, grid_keys, load_config
from .reference import expected_failure, steane_round_failure
from .runner import run_all
from .schema import read_jsonl, validate_records, write_jsonl


def _bool(text: str) -> bool:
    if text.lower() in ("on", "true", "1", "yes"):
        return True
    if text.lower() in ("off", "false", "0", "no"):
        return False
    raise argparse.ArgumentTypeError("use on or off")


def cmd_run(a):
    run_all(a.config, codes=a.codes, out_dir=a.out, append=a.append, shots=a.shots, strict=a.strict)


def cmd_all(a):
    cfg = load_config(a.config)
    out_dir = Path(a.out or cfg["results_dir"])
    done = run_all(a.config, codes=a.codes, out_dir=out_dir, shots=a.shots, strict=a.strict)
    files = []
    for code, path in done.items():
        if path:
            files.append(path)
            continue
        existing = out_dir / f"{code}.jsonl"
        if existing.exists():
            print(f"  {code:<10} using existing {existing}")
            files.append(existing)
        elif a.synthetic_fallback:
            from .synthetic import generate

            path = out_dir / "synthetic" / f"{code}.jsonl"
            write_jsonl(path, generate(cfg, codes=[code]))
            print(f"  {code:<10} SYNTHETIC placeholder written to {path}")
            files.append(path)
    if not files:
        sys.exit("no results to analyze")
    result = analyze(files, config_path=a.config, out_dir=a.report or cfg["report_dir"], plots=not a.no_plots)
    sys.exit(1 if result["status"] == "FAIL" else 0)


def cmd_analyze(a):
    result = analyze(a.files, config_path=a.config, out_dir=a.out, method="wilson" if a.wilson else "clopper-pearson",
                     plots=not a.no_plots)
    sys.exit(1 if result["status"] == "FAIL" else 0)


def cmd_validate(a):
    items = []
    for f in a.files:
        items += read_jsonl(f)
    grid = None
    if a.config:
        cfg = load_config(a.config)
        present = {rec.get("code") for rec, _ in items if isinstance(rec, dict)}
        grid = {c: k for c, k in grid_keys(cfg).items() if c in present}
    v = validate_records(items, grid=grid)
    for e in v["errors"]:
        print("ERROR  ", e)
    for w in v["warnings"]:
        print("warning", w)
    for code, keys in v["missing"].items():
        print(f"missing {code}: {len(keys)} settings, first: {keys[0]}")
    print(f"{v['n_records']} records, {len(v['errors'])} errors, {len(v['warnings'])} warnings")
    sys.exit(1 if v["errors"] else 0)


def cmd_synthetic(a):
    from .synthetic import generate

    cfg = load_config(a.config)
    recs = generate(cfg, codes=a.codes)
    write_jsonl(a.out, recs)
    print(f"wrote {len(recs)} synthetic records to {a.out}")


def cmd_config_id(a):
    print(config_id(load_config(a.config)))


def cmd_expected(a):
    for r in a.rounds:
        val = expected_failure(a.code, a.p, r, a.correction, a.weight)
        if val is None:
            print(f"{a.code} r={r}: no exact value (correction off needs --weight; surface with correction has none)")
        else:
            print(f"{a.code} p={a.p:g} r={r} correction={'on' if a.correction else 'off'}: {val:.4e}")
    if a.code == "steane" and a.correction:
        print(f"Steane per-round flip: {steane_round_failure(a.p):.4e}")


def cmd_check_code(a):
    from .review import check_code, format_report, steane_hamming_strings

    if a.stabilizers:
        stabs = [s.strip() for s in a.stabilizers.split(",")]
        lx, lz = a.logical_x, a.logical_z
        if not (lx and lz):
            sys.exit("give --logical-x and --logical-z too")
    else:
        stabs, lx, lz = steane_hamming_strings()
        print("No stabilizers given, using the Steane code in Hamming order.\n")
    result = check_code(stabs, lx, lz)
    print(format_report(result, stabs))
    sys.exit(0 if result["ok"] else 1)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m qmem", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("all", help="run every connected module, then analyze")
    p.add_argument("config")
    p.add_argument("--codes", nargs="+")
    p.add_argument("--shots", type=int, help="override shots per setting")
    p.add_argument("--out", help="results folder (default from config)")
    p.add_argument("--report", help="report folder (default from config)")
    p.add_argument("--strict", action="store_true", help="fail if a module is missing")
    p.add_argument("--synthetic-fallback", action="store_true",
                   help="fill missing codes with synthetic placeholders (pipeline test only)")
    p.add_argument("--no-plots", action="store_true")
    p.set_defaults(func=cmd_all)

    p = sub.add_parser("run", help="run modules and write results/<code>.jsonl")
    p.add_argument("config")
    p.add_argument("--codes", nargs="+")
    p.add_argument("--shots", type=int)
    p.add_argument("--out")
    p.add_argument("--append", action="store_true", help="add a new batch with new seeds to existing files")
    p.add_argument("--strict", action="store_true")
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("analyze", help="tables, checks and plots from result files")
    p.add_argument("files", nargs="+")
    p.add_argument("--config")
    p.add_argument("--out", default="report")
    p.add_argument("--wilson", action="store_true", help="Wilson intervals instead of Clopper-Pearson")
    p.add_argument("--no-plots", action="store_true")
    p.set_defaults(func=cmd_analyze)

    p = sub.add_parser("validate", help="check result files against the shared format")
    p.add_argument("files", nargs="+")
    p.add_argument("--config", help="also report settings missing from the grid")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("synthetic", help="placeholder results for testing")
    p.add_argument("config")
    p.add_argument("--codes", nargs="+", default=["steane", "surface_d3"])
    p.add_argument("--out", default="results/synthetic/placeholders.jsonl")
    p.set_defaults(func=cmd_synthetic)

    p = sub.add_parser("config-id", help="print the shared config id")
    p.add_argument("config")
    p.set_defaults(func=cmd_config_id)

    p = sub.add_parser("expected", help="exact expected failure rate")
    p.add_argument("--code", default="physical", choices=["physical", "steane", "surface_d3"])
    p.add_argument("--p", type=float, required=True)
    p.add_argument("--rounds", type=int, nargs="+", default=[1, 3, 5])
    p.add_argument("--correction", type=_bool, default=True)
    p.add_argument("--weight", type=int, help="readout weight for correction off")
    p.set_defaults(func=cmd_expected)

    p = sub.add_parser("check-code", help="check stabilizers and print the syndrome table")
    p.add_argument("--stabilizers", help="comma separated Pauli strings, e.g. XXXXIII,...")
    p.add_argument("--logical-x")
    p.add_argument("--logical-z")
    p.set_defaults(func=cmd_check_code)

    a = ap.parse_args(argv)
    a.func(a)


if __name__ == "__main__":
    main()
