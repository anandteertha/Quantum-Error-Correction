# Surface-code memory: results

48 settings, 480,000 shots. Full table: [data/surface/summary.md](../data/surface/summary.md).

**Correction on versus off.** Correction on had fewer failures than correction off in all
24 settings. Logical error rate (95% CI), Z basis, 5 rounds:

| p | Correction on | Correction off |
|--:|:--|:--|
| 0.001 | 0.00% (0 to 0.04%) | 1.03% (0.85 to 1.25%) |
| 0.003 | 0.03% (0.01 to 0.09%) | 2.92% (2.61 to 3.27%) |
| 0.01 | 0.44% (0.33 to 0.59%) | 9.26% (8.71 to 9.84%) |
| 0.03 | 3.22% (2.89 to 3.58%) | 22.38% (21.57 to 23.21%) |

The X basis gives nearly the same numbers.

**Single errors.** All 27 single data errors are corrected in both bases. Some
two-error patterns are not (18 of the 36 in one round), as expected for distance 3.

**Model check.** Every setting is within 1.85 standard deviations of an
independent prediction ([audit](../data/surface/audit.json)).

**Compared with Steane (correction on).** Failures out of 10,000, Z basis, 5 rounds:

| p | Steane | Surface |
|--:|--:|--:|
| 0.001 | 0 | 0 |
| 0.003 | 4 | 3 |
| 0.01 | 48 | 44 |
| 0.03 | 374 | 322 |

The [integrated comparison](comparison/summary.md) reports three pointwise
two-sided Fisher p-values below 0.05 among 24 settings,
all at p = 0.03; none is below the simple 0.05/24 threshold for this grid.
The exact ideal-noise predictions favor the surface decoder modestly because
it corrects some two-error patterns that Steane's lookup misses. The current
shot count does not establish a difference across the full grid;
`report/comparison/shots_advice.csv` estimates the added shots
needed for more precise comparisons.

**Correction-off controls.** The surface code reads out 3 qubits and Steane
reads out 7. Compare each correction-off result with its own code's corrected
result.

**Cost.** Surface: 17 qubits, 24 CNOTs per round. Steane: 8 qubits (one reused
check qubit), 9 + 24r CNOTs over r rounds, including nine for encoding.

**Limitations.**
- Only stored data is noisy; checks and readout are perfect. This shows data-error
  correction, not full fault tolerance.
- Distance 3 only.
- 10,000 shots are too few to measure the very small rates at p = 0.001.
