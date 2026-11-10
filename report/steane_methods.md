# Steane memory and correction: method note

The implementation uses Qiskit Aer in stabilizer mode to store one logical qubit
in the seven-data-qubit Steane code. Both logical zero (Z basis) and logical plus
(X basis) are prepared. Stabilizer supports are {0,1,2,3}, {0,1,4,5}, and
{0,2,4,6}, each used for both X and Z checks; logical operators are transversal
X and Z. An ideal encoder prepares the superposition of the binary check-row
span, followed by transversal H for logical plus.

Each storage round applies independent I, X, Y, or Z to every data qubit with
probabilities 1-p, p/3, p/3, and p/3. One reusable ideal ancilla measures all six
checks. A three-bit lookup maps the Z-check syndrome to an X correction and the
X-check syndrome to a Z correction. Physical correction gates depend only on
these measured bits. Preparation, extraction gates, resets, and final readout
are ideal. Logical success is measured by final transversal parity in the
prepared basis. Every shot is retained; correction-disabled controls measure
the same checks but apply no recovery.

Validation covers all 21 single-data Pauli errors in both bases, including
logical recovery and the six post-correction stabilizer expectations. Tests
also exercise noiseless memories, repeated rounds, and a two-fault example
whose syndrome clears despite a logical failure. Independent statevector
preparation checks and classical Hamming-noise predictions provide additional
checks on the stabilizer simulation.

The sweep uses both bases, 1/3/5 rounds, four p values (0.001, 0.003, 0.01,
0.03), and correction on/off, with 10,000 shots per setting. Records preserve
seeds, versions, configuration IDs, resources, raw counts, and pointwise 95%
Wilson intervals. Eight qubits are simulated; CNOT count is 9 + 24r for r rounds.
This ideal-check experiment demonstrates data-error correction; it cannot
establish circuit-level fault tolerance or hardware advantage.

Implementation and conventions: [module](../src/quantum_memory/steane.py),
[integration guide](../docs/steane_integration.md).
Observed counts and uncertainty: [results](../data/steane/summary.md).
