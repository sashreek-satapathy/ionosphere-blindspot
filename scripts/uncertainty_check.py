"""Uncertainty and blind-spot check on real storm-day data (issue #24).

Fits a Gaussian process to single 5-min VTEC snapshots (after the QA rule from #17) and asks:
  1. Is the predictive uncertainty honest? Spatially blocked holdout: hide 20% of the
     4 deg x 4 deg blocks, predict them, compare errors with the predicted std (1/2 sigma
     coverage), overall and by dip-latitude band.
  2. Where is the uncertainty, and why? The predictive std splits into a noise floor
     (white-noise term: measurement error plus structure smaller than the grid) and a
     reducible part that shrinks when a receiver is added. Blind-spot score per the
     method spec: mean of normalised reducible std, normalised distance to the nearest
     receiver, and the share of the day the cell has no data (equal weights).
  3. How do the fitted scales change between storm night, storm day and India?

Model: anisotropic Matern(3/2) + white noise on a local km projection, length-scale bounds
200-2000 km from the science brief; RBF is fitted too for comparison. Trained on the box plus
a 5 deg margin, predicted and scored inside the box. This is a reference
check for the analysis; the project model lives in model.py (#19).

Usage: python scripts/uncertainty_check.py   (expects the raw files in data/raw/)
Writes docs/figures/uncertainty-check-11may2024.png and prints a summary.
"""
import sys
import warnings
from datetime import datetime, timezone
from pathlib import Path

import h5py
import matplotlib
import numpy as np
from sklearn.exceptions import ConvergenceWarning
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, ConstantKernel, Matern, WhiteKernel

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import evaluation  # noqa: E402
import mapviz  # noqa: E402
from physics_check import DTEC_LARGE, SPIKE_NEIGHBOUR, dip_latitude  # noqa: E402
from placement import candidate_cells, haversine_km  # noqa: E402

TEC_FILE = ROOT / "data/raw/gps240511g.003.hdf5"
DAY = datetime(2024, 5, 11, tzinfo=timezone.utc)  # the UTC day in TEC_FILE (splits.load_cell_split checks it)
SITE_FILE = ROOT / "data/raw/site_20240511.002.h5"
OUT = ROOT / "docs/figures/uncertainty-check-11may2024.png"
CASES = [  # name, region, 5-min step on 11 May 2024
    ("Brazil 00:00 UTC (storm night, ~21 LT)", "Brazil", 0),
    ("Brazil 17:00 UTC (storm day, ~14 LT)", "Brazil", 17 * 12),
    ("India 15:30 UTC (~21 LT)", "India", 15 * 12 + 6),
]
BLOCK_DEG, HOLDOUT_SHARE, SEEDS = 4, 0.2, range(5)
PAD_DEG = 5  # also train on data up to 5 deg outside the box, so the box edges are not artificially empty
BANDS = {"south of -10 deg dip lat": (-90, -10), "-10 to +10 deg": (-10, 10), "north of +10 deg": (10, 90)}
INK, MUTED, BLUE, ORANGE = "#191919", "#666666", "#257de0", "#f47230"
warnings.filterwarnings("ignore", category=ConvergenceWarning)


def kernel(kind="matern"):
    shape = dict(length_scale=[800.0, 1000.0], length_scale_bounds=(200.0, 2000.0))
    base = Matern(nu=1.5, **shape) if kind == "matern" else RBF(**shape)
    return ConstantKernel(1.0, (1e-2, 1e2)) * base + WhiteKernel(0.05, (1e-4, 1.0))


def qa_snapshot(v, e):
    """Apply the #17 rule to one snapshot: drop dtec > 5 TECU and 3x3-neighbour spikes."""
    v = v.copy()
    pad = np.pad(v, 1, constant_values=np.nan)
    neigh = np.stack([pad[1 + i:pad.shape[0] - 1 + i, 1 + j:pad.shape[1] - 1 + j]
                      for i in (-1, 0, 1) for j in (-1, 0, 1) if (i, j) != (0, 0)])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        med, nn = np.nanmedian(neigh, axis=0), np.isfinite(neigh).sum(axis=0)
    bad = (e > DTEC_LARGE) | ((nn >= 3) & (np.abs(v - med) > SPIKE_NEIGHBOUR))
    v[bad] = np.nan
    return v, int(bad.sum())


