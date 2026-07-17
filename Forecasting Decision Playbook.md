# Forecasting Decision Playbook

Last updated: 2026-07-17

## 1. Project charter and forecast contract

Forecast daily sales for every Store × Product Family pair in the Kaggle test window. Training ends 2017-08-15; forecasts cover 2017-08-16 through 2017-08-31 inclusive, which is **16 calendar days** and 28,512 predictions. The user described “15 days after” training; the actual test file governs the contract.

- **Target:** `sales`, including valid fractional units.
- **Entity grain:** 54 stores × 33 families = 1,782 series.
- **Output:** nonnegative point forecast for every test `id`.
- **Primary objective:** RMSLE-compatible competition evaluation; later reports will also use interpretable scale-sensitive and scale-free metrics.
- **Forecast origin:** after all records through 2017-08-15 are available.
- **Known future:** test dates, store/family keys, test `onpromotion`, calendar/payday features, static store metadata, and correctly resolved holiday features.
- **Observed past only:** sales, transactions, and realized oil prices.
- **Events:** public-sector payday effects on the 15th and last day of each month; the 2016-04-16 Ecuador earthquake and subsequent relief-demand regime.
- **Scope:** educational competition analysis.

### Phase 0 gate

**Status: passed.** The target, 1,782-series grain, 16-day horizon, forecast origin, nonnegative output, RMSLE-compatible objective, known-future inputs, observed-past-only inputs, and leakage prohibitions are precise and executable.

## 2. Dataset card and governance

Source: `https://www.kaggle.com/competitions/store-sales-time-series-forecasting/data`. Local source files were supplied by the user and copied into `data/raw/store_sales/`. Competition access does not imply unrestricted redistribution; use is restricted to this educational project.

The immutable manifest is saved at `artifacts/reports/phase1/data_manifest.json`. It records all seven filenames, dimensions, byte sizes, and SHA-256 checksums. The raw files remain under `data/raw/store_sales/`.

| File | Role |
|---|---|
| `train.csv` | Historical target and known promotion counts |
| `test.csv` | Binding future IDs/dates/entities and known promotions |
| `stores.csv` | Static store metadata |
| `transactions.csv` | Observed-past store traffic proxy; unavailable in test |
| `holidays_events.csv` | Known calendar events with national/regional/local and transfer semantics |
| `oil.csv` | Macro covariate with missing/non-calendar dates and uncertain publication timing |
| `sample_submission.csv` | Required output key/shape contract |

## 3. Data dictionary and time semantics

| Table/field | Semantics |
|---|---|
| `train.id` / `test.id` | Unique row/submission identifier |
| `date` | Ecuador local calendar date; daily frequency |
| `store_nbr` | Store entity key; all 54 map to `stores.csv` |
| `family` | Product-family entity key; 33 stable labels |
| `sales` | Daily family sales at a store; nonnegative and fractional values are valid |
| `onpromotion` | Number of promoted items in a family/store/date; known for test |
| Store city/state/type/cluster | Static attributes |
| `transactions` | Realized store-date transaction count; observed after the sales day |
| `dcoilwtico` | Daily oil price on listed market dates; explicit and weekend/holiday gaps exist |
| Holiday fields | Event date/type/scope/name/description/transfer status; multiple events may share dates |

Training covers 2013-01-01 through 2017-08-15 on 1,684 observed dates. Test begins the next day and contains 16 dates through 2017-08-31. Four Christmas dates (2013–2016) are absent from the entire training panel and confirmed as national Christmas holidays; they are closures/not-applicable, not observed zero sales.

## 4. Quality report

### Phase 1 saved evidence

- `artifacts/reports/phase1/quality_report.md`
- `artifacts/reports/phase1/quality_report.json`
- `artifacts/reports/phase1/data_manifest.json`
- `artifacts/reports/phase1/feature_availability.csv`
- `src/data/validate_store_sales.py`

### Findings

- `train.csv`: 3,000,888 rows; no missing fields, duplicate IDs, duplicate date/store/family keys, negative sales, or negative promotions.
- Every observed date has exactly 1,782 rows and every Store × Family series has exactly 1,684 observations.
- `test.csv`: 28,512 rows = 16 × 1,782; no missing/duplicate keys and no train/test key or ID overlap.
- `stores.csv` maps every train/test store exactly once. Sample submission IDs exactly match test IDs.
- 939,130 target rows (31.30%) are observed zeros; 462,113 positive rows are fractional and valid.
- Transactions cover 91.81% of the theoretical store-date grid and have two dates with no records anywhere; absence must not be confused with zero.
- Oil has 43 explicit missing observations (3.53%); calendar missingness is 31.04% including weekends/market holidays.
- Holidays have no exact duplicates, but 69 rows occur on non-unique dates because distinct scopes/events can coincide.

