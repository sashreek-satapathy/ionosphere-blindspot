"""IDW and Gaussian process reconstruction for one regional VTEC snapshot."""
from numbers import Integral

import numpy as np
import pandas as pd

from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel

from placement import haversine_km


def _cells(obs: pd.DataFrame) -> np.ndarray:
    if "quality_flag" in obs:
        obs = obs.loc[obs["quality_flag"] == 0]
    if "observable" in obs:
        obs = obs.loc[obs["observable"].str.lower() == "vtec"]
    if "timestamp" in obs and obs["timestamp"].nunique(dropna=False) > 1:
        raise ValueError("Pass one VTEC snapshot at a time")
    column = "value" if "value" in obs else "vtec"
    cells = obs[["lat", "lon", column]].to_numpy(dtype=float, na_value=np.nan)
    cells = cells[np.isfinite(cells).all(axis=1)]
    if not len(cells):
        raise ValueError("No valid VTEC observations")
    return cells


class IDW:
    """Use all valid observations by default, or the nearest k if specified."""

    def __init__(self, power=2, neighbours=None):
        if not np.isfinite(power) or power <= 0:
            raise ValueError("power must be finite and positive")
        if neighbours is not None and (
            isinstance(neighbours, bool) or not isinstance(neighbours, Integral)
            or neighbours < 1
        ):
            raise ValueError("neighbours must be a positive integer or None")
        self.power = power
        self.neighbours = neighbours

    def fit(self, obs: pd.DataFrame) -> "IDW":
        """Store one snapshot in degrees and TECU. Only flag 0 is usable."""
        cells = _cells(obs)
        self.lat, self.lon, self.vtec = cells.T
        return self

    def predict(self, lat, lon) -> tuple[np.ndarray, np.ndarray]:
        """Return VTEC and an all-NaN std array in the broadcast input shape."""
        if not hasattr(self, "vtec"):
            raise RuntimeError("Call fit before predict")
        lat, lon = np.broadcast_arrays(lat, lon)
        if not np.isfinite(lat).all() or not np.isfinite(lon).all():
            raise ValueError("Prediction coordinates must be finite")
        # Rows are targets and columns are observations.
        d = haversine_km(lat.reshape(-1, 1), lon.reshape(-1, 1), self.lat, self.lon)
        mean = np.empty(lat.size)
        exact = d == 0
        hit = exact.any(axis=1)
        # Average coincident observations before applying the neighbour limit.
        if hit.any():
            matches = exact[hit]
            mean[hit] = (matches @ self.vtec) / matches.sum(axis=1)
        if (~hit).any():
            dist = d[~hit]
            values = self.vtec
            k = self.neighbours
            if k is not None and k < values.size:
                indices = np.argpartition(dist, k - 1, axis=1)[:, :k]
                dist = np.take_along_axis(dist, indices, axis=1)
                values = values[indices]
            # Scaling by each target's nearest distance leaves the mean unchanged.
            weights = (dist.min(axis=1, keepdims=True) / dist) ** self.power
            mean[~hit] = (weights * values).sum(axis=1) / weights.sum(axis=1)
        return mean.reshape(lat.shape), np.full(lat.shape, np.nan)


def _kernel():
    """Match the storm-day Matérn model in scripts/uncertainty_check.py."""
    spatial = Matern(length_scale=[800., 1000.],
                     length_scale_bounds=(200., 2000.), nu=1.5)
    return ConstantKernel(1., (1e-2, 1e2)) * spatial + WhiteKernel(0.05, (1e-4, 1.))


class GPR:
    """Regional VTEC regression. Pass coordinates in degrees, results are in TECU.

    For the reference run supply the box centre latitude as lat0 and include
    the 5-degree training margin in obs. Without lat0 use the training midrange.
    The caller controls which observations are available, including holdouts.
    """

    def __init__(self, lat0=None, *, n_restarts_optimizer=2, random_state=0):
        self.lat0 = lat0
        self.n_restarts_optimizer = n_restarts_optimizer
        self.random_state = random_state

    @staticmethod
    def _project(lat, lon, lat0):
        return np.column_stack((lat.ravel() * 110.57,
                                lon.ravel() * 111.32 * np.cos(np.radians(lat0))))

    def _require_fit(self):
        if not hasattr(self, "gp"):
            raise RuntimeError("Call fit before using GPR")

    def km_xy(self, lat, lon):
        """Return an (n, 2) array for use with gp.kernel_ and gp.L_."""
        self._require_fit()
        lat, lon = np.broadcast_arrays(lat, lon)
        return self._project(lat, lon, self.lat0_)

    def fit(self, obs: pd.DataFrame) -> "GPR":
        """Learn the length scales, amplitude and noise for this snapshot."""
        return self._fit(obs, self.lat0, None)

    def _fit(self, obs, lat0, fixed_kernel):
        lat, lon, values = _cells(obs).T
        if lat0 is None:
            lat0 = (lat.min() + lat.max()) / 2
        if not np.isfinite(lat0) or abs(lat0) >= 90:
            raise ValueError("Use a finite reference latitude between the poles")
        learn = fixed_kernel is None
        gp = GaussianProcessRegressor(
            kernel=_kernel() if learn else fixed_kernel,
            normalize_y=True,
            optimizer="fmin_l_bfgs_b" if learn else None,
            n_restarts_optimizer=self.n_restarts_optimizer if learn else 0,
            random_state=self.random_state,
        )
        gp.fit(self._project(lat, lon, lat0), values)
        self.gp = gp
        self.lat0_ = lat0
        self.noise_sd = float(np.sqrt(gp.kernel_.k2.noise_level)
                              * np.asarray(gp._y_train_std).item())
        return self

    def refit_fixed(self, obs: pd.DataFrame) -> "GPR":
        """Return a new fit using the original projection and frozen kernel."""
        self._require_fit()
        other = GPR(self.lat0_, random_state=self.random_state)
        return other._fit(obs, self.lat0_, self.gp.kernel_)

    def predict(self, lat, lon) -> tuple[np.ndarray, np.ndarray]:
        """Return mean and full predictive std, including noise, for scoring."""
        self._require_fit()
        lat, lon = np.broadcast_arrays(lat, lon)
        if not lat.size:
            return np.empty(lat.shape), np.empty(lat.shape)
        mean, std = self.gp.predict(self.km_xy(lat, lon), return_std=True)
        return mean.reshape(lat.shape), std.reshape(lat.shape)

    def reducible_std(self, std):
        """Remove white noise in quadrature for blind spots and placement."""
        self._require_fit()
        return np.sqrt(np.maximum(np.asarray(std)**2 - self.noise_sd**2, 0.))
