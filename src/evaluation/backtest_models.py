#!/usr/bin/env python3
"""Execute exploratory Phases 8–13 rolling-origin evaluation and diagnostics."""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Sequence

import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_squared_log_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler
from statsmodels.stats.diagnostic import acorr_ljungbox

from src.models.baselines import seasonal_naive_7, seasonal_weekday_median, tsb_forecast, zero_forecast


KEYS = ["store_nbr", "family"]
HORIZON = 16
LAGS = (16, 28, 35, 364, 365, 371)
CATEGORICAL = ["store_nbr", "family", "city", "state", "type", "cluster"]
NUMERIC = ["onpromotion", "horizon", "sales_lag_16", "sales_lag_28", "sales_lag_35", "sales_lag_364", "sales_lag_365", "sales_lag_371", "day_of_week", "day_of_month", "month", "is_weekend", "is_payday", "weekly_sin", "weekly_cos", "annual_sin", "annual_cos"]
FEATURES = CATEGORICAL + NUMERIC


def rmsle(actual: np.ndarray, predicted: np.ndarray) -> float:
    actual = np.asarray(actual, dtype=float)
    predicted = np.maximum(np.asarray(predicted, dtype=float), 0.0)
    return float(np.sqrt(mean_squared_log_error(actual, predicted)))


def make_direct_features(rows: pd.DataFrame, sales_lookup: pd.DataFrame, stores: pd.DataFrame, origin: pd.Timestamp) -> pd.DataFrame:
    """Create the model subset of the Phase 6 direct-safe feature contract."""
    result = rows[["date", "store_nbr", "family", "onpromotion"]].copy()
    result["horizon"] = (result["date"] - pd.Timestamp(origin)).dt.days
    for lag in LAGS:
        lookup = sales_lookup[KEYS + ["date", "sales"]].rename(columns={"date": "source_date", "sales": f"sales_lag_{lag}"})
        result["source_date"] = result["date"] - pd.Timedelta(days=lag)
        result = result.merge(lookup, on=KEYS + ["source_date"], how="left", validate="many_to_one").drop(columns="source_date")
    result = result.merge(stores, on="store_nbr", how="left", validate="many_to_one")
    result["day_of_week"] = result["date"].dt.dayofweek
    result["day_of_month"] = result["date"].dt.day
    result["month"] = result["date"].dt.month
    result["is_weekend"] = result["day_of_week"].isin([5, 6]).astype(int)
    result["is_payday"] = ((result["day_of_month"] == 15) | result["date"].dt.is_month_end).astype(int)
    day = (result["date"] - pd.Timestamp("2013-01-01")).dt.days
    result["weekly_sin"] = np.sin(2 * np.pi * day / 7.0)
    result["weekly_cos"] = np.cos(2 * np.pi * day / 7.0)
    result["annual_sin"] = np.sin(2 * np.pi * day / 365.25)
    result["annual_cos"] = np.cos(2 * np.pi * day / 365.25)
    return result


def ridge_pipeline(alpha: float) -> Pipeline:
    numeric = Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())])
    categorical = Pipeline([("impute", SimpleImputer(strategy="most_frequent")), ("encode", OneHotEncoder(handle_unknown="ignore"))])
    return Pipeline([("preprocess", ColumnTransformer([("numeric", numeric, NUMERIC), ("categorical", categorical, CATEGORICAL)])), ("model", Ridge(alpha=alpha))])


def histgb_pipeline(params: dict[str, object], seed: int) -> Pipeline:
    numeric = Pipeline([("impute", SimpleImputer(strategy="median"))])
    categorical = Pipeline([("impute", SimpleImputer(strategy="most_frequent")), ("encode", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1))])
    model = HistGradientBoostingRegressor(loss="poisson", random_state=seed, **params)
    return Pipeline([("preprocess", ColumnTransformer([("numeric", numeric, NUMERIC), ("categorical", categorical, CATEGORICAL)])), ("model", model)])