def km_xy(LAT, LON, lat0):
    """Local equirectangular projection in km (good to a few % inside one box)."""
    return np.c_[LAT.ravel() * 110.57, LON.ravel() * 111.32 * np.cos(np.radians(lat0))]


def nearest_km(LAT, LON, plat, plon):
    """Distance (km) from every grid cell to the nearest of the given points."""
    d = haversine_km(LAT.ravel()[:, None], LON.ravel()[:, None], plat[None, :], plon[None, :])
    return d.min(axis=1).reshape(LAT.shape)


def norm01(a):
    return (a - np.nanmin(a)) / (np.nanmax(a) - np.nanmin(a))


def run_case(name, region, step, tec, dtec, lat, lon, sites):
    (a, b), (c, d) = mapviz.BOXES[region]
    la, lo = (lat >= a) & (lat <= b), (lon >= c) & (lon <= d)
    pla, plo = (lat >= a - PAD_DEG) & (lat <= b + PAD_DEG), (lon >= c - PAD_DEG) & (lon <= d + PAD_DEG)
    blat, blon = lat[la], lon[lo]
    cube = tec[la][:, lo]
    vp, _ = qa_snapshot(tec[pla][:, plo, step], dtec[pla][:, plo, step])
    inner = np.ix_(np.isin(lat[pla], blat), np.isin(lon[plo], blon))
    v = vp[inner]
    n_drop = int(np.isfinite(cube[:, :, step]).sum() - np.isfinite(v).sum())
    LAT, LON = np.meshgrid(blat, blon, indexing="ij")
    PLAT, PLON = np.meshgrid(lat[pla], lon[plo], indexing="ij")
    lat0 = blat.mean()
    X, y = km_xy(LAT, LON, lat0), v.ravel()
    ok = np.isfinite(y)
    in_box = np.zeros(vp.shape, bool)
    in_box[inner] = True
    Xp, yp, okp, inb = km_xy(PLAT, PLON, lat0), vp.ravel(), np.isfinite(vp.ravel()), in_box.ravel()

    fits = {k: GaussianProcessRegressor(kernel(k), normalize_y=True, n_restarts_optimizer=2, random_state=0).fit(Xp[okp], yp[okp])
            for k in ("matern", "rbf")}
    gp = fits["matern"]
    dlat = dip_latitude(blat, blon)
    mean, std = gp.predict(X, return_std=True)
    yscale = gp._y_train_std
    p = gp.kernel_.get_params()
    noise_sd = float(np.sqrt(p["k2__noise_level"]) * yscale)
    reducible = np.sqrt(np.clip(std ** 2 - noise_sd ** 2, 0, None))
    ls_lat, ls_lon = p["k1__k2__length_scale"]

    blocks = (np.floor((PLAT - blat.min()) / BLOCK_DEG) * 1000 + np.floor((PLON - blon.min()) / BLOCK_DEG)).ravel().astype(int)
    dlat_p = np.full(PLAT.shape, np.nan)
    dlat_p[inner] = dlat
    hold = {"all": []} | {k: [] for k in BANDS}
    for seed in SEEDS:
        ub = np.unique(blocks[okp & inb])  # hide blocks inside the box only
        hide = np.random.default_rng(seed).choice(ub, max(1, int(round(HOLDOUT_SHARE * len(ub)))), replace=False)
        hidden = okp & np.isin(blocks, hide)
        te = hidden & inb
        g = GaussianProcessRegressor(gp.kernel_, normalize_y=True, optimizer=None).fit(Xp[okp & ~hidden], yp[okp & ~hidden])
        m, s = g.predict(Xp[te], return_std=True)
        y_te, d_te = yp[te], dlat_p.ravel()[te]
        hold["all"].append((y_te, m, s))
        for band, (lo_, hi_) in BANDS.items():
            sel = (d_te >= lo_) & (d_te < hi_)
            hold[band].append((y_te[sel], m[sel], s[sel]))
    scores = {k: evaluation.score(*map(np.concatenate, zip(*v))) for k, v in hold.items()}

    in_reach = sites[(sites.lat.between(a - 10, b + 10)) & (sites.lon.between(c - 10, d + 10))]
    rx_km = nearest_km(LAT, LON, in_reach.lat.to_numpy(), in_reach.lon.to_numpy())
    obs_km = nearest_km(LAT, LON, LAT[np.isfinite(v)], LON[np.isfinite(v)])
    missing_day = 1 - np.isfinite(cube).mean(axis=2)
    red = reducible.reshape(LAT.shape)
    blind = (norm01(red) + norm01(rx_km) + missing_day) / 3

    # strongest blind spots, at least 6 degrees apart: anywhere, and where a receiver can go (#30: land + islands)
    cand = candidate_cells(region)
    cand_mask = np.isin(LAT * 1000 + LON, cand.lat.to_numpy() * 1000 + cand.lon.to_numpy())

    def strongest(allowed, n=5):
        top = []
        for k in np.argsort(np.where(allowed, blind, -np.inf).ravel())[::-1]:
            i, j = np.unravel_index(k, blind.shape)
            if not allowed[i, j]:
                break
            if all(np.hypot(LAT[i, j] - LAT[q], LON[i, j] - LON[q]) >= 6 for q in top):
                top.append((i, j))
            if len(top) == n:
                break
        return top

    top_any, top = strongest(np.ones_like(blind, bool)), strongest(cand_mask)
    place = {(int(a_), int(b_)): (isl or ctry) for a_, b_, isl, ctry in zip(cand.lat, cand.lon, cand.island, cand.country)}

    r = dict(name=name, region=region, blat=blat, blon=blon, LAT=LAT, LON=LON, v=v, mean=mean.reshape(LAT.shape),
             red=red, blind=blind, top=top, sites=in_reach, scores=scores, noise_sd=noise_sd, ls=(ls_lat, ls_lon),
             lml={k: f.log_marginal_likelihood_value_ for k, f in fits.items()}, n_obs=int(ok.sum()), n_drop=n_drop,
             n_train=int(okp.sum()),
             rx_km=rx_km, obs_km=obs_km)
    print(f"\n== {name}")
    print(f"  observations after QA: {r['n_obs']} in the box (dropped {n_drop}), {r['n_train']} with the {PAD_DEG} deg margin; "
          f"grid {LAT.size} cells")
    print(f"  Matern 3/2: length scale lat {ls_lat:.0f} km, lon {ls_lon:.0f} km; noise floor {noise_sd:.2f} TECU; "
          f"log-likelihood {r['lml']['matern']:.1f} vs RBF {r['lml']['rbf']:.1f}")
    print(f"  reducible std: median {np.median(red):.2f}, 90th pct {np.percentile(red, 90):.2f}, max {red.max():.2f} TECU; "
          f"cells where it exceeds the noise floor: {(red > noise_sd).sum()} of {red.size} ({100 * (red > noise_sd).mean():.0f}%)")
    rho = np.corrcoef(np.argsort(np.argsort(red.ravel())), np.argsort(np.argsort(obs_km.ravel())))[0, 1]
    print(f"  rank correlation, reducible std vs distance to nearest observation: {rho:.2f}")
    for k, s in scores.items():
        print(f"  holdout {k:>24}: n {s['n']:4d}  MAE {s['mae']:.2f}  RMSE {s['rmse']:.2f}  "
              f"within 1 sigma {100 * s['cov_1sigma']:.0f}%  within 2 sigma {100 * s['cov_2sigma']:.0f}%")
    for label, cells in (("anywhere", top_any), ("on land or an island (candidate cells)", top)):
        print(f"  top blind spots {label} (lat, lon, score, reducible std, km to receiver, % of day without data):")
        for i, j in cells:
            where = place.get((int(LAT[i, j]), int(LON[i, j])), "open ocean")
            print(f"    {LAT[i, j]:+5.0f} {LON[i, j]:+5.0f}  {blind[i, j]:.2f}  {red[i, j]:5.1f}  {rx_km[i, j]:5.0f}  "
                  f"{100 * missing_day[i, j]:3.0f}%  {where}")
    r["rho"] = rho
    return r


