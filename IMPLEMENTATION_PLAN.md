# Store Sales Forecasting — Implementation Plan

Last updated: 2026-07-18

## Objective

Forecast daily sales for every Store × Product Family combination for the 16-day test window, using leakage-safe chronological validation and the known-future information available in the competition data. This sprint covers Phases 0–13.

## Status legend

- `pending`: not started
- `in_progress`: the single active task
- `completed`: acceptance checks passed with saved evidence
- `blocked`: unresolved evidence prevents progress

## Phase 0 — Frame the forecast

| ID | Task | Status | Acceptance check |
|---|---|---|---|
| P0.1 | Record business/competition objective | completed | Target, decision, entity grain, horizon, cadence, and output are explicit |
| P0.2 | Define forecast-origin and covariate contract | completed | Known-future, observed-past, static, and prohibited contemporaneous fields are classified |
| P0.3 | Record acceptance metric and constraints | completed | RMSLE-compatible objective, nonnegativity, hierarchy, compute, and educational-use scope are documented |
| P0.4 | Evaluate problem gate | completed | Contract is precise, executable, and leakage-safe |

## Phase 1 — Validate data and time semantics

| ID | Task | Status | Acceptance check |
|---|---|---|---|
| P1.1 | Build manifest and verify raw immutability | completed | All source files have size, row count, SHA-256, source, and role |
| P1.2 | Validate schemas, keys, types, missingness, and domains | completed | All seven tables have saved machine/human-readable evidence |
| P1.3 | Validate panel/time coverage and train-test boundary | completed | Store-family grid, missing dates, horizon, ID continuity, and contamination checks are saved |
| P1.4 | Validate joins and auxiliary availability | completed | Store, holiday, oil, promotion, and transaction alignment/leakage rules are explicit |
| P1.5 | Add automated checks and evaluate quality gate | completed | Five tests pass and quality gate passes with documented limitations |

## Phase 2 — Profile distributions and series population

| ID | Task | Status | Acceptance check |
|---|---|---|---|
| P2.1 | Create versioned analytical tables | completed | Derived tables trace to raw checksums and preserve raw semantics |
| P2.2 | Profile target scale, zeros, tails, and fractional sales | completed | Robust statistics are saved overall and by store/family |
| P2.3 | Profile series history, intermittency, cold starts, and value | completed | All 1,782 series are classified with segment evidence |
| P2.4 | Evaluate learnability gate | completed | Gate passes with segment-specific strategies for the 16-day horizon |

## Phase 3 — Diagnose temporal structure

| ID | Task | Status | Acceptance check |
|---|---|---|---|
| P3.1 | Diagnose aggregate and subgroup trend/seasonality | completed | Time, rolling, weekday/month/payday, and event evidence is saved |
| P3.2 | Diagnose autocorrelation and spectral structure | completed | Selected lag ACF and periodogram evidence is saved |
| P3.3 | Screen outliers, earthquake regime, and structural change | completed | Candidate anomalies/regimes are retained and documented |
| P3.4 | Evaluate temporal evidence gate | completed | Gate passes for later baseline, feature, and validation design |

## Phase 4 — Test assumptions and hypotheses

| ID | Task | Status | Acceptance check |
|---|---|---|---|
| P4.1 | Define decision-linked tests and samples | completed | Every test has an action, null/alternative, prerequisites, window, and sensitivity plan |
| P4.2 | Test transformation and seasonal-dependence assumptions | completed | Stationarity and weekly-seasonality evidence is saved for levels and candidate transformations |
| P4.3 | Test prespecified structural/regime changes | completed | Earthquake and candidate historical break evidence includes practical magnitude and sensitivity checks |
| P4.4 | Evaluate Phase 4 evidence gate | completed | Decisions, limitations, automated checks, and saved machine/human-readable evidence agree |

## Phase 5 — Design transformations

| ID | Task | Status | Acceptance check |
|---|---|---|---|
| P5.1 | Define target transformation candidates and invariants | completed | Untouched scoring target, nonnegativity, fold fitting, and invertibility contracts are explicit |
| P5.2 | Implement reversible target transforms | completed | Log1p, first-difference, and lag-7 difference round-trip on synthetic cases with saved metadata |
| P5.3 | Define missing, outlier, scaling, and aggregation policies | completed | No silent imputation/clipping/deletion and model-specific policies are recorded |
| P5.4 | Evaluate transformation design gate | completed | Automated checks and saved evidence support Phase 6/7 use |

## Phase 6 — Engineer forecast-origin-safe features

| ID | Task | Status | Acceptance check |
|---|---|---|---|
| P6.1 | Define the 16-day batch feature availability contract | completed | Known-future, static, and past-only features have explicit cutoff rules |
| P6.2 | Implement reusable panel feature builder | completed | Direct-safe sales/transaction/oil lags, shifted rolling values, calendar, promotions, scoped holidays, and store metadata are generated |
| P6.3 | Add leakage and temporal alignment tests | completed | Synthetic tests prove future target changes cannot alter features and scoped joins align correctly |
| P6.4 | Materialize validation/test feature evidence and evaluate gate | completed | Feature manifests, null diagnostics, reports, and gate decision are saved without using test targets |

