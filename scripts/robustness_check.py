"""Robustness checks (#36): does everything run, without errors, beyond the settings we report?

Three checks, each logged to docs/robustness/run.log:
  1. The model at every hour of 11 May 2024 in both regions (and at the benchmark times): fit, map and
     placement posterior, with checks for failed fits, non-finite values and length scales stuck at a bound.
  2. The app itself (driven by Streamlit's AppTest) for every share of receivers lost, several seeds,
     every placement policy, budgets 1 and 10, every map layer and several times of day.
  3. The benchmark on 20 fresh seeds (20-39) that the reported run never used, compared with seeds 0-19.

Writes docs/robustness/: model_by_hour.csv, app_sweep.csv, fresh_seeds_runs.csv, fresh_seeds_vs_reported.csv,
summary.md (generated; do not edit by hand) and run.log.

Run: python scripts/robustness_check.py           (needs data/raw/; about 15 minutes)
     python scripts/robustness_check.py --quick   (a few minutes)
"""
import argparse
import re
import sys
import time
import traceback
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import benchmark  # noqa: E402
import benchmark_figure  # noqa: E402
import placement  # noqa: E402
import uncertainty  # noqa: E402
from model import GPR  # noqa: E402

OUT = ROOT / "docs/robustness"
REPORTED = ROOT / "docs/benchmark"
LENGTH_BOUNDS = (200.0, 2000.0)  # km, from model._kernel()
LOG = None


