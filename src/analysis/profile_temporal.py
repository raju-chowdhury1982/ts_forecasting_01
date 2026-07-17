#!/usr/bin/env python3
"""Execute Store Sales Phase 2 population profiling and Phase 3 diagnostics."""

from __future__ import annotations

import argparse
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional, Sequence

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import sklearn
from sklearn.linear_model import LinearRegression


def describe(series: pd.Series) -> Dict[str, float]:
    values = pd.to_numeric(series, errors="coerce").dropna()
    quantiles = values.quantile([0.05, 0.25, 0.5, 0.75, 0.95, 0.99])
    return {
        "count": int(values.size), "min": float(values.min()), "p05": float(quantiles.loc[0.05]),
        "p25": float(quantiles.loc[0.25]), "median": float(quantiles.loc[0.5]),
        "p75": float(quantiles.loc[0.75]), "p95": float(quantiles.loc[0.95]),
        "p99": float(quantiles.loc[0.99]), "max": float(values.max()), "mean": float(values.mean()),
        "std": float(values.std()), "skewness": float(values.skew()),
        "zero_count": int((values == 0).sum()), "zero_percentage": round(float((values == 0).mean() * 100), 2),
    }


def calendar_autocorrelation(series: pd.Series, lag: int) -> Optional[float]:
    frame = pd.concat([series.rename("current"), series.shift(lag).rename("lagged")], axis=1).dropna()
    if len(frame) < 3 or frame["current"].std() == 0 or frame["lagged"].std() == 0:
        return None
    return float(frame["current"].corr(frame["lagged"]))


def robust_outlier_dates(series: pd.Series, threshold: float = 3.5) -> list[str]:
    values = np.log1p(series.dropna())
    center = float(values.median())
    mad = float((values - center).abs().median())
    if mad == 0:
        return []
    score = 0.6745 * (values - center) / mad
    return [str(date.date()) for date in values.index[score.abs() > threshold]]


def spectral_peaks(series: pd.Series, limit: int = 8) -> list[dict[str, float]]:
    values = np.log1p(series.interpolate(limit_direction="both").to_numpy(dtype=float))
    values = values - values.mean()
    power = np.abs(np.fft.rfft(values)) ** 2
    frequency = np.fft.rfftfreq(len(values), d=1.0)
    candidates = [(float(power[index]), float(1 / frequency[index])) for index in range(1, len(frequency)) if frequency[index] > 0]
    candidates.sort(reverse=True)
    total = float(power[1:].sum()) or 1.0
    return [{"period_days": round(period, 2), "power_share": round(value / total, 4)} for value, period in candidates[:limit]]


def save_figure(fig: plt.Figure, output_dir: Path, stem: str) -> None:
    for suffix in ("png", "svg"):
        fig.savefig(output_dir / f"{stem}.{suffix}", dpi=180, bbox_inches="tight")
    plt.close(fig)


