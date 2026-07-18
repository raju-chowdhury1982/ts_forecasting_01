"""Leakage-safe baseline and intermittent forecasts for a fixed origin."""

from __future__ import annotations

import numpy as np
import pandas as pd


KEYS = ["store_nbr", "family"]


def _validate(history: pd.DataFrame, future: pd.DataFrame, origin: pd.Timestamp) -> None:
    if history["date"].max() > origin:
        raise ValueError("history crosses forecast origin")
    if future["date"].min() <= origin:
        raise ValueError("future dates must follow forecast origin")
    if future.duplicated(KEYS + ["date"]).any():
        raise ValueError("future keys must be unique")


def zero_forecast(history: pd.DataFrame, future: pd.DataFrame, origin: pd.Timestamp) -> pd.Series:
    _validate(history, future, pd.Timestamp(origin))
    return pd.Series(0.0, index=future.index, name="prediction")


def seasonal_naive_7(history: pd.DataFrame, future: pd.DataFrame, origin: pd.Timestamp) -> pd.Series:
    """Recursively use lag-7, so horizons 8+ consume prior forecasts, never actuals."""
    origin = pd.Timestamp(origin)
    _validate(history, future, origin)
    values = {(row.store_nbr, row.family, row.date): float(row.sales) for row in history.itertuples()}
    predictions: dict[int, float] = {}
    for row in future.sort_values("date").itertuples():
        key = (row.store_nbr, row.family, row.date - pd.Timedelta(days=7))
        prediction = max(values.get(key, 0.0), 0.0)
        values[(row.store_nbr, row.family, row.date)] = prediction
        predictions[row.Index] = prediction
    return pd.Series(predictions, name="prediction").reindex(future.index)


def seasonal_weekday_median(history: pd.DataFrame, future: pd.DataFrame, origin: pd.Timestamp, weeks: int = 4) -> pd.Series:
    """Median of the most recent origin-available same-weekday observations."""
    origin = pd.Timestamp(origin)
    _validate(history, future, origin)
    values = history.set_index(KEYS + ["date"])["sales"]
    output = []
    for row in future.itertuples():
        candidates = []
        lag = 7
        while len(candidates) < weeks and lag <= 7 * (weeks + 3):
            source_date = row.date - pd.Timedelta(days=lag)
            if source_date <= origin:
                value = values.get((row.store_nbr, row.family, source_date), np.nan)
                if pd.notna(value):
                    candidates.append(float(value))
            lag += 7
        output.append(max(float(np.median(candidates)), 0.0) if candidates else 0.0)
    return pd.Series(output, index=future.index, name="prediction")


def tsb_forecast(history: pd.DataFrame, future: pd.DataFrame, origin: pd.Timestamp, alpha: float = 0.2, beta: float = 0.2) -> pd.Series:
    """TSB expected demand using fold-local occurrence and positive-size smoothing."""
    origin = pd.Timestamp(origin)
    _validate(history, future, origin)
    if not (0 < alpha <= 1 and 0 < beta <= 1):
        raise ValueError("alpha and beta must be in (0, 1]")
    expected: dict[tuple[object, object], float] = {}
    for key, group in history.sort_values("date").groupby(KEYS, observed=True):
        demand = group["sales"].to_numpy(dtype=float)
        occurrence = (demand > 0).astype(float)
        positive = demand[demand > 0]
        probability = float(occurrence[0])
        size = float(positive[0]) if len(positive) else 0.0
        for value, occurred in zip(demand[1:], occurrence[1:]):
            probability = probability + beta * (occurred - probability)
            if occurred:
                size = size + alpha * (value - size)
        expected[key] = max(probability * size, 0.0)
    return pd.Series([expected.get((row.store_nbr, row.family), 0.0) for row in future.itertuples()], index=future.index, name="prediction")