def log(msg: str = ""):
    print(msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def hhmm(step: int) -> str:
    return f"{step // 12:02d}:{5 * (step % 12):02d}"


# ---------------------------------------------------------------- 1. the model across the day
def model_at(region: str, step: int) -> dict:
    row = dict(region=region, step=step, utc=hhmm(step))
    t0 = time.perf_counter()
    try:
        lat, lon, cube, sites, obs = uncertainty.load_inputs(region, step)
        inbox = obs["lat"].between(lat.min(), lat.max()) & obs["lon"].between(lon.min(), lon.max())
        row.update(n_obs=len(obs), n_obs_in_box=int(inbox.sum()))
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            model = GPR(lat0=float(lat.mean())).fit(obs)
        ds = uncertainty.build_snapshot(model, lat, lon, cube, sites, step=step)
        post = placement.GridPosterior(model, lat, lon)
        red = post.reducible_std()
        ls = np.atleast_1d(model.gp.kernel_.k1.k2.length_scale)
        row.update(
            ok=True, error="",
            noise_sd=model.noise_sd, length_ns_km=float(ls[0]), length_ew_km=float(ls[-1]),
            length_at_bound=bool(np.any(np.isclose(ls, LENGTH_BOUNDS[0], rtol=1e-3))
                                 or np.any(np.isclose(ls, LENGTH_BOUNDS[1], rtol=1e-3))),
            fit_warnings=len(caught),
            finite=bool(np.isfinite(ds["mean"].values).all() and np.isfinite(ds["std"].values).all()
                        and np.isfinite(red).all()),
            mean_tecu=float(np.nanmean(ds["mean"].values)), reducible_std_mean=float(red.mean()),
            coverage_share=float(ds["coverage"].values.mean()))
    except Exception as e:  # record and carry on: the point is to find what breaks
        row.update(ok=False, error=f"{type(e).__name__}: {e}")
        log(traceback.format_exc())
    row["seconds"] = time.perf_counter() - t0
    return row


def check_model(steps) -> pd.DataFrame:
    rows = []
    for region in ("Brazil", "India"):
        for step in steps:
            r = model_at(region, step)
            rows.append(r)
            log(f"  model {region} {r['utc']}: " + (
                f"{r['n_obs_in_box']} cells in box, noise {r['noise_sd']:.2f} TECU, length scales "
                f"{r['length_ns_km']:.0f} / {r['length_ew_km']:.0f} km{' (at a bound)' if r['length_at_bound'] else ''}"
                f", {r['seconds']:.1f} s" if r["ok"] else f"FAILED {r['error']}"))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- 2. the app
def number(text: str) -> float:
    m = re.search(r"-?\d+(\.\d+)?", str(text).replace("−", "-"))
    return float(m.group()) if m else np.nan


def check_app(shares, seeds, ks, extra_steps) -> pd.DataFrame:
    from streamlit.testing.v1 import AppTest

    def pick(widgets, label):
        return next(w for w in widgets if w.label == label)

    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=900).run()
    rows = []

    def record(**setting):
        t0 = time.perf_counter()
        at.run()
        errors = [str(e.value) for e in at.exception] + [str(e.value) for e in at.error]
        metrics = {m.label: m.value for m in at.metric}
        values = [number(v) for v in metrics.values()]
        ok = not errors and len(values) >= 4 and all(np.isfinite(values))
        rows.append(dict(setting, ok=ok, error=" | ".join(errors)[:300], seconds=time.perf_counter() - t0,
                         receivers_in_box=number(metrics.get("Receivers in box")),
                         uncertainty_now=number(metrics.get("Mean uncertainty now")),
                         uncertainty_after=number(next((v for k, v in metrics.items() if k.startswith("With ")), "")),
                         lost_cells_scored=number(metrics.get("Lost cells scored", "")),
                         mae_lost=number(metrics.get("Error (MAE / RMSE)", ""))))
        r = rows[-1]
        log(f"  app {setting}: {'ok' if ok else 'FAILED ' + r['error']} ({r['seconds']:.1f} s)")

    for region in ("Brazil", "India"):
        pick(at.radio, "Region").set_value(region)
        pick(at.radio, "Map layer").set_value("Estimate")
        for share in shares:
            for seed in seeds:
                pick(at.select_slider, "Receivers lost inside the box").set_value(share)
                pick(at.number_input, "Seed").set_value(seed)
                for policy in [p for p in placement.POLICIES if p != "none"]:
                    for k in ks:
                        pick(at.selectbox, "Placement policy").set_value(policy)
                        pick(at.slider, "Budget: new receivers (k)").set_value(k)
                        record(region=region, utc="default", share=share, seed=seed, policy=policy, k=k,
                               layer="Estimate")
        pick(at.selectbox, "Placement policy").set_value("farthest_point")
        pick(at.slider, "Budget: new receivers (k)").set_value(5)
        pick(at.number_input, "Seed").set_value(0)
        pick(at.select_slider, "Receivers lost inside the box").set_value(max(shares))
        for layer in ("Estimate", "Uncertainty", "Coverage", "Blind-spot score"):
            pick(at.radio, "Map layer").set_value(layer)
            pick(at.checkbox, "Map uncertainty after adding them").set_value(layer == "Uncertainty")
            record(region=region, utc="default", share=max(shares), seed=0, policy="farthest_point", k=5, layer=layer)
        pick(at.radio, "Map layer").set_value("Estimate")
        pick(at.select_slider, "Receivers lost inside the box").set_value(50)
        for step in extra_steps:
            next(w for w in at.select_slider if w.label.startswith("Time on")).set_value(hhmm(step))
            record(region=region, utc=hhmm(step), share=50, seed=0, policy="farthest_point", k=5, layer="Estimate")
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- 3. the benchmark on fresh seeds
def check_fresh_seeds(seeds, k: int = 5) -> tuple[pd.DataFrame, pd.DataFrame]:
    runs = []
    for name, region, step in benchmark.CASES:
        t0 = time.perf_counter()
        r, _ = benchmark.run_case(name, region, step, seeds, ks=(k,))
        runs += r
        log(f"  benchmark {name}, seeds {seeds.start}-{seeds.stop - 1}: {len(r)} runs in {time.perf_counter() - t0:.0f} s")
    runs = pd.DataFrame(runs)
    fresh = benchmark.summarize(runs)
    reported = pd.read_csv(REPORTED / "metrics.csv")
    n_reported = pd.read_csv(REPORTED / "runs.csv")["seed"].nunique()
    rows = []
    for name, _, _ in benchmark.CASES:
        for policy in [p for p in placement.POLICIES if p != "none"]:
            row = dict(case=name, k=k, removal=0.75, policy=policy)
            for tag, m, n in (("reported", reported, n_reported), ("fresh", fresh, len(seeds))):
                d = m[(m["case"] == name) & (m["k"] == k) & (m["removal"] == 0.75) & (m["policy"] == policy)].iloc[0]
                row[f"{tag}_seeds"] = n
                row[f"{tag}_mae"] = d["mae_mean"]
                row[f"{tag}_change_vs_none"] = d["mae_vs_none"]
                row[f"{tag}_ci95"] = 1.96 * d["mae_vs_none_sd"] / np.sqrt(n)
                row[f"{tag}_won_back"] = benchmark_figure.recovery(m, name, k, policy, 0.75)
                row[f"{tag}_beats_none_share"] = d["beats_none_share"]
                s = m[(m["case"] == name) & (m["k"] == k) & (m["policy"] == "none")].set_index("removal")["mae_mean"]
                row[f"{tag}_error_lost"] = s[0.75] - s[0.0]
            rows.append(row)
    return runs, pd.DataFrame(rows)