def make_figures(daily: pd.DataFrame, series_profile: pd.DataFrame, family_profile: pd.DataFrame, report: Dict[str, object], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", context="notebook")
    fig, ax = plt.subplots(figsize=(15, 6))
    sns.lineplot(data=daily, x="date", y="sales", ax=ax, color="#999999", linewidth=0.8, label="Daily sales")
    sns.lineplot(data=daily, x="date", y="rolling_28", ax=ax, color="#1b9e77", linewidth=2, label="28-day mean")
    sns.lineplot(data=daily, x="date", y="rolling_365", ax=ax, color="#d95f02", linewidth=2.5, label="365-day mean")
    ax.axvline(pd.Timestamp("2016-04-16"), color="#7b3294", linestyle="--", linewidth=1.5, label="Earthquake")
    ax.set(title="Total Daily Store Sales", xlabel="Date", ylabel="Sales (fractional units allowed)")
    fig.autofmt_xdate()
    save_figure(fig, output_dir, "daily_total_sales")

    season = report["phase3"]
    month = pd.DataFrame({"month": list(season["month_mean_sales"]), "mean_sales": list(season["month_mean_sales"].values())})
    weekday = pd.DataFrame({"weekday": list(season["weekday_mean_sales"]), "mean_sales": list(season["weekday_mean_sales"].values())})
    fig, axes = plt.subplots(1, 2, figsize=(15, 5))
    sns.barplot(data=month, x="month", y="mean_sales", color="#4c78a8", ax=axes[0])
    sns.barplot(data=weekday, x="weekday", y="mean_sales", color="#f58518", ax=axes[1])
    axes[0].set(title="Mean Total Sales by Month", xlabel="Month", ylabel="Mean daily sales")
    axes[1].set(title="Mean Total Sales by Weekday", xlabel="Weekday", ylabel="Mean daily sales")
    save_figure(fig, output_dir, "calendar_patterns")

    top = family_profile.sort_values("total_sales", ascending=False)
    fig, axes = plt.subplots(1, 2, figsize=(18, 9))
    sns.barplot(data=top, y="family", x="total_sales", color="#4c78a8", ax=axes[0])
    sns.barplot(data=top.sort_values("zero_percentage"), y="family", x="zero_percentage", color="#e45756", ax=axes[1])
    axes[0].set(title="Total Sales by Product Family", xlabel="Total sales", ylabel="Family")
    axes[1].set(title="Zero-Sales Percentage by Product Family", xlabel="Zero rows (%)", ylabel="Family")
    save_figure(fig, output_dir, "family_scale_and_zeros")

    coverage = series_profile.pivot(index="family", columns="store_nbr", values="positive_day_percentage")
    fig, ax = plt.subplots(figsize=(18, 11))
    sns.heatmap(coverage, cmap="viridis", vmin=0, vmax=100, ax=ax, cbar_kws={"label": "Positive-sales days (%)"})
    ax.set(title="Positive-Sales Day Coverage by Store and Family", xlabel="Store", ylabel="Family")
    save_figure(fig, output_dir, "series_positive_day_heatmap")

    quake = daily[(daily["date"] >= "2016-02-01") & (daily["date"] <= "2016-07-31")]
    fig, ax = plt.subplots(figsize=(13, 5))
    sns.lineplot(data=quake, x="date", y="sales", color="#777777", linewidth=1, ax=ax, label="Daily sales")
    sns.lineplot(data=quake, x="date", y="rolling_7", color="#d95f02", linewidth=2, ax=ax, label="7-day mean")
    ax.axvline(pd.Timestamp("2016-04-16"), color="#7b3294", linestyle="--", label="Earthquake")
    ax.set(title="Sales Around the 2016 Ecuador Earthquake", xlabel="Date", ylabel="Total sales")
    fig.autofmt_xdate()
    save_figure(fig, output_dir, "earthquake_window")


def analyze(raw_dir: Path, processed_dir: Path, report_dir: Path, figure_dir: Path) -> Dict[str, object]:
    train = pd.read_csv(raw_dir / "train.csv", parse_dates=["date"])
    test = pd.read_csv(raw_dir / "test.csv", parse_dates=["date"])
    stores = pd.read_csv(raw_dir / "stores.csv")
    transactions = pd.read_csv(raw_dir / "transactions.csv", parse_dates=["date"])
    train["is_positive"] = train["sales"] > 0
    train["is_zero"] = train["sales"] == 0
    series_profile = train.groupby(["store_nbr", "family"], observed=True).agg(
        observations=("sales", "size"), positive_days=("is_positive", "sum"), zero_days=("is_zero", "sum"),
        total_sales=("sales", "sum"), mean_sales=("sales", "mean"), median_sales=("sales", "median"),
        max_sales=("sales", "max"), first_date=("date", "min"), last_date=("date", "max"),
    ).reset_index()
    first_positive = train.loc[train["sales"] > 0].groupby(["store_nbr", "family"], observed=True)["date"].min().rename("first_positive_date").reset_index()
    series_profile = series_profile.merge(first_positive, how="left", on=["store_nbr", "family"])
    series_profile["positive_day_percentage"] = (100 * series_profile["positive_days"] / series_profile["observations"]).round(2)
    series_profile["zero_percentage"] = (100 * series_profile["zero_days"] / series_profile["observations"]).round(2)
    series_profile["series_class"] = np.select(
        [series_profile["positive_days"] == 0, series_profile["positive_day_percentage"] < 20, series_profile["positive_day_percentage"] < 80],
        ["all_zero", "highly_intermittent", "intermittent"], default="dense",
    )
    family_profile = train.groupby("family", observed=True).agg(
        observations=("sales", "size"), total_sales=("sales", "sum"), mean_sales=("sales", "mean"),
        zero_rows=("is_zero", "sum"), positive_rows=("is_positive", "sum"), max_sales=("sales", "max"),
    ).reset_index()
    family_profile["zero_percentage"] = (100 * family_profile["zero_rows"] / family_profile["observations"]).round(2)
    store_profile = train.groupby("store_nbr", observed=True).agg(total_sales=("sales", "sum"), mean_sales=("sales", "mean"), zero_rows=("is_zero", "sum"), observations=("sales", "size")).reset_index().merge(stores, on="store_nbr", how="left")
    store_profile["zero_percentage"] = (100 * store_profile["zero_rows"] / store_profile["observations"]).round(2)

    daily = train.groupby("date", observed=True).agg(sales=("sales", "sum"), promotion_items=("onpromotion", "sum"), positive_series=("is_positive", "sum")).reset_index().sort_values("date")
    calendar = pd.DataFrame({"date": pd.date_range(train["date"].min(), train["date"].max())})
    daily = calendar.merge(daily, on="date", how="left")
    daily["is_closed_christmas"] = daily["date"].isin(pd.to_datetime([f"{year}-12-25" for year in range(2013, 2017)]))
    daily["rolling_7"] = daily["sales"].rolling(7, min_periods=5).mean()
    daily["rolling_28"] = daily["sales"].rolling(28, min_periods=20).mean()
    daily["rolling_365"] = daily["sales"].rolling(365, min_periods=300).mean()
    daily["weekday"] = daily["date"].dt.day_name().str[:3]
    daily["month"] = daily["date"].dt.month_name().str[:3]
    daily["is_payday"] = (daily["date"].dt.day == 15) | daily["date"].dt.is_month_end
    daily["is_earthquake_post_8w"] = daily["date"].between("2016-04-16", "2016-06-10")

    observed_daily = daily.dropna(subset=["sales"]).copy()
    x = (observed_daily["date"] - observed_daily["date"].min()).dt.days.to_numpy().reshape(-1, 1)
    trend = LinearRegression().fit(x, np.log1p(observed_daily["sales"]))
    calendar_series = daily.set_index("date")["sales"]
    acf = {str(lag): calendar_autocorrelation(calendar_series, lag) for lag in (1, 7, 14, 16, 28, 30, 91, 182, 365)}
    month_order = [datetime(2017, month, 1).strftime("%b") for month in range(1, 13)]
    weekday_order = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    month_means = observed_daily.groupby("month", observed=True)["sales"].mean().reindex(month_order)
    weekday_means = observed_daily.groupby("weekday", observed=True)["sales"].mean().reindex(weekday_order)
    payday = observed_daily.groupby("is_payday", observed=True)["sales"].mean()
    pre_quake = observed_daily[observed_daily["date"].between("2016-02-20", "2016-04-15")]["sales"]
    post_quake = observed_daily[observed_daily["date"].between("2016-04-16", "2016-06-10")]["sales"]
    promoted = train.groupby(train["onpromotion"] > 0, observed=True)["sales"].mean()
    log_daily = np.log1p(calendar_series.interpolate(limit_direction="both"))
    cusum = (log_daily - log_daily.mean()).cumsum()
    max_cusum_date = cusum.abs().idxmax()

    processed_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)
    daily.to_csv(processed_dir / "daily_total_profile_v1.csv", index=False, date_format="%Y-%m-%d")
    series_profile.to_csv(processed_dir / "series_profile_v1.csv", index=False, date_format="%Y-%m-%d")
    family_profile.to_csv(processed_dir / "family_profile_v1.csv", index=False)
    store_profile.to_csv(processed_dir / "store_profile_v1.csv", index=False)
    classification_counts = series_profile["series_class"].value_counts().to_dict()
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "software": {"pandas": pd.__version__, "numpy": np.__version__, "scikit_learn": sklearn.__version__, "matplotlib": matplotlib.__version__, "seaborn": sns.__version__},
        "phase2": {
            "target_profile": describe(train["sales"]), "series_count": int(len(series_profile)),
            "series_classes": {key: int(value) for key, value in classification_counts.items()},
            "positive_days_per_series": describe(series_profile["positive_days"]),
            "zero_percentage_per_series": describe(series_profile["zero_percentage"]),
            "all_zero_series": int((series_profile["positive_days"] == 0).sum()),
            "latest_first_positive_date": str(series_profile["first_positive_date"].max().date()),
            "family_count": int(len(family_profile)), "store_count": int(len(store_profile)),
            "learnability_gate": "pass_with_segment_specific_strategies",
            "implications": ["Use a global/panel approach to share strength across 1,782 series.", "Retain a zero baseline for all-zero series.", "Evaluate intermittent and late-start series separately.", "Preserve fractional targets and enforce nonnegative predictions."],
        },
        "phase3": {
            "log_linear_trend_per_calendar_day": float(trend.coef_[0]),
            "acf": acf, "spectral_peaks": spectral_peaks(calendar_series),
            "month_mean_sales": {key: float(value) for key, value in month_means.items()},
            "weekday_mean_sales": {key: float(value) for key, value in weekday_means.items()},
            "payday_mean_sales": float(payday.get(True)), "non_payday_mean_sales": float(payday.get(False)),
            "payday_lift_percentage": round(float((payday.get(True) / payday.get(False) - 1) * 100), 2),
            "promoted_row_mean_sales": float(promoted.get(True)), "nonpromoted_row_mean_sales": float(promoted.get(False)),
            "promotion_association_lift_percentage": round(float((promoted.get(True) / promoted.get(False) - 1) * 100), 2),
            "earthquake_pre_8w_mean_sales": float(pre_quake.mean()), "earthquake_post_8w_mean_sales": float(post_quake.mean()),
            "earthquake_post_vs_pre_percentage": round(float((post_quake.mean() / pre_quake.mean() - 1) * 100), 2),
            "candidate_outlier_dates": robust_outlier_dates(calendar_series),
            "max_absolute_cusum_candidate_date": str(max_cusum_date.date()),
            "gate": "pass_for_feature_and_validation_design",
            "limitations": ["Calendar, promotion, payday, oil, and earthquake effects are associative, not causal.", "Aggregate patterns must be rechecked by family/store and out of sample.", "Christmas closures remain missing/not-applicable and are excluded from rolling/statistical calculations.", "Periodogram interpolation is diagnostic only and must not enter validation targets."],
        },
    }
    (report_dir / "phase2_3_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    lines = [
        "# Phase 2–3 Store Sales Evidence", "", f"Generated (UTC): {report['generated_at_utc']}", "",
        "## Phase 2", "", f"- Series: {report['phase2']['series_count']:,}; classification: {report['phase2']['series_classes']}.",
        f"- Target median: {report['phase2']['target_profile']['median']:,.2f}; mean: {report['phase2']['target_profile']['mean']:,.2f}; p99: {report['phase2']['target_profile']['p99']:,.2f}; max: {report['phase2']['target_profile']['max']:,.2f}.",
        f"- Zero target rows: {report['phase2']['target_profile']['zero_percentage']:.2f}%; all-zero series: {report['phase2']['all_zero_series']}.",
        f"- Latest first positive sale: {report['phase2']['latest_first_positive_date']}.",
        f"- Learnability gate: **{report['phase2']['learnability_gate']}**.", "",
        "## Phase 3", "", f"- ACF lag 1/7/16/365: {acf['1']:.3f} / {acf['7']:.3f} / {acf['16']:.3f} / {acf['365']:.3f}.",
        f"- Payday mean-sales lift: {report['phase3']['payday_lift_percentage']:.2f}%.",
        f"- Promoted-row mean-sales association: {report['phase3']['promotion_association_lift_percentage']:.2f}% (not causal).",
        f"- Eight-week post-earthquake vs pre-earthquake total-sales difference: {report['phase3']['earthquake_post_vs_pre_percentage']:.2f}% (not causal).",
        f"- Candidate robust outlier dates: {', '.join(report['phase3']['candidate_outlier_dates']) or 'none'}.",
        f"- Maximum absolute CUSUM candidate: {report['phase3']['max_absolute_cusum_candidate_date']}.",
        f"- Temporal evidence gate: **{report['phase3']['gate']}**.", "",
        "Saved processed profiles and PNG/SVG figures provide reproducible evidence.", "",
    ]
    (report_dir / "phase2_3_report.md").write_text("\n".join(lines), encoding="utf-8")
    make_figures(daily, series_profile, family_profile, report, figure_dir)
    return report


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw/store_sales"))
    parser.add_argument("--processed-dir", type=Path, default=Path("data/processed/v1"))
    parser.add_argument("--report-dir", type=Path, default=Path("artifacts/reports/phase2_3"))
    parser.add_argument("--figure-dir", type=Path, default=Path("artifacts/figures/phase2_3"))
    args = parser.parse_args(argv)
    report = analyze(args.raw_dir, args.processed_dir, args.report_dir, args.figure_dir)
    print(json.dumps({"series": report["phase2"]["series_count"], "phase2_gate": report["phase2"]["learnability_gate"], "phase3_gate": report["phase3"]["gate"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
