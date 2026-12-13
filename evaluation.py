"""Scores for the holdout benchmark (issue #32).

All functions compare true values with a reconstruction (mean) and, for calibration,
its predictive standard deviation. NaNs in any input are ignored pair-wise, so cells
without data never count.

Calibration: if the model's uncertainty is honest, about 68.3 % of true values lie
within 1 std of the mean and 95.4 % within 2 std (Gaussian errors). Coverage far
below that means the map is over-confident; far above means it is too cautious.
"""
import numpy as np
import pandas as pd

EXPECTED_COVERAGE = {1: 0.683, 2: 0.954}


def _valid(*arrays):
    arrays = [np.asarray(a, dtype=float).ravel() for a in arrays]
    ok = np.ones_like(arrays[0], dtype=bool)
    for a in arrays:
        ok &= np.isfinite(a)
    return [a[ok] for a in arrays]


def mae(truth, pred) -> float:
    """Mean absolute error (TECU)."""
    t, p = _valid(truth, pred)
    return float(np.mean(np.abs(p - t))) if t.size else np.nan


def rmse(truth, pred) -> float:
    """Root mean square error (TECU)."""
    t, p = _valid(truth, pred)
    return float(np.sqrt(np.mean((p - t) ** 2))) if t.size else np.nan


def coverage(truth, mean, std, n_sigma: float = 1.0) -> float:
    """Share of true values inside mean +- n_sigma * std."""
    t, m, s = _valid(truth, mean, std)
    return float(np.mean(np.abs(t - m) <= n_sigma * s)) if t.size else np.nan


def score(truth, mean, std=None) -> dict:
    """All benchmark scores for one reconstruction. `n` = number of scored cells."""
    t, m = _valid(truth, mean)
    out = {"n": int(t.size), "mae": mae(truth, mean), "rmse": rmse(truth, mean)}
    if std is not None:
        out["cov_1sigma"] = coverage(truth, mean, std, 1)
        out["cov_2sigma"] = coverage(truth, mean, std, 2)
    return out


def summarize(rows, by=("policy", "k")) -> pd.DataFrame:
    """Summarise per-run scores ({policy, k, seed, mae, rmse, ...} dicts) into one row per
    group (default: policy, k): mean and std of each score across seeds, plus the number of runs."""
    df = pd.DataFrame(rows)
    by = list(by)
    metrics = [c for c in ("mae", "rmse", "cov_1sigma", "cov_2sigma") if c in df]
    out = df.groupby(by)[metrics].agg(["mean", "std"])
    out[("runs", "")] = df.groupby(by).size()
    return out
