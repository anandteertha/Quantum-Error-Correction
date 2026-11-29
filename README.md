# Logical memory under ideal error correction

CSC/ECE 569, Fall 2026, Group 4: Anandteertha Rao, Dimitri Montgomery, Teng Wang

We compare three ways to store one qubit under the same noise:

- a physical qubit, with no protection;
- the Steane [[7,1,3]] code;
- a distance-3 rotated surface code.

In each round, every data qubit gets an X, Y or Z error with probability p/3 each. The checks, resets and readout are perfect. Both codes are run in the Z and X bases, with correction on and off.

| | |
|:--|:--|
| Final report | [report3.pdf](report3.pdf) |
| Slides | [project.pptx](project.pptx) |
| Demo notebook | [notebooks/quantum_memory_demo.ipynb](notebooks/quantum_memory_demo.ipynb) |
| HW5 report | [report2.pdf](report2.pdf) |
| HW4 proposal (earlier scope) | [project_group4.pdf](project_group4.pdf) |

## Requirements

- Python 3.11 or newer, and git.
- Python packages, pinned in [pyproject.toml](pyproject.toml), [requirements-surface.txt](requirements-surface.txt), [requirements-analysis.txt](requirements-analysis.txt) and [requirements-notebook.txt](requirements-notebook.txt):
  - [Qiskit](https://github.com/Qiskit/qiskit) and [Qiskit Aer](https://github.com/Qiskit/qiskit-aer): Steane code
  - [Stim](https://github.com/quantumlib/Stim) and [PyMatching](https://github.com/oscarhiggott/PyMatching): surface code and physical qubit
  - [matplotlib](https://matplotlib.org): figures
  - [pytest](https://pytest.org): tests
  - [JupyterLab](https://jupyter.org): the notebook

Pandoc and XeLaTeX are needed only to rebuild the report PDF. `python-pptx`,
pinned in [requirements-slides.txt](requirements-slides.txt), is needed only
to rebuild the PowerPoint deck.

## Install

macOS or Linux:

```bash
git clone https://github.com/twang48_ncstate/quantum-error-detection.git
cd quantum-error-detection
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[test]" -r requirements-surface.txt -r requirements-analysis.txt -r requirements-notebook.txt
```

Windows (PowerShell): use the same commands, but create the environment with `python -m venv .venv` and activate it with `.\.venv\Scripts\Activate.ps1`.

There is nothing to compile; the `pip install` step is the build. All paths are relative to the repository folder, so nothing depends on your user name or where you clone it.

## Test

```bash
pytest -q
```

Expected result: `487 passed`. Runtime depends on the machine; the full suite
took about 85 seconds in the final check.

## Run the demo

```bash
jupyter lab notebooks/quantum_memory_demo.ipynb
```

Run all cells. Allow a few minutes: the notebook runs live examples of all three
memories, single-error tests, the full saved comparison, the test suite, and the
open problems. Its saved outputs also make it readable without running it.
Small live samples may have different exact counts on other simulator builds;
the report's main results come from the checked-in `data/` records.

## Reproduce the results

Each sweep runs every setting (both bases; 1, 3 and 5 rounds; p = 0.001, 0.003, 0.01, 0.03; correction on and off) with 10,000 shots. Writing to `tmp/` keeps the checked-in results in `data/` unchanged.

```bash
python -m qmem.run_physical --config configs/physical_sweep.json --output tmp/physical
python -m quantum_memory.run_steane --config configs/steane_sweep.json --output tmp/steane
python -m quantum_memory.run_surface --config configs/surface_sweep.json --output tmp/surface
python -m qmem compare tmp/physical tmp/steane tmp/surface --output tmp/comparison
```

`python -m qmem compare` with no arguments rebuilds [report/comparison/](report/comparison/) from the saved results in `data/`.

To rebuild the final report and slides after changing their sources:

```bash
pip install -r requirements-slides.txt
python scripts/build_report.py report3
python slides/build_slides.py
```

The report build also requires `pandoc` and `xelatex` on `PATH`.
The earlier HW5 PDF can be rebuilt with `python scripts/build_report.py report2`.

## Repository layout

| Path | What it holds |
|:--|:--|
| `src/quantum_memory/steane.py`, `run_steane.py` | Steane code memory and sweep (Qiskit Aer) |
| `src/quantum_memory/surface.py`, `run_surface.py` | Surface code memory and sweep (Stim, PyMatching) |
| `src/qmem/` | Physical qubit, result checks, statistics, comparison, figures |
| `tests/` | All tests |
| `notebooks/` | Demo notebook |
| `configs/` | Experiment settings |
| `data/` | Saved results, raw counts and audits |
| `report/` | Editable report sources, comparison table and figures, method notes |
| `slides/` | Editable presentation build script |
| `docs/` | Usage guide for each module |

## Who did what

- **Anandteertha Rao:** Steane code memory, lookup decoder, tests and sweep; final report and presentation assembly.
- **Dimitri Montgomery:** surface code memory, PyMatching decoder, tests and sweep; demo notebook and README.
- **Teng Wang:** physical qubit baseline, shared analysis (`qmem`), statistics, comparison checks and figures.
