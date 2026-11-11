# Independent review of the rotated surface memory

Prepared from the source, tests, and saved results on November 10, 2026 for
Anand's cross-review. Anand's approval is pending.

## Checks completed

- `src/quantum_memory/surface.py` generates distance-three rotated Z and X
  memories with nine data qubits, eight check qubits, and an explicit layout.
  `docs/surface_integration.md` records the logical Z top-row and logical X
  left-column supports.
- The only noisy operation in the production memory is one
  `DEPOLARIZE1(p)` on each data qubit per round. The channel equivalence test
  in `tests/test_surface.py` compares it with an explicit
  `PAULI_CHANNEL_1(p/3,p/3,p/3)`. Extraction, reset and final readout are ideal.
- `make_matcher` builds PyMatching from the configured detector error model.
  `logical_failures` passes only detector bits to the decoder and compares its
  predicted frame with the separate observable bit. Injected-fault labels and
  measured answers do not enter matching.
- `tests/test_surface.py` checks all 27 one-qubit X/Y/Z faults in each basis,
  with correction both on and off; it checks fired detectors and final logical
  recovery. Separate tests place faults at every round boundary and exhibit a
  two-fault logical failure. The full repository suite passed (487 tests).
- `scripts/audit_surface_results.py` re-decodes each saved raw outcome and
  verifies the 48-setting grid, 480,000 shots, denominators, Wilson intervals,
  resources, and model prediction. Its checked-in `data/surface/audit.json`
  reports `status: passed`. The integrated comparison reads these records
  without changing them and reports 120 records, 0 format problems.

## Points for the joint report

Stim's generated memory starts from product-state resets. Its first ideal
checks project the state into the code space; Steane's encoder prepares a full
codeword before the first storage channel. `docs/surface_integration.md`
explains the measured logical-memory observable under this ideal, independent
Pauli model. The joint methods state the boundary difference. The tests
establish logical-observable recovery under that
model, not equality of the complete two implementations' initial quantum
states. Both Qiskit and Stim depth fields use different definitions, so do
not compare them as a hardware-depth measurement.

## Team sign-off

- [ ] Anand checks this review against Dimitri's current source and agrees with
  the preparation-boundary wording.
- [ ] Dimitri verifies the surface description and figure labels in the joint
  report.