### Phase 1 gate

**Status: passed with documented limitations.** Christmas closures, transaction availability, oil publication/filling, holiday-transfer resolution, and competition-use restrictions must be carried forward.

## 5. Exploratory findings

### Phase 2 saved evidence

- `data/processed/v1/series_profile_v1.csv`
- `data/processed/v1/family_profile_v1.csv`
- `data/processed/v1/store_profile_v1.csv`
- `data/processed/v1/daily_total_profile_v1.csv`
- `artifacts/reports/phase2_3/phase2_3_report.json` and `.md`

### Population and distribution

- Target median is 11, mean 357.78, p99 5,507, maximum 124,717, and skewness 7.36. The distribution is nonnegative, zero-heavy, highly right-skewed, and heterogeneous in scale.
- Series classes: 849 dense, 703 intermittent, 177 highly intermittent, and 53 all-zero.
- Median series has 1,168 positive days and 30.64% zero days. The latest first positive sale is 2017-07-10, so cold-start behavior is material.
- Grocery I, Beverages, Produce, Cleaning, and Dairy dominate total scale; low-volume families have much higher zero rates.

### Phase 2 learnability gate

**Status: passed with segment-specific strategies.** Four-plus years of history, a balanced panel, known test promotions, and strong shared structure support the 16-day task. A global/panel model should share strength, while all-zero, intermittent, cold-start, and high-value segments require separate evaluation/fallback behavior.

## 6. Statistical assumptions and diagnostic evidence

### Phase 3 temporal evidence

- Aggregate log sales have a positive long-run trend; the fitted descriptive log-linear slope is 0.000596 per calendar day.
- Autocorrelation is strong at lag 1 (0.766), lag 7 (0.846), lag 14 (0.822), lag 28 (0.783), and lag 365 (0.580).
- The periodogram's strongest actionable seasonal peak is 7 days (10.68% of power after diagnostic interpolation); long-period peaks also reflect trend and limited history.
- Weekend patterns are strong: Sunday and Saturday aggregate means are highest; Thursday is lowest. December is the highest mean-sales month.
- Public-sector payday dates have 1.41% higher aggregate mean sales than other dates. This is an association requiring out-of-sample verification.
- Promoted rows average substantially more sales (+618.94%) than non-promoted rows, but selection/confounding prevents causal interpretation.
- Mean aggregate sales in the eight weeks after the 2016-04-16 earthquake are 8.37% above the preceding eight weeks. Relief efforts and trend/seasonality may all contribute.
- A robust log-total screen flags January 1 in each year as anomalously low; these are likely closure/event effects and remain unchanged.
- Maximum absolute CUSUM occurs at 2015-05-29; this is a candidate change point, not proof of a single break.

### Saved figures

- `artifacts/figures/phase2_3/daily_total_sales.png` and `.svg`
- `artifacts/figures/phase2_3/calendar_patterns.png` and `.svg`
- `artifacts/figures/phase2_3/family_scale_and_zeros.png` and `.svg`
- `artifacts/figures/phase2_3/series_positive_day_heatmap.png` and `.svg`
- `artifacts/figures/phase2_3/earthquake_window.png` and `.svg`

### Phase 3 gate

**Status: passed for feature and validation design.** Weekly, annual, calendar, trend, promotion, payday, and event/regime structure justify later baselines/features. All effects are descriptive until confirmed through chronological out-of-sample comparisons.

## 7. Decision log

### DEC-0001

- **Date and phase:** 2026-07-17, Phase 0
- **Question:** What is the binding forecasting contract?
- **Evidence:** `train.csv` ends 2017-08-15; `test.csv` contains 16 dates from 2017-08-16 through 2017-08-31 and all 1,782 Store × Family pairs.
- **Assumptions and limitations:** Competition test structure defines the batch horizon; operational latency outside the competition is not supplied.
- **Decision:** Forecast nonnegative sales for each test ID using only forecast-origin-safe information.
- **Next action and trigger:** Validate schemas, time coverage, availability, and contamination.
- **Artifacts/code:** `configs/data.yaml`, `IMPLEMENTATION_PLAN.md`.

