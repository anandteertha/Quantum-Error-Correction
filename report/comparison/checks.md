# Consistency checks

9 pass, 0 warn, 0 fail.

## [PASS] Result format

120 records, 0 errors, 0 warnings

## [PASS] Coverage of the config grid

every configured setting has results

## [PASS] Team records read as they are (schema 1, accepted_shots = shots, agreed noise model)

120 records from the Steane/surface/physical folders, 0 problems; the files themselves are never changed

## [PASS] Physical baseline matches (1 - (1 - 4p/3)^r) / 2

24 settings tested, 0 flagged (FAIL if p-value < 0.001/24, Bonferroni); smallest p-value 0.0052 (physical Z r=3 p=0.003 correction=off)

## [PASS] Steane matches the exact lookup decoder value

24 settings tested, 0 flagged (FAIL if p-value < 0.001/24, Bonferroni); smallest p-value 0.096 (steane Z r=1 p=0.03 correction=on)

## [PASS] Correction off matches (1 - (1 - 4p/3)^(r w)) / 2

48 settings tested, 0 flagged (FAIL if p-value < 0.001/48, Bonferroni); smallest p-value 0.023 (steane Z r=1 p=0.003 correction=off)

## [PASS] Z and X bases agree (both codes are symmetric under this noise)

60 pairs tested, 0 flagged (Bonferroni over 60); smallest p-value 0.0016 (physical r=3 p=0.003 correction=off)

## [PASS] Rounds are consistent with one per-round rate

48 settings tested, 0 flagged (Bonferroni over 48); smallest p-value 0.18 (steane Z r=1 p=0.03 correction=on)

## [PASS] Correction on versus off

pointwise two-sided Fisher p < 0.05: on lower in 48 settings, higher in 0; these tests are unadjusted for the 48 comparisons
