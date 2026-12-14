# Methodology

The executed protocol is preserved in [ACCELERATED_PROTOCOL.md](ACCELERATED_PROTOCOL.md); [RESEARCH_PROTOCOL.md](RESEARCH_PROTOCOL.md) is the earlier proposal, not the executed design. Source code is authoritative where narrative differs.

**Question:** At equivalent review workloads, how do unsupervised anomaly models compare with conventional financial controls?

## Dataset and temporal integrity

Seed 60401; year 2025; 12,000 synthetic EUR postings; 120 fictional supplier IDs. 7,200 Jan–Jul, 2,400 Aug–Sep, 2,400 Oct–Dec. Each window contains exactly 3% injected anomalies (216/72/72), spread equally over amount, timing, context, duplicate, frequency and multivariate families. Legitimate unusual transactions, credits, seasonality and cold starts are included. Historical records are ordered by posting date then neutral transaction ID; within-day order is a proxy, not real timestamps. The separate 12-record teaching ledger never enters research fitting.

Truth is written separately; training rows are selected by time, with designed contamination rather than label-filtering. Historical features are extracted before updating history with each observed row, including prior validation rows when evaluating final records. No truth columns, future rows or numeric encodings of IDs enter fitting. Train-only RobustScaler; sign-specific supplier median/MAD fallback to category/sign peer or neutral values. See `History.feature` for exact equations and all 13 features. Generation templates recur; duplicate references favour explicit duplicate controls. No clean/oracle-assisted training experiment was performed.

## Comparators and model settings

| ID | Method |
|---|---|
| rules | Weighted prior duplicate, robust deviation, rare allocation, delay, weekend and frequency rules |
| robust | Maximum robust amount deviation, delay/10 and elevated frequency score |
| materiality | Absolute integer cents |
| isolation_forest | 150 trees, max_samples=256, seed 60401, auto contamination, single job |
| lof | 35 neighbours, novelty=True, auto contamination, single job |
| rules_plus_if | 2 × duplicate indicator + Isolation Forest unusualness; not the full rule set plus ML |

Both ML scores are negative `score_samples`, higher = more unusual; LOF scores unseen rows only. Fixed candidate set; no hyperparameter search. AP uses the scikit-learn definition (recall-increment-weighted precision, including score ties); top-K ranks ties by neutral transaction ID. K = ceil(N × budget/100), budgets 1/3/5/10%. Validation AP selection, P@5% tie break and fixed candidate order. Operator accepted `rules_plus_if` at 5% before test evaluation. Fixed validation kth-score cutoff 0.543157029960965, with >= comparison; ties or distribution shift can change workload.

## Financial measures

Precision = detected injected anomalies / reviewed rows; recall = detected / all injected anomalies. False positives mean flagged non-injected records, not proven valid transactions; missed anomalies mean unflagged injected records. AP is a ranked-list metric, not calibrated risk or fixed-budget precision. Value-weighted recall divides absolute cents of detected injected anomalies by all injected anomaly absolute cents. Preserve signed cents separately. Each method ranks unique transaction IDs, and cross-method exposure must not be added without deduplicating. No accounting or payment actions.

## Custody and scope

The original data manifest fixed splits before selection; validation read only training/validation features and validation labels (test files were hashed, not evaluated). The final stage recorded the frozen selection before reading reserved rows and labels, refitted unchanged models on the same historical data, and evaluated all six methods once. Local test truth was accessible, not independently blinded. The open generator makes future reproductions non-blind. Validation prevalence stress is fixed-seed subsampling of previously scored rows, not independent samples or model fits. No inference to actual ERP performance, fraud, loss or causation.

## Technical references

- Liu, Ting & Zhou (2008), *Isolation Forest*, ICDM. DOI: 10.1109/ICDM.2008.17.
- Breunig et al. (2000), *LOF: Identifying Density-Based Local Outliers*, SIGMOD. DOI: 10.1145/342009.335388.
- scikit-learn documentation: [novelty and outlier detection](https://scikit-learn.org/stable/modules/outlier_detection.html), [average precision](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.average_precision_score.html).
