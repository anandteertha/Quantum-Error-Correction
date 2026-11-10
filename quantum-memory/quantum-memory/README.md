# Quantum memory: runner, physical baseline and analysis

Teng's part of the first half (Steane vs rotated surface code memory, ideal checks,
storage noise on data qubits only). It contains:

* `qmem/baseline.py` the unencoded memory reference, in Stim and in Qiskit Aer
* `qmem/runner.py` config loading, seeds, and the hook where each owner connects a module
* `qmem/stats.py` 95% confidence intervals, also when there are zero failures
* `qmem/analysis.py`, `qmem/plots.py` combined tables, consistency checks, figures
* `qmem/reference.py` exact values used by the checks (physical, correction off, Steane)
* `qmem/review.py` a stabilizer and syndrome table checker for code reviews
* `docs/RESULT_FORMAT.md` the shared result format (to agree on Day 1)
* `results/physical.jsonl` the baseline sweep, `results/sample/` a sample result file

## Setup

    pip install -r requirements.txt

Tested with Python 3.13, stim 1.16.0, pymatching 2.4.0, qiskit 2.6.2, qiskit-aer 0.18.2.

## The one command

From the repo root:

    python -m qmem all configs/first_half.yaml

It runs every module that is connected, uses existing `results/<code>.jsonl` files for
modules that are not on this machine, and writes `report/`:

| file | what |
|---|---|
| `summary.md`, `summary.csv` | logical error rate, 95% interval, per round rate, for every setting |
| `checks.md` | PASS / WARN / FAIL consistency checks (see below) |
| `shots_advice.csv` | where 10,000 shots is not enough, and how many would be |
| `figures/ler_vs_p.png` (+ `.pdf`) | logical error rate vs p, per basis and number of rounds |
| `figures/per_round.png` (+ `.pdf`) | per round rate, shows if 1, 3 and 5 rounds agree |

Before the Steane and surface modules exist, add `--synthetic-fallback` to fill them with
placeholder data. Placeholders are marked everywhere (red subtitle on the plots, a warning in
the tables). Never put them in the report.

## Connecting your module

Put your file in `src/` (for example `src/steane_memory.py`) with a function
`run_setting(setting) -> dict`. The config already points at
`steane_memory:run_setting` and `surface_memory:run_setting`. What goes in and out is in
`docs/RESULT_FORMAT.md`, and `examples/module_template.py` is a template. Each module also
works on its own: run it however you like, write `results/<code>.jsonl` in the shared format,
and check it with

    python -m qmem validate results/surface_d3.jsonl --config configs/first_half.yaml

## Running parts

    python -m qmem run configs/first_half.yaml --codes physical         # baseline sweep only
    python -m qmem run configs/first_half.yaml --codes steane --shots 200000 --append
    python -m qmem analyze results/*.jsonl --config configs/first_half.yaml
    python -m qmem config-id configs/first_half.yaml

`--append` adds a new batch with new seeds; the analysis adds the shots together. For more
shots everywhere, set `adaptive: enabled: true` in the config: each setting then keeps adding
batches until it has `target_failures` failures or reaches `max_shots`.

The baseline also runs in Qiskit Aer (`options: simulator: qiskit-aer` in the config). Both
give the same numbers, which is the check that both simulators use the same noise.

## Statistics

Logical error rate = wrong logical values / shots. Intervals are exact Clopper-Pearson,
two sided, 95%. With zero failures in n shots the upper bound is 1 minus 0.025^(1/n), about
3.7/n, so 10,000 shots with no failure means "below 3.7e-4". Per round rate:
eps = (1 minus (1 minus 2P)^(1/r)) / 2, which turns 1, 3 and 5 rounds into the same scale.
`--wilson` switches to Wilson intervals.

## Consistency checks (report/checks.md)

* format of every record, and settings missing from the config grid
* physical baseline vs (1 minus (1 minus 4p/3)^r) / 2
* correction off vs (1 minus (1 minus 4p/3)^(r w)) / 2, w = `readout_weight`
* Steane with correction vs the exact lookup decoder value
* Z and X bases agree (both codes are symmetric under this noise)
* 1, 3 and 5 rounds agree with one per round rate (true with ideal checks)
* noiseless runs never fail, correction on beats correction off

FAIL means p-value below 0.001 against the expectation, WARN below 0.01. With about 100
tests, one WARN can happen by chance.

## Review tools

    python -m qmem check-code --stabilizers IIIXXXX,IXXIIXX,XIXIXIX,IIIZZZZ,IZZIIZZ,ZIZIZIZ \
        --logical-x XXXXXXX --logical-z ZZZZZZZ
    python -m qmem expected --code steane --p 0.01

See `docs/review_steane_checklist.md`.

## Tests

    python -m pytest

About 20 seconds. Covers the baseline in both simulators against theory, the intervals
(including zero failures), the result format, the review tool, and the full pipeline with
fake modules, including a check that a module using Aer's `depolarizing_error(p)` gets a FAIL.

## Limitations

Ideal checks, so this is data error correction, not circuit level fault tolerance. At
p = 0.001 and 0.003 the encoded memories almost never fail in 10,000 shots, so those points
are upper bounds. Under this noise model Steane and the surface code differ by only about 15%
per round. Telling them apart (95%, power 0.8) takes about 20,000 to 110,000 shots per setting
at p = 0.03, 170,000 to 840,000 at p = 0.01, and millions below that.
