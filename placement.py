"""Receiver placement policies.

Every policy returns the chosen candidate sites as a DataFrame in the order they
were picked, with a `rank` column (1 = first pick). Candidate and existing sites are
DataFrames with `lat` and `lon` columns in degrees.

Candidates (issue #30): new receivers go on land or on an inhabited island, never in open
ocean. `candidate_cells(region)` returns those 1 deg cells; build them once with
scripts/make_candidate_cells.py (Natural Earth 1:110m land + a hand-made island list).

Baselines (issue #31):
  - none:                  no added stations (the current network)
  - random_sites:          k candidates drawn uniformly at random (seeded)
  - farthest_point_sites:  repeatedly pick the candidate farthest from every existing
                           and already-chosen site (fills the biggest gap first)

The model-based greedy variance-reduction policy (issue #28) is added here too, so all
policies share the same output format and the benchmark can loop over POLICIES.
"""
from pathlib import Path

import numpy as np
import pandas as pd

EARTH_RADIUS_KM = 6371.0
CANDIDATE_FILE = Path(__file__).resolve().parent / "data" / "candidate_cells.csv"


def haversine_km(lat1, lon1, lat2, lon2):
    """Great-circle distance in km. Inputs broadcast like numpy arrays."""
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dphi = p2 - p1
    dlmb = np.radians(np.asarray(lon2) - np.asarray(lon1))
    a = np.sin(dphi / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dlmb / 2) ** 2
    return 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))


def candidate_cells(region: str, pool: pd.DataFrame | None = None) -> pd.DataFrame:
    """1 deg cells where a new receiver can go: any land in the cell, or a listed island.

    Returns lat, lon, land_fraction, country, island. With `pool` (any DataFrame with lat/lon,
    e.g. the cells that have reference data in the benchmark), returns the rows of `pool` that
    are candidate cells, keeping the pool's own columns.
    """
    cells = pd.read_csv(CANDIDATE_FILE, keep_default_na=False)
    cells = cells[(cells["region"] == region) & cells["candidate"]].drop(columns=["region", "candidate"])
    if pool is None:
        return cells.reset_index(drop=True)
    keys = set(zip(cells["lat"].round().astype(int), cells["lon"].round().astype(int)))
    keep = [(int(round(a)), int(round(b))) in keys for a, b in zip(pool["lat"], pool["lon"])]
    return pool[keep].reset_index(drop=True)


def _ranked(candidates: pd.DataFrame, order) -> pd.DataFrame:
    out = candidates.iloc[list(order)].copy()
    out["rank"] = np.arange(1, len(out) + 1)
    return out.reset_index(drop=True)


def random_sites(candidates: pd.DataFrame, k: int, seed: int) -> pd.DataFrame:
    """Pick k distinct candidates uniformly at random. Same seed, same picks."""
    k = min(k, len(candidates))
    rng = np.random.default_rng(seed)
    return _ranked(candidates, rng.choice(len(candidates), size=k, replace=False))


def farthest_point_sites(candidates: pd.DataFrame, existing: pd.DataFrame, k: int,
                         seed: int = 0) -> pd.DataFrame:
    """Greedy max-min distance: each pick is the candidate whose nearest existing or
    already-chosen site is farthest away. With no existing sites, the first pick is random
    (seeded); ties are broken by candidate order."""
    k = min(k, len(candidates))
    clat, clon = candidates["lat"].to_numpy(float), candidates["lon"].to_numpy(float)
    nearest = np.full(len(candidates), np.inf)
    if existing is not None and len(existing):
        for la, lo in zip(existing["lat"].to_numpy(float), existing["lon"].to_numpy(float)):
            nearest = np.minimum(nearest, haversine_km(clat, clon, la, lo))
    order = []
    for _ in range(k):
        if np.isinf(nearest).all():
            pick = int(np.random.default_rng(seed).integers(len(candidates)))
        else:
            masked = nearest.copy()
            masked[order] = -np.inf
            pick = int(np.argmax(masked))
        order.append(pick)
        nearest = np.minimum(nearest, haversine_km(clat, clon, clat[pick], clon[pick]))
        nearest[pick] = 0.0
    return _ranked(candidates, order)


def select_sites(policy: str, candidates: pd.DataFrame, existing: pd.DataFrame, k: int,
                 seed: int, model=None) -> pd.DataFrame:
    """One entry point for every policy, so the benchmark treats them all the same.
    `model` is only used by model-based policies (greedy variance reduction)."""
    if policy not in POLICIES:
        raise ValueError(f"unknown policy {policy!r}; choose from {sorted(POLICIES)}")
    return POLICIES[policy](candidates=candidates, existing=existing, k=k, seed=seed, model=model)


# name -> function(candidates, existing, k, seed, model) returning ranked sites
POLICIES = {
    "none": lambda candidates, existing, k, seed, model=None: _ranked(candidates, []),
    "random": lambda candidates, existing, k, seed, model=None: random_sites(candidates, k, seed),
    "farthest_point": lambda candidates, existing, k, seed, model=None:
        farthest_point_sites(candidates, existing, k, seed),
}