def fold_data(train: pd.DataFrame, stores: pd.DataFrame, origin: pd.Timestamp, training_days: int) -> tuple[pd.DataFrame, np.ndarray, pd.DataFrame, pd.DataFrame]:
    origin = pd.Timestamp(origin)
    train_rows = train.loc[train["date"].between(origin - pd.Timedelta(days=training_days - 1), origin)].copy()
    eval_rows = train.loc[train["date"].between(origin + pd.Timedelta(days=1), origin + pd.Timedelta(days=HORIZON))].copy()
    train_features = make_direct_features(train_rows, train, stores, train_rows["date"].min() - pd.Timedelta(days=1))
    # Assign a repeating direct horizon learned across historical 16-day blocks.
    train_features["horizon"] = ((train_rows["date"].reset_index(drop=True) - train_rows["date"].min()).dt.days % HORIZON) + 1
    eval_features = make_direct_features(eval_rows, train, stores, origin)
    return train_features[FEATURES], train_rows["sales"].to_numpy(dtype=float), eval_features[FEATURES], eval_rows


def baseline_predictions(train: pd.DataFrame, eval_rows: pd.DataFrame, origin: pd.Timestamp, tsb_params: dict[str, float]) -> dict[str, np.ndarray]:
    history = train.loc[train["date"].between(origin - pd.Timedelta(days=364), origin), KEYS + ["date", "sales"]]
    future = eval_rows[KEYS + ["date"]].copy()
    predictions = {
        "zero_fallback_v1": zero_forecast(history, future, origin).to_numpy(),
        "seasonal_naive_7_recursive_v1": seasonal_naive_7(history, future, origin).to_numpy(),
        "seasonal_median_28_recursive_v1": seasonal_weekday_median(history, future, origin).to_numpy(),
        "tsb_intermittent_v1": tsb_forecast(history, future, origin, **tsb_params).to_numpy(),
    }
    return predictions


