# Phase 4 Assumption and Hypothesis Evidence

Generated (UTC): 2026-07-18T04:20:56.267615+00:00

## Scope

Observed aggregate daily sales from 2013-01-01 through 2017-08-15 (n=1,684); the competition test window was untouched.

## Stationarity

- log1p_level: ADF p=9.471e-05; KPSS p=0.01; joint conclusion: **conflicting_or_inconclusive**.
- first_difference: ADF p=1.295e-17; KPSS p=0.1; joint conclusion: **consistent_with_trend_stationarity**.
- seasonal_difference_7: ADF p=3.009e-20; KPSS p=0.1; joint conclusion: **consistent_with_trend_stationarity**.

## Weekly dependence

- Full history: F=94.39, p=2.541e-102, partial R²=0.253.
- Recent sensitivity: F=42.54, p=1.584e-44, partial R²=0.261.
- Stable weekly decision: **True**.

## Structural change

- ±56 days: estimated earthquake level shift 22.27%, HAC p=0.06543.
- ±84 days: estimated earthquake level shift 16.08%, HAC p=0.08978.
- ±112 days: estimated earthquake level shift 9.93%, HAC p=0.2698.
- Omnibus CUSUM: statistic=2.474, p=9.655e-06.
- The 2015-05-29 CUSUM maximum remains exploratory; it is not promoted to a confirmatory prespecified break.

## Gate

**pass_for_transformation_baseline_and_validation_design**

See JSON for nulls, alternatives, prerequisites, lag/bandwidth choices, effect sizes, sensitivity results, decisions, and deferred tests.
