# Evidence map for the integrated report

This map links the main report claims to repository evidence. Bibliographic
sources were checked for this draft on November 10, 2026. Team verification
and approval are still pending.

| Claim | Report location | Local evidence to check |
|:--|:--|:--|
| C01 | Abstract, settings | `configs/{physical,steane,surface}_sweep.json`; `report/comparison/checks.md` |
| C02 | Memory methods | `src/quantum_memory/{steane,surface}.py`; `src/qmem/baseline.py`; `docs/{steane,surface}_integration.md` |
| C03 | Surface first-round boundary | `docs/surface_integration.md`, “Round and boundary conventions”; `src/quantum_memory/surface.py` |
| C04 | Decoding uses syndrome/detector only | `src/quantum_memory/steane.py` (`apply_lookup_correction`); `src/quantum_memory/surface.py` (`make_matcher`, `logical_failures`) |
| C05 | All single faults and 487 tests | `tests/test_steane.py`, `tests/test_surface.py`; local `python -m pytest -q` run on November 10, 2026 |
| C06 | Figure 1, Table 1, selected counts and intervals | `report/comparison/summary.csv`; `report/comparison/figures/ler_vs_p.pdf`; `src/qmem/plots.py` |
| C07 | Correction on/off and model checks | `report/comparison/checks.md`; `src/qmem/analysis.py`; `src/qmem/reference.py` |
| C08 | Three pointwise Fisher tests | `report/comparison/summary.md`, final section; `src/qmem/stats.py` (`two_sample_pvalue`) |
| C09 | Table 2 resources | `report/comparison/summary.md`, “Resources”; `src/quantum_memory/{steane,surface}.py` |
| C10 | Saved raw outcomes and audits | `data/steane/audit.json`, `data/surface/audit.json`, both `data/*/results.jsonl` |
| C11 | Background and software attribution | Report references 1–5, using the linked publisher, IBM, and journal pages |

The intervals describe individual settings. The three listed Fisher p-values
are unadjusted results among 24 tests; none is below $0.05/24$.
