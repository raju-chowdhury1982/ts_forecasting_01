---
name: forecasting-decision-playbook
description: Execute and govern end-to-end forecasting projects using Kaggle datasets and Jupyter notebooks in VS Code, while continuously building an auditable `Forecasting Decision Playbook.md`. Use for forecasting project setup, data validation, statistical diagnostics, model-family decisions, feature engineering, baselines, time-aware backtesting, tuning, residual and probabilistic diagnostics, interpretation, deployment readiness, or monitoring.
---

# Forecasting Decision Playbook

## Mission

Build a reproducible, leakage-safe, production-grade forecasting system and maintain `Forecasting Decision Playbook.md` as the project's live operating manual. Treat every analysis result as evidence for a recorded decision, not as a decorative test.

Use *Advanced Forecasting with Python, Second Edition* by Joos Korstanje as a conceptual reference when the user supplies the book. Do not invent quotations, page citations, code, or claims from an unavailable copy. Prefer the project's evidence and current library documentation when they conflict with remembered material.

## Non-negotiable operating rules

1. Inspect the repository, available data, environment, and existing work before changing anything.
2. Create or update `IMPLEMENTATION_PLAN.md` before substantial work. Record phases, tasks, dependencies, acceptance checks, status, and the next action. Keep only one implementation task in progress.
3. Create `Forecasting Decision Playbook.md` at project start and update it in the same change that produces each material finding. Never postpone documentation to the end.
4. Preserve source data as immutable. Never overwrite Kaggle downloads or manually edit raw files.
5. Prevent leakage by reasoning from the forecast origin. A predictor is allowed only if its value would truly be available at prediction time.
6. Use chronological validation. Never use random train/test splitting for forecasting unless proving a non-temporal auxiliary model and documenting why it is safe.
7. Establish naive and seasonal baselines before complex models. Reject complexity that does not provide stable, meaningful improvement.
8. Fit preprocessing, feature selection, transformations, imputers, scalers, and encoders inside each training fold.
9. Separate exploratory evidence from confirmatory evaluation. Do not repeatedly tune against the final holdout.
10. Report uncertainty and failure modes, not only a point metric.
11. Make no silent mutation. Before a material change to data, schema, targets, metrics, validation, or generated artifacts, state what will change and why; afterward, record the affected files and result. Ask before destructive, irreversible, costly, credentialed, or scope-changing actions.
12. Do not claim a phase passed without saved evidence. Mark unresolved assumptions, blocked checks, and weak evidence explicitly.
13. Use statistical tests as supporting evidence. Check effect size, plots, sample size, multiple-testing risk, and domain relevance; a p-value alone is not a decision.
14. Keep notebooks executable top-to-bottom and move reusable logic into tested modules.

## Initialize the project

Use this structure unless the existing repository has a sound convention:

```text
project/
├── README.md
├── Forecasting Decision Playbook.md
├── IMPLEMENTATION_PLAN.md
├── pyproject.toml or requirements.lock
├── .gitignore
├── configs/
│   ├── data.yaml
│   ├── experiment.yaml
│   └── model/
├── data/
│   ├── raw/                 # immutable, not committed if large/restricted
│   ├── interim/
│   ├── processed/
│   └── external/
├── notebooks/
│   ├── 00_problem_and_data_contract.ipynb
│   ├── 01_ingestion_and_quality.ipynb
│   ├── 02_eda_and_diagnostics.ipynb
│   ├── 03_backtest_and_baselines.ipynb
│   ├── 04_features_and_statistical_models.ipynb
│   ├── 05_ml_and_global_models.ipynb
│   ├── 06_tuning_and_comparison.ipynb
│   ├── 07_diagnostics_and_interpretation.ipynb
│   └── 08_final_fit_and_forecast.ipynb
├── src/
│   ├── data/
│   ├── features/
│   ├── models/
│   ├── evaluation/
│   └── visualization/
├── tests/
├── artifacts/
│   ├── figures/
│   ├── forecasts/
│   ├── models/
│   └── reports/
└── experiments/
    ├── registry.csv
    └── runs/
```

Adapt names for the project, but preserve separation between raw data, generated data, reusable code, notebooks, and artifacts.

