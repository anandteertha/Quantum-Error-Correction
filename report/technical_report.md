---
title: "Logical Memory Under Data-Only Pauli Noise"
subtitle: "Steane and rotated surface codes with ideal syndrome extraction"
author: "CSC/ECE 569, Group 4: Anandteertha Rao, Dimitri Montgomery, Teng Wang"
date: "11 November 2026"
fontsize: 10pt
geometry: margin=0.83in
linestretch: 1.06
colorlinks: true
urlcolor: blue
header-includes:
  - \usepackage{float}
  - \floatplacement{figure}{H}
---

## Abstract

We compare a physical qubit, the seven-data-qubit Steane code, and a distance-three rotated surface code as memories for logical $|0\rangle$ and $|+\rangle$. Each storage round applies independent Pauli noise to the data qubits, followed by ideal syndrome extraction and optional correction. Both codes pass noiseless and single-data-Pauli tests in the two measured bases. Across 24 basis, round, and noise settings, the corrected codes have fewer observed logical failures than the physical qubit in every setting. At five rounds and $p=0.03$ in the $Z$ basis, failures were 902/10,000 physical, 374/10,000 Steane, and 322/10,000 surface. Three of 24 pointwise Steane-surface tests have unadjusted $p<0.05$; none meets a $0.05/24$ threshold. The study measures data-error correction with ideal operations, not circuit-level fault tolerance or a threshold.

## 1. Question and context

We measure logical failure and circuit resources for three memories under storage-only noise. The Steane $[[7,1,3]]$ code and a distance-three rotated surface code each protect one logical qubit against a single data-qubit Pauli error. Hardware experiments have demonstrated fault-tolerant Steane correction and below-threshold surface-code memory [1,2]. Our simulations use ideal operations and address a narrower question.

## 2. Methods

### Memories and boundaries

The physical reference prepares $|0\rangle$ or $|+\rangle$, stores one qubit for $r$ rounds, and measures in the prepared basis. The Steane circuit prepares the full logical codeword using three Hadamards and nine encoding CNOTs. Its six X/Z stabilizers use the supports $\{0,1,2,3\}$, $\{0,1,4,5\}$, and $\{0,2,4,6\}$ [3]. One ideal ancilla is reset and reused serially for the six checks. The three Z-check bits choose a physical X correction; the three X-check bits choose a physical Z correction. The lookup sees check bits only. After the last correction, transversal logical parity is read in the prepared basis.

Stim generates the rotated surface memories with nine data and eight check qubits [4]. The logical Z readout is the top data row; logical X is the left column. Stim starts from product-state resets, and the first ideal checks project into the code space. Steane prepares a complete codeword before the first storage interval. Single-error tests and model predictions agree for the measured surface logical observable under the noise model used here, but the initial quantum states are not identical. PyMatching builds a detector-error-model graph and predicts a classical logical correction frame from detector bits alone [5]. The measured observable bit is used only to score the prediction.

### Noise, settings, outcome, and uncertainty

In each round, and independently for each data qubit, $\Pr(I)=1-p$ and $\Pr(X)=\Pr(Y)=\Pr(Z)=p/3$. The round consists of one data-noise application, ideal checks, and optional recovery. Preparation, checking gates, reset, and final measurement are error-free. We test both bases; $r\in\{1,3,5\}$; $p\in\{0.001,0.003,0.01,0.03\}$; and correction on/off for each code. The physical memory has no correction mode. Each setting uses 10,000 shots and a recorded seed. This is 48 Steane, 48 surface, and 24 physical records: 1,200,000 shots total.

Logical failure is a wrong decoded final logical value divided by all shots, including shots with nonzero syndromes or detectors. Correction-off controls retain the same storage and check schedule but apply no recovery. Reported intervals are two-sided, pointwise 95% Wilson score intervals; they do not cover the whole grid simultaneously. Zero failures in 10,000 shots has a Wilson upper bound of approximately $3.84\times10^{-4}$, so it does not establish a zero failure probability. The correction-on/off and code samples use separate simulator runs. Steane-surface comparisons use pointwise two-sided Fisher exact tests.

