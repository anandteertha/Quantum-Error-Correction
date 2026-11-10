# Surface-code memory: results

48 settings, 480,000 shots. Full table: [data/surface/summary.md](../data/surface/summary.md).

**Correction works.** Correction on had fewer failures than correction off in all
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

**Matches theory.** Every setting is within 1.85 standard deviations of an
independent prediction ([audit](../data/surface/audit.json)).

**Compared with Steane (correction on).** Failures out of 10,000, Z basis, 5 rounds:

| p | Steane | Surface |
|--:|--:|--:|
| 0.001 | 0 | 0 |
| 0.003 | 4 | 3 |
| 0.01 | 48 | 44 |
| 0.03 | 374 | 322 |

The 95% intervals overlap in all 24 settings, so 10,000 shots cannot tell the two
codes apart. Theory predicts the surface code about 13% lower, because its decoder
fixes half of the two-error patterns and Steane's fixes none. Seeing that would take
about 24,000 shots per setting at p = 0.03, and more at smaller p.

**Correction off is not comparable between codes.** The surface code reads out 3
qubits and Steane reads out 7, so the surface's uncorrected rate is about half of
Steane's for that reason alone.

**Cost.** Surface: 17 qubits, 24 CNOTs per round. Steane: 8 qubits (one reused
check qubit), 9 + 24 CNOTs per round.

**Limitations.**
- Only stored data is noisy; checks and readout are perfect. This shows data-error
  correction, not full fault tolerance.
- Distance 3 only.
- 10,000 shots are too few to measure the very small rates at p = 0.001.
