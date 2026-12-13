"""Audit of the benchmark run (#34): leakage, failure cases, calibration by magnetic latitude, greedy shortcut.

Reads the committed run in docs/benchmark/ (runs.csv, selected_sites.csv), recomputes the splits and models
it needs, and writes docs/audit/:
  leakage.csv                       overlaps between training, tuning and final-test cells; sites on test cells
  failures.csv                      per case, k and policy: how often new receivers made the error worse, and by how much
  failure_traits.csv                what failing runs have in common (cells revealed, test cells in view, island picks)
  calibration_by_dip_latitude.csv   1-sigma / 2-sigma coverage on final-test cells by magnetic-latitude band
  greedy_shortlist.csv              greedy (scores 60 candidates per step) against scoring every candidate
  summary.md                        the numbers above as tables (generated; do not edit by hand)

Run: python scripts/audit_check.py   (needs data/raw/; a few minutes)
     python scripts/audit_check.py --seeds 1   (quick check)
"""
import argparse
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import benchmark  # noqa: E402
import mapviz  # noqa: E402
import placement  # noqa: E402
import splits  # noqa: E402
from model import GPR  # noqa: E402
from physics_check import dip_latitude  # noqa: E402

RUN = ROOT / "docs/benchmark"
OUT = ROOT / "docs/audit"
SHORTLIST_SEEDS = range(3)
SHORTLIST_REMOVAL = 0.75
DIP_BANDS = [(0, 5, "within 5° of the magnetic equator"), (5, 20, "5–20° dip latitude (anomaly crests)"),
             (20, 90, "20° or more dip latitude")]


def keys(df: pd.DataFrame) -> set:
    return set(zip(df["lat"].round().astype(int), df["lon"].round().astype(int)))


def setup(region: str, step: int, seed: int):
    """What benchmark.run_case builds for one case and seed, before any receivers are removed."""
    (a, b), (c, d) = mapviz.BOXES[region]
    train, tune, test = splits.load_cell_split(region, step, seed, removal=0)
    base = GPR(lat0=(a + b) / 2).fit(train)
    return dict(train=train, tune=tune, test=test, base=base, lat=np.arange(a, b + 1.0), lon=np.arange(c, d + 1.0),
                in_box=mapviz.in_box(train, mapviz.BOXES[region]).to_numpy())


def after_removal(s: dict, receivers: pd.DataFrame, removal: float, seed: int):
    removed = benchmark.lose_receivers(receivers, removal, seed)
    lost = np.zeros(len(s["train"]), dtype=bool)
    lost[s["in_box"]] = benchmark.lost_cells(s["train"][s["in_box"]], receivers, removed)
    pool = pd.concat([s["tune"], s["train"][lost]], ignore_index=True)
    return removed, s["train"][~lost], pool


def greedy_every_candidate(post: placement.GridPosterior, cand: pd.DataFrame, k: int) -> pd.DataFrame:
    """The greedy policy without its 60-candidate shortlist: every candidate is scored exactly at every step."""
    P, noise = post.cov.copy(), post.noise_var
    cand = cand.drop_duplicates(["lat", "lon"]).reset_index(drop=True)
    foot = [post.footprint(a, b) for a, b in zip(cand["lat"], cand["lon"])]
    covered = np.zeros(P.shape[0], dtype=bool)
    order = []
    for _ in range(k):
        best = None
        for c, F in enumerate(foot):
            F = F[~covered[F]]
            if not F.size:
                continue
            cross = P[:, F]
            solved = np.linalg.solve(P[np.ix_(F, F)] + noise * np.eye(F.size), cross.T)
            gain = np.einsum("gs,sg->", cross, solved)
            if best is None or gain > best[0]:
                best = (gain, c, cross, solved, F)
        if best is None:
            break
        _, c, cross, solved, F = best
        P -= cross @ solved
        covered[F] = True
        order.append(c)
    return cand.iloc[order].reset_index(drop=True)


