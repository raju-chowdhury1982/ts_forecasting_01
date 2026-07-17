# Store Sales Forecasting — Implementation Plan

Last updated: 2026-07-17

## Objective

Forecast daily sales for every Store × Product Family combination for the 16-day test window, using leakage-safe chronological validation and the known-future information available in the competition data. This sprint covers Phases 0–3.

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

Begin Phase 4 by selecting only tests whose outcomes change transformation, feature, validation, or model-family decisions; preserve the final competition test window untouched.