def draw_map(ax, r, field, cmap, vmax, label, fig, show_sites=False, show_top=False):
    m = ax.pcolormesh(r["blon"], r["blat"], field, cmap=cmap, vmin=0, vmax=vmax, shading="nearest")
    lons = np.arange(r["blon"].min(), r["blon"].max() + 1)
    ax.plot(lons, mapviz.dip_equator(lons), color=ORANGE if cmap != "Oranges" else BLUE, lw=1.6, ls="--")
    if show_sites:
        s = r["sites"]
        ax.scatter(s.lon, s.lat, s=6, color=INK, lw=0)
    if show_top:
        for n, (i, j) in enumerate(r["top"], 1):
            ax.scatter(r["LON"][i, j], r["LAT"][i, j], marker="*", s=140, color="white", edgecolor=INK, lw=0.8, zorder=5)
            dx = -12 if r["LON"][i, j] > r["blon"].mean() else 6
            dy = -12 if r["LAT"][i, j] > r["blat"].mean() else 6
            ax.annotate(str(n), (r["LON"][i, j], r["LAT"][i, j]), xytext=(dx, dy), textcoords="offset points",
                        fontsize=9, color=INK, fontweight="bold")
    ax.set_xlim(r["blon"].min() - 0.5, r["blon"].max() + 0.5)
    ax.set_ylim(r["blat"].min() - 0.5, r["blat"].max() + 0.5)
    ax.set_aspect("equal")
    ax.set_xlabel("Longitude (°)", color=MUTED)
    ax.set_ylabel("Latitude (°)", color=MUTED)
    fig.colorbar(m, ax=ax, shrink=0.8, label=label)


