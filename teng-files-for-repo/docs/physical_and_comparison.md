# Teng's physical baseline and comparison: usage

This is my part of the first-half plan: the unencoded (physical) memory, the statistics, and
one command that compares the physical qubit, Anand's Steane memory and Dimitri's surface code.
The code is in `src/qmem`. It only reads `data/steane` and `data/surface`, it never changes them.

## Install and run

From the repository root (PowerShell, like the other two guides):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e '.[test]' -r requirements-surface.txt -r requirements-analysis.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m qmem.run_physical --config configs/physical_sweep.json --output data/physical
.\.venv\Scripts\python.exe -m qmem compare
```

On macOS or Linux use `.venv/bin/python`. The physical sweep takes a few seconds. `compare`
reads `data/physical`, `data/steane` and `data/surface` and writes `report/comparison/`:

| file | what is in it |
|---|---|
| `summary.md`, `summary.csv` | failures / shots, rate and 95% interval for all 120 settings, resources |
| `checks.md` | consistency checks, PASS / WARN / FAIL |
| `shots_advice.csv` | where 10,000 shots is not enough, and about how many would be |
| `figures/ler_vs_p.png` and `.pdf` | logical error rate vs p, both bases, 1 / 3 / 5 rounds |
| `figures/per_round.png` and `.pdf` | per round rate, shows that 1, 3 and 5 rounds agree |

The exit code is 1 if any check fails, so it can also run in a script.

## Physical sweep

One qubit is prepared in |0> (Z basis) or |+> (X basis), gets the agreed channel once per
round (I = 1-p, X = Y = Z = p/3), and is measured in the same basis. X and Y flip a Z readout,
Z and Y flip an X readout, so the expected failure rate is (1 - (1 - 4p/3)^r) / 2 in both bases.

`configs/physical_sweep.json` uses the same grid, shots and base seed as the other two sweeps.
There is nothing to correct, so `correction_modes` is `[false]` and there are 24 settings.
Seeds follow the same rule as `run_steane` and `run_surface`: base seed plus the index in grid
order (bases, rounds, p, correction), so the seeds are 569 to 592. `--shots`, `--seed` and
`--simulator qiskit-aer` override the defaults. Stim is the default; both simulators give the
same numbers (tested), which also confirms that both use the same noise.

The records in `data/physical/results.jsonl` have the same fields as the Steane and surface
records, so the three folders can be read the same way. Differences:

| field | value |
|---|---|
| `protocol`, `code` | `physical-memory-v1`, `physical_qubit` |
| `correction`, `logical_support` | always `false`, `["q0"]` |
| `qubit_count`, `data_qubit_count`, `ancilla_qubit_count` | 1, 1, 0 |
| `expected_failure_rate` | the formula above, for reference only |

## Statistics

* Logical error rate = failures / shots. Every shot counts, there is no postselection.
* Intervals are two-sided 95% Wilson, the same as the Steane and surface records. With zero
  failures the lower bound is exactly 0 and the upper bound is about 3.84/n (0.000384 for
  0/10,000). With all shots failing the upper bound is exactly 1. `compare --exact` uses
  Clopper-Pearson instead.
* All intervals and tests are pointwise, one setting at a time. They are not a band for the
  whole grid.
* Per round rate: eps from P = (1 - (1 - 2 eps)^r) / 2. With ideal checks every round is
  independent, so 1, 3 and 5 rounds should give the same eps.

## What `compare` checks

* every record is complete, `shots == accepted_shots`, the noise model string is the agreed
  one, and every setting in the three sweep files has a result
* physical baseline vs (1 - (1 - 4p/3)^r) / 2
* correction off vs (1 - (1 - 4p/3)^(r w)) / 2, where w is the weight of the logical operator
  that is read: 7 for Steane (all seven data qubits), 3 for the surface code (D0 D1 D2 or
  D0 D3 D6), 1 for the physical qubit
* Steane with correction vs the exact lookup decoder value (the same failure pattern counts
  a = [0, 0, 21, 7, 28, 0, 7, 1] as in Anand's guide)
* Z and X bases agree, and 1, 3 and 5 rounds agree with one per round rate
* correction on is lower than correction off

A check is FAIL when a p-value is below 0.001/m and WARN below 0.01/m, where m is the number
of settings in that check (Bonferroni). `checks.md` also gives the smallest p-value of each check.

Because the readout weights differ, the correction off rates are only compared with their own
formula, never between codes. The Steane vs surface comparison uses correction on only.

## More shots

Run your own sweep again with more shots and a new base seed into a new folder, then give all
folders to `compare`. Records of the same setting are added together if their seeds are
different, and rejected if a seed repeats (that would be the same sample twice):

```powershell
.\.venv\Scripts\python.exe -m qmem compare data/physical data/steane data/steane_more data/surface
```

## Other commands

```powershell
.\.venv\Scripts\python.exe -m qmem expected --code steane --p 0.01
.\.venv\Scripts\python.exe -m qmem check-code --stabilizers ZZZZIII,ZZIIZZI,ZIZIZIZ,XXXXIII,XXIIXXI,XIXIXIX --logical-x XXXXXXX --logical-z ZZZZZZZ
```

`expected` prints the exact rate for one setting. `check-code` checks a list of stabilizers
(they commute, are independent, the logicals are right, the distance) and prints the syndrome
table in the same qubit order. The example above is the Steane layout from Anand's guide, qubit 0
first. `src/qmem/runner.py` is a general runner for plug-in modules; the sweeps in `data/` do not
use it.

## Limits

Ideal checks and storage noise only, so this is data error correction, not circuit level fault
tolerance. At p = 0.001 and 0.003 the encoded memories almost never fail in 10,000 shots, so
those points are upper bounds. Under this noise model Steane and the surface code are only about
14% apart per round, so telling them apart needs about 25,000 to 110,000 shots per setting at
p = 0.03 and 170,000 to 840,000 at p = 0.01.
