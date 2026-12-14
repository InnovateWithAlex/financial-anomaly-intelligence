# Financial Anomaly Intelligence

**Find the unusual. Investigate what matters.**

A reproducible, CPU-based Python research engine exploring whether unsupervised machine learning improves traditional financial controls under constrained investigation capacity. App Studio technical research showcase; no dashboard, external service, or real financial records required.

## Business question

A finance team has limited time to investigate unusual transactions. Does an anomaly detector identify useful cases beyond existing rules, statistical screening and materiality ranking? Compare methods at the same number of reviews, rather than assuming that AI is always better.

## Historical findings

![Held-out detection results at equal review budget](charts/budget-5.svg)

| Method | Validation AP | Final AP | Final hits / 72 (120 reviews) |
|---|---:|---:|---:|
| Traditional controls | 0.2594 | 0.2296 | 21 |
| Robust statistics | 0.0642 | 0.0620 | 11 |
| Absolute-value ranking | 0.0332 | 0.0284 | 2 |
| Isolation Forest | 0.0819 | 0.0706 | 11 |
| LOF novelty | 0.1537 | 0.1589 | 24 |
| Duplicate rules + IF | 0.2627 | 0.2500 | 18 |


The hybrid was selected **before** the reserved evaluation by validation average precision (AP). It retained the highest final AP, but LOF captured the most injected anomalies at the 5% review budget. Traditional controls captured all 12 injected duplicate-reference cases. None of these three detected a frequency anomaly at that budget. No post-test reselection was made.

![Review capacity comparison](charts/review-budget.svg)

- 12,000 fictional EUR transactions; 120 suppliers; 13 point-in-time features.
- 7,200 training / 2,400 validation / 2,400 reserved final; 3% designed anomaly prevalence in each.
- Isolation Forest, LOF novelty mode and four comparator rankings (including the duplicate+IF hybrid).
- 11 original automated checks; 48 historical evaluation combinations independently recalculated at research closure.

See [methodology](docs/METHODOLOGY.md), [results and interpretation](docs/RESULTS.md), [aggregate data](results/aggregate_metrics.csv), and [reproducibility](docs/REPRODUCIBILITY.md).

## Run locally

Python 3.11.9 and the pinned reference dependencies are recommended for comparison with the historical Windows run. Create a fresh virtual environment; no previous App Studio project or private repository is required. From the repository root:

```powershell
py -3.11 -m venv .venv
$Python = ".\.venv\Scripts\python.exe"
& $Python -m pip install -r requirements.txt
& $Python -B scripts/session01.py --environment
& $Python -B scripts/v06_checks.py
```

Linux/macOS: use `python3.11 -m venv .venv` and `.venv/bin/python` in place of `$Python`. The exact historical pins were used on Windows; a fresh installation with these pins has not been independently verified here. See the alternate source-check environment in `requirements-check.txt`. Do not silently substitute versions and call the result an exact reproduction.

For a **new, separate synthetic reproduction**, see [reproducibility](docs/REPRODUCIBILITY.md). The historical study is closed. Source-only checks do not regenerate or evaluate its held-out population. To regenerate the included charts without training, run `python scripts/render_charts.py` (standard library only).

## Scope and limitations

Anomaly scores are not probabilities of fraud, evidence of accounting error or proof of wrongdoing. Flagged transaction value is exposure, not actual financial loss or savings. This is one seeded synthetic experiment, with procedural rather than independent blinding. It cannot establish real-world detection efficacy. No journals, payments or other accounting actions are automated. The generator is openly specified; a public recreation is not a new blind test.

Original source and documentation are intended for the authorised MIT source release; see `LICENSE` for terms and [third-party notices](THIRD_PARTY_NOTICES.md). Dependencies remain separately licensed. No wheels, installed dependencies, model binaries, transaction-level evaluation exports or private history are distributed.
