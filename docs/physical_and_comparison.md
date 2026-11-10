# Physical baseline and comparison (Teng)

This is my part: the physical (unencoded) memory and the code that puts the three results
together. It reads `data/steane` and `data/surface` but does not change them.

## How to run

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e '.[test]' -r requirements-surface.txt -r requirements-analysis.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m qmem.run_physical --config configs/physical_sweep.json --output data/physical
.\.venv\Scripts\python.exe -m qmem compare
```

On Mac or Linux use `.venv/bin/python`. The physical sweep only takes a few seconds.
`compare` writes everything to `report/comparison`:

* `summary.md` and `summary.csv` with failures, shots, rate and 95% interval for every setting
* `checks.md` with the consistency checks
* `shots_advice.csv` with how many shots a setting would need
* `figures/` with the `ler_vs_p` and `per_round` plots (png and pdf)

If a check fails, `compare` exits with code 1.

## Physical sweep

One qubit starts in |0> (Z basis) or |+> (X basis). Each round it gets X, Y or Z with
probability p/3 each, and at the end we measure it in the same basis. X and Y flip a Z readout
and Z and Y flip an X readout, so the expected failure rate is (1 - (1 - 4p/3)^r) / 2 in both bases.

`configs/physical_sweep.json` has the same grid, shots and base seed as the Steane and surface
sweeps. There is nothing to correct, so `correction_modes` is `[false]` and there are 24 settings.
The seed is the base seed plus the index in grid order, like in `run_steane` and `run_surface`,
so the seeds are 569 to 592. Stim is the default. With `--simulator qiskit-aer` it runs in
Qiskit Aer, and the tests check that both give the same rates.

The records in `data/physical/results.jsonl` have the same fields as the Steane and surface
records. The code is `physical_qubit`, there is 1 data qubit and no ancilla, and
`expected_failure_rate` has the value from the formula.

## Statistics and checks

The logical error rate is failures / shots, and every shot counts. The intervals are 95% Wilson,
the same as in the Steane and surface records. With zero failures the lower bound is 0 and the
upper bound is about 3.84/n (0.000384 for 0/10,000). `compare --exact` uses Clopper-Pearson
instead. All intervals and tests are for one setting at a time, not for the whole grid.

`compare` checks that:

* every record is complete, shots equals accepted_shots, the noise model is the agreed one, and
  every setting in the sweep files has a result
* the physical baseline follows the formula above
* correction off follows (1 - (1 - 4p/3)^(r w)) / 2, where w is the weight of the operator that
  is read (7 for Steane, 3 for the surface code, 1 for the physical qubit)
* Steane with correction matches the exact lookup decoder value (same counts
  [0, 0, 21, 7, 28, 0, 7, 1] as in Anand's guide)
* Z and X give the same rate, and 1, 3 and 5 rounds give the same per round rate
  eps, from P = (1 - (1 - 2 eps)^r) / 2
* correction on is lower than correction off

A check fails when a p-value is below 0.001/m and warns below 0.01/m, where m is the number of
settings in that check (Bonferroni). Because Steane and the surface code read operators of
different weight, I only compare their correction off rates with their own formula, not with
each other.

## More shots

Run a sweep again with more shots and a new seed into a new folder, then give all the folders to
`compare`. Records of the same setting are added together if their seeds are different. A repeated
seed is reported as an error, because that would count the same sample twice.

```powershell
.\.venv\Scripts\python.exe -m qmem compare data/physical data/steane data/steane_more data/surface
```

## Other commands

`python -m qmem expected --code steane --p 0.01` prints the exact rate for one setting.
`python -m qmem check-code` checks a list of stabilizers and prints the syndrome table. For
Anand's layout:

```powershell
.\.venv\Scripts\python.exe -m qmem check-code --stabilizers ZZZZIII,ZZIIZZI,ZIZIZIZ,XXXXIII,XXIIXXI,XIXIXIX --logical-x XXXXXXX --logical-z ZZZZZZZ
```

`src/qmem/runner.py` is a general runner for other modules. The sweeps in `data/` don't use it.

## Limits

Only the stored data get errors, so this is data error correction and not circuit level fault
tolerance. At p = 0.001 and 0.003 the encoded memories almost never fail in 10,000 shots, so
those points are only upper bounds. The two codes are only about 14% apart per round, so telling
them apart needs about 25,000 to 110,000 shots per setting at p = 0.03 and 170,000 to 840,000 at
p = 0.01.
