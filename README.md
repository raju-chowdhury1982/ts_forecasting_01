# Store Sales Forecasting

Leakage-safe educational forecasting project for Kaggle's **Store Sales - Time Series Forecasting** data.

## Objective

Predict daily `sales` for each of 54 stores × 33 product families over 2017-08-16 through 2017-08-31 (16 calendar days).

## Environment

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
```

## Reproduce Phases 0–13

```bash
MPLCONFIGDIR=/tmp/store_sales_mpl XDG_CACHE_HOME=/tmp/store_sales_cache \
  .venv/bin/python src/data/validate_store_sales.py

MPLCONFIGDIR=/tmp/store_sales_mpl XDG_CACHE_HOME=/tmp/store_sales_cache \
  .venv/bin/python src/analysis/profile_temporal.py

MPLCONFIGDIR=/tmp/store_sales_mpl XDG_CACHE_HOME=/tmp/store_sales_cache \
  .venv/bin/python src/analysis/test_assumptions.py

MPLCONFIGDIR=/tmp/store_sales_mpl XDG_CACHE_HOME=/tmp/store_sales_cache \
  .venv/bin/python src/features/build_features.py

.venv/bin/python src/models/select_candidates.py

LOKY_MAX_CPU_COUNT=8 MPLCONFIGDIR=/tmp/store_sales_mpl \
  XDG_CACHE_HOME=/tmp/store_sales_cache \
  .venv/bin/python -m src.evaluation.backtest_models

MPLCONFIGDIR=/tmp/store_sales_mpl XDG_CACHE_HOME=/tmp/store_sales_cache \
  .venv/bin/python -m unittest discover -s tests -v
```

Raw files under `data/raw/store_sales/` are immutable. Generated evidence belongs under `artifacts/`; reusable logic belongs under `src/`.

## Data acquisition

The Kaggle competition files are intentionally excluded from Git because `train.csv` exceeds GitHub's standard per-file limit and competition data should not be redistributed through this repository.

Download the files from the [Store Sales competition data page](https://www.kaggle.com/competitions/store-sales-time-series-forecasting/data) and place them under:

```text
data/raw/store_sales/
├── train.csv
├── test.csv
├── stores.csv
├── transactions.csv
├── holidays_events.csv
├── oil.csv
└── sample_submission.csv
```

Expected SHA-256 checksums and dimensions are recorded in `artifacts/reports/phase1/data_manifest.json`.
