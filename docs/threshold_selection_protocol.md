# M44 operating-threshold selection protocol

**Status:** validation sensitivity analysis prepared; **deployment threshold remains null**.

The existing [evaluation protocol](evaluation_protocol.md) fixes frame-level train/validation/test separation and the historical synthetic comparator thresholds 0.85 and 0.99. Do not retune on the frozen test set. The reviewed KITTI synthetic dataset has 66 correlated corruptions per clean anchor; its sample-level precision/F1 cannot be interpreted as production prevalence.

## Pre-registration before selection

The project owner must record, before viewing a proposed deployment choice:

- Maximum acceptable clean-anchor and eligible-clean-anchor FPR, with denominators.
- Maximum human REVIEW workload in cases/day or percentage, and how REVIEW is counted.
- Relative cost of false alarms and missed mismatches, plus any minimum recall by error family/severity.
- Target population and prevalence assumptions; whether an operator can handle each alarm.
- Fresh holdout source, frame/anchor-level split, exclusion criteria and sample-size target.

No threshold is chosen until these values are fixed. If constraints are mutually infeasible, report the Pareto trade-off and keep `deployment_threshold = null`.

## Current validation-only sweep

Run `kitti_checker.threshold_tradeoff` on the existing `evaluation-v2/scores.csv`; the generated local `outputs/evaluation/threshold-tradeoff-20261211.json` contains all 100 thresholds and per-object/family/severity results. The CSV summary is `outputs/evaluation/threshold-tradeoff-20261211.csv`. It uses **1,474 validation samples / 22 clean anchors**, not the frozen test. These are exploratory values, not deployment approval.

| Threshold | Synthetic recall | Clean FPR | Eligible-clean FPR | REVIEW rate |
|---:|---:|---:|---:|---:|
| 0.85 | 16.87% | 0% | 0% | 63.64% |
| 0.99 | 36.36% | 36.36% | 100% | 63.64% |

The fixed frozen-test audit reported different denominators and outcomes (29 clean anchors and 1,914 corruptions); do not merge its rows into the validation sweep. The 0.99 threshold is not approved because eligible-clean false alarms are excessive. Natural Mismatch metrics remain N/A until independent review.

## Selection and confirmation

1. Apply only the pre-registered operating constraints to validation. Among feasible thresholds, select using the owner-approved utility/cost rule; report all ties and the exact rule.
2. Freeze the selected threshold and code/data hashes. Evaluate **once** on a fresh holdout whose frames/anchors were not used in selection or prior frozen-test tuning.
3. Report TP/FP/FN/TN, recall, precision, F1, clean and eligible-clean FPR, REVIEW rate, sample/object-level and family/severity breakdowns. Keep synthetic and natural results separate; state uncertainty at frame/anchor level.
4. If no fresh holdout or no acceptable threshold exists, maintain a manual pilot with no deployment threshold and record the reason. Revisions require a new validation/holdout cycle.
