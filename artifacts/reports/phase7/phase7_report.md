# Phase 7 Candidate Model Family Evidence

Generated (UTC): 2026-07-18T04:33:11.411350+00:00

## Retained catalog

### zero_fallback_v1

- Family/role: constant zero fallback — segment fallback.
- Segments: all_zero.
- Information contract: past_target_classification_only.
- Target/output: identity; nonnegative.
- Evidence: 53 all-zero series; zero-heavy target; RMSLE-compatible exact zero prediction.
- Assumptions: series classified using training history only.
- Compute: minimal; required in Phase 8: True.

### seasonal_naive_7_recursive_v1

- Family/role: weekly seasonal naive — required baseline.
- Segments: all.
- Information contract: recursive_target_only; each forecast uses the most recent observed or previously forecast lag-7 value.
- Target/output: identity; nonnegative.
- Evidence: stable weekday partial R-squared 0.253 full and 0.261 recent; strong lag-7 autocorrelation; Phase 4 baseline decision.
- Assumptions: weekly pattern persists over the 16-day rollout.
- Compute: minimal; required in Phase 8: True.

### seasonal_median_28_recursive_v1

- Family/role: robust weekly seasonal median — robust baseline.
- Segments: all.
- Information contract: recursive_target_only; weekday median uses the four latest origin-available weekly observations.
- Target/output: identity; nonnegative.
- Evidence: weekly dependence; valid extreme event days; right-skewed target.
- Assumptions: recent four-week weekday level is locally representative.
- Compute: minimal; required in Phase 8: True.

### tsb_intermittent_v1

- Family/role: TSB intermittent-demand smoother — segment challenger.
- Segments: highly_intermittent, intermittent.
- Information contract: origin_history_only with recursive multi-step probability decay.
- Target/output: identity; nonnegative.
- Evidence: 880 intermittent or highly intermittent series; observed zeros are meaningful; pooled model may overforecast sparse demand.
- Assumptions: occurrence probability and positive-demand size evolve smoothly.
- Compute: low; required in Phase 8: False.

### global_ridge_log1p_v1

- Family/role: global regularized linear regression — interpretable global challenger.
- Segments: all.
- Information contract: phase6_direct_multi_output_16_day.
- Target/output: log1p; expm1 then clip at zero.
- Evidence: 1,782 related series favor pooling; known-future promotions/calendar; right-skew and multiplicative variance; direct-safe Phase 6 feature matrix.
- Assumptions: additive linear effects on log1p scale are adequate after encoding; preprocessing is fit inside each fold.
- Compute: moderate; required in Phase 8: False.

### global_histgb_poisson_v1

- Family/role: global histogram gradient boosting with Poisson loss — nonlinear global challenger.
- Segments: all.
- Information contract: phase6_direct_multi_output_16_day.
- Target/output: identity_nonnegative; Poisson mean is nonnegative.
- Evidence: nonlinear promotion/calendar associations; heterogeneous store-family effects; nonnegative skewed target; direct-safe Phase 6 feature matrix.
- Assumptions: conditional mean can be learned from pooled encoded features; Poisson variance is a working loss rather than a literal count assumption because sales may be fractional.
- Compute: moderate; required in Phase 8: False.

## Rejected or deferred

- **separate ARIMA/SARIMA/ETS per series (rejected_for_initial_catalog):** 1,782 heterogeneous series include 880 intermittent and 53 all-zero series; per-series identification/tuning is expensive and unstable. Reconsider if: global candidates fail dense high-value series and a bounded representative-segment trial shows stable gains.
- **VAR/VECM/dynamic factor (rejected):** the 1,782-dimensional panel is too large and Phase 4 established no decision-linked cointegration system. Reconsider if: a low-dimensional theoretically justified aggregate system is defined.
- **zero-inflated or hurdle probabilistic model (deferred):** potentially relevant but adds occurrence/severity pipelines before simpler TSB and global challengers are benchmarked. Reconsider if: intermittent-segment RMSLE remains materially worse than seasonal and TSB baselines.
- **deep learning or pretrained foundation model (rejected_for_initial_catalog):** no evidence yet that added compute and operational complexity beat compact global models on this fixed horizon. Reconsider if: validated compact candidates plateau and a resource-bounded trial is justified.
- **ensemble (deferred):** out-of-sample component errors do not yet exist, so diversity and incremental value cannot be established. Reconsider if: at least two retained candidates have complementary rolling-origin residuals.

## Gate

Validation errors: none.
**pass_for_baseline_implementation**
