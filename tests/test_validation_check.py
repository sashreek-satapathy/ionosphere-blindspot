"""scripts/validation_check.py: Holm correction, paired tests, won-back share and switching the data day."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import validation_check as vc  # noqa: E402


def test_holm_matches_a_hand_worked_example():
    # sorted p 0.01, 0.03, 0.04 -> 3 * 0.01, max(0.03, 2 * 0.03), max(0.06, 1 * 0.04)
    assert np.allclose(vc.holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])
    assert np.allclose(vc.holm([0.5, 0.9]), [1.0, 1.0])


def test_identical_policies_give_no_difference():
    assert vc.wilcoxon_p(np.zeros(20)) == 1.0
    lo, hi = vc.boot_ci(np.zeros(20))
    assert lo == hi == 0.0


def test_a_clear_paired_gain_is_significant():
    rng = np.random.default_rng(0)
    rows = []
    for seed in range(20):
        base = rng.normal(5, 1)
        for policy, shift in (("none", 0.0), ("random", -0.01), ("farthest_point", -0.2), ("greedy_variance", -0.2)):
            rows.append(dict(case="c", seed=seed, policy=policy, mae=base + shift + rng.normal(0, 0.01)))
    t = vc.paired_tests(pd.DataFrame(rows), ["case"], "test")
    t["verdict"] = t.apply(vc.verdict, axis=1)
    got = t.set_index("comparison")["verdict"]
    assert got["Farthest point − No new receivers"] == "first lower"
    assert got["Greedy (uncertainty) − Farthest point"] == "no difference shown"


def test_won_back_is_left_out_when_little_was_lost():
    runs = pd.DataFrame([
        dict(c="a", policy="none", mae=3.0, cov_1sigma=0.7, mae_all_receivers=2.0),
        dict(c="a", policy="greedy_variance", mae=2.5, cov_1sigma=0.7, mae_all_receivers=2.0),
        dict(c="b", policy="none", mae=3.0, cov_1sigma=0.7, mae_all_receivers=2.99),
        dict(c="b", policy="greedy_variance", mae=2.9, cov_1sigma=0.7, mae_all_receivers=2.99)])
    t = vc.policy_table(runs, ["c"]).set_index(["c", "policy"])
    assert t.loc[("a", "greedy_variance"), "won_back"] == pytest.approx(0.5)
    assert np.isnan(t.loc[("b", "greedy_variance"), "won_back"])


@pytest.mark.skipif(not all(p.is_file() for d in vc.DAYS.values() for p in (d["tec"], d["site"])),
                    reason="needs both days' Madrigal files in data/raw/")
def test_the_quiet_day_loads_and_the_storm_day_is_restored():
    import benchmark
    import splits
    try:
        vc.use_day("quiet")
        train, tune, test = splits.load_cell_split("Brazil", 0, seed=0, removal=0)
        assert len(train) and len(test)
        assert benchmark.SITE_FILE.name == "site_20241227.001.h5"
    finally:
        vc.use_day("storm")
    assert benchmark.SITE_FILE.name == "site_20240511.002.h5"
    with pytest.raises(ValueError):  # the storm file with the quiet day's date fails the timestamp check
        vc.ucheck.DAY = vc.DAYS["quiet"]["day"]
        try:
            splits.load_cell_split("Brazil", 0, seed=0, removal=0)
        finally:
            vc.use_day("storm")
