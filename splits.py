"""Spatial holdouts and seeded receiver or grid-cell removal for issue #25.

Example for the gridded benchmark on 11 May 2024:

    from placement import candidate_cells
    train, tune, final_test = load_cell_split("Brazil", 0, seed=0, removal=0.5)
    pool = candidate_cells("Brazil", pool=tune[["lat", "lon"]])

Fit on train, choose sites from pool, and score on final_test only after
selection. With receiver-linked data, apply mask_stations to the in-box
training observations instead of masking cells.
"""
from datetime import datetime, timezone
from numbers import Integral

import numpy as np
import pandas as pd

REMOVALS = (0.25, 0.50, 0.75)
SEEDS = range(20)


def make_splits(lat, lon, seed, test_share=0.2, tune_share=0.2, block_deg=4, *, bounds=None):
    """Return observed, tune, test masks with the same shape as paired lat/lon.

    Use bounds=((south,north),(west,east)) on padded grids. Outside rows
    stay in training. Fractions refer to occupied in-box blocks, not rows.
    """
    lat, lon = np.asarray(lat, float), np.asarray(lon, float)
    if lat.shape != lon.shape or not (np.isfinite(lat).all() and np.isfinite(lon).all()):
        raise ValueError("Pass finite, paired latitude and longitude arrays")
    if not np.isfinite(block_deg) or block_deg <= 0:
        raise ValueError("block_deg must be positive")
    if not (0 <= test_share and 0 <= tune_share and test_share + tune_share < 1):
        raise ValueError("Holdout shares must be nonnegative and sum to less than 1")

    inside = np.ones(lat.shape, dtype=bool)
    if bounds is not None:
        (a, b), (c, d) = bounds
        inside = (lat >= a) & (lat <= b) & (lon >= c) & (lon <= d)

    # Sort unique pairs so row order and repeated timestamps cannot change the split.
    blocks = np.floor(np.column_stack((lat[inside], lon[inside])) / block_deg)
    unique, codes = np.unique(blocks, axis=0, return_inverse=True)
    n = len(unique)
    ntest, ntune = [max(1, round(n * share)) if share else 0
                    for share in (test_share, tune_share)]
    if ntest + ntune >= n:
        raise ValueError("Too few spatial blocks for the requested split")

    # Reserve test blocks first. Changing tune_share cannot change the test set.
    rng = np.random.default_rng(seed)
    test_ids = rng.choice(n, size=ntest, replace=False)
    remaining = np.setdiff1d(np.arange(n), test_ids)
    tune_ids = rng.choice(remaining, size=ntune, replace=False)
    test = np.zeros(lat.shape, dtype=bool)
    tune = np.zeros_like(test)
    test[inside] = np.isin(codes.ravel(), test_ids)
    tune[inside] = np.isin(codes.ravel(), tune_ids)
    return ~(test | tune), tune, test


def _remove(obs, keys, removal, seed):
    if not 0 <= removal <= 1:
        raise ValueError("removal must be a fraction from 0 to 1")
    codes, groups = pd.factorize(keys, sort=True)
    # Prefixes of the same permutation give nested 25/50/75% removals.
    order = np.random.default_rng(seed).permutation(len(groups))
    drop = order[:round(removal * len(groups))]
    return obs.loc[~np.isin(codes, drop)].copy()


def mask_stations(obs, removal, seed):
    """Drop whole receivers, including all rows for the same real station ID."""
    if "station_id" not in obs:
        raise ValueError("Receiver IDs required. Use mask_cells for gridded TEC")
    ids = obs["station_id"].astype("string").str.strip().str.lower()
    if ids.isna().any() or ids.eq("").any() or ids.str.startswith("grid_").any():
        raise ValueError("Missing or gridded station ID. Use mask_cells for gridded TEC")
    return _remove(obs, ids, removal, seed)


def mask_cells(obs, removal, seed):
    """Cell-only fallback for Madrigal maps without receiver-level TEC."""
    points = obs[["lat", "lon"]]
    if not np.isfinite(points.to_numpy(float)).all():
        raise ValueError("Cell coordinates must be finite")
    return _remove(obs, pd.MultiIndex.from_frame(points), removal, seed)


def _window(axis, lower, upper):
    """Inclusive coordinate bounds on the Madrigal file's ascending axes."""
    return slice(np.searchsorted(axis, lower), np.searchsorted(axis, upper, side="right"))


def load_cell_split(region, step, seed, removal):
    """Return training, tuning and final-test DataFrames for one real UTC step.

    Applies the project's quality screen separately to each partition so a
    hidden neighbour cannot influence training. Removal affects only in-box
    training cells. The 5-degree margin stays available for training.

    Fit on train only. Pass tune[["lat", "lon"]] to the candidate filter
    for #28. Reserve the third table exclusively for final evaluation.
    """
    import h5py
    from scripts import uncertainty_check as ref

    if isinstance(step, bool) or not isinstance(step, Integral) or not 0 <= step < 288:
        raise ValueError("Expected a five-minute step in [0,287]")
    bounds = ref.mapviz.BOXES[region]
    (a, b), (c, d) = bounds
    pad = ref.PAD_DEG
    with h5py.File(ref.TEC_FILE, "r") as f:
        g = f["Data/Array Layout"]
        start = datetime(2024, 5, 11, tzinfo=timezone.utc).timestamp()
        if g["timestamps"][step] != start + 300 * int(step):
            raise ValueError("Unexpected timestamp in Madrigal file")
        ys, xs = g["gdlat"][:], g["glon"][:]
        # Read only the padded box for this time step in the benchmark loop.
        rows = _window(ys, a - pad, b + pad)
        cols = _window(xs, c - pad, d + pad)
        lat, lon = np.meshgrid(ys[rows], xs[cols], indexing="ij")
        value, error = [g["2D Parameters/" + key][rows, cols, step]
                        for key in ("tec", "dtec")]

    valid = np.isfinite(value) & ~(error > ref.DTEC_LARGE)
    masks = make_splits(lat[valid], lon[valid], seed, bounds=bounds)
    inside = (lat >= a) & (lat <= b) & (lon >= c) & (lon <= d)
    parts = []
    for i, mask in enumerate(masks):
        keep = np.zeros_like(valid)
        keep[valid] = mask
        if i == 0:
            eligible = keep & inside
            cells = pd.DataFrame({"lat": lat[eligible], "lon": lon[eligible]})
            sampled = mask_cells(cells, removal, seed)
            keep[eligible] = cells.index.isin(sampled.index)
        clean, _ = ref.qa_snapshot(np.where(keep, value, np.nan), error)
        good = np.isfinite(clean)
        parts.append(pd.DataFrame({"lat": lat[good], "lon": lon[good], "value": clean[good]}))
    return tuple(parts)
