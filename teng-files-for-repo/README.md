# When Does Quantum Error Detection Help?

CSC/ECE 569, Fall 2026. Group 4, Project 5: Quantum Error Detection.

**Team:** Anandteertha Rao (arrao6), Dimitri Montgomery (djmontgo), Teng Wang (twang48)

**Proposal (HW4):** [project_group4.pdf](project_group4.pdf)

## Active first-half milestone: logical memory

The team's first-half work plan assigns Anand the
seven-data-qubit Steane memory with ideal checks and storage-only Pauli noise.
His implementation, tests, correction-on/off sweep, raw counts, and method note
are now in this repository. The original error-detection proposal below remains
historical context; its [[4,2,2]] circuits are a different scope.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e '.[test]'
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m quantum_memory.run_steane --config configs/steane_sweep.json --output data/steane
```

- [Usage, circuit conventions, and interface for Teng](docs/steane_integration.md)
- [Steane implementation](src/quantum_memory/steane.py)
- [Method note](report/steane_methods.md)
- [Findings and limitations](report/steane_findings.md)
- [Observed sweep results and 95% confidence intervals](data/steane/summary.md)
- [Machine-readable results](data/steane/results.jsonl) and [CSV](data/steane/results.csv)
- [Dimitri cross-review status and checklist](report/dimitri_review_checklist.md)

The sweep covers both bases, 1/3/5 rounds, all four planned noise probabilities,
and correction on/off: 48 settings and 480,000 shots. Dimitri's surface-code memory
is described in [docs/surface_integration.md](docs/surface_integration.md). No hardware
or circuit-level fault tolerance result is claimed.

### Physical baseline and comparison (Teng)

The physical (unencoded) memory uses the same grid, shots, seeding rule and record fields
as the two code sweeps. One command reads `data/physical`, `data/steane` and `data/surface`
and writes the comparison tables, checks and plots to `report/comparison`.

```powershell
.\.venv\Scripts\python.exe -m pip install -e '.[test]' -r requirements-surface.txt -r requirements-analysis.txt
.\.venv\Scripts\python.exe -m qmem.run_physical --config configs/physical_sweep.json --output data/physical
.\.venv\Scripts\python.exe -m qmem compare
```

- [Usage, statistics and checks](docs/physical_and_comparison.md)
- [Evaluation note](report/evaluation_note.md)
- [Physical vs Steane vs surface, rates with 95% intervals](report/comparison/summary.md), [checks](report/comparison/checks.md) and [plot](report/comparison/figures/ler_vs_p.png)
- [Physical sweep results](data/physical/summary.md) and [machine-readable results](data/physical/results.jsonl)

## Original proposal

## Problem

Quantum gates can make mistakes. Error detection codes such as the [[4,2,2]] code can detect any single-qubit error, but they cannot correct it, so runs that fail a check are discarded and repeated. Encoding and checking also require more gates, and those extra gates can fail too. We want to find out when the reduction in logical errors is worth the extra gates and the discarded runs.

We build on three experiments. Córcoles et al. (2015) ran a [[2,0,2]] check on four superconducting qubits, Linke et al. (2017) built a fault-tolerant [[4,2,2]] logical qubit on trapped ions, and Vuillot (2018) ran 20 encoded circuits on the IBM 5Q chip.

## Research questions

1. For which data error and two-qubit gate error does the protected logical qubit do better than a bare physical qubit, and how many attempts does each accepted result cost?
2. How much does fault-tolerant circuit design matter? We compare the protected qubit with the gauge qubit (Linke), and the FTv1, NFT and FTv2 preparations (Vuillot) under the same noise.
3. Does Vuillot's average advantage still hold with current IBM noise and qubit layouts, once we count the discarded shots against the encoded circuits and use readout error mitigation on the bare ones?

## Plan

| Stage | What we do |
|:--|:--|
| 1. Ideal circuits | Build the circuits from Córcoles (Fig. 1c), Linke (Fig. 2) and Vuillot (Figs. 3, 4, 7). Apply known X, Y and Z errors, sweep a Y rotation, and test every single fault location. |
| 2. Controlled noise | Change data qubit noise and two-qubit gate noise separately. Compare an unencoded qubit, the encoded circuit with only the final parity check, and the encoded circuit with the ancilla check. Find where the protected qubit does better. |
| 3. Current IBM noise | Run Vuillot's 20 circuits with a noise model from a current IBM backend, and on hardware if the course allocation allows. Use the same total shots for encoded and bare circuits, add readout mitigation for the bare ones, and check whether routing adds SWAP gates that break fault tolerance. |
| 4. If time permits | Correlated X1X3 errors, checks between logical gates, and virtual error detection (Tsubouchi et al.). |

We use Python, Qiskit and Qiskit Aer (AerSimulator, SamplerV2).

## What we measure

* Logical error rate among accepted runs, and acceptance rate (attempts per accepted result).
* Statistical distance between ideal and measured output distributions (Vuillot's metric).
* CNOT count, depth and qubit count, before and after transpiling.
* Shot counts and 95% confidence intervals.

## Timeline

| Week | Work | Lead |
|:--|:--|:--|
| 1 (Oct 23 to 29) | Shared code, Stage 1 | Teng, Anandteertha, Dimitri |
| 2 (Oct 30 to Nov 5) | Stage 2 noise sweeps, device noise model | Anandteertha, Teng |
| 3 (Nov 6 to 12) | Stage 3 benchmark, routing check, hardware runs | Dimitri, Teng |
| 4 (Nov 13 to 19) | Confidence intervals, Stage 4 if time, report | All |

We will adjust the dates once the deadline for the technical part is posted.

## Planned layout

```
project_group4.pdf    proposal (HW4)
src/                  circuit builders and noise models
notebooks/            one notebook per stage
data/                 raw counts
figures/              plots
report/               final report
requirements.txt      pinned Qiskit and Qiskit Aer versions
```

## References

1. J. Roffe, "Quantum error correction: an introductory guide," Contemporary Physics 60(3), 226-245 (2019). [arXiv:1907.11157](https://arxiv.org/abs/1907.11157)
2. A. D. Córcoles et al., "Demonstration of a quantum error detection code using a square lattice of four superconducting qubits," Nature Communications 6, 6979 (2015). [arXiv:1410.6419](https://arxiv.org/abs/1410.6419)
3. N. M. Linke et al., "Fault-tolerant quantum error detection," Science Advances 3(10), e1701074 (2017). [arXiv:1611.06946](https://arxiv.org/abs/1611.06946)
4. C. Vuillot, "Is error detection helpful on IBM 5Q chips?," Quantum Information and Computation 18(11&12), 949-964 (2018). [arXiv:1705.08957](https://arxiv.org/abs/1705.08957). Code and data: https://github.com/ChristopheVuillot/
5. K. Tsubouchi et al., "Virtual quantum error detection," Physical Review A 108, 042426 (2023). [arXiv:2302.02626](https://arxiv.org/abs/2302.02626)
6. D. Gottesman, "Quantum fault tolerance in small experiments," 2016. [arXiv:1610.03507](https://arxiv.org/abs/1610.03507)
7. D. Gottesman, "An introduction to quantum error correction and fault-tolerant quantum computation," 2009. [arXiv:0904.2557](https://arxiv.org/abs/0904.2557)
8. IBM Quantum docs, "Build noise models," https://quantum.cloud.ibm.com/docs/guides/build-noise-models
9. IBM Quantum docs, "Processor types," https://quantum.cloud.ibm.com/docs/guides/processor-types
