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


def _small_gpr():
    from model import GPR

    rng = np.random.default_rng(1)
    lat, lon = rng.uniform(-10, 10, 150), rng.uniform(-60, -40, 150)
    obs = pd.DataFrame({"lat": lat, "lon": lon, "value": 20 + 10 * np.sin(lon / 3) * np.cos(lat / 4) + rng.normal(0, 1, 150)})
    return GPR(lat0=0, n_restarts_optimizer=0).fit(obs), obs


def test_grid_posterior_matches_model_and_a_full_refit():
    from sklearn.gaussian_process import GaussianProcessRegressor
    from sklearn.gaussian_process.kernels import ConstantKernel, WhiteKernel

    model, obs = _small_gpr()
    lat, lon = np.arange(-8.0, 9.0), np.arange(-58.0, -41.0)
    post = placement.GridPosterior(model, lat, lon)
    LAT, LON = np.meshgrid(lat, lon, indexing="ij")
    _, std = model.predict(LAT, LON)
    np.testing.assert_allclose(post.reducible_std(), model.reducible_std(std), rtol=1e-6, atol=1e-6)

    # Adding 3 receivers equals refitting with 3 more points, the kernel held fixed in TECU
    sites = post.cell_index([0, 5, -7], [-50, -45, -55])
    after = post.reducible_std(sites)
    k = model.gp.kernel_
    s2 = float(np.asarray(model.gp._y_train_std).item()) ** 2
    tecu = ConstantKernel(k.k1.k1.constant_value * s2, "fixed") * k.k1.k2 + WhiteKernel(k.k2.noise_level * s2, "fixed")
    X = np.vstack([model.gp.X_train_, model.km_xy(LAT.ravel()[sites], LON.ravel()[sites])])
    ref = GaussianProcessRegressor(tecu, optimizer=None).fit(X, np.zeros(len(X)))
    _, ref_std = ref.predict(model.km_xy(LAT, LON), return_std=True)
    expected = np.sqrt(np.clip(ref_std ** 2 - k.k2.noise_level * s2, 0, None)).reshape(LAT.shape)
    np.testing.assert_allclose(after, expected, rtol=1e-6, atol=1e-6)
    assert (after <= post.reducible_std() + 1e-12).all()
    assert (after.ravel()[sites] < post.reducible_std().ravel()[sites]).all()


def test_grid_posterior_rejects_off_grid_sites():
    model, _ = _small_gpr()
    post = placement.GridPosterior(model, np.arange(-2.0, 3.0), np.arange(-52.0, -47.0))
    with pytest.raises(ValueError):
        post.cell_index([10], [-50])


def test_view_radius_from_shell_geometry():
    assert placement.view_radius_km(30, 350) == pytest.approx(536, abs=1)
    assert placement.view_radius_km(15, 350) > placement.view_radius_km(30, 350)
    assert placement.view_radius_km(90, 350) == pytest.approx(0, abs=1e-6)


def test_footprint_covers_cells_within_view_and_lowers_uncertainty_more():
    model, _ = _small_gpr()
    post = placement.GridPosterior(model, np.arange(-10.0, 11.0), np.arange(-60.0, -39.0))
    cells = post.footprint(0, -50)
    d = haversine_km(0, -50, post.flat_lat[cells], post.flat_lon[cells])
    assert d.max() <= placement.VIEW_KM and post.cell_index(0, -50) in cells
    outside = np.setdiff1d(np.arange(post.flat_lat.size), cells)
    assert haversine_km(0, -50, post.flat_lat[outside], post.flat_lon[outside]).min() > placement.VIEW_KM
    assert 60 <= cells.size <= 85  # about pi * 536^2 / (111 km)^2 = 73 cells near the equator
    assert set(post.footprint([0, 0], [-50, -50])) == set(cells)  # overlapping views count once
    one_cell = post.reducible_std(post.cell_index(0, -50))
    seen = post.after_receivers(0, -50)
    assert (seen <= one_cell + 1e-12).all() and seen.mean() < one_cell.mean()
    assert post.footprint([], []).size == 0
