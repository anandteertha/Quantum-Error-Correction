# Independent review of the physical baseline and analysis

Prepared from the source, tests, and saved results on November 10, 2026 for
Dimitri's cross-review. Dimitri's approval is pending.

## Checks completed

- `src/qmem/baseline.py` prepares one physical qubit in Z or X, applies one
  independent Pauli storage channel per round, and reads the same basis.
  `tests/test_qmem_baseline.py` compares both Stim and Qiskit implementations
  with the exact failure probability
  `(1 - (1 - 4p/3)^rounds)/2`, including noiseless and fully depolarizing cases.
- `tests/test_qmem_baseline.py` explicitly checks the noise parameter trap:
  Qiskit's `depolarizing_error(p)` would give a different per-Pauli probability,
  whereas the shared channel uses X = Y = Z = p/3.
- `src/qmem/stats.py` uses pointwise two-sided 95% Wilson intervals by default.
  `tests/test_qmem_stats.py` checks zero and all-failure endpoints, known
  values, the 0/10,000 upper bound, and the comparison calculations.
- `src/qmem/team_format.py` validates and adapts the three teams' saved records
  without editing their source files. The checked-in
  `report/comparison/checks.md` records 120 results, complete grid coverage,
  zero format problems, and nine passing consistency checks.
- `python -m qmem compare` is the one-command analysis of the saved data.
  `tests/test_qmem_team_format.py` exercises that CLI, and the full repository
  suite passed (487 tests). The report tables and plots label shots, controls
  and pointwise intervals.

## Points for the joint report

The correction-off Steane and surface readouts have different logical
operator weights (seven and three), so compare each control with its own
corrected run. The comparison's Steane-versus-surface section reports three
pointwise Fisher tests below 0.05 among 24 settings. The listed p-values are
0.029, 0.030 and 0.049, none below 0.05/24. The joint report must avoid using
overlapping Wilson intervals as a test of equal rates, and it must not present
those three pointwise results as a grid-wide conclusion.

## Team sign-off

- [ ] Dimitri checks this review against Teng's current source and agrees
  with the statistical wording.
- [ ] Teng verifies the final report table, plot caption, and comparison text.
