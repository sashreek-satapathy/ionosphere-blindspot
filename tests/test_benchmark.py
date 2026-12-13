"""Benchmark helpers (#32): receiver loss, what a new receiver reveals, paired summaries."""
import numpy as np
import pandas as pd
import pytest

import benchmark
import placement


def test_cell_is_lost_only_when_every_receiver_in_view_is_removed():
    receivers = pd.DataFrame({"station_id": ["a", "b", "c"], "lat": [0.0, 0.0, 20.0], "lon": [0.0, 3.0, 0.0],
                              "in_box": [True, True, True]})
    cells = pd.DataFrame({"lat": [0.0, 0.0, -30.0], "lon": [1.0, 2.5, 0.0]})
    # cell 0 is seen by a and b; cell 1 by a and b; cell 2 by nobody (data came from farther away)
    removed = np.array([True, False, False])
    assert list(benchmark.lost_cells(cells, receivers, removed)) == [False, False, False]
    removed = np.array([True, True, False])
    assert list(benchmark.lost_cells(cells, receivers, removed)) == [True, True, False]


def test_reveal_uses_the_view_radius():
    pool = pd.DataFrame({"lat": [0.0, 0.0, 0.0], "lon": [0.0, 4.0, 6.0]})
    picks = pd.DataFrame({"lat": [0.0], "lon": [0.0]})
    got = benchmark.reveal(picks, pool)
    assert list(got) == [True, True, False]  # 4 deg = 445 km is in view, 6 deg = 667 km is not
    assert benchmark.reveal(picks.iloc[:0], pool).sum() == 0


def test_receiver_loss_is_nested_and_only_inside_the_box():
    receivers = pd.DataFrame({"station_id": [f"s{i:02d}" for i in range(12)], "lat": np.zeros(12),
                              "lon": np.arange(12.0), "in_box": [True] * 8 + [False] * 4})
    prev = np.zeros(12, bool)
    for share in (0.25, 0.5, 0.75):
        removed = benchmark.lose_receivers(receivers, share, seed=3)
        assert removed.sum() == round(share * 8) and not removed[8:].any()
        assert (removed | ~prev).all()  # everything removed before is still removed
        prev = removed


def test_paired_change_against_no_new_receivers():
    runs = pd.DataFrame({"case": "c", "removal": 0.5, "k": 5, "seed": [0, 0, 1, 1],
                         "policy": ["none", "random", "none", "random"], "mae": [4.0, 3.5, 5.0, 5.5]})
    res = benchmark.paired_change(runs).loc[("c", 0.5, 5, "random")]
    assert res["mae_vs_none"] == pytest.approx(0.0) and res["beats_none_share"] == 0.5


@pytest.mark.skipif(not benchmark.SITE_FILE.exists(), reason="needs the Madrigal files in data/raw/")
def test_one_case_runs_and_is_reproducible():
    args = ("India", "India", 186, [0], (0.0, 0.5), (3,), ["none", "random", "farthest_point"])
    runs, sites = benchmark.run_case(*args)
    again, _ = benchmark.run_case(*args)
    df = pd.DataFrame(runs)
    assert len(df) == 6 and df.equals(pd.DataFrame(again).drop(columns="seconds").assign(seconds=df["seconds"]))
    assert df.groupby("removal")["n_test"].nunique().eq(1).all()  # every policy is scored on the same cells
    assert (df.loc[df.policy == "none", "n_revealed"] == 0).all()
    assert df[["mae", "rmse", "cov_1sigma", "cov_2sigma"]].notna().all().all()
    assert len(sites) == 2 * 2 * 3  # two placing policies x two removal levels x k = 3
    summary = benchmark.summarize(df)
    assert {"mae_mean", "mae_vs_none", "mae_vs_random", "beats_none_share"} <= set(summary.columns)
    import splits

    _, _, test = splits.load_cell_split("India", 186, 0, removal=0)
    picked = pd.DataFrame(sites)[["lat", "lon"]]
    assert picked.merge(test[["lat", "lon"]], on=["lat", "lon"]).empty  # no site on a final-test cell
