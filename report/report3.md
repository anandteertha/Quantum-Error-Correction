---
title: "Logical Memory Under Data-Only Pauli Noise"
subtitle: "A comparison of Steane and rotated surface codes"
author: "Anandteertha Rao, Dimitri Montgomery, Teng Wang | CSC/ECE 569, Group 4"
date: "29 November 2026"
fontsize: 10pt
geometry: margin=0.72in
linestretch: 1.0
colorlinks: true
urlcolor: blue
header-includes:
  - \usepackage{float}
  - \floatplacement{figure}{H}
---

## Abstract

We simulated a physical qubit, a Steane $[[7,1,3]]$ memory, and a distance-three rotated surface-code memory under independent Pauli errors on stored data qubits. Each round uses ideal syndrome extraction; the two codes are tested in the logical $Z$ and $X$ bases with correction enabled and disabled. The saved experiment has 120 settings and 1,200,000 shots. Both corrected codes have fewer observed logical failures than the physical qubit in all 24 matched basis, round, and noise settings. At five rounds and $p=0.03$ in the $Z$ basis, the failure counts are 902/10,000 physical, 374/10,000 Steane, and 322/10,000 surface. Tests recover every isolated data-qubit Pauli fault in both codes. Three of 24 pointwise Steane-surface comparisons have unadjusted Fisher $p<0.05$, but none meets the Bonferroni threshold $0.05/24$. These results establish correction of storage errors in this ideal-check model. They do not measure circuit-level fault tolerance or a code threshold.

## 1. Introduction

A quantum memory must preserve a logical value while physical qubits accumulate errors. We ask how much ideal error correction lowers logical failure for two distance-three codes relative to an unencoded qubit, and what circuit resources each requires. We store logical $|0\rangle$ and $|+\rangle$ so that bit- and phase-basis failures are both observable. Our comparison uses the same data-noise probabilities, round counts, shot count, and logical-failure definition for all three memories. The code preparations differ, as described below.

## 2. Related work

The Steane code is a seven-qubit CSS code; fault-tolerant correction has been demonstrated experimentally [1]. Surface-code memories use local checks on a two-dimensional arrangement, with matching-based recovery developed by Dennis *et al.* [2] and a practical circuit treatment by Fowler *et al.* [3]. Larger surface-code experiments have demonstrated below-threshold behavior under repeated physical operations [4]. Our study addresses a narrower, controlled question: only stored data qubits fail, while encoding, extraction, reset, and measurement are ideal. Stim supplies the surface circuits [5], PyMatching their decoder [6], and Qiskit Aer the Steane stabilizer simulation [7].

## 3. Design

The physical reference stores one qubit and reads it in its preparation basis. The Steane memory uses seven data qubits and one reused check ancilla. Three $Z$ checks detect $X$ components and three $X$ checks detect $Z$ components. Each check family uses supports $\{0,1,2,3\}$, $\{0,1,4,5\}$, and $\{0,2,4,6\}$. A three-bit syndrome lookup identifies the data qubit for the corresponding physical $X$ or $Z$ recovery. Logical readout is transversal parity. The lookup receives measured syndromes, never the injected fault or final answer.

The rotated surface memory has nine data qubits in a $3\times3$ grid and eight check qubits: four $X$ and four $Z$. Its logical $Z$ operator is the top row and logical $X$ operator is the left column. Stim provides the distance-three rotated-memory circuit; PyMatching builds a graph from its detector error model and predicts a logical correction frame from detectors. The final observable is used only to score the prediction. With correction disabled, neither code applies its recovery or frame adjustment.

Steane encodes a full codeword before storage. The Stim surface circuit begins with resets and uses the first ideal checks to project into the code space. This preparation difference limits claims about identical initial quantum states, even though the measured logical observable is tested under matching storage noise.

## 4. Implementation

Anandteertha implemented the Steane circuit and lookup in `src/quantum_memory/steane.py`, with the sweep in `run_steane.py`. The encoder uses three Hadamards and nine CNOTs; a single ancilla is reset and reused for all six checks. Qiskit Aer runs the circuit in stabilizer mode. Tests inject each of the 21 single-qubit $X$, $Y$, and $Z$ faults, verify recovery in both bases, and check post-correction stabilizers. A two-fault case shows that a cleared syndrome can still hide a logical failure.

