# Anand's Steane memory: usage and integration

This implements Anandteertha's first-half assignment in the team work plan.
The older [[4,2,2]] proposal remains in the repository as historical context.
Surface-code memory and the physical baseline are separate teammates' modules.

## Install and run

From the repository root in PowerShell (Python 3.11 or newer):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e '.[test]'
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m quantum_memory.run_steane --config configs/steane_sweep.json --output data/steane
.\.venv\Scripts\python.exe scripts/audit_steane_results.py data/steane
```

The sweep command runs 48 settings: Z/X bases, 1/3/5 storage rounds,
p = 0.001/0.003/0.01/0.03, correction on/off, 10,000 shots each.
It writes 480,000 simulated shots in total; all shots count in each denominator.
The final command audits the saved results without rerunning the simulations.
Use a different output folder for a new run so the checked-in evidence is preserved.
The CLI overwrites aggregate files in the chosen output folder.
An installed `steane-memory` command is equivalent to the module command.
Optional `--shots` and `--seed` flags override the sweep specification.
The base seed increments in the documented grid order; modes use distinct seeds.

## Interface for Teng's runner

```python
from quantum_memory.steane import SteaneConfig, run_experiment

record, counts = run_experiment(SteaneConfig(
    basis="Z", rounds=3, p=0.01, correction=True, shots=10_000, seed=569,
))
```

The module returns a JSON-serializable summary and an integer-outcome count
dictionary. The CLI additionally writes raw count files and adds their relative
paths to the records. Teng can call this function directly or load `results.jsonl`;
there is no dependency on a common runner that has not yet been supplied.
The schema below is a concrete proposed interface; team agreement has not been
claimed. `data/steane/results.jsonl` supplies actual, generated sample records.

| Field | Meaning |
|:--|:--|
| `schema_version`, `protocol` | 1 and `steane-ideal-check-v1` |
| `code`, `basis` | `steane_7_1_3`; `Z` for zero, `X` for plus |
| `rounds`, `p` | Storage intervals; probability of a nonidentity Pauli per data qubit per interval |
| `correction` | Boolean; off still measures checks, applies no recovery, uses raw logical parity |
| `shots`, `accepted_shots` | Identical; no postselection |
| `logical_value` | Prepared logical eigenvalue bit; 0 in the milestone sweep |
| `logical_failures` | Wrong final logical-parity shots |
| `logical_error_rate` | `logical_failures / shots` |
| `ci95_low`, `ci95_high`, `ci_method` | Pointwise two-sided 95% Wilson interval; `wilson` |
| `seed`, `config_id` | Actual per-setting simulator seed; truncated SHA-256 of protocol and configuration |
| `simulator`, `simulator_version`, `qiskit_version`, `simulation_method` | Installed software and stabilizer mode |
| `noise_model` | Explicit I = 1-p, X = Y = Z = p/3 independent data channel |
| `qubit_count`, `data_qubit_count`, `ancilla_qubit_count` | 8, 7, 1; the ideal check ancilla is reused |
| `cx_count`, `gate_counts` | 9 + 24*rounds CNOTs; unconditional operation histogram, also including measurements, resets, and channel locations |
| `conditional_gate_counts_static` | All possible branch-body X/Z gates; these are not all executed |
| `mean_executed_correction_gates` | Mean executed conditional X/Z operations, reconstructed from syndrome counts |
| `circuit_depth` | Qiskit circuit depth with conditional instructions at the top level; no hardware compilation |
| `raw_counts_file` | CLI-only path relative to the aggregate output directory |

CSV contains the same fields, with operation dictionaries encoded as JSON.
Confidence intervals are pointwise, not simultaneous coverage guarantees for the
whole grid. The starting 10,000 shots do not resolve all very small rates.
No-failure observations have a positive upper confidence bound.
The audit command independently recounts logical parity from every raw outcome,
checks record/configuration agreement, and checks against the analytic noise
prediction. Its persisted report is `data/steane/audit.json`.

## Circuit and bit conventions

Data qubits are numbered 0 through 6. The three supports, in syndrome-bit order,
are {0,1,2,3}, {0,1,4,5}, {0,2,4,6}. Use those supports for both Z and X checks.
Logical Z and X are transversal Z and X on all seven data qubits.
Qiskit Pauli strings put q6 on the left; the module reverses support labels.

| Syndrome integer | Binary s2s1s0 | Correction qubit |
|--:|:--|--:|
| 0 | 000 | none |
| 1 | 001 | 3 |
| 2 | 010 | 5 |
| 3 | 011 | 1 |
| 4 | 100 | 6 |
| 5 | 101 | 2 |
| 6 | 110 | 4 |
| 7 | 111 | 0 |

Z-check results choose an X correction. X-check results choose a Z correction.
Both are applied for a Y fault. The decoder sees only the three-bit check result.

The ideal encoder prepares the uniform span of the three binary check rows,
starting from seven zeros. The rows have unique pivots 3, 5, 6: apply H to each
pivot and CNOTs from that pivot to the other three support positions.
Transversal H changes zero to plus. Tests independently verify the encoded
state's six stabilizers and the intended logical observable using a statevector.

Initialization is ideal encoding with no storage noise before the first interval.
Each interval has one channel on each data qubit, six ideal check measurements,
and (when enabled) physical, syndrome-conditioned correction gates.
The final interval ends with the same checks/correction, followed immediately by
ideal destructive logical readout. There is no additional storage interval,
postselection, or hidden final decoder in the disabled control.

Raw outcomes are hexadecimal integers, least significant classical bits first:
`sz0[0], sz0[1], sz0[2], sx0[0], sx0[1], sx0[2], ...`, then seven readout bits.
To reconstruct a logical result, shift right by `6*rounds`, mask with `0x7f`,
and take the parity. In X basis the circuit applies H to every data qubit before
the final Z measurements. Decode hex keys with `int(key, 16)`.

## Validation and limits

The tests cover noiseless zero/one/plus/minus memories, all 21 single-data Pauli
faults in each target basis with and without correction, syndrome bit ordering,
post-correction stabilizer and logical expectations, faults in repeated rounds,
multiple-error logical failures, explicit-channel statistics, raw-count recounting,
configuration validation, and seeded reproducibility.
The injected test point is after the interval's data channel and before check
extraction; injected faults never enter the production decoder interface.

The independent noise check uses e = 2p/3 for the component that flips the measured
logical basis. Without correction, the predicted failure rate after r intervals is
`(1 - (1 - 2e)^(7r))/2`. With ideal Hamming lookup correction in each interval,
one-interval failure is `q = sum(a_w e^w (1-e)^(7-w))`, where the failure-pattern
counts by binary weight are `a = [0, 0, 21, 7, 28, 0, 7, 1]`; after r intervals it
is `(1 - (1 - 2q)^r)/2`. These are validation formulas, not substituted shot counts.

This is data-error correction with noiseless operations, not circuit-level fault
tolerance. A single reused check ancilla is appropriate only for this ideal-check
milestone. No gate/readout noise, routing, hardware experiment, surface-code
comparison, or physical-baseline result is claimed. Logical T is outside scope;
Clifford-only stabilizer simulation cannot supply a non-Clifford resource such as
magic-state injection.

## Primary implementation references

- [IBM: stabilizer codes and Steane generators](https://quantum.cloud.ibm.com/learning/en/courses/foundations-of-quantum-error-correction/stabilizer-formalism/stabilizer-codes)
- [Qiskit AerSimulator](https://qiskit.github.io/qiskit-aer/stubs/qiskit_aer.AerSimulator.html)
- [Qiskit Aer explicit Pauli channel](https://qiskit.github.io/qiskit-aer/stubs/qiskit_aer.noise.pauli_error.html)
- [QuantumCircuit conditional operations](https://quantum.cloud.ibm.com/docs/en/api/qiskit/qiskit.circuit.QuantumCircuit#if_test)

Opened for implementation on November 9, 2026. Package versions in the generated
records identify the software actually used.