## Phase 7 — Select candidate model families

| ID | Task | Status | Acceptance check |
|---|---|---|---|
| P7.1 | Define evidence-linked inclusion criteria | completed | Every retained family traces to Phase 2–6 evidence and the common information contract |
| P7.2 | Specify candidate and fallback configurations | completed | Baselines, global linear/tree, and intermittent candidates have transformations, segments, constraints, and compute bounds |
| P7.3 | Record rejected/deferred model families | completed | Exclusions name the violated assumption, missing evidence, or compute/complexity reason and reconsideration trigger |
| P7.4 | Validate catalog and evaluate candidate gate | completed | Automated schema/contract checks and saved machine/human-readable evidence agree |

## Phase 8 — Establish baselines

| ID | Task | Status | Acceptance check |
|---|---|---|---|
| P8.1 | Implement zero, recursive lag-7, and robust weekday-median baselines | completed | Forecasts are nonnegative, 16 days long, and use origin-available history only |
| P8.2 | Hand-verify baseline behavior | completed | Small deterministic cases verify recursion and weekday alignment |
| P8.3 | Evaluate baseline gate | completed | Multiple rolling origins and segment RMSLE evidence are saved |

## Phase 9 — Train candidates consistently

| ID | Task | Status | Acceptance check |
|---|---|---|---|
| P9.1 | Define shared origin blocks and prediction schema | completed | All retained candidates share origins, horizons, targets, row IDs, and metrics |
| P9.2 | Train TSB, global ridge, and global histogram boosting candidates | completed | Fold-scoped preprocessing and retained configurations produce traceable predictions |
| P9.3 | Save experiment registry and run artifacts | completed | Every result traces to configuration, data window, seed, runtime, and predictions |

## Phase 10 — Tune without contaminating evaluation

| ID | Task | Status | Acceptance check |
|---|---|---|---|
| P10.1 | Define bounded tuning grids and selection rule | completed | Search spaces, exploratory origins, primary metric, and tie-breakers are prespecified |
| P10.2 | Tune candidates on exploratory rolling origins only | completed | All trials including failures are retained; reserved origin remains unopened |
| P10.3 | Freeze retained hyperparameters | completed | Selection balances mean RMSLE, fold stability, runtime, and complexity |

## Phase 11 — Diagnose forecasts and residuals

| ID | Task | Status | Acceptance check |
|---|---|---|---|
| P11.1 | Diagnose bias, horizons, segments, and constraints | completed | OOS metrics cover horizon, scale/intermittency segment, nonnegativity, and extreme errors |
| P11.2 | Diagnose residual dependence and variance | completed | Ljung-Box/ACF and scale/error evidence is saved with limitations |
| P11.3 | Record model failure modes | completed | Material weaknesses have accepted risk or a concrete Phase 12/13 action |

## Phase 12 — Backtest realistically

| ID | Task | Status | Acceptance check |
|---|---|---|---|
| P12.1 | Execute sliding-window rolling-origin backtests | completed | Multiple 16-day origins reproduce batch information availability |
| P12.2 | Compare candidates with practical thresholds | completed | Fold/horizon/segment distributions and baseline-relative gains are reported |
| P12.3 | Preserve confirmatory holdout | completed | Competition test and reserved last origin are not used for tuning or selection |

## Phase 13 — Interpret and stress-test

| ID | Task | Status | Acceptance check |
|---|---|---|---|
| P13.1 | Interpret global candidates on OOS-safe evidence | completed | Coefficient/permutation evidence is explicitly associative |
| P13.2 | Stress missing covariates, promotions, sparse series, and regimes | completed | Sensitivity deltas and extrapolation limits are saved |
| P13.3 | Evaluate performance/diagnostic gate | completed | Selection recommendation or honest baseline outcome is evidence-backed without opening holdout |

## Constraints

- Files under `data/raw/store_sales/` are immutable.
- Random splitting is prohibited.
- `transactions` is observed after the sales day and may only be lagged; it is not available in test.
- `onpromotion`, calendar, test dates, store metadata, and correctly constructed holidays are known-future.
- Oil prices require forecast-origin-safe availability/imputation; no backward fill across the forecast origin.
- Fractional sales are valid and must not be rounded.
- Missing Christmas dates are closures/not-applicable until evidence supports another interpretation.
- Competition data is used for educational analysis under Kaggle competition access terms; redistribution is not assumed.

## Next action

Begin Phase 14 by freezing the confirmatory decision rule, addressing residual weekly dependence, and only then opening the reserved 2017-07-30 origin once.
