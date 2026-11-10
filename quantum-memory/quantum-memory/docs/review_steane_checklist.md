# Review of the Steane syndrome table and correction tests

My review task from the plan: Anandteertha's syndrome table and correction tests.

## 1. Code definition

Ask for the 6 stabilizers and the logical operators as Pauli strings, in the qubit order
of the module, and run

    python -m qmem check-code --stabilizers IIIXXXX,IXXIIXX,XIXIXIX,IIIZZZZ,IZZIIZZ,ZIZIZIZ \
        --logical-x XXXXXXX --logical-z ZZZZZZZ

(that example is the textbook layout). It checks that the stabilizers commute and are
independent, that X_L and Z_L commute with all of them and anticommute with each other,
that all 21 single qubit errors have their own syndrome, and that the distance is 3.
It prints the syndrome table in the same qubit order, so I can compare it line by line
with the table in the module.

## 2. Syndrome table

* [ ] All 21 single qubit errors (X, Y, Z on each of the 7 data qubits), plus the no error case.
* [ ] X on a qubit only fires Z type checks, Z only fires X type checks, Y fires both.
* [ ] The table matches the `check-code` output exactly (same check order).
* [ ] X part and Z part are decoded separately from their own 3 bit syndromes.
  A single 64 entry table filled only with the 21 single errors does not know what to do
  with X on one qubit plus Z on another qubit, which happens at second order.

## 3. Correction tests

* [ ] All 21 single errors, in both bases, with the decoder on.
* [ ] The test checks the logical value after correction, not only that the syndrome
  becomes zero (a wrong correction can clear the syndrome and still flip the logical).
* [ ] Noiseless runs (p = 0) never fail, both bases, with and without correction.
* [ ] Optional: every weight 2 X error gives a logical failure with correction on. This is a
  property of the Steane code with any decoder that fixes all single errors, so it is a good
  check that the decoder does what we think.
* [ ] If corrections are tracked classically (Pauli frame), the final readout includes the frame.

## 4. Experiment settings

* [ ] Noise is `pauli_error` with p/3 each (or `qmem.noise.qiskit_storage_error`), not
  `depolarizing_error(p, 1)`.
* [ ] Noise only on the 7 data qubits, once per round, before the checks. Ancillas, gates,
  reset and measurement are ideal.
* [ ] r rounds means r noise steps, each followed by checks and correction.
* [ ] Correction off: no decoding at all, the logical value is read from a weight 3
  operator, and `readout_weight: 3` is in the result.
* [ ] Uses the seed from the runner (`seed_simulator=seed`).

## 5. Numbers

With correction on, every result must match the exact value for the lookup decoder.
The analysis tests this automatically ("Steane matches the exact lookup decoder value"
in `report/checks.md`). Single values:

    python -m qmem expected --code steane --p 0.01

For example p = 0.01 gives 9.05e-4 per round. At 10,000 shots that is only about 9
failures for one round, so small differences will not show. A FAIL there usually means
the noise convention or the decoder is off.