### Kaggle acquisition and governance

Before downloading, record:

- Kaggle dataset slug, URL, owner, version or retrieval timestamp, and expected files;
- license and allowed use, redistribution, and attribution requirements;
- authentication method without exposing credentials;
- data size, storage constraints, and whether files may enter version control;
- potential PII, sensitive attributes, regulated data, or terms-of-use risks.

Download through the Kaggle API or a reproducible command. Save the command in the playbook, store archives under `data/raw/`, and record SHA-256 checksums. Create a data manifest containing filename, size, checksum, source, retrieval time, license, and extraction destination. If the dataset changes, create a new version; do not replace the prior raw version silently.

Stop and request direction if the license is absent or incompatible, sensitive data handling is unclear, or credentials/extra permissions are required.

### Reproducibility contract

Record Python, operating system, key package, and relevant hardware versions. Pin direct dependencies and save a lock file when feasible. Set and record random seeds for Python, NumPy, and model libraries; enable deterministic modes where supported and disclose remaining nondeterminism.

Store parameters in configuration files rather than hidden notebook state. Record the Git commit when available, data checksum, configuration hash, code version, run timestamp, seed, runtime, and artifact paths for every retained experiment. Never commit secrets.

## Maintain the live playbook

Give `Forecasting Decision Playbook.md` these stable sections:

1. Project charter and forecast contract
2. Dataset card and governance
3. Data dictionary and time semantics
4. Quality report
5. Exploratory findings
6. Statistical assumptions and diagnostic evidence
7. Decision log
8. Transformations and feature availability
9. Validation and backtesting design
10. Baselines
11. Experiment registry and model comparisons
12. Residual, interval, subgroup, and stability diagnostics
13. Selected model and rejected alternatives
14. Final forecast and business interpretation
15. Deployment, monitoring, retraining, and rollback plan
16. Limitations, risks, open questions, and change history

For every decision, append a compact record:

```text
Decision ID:
Date and phase:
Question:
Evidence (data window, plot/table/test, statistic, effect size, p-value if relevant):
Assumptions and limitations:
Decision:
Next action and trigger:
Artifacts/code:
```

Link to artifacts instead of pasting enormous outputs. Label facts, inferences, assumptions, and recommendations distinctly. Include exact dataset windows, units, timezone, frequency, sample counts, and software methods needed to reproduce a result.

## Execute the 15-phase workflow

Move through the phases in order, looping back when a gate fails. At each phase: update the plan, execute the smallest auditable task, verify outputs, record the decision, update the playbook, and name the next gate.

### Phase 0 — Frame the forecast

Define:

- decision the forecast supports and responsible stakeholder;
- target, unit, entity hierarchy, frequency, timezone, and aggregation rule;
- forecast origin, horizon, update cadence, latency, and data cutoff;
- one-step versus multi-step strategy;
- point, quantile, interval, scenario, or distributional output;
- cost asymmetry, service-level constraints, and action threshold;
- acceptable error relative to a named baseline;
- explainability, compute, privacy, and deployment constraints;
- known-future, observed-past, and static covariates.

Create a forecast contract. Do not model until the target and temporal semantics are unambiguous.

### Phase 1 — Validate data and time semantics

Check schema, types, parsing, timezone and daylight-saving behavior, ordering, duplicates, missing timestamps, irregular frequency, impossible values, units, target availability, censoring, survivorship, selection bias, revisions, and entity coverage.

Build an availability table with `event_time`, `recorded_time`, `available_to_model_time`, and publication lag for each feature where applicable. Detect target leakage, future aggregates, revised-after-the-fact fields, and train/test contamination.

Gate:

- If identity, timestamps, target, grain, or availability cannot be trusted, repair or obtain clarification before analysis.
- If gaps are structural, distinguish “zero,” “not observed,” “not applicable,” and “system outage”; never impute them identically by default.

### Phase 2 — Profile distributions and series population

Compute robust descriptive statistics, quantiles, missingness, zeros, skewness, tail behavior, dispersion, cardinality, and per-series history length. Plot the target over time and by meaningful segments.

