"""Holdout benchmark (#31, #32): after receivers are lost, which placement of new ones recovers the map best?

For each case (region and UTC step on 11 May 2024) and seed:
1. Split the quality-checked cells into training, tuning and final-test 4 deg blocks
   (splits.load_cell_split, #25). Fit the GPR kernel once on the training cells; every later fit in this
   case and seed reuses it, so policies are compared under the same model.
2. Lose receivers: remove a share (0/25/50/75 %) of the receivers inside the box (nested: the 50 % set
   contains the 25 % set). A training cell inside the box is lost when every receiver within VIEW_KM of it
   was removed. A cell with no receiver within VIEW_KM is kept: its data came from farther away.
3. Place k new receivers with every policy in placement.POLICIES, picking from land and island cells that
   are not final-test cells. Policies see the remaining receivers and the model's uncertainty, never test data.
4. Acquire: a new receiver reveals the reference values of the tuning cells and lost training cells within
   VIEW_KM (536 km, the team's receiver model). Final-test cells are never revealed.
5. Refit (same kernel) and score MAE, RMSE and 1-sigma / 2-sigma coverage on the final-test cells.

Writes results/<run_id>/: config.json, runs.csv (every run), metrics.csv (mean and std over seeds, and the
paired change against no new receivers), selected_sites.csv.

Run: python benchmark.py            (all cases, 20 seeds, k = 5 and 10; a few minutes)
     python benchmark.py --seeds 3  (quick check)
"""
import argparse
import datetime as dt
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

import h5py
import numpy as np
import pandas as pd

import evaluation
import mapviz
import placement
import splits
from model import GPR

ROOT = Path(__file__).resolve().parent
SITE_FILE = ROOT / "data/raw/site_20240511.002.h5"
TEC_FILE = ROOT / "data/raw/gps240511g.003.hdf5"
RESULTS = ROOT / "results"
CASES = [  # name, region, 5-minute step on 11 May 2024 (same cases as scripts/uncertainty_check.py)
    ("Brazil 00:00 UTC (storm night)", "Brazil", 0),
    ("Brazil 17:00 UTC (storm day)", "Brazil", 17 * 12),
    ("India 15:30 UTC (night)", "India", 15 * 12 + 6),
]
REMOVALS = (0.0, 0.25, 0.50, 0.75)
KS = (5, 10)
REACH_DEG = 10  # receivers within 10 deg of the box can see cells in it; only those inside the box are removed


def load_receivers(region: str) -> pd.DataFrame:
    """Receivers within REACH_DEG of the box: station_id, lat, lon, in_box."""
    with h5py.File(SITE_FILE, "r") as f:
        t = f["Data/Table Layout"][:]
    sites = pd.DataFrame({"station_id": t["gps_site"].astype(str), "lat": t["gdlatr"], "lon": t["gdlonr"]})
    (a, b), (c, d) = mapviz.BOXES[region]
    near = sites["lat"].between(a - REACH_DEG, b + REACH_DEG) & sites["lon"].between(c - REACH_DEG, d + REACH_DEG)
    out = sites[near].reset_index(drop=True)
    out["in_box"] = mapviz.in_box(out, mapviz.BOXES[region]).to_numpy()
    return out


def lose_receivers(receivers: pd.DataFrame, removal: float, seed: int) -> np.ndarray:
    """Boolean mask of removed receivers: a nested random share of those inside the box."""
    box = receivers[receivers["in_box"]]
    kept = splits.mask_stations(box, removal, seed) if len(box) else box
    return (receivers["in_box"] & ~receivers["station_id"].isin(kept["station_id"])).to_numpy()


def within(lat, lon, plat, plon, km: float) -> np.ndarray:
    """(n_cells, n_points) boolean: is each point within km of each cell?"""
    lat, lon = np.asarray(lat, dtype=float), np.asarray(lon, dtype=float)
    plat, plon = np.asarray(plat, dtype=float), np.asarray(plon, dtype=float)
    if not lat.size or not plat.size:
        return np.zeros((lat.size, plat.size), dtype=bool)
    return placement.haversine_km(lat[:, None], lon[:, None], plat[None, :], plon[None, :]) <= km