# ---------------------------------------------------------------- summary
def won(share: float, error_lost: float) -> str:
    return "n/a" if error_lost < 0.05 or not np.isfinite(share) else f"{100 * share:.0f}%"


def md_table(df: pd.DataFrame) -> str:
    def fmt(v):
        if v is None or v is pd.NA or (isinstance(v, (float, np.floating)) and np.isnan(v)):
            return ""
        if isinstance(v, (bool, np.bool_)):
            return "yes" if v else "no"
        if isinstance(v, (int, np.integer)):
            return str(v)
        return f"{v:.2f}" if isinstance(v, (float, np.floating)) else str(v)
    head = "| " + " | ".join(df.columns) + " |\n|" + "---|" * len(df.columns) + "\n"
    return head + "".join("| " + " | ".join(fmt(v) for v in r) + " |\n" for r in df.itertuples(index=False))


def summary(model: pd.DataFrame, app: pd.DataFrame, fresh: pd.DataFrame, fresh_seeds: range, quick: bool,
            seconds: float) -> str:
    out = ["# Robustness checks (#36)", "",
           f"Generated by `scripts/robustness_check.py{' --quick' if quick else ''}` in {seconds / 60:.0f} min; "
           "do not edit by hand. The full log is `run.log`.", ""]

    ok = model[model["ok"]]
    out += ["## 1. The model at every hour of 11 May 2024", "",
            f"{len(model)} fits ({model['region'].nunique()} regions × {model['step'].nunique()} times), "
            f"**{int((~model['ok']).sum())} failed**, {int((ok['finite'] == False).sum())} with non-finite values "  # noqa: E712
            f"and {int(ok['length_at_bound'].sum())} with a length scale at its bound "
            f"({LENGTH_BOUNDS[0]:.0f} or {LENGTH_BOUNDS[1]:.0f} km).", ""]
    if len(ok):
        g = ok.groupby("region").agg(fits=("step", "size"), cells_in_box_min=("n_obs_in_box", "min"),
                                     cells_in_box_max=("n_obs_in_box", "max"), noise_sd_min=("noise_sd", "min"),
                                     noise_sd_max=("noise_sd", "max"), length_ns_km_median=("length_ns_km", "median"),
                                     length_ew_km_median=("length_ew_km", "median"),
                                     at_bound=("length_at_bound", "sum"), seconds_mean=("seconds", "mean"))
        g = g.reset_index()
        for c in ("fits", "cells_in_box_min", "cells_in_box_max", "at_bound", "length_ns_km_median", "length_ew_km_median"):
            g[c] = g[c].round().astype(int)
        out += [md_table(g), ""]
        bound = ok[ok["length_at_bound"]]
        if len(bound):
            out += ["Times with a length scale at a bound: " + ", ".join(
                f"{r.region} {r.utc} ({r.length_ns_km:.0f} / {r.length_ew_km:.0f} km)" for r in bound.itertuples()) + ".", ""]
    bad = model[~model["ok"]]
    if len(bad):
        out += ["Failed fits:", ""] + [f"- {r.region} {r.utc}: {r.error}" for r in bad.itertuples()] + [""]

    out += ["## 2. The app", "",
            f"{len(app)} reruns of the real app (Streamlit AppTest): every share of receivers lost "
            f"({', '.join(f'{s}%' for s in sorted(app['share'].unique()))}), seeds "
            f"{', '.join(str(s) for s in sorted(app['seed'].unique()))}, every placement policy, k = "
            f"{' and '.join(str(k) for k in sorted(app['k'].unique()))}, every map layer and other times of day. "
            f"**{int((~app['ok']).sum())} failed** (an exception, an error box or a non-finite headline number). "
            f"Median {app['seconds'].median():.1f} s per rerun, slowest {app['seconds'].max():.0f} s.", ""]
    fails = app[~app["ok"]]
    if len(fails):
        out += [md_table(fails[["region", "utc", "share", "seed", "policy", "k", "layer", "error"]]), ""]
    lost = app[(app["layer"] == "Estimate") & (app["utc"] == "default")].groupby(["region", "share"]).agg(
        runs=("ok", "size"), receivers_in_box=("receivers_in_box", "mean"),
        lost_cells_scored_min=("lost_cells_scored", "min"), lost_cells_scored_max=("lost_cells_scored", "max"),
        mae_on_lost_min=("mae_lost", "min"), mae_on_lost_max=("mae_lost", "max")).reset_index()
    for c in ("runs", "receivers_in_box", "lost_cells_scored_min", "lost_cells_scored_max"):
        lost[c] = lost[c].round().astype("Int64")
    out += ["Data-loss test across seeds (blank: no cell lost its data):", "", md_table(lost), ""]

    out += ["## 3. The benchmark on fresh seeds", "",
            "The reported run used seeds 0–19. Here the same benchmark runs on seeds "
            f"{fresh_seeds.start}–{fresh_seeds.stop - 1}, which it never used, "
            "with 75% of receivers lost and k = 5. *Error lost* is how much the MAE rose when the receivers were "
            "removed (no new receivers). *Change vs none* is the seed-paired change in MAE from adding them (TECU, "
            "negative = better) with its 95% interval. *Won back* is the second as a share of the first; it is "
            "n/a when the removal cost less than 0.05 TECU, because the ratio is then meaningless.", ""]
    t = pd.DataFrame({
        "case": fresh["case"], "policy": fresh["policy"].map(lambda p: benchmark_figure.NAMES.get(p, p).split(" (")[0]),
        "change vs none, seeds 0–19": [f"{a:+.2f} ± {b:.2f}".replace("-", "−")
                                       for a, b in zip(fresh["reported_change_vs_none"], fresh["reported_ci95"])],
        "change vs none, fresh seeds": [f"{a:+.2f} ± {b:.2f}".replace("-", "−")
                                        for a, b in zip(fresh["fresh_change_vs_none"], fresh["fresh_ci95"])],
        "error lost, seeds 0–19": fresh["reported_error_lost"],
        "error lost, fresh seeds": fresh["fresh_error_lost"],
        "won back, seeds 0–19": [won(v, e) for v, e in zip(fresh["reported_won_back"], fresh["reported_error_lost"])],
        "won back, fresh seeds": [won(v, e) for v, e in zip(fresh["fresh_won_back"], fresh["fresh_error_lost"])],
    })
    out += [md_table(t), ""]
    return "\n".join(out)


