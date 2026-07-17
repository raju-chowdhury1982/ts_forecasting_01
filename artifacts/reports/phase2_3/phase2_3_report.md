# Phase 2–3 Store Sales Evidence

Generated (UTC): 2026-07-17T14:59:33.483355+00:00

## Phase 2

- Series: 1,782; classification: {'dense': 849, 'intermittent': 703, 'highly_intermittent': 177, 'all_zero': 53}.
- Target median: 11.00; mean: 357.78; p99: 5,507.00; max: 124,717.00.
- Zero target rows: 31.30%; all-zero series: 53.
- Latest first positive sale: 2017-07-10.
- Learnability gate: **pass_with_segment_specific_strategies**.

## Phase 3

- ACF lag 1/7/16/365: 0.766 / 0.846 / 0.509 / 0.580.
- Payday mean-sales lift: 1.41%.
- Promoted-row mean-sales association: 618.94% (not causal).
- Eight-week post-earthquake vs pre-earthquake total-sales difference: 8.37% (not causal).
- Candidate robust outlier dates: 2013-01-01, 2014-01-01, 2015-01-01, 2016-01-01, 2017-01-01.
- Maximum absolute CUSUM candidate: 2015-05-29.
- Temporal evidence gate: **pass_for_feature_and_validation_design**.

Saved processed profiles and PNG/SVG figures provide reproducible evidence.
