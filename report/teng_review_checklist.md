# Dimitri's cross-review of Teng's baseline and statistics

Status: pending source availability. As of November 10, 2026, `main` has no
physical-memory baseline, runner or statistics module. This checklist is
prepared for the assigned review; it is not a completed review.

When Teng's implementation is available, verify:

- The unencoded memory applies the agreed channel once per round (I = 1-p,
  X = Y = Z = p/3) and is read out in each basis. Its failure rate should match
  `(1 - (1 - 4p/3)^r) / 2`, since X and Y flip a Z readout and Z and Y flip an X readout.
- The baseline uses the same rounds, p values, shot counts, seeding rule and
  record fields as the Steane and surface sweeps, so all three can be combined.
- Confidence intervals: two-sided 95% Wilson (or another stated method) with a
  positive upper bound at zero failures and exact 0/1 bounds at the extremes.
  The Steane and surface modules give 0.000384 for 0/10,000. Check
  floating-point residue at zero failures; a lower bound of about 1e-18 instead
  of 0 appeared for 0/200 with the shared formula.
- The runner loads `results.jsonl` from `data/steane` and `data/surface` without
  changing them, checks `shots == accepted_shots`, and does not mix
  correction-off controls across codes. The surface and Steane readouts use
  logical operators of different weight (3 vs 7), so their uncorrected rates differ for that reason alone.
- Plots and tables give the denominator, the interval method, and whether a
  comparison is pointwise or covers the whole grid.
- One command produces all comparisons, as required by the plan.

Record actual findings and file/line evidence here after source review.
