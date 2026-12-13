"""Issue #28. From the repo root run: python -m pytest tests/test_greedy_variance.py"""
import unittest

import numpy as np
import pandas as pd

from model import GPR
from placement import CANDIDATE_FILE, GridPosterior, candidate_cells, select_sites

ROOT = CANDIDATE_FILE.parent.parent
TEC = ROOT / "data/raw/gps240511g.003.hdf5"
SITES = ROOT / "data/raw/site_20240511.002.h5"
XY = ["lat", "lon"]


class TestPolicy(unittest.TestCase):
    def test_budget_and_model(self):
        pool = candidate_cells("Brazil")
        for frame, k in [(pool, 0), (pool.iloc[:0], 5)]:
            picks = select_sites("greedy_variance", frame, None, k, seed=0)
            self.assertTrue(picks.empty)
            self.assertIn("rank", picks)
        with self.assertRaisesRegex(ValueError, "GridPosterior"):
            select_sites("greedy_variance", pool, None, 1, seed=0, model=GPR())


@unittest.skipUnless(TEC.is_file() and SITES.is_file(), "Requires the May 11 TEC and site files")
class TestReceiverFootprints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from uncertainty import load_inputs

        # The unmasked India case from #28, 15:30 UTC.
        lat, lon, _, sites, obs = load_inputs("India", 186)
        gpr = GPR(lat0=float(lat.mean())).fit(obs)
        cls.post = GridPosterior(gpr, lat, lon)
        cls.pool = candidate_cells("India")
        cls.existing = sites[sites.lat.between(lat.min() - 10, lat.max() + 10)
                             & sites.lon.between(lon.min() - 10, lon.max() + 10)]

    def test_five_receivers_against_farthest_point(self):
        original = self.post.cov.copy()
        picks = select_sites("greedy_variance", self.pool, self.existing, 5, 0, self.post)
        far = select_sites("farthest_point", self.pool, self.existing, 5, 0, self.post)
        np.testing.assert_array_equal(self.post.cov, original)
        self.assertEqual(picks["rank"].tolist(), [1, 2, 3, 4, 5])
        self.assertFalse(picks.duplicated(XY).any())
        self.assertEqual(len(picks.merge(self.pool, on=list(self.pool.columns))), 5)
        greedy_std = self.post.after_receivers(picks.lat, picks.lon).mean()
        far_std = self.post.after_receivers(far.lat, far.lon).mean()
        self.assertLessEqual(greedy_std, far_std)
        self.assertLess(greedy_std, self.post.reducible_std().mean())

    def test_overlapping_footprints_against_joint_update(self):
        # Nearby real land cells. With fewer than 60 candidates we can
        # independently check every pick against a full, single-step solve.
        pool = self.pool[self.pool.lat.between(26, 28) & self.pool.lon.between(74, 77)]
        pool = pd.concat([pool, pool.iloc[[0]]], ignore_index=True)
        picks = select_sites("greedy_variance", pool, self.existing, len(pool), 0, self.post)
        self.assertTrue(1 < len(picks) < len(pool.drop_duplicates(XY)))
        self.assertFalse(picks.duplicated(XY).any())
        footprints = [self.post.footprint(a, b) for a, b in zip(pool.lat, pool.lon)]
        covered = np.array([], dtype=int)
        for pick in picks.itertuples():
            options = [np.union1d(covered, f) for f in footprints]
            totals = [np.square(self.post.reducible_std(idx)).sum()
                      for idx in options if len(idx) > len(covered)]
            updated = np.union1d(covered, self.post.footprint(pick.lat, pick.lon))
            self.assertGreater(len(updated), len(covered))
            actual = np.square(self.post.reducible_std(updated)).sum()
            np.testing.assert_allclose(actual, min(totals), rtol=1e-10)
            covered = updated
        np.testing.assert_array_equal(covered, self.post.footprint(pool.lat, pool.lon))

    @unittest.skipUnless((ROOT / "splits.py").is_file(), "Requires the #25 holdout splits")
    def test_holdout_candidates(self):
        from splits import load_cell_split

        train, tune, final = load_cell_split("India", 186, seed=0, removal=0.5)
        post = GridPosterior(GPR(lat0=17.5).fit(train), self.post.lat, self.post.lon)
        pool = candidate_cells("India", pool=tune[XY])
        picks = select_sites("greedy_variance", pool, self.existing, 5, 0, post)
        self.assertEqual(len(picks.merge(pool, on=XY)), 5)
        self.assertTrue(picks.merge(final[XY], on=XY).empty)
        self.assertTrue(picks.merge(train[XY], on=XY).empty)