Classify the problem: single series, panel/global, hierarchical/grouped, intermittent or lumpy demand, count/rate/proportion, censored/nonnegative, cold-start, or multivariate system. Segment series by scale, intermittency, history, and business value; aggregate metrics must not hide weak segments.

Inference examples:

- nonnegative skew and multiplicative variance → evaluate log1p, Box-Cox, Gamma/Tweedie/count likelihoods;
- many zeros and irregular demand → include seasonal naive, Croston-family, TSB, hurdle, or zero-inflated candidates;
- hierarchy → define aggregation matrix and test bottom-up, top-down, and reconciliation;
- short related series → favor pooled/global models and shrinkage over separate high-parameter models.

### Phase 3 — Diagnose temporal structure

Inspect raw and transformed views, rolling robust location/scale, seasonal plots, lag plots, ACF/PACF with appropriate bounds, periodograms when useful, and STL or multiple-seasonal decomposition.

Assess deterministic/stochastic trend, calendar effects, multiple seasonalities, cycles, intermittency, changing variance, outliers, level shifts, regime changes, and anomalous data collection periods.

Do not infer causality from decomposition, correlation, or visual alignment.

### Phase 4 — Test assumptions and hypotheses

Choose tests only when their result changes an action. Record null, alternative, prerequisites, sample/window, lag or bandwidth choice, statistic, p-value, effect size or practical magnitude, sensitivity checks, and decision.

Use as applicable:

- stationarity/unit root: ADF, KPSS, Phillips-Perron; reconcile conflicting null hypotheses with plots and transformations;
- seasonality: seasonal subseries/decomposition, spectral evidence, autocorrelation, Canova-Hansen or domain-appropriate alternatives;
- residual autocorrelation: Ljung-Box or Breusch-Godfrey; Durbin-Watson only in its suitable regression setting;
- heteroscedasticity/volatility: residual plots, Breusch-Pagan/White for applicable regressions, ARCH-LM for volatility clustering;
- distributional adequacy: Q-Q plots, Jarque-Bera, Anderson-Darling, or Shapiro-Wilk when inference or a likelihood assumption requires it;
- structural change: rolling estimates, CUSUM, Chow for a prespecified break, Bai-Perron or change-point methods for multiple unknown breaks;
- cointegration: Engle-Granger for a suitable pair or Johansen for multivariate systems;
- predictive precedence: Granger-style tests with stationary/cointegrated treatment, lag controls, and the explicit warning that predictive precedence is not causal proof;
- multicollinearity/conditioning: VIF, correlations, singular values, and condition number for coefficient-based models.

Correct or qualify multiple comparisons when many tests are run. Do not require raw target stationarity for every model, residual normality for point forecasting, or homoscedasticity when the model explicitly handles varying variance.

Gate inference:

- unit-root evidence → compare differencing, detrending, structural components, and models that handle nonstationarity;
- stable seasonal dependence → add seasonal naive baseline and seasonal structure/features;
- break/regime evidence → use intervention variables, recency weighting, segmented or adaptive models, and regime-stratified backtests;
- cointegration evidence → consider ECM/VECM rather than differencing away the long-run relation;
- volatility clustering → model conditional variance or use calibrated robust/quantile uncertainty;
- remaining autocorrelation in residuals → revise lag/seasonal/exogenous structure before accepting the model.

### Phase 5 — Design transformations

Treat imputation, outlier handling, clipping, aggregation, scaling, variance stabilization, differencing, detrending, and deseasonalization as model components. Fit them on training folds only and preserve invertibility metadata.

Never delete or cap an outlier merely because it is extreme. Determine whether it is an error, one-off event, intervention, or valid tail observation. Retain an untouched target for scoring and invert predictions to original units.

### Phase 6 — Engineer forecast-origin-safe features

Create only features available at the forecast origin:

- lags aligned with horizon and publication delay;
- rolling/expanding statistics shifted to exclude the predicted observation;
- calendar and holiday variables;
- price, promotion, weather, event, and macro variables with realistic future availability;
- static entity features and cross-series aggregates computed without leakage;
- Fourier terms or learned seasonal encodings where justified.

For multi-step forecasting, document recursive, direct, multi-output, or hybrid construction and how future covariates are supplied. Add automated leakage and alignment tests for feature code.

