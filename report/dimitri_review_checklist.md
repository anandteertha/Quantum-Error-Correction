# Anand's cross-review of Dimitri's module

Status: pending source availability. The local repository and origin advertise
only `main`, containing the older proposal/README before this work. No surface
module or surface error tests were available for review on November 9, 2026.
This checklist is prepared for the assigned review; it is not a completed review.

When Dimitri's implementation is supplied, verify:

- Both generated distance-three rotated memories use the intended logical basis
  and observable labels, and document the nine data and eight check qubits.
- The documented storage point receives one independent I/X/Y/Z channel per
  data qubit per round, with I = 1-p and X = Y = Z = p/3. Check Stim's precise
  channel parameter semantics, rather than assuming different depolarizing
  channel APIs use identical p conventions.
- Preparation, check gates, resets, and readout remain ideal. Initialization and
  final measurement boundaries align with the Steane conventions in
  `docs/steane_integration.md`.
- Detector and boundary construction matches those ideal checks and storage
  intervals. PyMatching uses check/detector results alone; no injected fault
  labels or known target logical answer reach the decoder.
- All 27 single-data Pauli errors are injected at the documented storage point
  and tested in both bases. Verify the final logical observable as well as check
  consistency; a cleared syndrome alone is insufficient.
- Repeat faults at each relevant time boundary. Include representative multiple
  faults that expose logical failures and make the test fail if correction is
  removed.
- Correction-disabled runs retain the same noise/check schedule, apply no
  recovery frame, and retain every shot. Nonzero detectors are not a reason to
  discard a shot.
- The 48-setting grid, denominator, uncertainty convention, seed, versions,
  configuration identifier, qubit counts, and gate counts are explicit.
- Inspect raw results for one agreed integration setting and independently
  recount logical failures. Resolve any schema/boundary difference before
  combining with Teng's baseline and Anand's sweep.

Record actual findings and file/line evidence here after source review. Do not
mark this review complete based on this checklist.