### DEC-0002

- **Date and phase:** 2026-07-17, Phase 1
- **Question:** Is the new dataset temporally and structurally trustworthy for forecasting?
- **Evidence:** Complete 1,782-row grid on all 1,684 observed dates; no target/key missingness or duplication; clean 16-day test boundary; valid store/submission joins.
- **Assumptions and limitations:** Christmas closures are absent, transactions are past-only, oil timing is incomplete, and holiday transfers require processing.
- **Decision:** Pass Phase 1 with documented limitations and preserve all raw files unchanged.
- **Next action and trigger:** Profile series heterogeneity and temporal structure before selecting tests/features/models.
- **Artifacts/code:** `artifacts/reports/phase1/`, `src/data/validate_store_sales.py`.

### DEC-0003

- **Date and phase:** 2026-07-17, Phase 2
- **Question:** Can one uniform univariate strategy serve all 1,782 series?
- **Evidence:** 849 dense, 703 intermittent, 177 highly intermittent, 53 all-zero; scale and zero rates differ sharply by family/store; late first sales occur through 2017-07-10.
- **Assumptions and limitations:** Classification thresholds are descriptive routing aids, not final model-selection rules.
- **Decision:** Favor global/panel candidates with segment-aware metrics and fallback baselines. Preserve zero forecasts as a candidate for all-zero series.
- **Next action and trigger:** Design baselines and candidates only after Phase 4 tests and transformation decisions.
- **Artifacts/code:** `data/processed/v1/series_profile_v1.csv`, `artifacts/figures/phase2_3/series_positive_day_heatmap.png`.

### DEC-0004

- **Date and phase:** 2026-07-17, Phase 3
- **Question:** Which temporal structures deserve later validation?
- **Evidence:** Strong lag-7/14/28 and meaningful lag-365 autocorrelation, weekly spectral power, calendar differences, trend, promotion/payday associations, and an earthquake regime shift.
- **Assumptions and limitations:** Aggregate association is not causal and may not generalize uniformly by series.
- **Decision:** Carry weekly/annual lags, calendar/payday, promotion, trend, holiday, earthquake/regime, and origin-safe oil/transaction-lag candidates forward. Require fold-safe construction and ablation.
- **Next action and trigger:** Phase 4 tests only where outcomes change transformations, features, validation, or candidate families.
- **Artifacts/code:** `artifacts/reports/phase2_3/`, `artifacts/figures/phase2_3/`.

## 8. Transformations and feature availability

No target imputation, rounding, clipping, or outlier deletion is approved. Fractional sales and observed zeros are preserved. Christmas closures remain not-applicable. Future transformations must be fitted inside folds. Candidate features are weekly/annual lags, shifted rolling values, calendar/payday, test-known promotions, scoped/transferred holidays, static store metadata, earthquake regime, origin-safe oil, and lagged transactions.

## 9. Validation and backtesting design

Chronological rolling-origin validation is mandatory. Fold horizon must match the 16-day test horizon. Exact origins will be designed after Phases 2–3 establish learnability and regime coverage.

## 10. Baselines

Not started.

## 11. Experiment registry and model comparisons

No experiments run.

## 12. Residual, interval, subgroup, and stability diagnostics

Not started.

## 13. Selected model and rejected alternatives

No model selected.

## 14. Final forecast and business interpretation

Not started.

## 15. Deployment, monitoring, retraining, and rollback plan

Not started.

## 16. Limitations, risks, open questions, and change history

- Competition terms govern access; unrestricted redistribution is not assumed.
- Transactions are unavailable in test and cannot be used contemporaneously.
- Oil publication timing is not explicit in the local files.
- Holiday transfers require careful semantic resolution.
- Christmas closures, cold starts, 53 all-zero series, 880 intermittent/highly intermittent series, and earthquake effects require segment-aware handling.
- Promotion, payday, oil, and event effects are associative until chronological validation establishes predictive value.

### Change history

| Date | Change |
|---|---|
| 2026-07-17 | Replaced the prior CPG project with Store Sales data and initialized the Phase 0–3 plan/playbook. |
| 2026-07-17 | Completed Phase 0 contract, Phase 1 validation, Phase 2 population profiling, and Phase 3 temporal diagnostics; recorded DEC-0002–DEC-0004. |
