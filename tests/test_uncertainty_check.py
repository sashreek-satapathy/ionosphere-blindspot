import numpy as np
import pytest

from scripts import uncertainty_check as uc


def test_qa_drops_large_error_and_isolated_spike():
    v = np.full((5, 5), 20.0)
    e = np.full((5, 5), 1.0)
    v[2, 2] = 90.0          # spike: 70 TECU above all 8 neighbours
    e[0, 0] = 6.0           # reported error above 5 TECU
    out, n = uc.qa_snapshot(v, e)
    assert n == 2 and np.isnan(out[2, 2]) and np.isnan(out[0, 0])
    assert np.isfinite(out).sum() == 23


def test_nearest_km_matches_one_degree_of_latitude():
    LAT, LON = np.meshgrid([0.0, 1.0], [10.0], indexing="ij")
    d = uc.nearest_km(LAT, LON, np.array([0.0]), np.array([10.0]))
    assert d[0, 0] == pytest.approx(0.0, abs=1e-6)
    assert d[1, 0] == pytest.approx(111.2, abs=0.5)


def test_reducible_std_is_zero_at_the_noise_floor():
    std, noise = np.array([3.0, 5.0]), 3.0
    red = np.sqrt(np.clip(std ** 2 - noise ** 2, 0, None))
    assert red == pytest.approx([0.0, 4.0])
    assert uc.norm01(np.array([2.0, 4.0, 6.0])) == pytest.approx([0.0, 0.5, 1.0])
