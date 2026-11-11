# Logical memory under ideal error correction

CSC/ECE 569, Fall 2026 · Group 4

Team: Anandteertha Rao, Dimitri Montgomery, Teng Wang

This project compares a physical qubit, the seven-data-qubit
Steane code, and a distance-three rotated surface code under independent
storage Pauli noise. Both encoded memories are measured in the logical Z and
X bases, with correction on and off. Checking, preparation, reset and readout
are ideal, so the results demonstrate data-error correction under the stated
model rather than circuit-level fault tolerance.

The [technical report](report/technical_report.pdf) has an
[editable source](report/technical_report.md) and an
[evidence map](report/evidence_map.md). See the
[submission checklist](report/submission_checklist.md) for the remaining team
review. The older [[4,2,2]] [HW4 proposal](project_group4.pdf) describes a
different project scope.

## Reproduce the checks and comparison

Python 3.11 or newer is required. From the repository root, on PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e '.[test]' -r requirements-surface.txt -r requirements-analysis.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m qmem compare
```

On macOS or Linux, use `.venv/bin/python` for the last three commands.
The comparison command reads the checked-in results and regenerates the
[table](report/comparison/summary.md), [consistency checks](report/comparison/checks.md),
[shot planning](report/comparison/shots_advice.csv), and [figures](report/comparison/figures/ler_vs_p.pdf).
The saved comparison contains 120 records, 10,000 shots per record, and no
postselection. Its checked-in checks report 9 passes, 0 warnings, 0 failures;
the full local test suite passed 487 tests on November 10, 2026.

To rebuild the report PDF after editing its Markdown or regenerating figures,
install Pandoc and XeLaTeX, then run:

```powershell
.\.venv\Scripts\python.exe scripts/build_report.py
```

## Repository contents

| Path | Purpose |
|:--|:--|
| `src/quantum_memory/steane.py`, `run_steane.py` | Qiskit Aer Steane memory and sweep |
| `src/quantum_memory/surface.py`, `run_surface.py` | Stim/PyMatching surface memory and sweep |
| `src/qmem/` | Physical reference, result validation, statistics, and comparison |
| `configs/` | Three documented experiment grids |
| `data/` | Saved per-setting records, raw coded-memory counts, and audits |
| `report/comparison/` | Combined table, checks, shot estimates, and reproducible figures |
| `report/` | Joint report, individual method/findings notes, evidence and review records |
| `tests/` | Circuit, decoder, baseline, schema, statistics, and integration tests |

The Steane and surface sweeps each have 48 settings and 480,000 shots;
the physical sweep has 24 settings and 240,000 shots. Their run commands
and output conventions are in [Steane integration](docs/steane_integration.md),
[surface integration](docs/surface_integration.md), and
[physical comparison](docs/physical_and_comparison.md). Run a new sweep into
a new output directory to preserve the checked-in evidence. The source
records include seeds, simulator versions, configuration IDs, failure counts,
pointwise 95% Wilson intervals, and circuit resource counts.

The report remains a draft until the three members verify its claims,
references, and course submission requirements.