def main():
    import pandas as pd
    for p in (TEC_FILE, SITE_FILE):
        if not p.exists():
            sys.exit(f"missing {p.relative_to(ROOT)}: see README, Data and provenance")
    with h5py.File(TEC_FILE, "r") as f:
        g = f["Data/Array Layout"]
        lat, lon = g["gdlat"][:], g["glon"][:]
        tec, dtec = g["2D Parameters/tec"][:], g["2D Parameters/dtec"][:]
    with h5py.File(SITE_FILE, "r") as f:
        t = f["Data/Table Layout"][:]
    sites = pd.DataFrame({"lat": t["gdlatr"], "lon": t["gdlonr"]})

    res = [run_case(n, reg, st, tec, dtec, lat, lon, sites) for n, reg, st in CASES]
    night, day, india = res

    fig, axes = plt.subplots(2, 3, figsize=(16, 10), constrained_layout=True)
    fig.suptitle("Uncertainty and blind spots, 11 May 2024 storm (Madrigal GNSS TEC, real data; Gaussian process, Matérn 3/2)",
                 fontsize=12, color=INK)
    draw_map(axes[0, 0], night, night["mean"], "Blues", 90, "VTEC (TECU)", fig)
    axes[0, 0].set_title(f"Brazil 00:00 UTC: reconstructed VTEC\n({night['n_obs']} observed cells; dashed: dip equator)", fontsize=10)
    draw_map(axes[0, 1], night, night["red"], "Oranges", 20, "Reducible std (TECU)", fig, show_sites=True)
    axes[0, 1].set_title(f"Brazil 00:00 UTC: uncertainty a new receiver can remove\n"
                         f"(on top of a {night['noise_sd']:.1f} TECU noise floor; dots: receivers)", fontsize=10)
    draw_map(axes[0, 2], night, night["blind"], "Purples", 1, "Blind-spot score (0–1)", fig, show_top=True)
    axes[0, 2].set_title("Brazil 00:00 UTC: blind-spot score\n(std + distance to receiver + time without data;"
                         " ★ top 5 on land or islands)", fontsize=10)
    draw_map(axes[1, 0], india, india["red"], "Oranges", 20, "Reducible std (TECU)", fig, show_sites=True)
    axes[1, 0].set_title(f"India 15:30 UTC: uncertainty a new receiver can remove\n"
                         f"({india['n_obs']} observed cells; floor {india['noise_sd']:.1f} TECU; same scale as Brazil)", fontsize=10)

    ax = axes[1, 1]
    labels = ["Brazil night", "Brazil day", "India"]
    x = np.arange(3)
    c1 = [100 * r["scores"]["all"]["cov_1sigma"] for r in res]
    c2 = [100 * r["scores"]["all"]["cov_2sigma"] for r in res]
    ax.bar(x - 0.18, c1, 0.34, color=BLUE, label="within 1σ")
    ax.bar(x + 0.18, c2, 0.34, color=ORANGE, label="within 2σ")
    for xv, val in [*zip(x - 0.18, c1), *zip(x + 0.18, c2)]:
        ax.text(xv, val + 1, f"{val:.0f}%", ha="center", fontsize=9, color=INK)
    for lvl in (68.3, 95.4):
        ax.axhline(lvl, color=MUTED, lw=1, ls=":")
        ax.text(2.42, lvl + 0.8, f"ideal {lvl:.0f}%", va="bottom", fontsize=8, color=MUTED)
    ax.set_xticks(x, labels)
    ax.set_ylim(0, 118)
    ax.set_xlim(-0.6, 3.0)
    ax.set_ylabel("Hidden cells inside the predicted band (%)", color=MUTED)
    ax.set_title(f"Is the uncertainty honest? Hide {int(HOLDOUT_SHARE * 100)}% of {BLOCK_DEG}°×{BLOCK_DEG}° blocks, "
                 f"{len(SEEDS)} seeds", fontsize=10)
    ax.legend(frameon=False, loc="upper left", ncol=2)
    ax.grid(axis="y", color="#e5e5e5")
    ax.set_axisbelow(True)

    ax = axes[1, 2]
    w = 0.34
    ax.bar(x - w / 2, [r["ls"][0] for r in res], w, color=BLUE, label="along latitude")
    ax.bar(x + w / 2, [r["ls"][1] for r in res], w, color="#9cc3ee", label="along longitude")
    for xv, r in zip(x, res):
        ax.text(xv - w / 2, r["ls"][0] + 30, f"{r['ls'][0]:.0f}", ha="center", fontsize=8, color=INK)
        ax.text(xv + w / 2, r["ls"][1] + 30, f"{r['ls'][1]:.0f}", ha="center", fontsize=8, color=INK)
    ax.set_xticks(x, [f"{lab}\nfloor {r['noise_sd']:.1f} TECU" for lab, r in zip(labels, res)], fontsize=9)
    ax.set_ylabel("Correlation length (km)", color=MUTED)
    ax.set_ylim(0, 2300)
    ax.axhline(2000, color=MUTED, lw=1, ls=":")
    ax.text(-0.45, 2030, "upper bound (science brief)", fontsize=8, color=MUTED)
    ax.set_title("What the model learned: how far VTEC stays correlated\n(fitted length scales; noise floor under each case)",
                 fontsize=10)
    ax.legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(0, 0.84))
    ax.grid(axis="y", color="#e5e5e5")
    ax.set_axisbelow(True)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=130)
    print(f"\nsaved {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
