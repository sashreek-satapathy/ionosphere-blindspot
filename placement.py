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
SHELL_KM = 350.0        # thin-shell height of the Madrigal TEC product
VIEW_ELEV_DEG = 30.0    # assumed elevation cutoff for a new receiver


def view_radius_km(elev_deg: float = VIEW_ELEV_DEG, shell_km: float = SHELL_KM) -> float:
    """Ground distance from a receiver to its farthest pierce point at the shell height.

    A satellite seen at elevation e pierces the shell at Earth-central angle
    psi = 90 deg - e - asin(R cos(e) / (R + h)) from the receiver. 30 deg at 350 km gives 536 km.
    """
    e = np.radians(elev_deg)
    zenith_at_shell = np.arcsin(EARTH_RADIUS_KM * np.cos(e) / (EARTH_RADIUS_KM + shell_km))
    return float(EARTH_RADIUS_KM * (np.pi / 2 - e - zenith_at_shell))


VIEW_KM = view_radius_km()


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


class GridPosterior:
    """Model uncertainty on a 1 deg grid, and how much it drops when receivers are added.

    Built once from a fitted model.GPR. A new receiver measures every grid cell within its view
    (`footprint`, VIEW_KM = 536 km): each such cell gets one more observation with the fitted noise.
    Cells seen by two new receivers count once. GP variance does not depend on the measured values,
    so no refit is needed: the posterior covariance gets a low-rank update. The kernel amplitude is
    held at its fitted value in TECU. Results are reducible std in TECU (the part above the noise
    floor), the same quantity as model.GPR.reducible_std.
    """

    def __init__(self, model, lat, lon):
        from scipy.linalg import solve_triangular

        gp = model.gp
        self.lat, self.lon = np.asarray(lat, dtype=float), np.asarray(lon, dtype=float)
        LAT, LON = np.meshgrid(self.lat, self.lon, indexing="ij")
        self.shape = LAT.shape
        grid_km = model.km_xy(LAT, LON)
        signal = gp.kernel_.k1  # Constant x Matern, without the white noise
        scale = float(np.asarray(gp._y_train_std).item()) ** 2  # normalised units -> TECU^2
        v = solve_triangular(gp.L_, signal(gp.X_train_, grid_km), lower=True)
        self.cov = (signal(grid_km) - v.T @ v) * scale
        self.noise_var = float(gp.kernel_.k2.noise_level) * scale
        self.flat_lat, self.flat_lon = LAT.ravel(), LON.ravel()

    def footprint(self, lat, lon, radius_km: float = VIEW_KM) -> np.ndarray:
        """Flat indices of the grid cells within radius_km of any of the given receivers (no repeats)."""
        lat, lon = np.atleast_1d(np.asarray(lat, dtype=float)), np.atleast_1d(np.asarray(lon, dtype=float))
        if not lat.size:
            return np.array([], dtype=int)
        d = haversine_km(self.flat_lat[:, None], self.flat_lon[:, None], lat[None, :], lon[None, :])
        return np.flatnonzero((d <= radius_km).any(axis=1))

    def after_receivers(self, lat, lon, radius_km: float = VIEW_KM) -> np.ndarray:
        """Reducible std (TECU) on the grid after adding receivers at (lat, lon), each seeing radius_km."""
        return self.reducible_std(self.footprint(lat, lon, radius_km))

    def cell_index(self, lat, lon) -> np.ndarray:
        """Flat grid index of each (lat, lon) cell centre. Raises if a point is off the grid."""
        i = np.rint(np.asarray(lat, dtype=float) - self.lat[0]).astype(int)
        j = np.rint(np.asarray(lon, dtype=float) - self.lon[0]).astype(int)
        if ((i < 0) | (i >= self.shape[0]) | (j < 0) | (j >= self.shape[1])).any():
            raise ValueError("site outside the grid")
        return i * self.shape[1] + j

    def reducible_std(self, idx=()) -> np.ndarray:
        """Reducible std (TECU) on the grid after adding receivers at flat indices `idx`."""
        idx = np.asarray(idx, dtype=int).ravel()
        var = np.diag(self.cov).copy()
        if idx.size:
            cross = self.cov[:, idx]
            gain = np.linalg.solve(self.cov[np.ix_(idx, idx)] + self.noise_var * np.eye(idx.size), cross.T)
            var -= np.einsum("gs,sg->g", cross, gain)
        return np.sqrt(np.clip(var, 0.0, None)).reshape(self.shape)


