"""Validation beyond the reported benchmark: receiver footprint, other times, a quiet day, paired tests, calibration.

An outside review of the project asked for four checks before submission. Each is one part here.
  1. Receiver footprint. The benchmark lets a new receiver reveal every 1-degree cell within 536 km (30 deg
     elevation cutoff at the 350 km shell). A real receiver gets one pierce point per satellite in view, so that
     is optimistic. Here the planners still assume 536 km, but what the new receivers actually reveal changes:
     every cell within 274, 381, 536 or 782 km (cutoffs 50, 40, 30 and 20 deg), or only 50%, 25% or 10% of the
     cells within 536 km (the same random cells for every policy). The rule for which cells are lost when
     receivers are removed stays at 536 km. Benchmark cases, 75% of in-box receivers lost, k = 5, seeds 0-19.
  2. Other times and a quiet day. The same benchmark (75% lost, k = 5, seeds 0-19) every 3 hours on 11 May 2024
     (storm, Kp 9) and on 27 Dec 2024 (quiet, Kp at most 1.3), in Brazil and India: 32 conditions.
  3. Greedy against farthest point, paired by seed: Wilcoxon signed-rank tests with Holm correction and bootstrap
     95% intervals, on the reported benchmark plus 20 fresh seeds, on the 32 conditions of part 2 and on the
     footprints of part 1. Both are also tested against placing nothing. Also the time each policy takes.
  4. Over-confidence near the equatorial anomaly: 1-sigma and 2-sigma coverage on final-test cells by
     dip-latitude band, with all receivers and with 75% lost, at all 32 conditions; and whether rescaling the
     predicted sigma on the tuning cells (one factor, or one per band) restores honest coverage on the final-test
     cells. Dip latitude is IGRF at 350 km for 11 May 2024 on both days (it moves well under 0.1 deg in 7 months).

Writes docs/validation/: footprint_runs.csv, sweep_runs.csv, calibration.csv, paired_tests.csv, run_meta.json,
summary.md (generated; do not edit by hand) and run.log.

Run: python scripts/validation_check.py              (needs both days in data/raw/; about 10 minutes on 10 cores)
     python scripts/validation_check.py --quick      (2 seeds, 2 times: about a minute)
     python scripts/validation_check.py --parts 3 4  (recompute the tests and summary from the CSVs)
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")  # one BLAS thread per worker: the workers run side by side

import argparse  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402
import warnings  # noqa: E402
from concurrent.futures import ProcessPoolExecutor, as_completed  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
from functools import lru_cache  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import benchmark  # noqa: E402
import evaluation  # noqa: E402
import mapviz  # noqa: E402
import placement  # noqa: E402
import scripts.uncertainty_check as ucheck  # noqa: E402  (the module splits.load_cell_split reads the file from)
import splits  # noqa: E402
from model import GPR  # noqa: E402
from physics_check import dip_latitude  # noqa: E402

OUT = ROOT / "docs/validation"
REPORTED = ROOT / "docs/benchmark"
FRESH = ROOT / "docs/robustness/fresh_seeds_runs.csv"
RAW = ROOT / "data/raw"
DAYS = {
    "storm": dict(name="11 May 2024 (storm, Kp 9)", tec=RAW / "gps240511g.003.hdf5",
                  site=RAW / "site_20240511.002.h5", day=datetime(2024, 5, 11, tzinfo=timezone.utc)),
    "quiet": dict(name="27 Dec 2024 (quiet, Kp ≤ 1.3)", tec=RAW / "gps241227g.002.hdf5",
                  site=RAW / "site_20241227.001.h5", day=datetime(2024, 12, 27, tzinfo=timezone.utc)),
}
REGIONS = ("Brazil", "India")
HOURS = range(0, 24, 3)
REMOVAL, K = 0.75, 5
REFERENCE = f"{placement.VIEW_KM:.0f} km, every cell"
VARIANTS = {f"{placement.view_radius_km(e):.0f} km, every cell": (placement.view_radius_km(e), 1.0) for e in (50, 40, 30, 20)}
VARIANTS.update({f"{placement.VIEW_KM:.0f} km, {s:.0%} of cells": (placement.VIEW_KM, s) for s in (0.5, 0.25, 0.1)})
DIP_BANDS = [(0, 5, "within 5° of the magnetic equator"), (5, 20, "5–20° (anomaly crests)"), (20, 90, "20° or more")]
NAMES = {"none": "No new receivers", "random": "Random", "farthest_point": "Farthest point",
         "greedy_variance": "Greedy (uncertainty)"}
LOCAL_OFFSET_H = {"Brazil": -52.5 / 15, "India": 82.5 / 15}  # box-centre solar time
LOG = None


def log(msg: str = ""):
    print(msg, flush=True)
    if LOG:
        LOG.write(msg + "\n")
        LOG.flush()


def hhmm(step: int) -> str:
    return f"{step // 12:02d}:{5 * (step % 12):02d}"


def use_day(day: str):
    d = DAYS[day]
    ucheck.TEC_FILE, ucheck.DAY, benchmark.SITE_FILE = d["tec"], d["day"], d["site"]


@lru_cache(maxsize=None)
def dip_grid(region: str):
    (a, b), (c, d) = mapviz.BOXES[region]
    pad = ucheck.PAD_DEG
    lat, lon = np.arange(a - pad, b + pad + 1.0), np.arange(c - pad, d + pad + 1.0)
    return lat, lon, dip_latitude(lat, lon)


def dip_at(region: str, cells: pd.DataFrame) -> np.ndarray:
    lat, lon, grid = dip_grid(region)
    i = np.clip(np.rint(cells["lat"].to_numpy() - lat[0]).astype(int), 0, len(lat) - 1)
    j = np.clip(np.rint(cells["lon"].to_numpy() - lon[0]).astype(int), 0, len(lon) - 1)
    return grid[i, j]


def calibration(region, models, tune, test) -> list[dict]:
    """Coverage by dip band on final-test cells, raw and after rescaling sigma on the tuning cells."""
    rows = []
    d_tune, d_test = np.abs(dip_at(region, tune)), np.abs(dip_at(region, test))
    for setting, m in models.items():
        mt, st = m.predict(tune["lat"].to_numpy(), tune["lon"].to_numpy())
        me, se = m.predict(test["lat"].to_numpy(), test["lon"].to_numpy())
        zt, err = (tune["value"].to_numpy() - mt) / st, test["value"].to_numpy() - me
        ze = err / se
        s_all = float(np.quantile(np.abs(zt), 0.6827)) if len(zt) else 1.0
        for lo, hi, label in DIP_BANDS:
            bt, be = (d_tune >= lo) & (d_tune < hi), (d_test >= lo) & (d_test < hi)
            s_band = float(np.quantile(np.abs(zt[bt]), 0.6827)) if bt.sum() >= 10 else s_all
            z = np.abs(ze[be])
            rows.append(dict(setting=setting, band=label, n=int(be.sum()), n_tune=int(bt.sum()),
                             scale_global=s_all, scale_band=s_band, abs_err_sum=float(np.abs(err[be]).sum()),
                             sd_sum=float(se[be].sum()),
                             in1=int((z <= 1).sum()), in2=int((z <= 2).sum()),
                             in1_global=int((z <= s_all).sum()), in2_global=int((z <= 2 * s_all).sum()),
                             in1_band=int((z <= s_band).sum()), in2_band=int((z <= 2 * s_band).sum())))
    return rows


def task(kind: str, day: str, region: str, step: int, seed: int, variants: dict):
    """One condition and seed: fit, lose receivers, place with every policy, reveal under each variant, score."""
    warnings.filterwarnings("ignore")
    use_day(day)
    (a, b), (c, d) = mapviz.BOXES[region]
    lat_axis, lon_axis = np.arange(a, b + 1.0), np.arange(c, d + 1.0)
    receivers = benchmark.load_receivers(region)
    candidates = placement.candidate_cells(region)
    train, tune, test = splits.load_cell_split(region, step, seed, removal=0)
    base = GPR(lat0=(a + b) / 2).fit(train)  # kernel learned once, on training cells only (as benchmark.py)
    test_keys = set(zip(test["lat"].round().astype(int), test["lon"].round().astype(int)))
    cand = candidates[[(int(round(x)), int(round(y))) not in test_keys
                       for x, y in zip(candidates["lat"], candidates["lon"])]].reset_index(drop=True)
    in_box = mapviz.in_box(train, mapviz.BOXES[region]).to_numpy()
    removed = benchmark.lose_receivers(receivers, REMOVAL, seed)
    lost = np.zeros(len(train), dtype=bool)
    lost[in_box] = benchmark.lost_cells(train[in_box], receivers, removed)
    kept_train = train[~lost]
    pool = pd.concat([tune, train[lost]], ignore_index=True)  # what a new receiver could reveal
    model = base.refit_fixed(kept_train)
    post = placement.GridPosterior(model, lat_axis, lon_axis)
    existing = receivers.loc[~removed, ["lat", "lon"]].reset_index(drop=True)
    seen = np.random.default_rng([seed, 2026]).random(len(pool))  # thinned footprints: same cells for every policy
    tl, tn, tv = test["lat"].to_numpy(), test["lon"].to_numpy(), test["value"].to_numpy()
    full = evaluation.score(tv, *base.predict(tl, tn))
    common = dict(kind=kind, day=day, region=region, step=step, utc=hhmm(step), seed=seed, k=K, removal=REMOVAL,
                  receivers_in_box=int(receivers["in_box"].sum()), receivers_removed=int(removed.sum()),
                  n_train=len(kept_train), n_lost=int(lost.sum()), n_test=len(test), mae_all_receivers=full["mae"])
    runs = []
    for policy in placement.POLICIES:
        t0 = time.perf_counter()
        picks = placement.select_sites(policy, cand, existing, K, seed, model=post)
        secs = time.perf_counter() - t0
        if len(picks) and len(pool):
            dist = placement.haversine_km(pool["lat"].to_numpy()[:, None], pool["lon"].to_numpy()[:, None],
                                          picks["lat"].to_numpy()[None, :], picks["lon"].to_numpy()[None, :]).min(axis=1)
        else:
            dist = np.full(len(pool), np.inf)
        for name, (radius, share) in variants.items():
            got = (dist <= radius) & (seen < share)
            fitted = base.refit_fixed(pd.concat([kept_train, pool[got]], ignore_index=True)) if got.any() else model
            s = evaluation.score(tv, *fitted.predict(tl, tn))
            runs.append(dict(common, variant=name, policy=policy, n_revealed=int(got.sum()), mae=s["mae"],
                             rmse=s["rmse"], cov_1sigma=s["cov_1sigma"], cov_2sigma=s["cov_2sigma"], place_seconds=secs))
    calib = []
    if kind == "sweep":
        calib = [dict(day=day, region=region, step=step, utc=hhmm(step), seed=seed, **r)
                 for r in calibration(region, {"all receivers": base, "75% lost": model}, tune, test)]
    return runs, calib


def safe_task(*args):
    try:
        return (*task(*args), None)
    except Exception:
        return [], [], f"{args[:5]}: {traceback.format_exc(limit=3)}"


def run_all(specs, jobs: int, label: str):
    runs, calib, failed = [], [], []
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        futures = [ex.submit(safe_task, *s) for s in specs]
        for i, f in enumerate(as_completed(futures), 1):
            r, c, err = f.result()
            runs += r
            calib += c
            if err:
                failed.append(err)
                log(f"  FAILED {err}")
            if i % 40 == 0 or i == len(specs):
                log(f"  {label}: {i}/{len(specs)} case-seeds, {time.perf_counter() - t0:.0f} s")
    return pd.DataFrame(runs), pd.DataFrame(calib), failed


# ---------------------------------------------------------------- 3. paired tests
def holm(p) -> np.ndarray:
    p = np.asarray(p, dtype=float)
    out = np.full(len(p), np.nan)
    ok = np.flatnonzero(np.isfinite(p))
    order = ok[np.argsort(p[ok])]
    m, running = len(order), 0.0
    for i, j in enumerate(order):
        running = max(running, min(1.0, (m - i) * p[j]))
        out[j] = running
    return out


def wilcoxon_p(x) -> float:
    x = np.asarray(x, dtype=float)
    if len(x) < 2 or np.allclose(x, 0):
        return 1.0
    return float(stats.wilcoxon(x).pvalue)


def boot_ci(x, n: int = 10000) -> tuple[float, float]:
    x = np.asarray(x, dtype=float)
    means = x[np.random.default_rng(0).integers(0, len(x), (n, len(x)))].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


COMPARISONS = [("greedy_variance", "farthest_point"), ("greedy_variance", "none"), ("farthest_point", "none")]


def paired_tests(runs: pd.DataFrame, keys: list, family: str) -> pd.DataFrame:
    piv = runs.pivot_table(index=keys + ["seed"], columns="policy", values="mae").reset_index()
    rows = []
    for a, b in COMPARISONS:
        part = []
        for cond, g in piv.groupby(keys, sort=False):
            x = (g[a] - g[b]).dropna().to_numpy()
            lo, hi = boot_ci(x)
            part.append(dict(family=family, comparison=f"{NAMES[a]} − {NAMES[b]}",
                             condition=" · ".join(str(v) for v in (cond if isinstance(cond, tuple) else (cond,))),
                             n=len(x), mean_diff=x.mean(), ci_low=lo, ci_high=hi, a_better_share=(x < 0).mean(),
                             p=wilcoxon_p(x)))
        part = pd.DataFrame(part)
        part["p_holm"] = holm(part["p"])
        rows.append(part)
    return pd.concat(rows, ignore_index=True)


def verdict(r) -> str:
    if r["p_holm"] < 0.05:
        return "first lower" if r["mean_diff"] < 0 else "first higher"
    return "no difference shown"


def check_tests(foot: pd.DataFrame, sweep: pd.DataFrame) -> pd.DataFrame:
    reported = pd.concat([pd.read_csv(REPORTED / "runs.csv"), pd.read_csv(FRESH)], ignore_index=True)
    reported = reported.assign(removed=(100 * reported["removal"]).round().astype(int).astype(str) + "% lost",
                               budget="k = " + reported["k"].astype(str))
    sweep = sweep[sweep["variant"] == REFERENCE].assign(when=lambda d: d["day"] + " " + d["utc"] + " UTC")
    foot = foot.assign(case=foot["region"] + " " + foot["utc"] + " UTC")
    tests = pd.concat([
        paired_tests(reported, ["case", "budget", "removed"], "reported benchmark (seeds 0-39 at k = 5, 0-19 at k = 10)"),
        paired_tests(sweep, ["region", "when"], "32 conditions: 2 days x 2 regions x 8 times (seeds 0-19)"),
        paired_tests(foot, ["case", "variant"], "footprints (seeds 0-19)")], ignore_index=True)
    tests["verdict"] = tests.apply(verdict, axis=1)
    return tests


# ---------------------------------------------------------------- summary
def md_table(df: pd.DataFrame) -> str:
    def fmt(v):
        if v is None or (isinstance(v, (float, np.floating)) and np.isnan(v)):
            return ""
        if isinstance(v, (int, np.integer)):
            return str(v)
        return f"{v:.2f}" if isinstance(v, (float, np.floating)) else str(v)
    head = "| " + " | ".join(df.columns) + " |\n|" + "---|" * len(df.columns) + "\n"
    return head + "".join("| " + " | ".join(fmt(v) for v in r) + " |\n" for r in df.itertuples(index=False))


def pct(v) -> str:
    return "" if pd.isna(v) else f"{100 * v:.0f}%"


def change_cell(r) -> str:
    """'-0.16 (93%)': change in MAE against none, and the share of the lost error won back when there was one."""
    back = pct(r["won_back"])
    return f"{r['change']:+.2f}".replace("-", "−") + (f" ({back})" if back else "")


DAY_LABEL = {"storm": "Storm, 11 May 2024", "quiet": "Quiet, 27 Dec 2024"}


def policy_table(runs: pd.DataFrame, by: list) -> pd.DataFrame:
    """Mean MAE per policy and condition, the change against none and the share of the lost error won back."""
    m = runs.groupby(by + ["policy"])[["mae", "cov_1sigma"]].mean().reset_index()
    none = m[m["policy"] == "none"].set_index(by)["mae"].rename("mae_none")
    full = runs.groupby(by)["mae_all_receivers"].mean().rename("mae_full")
    m = m.join(none, on=by).join(full, on=by)
    lost = m["mae_none"] - m["mae_full"]
    m["won_back"] = np.where(lost >= 0.05, (m["mae_none"] - m["mae"]) / lost.where(lost >= 0.05), np.nan)
    m["change"] = m["mae"] - m["mae_none"]
    return m


def summary(foot, sweep, calib, tests, seconds, failed) -> str:
    L = ["<!-- generated by scripts/validation_check.py; do not edit by hand -->",
         "# Validation beyond the reported benchmark", "",
         f"75% of the receivers inside the box lost, k = {K} new receivers, seeds 0–19 unless stated. "
         f"Run time {seconds / 60:.1f} min, {len(failed)} failed case-seeds.", ""]

    # 1. footprint
    L += ["## 1. Receiver footprint", "",
          "The planners always assume a new receiver sees every cell within 536 km. Here the new receivers actually "
          "reveal less (or more). Change in MAE (TECU) against placing nothing, mean over 20 seeds (negative = better); "
          "in brackets the share of the error lost with the receivers that is won back (left out when under 0.05 "
          "TECU was lost).", ""]
    t = policy_table(foot, ["region", "utc", "variant"])
    t = t[t["policy"] != "none"]
    order = list(VARIANTS)
    rows = []
    for (region, utc), g in t.groupby(["region", "utc"], sort=False):
        for v in order:
            r = g[g["variant"] == v].set_index("policy")
            if r.empty:
                continue
            rows.append({"Case": f"{region} {utc} UTC", "New receiver reveals": v,
                         **{f"{NAMES[p]}": change_cell(r.loc[p])
                            for p in ("random", "farthest_point", "greedy_variance") if p in r.index}})
    L += [md_table(pd.DataFrame(rows)), ""]
    ref = foot[foot["variant"] == REFERENCE]
    rep = pd.read_csv(REPORTED / "runs.csv")
    rep = rep[(rep["removal"] == REMOVAL) & (rep["k"] == K)]
    j = ref.assign(case_step=ref["step"]).merge(rep, on=["region", "step", "policy", "seed"], suffixes=("", "_rep"))
    if len(j):
        L += [f"Check: the {REFERENCE} rows reproduce the reported benchmark runs "
              f"({len(j)} matched, largest MAE difference {np.abs(j['mae'] - j['mae_rep']).max():.1e} TECU).", ""]

    # 2. sweep
    L += ["## 2. Other times and a quiet day", "",
          "Change in MAE (TECU) against placing nothing, mean over 20 seeds, at every 3 hours; in brackets the share "
          "of the error lost with the receivers that is won back (left out when under 0.05 TECU was lost). "
          "Storm: 11 May 2024, Kp 9. Quiet: 27 Dec 2024, Kp at most 1.3.", ""]
    s = sweep[sweep["variant"] == REFERENCE]
    t = policy_table(s, ["day", "region", "utc"])
    rows = []
    for (day, region, utc), g in t.groupby(["day", "region", "utc"], sort=False):
        r = g.set_index("policy")
        lt = (int(utc[:2]) + int(utc[3:]) / 60 + LOCAL_OFFSET_H[region]) % 24
        best = r.drop("none")["mae"].idxmin()
        rows.append({"Day": DAY_LABEL.get(day, day), "Region": region, "UTC": utc, "Local": f"{int(lt):02d}h",
                     "Error lost (TECU)": r.loc["none", "mae_none"] - r.loc["none", "mae_full"],
                     **{NAMES[p]: change_cell(r.loc[p])
                        for p in ("random", "farthest_point", "greedy_variance")},
                     "Lowest MAE": NAMES[best].split(" (")[0]})
    L += [md_table(pd.DataFrame(rows)), ""]
    cond = t[t["policy"] != "none"].pivot_table(index=["day", "region", "utc"], columns="policy", values="change")
    L += [f"Conditions where each policy beats placing nothing on average (of {len(cond)}): "
          + ", ".join(f"{NAMES[p]} {int((cond[p] < 0).sum())}" for p in ("random", "farthest_point", "greedy_variance"))
          + ". Lowest MAE of the three: "
          + ", ".join(f"{NAMES[p]} {int((cond.idxmin(axis=1) == p).sum())}"
                      for p in ("random", "farthest_point", "greedy_variance")) + ".", ""]

    # 3. tests
    L += ["## 3. Greedy against farthest point, paired by seed", "",
          "Wilcoxon signed-rank test on the per-seed MAE differences, Holm-corrected within each family and "
          "comparison; 95% bootstrap interval of the mean difference. 'First lower' means the first policy has the "
          "lower error after correction.", ""]
    for fam, g in tests.groupby("family", sort=False):
        L += [f"**{fam}**", ""]
        agg = g.groupby("comparison", sort=False).agg(
            conditions=("condition", "size"), first_lower_on_average=("mean_diff", lambda x: int((x < 0).sum())),
            significant_first_lower=("verdict", lambda x: int((x == "first lower").sum())),
            significant_first_higher=("verdict", lambda x: int((x == "first higher").sum())),
            median_diff=("mean_diff", "median")).reset_index()
        L += [md_table(agg), ""]
    gf = tests[tests["comparison"] == f"{NAMES['greedy_variance']} − {NAMES['farthest_point']}"]
    show = gf[gf["family"].str.startswith("reported")][["condition", "n", "mean_diff", "ci_low", "ci_high",
                                                         "a_better_share", "p", "p_holm", "verdict"]]
    L += ["Greedy − farthest point on the reported benchmark, every case:", "", md_table(show), ""]
    across = gf[gf["family"].str.startswith("32")]["mean_diff"].to_numpy()
    if len(across) > 1:
        L += [f"Across the 32 conditions as units, greedy's mean difference from farthest point is below zero in "
              f"{int((across < 0).sum())} of {len(across)} (Wilcoxon over conditions p = {wilcoxon_p(across):.3f}, "
              f"median {np.median(across):+.3f} TECU).", ""]
    secs = sweep[sweep["variant"] == REFERENCE].groupby("policy")["place_seconds"].mean()
    L += ["Time to choose 5 sites (mean per run, one CPU core): "
          + ", ".join(f"{NAMES[p]} {secs[p]:.3f} s" for p in ("random", "farthest_point", "greedy_variance")
                      if p in secs) + ".", ""]

    # 4. calibration
    L += ["## 4. Calibration near the equatorial anomaly", "",
          "Share of final-test cells whose truth lies within 1σ (nominal 68%) and 2σ (95%), pooled over seeds and "
          "the 8 times of each day. 'Rescaled' multiplies σ by the factor that puts 68% of the tuning cells within "
          "1σ (one factor for the whole box, or one per band). Tuning cells are never final-test cells.", ""]
    c = calib.groupby(["setting", "day", "region", "band"], sort=False)[
        ["n", "in1", "in2", "in1_global", "in2_global", "in1_band", "in2_band", "abs_err_sum", "sd_sum"]].sum()
    c = c.reset_index()
    tab = pd.DataFrame({"Setting": c["setting"], "Day": c["day"].map(DAY_LABEL), "Region": c["region"], "Dip band": c["band"],
                        "Cells": c["n"], "MAE": c["abs_err_sum"] / c["n"], "Mean σ": c["sd_sum"] / c["n"],
                        "Within 1σ": (c["in1"] / c["n"]).map(pct), "Within 2σ": (c["in2"] / c["n"]).map(pct),
                        "1σ, one factor": (c["in1_global"] / c["n"]).map(pct),
                        "1σ, per band": (c["in1_band"] / c["n"]).map(pct),
                        "2σ, per band": (c["in2_band"] / c["n"]).map(pct)})
    L += [md_table(tab), ""]
    crest = calib[(calib["band"] == DIP_BANDS[1][2]) & (calib["setting"] == "all receivers")]
    by_t = crest.groupby(["day", "region", "utc"])[["n", "in1"]].sum()
    by_t["cov"] = by_t["in1"] / by_t["n"]
    low = by_t[(by_t["cov"] < 0.6) & (by_t["n"] >= 50)]
    L += [f"Times where the crest band (5–20° dip) has under 60% within 1σ with all receivers: {len(low)} of "
          f"{len(by_t)}" + (": " + ", ".join(f"{d} {r} {u}" for d, r, u in low.index) if len(low) else "") + ".", ""]
    if failed:
        L += ["## Failures", ""] + [f"- `{f.splitlines()[0]}`" for f in failed] + [""]
    return "\n".join(L)


def main(argv=None):
    global LOG
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quick", action="store_true", help="2 seeds and 2 times")
    ap.add_argument("--parts", type=int, nargs="+", default=[1, 2, 3, 4], help="1 footprint, 2 sweep, 3 tests, 4 summary")
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args(argv)
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    LOG = open(out / "run.log", "a" if set(args.parts) != {1, 2, 3, 4} else "w")
    missing = [p.name for d in DAYS.values() for p in (d["tec"], d["site"]) if not p.is_file()]
    if missing and ({1, 2} & set(args.parts)):
        sys.exit("Missing data files in data/raw/: " + ", ".join(missing) + ". See the README section 'Data and provenance'.")
    seeds = range(2) if args.quick else range(20)
    hours = (0, 12) if args.quick else HOURS
    t0 = time.perf_counter()
    log(f"validation_check {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC, parts {args.parts}, {args.jobs} workers")
    failed = []
    if 1 in args.parts:
        specs = [("footprint", "storm", region, step, seed, VARIANTS) for _, region, step in benchmark.CASES for seed in seeds]
        foot, _, f = run_all(specs, args.jobs, "1 footprint")
        failed += f
        foot.to_csv(out / "footprint_runs.csv", index=False, float_format="%.6g")
    foot = pd.read_csv(out / "footprint_runs.csv")
    if 2 in args.parts:
        specs = [("sweep", day, region, 12 * h, seed, {REFERENCE: VARIANTS[REFERENCE]})
                 for day in DAYS for region in REGIONS for h in hours for seed in seeds]
        sweep, calib, f = run_all(specs, args.jobs, "2 sweep")
        failed += f
        sweep.to_csv(out / "sweep_runs.csv", index=False, float_format="%.6g")
        calib.to_csv(out / "calibration.csv", index=False, float_format="%.6g")
    sweep, calib = pd.read_csv(out / "sweep_runs.csv"), pd.read_csv(out / "calibration.csv")
    sweep["utc"], calib["utc"] = sweep["step"].map(hhmm), calib["step"].map(hhmm)
    foot["utc"] = foot["step"].map(hhmm)
    if 3 in args.parts or not (out / "paired_tests.csv").exists():
        tests = check_tests(foot, sweep)
        tests.to_csv(out / "paired_tests.csv", index=False, float_format="%.6g")
    tests = pd.read_csv(out / "paired_tests.csv")
    meta = out / "run_meta.json"
    if {1, 2} & set(args.parts):  # the run time and failures of the simulation parts, kept for later summaries
        meta.write_text(json.dumps(dict(seconds=round(time.perf_counter() - t0, 1), failed=failed), indent=2))
    m = json.loads(meta.read_text()) if meta.exists() else dict(seconds=time.perf_counter() - t0, failed=failed)
    seconds = m["seconds"]
    (out / "summary.md").write_text(summary(foot, sweep, calib, tests, seconds, m["failed"]))
    log(f"wrote {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out} in {seconds:.0f} s, {len(failed)} failed")


if __name__ == "__main__":
    main()