Dimitri implemented the surface circuit and PyMatching decoder in `src/quantum_memory/surface.py`, with its sweep in `run_surface.py`. Tests inject each of the 27 single-data-qubit Pauli faults in both bases, including faults at every round boundary. They also exhibit two-error miscorrection and a three-qubit logical operator with no check result. Teng implemented the physical reference, shared result validation, statistics, and comparison in `src/qmem/`. Separate audit scripts recount the saved Steane and surface raw outcomes; the combined analysis checks record format, complete grid coverage, and agreement with independent noise predictions.

## 5. Experimental setup

In every storage round, each data qubit independently receives $I$, $X$, $Y$, or $Z$ with probabilities $1-p$, $p/3$, $p/3$, and $p/3$. Preparation, check gates, resets, measurements, and readout are error-free. The grid is two bases ($Z$, $X$), three round counts ($1,3,5$), and four error probabilities ($0.001,0.003,0.01,0.03$). Each code adds correction on/off, giving 48 settings apiece; the physical reference has 24. Every setting uses 10,000 seeded shots, and every shot is counted. Failure means the final decoded logical value differs from the prepared value.

Per-setting uncertainty is a two-sided, pointwise 95% Wilson score interval. We use two-sided Fisher exact tests for the 24 exploratory Steane-surface comparisons and show the $0.05/24$ Bonferroni threshold as a simple multiple-comparison check. Exact Pauli-channel predictions provide independent diagnostics for the physical baseline and code decoders. Simulator runs for correction on and off are separate samples.

## 6. Results

![Logical failure rates for the saved grid. Solid marks show corrected codes, hollow marks show correction-off controls, and gray diamonds show the physical reference. Down triangles show the pointwise 95% Wilson upper bound when no failures were observed. Each point contains 10,000 shots.](comparison/figures/ler_vs_p.pdf){width=83%}

