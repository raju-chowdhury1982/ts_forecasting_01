# Phase 5–6 Transformation and Feature Evidence

Generated (UTC): 2026-07-18T04:27:20.637522+00:00

## Phase 5

- Original sales remain untouched for scoring; no rounding, clipping, outlier deletion, or global imputation is allowed.
- Identity, log1p, first difference, and lag-7 difference have explicit reversible metadata; nonnegative inversion is enforced.
- Scaling and any missing-value treatment are model components fitted only within training folds.

## Phase 6

- Strategy: **direct_multi_output_16_day_batch**.
- Validation/test feature rows: 28,512 / 28,512.
- Sales and transaction lags are at least 16 days old; rolling statistics end at target date minus 16 days.
- Promotions/calendar/scoped holidays align to the target date because they are known future; oil is past-only forward-filled and carries an age feature.
- Test null counts retained for model-specific handling: {}.
- Feature tables contain no target column and use no competition-test targets.

## Gate

**pass_for_candidate_and_backtest_design**