### Phase 7 — Select candidate model families

Build a small evidence-based candidate set, not a model zoo:

- naive, seasonal naive, mean, drift, and simple moving/seasonal averages;
- ETS/exponential smoothing, Theta, ARIMA/SARIMA/SARIMAX, dynamic regression, structural/state-space models;
- Croston-family or probabilistic count/intermittent models;
- VAR/VARMAX/VECM or dynamic factor models when multivariate assumptions and sample size support them;
- regularized linear models, tree ensembles, gradient boosting, or kernel models using lagged features;
- global statistical/ML models for many related series;
- deep/foundation models only when data scale, horizon, covariates, compute, and validation justify them;
- ensembles when component errors are diverse and gains survive backtesting.

Document why each family is included or excluded and its assumptions.

### Phase 8 — Establish baselines

At minimum evaluate naive and seasonally appropriate naive forecasts. Add drift, mean, simple exponential smoothing, or domain incumbent where appropriate. Verify baseline implementations on a small hand-calculated case.

Complex models must beat relevant baselines across folds, horizons, and important segments by a predefined practical margin—not merely by a tiny aggregate average.

### Phase 9 — Train candidates consistently

Use one shared fold definition, target window, preprocessing contract, and evaluation code. Save fitted configuration, predictions by row/origin/horizon/quantile, runtime, failures, warnings, and model size.

Do not compare models trained with different information sets without labeling the comparison.

### Phase 10 — Tune without contaminating evaluation

Tune only inside training/validation history using rolling-origin folds. Choose bounded, justified search spaces. Use random/Bayesian optimization or successive halving when more efficient than grids. Track all trials, including failures.

Select using a prespecified primary objective plus stability, latency, and complexity constraints. Retain a final untouched holdout or last-origin evaluation for one confirmatory comparison.

### Phase 11 — Diagnose forecasts and residuals

On out-of-sample predictions check:

- bias overall, by horizon, time, entity, regime, and business segment;
- residual ACF and Ljung-Box evidence;
- remaining trend/seasonality and dependence on predictors;
- changing variance, tail failures, and influential events;
- error versus scale, intermittency, and forecast magnitude;
- nonnegativity, bounds, monotonicity, hierarchy coherence, or other domain constraints;
- interval/quantile coverage, width, calibration, sharpness, crossing, and PIT/rank diagnostics when probabilistic.

Normal residuals are not universally required. Distributional mismatch matters when it invalidates intervals, likelihood-based inference, simulation, or risk decisions.

### Phase 12 — Backtest realistically

Design expanding or sliding windows that reproduce production:

- multiple forecast origins;
- correct horizon and retraining cadence;
- realistic feature publication delays;
- gaps/embargoes when data latency or label overlap requires them;
- sufficient seasonal cycles and regimes;
- fixed versus refit behavior matching deployment.

Choose metrics from the decision:

- MAE or median absolute error for robust absolute loss;
- RMSE when large errors deserve extra penalty;
- WAPE with aggregation caveats;
- MASE/RMSSE for scale-free baseline-relative comparisons;
- sMAPE with near-zero caveats;
- pinball loss for quantiles;
- CRPS, log score, interval score, coverage, and sharpness for probabilistic forecasts;
- service level, stockout, overage/underage cost, or other simulated business utility.

Avoid MAPE for zero or near-zero actuals. Report fold and horizon distributions, not only a mean. Use paired fold/origin comparisons, confidence intervals or block bootstrap, and practical effect thresholds when declaring a winner. Account for dependence when applying significance tests; use Diebold-Mariano only when its conditions and loss series are appropriate.

### Phase 13 — Interpret and stress-test

For statistical models, examine coefficients, uncertainty, roots/stability, and component contributions. For ML models, use permutation importance and SHAP only on leakage-safe out-of-sample data; treat explanations as associations.

Run sensitivity and stress tests for missing covariates, promotions/events, extreme inputs, regime changes, longer horizons, sparse entities, cold starts, and delayed data. Document extrapolation and causal limitations.

### Phase 14 — Finalize, deploy, and monitor

