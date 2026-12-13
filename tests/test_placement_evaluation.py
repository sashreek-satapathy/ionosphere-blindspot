import numpy as np
import pandas as pd
import pytest

from evaluation import EXPECTED_COVERAGE, coverage, mae, rmse, score, summarize
import placement
from placement import farthest_point_sites, haversine_km, random_sites, select_sites


def grid(lats, lons):
    LA, LO = np.meshgrid(lats, lons, indexing="ij")
    return pd.DataFrame({"lat": LA.ravel(), "lon": LO.ravel()})


def test_haversine_one_degree_at_equator():
    assert haversine_km(0, 0, 0, 1) == pytest.approx(111.19, abs=0.05)
    assert haversine_km(-10, -50, -10, -50) == 0


def test_random_is_seeded_distinct_and_ranked():
    cand = grid(range(-10, 0), range(-60, -50))
    a, b = random_sites(cand, 5, seed=3), random_sites(cand, 5, seed=3)
    assert a.equals(b)
    assert len(a.drop_duplicates(["lat", "lon"])) == 5
    assert list(a["rank"]) == [1, 2, 3, 4, 5]
    assert not a.equals(random_sites(cand, 5, seed=4))


def test_farthest_point_fills_biggest_gap_first():
    cand = pd.DataFrame({"lat": [0, 0, 0], "lon": [-50, -45, -40]})
    existing = pd.DataFrame({"lat": [0], "lon": [-50]})
    picks = farthest_point_sites(cand, existing, k=2)
    assert list(picks["lon"]) == [-40, -45]  # farthest first, then the remaining gap


def test_farthest_point_never_repeats_and_caps_k():
    cand = grid(range(-5, 0), range(-55, -50))
    picks = farthest_point_sites(cand, None, k=100, seed=1)
    assert len(picks) == len(cand)
    assert len(picks.drop_duplicates(["lat", "lon"])) == len(cand)


def test_select_sites_dispatch_and_unknown_policy():
    cand = grid(range(-3, 0), range(-53, -50))
    assert len(select_sites("random", cand, None, 2, seed=0)) == 2
    with pytest.raises(ValueError):
        select_sites("nope", cand, None, 2, seed=0)


def test_errors_ignore_nan():
    t = np.array([10.0, 20.0, np.nan, 40.0])
    p = np.array([12.0, 17.0, 5.0, np.nan])
    assert mae(t, p) == pytest.approx(2.5)
    assert rmse(t, p) == pytest.approx(np.sqrt((4 + 9) / 2))


def test_coverage_matches_gaussian_when_calibrated():
    rng = np.random.default_rng(0)
    truth = rng.normal(0, 2.0, 200_000)
    mean, std = np.zeros_like(truth), np.full_like(truth, 2.0)
    assert coverage(truth, mean, std, 1) == pytest.approx(EXPECTED_COVERAGE[1], abs=0.005)
    assert coverage(truth, mean, std, 2) == pytest.approx(EXPECTED_COVERAGE[2], abs=0.005)
    assert coverage(truth, mean, std / 2, 1) < 0.5  # over-confident map scores low


def test_score_and_summarize():
    s = score([1, 2, 3], [1, 2, 5], [1, 1, 1])
    assert s["n"] == 3 and s["mae"] == pytest.approx(2 / 3) and s["cov_1sigma"] == pytest.approx(2 / 3)
    rows = [dict(policy="random", k=3, seed=i, mae=float(i), rmse=float(i)) for i in range(4)]
    out = summarize(rows)
    assert out.loc[("random", 3), ("mae", "mean")] == pytest.approx(1.5)
    assert out.loc[("random", 3), ("runs", "")] == 4


def test_candidates_are_land_or_island_never_open_ocean():
    br = placement.candidate_cells("Brazil")
    cells = set(zip(br.lat, br.lon))
    assert (-16, -48) in cells            # Brasilia, inland
    assert (-4, -32) in cells             # Fernando de Noronha, island-only cell
    assert (-35, -30) not in cells        # open South Atlantic
    assert ((br.land_fraction > 0) | (br.island != "")).all()
    india = placement.candidate_cells("India")
    assert (11, 73) in set(zip(india.lat, india.lon))      # Kavaratti, Lakshadweep
    assert (15, 88) not in set(zip(india.lat, india.lon))  # open Bay of Bengal


def test_candidate_filter_keeps_pool_columns():
    pool = pd.DataFrame({"lat": [-16.0, -35.0], "lon": [-48.0, -30.0], "vtec": [20.0, 30.0]})
    out = placement.candidate_cells("Brazil", pool)
    assert list(out.columns) == ["lat", "lon", "vtec"] and out.vtec.tolist() == [20.0]


def test_no_add_baseline_selects_nothing():
    cands = pd.DataFrame({"lat": [0.0, 1.0], "lon": [0.0, 1.0]})
    out = placement.select_sites("none", cands, None, k=5, seed=0)
    assert len(out) == 0 and "rank" in out.columns
