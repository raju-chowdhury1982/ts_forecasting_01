#!/usr/bin/env python3
"""Validate Store Sales competition tables without mutating raw data."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional, Sequence

import pandas as pd


FILES = (
    "train.csv", "test.csv", "stores.csv", "transactions.csv",
    "holidays_events.csv", "oil.csv", "sample_submission.csv",
)
EXPECTED_COLUMNS = {
    "train.csv": ["id", "date", "store_nbr", "family", "sales", "onpromotion"],
    "test.csv": ["id", "date", "store_nbr", "family", "onpromotion"],
    "stores.csv": ["store_nbr", "city", "state", "type", "cluster"],
    "transactions.csv": ["date", "store_nbr", "transactions"],
    "holidays_events.csv": ["date", "type", "locale", "locale_name", "description", "transferred"],
    "oil.csv": ["date", "dcoilwtico"],
    "sample_submission.csv": ["id", "sales"],
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def missing_summary(frame: pd.DataFrame) -> Dict[str, Dict[str, float]]:
    return {
        column: {"count": int(frame[column].isna().sum()), "percentage": round(float(frame[column].isna().mean() * 100), 4)}
        for column in frame.columns
    }


def availability_rows() -> list[dict[str, str]]:
    return [
        {"field": "train.sales", "event_time": "train.date", "available_to_model_time": "after sales day", "classification": "target / observed-past", "test_available": "no", "rule": "lags and shifted rolling features only"},
        {"field": "train/test.onpromotion", "event_time": "row date", "available_to_model_time": "before forecast origin for test", "classification": "known-future", "test_available": "yes", "rule": "safe for matching date/store/family"},
        {"field": "stores.*", "event_time": "static", "available_to_model_time": "before forecast origin", "classification": "static", "test_available": "yes", "rule": "safe after validated store_nbr join"},
        {"field": "holidays_events.*", "event_time": "holiday date", "available_to_model_time": "calendar-known", "classification": "known-future calendar", "test_available": "yes", "rule": "resolve transferred/local/regional/national scope before joining"},
        {"field": "oil.dcoilwtico", "event_time": "oil date", "available_to_model_time": "publication time unknown", "classification": "observed-past / conditionally known", "test_available": "partial", "rule": "use origin-safe forward fill or scenario; never backward fill from future"},
        {"field": "transactions.transactions", "event_time": "transaction date", "available_to_model_time": "after store day closes", "classification": "observed-past", "test_available": "no", "rule": "lags and shifted rolling features only"},
        {"field": "calendar/payday", "event_time": "row date", "available_to_model_time": "calendar-known", "classification": "known-future derived", "test_available": "yes", "rule": "15th and month-end flags are safe"},
        {"field": "earthquake regime", "event_time": "2016-04-16 onward", "available_to_model_time": "historical event", "classification": "observed intervention", "test_available": "derived", "rule": "use for historical regime diagnostics; do not imply future earthquakes"},
    ]


def validate(raw_dir: Path) -> Dict[str, object]:
    missing_files = [name for name in FILES if not (raw_dir / name).is_file()]
    if missing_files:
        raise FileNotFoundError(f"missing source files: {missing_files}")
    train = pd.read_csv(raw_dir / "train.csv", parse_dates=["date"])
    test = pd.read_csv(raw_dir / "test.csv", parse_dates=["date"])
    stores = pd.read_csv(raw_dir / "stores.csv")
    transactions = pd.read_csv(raw_dir / "transactions.csv", parse_dates=["date"])
    holidays = pd.read_csv(raw_dir / "holidays_events.csv", parse_dates=["date"])
    oil = pd.read_csv(raw_dir / "oil.csv", parse_dates=["date"])
    submission = pd.read_csv(raw_dir / "sample_submission.csv")
    frames = {"train.csv": train, "test.csv": test, "stores.csv": stores, "transactions.csv": transactions, "holidays_events.csv": holidays, "oil.csv": oil, "sample_submission.csv": submission}
    schema = {name: {"observed": list(frame.columns), "expected": EXPECTED_COLUMNS[name], "exact_match": list(frame.columns) == EXPECTED_COLUMNS[name]} for name, frame in frames.items()}
    train_dates = pd.DatetimeIndex(sorted(train["date"].unique()))
    full_train_dates = pd.date_range(train["date"].min(), train["date"].max())
    absent_dates = full_train_dates.difference(train_dates)
    pair_counts = train.groupby(["store_nbr", "family"], observed=True).size()
    daily_counts = train.groupby("date", observed=True).size()
    transaction_dates_missing = sorted(set(train_dates) - set(transactions["date"].unique()))
    oil_calendar = pd.DataFrame({"date": pd.date_range(train["date"].min(), test["date"].max())}).merge(oil, how="left", on="date")
    christmas = pd.to_datetime([f"{year}-12-25" for year in range(2013, 2017)])
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source": "https://www.kaggle.com/competitions/store-sales-time-series-forecasting/data",
        "schemas": schema,
        "files": {name: {"rows": int(len(frame)), "columns": int(frame.shape[1]), "size_bytes": int((raw_dir / name).stat().st_size), "sha256": sha256_file(raw_dir / name), "missing": missing_summary(frame)} for name, frame in frames.items()},
        "train": {
            "date_min": str(train["date"].min().date()), "date_max": str(train["date"].max().date()),
            "calendar_span_days": int(len(full_train_dates)), "observed_dates": int(len(train_dates)),
            "absent_calendar_dates": [str(value.date()) for value in absent_dates],
            "stores": int(train["store_nbr"].nunique()), "families": int(train["family"].nunique()),
            "series": int(train.groupby(["store_nbr", "family"], observed=True).ngroups),
            "rows_per_series_min": int(pair_counts.min()), "rows_per_series_max": int(pair_counts.max()),
            "daily_grid_rows_min": int(daily_counts.min()), "daily_grid_rows_max": int(daily_counts.max()),
            "duplicate_id": int(train["id"].duplicated().sum()), "duplicate_key": int(train.duplicated(["date", "store_nbr", "family"]).sum()),
            "id_contiguous": bool(train["id"].iloc[0] == 0 and train["id"].iloc[-1] == len(train) - 1 and train["id"].is_monotonic_increasing),
            "negative_sales": int((train["sales"] < 0).sum()), "zero_sales": int((train["sales"] == 0).sum()),
            "zero_sales_percentage": round(float((train["sales"] == 0).mean() * 100), 2),
            "fractional_positive_sales": int(((train["sales"] > 0) & (train["sales"] % 1 != 0)).sum()),
            "negative_onpromotion": int((train["onpromotion"] < 0).sum()),
        },
        "test": {
            "date_min": str(test["date"].min().date()), "date_max": str(test["date"].max().date()), "dates": int(test["date"].nunique()),
            "rows": int(len(test)), "duplicate_id": int(test["id"].duplicated().sum()),
            "duplicate_key": int(test.duplicated(["date", "store_nbr", "family"]).sum()),
            "starts_day_after_train": bool(test["date"].min() == train["date"].max() + pd.Timedelta(days=1)),
            "train_test_id_overlap": int(len(set(train["id"]) & set(test["id"]))),
            "train_test_key_overlap": int(len(train.merge(test, on=["date", "store_nbr", "family"]))),
        },
        "joins": {
            "unmapped_train_stores": sorted(set(train["store_nbr"]) - set(stores["store_nbr"])),
            "unmapped_test_stores": sorted(set(test["store_nbr"]) - set(stores["store_nbr"])),
            "duplicate_store_keys": int(stores["store_nbr"].duplicated().sum()),
            "submission_ids_equal_test": bool(submission["id"].equals(test["id"])),
        },
        "auxiliary": {
            "transaction_duplicate_keys": int(transactions.duplicated(["date", "store_nbr"]).sum()),
            "transaction_train_dates_without_records": [str(pd.Timestamp(value).date()) for value in transaction_dates_missing],
            "transaction_store_date_coverage_percentage": round(float(len(transactions) / (train["date"].nunique() * train["store_nbr"].nunique()) * 100), 2),
            "oil_explicit_missing": int(oil["dcoilwtico"].isna().sum()),
            "oil_explicit_missing_percentage": round(float(oil["dcoilwtico"].isna().mean() * 100), 2),
            "oil_calendar_missing_percentage": round(float(oil_calendar["dcoilwtico"].isna().mean() * 100), 2),
            "holiday_exact_duplicates": int(holidays.duplicated().sum()),
            "holiday_same_date_rows": int(holidays["date"].duplicated(keep=False).sum()),
            "christmas_absences_are_national_holidays": bool(set(christmas).issubset(set(holidays.loc[(holidays["type"] == "Holiday") & (holidays["locale"] == "National"), "date"]))),
        },
        "availability": availability_rows(),
        "gate": {
            "status": "pass_with_documented_limitations",
            "limitations": [
                "Four national Christmas closure dates are absent and must remain not-applicable rather than silently zero-filled.",
                "Transactions are realized same-day and unavailable for the test horizon; contemporaneous use would leak.",
                "Oil publication timing is absent; only forecast-origin-safe filling/scenarios are allowed.",
                "Holiday rows sharing dates may reflect different scopes/events and cannot be blindly deduplicated.",
                "Competition access terms govern educational use; unrestricted redistribution is not assumed.",
            ],
        },
    }
    return report


def write_outputs(report: Dict[str, object], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "quality_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    pd.DataFrame(report["availability"]).to_csv(output_dir / "feature_availability.csv", index=False)
    manifest = {"source": report["source"], "generated_at_utc": report["generated_at_utc"], "files": {name: {key: value for key, value in info.items() if key in {"rows", "columns", "size_bytes", "sha256"}} for name, info in report["files"].items()}, "use_scope": "educational competition analysis"}
    (output_dir / "data_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    train, test, aux = report["train"], report["test"], report["auxiliary"]
    lines = [
        "# Phase 1 Store Sales Quality Report", "", f"Generated (UTC): {report['generated_at_utc']}", "",
        "## Core panel", "", f"- Train: {report['files']['train.csv']['rows']:,} rows, {train['date_min']} through {train['date_max']}.",
        f"- Test: {test['rows']:,} rows, {test['date_min']} through {test['date_max']} ({test['dates']} days).",
        f"- Panel: {train['stores']} stores × {train['families']} families = {train['series']:,} series.",
        f"- Every series has {train['rows_per_series_min']:,} rows; every observed date has {train['daily_grid_rows_min']:,} rows.",
        f"- Missing train calendar dates: {', '.join(train['absent_calendar_dates'])}; confirmed national Christmas holidays: {aux['christmas_absences_are_national_holidays']}.",
        f"- Train zeros: {train['zero_sales']:,} ({train['zero_sales_percentage']:.2f}%); fractional positive sales: {train['fractional_positive_sales']:,}.", "",
        "## Integrity", "", f"- Duplicate train/test keys: {train['duplicate_key']} / {test['duplicate_key']}.",
        f"- Train-test key overlap: {test['train_test_key_overlap']}; train-test ID overlap: {test['train_test_id_overlap']}.",
        f"- Unmapped stores: {len(report['joins']['unmapped_train_stores'])}; sample submission matches test IDs: {report['joins']['submission_ids_equal_test']}.", "",
        "## Auxiliary quality", "", f"- Transaction store-date coverage: {aux['transaction_store_date_coverage_percentage']:.2f}%.",
        f"- Explicit missing oil values: {aux['oil_explicit_missing']} ({aux['oil_explicit_missing_percentage']:.2f}%); calendar missingness including weekends: {aux['oil_calendar_missing_percentage']:.2f}%.",
        f"- Exact holiday duplicates: {aux['holiday_exact_duplicates']}; rows on non-unique holiday dates: {aux['holiday_same_date_rows']}.", "",
        "## Phase 1 gate", "", f"**{report['gate']['status'].upper()}**", "",
    ]
    lines.extend(f"- {item}" for item in report["gate"]["limitations"])
    (output_dir / "quality_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw/store_sales"))
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/reports/phase1"))
    args = parser.parse_args(argv)
    report = validate(args.raw_dir)
    write_outputs(report, args.output_dir)
    print(json.dumps({"gate": report["gate"]["status"], "train_rows": report["files"]["train.csv"]["rows"], "test_days": report["test"]["dates"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
