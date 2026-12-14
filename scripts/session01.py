"""Read-only teaching ledger inspection and environment check; no model training."""
import argparse
import csv
import platform
import sys
from decimal import Decimal
from pathlib import Path
from importlib import import_module, metadata

ROOT = Path(__file__).resolve().parents[1]

def inspect():
    with (ROOT / 'data/session01_transactions.csv').open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    ids = [r['transaction_id'] for r in rows]
    if len(set(ids)) != len(rows):
        raise ValueError('Duplicate transaction IDs')
    amounts = [Decimal(r['amount_eur']) for r in rows]
    if any(not a.is_finite() or a != a.quantize(Decimal('0.01')) for a in amounts):
        raise ValueError('Invalid amount')
    print('SESSION 01 — fictional teaching ledger (not research data)')
    print(f'Transactions: {len(rows)} | Unique IDs: {len(set(ids))}')
    print(f'Positive amounts: EUR {sum(a for a in amounts if a > 0):,.2f}')
    print(f'Credits: EUR {sum(a for a in amounts if a < 0):,.2f}')
    print(f'Signed total: EUR {sum(amounts):,.2f}')
    print(f'Absolute transaction value: EUR {sum(map(abs, amounts)):,.2f}')
    print('\nID     Supplier                  Amount EUR    Category')
    for r,a in zip(rows,amounts):
        print(f"{r['transaction_id']:<7}{r['supplier']:<26}{a:>12,.2f}    {r['category']}")
    print('\nNo model fitted, no anomaly truth labels read, no files changed.')

def environment():
    print(f'Python {platform.python_version()} | {platform.system()} | {platform.machine()}')
    required = [('numpy','numpy'),('pandas','pandas'),('scipy','scipy'),('scikit-learn','sklearn'),('joblib','joblib'),('threadpoolctl','threadpoolctl')]
    errors = 0
    for dist, mod in required:
        try:
            import_module(mod)
            print(f'{dist}: {metadata.version(dist)} — import PASS')
        except Exception as e:
            errors += 1
            print(f'{dist}: FAIL ({type(e).__name__})')
    try:
        from sklearn.ensemble import IsolationForest
        from sklearn.neighbors import LocalOutlierFactor
        from sklearn.preprocessing import RobustScaler
        from sklearn.decomposition import PCA
        print('Required ML classes: import PASS')
    except Exception as e:
        errors += 1
        print(f'Required ML classes: FAIL ({type(e).__name__})')
    print('Environment import check:', 'PASS' if not errors else 'REVIEW REQUIRED')
    print('Read-only check; no packages installed and no model trained.')
    return int(bool(errors))

if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--environment',action='store_true')
    args=p.parse_args()
    if args.environment:
        sys.exit(environment())
    inspect()
