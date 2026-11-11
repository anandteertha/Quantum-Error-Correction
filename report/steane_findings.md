# Observed Steane memory findings

The completed sweep contains 48 settings and 480,000 simulated shots, including
both target bases and correction-disabled controls. In each of the 24 matching
basis/round/noise settings, the correction-enabled sample had fewer logical
failures than its disabled control. The two modes use distinct simulator seeds.
The cross-code comparison is reported separately in
[`report/comparison/summary.md`](comparison/summary.md).

For five storage rounds at p = 0.03:

| Basis | Correction | Failures / shots | Logical failure rate | Pointwise 95% Wilson interval |
|:--|:--|--:|--:|:--|
| Z | on | 374 / 10,000 | 3.74% | 3.39% to 4.13% |
| Z | off | 3,826 / 10,000 | 38.26% | 37.31% to 39.22% |
| X | on | 374 / 10,000 | 3.74% | 3.39% to 4.13% |
| X | off | 3,814 / 10,000 | 38.14% | 37.19% to 39.10% |

At p = 0.001, every corrected setting observed zero failures. For any one such
10,000-shot setting, the pointwise Wilson upper bound is approximately 0.0384%;
zero observed failures do not establish a zero underlying logical error rate.
Longer runs would be needed to estimate those very small probabilities precisely.
The sweep uses a single code distance and does not measure a threshold.

The [raw-count audit](../data/steane/audit.json) passed for every setting. The
largest absolute difference from the independent ideal-channel prediction was
2.254 binomial standard deviations. This is a model-consistency diagnostic,
not a formal multiple-comparison test. All 218 tests passed, including recovery
of every single-data Pauli fault in each target basis and a counterexample to
using zero syndrome alone as evidence of successful recovery.

The gate/check model is deliberately ideal. Multiple data errors remain capable
of logical failure; noisy extraction and realistic gate costs could change the
comparison. The [integrated comparison](comparison/summary.md) includes
the physical baseline and surface memory. The [independent surface review](dimitri_review_checklist.md)
records the preparation-boundary qualification; Anand's sign-off is pending.

Evidence: [all observed counts and intervals](../data/steane/summary.md),
[JSONL records](../data/steane/results.jsonl),
[circuit and tests](../tests/test_steane.py), and
[method note](steane_methods.md).