The code markers are displaced slightly horizontally for legibility. The complete [table and confidence intervals](https://github.com/twang48_ncstate/quantum-error-detection/blob/main/report/comparison/summary.md) are in the repository.

| $p$ | Physical | Steane, corrected | Surface, corrected |
|:---:|---:|---:|---:|
| 0.001 | 37 | 0 | 0 |
| 0.003 | 101 | 4 | 3 |
| 0.010 | 315 | 48 | 44 |
| 0.030 | 902 | 374 | 322 |

**Table 1.** Five-round $Z$-basis failures out of 10,000 shots per cell. At $p=0.03$, the pointwise 95% Wilson intervals are 8.47-9.60% physical, 3.39-4.13% Steane, and 2.89-3.58% surface.

Both corrected codes have fewer observed failures than the physical reference in all 24 matched settings. Correction on has fewer failures than correction off within each code in all 24 matched settings per code. The 120 saved records pass all nine combined consistency checks; the repository test suite passes 487 tests. The exact physical-memory prediction is $P_{\mathrm{phys}}(r)=\{1-(1-4p/3)^r\}/2$ and agrees with the saved baseline under the stated checks.

The surface code has slightly fewer observed failures than Steane in several settings, but the 24-comparison evidence does not establish a difference across the grid: three pointwise Fisher tests are below 0.05 unadjusted, and none is below $0.05/24$. At low $p$, zero observed failures mean limited resolution: 0/10,000 has a pointwise Wilson upper bound of about $3.84\times10^{-4}$. The [shot-planning table](https://github.com/twang48_ncstate/quantum-error-detection/blob/main/report/comparison/shots_advice.csv) estimates additional runs needed for selected comparisons.

For correction-on circuits, Steane uses eight qubits and 33, 81, or 129 CNOTs over one, three, or five rounds; these counts include nine encoding CNOTs. The rotated surface code uses 17 qubits and 24, 72, or 120 CNOTs. The physical reference uses one qubit and no CNOTs. Gate faults are absent, so these are circuit resource counts rather than measured hardware costs or timing comparisons.

## 7. Solved issues and open problems

The code paths now share one result format, data-noise convention, and complete experiment grid. Single-fault tests establish that both decoders recover isolated data errors in both bases; audits and exact predictions independently check the saved counts. The following tests identify what remains unresolved.

- **Multiple faults:** The cases in `tests/test_steane.py` (line 104) and `tests/test_surface.py` (lines 161 and 171) trigger a cleared syndrome with logical failure, a miscorrected fault pair, and an undetected logical operator. Next, inject fault pairs and logical operators at larger supported distances and compare failure scaling.
- **Noisy checks:** Notebook section 7 runs a surface-only example at $p=0.01$ for five rounds and 20,000 shots. Adding measurement flips at rate $p$ changes failures from 89 to 288 in the current run. Next, add gate, reset, and measurement faults to both codes under one protocol and decode across rounds.
- **Rare failures:** The zero-failure tests in `tests/test_steane.py` (line 142), `tests/test_surface.py` (line 217), and `tests/test_qmem_stats.py` (line 20) show that 0/10,000 still has a positive upper bound. Next, add shots at $p=0.001$ and $0.003$ using the saved shot-planning table and report intervals.
- **Different preparation boundaries:** Steane encodes before storage, while the surface circuit's first checks project the state. Next, specify one preparation boundary and repeat the comparison with noisy extraction.

The notebook measurement-noise run is an example of sensitivity to one extra error source, not a matched Steane-surface hardware benchmark. We have not simulated correlated errors, leakage, routing, or an arbitrary unknown logical state. A single code distance cannot establish a threshold.

## 8. Conclusion

Under independent storage Pauli noise and ideal checks, both distance-three codes correct isolated data faults and show lower observed logical failure than an unencoded qubit throughout the chosen grid. The present data do not resolve a consistent Steane-surface advantage. Noisy extraction, matched preparation, more low-error shots, and larger code distances are the next tests needed before making broader fault-tolerance claims.

## Individual contributions and reproduction

- **Anandteertha Rao:** Steane memory and measured-syndrome lookup, Qiskit Aer sweep, single-fault and multi-fault tests, raw-count audit, Steane method and findings notes, final report, and presentation assembly.
- **Dimitri Montgomery:** rotated surface memory and PyMatching decoder, sweep, tests, raw-count audit, surface method and findings notes, and demonstration notebook.
- **Teng Wang:** physical-qubit reference, shared record schema and analysis, statistics, comparison checks, and figures.

Repository: <https://github.com/twang48_ncstate/quantum-error-detection>. The [README](https://github.com/twang48_ncstate/quantum-error-detection#readme) gives installation, build, test, and sweep instructions. The repository includes source, pinned dependencies, test cases, saved raw and aggregate results, the [demonstration notebook](https://github.com/twang48_ncstate/quantum-error-detection/blob/main/notebooks/quantum_memory_demo.ipynb), this report's source, and the presentation. From the repository root, `python -m pytest -q` runs the tests and `python -m qmem compare` rebuilds the comparison from checked-in results. `python scripts/build_report.py report3` rebuilds this PDF with Pandoc and XeLaTeX.

### References

1. L. Postler *et al.*, "Demonstration of Fault-Tolerant Steane Quantum Error Correction," *PRX Quantum* **5**, 030326 (2024). <https://doi.org/10.1103/PRXQuantum.5.030326>.
2. E. Dennis, A. Kitaev, A. Landahl, J. Preskill, "Topological quantum memory," *J. Math. Phys.* **43**, 4452 (2002). <https://arxiv.org/abs/quant-ph/0110143>.
3. A. G. Fowler, M. Mariantoni, J. M. Martinis, A. N. Cleland, "Surface codes: Towards practical large-scale quantum computation," *Phys. Rev. A* **86**, 032324 (2012). <https://arxiv.org/abs/1208.0928>.
4. Google Quantum AI and Collaborators, "Quantum error correction below the surface code threshold," *Nature* **638**, 920-926 (2025). <https://doi.org/10.1038/s41586-024-08449-y>.
5. C. Gidney, "Stim: a fast stabilizer circuit simulator," *Quantum* **5**, 497 (2021). <https://doi.org/10.22331/q-2021-07-06-497>.
6. O. Higgott, "PyMatching: A Python package for decoding quantum codes with minimum-weight perfect matching," arXiv:2105.13082 (2021). <https://doi.org/10.48550/arXiv.2105.13082>.
7. Qiskit, "Qiskit Aer documentation." <https://qiskit.github.io/qiskit-aer/>.
