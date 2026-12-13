"""Run from the repository root: python -m pytest tests/test_splits.py"""
import unittest

import h5py
import numpy as np
import pandas as pd

from placement import CANDIDATE_FILE, candidate_cells, select_sites
from splits import REMOVALS, SEEDS, load_cell_split, make_splits, mask_cells, mask_stations

RAW = CANDIDATE_FILE.parent / "raw"
TEC = RAW / "gps240511g.003.hdf5"
SITE = RAW / "site_20240511.002.h5"


class TestSplits(unittest.TestCase):
    def test_spatial_blocks(self):
        cells = pd.read_csv(CANDIDATE_FILE)
        self.assertGreaterEqual(len(SEEDS), 20)
        for region, grid in cells.groupby("region"):
            lat, lon = grid.lat.to_numpy(), grid.lon.to_numpy()
            coords = np.floor(np.column_stack((lat, lon)) / 4)
            for seed in SEEDS:
                masks = make_splits(lat, lon, seed)
                for mask, same in zip(masks, make_splits(lat, lon, seed)):
                    np.testing.assert_array_equal(mask, same)
                repeat = make_splits(lat[::-1], lon[::-1], seed)
                np.testing.assert_array_equal(sum(masks), np.ones(len(lat)))
                groups = []
                for m, again in zip(masks, repeat):
                    np.testing.assert_array_equal(m, again[::-1])
                    self.assertTrue(m.any())
                    groups.append(set(map(tuple, coords[m])))
                self.assertTrue(groups[0].isdisjoint(groups[1] | groups[2]))
                self.assertTrue(groups[1].isdisjoint(groups[2]))
                total = len(set.union(*groups))
                self.assertEqual(len(groups[2]), round(0.2 * total))
                self.assertEqual(len(groups[1]), round(0.2 * total))
                other = make_splits(lat, lon, seed, tune_share=0.1)
                np.testing.assert_array_equal(masks[2], other[2])
                # Only tuning coordinates are eligible for placement in #28.
                pool = candidate_cells(region, pool=grid.loc[masks[1], ["lat", "lon"]])
                self.assertFalse(pool.empty)
                self.assertTrue(pool.merge(grid.loc[masks[2]], on=["lat", "lon"]).empty)

    @unittest.skipUnless(TEC.exists(), "Requires the Madrigal TEC day")
    def test_padded_grid(self):
        with h5py.File(TEC, "r") as f:
            layout = f["Data/Array Layout"]
            ys, xs = layout["gdlat"][:], layout["glon"][:]
        lat, lon = np.meshgrid(ys[(ys >= -40) & (ys <= 17)],
                               xs[(xs >= -80) & (xs <= -25)], indexing="ij")
        inside = (lat >= -35) & (lat <= 12) & (lon >= -75) & (lon <= -30)
        for seed in SEEDS:
            train, tune, test = make_splits(lat, lon, seed, bounds=((-35, 12), (-75, -30)))
            self.assertTrue(train[~inside].all())
            self.assertFalse((tune | test)[~inside].any())
            np.testing.assert_array_equal(train.astype(int) + tune + test, np.ones(lat.shape))

    @unittest.skipUnless(SITE.exists(), "Requires the Madrigal site list")
    def test_station_removal(self):
        with h5py.File(SITE, "r") as f:
            data = f["Data/Table Layout"][:]
        sites = pd.DataFrame({"station_id": data["gps_site"].astype(str),
                              "lat": data["gdlatr"], "lon": data["gdlonr"]})
        for south, north, west, east in [(-35, 12, -75, -30), (0, 35, 65, 100)]:
            box = sites[sites.lat.between(south, north) & sites.lon.between(west, east)]
            n = box.station_id.nunique()
            self.assertGreater(n, 0)
            for seed in SEEDS:
                remaining = set(box.station_id)
                for frac in REMOVALS:
                    kept = mask_stations(box, frac, seed)
                    ids = set(kept.station_id)
                    self.assertEqual(len(ids), n - round(n * frac))
                    self.assertTrue(ids <= remaining)
                    pd.testing.assert_frame_equal(kept, box[box.station_id.isin(ids)])
                    again = mask_stations(box.iloc[::-1], frac, seed)
                    pd.testing.assert_frame_equal(kept, again.iloc[::-1])
                    remaining = ids

    @unittest.skipUnless(TEC.exists(), "Requires the Madrigal TEC day")
    def test_split_and_margin(self):
        full, tune, test = load_cell_split("Brazil", 0, seed=0, removal=0)

        def margin(frame):
            return frame[~(frame.lat.between(-35, 12) &
                           frame.lon.between(-75, -30))][["lat", "lon"]].to_numpy()
        self.assertTrue(len(margin(full)) > 0)
        self.assertEqual(len(margin(tune)) + len(margin(test)), 0)
        for frac in REMOVALS:
            train, t, f = load_cell_split("Brazil", 0, seed=0, removal=frac)
            pd.testing.assert_frame_equal(tune, t)
            pd.testing.assert_frame_equal(test, f)
            # Margin is never selected for removal. QA can drop edge spikes.
            self.assertTrue(len(margin(train)) > 0)
            self.assertLess(len(train), len(full))
            self.assertEqual(len(mask_cells(full, frac, 0)), len(full) - round(frac * len(full)))
            self.assertTrue(train.merge(pd.concat([t, f]), on=["lat", "lon"]).empty)

    @unittest.skipUnless(TEC.exists(), "Requires the Madrigal TEC day")
    def test_benchmark_holdouts(self):
        from scripts.uncertainty_check import CASES

        coords = ["lat", "lon"]
        for _, region, step in CASES:
            for seed in SEEDS:
                full, tune, test = load_cell_split(region, step, seed, 0)
                self.assertFalse(test.empty)
                self.assertTrue(tune.merge(test, on=coords).empty)
                pool = candidate_cells(region, pool=tune[coords])
                picks = select_sites("random", pool, existing=None, k=10, seed=seed)
                self.assertFalse(picks.empty)
                self.assertTrue(pool.merge(test, on=coords).empty)
                self.assertTrue(picks.merge(test, on=coords).empty)
                for frac in REMOVALS:
                    with self.subTest(region=region, step=step, seed=seed, removal=frac):
                        train, t, f = load_cell_split(region, step, seed, frac)
                        pd.testing.assert_frame_equal(tune, t)
                        pd.testing.assert_frame_equal(test, f)
                        self.assertLess(len(train), len(full))
                        self.assertTrue(train.merge(pd.concat([t, f]), on=coords).empty)