def lost_cells(cells: pd.DataFrame, receivers: pd.DataFrame, removed: np.ndarray,
               view_km: float = placement.VIEW_KM) -> np.ndarray:
    """Cells whose every receiver within view_km was removed. Cells with no receiver in view are kept."""
    seen = within(cells["lat"], cells["lon"], receivers["lat"], receivers["lon"], view_km)
    has_seer = seen.any(axis=1)
    still_seen = seen[:, ~removed].any(axis=1)
    return has_seer & ~still_seen


def reveal(picks: pd.DataFrame, pool: pd.DataFrame, view_km: float = placement.VIEW_KM) -> np.ndarray:
    """Rows of pool within view_km of any picked site."""
    if not len(picks) or not len(pool):
        return np.zeros(len(pool), dtype=bool)
    return within(pool["lat"], pool["lon"], picks["lat"], picks["lon"], view_km).any(axis=1)


def place_name(picks: pd.DataFrame) -> pd.Series:
    if "island" not in picks:
        return pd.Series([""] * len(picks), index=picks.index)
    return pd.Series(np.where(picks["island"] != "", picks["island"], picks["country"]), index=picks.index)


def run_case(name: str, region: str, step: int, seeds, removals=REMOVALS, ks=KS, policies=None):
    """All runs for one case. Returns (runs, sites) as lists of dicts."""
    policies = list(policies or placement.POLICIES)
    (a, b), (c, d) = mapviz.BOXES[region]
    lat_axis, lon_axis = np.arange(a, b + 1.0), np.arange(c, d + 1.0)
    lat0 = (a + b) / 2
    receivers = load_receivers(region)
    candidates = placement.candidate_cells(region)
    runs, sites = [], []
    for seed in seeds:
        train, tune, test = splits.load_cell_split(region, step, seed, removal=0)
        base = GPR(lat0=lat0).fit(train)  # kernel learned once per case and seed, on training cells only
        in_box = mapviz.in_box(train, mapviz.BOXES[region]).to_numpy()
        test_keys = set(zip(test["lat"].round().astype(int), test["lon"].round().astype(int)))
        cand = candidates[[(int(round(x)), int(round(y))) not in test_keys
                           for x, y in zip(candidates["lat"], candidates["lon"])]].reset_index(drop=True)
        for removal in removals:
            removed = lose_receivers(receivers, removal, seed)
            lost = np.zeros(len(train), dtype=bool)
            lost[in_box] = lost_cells(train[in_box], receivers, removed)
            kept_train = train[~lost]
            pool = pd.concat([tune, train[lost]], ignore_index=True)  # what a new receiver could reveal
            model = base.refit_fixed(kept_train)
            post = placement.GridPosterior(model, lat_axis, lon_axis)
            existing = receivers.loc[~removed, ["lat", "lon"]].reset_index(drop=True)
            for k in ks:
                for policy in policies:
                    t0 = time.perf_counter()
                    picks = placement.select_sites(policy, cand, existing, k, seed, model=post)
                    got = reveal(picks, pool)
                    fitted = base.refit_fixed(pd.concat([kept_train, pool[got]], ignore_index=True)) if got.any() else model
                    mean, std = fitted.predict(test["lat"].to_numpy(), test["lon"].to_numpy())
                    score = evaluation.score(test["value"].to_numpy(), mean, std)
                    runs.append(dict(case=name, region=region, step=step, removal=removal, k=k, policy=policy,
                                     seed=seed, receivers_removed=int(removed.sum()),
                                     receivers_in_box=int(receivers["in_box"].sum()), n_train=len(kept_train),
                                     n_lost=int(lost.sum()), n_revealed=int(got.sum()), n_test=score["n"],
                                     mae=score["mae"], rmse=score["rmse"], cov_1sigma=score["cov_1sigma"],
                                     cov_2sigma=score["cov_2sigma"], seconds=time.perf_counter() - t0))
                    for _, p in picks.assign(place=place_name(picks)).iterrows():
                        sites.append(dict(case=name, removal=removal, k=k, policy=policy, seed=seed,
                                          rank=int(p["rank"]), lat=p["lat"], lon=p["lon"], place=p["place"]))
    return runs, sites