def md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    rows = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        rows.append("| " + " | ".join(
            (str(int(v)) if float(v).is_integer() else f"{v:.3g}") if isinstance(v, (float, np.floating)) else str(v)
            for v in r) + " |")
    return "\n".join(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seeds", type=int, default=None, help="only the first n seeds of the run (default: all)")
    args = ap.parse_args(argv)
    missing = [f for f in ("gps240511g.003.hdf5", "site_20240511.002.h5") if not (ROOT / "data/raw" / f).is_file()]
    if missing:
        sys.exit("Missing data files in data/raw/: " + ", ".join(missing) + ". See the README section 'Data and provenance'.")
    warnings.filterwarnings("ignore", message=".*close to the specified")  # length scale at its bound (India)
    t_start = time.perf_counter()
    run_id = (RUN / "RUN_ID").read_text().strip()
    runs = pd.read_csv(RUN / "runs.csv")
    sites = pd.read_csv(RUN / "selected_sites.csv")
    seeds = sorted(runs["seed"].unique())[:args.seeds]
    runs = runs[runs["seed"].isin(seeds)]
    OUT.mkdir(parents=True, exist_ok=True)

    leak, traits, calib, shortlist = [], [], [], []
    for name, region, step in benchmark.CASES:
        receivers = benchmark.load_receivers(region)
        candidates = placement.candidate_cells(region)
        islands = keys(candidates[candidates["island"] != ""])
        (a, b), (c, d) = mapviz.BOXES[region]
        lat_axis, lon_axis = np.arange(a, b + 1.0), np.arange(c, d + 1.0)
        dip = pd.DataFrame({"lat": np.repeat(lat_axis, len(lon_axis)), "lon": np.tile(lon_axis, len(lat_axis)),
                            "dip": dip_latitude(lat_axis, lon_axis).ravel()})
        for seed in seeds:
            s = setup(region, step, seed)
            test_keys = keys(s["test"])
            # 1. Leakage
            case_sites = sites[(sites["case"] == name) & (sites["seed"] == seed)]
            pool_on_test = max(len(keys(after_removal(s, receivers, r, seed)[2]) & test_keys) for r in benchmark.REMOVALS)
            leak.append(dict(case=name, seed=seed, train_test=len(keys(s["train"]) & test_keys),
                             tune_test=len(keys(s["tune"]) & test_keys), train_tune=len(keys(s["train"]) & keys(s["tune"])),
                             sites_on_test=len(keys(case_sites) & test_keys), revealable_on_test=pool_on_test))
            # 2. Traits of each placing run: test cells in view of the new receivers, island picks
            for (removal, k, policy), p in case_sites.groupby(["removal", "k", "policy"]):
                in_view = benchmark.within(s["test"]["lat"], s["test"]["lon"], p["lat"], p["lon"], placement.VIEW_KM).any(axis=1)
                traits.append(dict(case=name, seed=seed, removal=removal, k=k, policy=policy,
                                   test_in_view=float(in_view.mean()), island_picks=len(keys(p) & islands) / len(p)))
            # 3. Calibration by magnetic latitude: the base model (all receivers, no new ones) on the final-test cells
            mean, std = s["base"].predict(s["test"]["lat"].to_numpy(), s["test"]["lon"].to_numpy())
            t = s["test"].assign(z=(s["test"]["value"].to_numpy() - mean) / std, err=np.abs(s["test"]["value"].to_numpy() - mean))
            t = t.merge(dip, on=["lat", "lon"], how="left")
            for lo, hi, label in DIP_BANDS:
                band = t[(t["dip"].abs() >= lo) & (t["dip"].abs() < hi)]
                calib.append(dict(case=name, seed=seed, band=label, n=len(band), mae=band["err"].mean(),
                                  within_1sigma=(band["z"].abs() <= 1).mean(), within_2sigma=(band["z"].abs() <= 2).mean()))
            # 4. Greedy shortlist against every candidate, on the benchmark's own state at 75% removal
            if seed in SHORTLIST_SEEDS:
                _, kept, _ = after_removal(s, receivers, SHORTLIST_REMOVAL, seed)
                post = placement.GridPosterior(s["base"].refit_fixed(kept), lat_axis, lon_axis)
                cand = candidates[[(int(round(x)), int(round(y))) not in test_keys
                                   for x, y in zip(candidates["lat"], candidates["lon"])]].reset_index(drop=True)
                kmax = max(runs["k"])
                fast = placement.select_sites("greedy_variance", cand, None, kmax, seed, model=post)
                full = greedy_every_candidate(post, cand, kmax)
                for k in sorted(runs["k"].unique()):
                    f, e = fast.head(k), full.head(k)
                    shortlist.append(dict(case=name, seed=seed, k=k, before=post.reducible_std().mean(),
                                          shortlist=post.after_receivers(f["lat"], f["lon"]).mean(),
                                          every_candidate=post.after_receivers(e["lat"], e["lon"]).mean(),
                                          same_picks=len(keys(f) & keys(e))))
            print(f"{name} seed {seed} done ({time.perf_counter() - t_start:.0f} s)", flush=True)

    leak, traits = pd.DataFrame(leak), pd.DataFrame(traits)
    calib, shortlist = pd.DataFrame(calib), pd.DataFrame(shortlist)

    # Failures: paired by seed against placing nothing
    key = ["case", "removal", "k", "seed"]
    ref = runs[runs["policy"] == "none"].set_index(key)["mae"].rename("mae_none")
    r = runs[runs["policy"] != "none"].join(ref, on=key)
    r["d_mae"] = r["mae"] - r["mae_none"]
    r = r.merge(traits, on=key + ["policy"], how="left")
    r["outcome"] = np.select([r["n_revealed"] == 0, r["d_mae"] > 0], ["revealed nothing", "worse"], "better")
    g = r.groupby(["case", "k", "policy"], sort=False)
    failures = pd.DataFrame({
        "runs": g.size(), "worse_share": g["d_mae"].apply(lambda x: (x > 0).mean()),
        "revealed_nothing_share": g["n_revealed"].apply(lambda x: (x == 0).mean()),
        "mean_worsening_tecu": g["d_mae"].apply(lambda x: x[x > 0].mean() if (x > 0).any() else 0.0),
        "worst_tecu": g["d_mae"].max()}).reset_index()
    failure_traits = r.groupby(["policy", "outcome"]).agg(
        runs=("d_mae", "size"), mean_d_mae=("d_mae", "mean"), cells_revealed=("n_revealed", "mean"),
        test_cells_in_view=("test_in_view", "mean"), island_picks=("island_picks", "mean")).reset_index()
    calib_summary = calib.groupby(["case", "band"], sort=False).apply(
        lambda x: pd.Series({"test_cells": int(x["n"].sum()), "mae": np.average(x["mae"].fillna(0), weights=x["n"]) if x["n"].sum() else np.nan,
                             "within_1sigma": np.average(x["within_1sigma"].fillna(0), weights=x["n"]) if x["n"].sum() else np.nan,
                             "within_2sigma": np.average(x["within_2sigma"].fillna(0), weights=x["n"]) if x["n"].sum() else np.nan}),
        include_groups=False).reset_index()

    leak.to_csv(OUT / "leakage.csv", index=False)
    failures.to_csv(OUT / "failures.csv", index=False, float_format="%.4f")
    failure_traits.to_csv(OUT / "failure_traits.csv", index=False, float_format="%.4f")
    calib.to_csv(OUT / "calibration_by_dip_latitude.csv", index=False, float_format="%.4f")
    shortlist.to_csv(OUT / "greedy_shortlist.csv", index=False, float_format="%.4f")

    lk = leak[["train_test", "tune_test", "train_tune", "sites_on_test", "revealable_on_test"]].sum()
    sl = shortlist.assign(gap=shortlist["shortlist"] - shortlist["every_candidate"])
    summary = [
        f"<!-- generated by scripts/audit_check.py from benchmark run {run_id}; do not edit by hand -->",
        f"# Benchmark audit, run `{run_id}`", "",
        f"## 1. Leakage ({len(leak)} case-seed splits)", "",
        "Cells shared between splits, sites placed on final-test cells, and final-test cells a new receiver could "
        "reveal, summed over every case, seed and removal level (all should be 0):", "",
        md_table(lk.rename("count").reset_index().rename(columns={"index": "check"})), "",
        "## 2. When new receivers made the error worse", "",
        f"Paired by seed against placing nothing, over all removal levels ({int(failures['runs'].iloc[0])} runs per row). "
        "'Revealed nothing' means no held-out cell was within 536 km of the new receivers, so the map did not change.", "",
        md_table(failures), "",
        "What the runs in each outcome have in common (means):", "",
        md_table(failure_traits), "",
        "## 3. Calibration by magnetic latitude", "",
        "Base model (all receivers, no new ones) on the final-test cells, pooled over seeds. Nominal: 68% within 1σ, "
        "95% within 2σ.", "",
        md_table(calib_summary), "",
        f"## 4. Greedy shortlist ({SHORTLIST_REMOVAL:.0%} removed, seeds {SHORTLIST_SEEDS.start}–{SHORTLIST_SEEDS.stop - 1})", "",
        "Mean reducible uncertainty in the box (TECU) after the picks: greedy as used (60 candidates scored per step) "
        "against scoring every candidate.", "",
        md_table(sl[["case", "seed", "k", "before", "shortlist", "every_candidate", "gap", "same_picks"]]), "",
        f"_Runtime {time.perf_counter() - t_start:.0f} s._", ""]
    (OUT / "summary.md").write_text("\n".join(summary))
    print(f"wrote {OUT.relative_to(ROOT)}/ ({time.perf_counter() - t_start:.0f} s)")


if __name__ == "__main__":
    main()
