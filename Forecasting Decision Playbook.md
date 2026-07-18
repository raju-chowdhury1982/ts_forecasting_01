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

### Phase 4 assumption and hypothesis evidence

- The aggregate log1p level gives conflicting stationarity evidence: trend-ADF rejects a unit root (p=0.000095), while trend-KPSS rejects trend stationarity at its reported lower p-value bound (p=0.01). Raw-level stationarity is therefore not imposed as a universal model requirement.
- First-differenced and lag-7-differenced log1p totals give concordant evidence consistent with trend stationarity: ADF p-values are below 3.1e-20 and KPSS does not reject (reported p-value bound 0.10). Both transformations proceed to fold-fitted comparison; neither is selected in-sample.
- Weekday indicators add material signal beyond linear trend over the full sample (F=94.39, p=2.54e-102, partial R²=0.253) and the most recent 730 observations (F=42.54, p=1.58e-44, partial R²=0.261).
- A local post-earthquake level coefficient is positive but not conventionally significant or stable: +22.27% over ±56 days (HAC p=0.065), +16.08% over ±84 days (p=0.090), and +9.93% over ±112 days (p=0.270). The earthquake indicator remains an ablation candidate, not a required regime.
- An omnibus CUSUM test rejects stability for a log-sales trend-and-weekday regression (statistic 2.474, p=9.66e-06). This supports validation across multiple historical regimes, but does not identify a causal break or validate the exploratory 2015-05-29 candidate date.
- Residual autocorrelation, variance, and distribution tests are deferred until model residuals exist. Cointegration/Granger tests and mass per-series testing have no decision-linked role at this phase.

### Phase 4 saved evidence and gate

- `artifacts/reports/phase4/phase4_report.json` and `.md`
- `artifacts/figures/phase4/earthquake_intervention_sensitivity.png` and `.svg`
- `src/analysis/test_assumptions.py` and `tests/test_assumptions.py`

**Status: passed for transformation, baseline, and validation design.** Require a weekly seasonal baseline; compare transformations and structural models only out of sample; use folds spanning distinct regimes; do not hard-code the earthquake effect.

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

### DEC-0005

- **Date and phase:** 2026-07-18, Phase 4
- **Question:** Which statistical assumptions should constrain transformations, baselines, and validation?
- **Evidence:** Conflicting ADF/KPSS evidence for aggregate log1p levels; concordant evidence after first or lag-7 differencing; stable, material weekday contribution in full and recent samples; significant omnibus instability; earthquake coefficients that weaken from +22.27% to +9.93% and remain above p=0.05 across sensitivity windows.
- **Assumptions and limitations:** Tests use aggregate observed daily totals, Christmas closures are excluded as not-applicable, p-values depend on stated trend/lag/bandwidth specifications, and aggregate results do not establish every bottom-level series behavior.
- **Decision:** Require seasonal-naive lag-7 baseline and regime-spanning chronological folds. Compare log1p, differencing/detrending, and structural candidates inside folds. Keep earthquake features optional pending ablation; do not impose residual normality or raw-target stationarity.
- **Next action and trigger:** Phase 5 transformations must preserve untouched scoring targets, fit inside each fold, and demonstrate stable out-of-sample benefit.
- **Artifacts/code:** `artifacts/reports/phase4/`, `artifacts/figures/phase4/`, `src/analysis/test_assumptions.py`.

### DEC-0006

- **Date and phase:** 2026-07-18, Phase 5
- **Question:** Which transformations may enter later model comparisons without corrupting the scoring target?
- **Evidence:** Phase 4 leaves aggregate log1p levels inconclusive while first and lag-7 differences are consistent with trend stationarity. Synthetic round-trip tests verify identity, log1p, first-difference, and recursive lag-7-difference inversion, including fractional and zero sales.
- **Assumptions and limitations:** Aggregate stationarity evidence does not select a bottom-level transformation; differenced forecasts require per-series anchors and can accumulate inversion error.
- **Decision:** Retain identity, log1p, first-difference, and lag-7-difference as fold-scoped candidates. Preserve original sales for RMSLE scoring, enforce nonnegative inverse forecasts, retain all valid extremes, and fit scaling/imputation only inside each training fold.
- **Next action and trigger:** Candidate selection must state which transformations are native, optional, or inappropriate for each model family.
- **Artifacts/code:** `src/features/transformations.py`, `tests/test_transformations.py`, `configs/features.yaml`.