def paired_change(runs: pd.DataFrame, against: str = "none") -> pd.DataFrame:
    """Per policy, the seed-paired change in MAE against another policy (negative = better)."""
    keys = ["case", "removal", "k", "seed"]
    ref = runs[runs["policy"] == against].set_index(keys)["mae"]
    out = runs.join(ref.rename("mae_ref"), on=keys)
    out["d_mae"] = out["mae"] - out["mae_ref"]
    g = out.groupby(["case", "removal", "k", "policy"])["d_mae"]
    res = pd.DataFrame({f"mae_vs_{against}": g.mean(), f"mae_vs_{against}_sd": g.std(),
                        f"beats_{against}_share": out.assign(b=out["d_mae"] < 0).groupby(
                            ["case", "removal", "k", "policy"])["b"].mean()})
    return res


def summarize(runs: pd.DataFrame) -> pd.DataFrame:
    by = ["case", "removal", "k", "policy"]
    s = evaluation.summarize(runs.to_dict("records"), by=by)
    s.columns = [f"{a}_{b}" if b else a for a, b in s.columns]
    extra = runs.groupby(by)[["n_test", "n_lost", "n_revealed", "receivers_removed"]].mean().add_suffix("_mean")
    s = s.join(extra).join(paired_change(runs, "none"))
    if (runs["policy"] == "random").any():
        s = s.join(paired_change(runs, "random")[["mae_vs_random", "mae_vs_random_sd"]])
    order = {p: i for i, p in enumerate(placement.POLICIES)}
    s = s.reset_index()
    s["case_order"] = s["case"].map({c[0]: i for i, c in enumerate(CASES)})
    s["policy_order"] = s["policy"].map(order)
    return s.sort_values(["case_order", "k", "removal", "policy_order"]).drop(columns=["case_order", "policy_order"])


def git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                              text=True, check=True).stdout.strip()
    except Exception:
        return "unknown"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seeds", type=int, default=20, help="seeds 0..n-1 (default 20, as the method spec asks)")
    ap.add_argument("--k", type=int, nargs="+", default=list(KS), help="budgets of new receivers")
    ap.add_argument("--out", type=Path, default=RESULTS, help="results folder")
    args = ap.parse_args(argv)
    missing = [p.name for p in (TEC_FILE, SITE_FILE) if not p.is_file()]
    if missing:
        sys.exit("Missing data files in data/raw/: " + ", ".join(missing) + ". Download them as described in the README section 'Data and provenance', then check them with: shasum -a 256 data/raw/*")
    started = dt.datetime.now(dt.timezone.utc)
    commit = git_commit()
    run_id = f"{started:%Y%m%dT%H%MZ}-{commit}"
    out = args.out / run_id
    out.mkdir(parents=True, exist_ok=True)
    seeds = range(args.seeds)
    runs, sites = [], []
    for name, region, step in CASES:
        t0 = time.perf_counter()
        r, s = run_case(name, region, step, seeds, ks=args.k)
        runs += r
        sites += s
        print(f"{name}: {len(r)} runs in {time.perf_counter() - t0:.0f} s", flush=True)
    runs = pd.DataFrame(runs)
    metrics = summarize(runs)
    runs.to_csv(out / "runs.csv", index=False)
    metrics.to_csv(out / "metrics.csv", index=False, float_format="%.4f")
    pd.DataFrame(sites).to_csv(out / "selected_sites.csv", index=False)
    config = dict(
        run_id=run_id, git_commit=commit, started_utc=started.isoformat(timespec="seconds"),
        seconds=round((dt.datetime.now(dt.timezone.utc) - started).total_seconds(), 1),
        cases=[dict(name=n, region=r, step=s) for n, r, s in CASES], removals=list(REMOVALS), k=args.k,
        seeds=args.seeds, policies=list(placement.POLICIES), view_km=round(placement.VIEW_KM, 1),
        view_elevation_deg=placement.VIEW_ELEV_DEG, shell_km=placement.SHELL_KM, block_deg=4,
        holdout_shares=dict(tune=0.2, test=0.2), reach_deg=REACH_DEG,
        model="GPR: Constant x Matern 3/2 + white noise, kernel fitted once per case and seed on training cells",
        python=platform.python_version(),
        packages={m: sys.modules[m].__version__ for m in ("numpy", "pandas", "sklearn", "scipy", "h5py")
                  if m in sys.modules and hasattr(sys.modules[m], "__version__")})
    (out / "config.json").write_text(json.dumps(config, indent=2))
    print(f"wrote {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out} ({len(runs)} runs, {config['seconds']} s)")
    return out


if __name__ == "__main__":
    import sklearn  # noqa: F401  (so its version lands in config.json)
    import scipy  # noqa: F401

    main()
