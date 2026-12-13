"""H6 (#22) — turn a fitted GPR and one day of observations into an app grid.

Run the project example with python uncertainty.py --region Brazil --step 0.
"""
from datetime import datetime, timedelta, timezone
from numbers import Integral

import numpy as np
import xarray as xr

from placement import haversine_km

STEPS = 288
START = datetime(2024, 5, 11, tzinfo=timezone.utc)


def _time(step):
    if isinstance(step, bool) or not isinstance(step, Integral) or not 0 <= step < STEPS:
        raise ValueError("step must be a five-minute UTC index from 0 to 287")
    return START + timedelta(minutes=5 * int(step))


def _norm01(values):
    """A spatially constant layer adds no relative contrast."""
    lo, hi = values.min(), values.max()
    if hi == lo:
        return np.zeros_like(values, dtype=float)
    return (values - lo) / (hi - lo)


def _distance(lat, lon, sites):
    """Nearest real receiver in the box expanded by 10 degrees on each side."""
    keep = (sites.lat.between(lat.min() - 10, lat.max() + 10)
            & sites.lon.between(lon.min() - 10, lon.max() + 10))
    rx = sites.loc[keep, ["lat", "lon"]].to_numpy(dtype=float)
    if len(rx) == 0:
        raise ValueError("No receivers in the box or its 10-degree margin")
    return haversine_km(lat[..., None], lon[..., None], rx[:, 0], rx[:, 1]).min(axis=-1)


def build_snapshot(model, lat, lon, cube, sites, *, step) -> xr.Dataset:
    """Build the 11 May 2024 grid from a GPR fitted at the requested UTC step.

    lat and lon are 1-D degree axes. cube is raw VTEC (lat, lon, 288), NaN
    for missing cells, starting at midnight UTC. sites is the receiver table
    with lat/lon in degrees. Use ds["mean"] and ds["std"] for the two fields.
    """
    when = _time(step)
    lat, lon = np.asarray(lat, dtype=float), np.asarray(lon, dtype=float)
    for axis in (lat, lon):
        if axis.ndim != 1 or not axis.size or not np.isfinite(axis).all():
            raise ValueError("lat and lon must be nonempty finite 1-D axes")
    cube = np.asarray(cube)
    if cube.shape != (lat.size, lon.size, STEPS):
        raise ValueError("Expected a VTEC cube with shape (lat, lon, 288)")

    y, x = np.meshgrid(lat, lon, indexing="ij")
    km = _distance(y, x, sites)
    mean, std = model.predict(y, x)
    if mean.shape != y.shape or std.shape != y.shape:
        raise ValueError("GPR predictions must match the grid")
    if not (np.isfinite(mean).all() and np.isfinite(std).all() and (std >= 0).all()):
        raise ValueError("Expected finite GPR predictions and nonnegative std")
    reducible = model.reducible_std(std)
    if not np.isfinite(reducible).all():
        raise ValueError("Invalid reducible uncertainty")

    measured = np.isfinite(cube)
    missing = 1 - measured.mean(axis=2)
    blindspot = (_norm01(reducible) + _norm01(km) + missing) / 3
    dims = ("lat", "lon")
    return xr.Dataset(
        data_vars={
            "mean": (dims, mean, {"units": "TECU", "long_name": "Predicted VTEC"}),
            "std": (dims, std, {"units": "TECU", "long_name": "Full predictive standard deviation"}),
            "blindspot": (dims, blindspot, {"units": "1", "long_name": "Relative blind-spot score"}),
            "coverage": (dims, measured[:, :, step].astype("int8"),
                         {"units": "1", "long_name": "Raw VTEC present now (1 yes, 0 no)"}),
        },
        coords={"lat": ("lat", lat, {"units": "degrees_north"}),
                "lon": ("lon", lon, {"units": "degrees_east"})},
        attrs={"timestamp_utc": when.isoformat(), "noise_sd_tecu": float(model.noise_sd),
               "score_weights": "1/3 each: reducible std, receiver distance, daily missing fraction"},
    )


def load_inputs(region, step):
    """Read the real project files for the example using the #24 QA rule."""
    import h5py
    import pandas as pd
    from scripts import uncertainty_check as ref

    _time(step)
    (south, north), (west, east) = ref.mapviz.BOXES[region]
    pad = ref.PAD_DEG
    with h5py.File(ref.SITE_FILE, "r") as f:
        table = f["Data/Table Layout"][:]
        sites = pd.DataFrame({"lat": table["gdlatr"], "lon": table["gdlonr"]})
    with h5py.File(ref.TEC_FILE, "r") as f:
        g = f["Data/Array Layout"]
        expected = START.timestamp() + 300 * np.arange(STEPS)
        if not np.array_equal(g["timestamps"][:], expected):
            raise ValueError("Expected all 288 five-minute samples on 11 May 2024 UTC")
        lat, lon = g["gdlat"][:], g["glon"][:]
        rows = np.flatnonzero((lat >= south - pad) & (lat <= north + pad))
        cols = np.flatnonzero((lon >= west - pad) & (lon <= east + pad))
        if not (np.array_equal(lat[rows], np.arange(south - pad, north + pad + 1))
                and np.array_equal(lon[cols], np.arange(west - pad, east + pad + 1))):
            raise ValueError("Madrigal coordinates do not match the padded 1-degree grid")
        r, c = slice(rows[0], rows[-1]+1), slice(cols[0], cols[-1]+1)
        raw = g["2D Parameters/tec"][r, c, :]
        error = g["2D Parameters/dtec"][r, c, step]

    clean, _ = ref.qa_snapshot(raw[:, :, step], error)
    y, x = np.meshgrid(lat[rows], lon[cols], indexing="ij")
    good = np.isfinite(clean)
    obs = pd.DataFrame({"lat": y[good], "lon": x[good], "value": clean[good]})
    # The training margin must not change the limits used to normalize the score.
    inner = slice(pad, -pad)
    return lat[rows][inner], lon[cols][inner], raw[inner, inner, :], sites, obs


def run_snapshot(region, step) -> xr.Dataset:
    """Fit the H4 model on the padded region and return one app-ready snapshot."""
    from model import GPR

    lat, lon, cube, sites, obs = load_inputs(region, step)
    model = GPR(lat0=lat.mean()).fit(obs)
    ds = build_snapshot(model, lat, lon, cube, sites, step=step)
    ds.attrs["region"] = region
    return ds


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--region", choices=["Brazil", "India"], default="Brazil")
    parser.add_argument("--step", type=int, default=0, help="Five-minute UTC index (0–287)")
    args = parser.parse_args()
    grid = run_snapshot(args.region, args.step)
    print(grid)
    print("Observed cells:", int(grid["coverage"].sum()), "of", grid["coverage"].size)