### DEC-0007

- **Date and phase:** 2026-07-18, Phase 6
- **Question:** What feature contract is safe for a simultaneous 16-day competition forecast?
- **Evidence:** Synthetic alignment tests verify sales lag-16 and rolling cutoffs never cross the origin, future history is rejected, prediction targets are whitelisted out, and transferred/local/regional holidays scope correctly. Materialized validation and test snapshots each contain 28,512 rows over horizons 1–16 with no target field or unresolved null feature values.
- **Assumptions and limitations:** The direct contract deliberately gives up lags 1–15 to avoid recursive unknown-target dependencies. Oil is treated as observed-past because publication timing is not supplied. Holiday semantics follow transferred flags and store geography but may still contain overlapping events.
- **Decision:** Use a direct multi-output contract: sales/transactions and rolling cutoffs are at least 16 days old; promotions, calendar, Fourier terms, scoped holidays, and static store fields align to forecast date; oil is lagged and forward-filled only from its past with staleness exposed.
- **Next action and trigger:** Phase 7 candidates must consume this common information set or be explicitly labeled if they use a recursive alternative.
- **Artifacts/code:** `configs/features.yaml`, `src/features/build_features.py`, `tests/test_build_features.py`, `data/processed/v1/phase6/`, `artifacts/reports/phase5_6/`.

### DEC-0008

- **Date and phase:** 2026-07-18, Phase 7
- **Question:** Which compact set of model families is justified before baseline implementation and backtesting?
- **Evidence:** Stable weekly structure requires a seasonal baseline; 53 series are all-zero; 880 are intermittent/highly intermittent; 1,782 related series and known-future covariates favor pooling; target scale is nonnegative, fractional, skewed, and promotion/calendar associations are nonlinear. The Phase 6 matrix supports a common direct 16-day information set.
- **Assumptions and limitations:** Recursive seasonal and TSB candidates use origin history rather than the direct feature matrix and must be labeled accordingly. Poisson boosting uses a nonnegative working loss, not a literal integer-count claim. No candidate is selected until shared rolling-origin evidence exists.
- **Decision:** Retain zero fallback, recursive lag-7 seasonal naive, robust four-week weekday median, TSB for intermittent segments, global log1p ridge, and global histogram gradient boosting with Poisson loss. Initially reject per-series ARIMA/ETS, VAR/VECM, and deep/foundation models; defer hurdle models and ensembles until simpler out-of-sample evidence provides a trigger.
- **Next action and trigger:** Implement and hand-verify required baselines in Phase 8, then compare all challengers under the same 16-day folds and segment metrics.
- **Artifacts/code:** `configs/model_candidates.json`, `src/models/select_candidates.py`, `tests/test_select_candidates.py`, `artifacts/reports/phase7/`.

### DEC-0009

- **Date and phase:** 2026-07-18, Phases 8–10
- **Question:** Which baseline and candidate configurations merit common exploratory backtesting?
- **Evidence:** Hand-calculated tests verify zero, recursive lag-7, four-week weekday-median, and TSB behavior. Bounded tuning on 2017-04-30 and 2017-05-31 selects Ridge alpha 1, HistGradientBoosting learning rate 0.08/31 leaves/60 iterations/L2 1, and TSB alpha=beta=0.1. All eight trials and runtimes are retained.
- **Assumptions and limitations:** Tuning origins are exploratory and later included in descriptive backtest summaries; they are not confirmatory evidence. The global candidates use a compact Phase 6-safe feature subset and a 365-day training window.
- **Decision:** Freeze the above exploratory configurations for four-origin comparison. Preserve the 2017-07-30 origin and competition test untouched.
- **Next action and trigger:** Diagnose all candidates by fold, horizon, and series class before making a provisional recommendation.
- **Artifacts/code:** `configs/experiments_phase8_13.json`, `src/models/baselines.py`, `src/evaluation/backtest_models.py`, `tests/test_baselines.py`, `artifacts/reports/phase8_13/tuning_trials.csv`.

