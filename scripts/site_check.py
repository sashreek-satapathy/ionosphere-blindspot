"""Geographic sanity check of suggested receiver sites (issue #30).

For Brazil and India, picks k = 10 new sites with the geometry-only policies in placement.py
(farthest-point, and random for comparison), using the land-plus-islands candidate cells, and
checks that every pick is somewhere a receiver can go. It also reruns farthest-point with the
old rule (any cell in the box) to show what the candidate rule changes.

Usage: python scripts/site_check.py   (expects data/raw/site_20240511.002.h5)
Writes docs/figures/site-check-11may2024.png and prints each pick.
"""
import sys
from pathlib import Path

import h5py
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import mapviz  # noqa: E402
import placement  # noqa: E402
from physics_check import dip_latitude  # noqa: E402

SITE_FILE = ROOT / "data/raw/site_20240511.002.h5"
OUT = ROOT / "docs/figures/site-check-11may2024.png"
K, REACH_DEG = 10, 10  # picks per policy; receivers within this margin of the box count as existing
INK, MUTED, ORANGE, BLUE = "#191919", "#666666", "#f47230", "#257de0"


def pairwise_min_km(df):
    if len(df) < 2:
        return np.nan
    d = placement.haversine_km(df.lat.to_numpy()[:, None], df.lon.to_numpy()[:, None],
                               df.lat.to_numpy()[None, :], df.lon.to_numpy()[None, :])
    return float(d[np.triu_indices(len(df), 1)].min())


def describe(picks, existing, cand_keys):
    near = placement.haversine_km(picks.lat.to_numpy()[:, None], picks.lon.to_numpy()[:, None],
                                  existing.lat.to_numpy()[None, :], existing.lon.to_numpy()[None, :]).min(axis=1)
    on_cand = [(int(a), int(b)) in cand_keys for a, b in zip(picks.lat, picks.lon)]
    return near, on_cand


def main():
    if not SITE_FILE.exists():
        sys.exit("missing data/raw/site_20240511.002.h5: see README, Data and provenance")
    with h5py.File(SITE_FILE, "r") as f:
        t = f["Data/Table Layout"][:]
    sites = pd.DataFrame({"site": t["gps_site"].astype(str), "lat": t["gdlatr"], "lon": t["gdlonr"]})
    all_cells = pd.read_csv(placement.CANDIDATE_FILE, keep_default_na=False)

    fig, axes = plt.subplots(1, 2, figsize=(15, 7), constrained_layout=True)
    fig.suptitle(f"Suggested receiver sites, k = {K} (farthest-point baseline): land plus islands only", fontsize=12, color=INK)
    for ax, region in zip(axes, mapviz.BOXES):
        (a, b), (c, d) = mapviz.BOXES[region]
        existing = sites[sites.lat.between(a - REACH_DEG, b + REACH_DEG) & sites.lon.between(c - REACH_DEG, d + REACH_DEG)]
        cands = placement.candidate_cells(region)
        cand_keys = set(zip(cands.lat, cands.lon))
        box_cells = all_cells[all_cells.region == region][["lat", "lon"]].reset_index(drop=True)
        dlat = dip_latitude(np.arange(a, b + 1), np.arange(c, d + 1))

        runs = {
            "farthest-point, land + islands": placement.select_sites("farthest_point", cands, existing, K, seed=0),
            "random (seed 0), land + islands": placement.select_sites("random", cands, existing, K, seed=0),
            "farthest-point, old rule (any cell)": placement.select_sites("farthest_point", box_cells, existing, K, seed=0),
        }
        print(f"\n== {region}: {len(cands)} candidate cells of {len(box_cells)}; "
              f"{len(existing)} receivers within {REACH_DEG} deg of the box")
        for name, picks in runs.items():
            near, on_cand = describe(picks, existing, cand_keys)
            print(f"  {name}: {sum(on_cand)}/{len(picks)} picks on land or an island; nearest existing receiver "
                  f"{near.min():.0f}-{near.max():.0f} km (median {np.median(near):.0f}); closest pair of picks "
                  f"{pairwise_min_km(picks):.0f} km")
            if name.startswith("farthest-point, land"):
                for (_, p), dist in zip(picks.iterrows(), near):
                    place = p.island or p.country
                    dl = dlat[int(p.lat) - a, int(p.lon) - c]
                    print(f"    {int(p['rank']):2d}. {p.lat:+4.0f} {p.lon:+5.0f}  {place:32s} dip lat {dl:+5.1f}  "
                          f"{dist:5.0f} km to nearest receiver")
                if picks.country.ne("").any():
                    print("    by country/island: " + ", ".join(f"{k} {v}" for k, v in
                          picks.island.where(picks.island != "", picks.country).value_counts().items()))

        g = all_cells[all_cells.region == region]
        piv = g.assign(c=g.candidate.astype(float)).pivot(index="lat", columns="lon", values="c")
        ax.pcolormesh(piv.columns, piv.index, piv.values, cmap="Greens", vmin=0, vmax=4, shading="nearest")
        ins = existing[existing.lat.between(a, b) & existing.lon.between(c, d)]
        ax.scatter(ins.lon, ins.lat, s=7, color=INK, lw=0, label=f"existing receivers ({len(ins)} in box)")
        old = runs["farthest-point, old rule (any cell)"]
        old_ocean = old[[(int(x), int(y)) not in cand_keys for x, y in zip(old.lat, old.lon)]]
        ax.scatter(old_ocean.lon, old_ocean.lat, marker="x", s=55, color=MUTED, lw=1.5,
                   label=f"old rule: picks in open ocean ({len(old_ocean)} of {K})")
        fp = runs["farthest-point, land + islands"]
        ax.scatter(fp.lon, fp.lat, marker="*", s=230, color=ORANGE, edgecolor=INK, lw=0.7, zorder=5,
                   label="new rule: farthest-point picks (land + islands)")
        for _, p in fp.iterrows():
            dx = -13 if p.lon > (c + d) / 2 else 7
            dy = -13 if p.lat > (a + b) / 2 else 6
            ax.annotate(str(int(p["rank"])), (p.lon, p.lat), xytext=(dx, dy), textcoords="offset points",
                        fontsize=9, fontweight="bold", color=INK)
        lons = np.arange(c, d + 1)
        ax.plot(lons, mapviz.dip_equator(lons), color=BLUE, ls="--", lw=1.4, label="dip equator")
        ax.set_xlim(c - 0.5, d + 0.5)
        ax.set_ylim(a - 0.5, b + 0.5)
        ax.set_aspect("equal")
        ax.set_title(f"{region}: green = candidate cells (any land, or a listed island)", fontsize=10)
        ax.set_xlabel("Longitude (°)", color=MUTED)
        ax.set_ylabel("Latitude (°)", color=MUTED)
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.08), ncol=2, fontsize=8, frameon=False)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=120)
    print(f"\nsaved {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
