# Phases 8–13 Exploratory Modeling Evidence

Generated (UTC): 2026-07-18T16:04:14.639847+00:00

## Validation contract

- Exploratory 16-day origins: 2017-03-31, 2017-04-30, 2017-05-31, 2017-06-30.
- Reserved confirmatory origin: 2017-07-30 (unused).
- Competition test: unused.

## Overall rolling-origin RMSLE

- tsb_intermittent_v1: mean 0.50515, SD 0.04395, worst fold 0.55864.
- seasonal_median_28_recursive_v1: mean 0.54038, SD 0.12441, worst fold 0.68585.
- seasonal_naive_7_recursive_v1: mean 0.56908, SD 0.05453, worst fold 0.63965.
- global_ridge_log1p_v1: mean 0.77797, SD 0.03721, worst fold 0.82255.
- global_histgb_poisson_v1: mean 0.88026, SD 0.03270, worst fold 0.92742.
- zero_fallback_v1: mean 4.43015, SD 0.02743, worst fold 4.45342.

## Selection and diagnostics

- Exploratory recommendation: **tsb_intermittent_v1**.
- Improvement over lag-7 seasonal naive: 12.65% (threshold 2.00%).
- Fold improvements: 2017-03-31: 14.50%, 2017-04-30: 12.52%, 2017-05-31: 10.48%, 2017-06-30: 12.90%.
- Performance gate: **pass_with_residual_dependence_risk**.
- Aggregate residual Ljung–Box lag-7 p-value: 4.744e-09.
- Nonnegative violations: 0.

## Interpretation and stress

- Ridge coefficient rankings and promotion/missing-lag stress results are saved in JSON and are associative only.
- Segment, horizon, fold, bias, and extreme-error diagnostics are saved in the metrics/prediction artifacts.

## Gate

The candidate is an exploratory recommendation with residual-dependence risk. Phase 14 must freeze the rule before opening the reserved origin.