### DEC-0010

- **Date and phase:** 2026-07-18, Phases 11–12
- **Question:** Which candidate has a stable, practically meaningful advantage under realistic exploratory origins?
- **Evidence:** Across four 16-day origins, mean RMSLE is TSB 0.50515, weekday median 0.54038, lag-7 seasonal naive 0.56908, global Ridge 0.77797, global Poisson boosting 0.88026, and zero 4.43015. TSB improves over lag-7 by 10.48%–14.50% in every fold and averages 12.65%, exceeding the prespecified 2% threshold.
- **Assumptions and limitations:** TSB was initially scoped as an intermittent challenger; its strong dense-series result is exploratory scope-expansion evidence, not a final selection. Aggregate unit bias is -32.36, and exceptional Grocery I/Beverages peaks remain materially underforecast.
- **Decision:** Carry TSB (alpha=beta=0.1) as the provisional overall challenger. Keep weekday median as the strongest seasonal fallback and zero for all-zero series. Reject the current compact global Ridge/boosting specifications from Phase 14 confirmation unless materially redesigned.
- **Next action and trigger:** Address residual weekly dependence before freezing the one-shot confirmatory rule.
- **Artifacts/code:** `artifacts/reports/phase8_13/metrics_by_fold_horizon_segment.csv`, local ignored row-level predictions, `experiments/registry.csv`.

### DEC-0011

- **Date and phase:** 2026-07-18, Phase 13
- **Question:** Is the provisional TSB result diagnostically adequate and robust enough for confirmation?
- **Evidence:** TSB has no negative forecasts and RMSLE 0.47640/0.44696/0.56572 for dense/highly-intermittent/intermittent series, but aggregate residual Ljung–Box rejects no autocorrelation at lag 1 (p=0.00233) and lag 7 (p=4.74e-09). Horizon RMSLE ranges from 0.45949 to 0.59693. Global-model stress tests show strong sensitivity to missing lags, and Ridge mean predictions fall 34.07% when promotions are removed. OOS permutation importance and Ridge coefficients are saved as associative evidence.
- **Assumptions and limitations:** Stress tests are predictive perturbations, not causal interventions. The four origins do not cover every event regime, and the reserved origin remains unopened.
- **Decision:** Pass the exploratory performance gate **with residual-dependence risk**. Do not call TSB selected or production-ready. Phase 14 must prespecify either a weekly adjustment/router or explicit acceptance criterion before opening the reserved origin.
- **Next action and trigger:** Freeze the confirmatory comparison and practical threshold, then use 2017-07-30 exactly once.
- **Artifacts/code:** `artifacts/reports/phase8_13/phase8_13_report.json` and `.md`, `metrics_by_fold_horizon_segment.csv`.

## 8. Transformations and feature availability

No target imputation, rounding, clipping, or outlier deletion is approved. Fractional sales, observed zeros, and valid extremes are preserved. Christmas closures remain not-applicable. Identity, log1p, first difference, and lag-7 difference are reversible candidates with per-series inversion metadata; transformations, scaling, and model-specific missing handling must be fitted inside folds, and metrics always use untouched original sales.

The Phase 6 strategy is direct multi-output for a simultaneous 16-day batch. Target-derived lags are 16, 21, 28, 35, 364, 365, and 371 days; 7/28/56-day rolling means end at target date minus 16 days. Transaction lags are 16/21/28 days. Oil is aligned at target minus 16 days, forward-filled only from earlier observations, and paired with an age field. Target-date known-future fields are promotion, calendar/payday, Fourier, and geographically scoped holiday/event fields. City, state, store type, and cluster are static. The earthquake field remains an optional ablation candidate.

Saved evidence:

- `configs/features.yaml`
- `data/processed/v1/phase6/validation_features_origin_2017-07-30.csv`
- `data/processed/v1/phase6/test_features_origin_2017-08-15.csv`
- `artifacts/reports/phase5_6/phase5_6_report.json` and `.md`

