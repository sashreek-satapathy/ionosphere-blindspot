"""Run with python -m unittest discover -s tests -p test_idw.py."""
from pathlib import Path
import unittest

import numpy as np
import pandas as pd

import evaluation
from model import IDW

RAW = Path(__file__).resolve().parents[1] / "data/raw/gps240511g.003.hdf5"


class TestSettings(unittest.TestCase):
    def test_invalid_settings(self):
        with self.assertRaises(ValueError):
            IDW(neighbours=0)
        with self.assertRaises(ValueError):
            IDW(power=-1)


@unittest.skipUnless(RAW.is_file(), "Requires the team's May 11 Madrigal file")
class TestBrazil(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from logan_ionosphere_h2 import regional_grid, load_brazil_snapshot

        cls.lat, cls.lon = regional_grid(-35, 12, -75, -30)
        field = load_brazil_snapshot(RAW, cls.lat, cls.lon)
        valid = np.isfinite(field)
        cls.obs = pd.DataFrame(dict(lat=cls.lat[valid], lon=cls.lon[valid],
                                    value=field[valid]))

    def test_observed_cells_and_grid(self):
        obs = self.obs
        with np.errstate(divide="raise", invalid="raise"):
            mean, std = IDW().fit(obs).predict(self.lat[:, :1], self.lon[:1, :])
        self.assertEqual(mean.shape, (48, 46))
        self.assertTrue(np.isfinite(mean).all())
        self.assertEqual(std.shape, mean.shape)
        self.assertTrue(np.isnan(std).all())
        np.testing.assert_array_equal(mean[obs.lat + 35, obs.lon + 75], obs.value)

    def test_holdout(self):
        from logan_ionosphere_h2 import idw

        train, test = self.obs.iloc[1:], self.obs.iloc[0]
        mean, _ = IDW(power=2).fit(train).predict(test.lat, test.lon)
        expected = idw(test.lat, test.lon, *train.to_numpy().T)
        np.testing.assert_allclose(mean, expected)
        scores = evaluation.score(test.value, mean)
        self.assertEqual(scores["n"], 1)
        self.assertFalse(any(key.startswith("cov_") for key in scores))
        self.assertTrue(np.isfinite(scores["mae"]))

    def test_neighbour_limit(self):
        from placement import haversine_km

        train, test = self.obs.iloc[1:], self.obs.iloc[0]
        d = haversine_km(test.lat, test.lon, train.lat.to_numpy(), train.lon.to_numpy())
        mean, _ = IDW(neighbours=1).fit(train).predict(test.lat, test.lon)
        self.assertIn(mean.item(), train.value[d == d.min()].to_numpy())
