# Evaluation

- Drafting: offline keyword drafter
- Samples: 30; runs: 1; generated 2026-12-04 19:42
- Note: the offline keyword rules were written while looking at this same sample, so these scores are optimistic and are not a held-out test. The unseen-data behaviour is described in DESIGN.md.

## Tags (run 1)
- Micro precision 1.000, recall 1.000, F1 1.000
- Exact tag-set match 30/30 (100.0%)
- F1 per run: 1.000

| tag | TP | FP | FN |
|---|---|---|---|
| woodworking | 5 | 0 | 0 |
| electronics | 6 | 0 | 0 |
| 3d_printing | 6 | 0 | 0 |
| laser_cutting | 0 | 0 | 0 |
| textiles | 5 | 0 | 0 |
| metalwork | 6 | 0 | 0 |
| software | 5 | 0 | 0 |
| repair | 9 | 0 | 0 |

## needs_review (run 1)
- Confusion: TP 4, FP 0, FN 0, TN 26
- Precision 1.000, recall 1.000, F1 1.000, accuracy 100.0%
- A false negative (a case staff wanted read but the tool did not flag) is the costly error.

## Cases that went wrong (run 1)
- None.

## Stability across runs
- Samples whose tags or flag changed between runs: 0/30
- Only one run: the offline drafter is deterministic.

## Time per draft (seconds)
- mean 0.000, median 0.000, p95 0.000, max 0.001, n=30
