# Reproducibility and independent use

## Reference environment

The completed Windows run used Python 3.11.9 and the versions in `requirements.txt` (including pandas for the optional historical environment check). Original validation and final reports record NumPy, SciPy, scikit-learn, joblib and threadpoolctl. Create a fresh venv and install pinned packages as described in README. Initial package installation needs internet access; the research code itself has no external data/service dependency. No private V04 path or launcher is needed. The alternate `requirements-check.txt` documents versions available for the source checks; it is not evidence that the final metrics match there. Transitive package resolution and platform-specific wheels are not fully locked.

## Checks without repeating the closed experiment

```
python -B scripts/session01.py
python -B scripts/v06_checks.py
python -B scripts/v06_lab.py --help
python -B scripts/render_charts.py
```

The 11 unit checks use small artificial fixtures, including tiny model fitting; they do not train on or evaluate the original research population. Chart generation reads only the provided aggregate CSV. The original source and archived outcomes remain unchanged.

## Optional new independent reproduction by a reader

The following commands are documentation for a separate, newly generated research run after authorised release; they were **not** executed during candidate preparation. Never point them at an existing research evidence directory. Set OMP_NUM_THREADS, OPENBLAS_NUM_THREADS and MKL_NUM_THREADS to 1 (PowerShell `$env:NAME = "1"`; POSIX `export NAME=1`). Use the fresh venv's Python.

```
python -B scripts/v06_lab.py validate --run research_run_reproduction
```

This generates the seeded transaction/truth CSVs and manifest locally, fits both models, evaluates validation only and writes outputs to the new ignored directory. The generator is public, so reproduction is not blinded. Validation source/data/version hashes are checked before the separate final stage. To reproduce the historical *preselected* configuration in that new directory (not optimise it):

```
python -B scripts/v06_lab.py final --run research_run_reproduction --candidate rules_plus_if --budget 5
```

Do not change candidate or cutoff after seeing results. The historical experiment is closed; this is a visitor's independent reproducibility exercise, not a new confirmatory trial or permission to rerun the owner's original study. Compare against `results/aggregate_metrics.csv`. Small numerical differences or installation issues across dependency versions/platforms are possible. The script refuses to overwrite a completed final result; preserve outputs and report differences rather than patching results. It writes local ZIPs containing synthetic transaction-level truth/scores for personal use; do not commit them. No raw research truth or model binaries are supplied in this source archive.
