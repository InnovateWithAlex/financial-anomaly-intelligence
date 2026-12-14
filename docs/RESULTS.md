# Historical research results

These aggregates are transcribed from the completed Windows study, not from a new run. 2,400 rows and 72 injected anomalies in each evaluation split. At 5%, every method reviews 120 rows.

![Average precision comparison](../charts/average-precision.svg)

| Method | Final precision | Final recall | False positives | Missed | Absolute EUR reviewed | Value-weighted recall | Legitimate unusual flagged /87 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Traditional controls | 17.50% | 29.17% | 99 | 51 | 706,259.16 | 34.40% | 16 |
| Robust statistics | 9.17% | 15.28% | 109 | 61 | 1,758,998.39 | 17.53% | 66 |
| Absolute-value ranking | 1.67% | 2.78% | 118 | 70 | 3,722,975.55 | 20.09% | 26 |
| Isolation Forest | 9.17% | 15.28% | 109 | 61 | 799,588.12 | 22.68% | 19 |
| LOF novelty | 20.00% | 33.33% | 96 | 48 | 320,199.14 | 21.93% | 11 |
| Duplicate rules + IF | 15.00% | 25.00% | 102 | 54 | 795,583.75 | 27.63% | 17 |


The validation-selected hybrid remained highest by final AP (0.250023 approximately); LOF led at 120 reviews (24/72), whereas traditional controls led at 24 and 72 reviews. At 240 reviews, traditional controls and hybrid tied at 30/72. This is descriptive evidence from one synthetic population, not proof of superiority. The hybrid is not retrospectively replaced.

## Fixed cutoff versus fixed budget

At the fixed validation-derived threshold, the selected hybrid flagged 126 final records (5.25%), including 19 injected anomalies, 107 non-injected records and 53 missed injected anomalies. At fixed top-K=120 it flagged 18 injected anomalies. These are different operating policies.

## Materiality and failure cases

Traditional controls captured 34.40% of injected absolute value versus LOF's 21.93%, even though LOF captured more injected cases. The largest-value ranking reviewed EUR 3.72m absolute exposure while finding 2/72. These are neither losses nor savings. Rules and hybrid detected 12/12 injected duplicates. LOF detected 7/12 timing and 7/12 amount cases; rules, hybrid and LOF missed all 12 frequency cases. Legitimate unusual flagging and missed cases remain meaningful limitations.

`results/aggregate_metrics.csv` includes all 48 historical method/budget rows, signed and absolute cents, family counts and legitimate-unusual counts. `results/experiment_summary.json` includes the fixed-cutoff aggregates, split reconciliation and validation prevalence sensitivity. The charts are derived directly from those aggregate values. No row-level truth, scores or original evidence archive is included.
