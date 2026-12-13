"""Integration checks on a small subset of real Madrigal observations."""
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from model import GPR

RAW = Path(__file__).resolve().parents[1] / "data/raw/gps240511g.003.hdf5"


@unittest.skipUnless(RAW.is_file(), "Requires the team's May 11 Madrigal file")
class TestGPR(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from logan_ionosphere_h2 import regional_grid, load_brazil_snapshot

        lat, lon = regional_grid(-35, 12, -75, -30)
        values = load_brazil_snapshot(RAW, lat, lon)
        ok = np.isfinite(values)
        cls.obs = pd.DataFrame(dict(lat=lat[ok], lon=lon[ok],
                                    value=values[ok])).sample(n=400, random_state=0)
        cls.model = GPR(lat0=-11.5, n_restarts_optimizer=0).fit(cls.obs)

    def test_projection_and_std(self):
        lat = self.obs.lat.to_numpy()[:3, None]
        lon = self.obs.lon.to_numpy()[:4]
        mean, std = self.model.predict(lat, lon)
        self.assertEqual(mean.shape, (3, 4))
        self.assertEqual(std.shape, mean.shape)
        self.assertTrue(np.isfinite(mean).all())
        reduced = self.model.reducible_std(std)
        np.testing.assert_allclose(std**2, reduced**2 + self.model.noise_sd**2)
        xy = self.model.gp.X_train_
        np.testing.assert_allclose(xy[:, 0], self.obs.lat * 110.57)
        np.testing.assert_allclose(xy[:, 1], self.obs.lon * 111.32 * np.cos(np.radians(-11.5)))

    def test_fixed_kernel_refit(self):
        subset = self.obs.iloc[1:]
        refit = self.model.refit_fixed(subset)
        self.assertIsNone(refit.gp.optimizer)
        np.testing.assert_array_equal(refit.gp.kernel_.theta, self.model.gp.kernel_.theta)
        self.assertEqual(refit.gp.L_.shape, (len(subset), len(subset)))
        self.assertEqual(len(self.model.gp.X_train_), len(self.obs))
        self.assertEqual(refit.lat0_, self.model.lat0_)
        expected = np.sqrt(refit.gp.kernel_.k2.noise_level) * subset.value.std(ddof=0)
        self.assertAlmostEqual(refit.noise_sd, expected)