### Validation

Both code modules test noiseless memories in both bases. The Steane tests inject all 21 single-qubit X/Y/Z faults; the surface tests inject all 27, and repeat injections at every storage boundary. They verify final logical recovery rather than syndrome clearance alone. Steane tests also check the six post-correction stabilizer expectations. Both suites include multiple-error counterexamples. Saved Steane and surface raw outcomes are independently recounted by audit scripts; the physical baseline is checked against its exact Pauli-channel prediction. The combined comparison validates all 120 records, grid coverage, denominators, and common noise semantics. The full repository suite passes 487 tests.

## 3. Results

### Correction and the physical reference

![Logical error rate across both bases, round counts, and storage error probabilities. Solid markers are corrected codes; hollow dashed markers are correction-off controls. Gray diamonds show the physical reference. Open down triangles mark zero observed failures at the pointwise 95% Wilson upper bound. Each marker represents 10,000 shots.](comparison/figures/ler_vs_p.pdf){width=88%}

The code markers are slightly displaced horizontally to keep them visible. Correction-off readout operators have weight seven (Steane) and three (surface), so each control is compared with its own corrected code.

Table 1 gives failures out of 10,000 at five rounds in the $Z$ basis. The [complete comparison table](https://github.com/twang48_ncstate/quantum-error-detection/blob/main/report/comparison/summary.md) includes both bases, all round counts, and pointwise intervals.

| $p$ | Physical | Steane, corrected | Surface, corrected |
|:---:|---:|---:|---:|
| 0.001 | 37 | 0 | 0 |
| 0.003 | 101 | 4 | 3 |
| 0.010 | 315 | 48 | 44 |
| 0.030 | 902 | 374 | 322 |

**Table 1.** Five-round $Z$-basis failures, with 10,000 shots in every cell. At $p=0.03$, the failure rates (pointwise 95% Wilson intervals) are 9.02% (8.47-9.60%) physical, 3.74% (3.39-4.13%) Steane, and 3.22% (2.89-3.58%) surface.

Across all 24 basis/round/$p$ settings, both corrected codes have fewer observed failures than the physical qubit. Within each code, correction-on has fewer failures than correction-off in all 24 matched settings (48 comparisons total). Under the ideal model, the physical reference follows $P_{\rm phys}(r)=\{1-(1-4p/3)^r\}/2$. The saved baseline agrees with this formula under the combined consistency checks. The encoded correction-off rates are larger because the uncorrected logical readout uses multiple physical qubits; those controls demonstrate the contribution of decoding, rather than providing a fair cross-code ranking.

### Steane versus surface and resource cost

The [combined analysis](https://github.com/twang48_ncstate/quantum-error-detection/blob/main/report/comparison/summary.md) lists three pointwise two-sided Fisher tests below 0.05 among 24 corrected-code comparisons, all at $p=0.03$ ($p$-values 0.029, 0.030, and 0.049). None is below $0.05/24$. These results do not establish a difference across the grid. The [shot-planning table](https://github.com/twang48_ncstate/quantum-error-detection/blob/main/report/comparison/shots_advice.csv) gives approximate shot counts for more precise comparisons.

| Memory | Data + check qubits | CNOTs at 1 / 3 / 5 rounds | Correction |
|:--|:--|:--|:--|
| Physical | 1 + 0 | 0 / 0 / 0 | none |
| Steane $[[7,1,3]]$ | 7 + 1 | 33 / 81 / 129 | measured-syndrome lookup, physical X/Z |
| Rotated surface $[[9,1,3]]$ | 9 + 8 | 24 / 72 / 120 | PyMatching logical frame |

**Table 2.** Recorded circuit resources for correction-on runs. Steane's nine encoding CNOTs are included. The Steane checks reuse one ancilla serially, while the surface checks use eight; the Qiskit and Stim depth fields have different definitions and are not hardware timing estimates. Gate faults are absent, so this table describes resource cost, not an experimentally measured error-overhead tradeoff.

## 4. Discussion and limitations

Both codes correct isolated data faults with ideal extraction, and both have lower observed logical failure rates than the physical qubit throughout the chosen grid. At $p=0.001$ and $0.003$, corrected failures are rare or absent, leaving wide relative uncertainty. More shots at selected settings are needed to resolve the small Steane-surface differences.

The principal limitation is the fault model. No preparation gate, two-qubit gate, reset, check measurement, or final readout can fail. Reusing a single Steane ancilla is especially favorable only under that idealization. We did not model correlated data errors, leakage, routing, or hardware-specific noise. Both memories have distance three, so this experiment cannot establish a threshold by increasing code distance. The surface first-round projection and Steane pre-storage encoding differ as described above. The logical readout metric is appropriate for these two prepared bases, but this study does not demonstrate storage of an arbitrary unknown logical state. The next experiment should add noisy extraction with a common boundary convention, then compare logical failure and resource cost under the revised circuits.

## 5. Team contributions

- **Anandteertha Rao, Steane memory and correction:** Qiskit Aer circuit,
  syndrome lookup, two-basis sweep, single-fault tests, raw-count audit, and
  method and findings notes.
- **Dimitri Montgomery, rotated surface memory and decoding:** Stim circuit
  and layout, PyMatching decoder, two-basis sweep, single-fault tests,
  raw-count audit, and method and findings notes.
- **Teng Wang, physical reference and combined analysis:** uncoded memory,
  shared result validation, confidence intervals, physical sweep, comparison
  checks, figures, and evaluation note.

## 6. Open problems and weekly milestones

The open problems are noisy syndrome extraction, different preparation
boundaries, sparse failures at low $p$, and resource counts from unlike circuit
representations. The proposed weekly milestones are:

- **Nov 16-22, all three:** agree on gate, reset, and measurement fault rates
  and a common preparation boundary; deliver a noise protocol and validation
  cases.
- **Nov 23-29, Anandteertha and Dimitri:** implement noisy extraction in both
  memories and test injected circuit faults; deliver tested modules and
  documented decoder inputs.
- **Nov 30-Dec 6, Teng with both code owners:** run matched noisy-memory
  sweeps, add shots at low rates, and audit counts; deliver results,
  intervals, and a comparison figure.
- **Dec 7-13, all three:** compare logical failure with qubit and gate cost;
  deliver a reviewed report and updated run instructions.

Distance-five memory or hardware execution would follow only if the noisy distance-three comparison is complete and time permits.

## 7. Repository, reproducibility, and sources

Repository: <https://github.com/twang48_ncstate/quantum-error-detection>

The repository contains pinned dependencies, 120 per-setting records, coded-memory raw counts, and audit results. The [README](https://github.com/twang48_ncstate/quantum-error-detection#readme) gives run instructions. `python -m qmem compare` rebuilds the comparison table, checks, and figures; `python scripts/build_report.py` rebuilds this PDF.

### References

1. L. Postler *et al.*, “Demonstration of Fault-Tolerant Steane Quantum Error Correction,” *PRX Quantum* **5**, 030326 (2024). <https://doi.org/10.1103/PRXQuantum.5.030326>.
2. Google Quantum AI and Collaborators, “Quantum error correction below the surface code threshold,” *Nature* **638**, 920-926 (2025). <https://doi.org/10.1038/s41586-024-08449-y>.
3. IBM Quantum Learning, “Stabilizer codes,” section on the seven-qubit Steane code. <https://quantum.cloud.ibm.com/learning/en/courses/foundations-of-quantum-error-correction/stabilizer-formalism/stabilizer-codes>.
4. C. Gidney, “Stim: a fast stabilizer circuit simulator,” *Quantum* **5**, 497 (2021). <https://doi.org/10.22331/q-2021-07-06-497>.
5. O. Higgott, “PyMatching: A Python package for decoding quantum codes with minimum-weight perfect matching,” arXiv:2105.13082 (2021). <https://doi.org/10.48550/arXiv.2105.13082>.
