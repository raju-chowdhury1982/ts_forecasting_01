#!/usr/bin/env python3
"""Execute decision-linked Phase 4 statistical diagnostics."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Sequence

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy
import statsmodels
import statsmodels.api as sm
from scipy.stats import f as f_distribution
from statsmodels.stats.diagnostic import breaks_cusumolsresid
from statsmodels.tsa.stattools import adfuller, kpss


ALPHA = 0.05
EARTHQUAKE_DATE = pd.Timestamp("2016-04-16")
CANDIDATE_BREAK = pd.Timestamp("2015-05-29")


def load_daily(raw_dir: Path) -> pd.Series:
    """Aggregate immutable training rows to observed daily total sales."""
    train = pd.read_csv(raw_dir / "train.csv", usecols=["date", "sales"], parse_dates=["date"])
    daily = train.groupby("date", observed=True)["sales"].sum().sort_index().astype(float)
    daily.index = pd.DatetimeIndex(daily.index, name="date")
    return daily


def stationarity_tests(values: pd.Series, label: str) -> dict[str, object]:
    """Run complementary ADF/KPSS tests on a complete transformed sample."""
    sample = pd.Series(values).replace([np.inf, -np.inf], np.nan).dropna().astype(float)
    if len(sample) < 30 or sample.nunique() < 3:
        raise ValueError(f"{label} needs at least 30 nonconstant observations")
    adf = adfuller(sample, regression="ct", autolag="AIC")
    with np.errstate(all="ignore"):
        kpss_result = kpss(sample, regression="ct", nlags="auto")
    adf_reject = bool(adf[1] < ALPHA)
    kpss_reject = bool(kpss_result[1] < ALPHA)
    if adf_reject and not kpss_reject:
        conclusion = "consistent_with_trend_stationarity"
    elif not adf_reject and kpss_reject:
        conclusion = "consistent_with_unit_root_or_unmodeled_structure"
    else:
        conclusion = "conflicting_or_inconclusive"
    return {
        "label": label, "n": int(len(sample)),
        "adf": {"null": "unit root", "alternative": "trend stationary", "regression": "constant_and_trend", "autolag": "AIC", "used_lag": int(adf[2]), "statistic": float(adf[0]), "p_value": float(adf[1]), "reject_at_0_05": adf_reject},
        "kpss": {"null": "trend stationary", "alternative": "unit root", "regression": "constant_and_trend", "bandwidth": "auto", "used_lags": int(kpss_result[2]), "statistic": float(kpss_result[0]), "p_value": float(kpss_result[1]), "reject_at_0_05": kpss_reject},
        "joint_conclusion": conclusion,
    }


def design_matrix(index: pd.DatetimeIndex, include_weekday: bool = True) -> pd.DataFrame:
    elapsed = (index - index.min()).days.to_numpy(dtype=float)
    frame = pd.DataFrame({"trend": elapsed / 365.25}, index=index)
    if include_weekday:
        weekday = pd.get_dummies(index.dayofweek, prefix="weekday", drop_first=True, dtype=float)
        weekday.index = index
        frame = pd.concat([frame, weekday], axis=1)
    return sm.add_constant(frame, has_constant="add")


def weekly_seasonality_test(log_sales: pd.Series) -> dict[str, object]:
    """Test whether weekday indicators add explanatory power beyond trend."""
    restricted = sm.OLS(log_sales.to_numpy(), design_matrix(log_sales.index, False)).fit()
    unrestricted = sm.OLS(log_sales.to_numpy(), design_matrix(log_sales.index, True)).fit()
    q = unrestricted.df_model - restricted.df_model
    f_stat = ((restricted.ssr - unrestricted.ssr) / q) / (unrestricted.ssr / unrestricted.df_resid)
    p_value = f_distribution.sf(f_stat, q, unrestricted.df_resid)
    partial_r2 = (restricted.ssr - unrestricted.ssr) / restricted.ssr
    return {
        "null": "weekday indicators jointly add no signal beyond a linear trend",
        "alternative": "at least one weekday indicator adds signal",
        "n": int(len(log_sales)), "f_statistic": float(f_stat), "df_num": int(q),
        "df_den": int(unrestricted.df_resid), "p_value": float(p_value),
        "partial_r_squared": float(partial_r2), "reject_at_0_05": bool(p_value < ALPHA),
    }


def intervention_test(log_sales: pd.Series, event_date: pd.Timestamp, window_days: int) -> dict[str, object]:
    """Estimate a level intervention in a symmetric local window with HAC errors."""
    sample = log_sales.loc[event_date - pd.Timedelta(days=window_days): event_date + pd.Timedelta(days=window_days - 1)]
    x = design_matrix(sample.index, True)
    x["post_event"] = (sample.index >= event_date).astype(float)
    fitted = sm.OLS(sample.to_numpy(), x).fit(cov_type="HAC", cov_kwds={"maxlags": 7})
    coefficient = float(fitted.params["post_event"])
    return {
        "window_days_each_side": window_days, "start": str(sample.index.min().date()),
        "end": str(sample.index.max().date()), "n": int(len(sample)),
        "coefficient_log_points": coefficient,
        "estimated_level_change_percentage": float(np.expm1(coefficient) * 100),
        "hac_standard_error": float(fitted.bse["post_event"]),
        "p_value": float(fitted.pvalues["post_event"]),
        "reject_no_level_change_at_0_05": bool(fitted.pvalues["post_event"] < ALPHA),
    }


def cusum_test(log_sales: pd.Series) -> dict[str, object]:
    fitted = sm.OLS(log_sales.to_numpy(), design_matrix(log_sales.index, True)).fit()
    statistic, p_value, critical_values = breaks_cusumolsresid(fitted.resid, ddof=int(fitted.df_model + 1))
    return {
        "null": "parameters are stable over the sample", "alternative": "one or more parameters change",
        "model": "log_sales_on_linear_trend_and_weekday", "statistic": float(statistic),
        "p_value": float(p_value), "critical_values": {str(level): float(value) for level, value in critical_values},
        "reject_at_0_05": bool(p_value < ALPHA),
        "note": "Omnibus diagnostic; the Phase 3 CUSUM maximum is exploratory and is not treated as a prespecified break.",
    }


def save_figure(results: dict[str, object], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    windows = results["structural_change"]["earthquake_sensitivity"]
    x = [item["window_days_each_side"] for item in windows]
    y = [item["estimated_level_change_percentage"] for item in windows]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(x, y, marker="o", color="#7b3294")
    ax.axhline(0, color="#555555", linewidth=1)
    ax.set(title="Earthquake Intervention Sensitivity", xlabel="Days on each side", ylabel="Estimated level change (%)")
    ax.grid(alpha=0.25)
    for suffix in ("png", "svg"):
        fig.savefig(output_dir / f"earthquake_intervention_sensitivity.{suffix}", dpi=180, bbox_inches="tight")
    plt.close(fig)


def analyze(raw_dir: Path, report_dir: Path, figure_dir: Path) -> dict[str, object]:
    daily = load_daily(raw_dir)
    log_sales = np.log1p(daily)
    transformations = {
        "log1p_level": stationarity_tests(log_sales, "log1p aggregate daily sales"),
        "first_difference": stationarity_tests(log_sales.diff(), "first difference of log1p aggregate daily sales"),
        "seasonal_difference_7": stationarity_tests(log_sales.diff(7), "lag-7 difference of log1p aggregate daily sales"),
    }
    full_weekly = weekly_seasonality_test(log_sales)
    recent_weekly = weekly_seasonality_test(log_sales.iloc[-730:])
    earthquake = [intervention_test(log_sales, EARTHQUAKE_DATE, days) for days in (56, 84, 112)]
    primary_quake = earthquake[0]
    stable_quake = all(item["estimated_level_change_percentage"] > 0 and item["reject_no_level_change_at_0_05"] for item in earthquake)
    results = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "software": {"pandas": pd.__version__, "numpy": np.__version__, "scipy": scipy.__version__, "statsmodels": statsmodels.__version__, "matplotlib": matplotlib.__version__},
        "sample": {"grain": "aggregate observed daily total sales", "start": str(daily.index.min().date()), "end": str(daily.index.max().date()), "n": int(len(daily)), "excluded_missing_christmas_dates": 4, "final_competition_test_used": False},
        "alpha": ALPHA,
        "stationarity": {
            "decision_if_level_nonstationary": "Compare fold-fitted differencing/detrending and structural models; do not require stationary raw targets for every candidate.",
            "tests": transformations,
        },
        "weekly_seasonality": {
            "decision_if_stable": "Require lag-7 seasonal naive baseline and carry weekday/weekly structure into candidate models.",
            "full_history": full_weekly, "recent_730_observations_sensitivity": recent_weekly,
            "stable": bool(full_weekly["reject_at_0_05"] and recent_weekly["reject_at_0_05"] and min(full_weekly["partial_r_squared"], recent_weekly["partial_r_squared"]) >= 0.01),
        },
        "structural_change": {
            "earthquake_null": "no local level shift at 2016-04-16 after trend and weekday adjustment",
            "earthquake_alternative": "a local level shift exists",
            "earthquake_primary": primary_quake, "earthquake_sensitivity": earthquake,
            "earthquake_stable_positive_shift": stable_quake,
            "omnibus_cusum": cusum_test(log_sales),
            "exploratory_candidate_break_date": str(CANDIDATE_BREAK.date()),
            "decision_if_change_evidence": "Retain earthquake/regime indicators and include pre/post-regime validation coverage; prove predictive value by chronological ablation.",
        },
        "deferred_tests": [
            "Residual autocorrelation and heteroscedasticity tests require fitted baseline/model residuals and are deferred to model diagnostics.",
            "Residual normality is not required for RMSLE point forecasting and is not tested here.",
            "Cointegration and Granger tests have no Phase 4 decision-linked multivariate system and are not run.",
            "Mass per-series tests are avoided to prevent low-value multiple-testing and cross-series dependence problems.",
        ],
    }
    level = transformations["log1p_level"]
    transformed_stationary = any(item["joint_conclusion"] == "consistent_with_trend_stationarity" for key, item in transformations.items() if key != "log1p_level")
    results["gate"] = {
        "status": "pass_for_transformation_baseline_and_validation_design",
        "decisions": {
            "compare_transformed_or_structural_candidates": bool(level["joint_conclusion"] != "consistent_with_trend_stationarity" or transformed_stationary),
            "require_weekly_seasonal_baseline": results["weekly_seasonality"]["stable"],
            "retain_earthquake_regime_candidate": stable_quake,
            "use_regime_stratified_backtests": bool(results["structural_change"]["omnibus_cusum"]["reject_at_0_05"]),
        },
    }
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / "phase4_report.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    lines = [
        "# Phase 4 Assumption and Hypothesis Evidence", "", f"Generated (UTC): {results['generated_at_utc']}", "",
        "## Scope", "", f"Observed aggregate daily sales from {results['sample']['start']} through {results['sample']['end']} (n={results['sample']['n']:,}); the competition test window was untouched.", "",
        "## Stationarity", "",
    ]
    for key, item in transformations.items():
        lines.append(f"- {key}: ADF p={item['adf']['p_value']:.4g}; KPSS p={item['kpss']['p_value']:.4g}; joint conclusion: **{item['joint_conclusion']}**.")
    lines += ["", "## Weekly dependence", "", f"- Full history: F={full_weekly['f_statistic']:.2f}, p={full_weekly['p_value']:.4g}, partial R²={full_weekly['partial_r_squared']:.3f}.", f"- Recent sensitivity: F={recent_weekly['f_statistic']:.2f}, p={recent_weekly['p_value']:.4g}, partial R²={recent_weekly['partial_r_squared']:.3f}.", f"- Stable weekly decision: **{results['weekly_seasonality']['stable']}**.", "", "## Structural change", ""]
    for item in earthquake:
        lines.append(f"- ±{item['window_days_each_side']} days: estimated earthquake level shift {item['estimated_level_change_percentage']:.2f}%, HAC p={item['p_value']:.4g}.")
    lines += [f"- Omnibus CUSUM: statistic={results['structural_change']['omnibus_cusum']['statistic']:.3f}, p={results['structural_change']['omnibus_cusum']['p_value']:.4g}.", "- The 2015-05-29 CUSUM maximum remains exploratory; it is not promoted to a confirmatory prespecified break.", "", "## Gate", "", f"**{results['gate']['status']}**", "", "See JSON for nulls, alternatives, prerequisites, lag/bandwidth choices, effect sizes, sensitivity results, decisions, and deferred tests.", ""]
    (report_dir / "phase4_report.md").write_text("\n".join(lines), encoding="utf-8")
    save_figure(results, figure_dir)
    return results


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw/store_sales"))
    parser.add_argument("--report-dir", type=Path, default=Path("artifacts/reports/phase4"))
    parser.add_argument("--figure-dir", type=Path, default=Path("artifacts/figures/phase4"))
    args = parser.parse_args(argv)
    report = analyze(args.raw_dir, args.report_dir, args.figure_dir)
    print(json.dumps(report["gate"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
