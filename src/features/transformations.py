"""Reversible target transformations for fold-scoped forecasting pipelines."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np


@dataclass(frozen=True)
class TransformMetadata:
    name: str
    seasonal_lag: int
    anchors: tuple[float, ...]
    enforce_nonnegative: bool = True

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def transform(values: np.ndarray, name: str) -> tuple[np.ndarray, TransformMetadata]:
    """Transform a one-dimensional training target and retain inversion anchors."""
    target = np.asarray(values, dtype=float)
    if target.ndim != 1 or target.size == 0 or not np.isfinite(target).all():
        raise ValueError("values must be a nonempty finite one-dimensional array")
    if (target < 0).any():
        raise ValueError("sales transformations require nonnegative values")
    if name == "identity":
        return target.copy(), TransformMetadata(name, 0, ())
    if name == "log1p":
        return np.log1p(target), TransformMetadata(name, 0, ())
    if name == "first_difference":
        if target.size < 2:
            raise ValueError("first differencing requires two observations")
        return np.diff(target), TransformMetadata(name, 1, (float(target[-1]),))
    if name == "seasonal_difference_7":
        if target.size <= 7:
            raise ValueError("lag-7 differencing requires at least eight observations")
        return target[7:] - target[:-7], TransformMetadata(name, 7, tuple(target[-7:]))
    raise ValueError(f"unsupported transformation: {name}")


def inverse_forecast(values: np.ndarray, metadata: TransformMetadata) -> np.ndarray:
    """Invert a forecast path to original sales units without changing its anchors."""
    forecast = np.asarray(values, dtype=float)
    if forecast.ndim != 1 or not np.isfinite(forecast).all():
        raise ValueError("forecast must be a finite one-dimensional array")
    if metadata.name == "identity":
        restored = forecast.copy()
    elif metadata.name == "log1p":
        restored = np.expm1(forecast)
    elif metadata.name == "first_difference":
        restored = metadata.anchors[0] + np.cumsum(forecast)
    elif metadata.name == "seasonal_difference_7":
        history = list(metadata.anchors)
        restored_values = []
        for difference in forecast:
            restored = history[-7] + difference
            history.append(restored)
            restored_values.append(restored)
        restored = np.asarray(restored_values)
    else:
        raise ValueError(f"unsupported transformation metadata: {metadata.name}")
    return np.maximum(restored, 0.0) if metadata.enforce_nonnegative else restored