def metric_rows(predictions: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (model, origin), group in predictions.groupby(["model", "origin"], observed=True):
        rows.append({"model": model, "origin": str(pd.Timestamp(origin).date()), "scope": "overall", "value": "all", "n": len(group), "rmsle": rmsle(group["actual"], group["prediction"]), "bias": float((group["prediction"] - group["actual"]).mean())})
        for segment, part in group.groupby("series_class", observed=True):
            rows.append({"model": model, "origin": str(pd.Timestamp(origin).date()), "scope": "series_class", "value": segment, "n": len(part), "rmsle": rmsle(part["actual"], part["prediction"]), "bias": float((part["prediction"] - part["actual"]).mean())})
        for horizon, part in group.groupby("horizon", observed=True):
            rows.append({"model": model, "origin": str(pd.Timestamp(origin).date()), "scope": "horizon", "value": str(horizon), "n": len(part), "rmsle": rmsle(part["actual"], part["prediction"]), "bias": float((part["prediction"] - part["actual"]).mean())})
    return pd.DataFrame(rows)


def tune(train: pd.DataFrame, stores: pd.DataFrame, config: dict[str, object]) -> tuple[dict[str, object], list[dict[str, object]]]:
    trials: list[dict[str, object]] = []
    tuning_origins = [pd.Timestamp(value) for value in config["tuning_origins"]]
    for alpha in config["ridge_alpha_grid"]:
        scores, runtime = [], 0.0
        for origin in tuning_origins:
            x_train, y_train, x_eval, eval_rows = fold_data(train, stores, origin, config["training_window_days"])
            started = time.perf_counter()
            model = ridge_pipeline(float(alpha)).fit(x_train, np.log1p(y_train))
            prediction = np.maximum(np.expm1(model.predict(x_eval)), 0.0)
            runtime += time.perf_counter() - started
            scores.append(rmsle(eval_rows["sales"], prediction))
        trials.append({"model": "global_ridge_log1p_v1", "params": {"alpha": alpha}, "mean_rmsle": float(np.mean(scores)), "std_rmsle": float(np.std(scores)), "runtime_seconds": runtime, "status": "exploratory"})
    for params in config["histgb_grid"]:
        scores, runtime = [], 0.0
        for origin in tuning_origins:
            x_train, y_train, x_eval, eval_rows = fold_data(train, stores, origin, config["training_window_days"])
            started = time.perf_counter()
            model = histgb_pipeline(params, config["seed"]).fit(x_train, y_train)
            prediction = np.maximum(model.predict(x_eval), 0.0)
            runtime += time.perf_counter() - started
            scores.append(rmsle(eval_rows["sales"], prediction))
        trials.append({"model": "global_histgb_poisson_v1", "params": params, "mean_rmsle": float(np.mean(scores)), "std_rmsle": float(np.std(scores)), "runtime_seconds": runtime, "status": "exploratory"})
    for params in config["tsb_grid"]:
        scores, runtime = [], 0.0
        for origin in tuning_origins:
            eval_rows = train.loc[train["date"].between(origin + pd.Timedelta(days=1), origin + pd.Timedelta(days=HORIZON))].copy()
            started = time.perf_counter()
            prediction = baseline_predictions(train, eval_rows, origin, params)["tsb_intermittent_v1"]
            runtime += time.perf_counter() - started
            scores.append(rmsle(eval_rows["sales"], prediction))
        trials.append({"model": "tsb_intermittent_v1", "params": params, "mean_rmsle": float(np.mean(scores)), "std_rmsle": float(np.std(scores)), "runtime_seconds": runtime, "status": "exploratory"})
    selected = {}
    for name in ("global_ridge_log1p_v1", "global_histgb_poisson_v1", "tsb_intermittent_v1"):
        candidates = [trial for trial in trials if trial["model"] == name]
        best = min(candidates, key=lambda item: (item["mean_rmsle"], item["std_rmsle"], item["runtime_seconds"]))
        selected[name] = best["params"]
        best["status"] = "frozen_exploratory_selection"
    return selected, trials


def run_backtest(train: pd.DataFrame, stores: pd.DataFrame, series_profile: pd.DataFrame, config: dict[str, object], selected: dict[str, object]) -> tuple[pd.DataFrame, dict[str, Pipeline]]:
    outputs = []
    last_models: dict[str, Pipeline] = {}
    for origin_value in config["exploratory_origins"]:
        origin = pd.Timestamp(origin_value)
        x_train, y_train, x_eval, eval_rows = fold_data(train, stores, origin, config["training_window_days"])
        predictions = baseline_predictions(train, eval_rows, origin, selected["tsb_intermittent_v1"])
        ridge = ridge_pipeline(float(selected["global_ridge_log1p_v1"]["alpha"])).fit(x_train, np.log1p(y_train))
        predictions["global_ridge_log1p_v1"] = np.maximum(np.expm1(ridge.predict(x_eval)), 0.0)
        histgb = histgb_pipeline(selected["global_histgb_poisson_v1"], config["seed"]).fit(x_train, y_train)
        predictions["global_histgb_poisson_v1"] = np.maximum(histgb.predict(x_eval), 0.0)
        last_models = {"global_ridge_log1p_v1": ridge, "global_histgb_poisson_v1": histgb}
        base = eval_rows[["date", "store_nbr", "family", "sales"]].rename(columns={"sales": "actual"}).copy()
        base["origin"] = origin
        base["horizon"] = (base["date"] - origin).dt.days
        base = base.merge(series_profile[KEYS + ["series_class"]], on=KEYS, how="left", validate="many_to_one")
        for model_name, values in predictions.items():
            frame = base.copy()
            frame["model"] = model_name
            frame["prediction"] = np.maximum(values, 0.0)
            outputs.append(frame)
    return pd.concat(outputs, ignore_index=True), last_models


def diagnostics(predictions: pd.DataFrame, metrics: pd.DataFrame, selected_model: str) -> dict[str, object]:
    chosen = predictions[predictions["model"] == selected_model].copy()
    chosen["residual"] = chosen["actual"] - chosen["prediction"]
    daily = chosen.groupby("date", observed=True)["residual"].sum().sort_index()
    lb = acorr_ljungbox(daily, lags=[1, 7], return_df=True)
    by_horizon = metrics[(metrics["model"] == selected_model) & (metrics["scope"] == "horizon")].groupby("value")["rmsle"].mean()
    by_segment = metrics[(metrics["model"] == selected_model) & (metrics["scope"] == "series_class")].groupby("value")["rmsle"].mean()
    return {
        "selected_exploratory_model": selected_model,
        "overall_bias_units": float((chosen["prediction"] - chosen["actual"]).mean()),
        "nonnegative_violations": int((chosen["prediction"] < 0).sum()),
        "ljung_box_aggregate_daily_residuals": {str(lag): {"statistic": float(lb.loc[lag, "lb_stat"]), "p_value": float(lb.loc[lag, "lb_pvalue"])} for lag in (1, 7)},
        "mean_rmsle_by_horizon": {str(key): float(value) for key, value in by_horizon.items()},
        "mean_rmsle_by_series_class": {str(key): float(value) for key, value in by_segment.items()},
        "worst_absolute_errors": chosen.assign(absolute_error=chosen["residual"].abs()).nlargest(10, "absolute_error")[["date", "store_nbr", "family", "actual", "prediction", "residual", "absolute_error"]].assign(date=lambda x: x["date"].dt.strftime("%Y-%m-%d")).to_dict("records"),
    }


def interpret_and_stress(model: Pipeline, x_eval: pd.DataFrame, y_eval: np.ndarray, base_prediction: np.ndarray, is_ridge: bool) -> dict[str, object]:
    if is_ridge:
        names = model.named_steps["preprocess"].get_feature_names_out()
        coefficients = model.named_steps["model"].coef_
        order = np.argsort(np.abs(coefficients))[-15:][::-1]
        interpretation = [{"feature": str(names[index]), "coefficient": float(coefficients[index])} for index in order]
    else:
        rng = np.random.default_rng(20260718)
        sample_size = min(5000, len(x_eval))
        positions = rng.choice(len(x_eval), size=sample_size, replace=False)
        sample = x_eval.iloc[positions].copy()
        sample_actual = y_eval[positions]
        base_score = rmsle(sample_actual, model.predict(sample))
        importance = []
        for column in FEATURES:
            permuted = sample.copy()
            permuted[column] = rng.permutation(permuted[column].to_numpy())
            importance.append({"feature": column, "rmsle_increase": float(rmsle(sample_actual, model.predict(permuted)) - base_score)})
        interpretation = sorted(importance, key=lambda item: item["rmsle_increase"], reverse=True)[:15]
    stresses = {}
    promoted = x_eval.copy()
    promoted["onpromotion"] = 0
    pred = model.predict(promoted)
    if is_ridge:
        pred = np.expm1(pred)
    stresses["remove_promotions"] = {"prediction_mean_change_percentage": float((np.maximum(pred, 0).mean() / max(base_prediction.mean(), 1e-12) - 1) * 100), "rmsle": rmsle(y_eval, pred)}
    stale = x_eval.copy()
    for column in [name for name in NUMERIC if name.startswith("sales_lag")]:
        stale[column] = np.nan
    pred = model.predict(stale)
    if is_ridge:
        pred = np.expm1(pred)
    stresses["missing_sales_lags"] = {"prediction_mean_change_percentage": float((np.maximum(pred, 0).mean() / max(base_prediction.mean(), 1e-12) - 1) * 100), "rmsle": rmsle(y_eval, pred)}
    key = "top_absolute_ridge_coefficients_associative" if is_ridge else "oos_permutation_importance_associative"
    return {key: interpretation, "stress_tests": stresses}


def analyze(raw_dir: Path, config_path: Path, processed_profile: Path, output_dir: Path, experiments_dir: Path) -> dict[str, object]:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    train = pd.read_csv(raw_dir / "train.csv", parse_dates=["date"])
    stores = pd.read_csv(raw_dir / "stores.csv")
    series_profile = pd.read_csv(processed_profile)
    config_hash = hashlib.sha256(config_path.read_bytes()).hexdigest()
    selected, trials = tune(train, stores, config)
    predictions, fitted = run_backtest(train, stores, series_profile, config, selected)
    metrics = metric_rows(predictions)
    overall = metrics[metrics["scope"] == "overall"].groupby("model")["rmsle"].agg(["mean", "std", "max"]).sort_values("mean")
    selected_model = str(overall.index[0])
    seasonal_score = float(overall.loc["seasonal_naive_7_recursive_v1", "mean"])
    selected_score = float(overall.iloc[0]["mean"])
    improvement = (seasonal_score / selected_score - 1) * 100
    overall_folds = metrics[metrics["scope"] == "overall"].pivot(index="origin", columns="model", values="rmsle")
    fold_improvements = ((overall_folds["seasonal_naive_7_recursive_v1"] / overall_folds[selected_model]) - 1) * 100
    diagnostic = diagnostics(predictions, metrics, selected_model)

    last_origin = pd.Timestamp(config["exploratory_origins"][-1])
    x_train, y_train, x_eval, eval_rows = fold_data(train, stores, last_origin, config["training_window_days"])
    model_interpretation = {}
    for name, model in fitted.items():
        raw = model.predict(x_eval)
        pred = np.maximum(np.expm1(raw), 0) if name == "global_ridge_log1p_v1" else np.maximum(raw, 0)
        model_interpretation[name] = interpret_and_stress(model, x_eval, eval_rows["sales"].to_numpy(), pred, name == "global_ridge_log1p_v1")

    practical_pass = bool(improvement >= config["practical_improvement_threshold_percentage"] and (fold_improvements >= config["practical_improvement_threshold_percentage"]).all())
    residual_risk = diagnostic["ljung_box_aggregate_daily_residuals"]["7"]["p_value"] < 0.05
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(), "software": {"pandas": pd.__version__, "numpy": np.__version__, "scikit_learn": sklearn.__version__},
        "config_hash": config_hash, "seed": config["seed"], "exploratory_origins": config["exploratory_origins"],
        "reserved_confirmatory_origin": config["reserved_confirmatory_origin"], "competition_test_used": False, "reserved_origin_used": False,
        "frozen_hyperparameters": selected, "tuning_trials": trials,
        "overall_model_comparison": {name: {metric: float(value) if pd.notna(value) else None for metric, value in row.items()} for name, row in overall.iterrows()},
        "exploratory_recommendation": selected_model, "seasonal_naive_relative_improvement_percentage": float(improvement),
        "fold_improvement_percentages": {str(key): float(value) for key, value in fold_improvements.items()},
        "practical_threshold_percentage": config["practical_improvement_threshold_percentage"],
        "performance_gate": "pass_with_residual_dependence_risk" if practical_pass and residual_risk else ("pass_exploratory" if practical_pass else "baseline_remains_competitive"),
        "diagnostics": diagnostic, "interpretation_and_stress": model_interpretation,
        "limitations": ["All results are exploratory; the 2017-07-30 confirmatory origin and competition test remain unopened.", "The compact global-model feature subset omits oil, transactions, and holidays; later ablation may add them under the Phase 6 contract.", "Ridge coefficients and stress responses are predictive associations, not causal effects.", "TSB is primarily a segment challenger; its overall metric is not a routing recommendation."],
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    experiments_dir.mkdir(parents=True, exist_ok=True)
    predictions.to_csv(output_dir / "exploratory_predictions.csv", index=False, date_format="%Y-%m-%d")
    metrics.to_csv(output_dir / "metrics_by_fold_horizon_segment.csv", index=False)
    pd.DataFrame(trials).assign(params=lambda frame: frame["params"].map(json.dumps)).to_csv(output_dir / "tuning_trials.csv", index=False)
    (output_dir / "phase8_13_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    lines = ["# Phases 8–13 Exploratory Modeling Evidence", "", f"Generated (UTC): {report['generated_at_utc']}", "", "## Validation contract", "", f"- Exploratory 16-day origins: {', '.join(config['exploratory_origins'])}.", f"- Reserved confirmatory origin: {config['reserved_confirmatory_origin']} (unused).", "- Competition test: unused.", "", "## Overall rolling-origin RMSLE", ""]
    for name, row in overall.iterrows():
        lines.append(f"- {name}: mean {row['mean']:.5f}, SD {row['std']:.5f}, worst fold {row['max']:.5f}.")
    lines += ["", "## Selection and diagnostics", "", f"- Exploratory recommendation: **{selected_model}**.", f"- Improvement over lag-7 seasonal naive: {improvement:.2f}% (threshold {config['practical_improvement_threshold_percentage']:.2f}%).", f"- Fold improvements: {', '.join(f'{key}: {value:.2f}%' for key, value in report['fold_improvement_percentages'].items())}.", f"- Performance gate: **{report['performance_gate']}**.", f"- Aggregate residual Ljung–Box lag-7 p-value: {diagnostic['ljung_box_aggregate_daily_residuals']['7']['p_value']:.4g}.", f"- Nonnegative violations: {diagnostic['nonnegative_violations']}.", "", "## Interpretation and stress", "", "- Ridge coefficient rankings and promotion/missing-lag stress results are saved in JSON and are associative only.", "- Segment, horizon, fold, bias, and extreme-error diagnostics are saved in the metrics/prediction artifacts.", "", "## Gate", "", "The candidate is an exploratory recommendation with residual-dependence risk. Phase 14 must freeze the rule before opening the reserved origin.", ""]
    (output_dir / "phase8_13_report.md").write_text("\n".join(lines), encoding="utf-8")
    registry = pd.DataFrame([{"run_id": f"phase8_13_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}", "timestamp": report["generated_at_utc"], "git_commit": "working_tree", "data_version": "store_sales_phase1_manifest", "config_hash": config_hash, "seed": config["seed"], "train_window": f"rolling_{config['training_window_days']}d", "validation_scheme": "4 exploratory rolling origins; 16-day horizon", "horizons": "1-16", "feature_set": "phase6_direct_safe_subset", "model": selected_model, "hyperparameters": json.dumps(selected.get(selected_model, {}), sort_keys=True), "primary_metric": selected_score, "segment_metrics": "phase8_13/metrics_by_fold_horizon_segment.csv", "interval_metrics": "not_applicable_point_forecast", "runtime": sum(trial["runtime_seconds"] for trial in trials), "artifact_path": str(output_dir), "status": "exploratory_recommendation", "notes": "reserved origin and competition test unused"}])
    registry.to_csv(experiments_dir / "registry.csv", index=False)
    return report


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw/store_sales"))
    parser.add_argument("--config", type=Path, default=Path("configs/experiments_phase8_13.json"))
    parser.add_argument("--series-profile", type=Path, default=Path("data/processed/v1/series_profile_v1.csv"))
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/reports/phase8_13"))
    parser.add_argument("--experiments-dir", type=Path, default=Path("experiments"))
    args = parser.parse_args(argv)
    report = analyze(args.raw_dir, args.config, args.series_profile, args.output_dir, args.experiments_dir)
    print(json.dumps({"gate": report["performance_gate"], "recommendation": report["exploratory_recommendation"], "improvement_pct": report["seasonal_naive_relative_improvement_percentage"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
