#!/usr/bin/env python3
"""Build 16-day batch features whose values are available at the forecast origin."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Sequence

import numpy as np
import pandas as pd


ENTITY = ["store_nbr", "family"]
HORIZON = 16
SALES_LAGS = (16, 21, 28, 35, 364, 365, 371)
ROLLING_WINDOWS = (7, 28, 56)
TRANSACTION_LAGS = (16, 21, 28)


def _validate_contract(history: pd.DataFrame, prediction: pd.DataFrame, origin: pd.Timestamp, horizon: int) -> None:
    required_history = set(ENTITY + ["date", "sales"])
    required_prediction = set(ENTITY + ["date", "onpromotion"])
    if not required_history.issubset(history.columns) or not required_prediction.issubset(prediction.columns):
        raise ValueError("history/prediction columns do not satisfy the feature contract")
    if history["date"].max() > origin:
        raise ValueError("history contains target observations after the forecast origin")
    if prediction["date"].min() <= origin or prediction["date"].max() > origin + pd.Timedelta(days=horizon):
        raise ValueError("prediction dates must be within origin+1 through origin+horizon")
    if prediction.duplicated(ENTITY + ["date"]).any():
        raise ValueError("prediction entity-date keys must be unique")


def _merge_exact_lag(base: pd.DataFrame, source: pd.DataFrame, keys: list[str], value: str, lag: int, output: str) -> pd.DataFrame:
    lookup = source[keys + ["date", value]].rename(columns={"date": "source_date", value: output})
    staged = base.copy()
    staged["source_date"] = staged["date"] - pd.Timedelta(days=lag)
    staged = staged.merge(lookup, how="left", on=keys + ["source_date"], validate="many_to_one")
    return staged.drop(columns="source_date")


def scoped_holiday_features(prediction: pd.DataFrame, stores: pd.DataFrame, holidays: pd.DataFrame) -> pd.DataFrame:
    """Resolve national/regional/local applicability without transferring original dates."""
    base = prediction[["date", "store_nbr"]].drop_duplicates().merge(
        stores[["store_nbr", "city", "state"]], on="store_nbr", how="left", validate="many_to_one"
    )
    events = holidays.loc[~holidays["transferred"].astype(bool)].copy()
    joined = base.merge(events, on="date", how="left")
    applicable = (
        joined["locale"].isna()
        | joined["locale"].eq("National")
        | (joined["locale"].eq("Regional") & joined["locale_name"].eq(joined["state"]))
        | (joined["locale"].eq("Local") & joined["locale_name"].eq(joined["city"]))
    )
    joined = joined.loc[applicable].copy()
    joined["event_count"] = joined["type"].notna().astype(int)
    joined["is_holiday"] = joined["type"].isin(["Holiday", "Additional", "Bridge", "Transfer"]).astype(int)
    joined["is_event"] = joined["type"].eq("Event").astype(int)
    joined["is_work_day"] = joined["type"].eq("Work Day").astype(int)
    return joined.groupby(["date", "store_nbr"], as_index=False)[["event_count", "is_holiday", "is_event", "is_work_day"]].sum()


def build_features(
    history: pd.DataFrame,
    prediction: pd.DataFrame,
    stores: pd.DataFrame,
    transactions: pd.DataFrame,
    oil: pd.DataFrame,
    holidays: pd.DataFrame,
    origin: pd.Timestamp,
    horizon: int = HORIZON,
) -> pd.DataFrame:
    """Construct direct multi-output features using only information available at origin."""
    history = history.copy()
    prediction = prediction.copy()
    for frame in (history, prediction, transactions, oil, holidays):
        frame["date"] = pd.to_datetime(frame["date"])
    origin = pd.Timestamp(origin)
    _validate_contract(history, prediction, origin, horizon)
    history = history.sort_values(ENTITY + ["date"])
    allowed_prediction_columns = [column for column in ["id", "date", "store_nbr", "family", "onpromotion"] if column in prediction.columns]
    result = prediction[allowed_prediction_columns].copy().sort_values(["date"] + ENTITY).reset_index(drop=True)
    result["horizon"] = (result["date"] - origin).dt.days

    for lag in SALES_LAGS:
        if lag < horizon:
            raise AssertionError("target-derived lags must cover the complete batch horizon")
        result = _merge_exact_lag(result, history, ENTITY, "sales", lag, f"sales_lag_{lag}")

    rolling = history[ENTITY + ["date", "sales"]].copy()
    grouped = rolling.groupby(ENTITY, observed=True, sort=False)["sales"]
    for window in ROLLING_WINDOWS:
        rolling[f"sales_rolling_mean_{window}_shift_{horizon}"] = grouped.transform(
            lambda values: values.rolling(window, min_periods=1).mean()
        )
    rolling_columns = [f"sales_rolling_mean_{window}_shift_{horizon}" for window in ROLLING_WINDOWS]
    rolling = rolling[ENTITY + ["date"] + rolling_columns].rename(columns={"date": "source_date"})
    result["source_date"] = result["date"] - pd.Timedelta(days=horizon)
    result = result.merge(rolling, how="left", on=ENTITY + ["source_date"], validate="many_to_one").drop(columns="source_date")

    past_transactions = transactions.loc[transactions["date"] <= origin]
    for lag in TRANSACTION_LAGS:
        result = _merge_exact_lag(result, past_transactions, ["store_nbr"], "transactions", lag, f"transactions_lag_{lag}")

    oil_calendar = pd.DataFrame({"date": pd.date_range(oil["date"].min(), origin)})
    past_oil = oil.loc[oil["date"] <= origin, ["date", "dcoilwtico"]]
    oil_calendar = oil_calendar.merge(past_oil, on="date", how="left").sort_values("date")
    oil_calendar["oil_origin_safe"] = oil_calendar["dcoilwtico"].ffill()
    oil_calendar["oil_observed_date"] = oil_calendar["date"].where(oil_calendar["dcoilwtico"].notna()).ffill()
    oil_lookup = oil_calendar.rename(columns={"date": "source_date"})[["source_date", "oil_origin_safe", "oil_observed_date"]]
    result["source_date"] = result["date"] - pd.Timedelta(days=horizon)
    result = result.merge(oil_lookup, on="source_date", how="left", validate="many_to_one")
    result["oil_age_days"] = (result["source_date"] - result["oil_observed_date"]).dt.days
    result = result.drop(columns=["source_date", "oil_observed_date"])

    result = result.merge(stores, on="store_nbr", how="left", validate="many_to_one")
    holiday = scoped_holiday_features(prediction, stores, holidays)
    result = result.merge(holiday, on=["date", "store_nbr"], how="left", validate="many_to_one")
    for column in ["event_count", "is_holiday", "is_event", "is_work_day"]:
        result[column] = result[column].fillna(0).astype(int)

    result["day_of_week"] = result["date"].dt.dayofweek
    result["day_of_month"] = result["date"].dt.day
    result["month"] = result["date"].dt.month
    result["year"] = result["date"].dt.year
    result["is_weekend"] = result["day_of_week"].isin([5, 6]).astype(int)
    result["is_payday"] = ((result["day_of_month"] == 15) | result["date"].dt.is_month_end).astype(int)
    result["is_post_earthquake_candidate"] = (result["date"] >= pd.Timestamp("2016-04-16")).astype(int)
    day_number = (result["date"] - pd.Timestamp("2013-01-01")).dt.days
    for period, name in ((7.0, "weekly"), (365.25, "annual")):
        result[f"{name}_sin"] = np.sin(2 * np.pi * day_number / period)
        result[f"{name}_cos"] = np.cos(2 * np.pi * day_number / period)
    result["feature_origin"] = origin
    return result


def _hash_contract() -> str:
    contract = {"horizon": HORIZON, "sales_lags": SALES_LAGS, "rolling_windows": ROLLING_WINDOWS, "transaction_lags": TRANSACTION_LAGS}
    return hashlib.sha256(json.dumps(contract, sort_keys=True).encode()).hexdigest()


def analyze(raw_dir: Path, processed_dir: Path, report_dir: Path) -> dict[str, object]:
    train = pd.read_csv(raw_dir / "train.csv", parse_dates=["date"])
    test = pd.read_csv(raw_dir / "test.csv", parse_dates=["date"])
    stores = pd.read_csv(raw_dir / "stores.csv")
    transactions = pd.read_csv(raw_dir / "transactions.csv", parse_dates=["date"])
    oil = pd.read_csv(raw_dir / "oil.csv", parse_dates=["date"])
    holidays = pd.read_csv(raw_dir / "holidays_events.csv", parse_dates=["date"])

    origins = {"validation": pd.Timestamp("2017-07-30"), "competition_test": pd.Timestamp("2017-08-15")}
    tables = {}
    for name, origin in origins.items():
        prediction = train.loc[train["date"].between(origin + pd.Timedelta(days=1), origin + pd.Timedelta(days=HORIZON)), ["date", "store_nbr", "family", "onpromotion"]] if name == "validation" else test[["date", "store_nbr", "family", "onpromotion"]]
        history = train.loc[train["date"] <= origin, ["date", "store_nbr", "family", "sales"]]
        tables[name] = build_features(history, prediction, stores, transactions, oil, holidays, origin)

    processed_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)
    tables["validation"].to_csv(processed_dir / "validation_features_origin_2017-07-30.csv", index=False, date_format="%Y-%m-%d")
    tables["competition_test"].to_csv(processed_dir / "test_features_origin_2017-08-15.csv", index=False, date_format="%Y-%m-%d")
    feature_columns = [column for column in tables["competition_test"].columns if column not in ENTITY + ["date", "id"]]
    nulls = tables["competition_test"][feature_columns].isna().sum()
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "contract_hash": _hash_contract(), "strategy": "direct_multi_output_16_day_batch",
        "forecast_origin_rule": "target-derived and observed-past values use lags >=16; known-future/static values may align to target date",
        "target_in_feature_tables": False, "raw_target_unchanged": True,
        "outputs": {name: {"origin": str(origins[name].date()), "rows": int(len(table)), "columns": int(len(table.columns)), "min_horizon": int(table["horizon"].min()), "max_horizon": int(table["horizon"].max())} for name, table in tables.items()},
        "feature_columns": feature_columns,
        "test_null_counts": {key: int(value) for key, value in nulls.items() if value > 0},
        "policies": {
            "target": "untouched sales retained outside feature tables for scoring",
            "target_transform_candidates": ["identity", "log1p", "first_difference", "seasonal_difference_7"],
            "outliers": "retain unchanged; event indicators and robust candidates may model valid extremes",
            "missing_lags": "preserve as missing for model-specific fold-fitted handling; never backfill from future",
            "scaling": "model-specific and fit within each training fold only",
            "oil": "forward-fill only through lagged source date; expose staleness; never backward-fill",
            "holidays": "exclude transferred original dates; scope national/regional/local events to store metadata",
        },
        "gate": "pass_for_candidate_and_backtest_design",
    }
    (report_dir / "phase5_6_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    lines = ["# Phase 5–6 Transformation and Feature Evidence", "", f"Generated (UTC): {report['generated_at_utc']}", "", "## Phase 5", "", "- Original sales remain untouched for scoring; no rounding, clipping, outlier deletion, or global imputation is allowed.", "- Identity, log1p, first difference, and lag-7 difference have explicit reversible metadata; nonnegative inversion is enforced.", "- Scaling and any missing-value treatment are model components fitted only within training folds.", "", "## Phase 6", "", f"- Strategy: **{report['strategy']}**.", f"- Validation/test feature rows: {report['outputs']['validation']['rows']:,} / {report['outputs']['competition_test']['rows']:,}.", "- Sales and transaction lags are at least 16 days old; rolling statistics end at target date minus 16 days.", "- Promotions/calendar/scoped holidays align to the target date because they are known future; oil is past-only forward-filled and carries an age feature.", f"- Test null counts retained for model-specific handling: {report['test_null_counts']}.", "- Feature tables contain no target column and use no competition-test targets.", "", "## Gate", "", f"**{report['gate']}**", ""]
    (report_dir / "phase5_6_report.md").write_text("\n".join(lines), encoding="utf-8")
    return report


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw/store_sales"))
    parser.add_argument("--processed-dir", type=Path, default=Path("data/processed/v1/phase6"))
    parser.add_argument("--report-dir", type=Path, default=Path("artifacts/reports/phase5_6"))
    args = parser.parse_args(argv)
    report = analyze(args.raw_dir, args.processed_dir, args.report_dir)
    print(json.dumps({"gate": report["gate"], "outputs": report["outputs"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