def main(argv=None):
    global LOG
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quick", action="store_true", help="fewer times, seeds and settings (a few minutes)")
    args = ap.parse_args(argv)
    missing = [p.name for p in (benchmark.TEC_FILE, benchmark.SITE_FILE) if not p.is_file()]
    if missing:
        sys.exit("Missing data files in data/raw/: " + ", ".join(missing) + ". See the README section 'Data and provenance'.")
    OUT.mkdir(parents=True, exist_ok=True)
    LOG = open(OUT / "run.log", "w")
    started = time.perf_counter()
    log(f"robustness_check.py{' --quick' if args.quick else ''}, commit {benchmark.git_commit()}, "
        f"{time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}")

    if args.quick:
        steps, shares, seeds, ks, extra, fresh_seeds = [0, 144], [0, 75], [0], [5], [72], range(20, 22)
    else:
        steps = sorted(set(range(0, 288, 12)) | {step for _, _, step in benchmark.CASES})
        shares, seeds, ks, extra, fresh_seeds = [0, 25, 50, 75], [0, 42, 99], [1, 10], [72, 144], range(20, 40)

    log("1. The model at every hour")
    model = check_model(steps)
    model.to_csv(OUT / "model_by_hour.csv", index=False, float_format="%.4f")
    log("2. The app")
    app = check_app(shares, seeds, ks, extra)
    app.to_csv(OUT / "app_sweep.csv", index=False, float_format="%.4f")
    log("3. The benchmark on fresh seeds")
    runs, fresh = check_fresh_seeds(fresh_seeds)
    runs.to_csv(OUT / "fresh_seeds_runs.csv", index=False, float_format="%.6f")
    fresh.to_csv(OUT / "fresh_seeds_vs_reported.csv", index=False, float_format="%.4f")

    seconds = time.perf_counter() - started
    (OUT / "summary.md").write_text(summary(model, app, fresh, fresh_seeds, args.quick, seconds))
    failed = int((~model["ok"]).sum() + (~app["ok"]).sum())
    log(f"done in {seconds / 60:.1f} min: {len(model)} model fits, {len(app)} app reruns, {len(runs)} benchmark runs; "
        f"{failed} failures. Wrote {OUT.relative_to(ROOT)}/")
    LOG.close()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