**Phase 5–6 gate: passed for candidate and backtest design.** Feature tables contain no target, all test features resolve under the current contract, and automated alignment/leakage tests pass.

## 9. Validation and backtesting design

Chronological rolling-origin validation is mandatory. Phase 8–13 uses four 16-day exploratory origins (2017-03-31, 2017-04-30, 2017-05-31, and 2017-06-30), a 365-day training window, and original-unit RMSLE. The 2017-07-30 origin is reserved for one confirmatory comparison; the competition test remains untouched. Tuning uses only designated exploratory origins and cannot claim confirmatory independence.

## 10. Baselines

Zero, recursive lag-7 seasonal naive, and four-week same-weekday median baselines are implemented and hand-verified. Mean exploratory RMSLE is 4.43015, 0.56908, and 0.54038 respectively. Zero remains a segment fallback only; weekday median is the strongest seasonal fallback.

## 11. Experiment registry and model comparisons

`experiments/registry.csv` records the retained exploratory run, configuration hash, seed, 365-day window, four 16-day origins, feature set, hyperparameters, RMSLE, runtime, and artifact paths. All bounded tuning trials are in `artifacts/reports/phase8_13/tuning_trials.csv`; fold/horizon/segment metrics are in `metrics_by_fold_horizon_segment.csv`.

Overall mean RMSLE ranks TSB 0.50515, weekday median 0.54038, lag-7 seasonal naive 0.56908, Ridge 0.77797, Poisson boosting 0.88026, and zero 4.43015. TSB beats lag-7 by 12.65% on average and by at least 10.48% in each exploratory fold.

## 12. Residual, interval, subgroup, and stability diagnostics

The provisional TSB challenger has no nonnegative-constraint violations and is strongest on highly intermittent series (mean RMSLE 0.44696); intermittent series remain weakest (0.56572). It underpredicts by 32.36 sales units per row on average and misses exceptional Grocery I/Beverages peaks. Aggregate daily residuals retain lag-1 and lag-7 dependence (Ljung–Box p=0.00233 and 4.74e-09), so the diagnostic gate does not fully pass. This phase covers point forecasts only; interval metrics are not applicable yet.

## 13. Selected model and rejected alternatives

No final model is selected. TSB with alpha=beta=0.1 is the exploratory recommendation, with weekday median as fallback and zero for all-zero series. The compact Ridge and Poisson-boosting specifications are rejected from confirmation because they materially trail both seasonal baselines. Ridge coefficient rankings and boosting permutation importance are associative; promotion and missing-lag perturbations expose substantial sensitivity. Residual weekly dependence must be addressed or explicitly accepted before confirmation.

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
- The direct batch contract excludes recent target lags 1–15; any later recursive candidate must be labeled and tested under its own realistic rollout path.
- Differenced forecasts may accumulate inversion error and remain candidates rather than defaults.
- TSB's exploratory overall scope extends beyond its Phase 7 intermittent-only role and therefore requires explicit confirmatory approval.
- Significant lag-7 residual dependence and underforecast extreme high-value sales remain unresolved.

### Change history

| Date | Change |
|---|---|
| 2026-07-17 | Replaced the prior CPG project with Store Sales data and initialized the Phase 0–3 plan/playbook. |
| 2026-07-17 | Completed Phase 0 contract, Phase 1 validation, Phase 2 population profiling, and Phase 3 temporal diagnostics; recorded DEC-0002–DEC-0004. |
| 2026-07-18 | Completed decision-linked Phase 4 tests, saved diagnostics, added automated checks, and recorded DEC-0005. |
| 2026-07-18 | Completed reversible Phase 5 transformations and leakage-safe Phase 6 feature construction; recorded DEC-0006–DEC-0007. |
| 2026-07-18 | Completed Phase 7 candidate-family selection and automated catalog validation; recorded DEC-0008. |
| 2026-07-18 | Completed exploratory Phases 8–13 baselines, tuning, training, diagnostics, backtesting, interpretation, and stress testing; recorded DEC-0009–DEC-0011. |