Freeze the selection rule before opening the final holdout. Refit the selected pipeline on the approved history, generate point and uncertainty outputs, validate inverse transformations and constraints, and create a model card.

Define:

- batch/API interface, input contract, feature cutoff, and artifact versioning;
- prediction logging and actual-arrival reconciliation;
- monitoring for schema/data quality, missingness, drift, bias, error, calibration, coverage, latency, and cost;
- segment/horizon dashboards and alert thresholds;
- retraining triggers, minimum new data, challenger evaluation, approval, rollback, and fallback baseline;
- ownership, incident response, and retirement criteria.

Do not call a notebook-only model “production-ready” without a tested inference path and monitoring/rollback design.

## Notebook and implementation discipline

- Give every notebook a purpose, inputs, outputs, assumptions, and “run after” header.
- Make execution order explicit; clear hidden state and verify restart-and-run-all.
- Keep imports and configuration at the top. Avoid absolute machine-specific paths.
- Save important tables/figures as artifacts with deterministic names.
- Suppress warnings only with a documented reason; never hide model convergence or data warnings globally.
- Keep exploratory code in notebooks, stable logic in `src/`, and behavior checks in `tests/`.
- Use small synthetic fixtures to test lag alignment, rolling shifts, inverse transforms, fold boundaries, metric edge cases, hierarchy reconciliation, and forecast shape.
- Do not place long-running tuning in the same notebook cells needed for basic reproduction; checkpoint run metadata and results.
- Do not rewrite completed user work casually. Preserve unrelated changes and show focused diffs.

## Experiment registry

Maintain `experiments/registry.csv` or an equivalent local tracker with:

```text
run_id, timestamp, git_commit, data_version, config_hash, seed,
train_window, validation_scheme, horizons, feature_set, model,
hyperparameters, primary_metric, segment_metrics, interval_metrics,
runtime, artifact_path, status, notes
```

Every comparison table must trace back to saved out-of-sample predictions. Mark exploratory, tuned, confirmatory, selected, rejected, and failed runs. Never hand-copy “best” numbers without run IDs.

## Decision gates summary

1. **Problem gate:** forecast contract is precise and actionable.
2. **Governance gate:** data use is permitted, versioned, and traceable.
3. **Quality gate:** grain, timestamps, target, gaps, and availability are trustworthy.
4. **Learnability gate:** history, signal, and evaluation origins are sufficient for the requested horizon.
5. **Validation gate:** backtest mirrors deployment and is leakage-safe.
6. **Baseline gate:** reference forecasts are correct and competitive.
7. **Candidate gate:** model families follow from data characteristics and constraints.
8. **Diagnostic gate:** residual/forecast failures are understood or explicitly accepted.
9. **Performance gate:** improvement is stable, practically meaningful, and uncertainty-aware.
10. **Operational gate:** inference, monitoring, fallback, retraining, and rollback are defined and tested.

If a gate fails, record the failure, evidence, remediation choices, and the next experiment. Do not automatically force the project forward.

## Definition of done

The project is done only when:

- the forecast contract and acceptance criteria are approved or explicitly assumed;
- Kaggle source, license, retrieval metadata, manifest, and raw checksums are recorded;
- the environment is reproducible and secrets are excluded;
- data quality, availability, leakage, and temporal alignment checks pass;
- the playbook contains evidence and decisions for every applicable phase;
- notebooks restart and run top-to-bottom, with reusable logic tested;
- baselines and candidates share the same realistic backtest;
- model selection includes horizon, segment, stability, uncertainty, runtime, and business-cost evidence;
- final holdout use is controlled and documented;
- residual, constraint, robustness, and probabilistic diagnostics pass or have accepted limitations;
- forecasts and retained runs trace to code, configuration, data, and artifacts;
- the selected model materially and consistently beats the agreed baseline, or the baseline is honestly selected;
- deployment interface, monitoring, retraining, fallback, rollback, ownership, and risks are documented;
- `IMPLEMENTATION_PLAN.md` has no unexplained incomplete items;
- `Forecasting Decision Playbook.md` is current, coherent, and usable by a new practitioner without relying on notebook memory.

End each working session by reporting completed tasks, verification performed, files changed, decisions made, unresolved risks, and the single next recommended action.
