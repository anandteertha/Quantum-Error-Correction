# When Does Quantum Error Detection Help?

CSC/ECE 569, Fall 2026. Group 4, Project 5: Quantum Error Detection.

**Team:** Anandteertha Rao (arrao6), Dimitri Montgomery (djmontgo), Teng Wang (twang48)

**Proposal (HW4):** [project_group4.pdf](project_group4.pdf)

## Problem

Error detection codes such as the [[4,2,2]] code flag any single-qubit error, but they cannot correct it, so runs that fail a check are thrown away and repeated. The encoding and checking circuits are made of the same noisy gates the code is supposed to protect against. We want to find out when the drop in logical errors is worth the extra gates and the discarded runs.

We build on three experiments: Córcoles et al. (2015, a [[2,0,2]] check on four superconducting qubits), Linke et al. (2017, a fault-tolerant [[4,2,2]] logical qubit on trapped ions) and Vuillot (2018, 20 encoded circuits on the IBM 5Q chip).

## Research questions

1. **Break-even.** For which data error and two-qubit gate error does the protected logical qubit beat a bare physical qubit, and how many attempts does each accepted result cost?
2. **Circuit design.** How much does fault-tolerant wiring matter? We compare the protected qubit with the gauge qubit (Linke), and the FTv1, NFT and FTv2 preparations (Vuillot) at equal noise.
3. **Current hardware.** Does Vuillot's average advantage survive current IBM noise and layouts once encoded runs pay for their discarded shots and bare runs get readout error mitigation?

## Plan

| Stage | What we do |
|:--|:--|
| 1. Ideal circuits | Build the circuits from Córcoles (Fig. 1c), Linke (Fig. 2) and Vuillot (Figs. 3, 4, 7). Inject known X, Y, Z errors, sweep a Y rotation, and check every single fault location. |
| 2. Controlled noise | Vary data qubit noise and two-qubit gate noise separately. Compare an unencoded qubit, the encoded circuit with only the final parity check, and the encoded circuit with the ancilla check. Map where the protected qubit wins. |
| 3. Current IBM noise | Run Vuillot's 20 circuits with a noise model from a current IBM backend, and on hardware if the course allocation allows. Compare at equal total shots, add readout mitigation for bare circuits, and check that routing does not add SWAPs that break fault tolerance. |
| 4. If time permits | Correlated X1X3 errors, checks between logical gates, and virtual error detection (Tsubouchi et al.). |

Tools: Python, Qiskit, Qiskit Aer (AerSimulator, SamplerV2).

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

Dates will move with the deadline of the technical part.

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
