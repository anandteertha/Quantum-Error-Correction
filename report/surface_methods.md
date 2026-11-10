# Surface-code memory: method

**Setup.** Distance-3 rotated surface code with 9 data qubits (D) and 8 check qubits
(4 X-checks, 4 Z-checks). Stim generates the circuits and PyMatching decodes them.
We store logical |0> (Z basis) and logical |+> (X basis).

```
y\x    0   1   2   3   4   5   6
  0    .   .  X0   .   .   .   .
  1    .  D0   .  D1   .  D2   .
  2    .   .  Z0   .  X1   .  Z1
  3    .  D3   .  D4   .  D5   .
  4   Z2   .  X2   .  Z3   .   .
  5    .  D6   .  D7   .  D8   .
  6    .   .   .   .  X3   .   .
```

Logical Z is the top row (D0 D1 D2) and logical X is the left column (D0 D3 D6).

**Each round.** Every data qubit gets an X, Y or Z error with probability p/3 each
(no error with probability 1 - p). Then all 8 checks are measured. After the last
round, the data qubits are read out. Only the stored data is noisy; resets, check
gates and measurements are perfect.

**Decoding.** PyMatching uses only the check results. It predicts whether the
logical value flipped, and we undo that flip in software. With correction off, we
use the raw readout. Every shot is counted.

**Tests.** We inject each of the 27 single errors (X, Y, Z on each data qubit) in
both bases. The checks that fire match the layout, and the logical value is
recovered. Without correction, errors on the logical's qubits cause failures.
Other tests cover errors in every round, a two-error case the decoder gets
wrong, and noise-free runs.

**Experiments.** Both bases; 1, 3 and 5 rounds; p = 0.001, 0.003, 0.01, 0.03;
correction on and off; 10,000 shots each; 95% Wilson confidence intervals.

**Run.**

```
pip install -e ".[test]" -r requirements-surface.txt
python -m pytest -q
python -m quantum_memory.run_surface --config configs/surface_sweep.json --output data/surface
```