def greedy_variance_sites(candidates: pd.DataFrame, existing: pd.DataFrame, k: int,
                          seed: int = 0, model=None) -> pd.DataFrame:
    """Rank up to k receivers by total variance removed across the box (#28).

    Pass a GridPosterior as model. benchmark.py builds it from the training cells left after
    receiver loss and passes the candidate cells that are not final-test cells. Existing
    observations are already in the posterior. No measured values or randomness are needed
    to score a new footprint. Each step scores the 60 candidates with the most remaining
    variance in their uncovered footprint exactly, and takes the best.
    """
    if not isinstance(k, (int, np.integer)) or k < 0:
        raise ValueError("k must be a nonnegative integer")
    if not k or candidates.empty:
        return _ranked(candidates, [])
    post = model
    if not hasattr(post, "footprint") or not hasattr(post, "cov") or not hasattr(post, "noise_var"):
        raise ValueError("greedy_variance requires model=GridPosterior(gpr, lat, lon)")

    # The app reuses this posterior for every policy and budget.
    P, noise = post.cov.copy(), post.noise_var
    candidates = candidates.drop_duplicates(["lat", "lon"])
    foot = [post.footprint(a, b) for a, b in zip(candidates["lat"], candidates["lon"])]
    covered = np.zeros(P.shape[0], dtype=bool)
    order = []
    for _ in range(min(k, len(foot))):
        # Shortlist by remaining local variance, then score the whole grid.
        var = np.diag(P)
        new = [F[~covered[F]] for F in foot]
        short = np.argsort([-var[F].sum() for F in new])[:60]
        best, best_gain = None, -1.0
        for c in short:
            F = new[c]
            if not F.size:
                continue
            cross = P[:, F]
            solved = np.linalg.solve(P[np.ix_(F, F)] + noise * np.eye(F.size), cross.T)
            gain = np.einsum("gs,sg->", cross, solved)
            if gain > best_gain:
                best, best_gain = c, gain
                best_cross, best_solved = cross, solved
        if best is None:
            break
        # Condition once on the union of newly seen cells. A picked site's
        # entire footprint is now covered, so it cannot be selected again.
        P -= best_cross @ best_solved
        covered[new[best]] = True
        order.append(best)
    return _ranked(candidates, order)


def select_sites(policy: str, candidates: pd.DataFrame, existing: pd.DataFrame, k: int,
                 seed: int, model=None) -> pd.DataFrame:
    """One entry point for every policy, so the benchmark treats them all the same.
    `model` is only used by model-based policies (greedy variance reduction): the app passes a
    GridPosterior for the region box, which has the covariance, the noise and `footprint()`."""
    if policy not in POLICIES:
        raise ValueError(f"unknown policy {policy!r}; choose from {sorted(POLICIES)}")
    return POLICIES[policy](candidates=candidates, existing=existing, k=k, seed=seed, model=model)


# name -> function(candidates, existing, k, seed, model) returning ranked sites
POLICIES = {
    "none": lambda candidates, existing, k, seed, model=None: _ranked(candidates, []),
    "random": lambda candidates, existing, k, seed, model=None: random_sites(candidates, k, seed),
    "farthest_point": lambda candidates, existing, k, seed, model=None:
        farthest_point_sites(candidates, existing, k, seed),
    "greedy_variance": greedy_variance_sites,
}
