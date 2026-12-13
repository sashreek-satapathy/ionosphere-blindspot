"""Data check for the 11 May 2024 storm day (Madrigal GNSS TEC, site list, ROTI).

Prints coverage and value ranges for the Brazil and India boxes and writes
docs/figures/storm-data-check-11may2024.png.

Usage: python scripts/data_check.py   (expects the raw files in data/raw/)
"""
from pathlib import Path

import sys

import h5py
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]  # works from any folder
RAW = ROOT / "data/raw"
TEC_FILE = RAW / "gps240511g.003.hdf5"
SITE_FILE = RAW / "site_20240511.002.h5"
ROTI_FILE = RAW / "roti_132_2024.h5"
OUT = ROOT / "docs/figures/storm-data-check-11may2024.png"

BOXES = {"Brazil": ((-35, 12), (-75, -30)), "India": ((0, 35), (65, 100))}
DAY0 = 1715385600  # 2024-05-11 00:00 UTC
ROTI_THRESHOLD = 0.25  # TECU/min, common irregularity indicator
ROTI_MAX = 10.0  # TECU/min; larger values treated as cycle slips
# Map slices: ~21 local time in each box
SLICES = {"Brazil": (0, 0), "India": (15, 30)}  # UTC hour, minute
BLUE, ORANGE, INK, MUTED = "#257de0", "#f47230", "#191919", "#666666"


def in_box(lat, lon, box):
    (a, b), (c, d) = box
    return (lat >= a) & (lat <= b) & (lon >= c) & (lon <= d)


def load_tec():
    with h5py.File(TEC_FILE, "r") as f:
        g = f["Data/Array Layout"]
        return g["gdlat"][:], g["glon"][:], g["timestamps"][:], g["2D Parameters/tec"][:]


def load_sites():
    with h5py.File(SITE_FILE, "r") as f:
        t = f["Data/Table Layout"][:]
    return t["gdlatr"], t["gdlonr"]


def load_roti():
    """ROTI points per box (one row per receiver-satellite pierce point), in TECU/min."""
    out = {k: [] for k in BOXES}
    with h5py.File(ROTI_FILE, "r") as f:
        ds = f["Data/Table Layout"]
        for a in range(0, ds.shape[0], 2_000_000):
            c = ds.fields(["ut1_unix", "gdlat", "glon", "roti"])[a:a + 2_000_000]
            for k, box in BOXES.items():
                out[k].append(c[in_box(c["gdlat"], c["glon"], box)])
    res = {}
    for k, parts in out.items():
        b = np.concatenate(parts)
        rpm = b["roti"] * 60.0  # file units are TECU/s
        ok = rpm <= ROTI_MAX
        res[k] = dict(lat=b["gdlat"][ok], lon=b["glon"][ok], t=b["ut1_unix"][ok], rpm=rpm[ok],
                      dropped=float((~ok).mean()))
    return res


def main():
    missing = [p.name for p in (TEC_FILE, SITE_FILE, ROTI_FILE) if not p.is_file()]
    if missing:
        sys.exit("Missing data files in data/raw/: " + ", ".join(missing) + ". Download them as described in the README section 'Data and provenance', then check them with: shasum -a 256 data/raw/*")
    lat, lon, ts, tec = load_tec()
    slat, slon = load_sites()
    roti = load_roti()

    fig = plt.figure(figsize=(13, 9.5), constrained_layout=True)
    gs = fig.add_gridspec(2, 2, height_ratios=[1.35, 1])
    hourly = {}
    for col, (name, box) in enumerate(BOXES.items()):
        la = (lat >= box[0][0]) & (lat <= box[0][1])
        lo = (lon >= box[1][0]) & (lon <= box[1][1])
        sub = tec[la][:, lo]
        n_cells = sub.shape[0] * sub.shape[1]
        frac = np.isfinite(sub).mean(axis=2)
        recv = in_box(slat, slon, box)
        h, m = SLICES[name]
        i = h * 12 + m // 5
        snap = sub[:, :, i]
        print(f"\n{name}: {n_cells} cells, {recv.sum()} receivers")
        print(f"  filled per hour (00-23 UTC): {[int(np.isfinite(sub[:, :, j]).sum()) for j in range(0, 288, 12)]}")
        print(f"  cells never filled: {(frac == 0).sum()}, filled <10% of day: {(frac < 0.1).sum()}, >90%: {(frac > 0.9).sum()}")
        print(f"  {h:02d}:{m:02d} UTC: filled {np.isfinite(snap).sum()}, VTEC median {np.nanmedian(snap):.1f}, "
              f"5-95% {np.nanpercentile(snap, 5):.1f}-{np.nanpercentile(snap, 95):.1f} TECU")

        r = roti[name]
        hr = ((r["t"] - DAY0) // 3600).astype(int)
        hourly[name] = [100 * np.mean(r["rpm"][hr == j] >= ROTI_THRESHOLD) for j in range(24)]
        print(f"  ROTI points: {len(r['rpm'])} ({100 * r['dropped']:.1f}% dropped as > {ROTI_MAX} TECU/min)")
        print(f"  % of ROTI points >= {ROTI_THRESHOLD} TECU/min by hour: {[round(x) for x in hourly[name]]}")

        ax = fig.add_subplot(gs[0, col])
        mesh = ax.pcolormesh(lon[lo], lat[la], snap, shading="nearest", cmap="Blues", vmin=0, vmax=90)
        hot = (np.abs(r["t"] - (DAY0 + i * 300 + 150)) <= 900) & (r["rpm"] >= ROTI_THRESHOLD)
        ax.scatter(r["lon"][hot], r["lat"][hot], s=3, color=ORANGE, alpha=0.5, linewidths=0,
                   label=f"ROTI ≥ {ROTI_THRESHOLD} TECU/min (±15 min)")
        ax.plot(slon[recv], slat[recv], "o", ms=2.5, color=INK, label="GNSS receivers")
        ax.set_title(f"{name}, 11 May 2024 {h:02d}:{m:02d} UTC (~21 local time)\n"
                     f"{recv.sum()} receivers · {np.isfinite(snap).sum()} of {n_cells} cells have data (white = none)",
                     fontsize=10.5, color=INK)
        ax.set_xlabel("Longitude (°)", color=MUTED)
        ax.set_ylabel("Latitude (°)", color=MUTED)
        ax.set_aspect("equal")
        ax.set_xlim(box[1][0] - 0.5, box[1][1] + 0.5)
        ax.set_ylim(box[0][0] - 0.5, box[0][1] + 0.5)
        ax.legend(loc="lower left", fontsize=8, markerscale=2.5, framealpha=0.9)
    fig.colorbar(mesh, ax=fig.axes, label="VTEC (TECU)", shrink=0.55, location="right")

    ax = fig.add_subplot(gs[1, :])
    hours = np.arange(24)
    ends = {"Brazil": hourly["Brazil"][-1], "India": hourly["India"][-1]}
    if abs(ends["Brazil"] - ends["India"]) < 3:  # keep end labels apart
        lo_, hi_ = sorted(ends, key=ends.get)
        mid = (ends[lo_] + ends[hi_]) / 2
        ends[lo_], ends[hi_] = mid - 1.5, mid + 1.5
    for name, color in (("Brazil", BLUE), ("India", ORANGE)):
        ax.plot(hours, hourly[name], color=color, lw=2)
        ax.text(23.3, ends[name], name, color=INK, va="center", fontsize=10)
    ax.set_xlim(0, 25)
    ax.set_xticks(range(0, 24, 3))
    ax.set_xlabel("Hour of 11 May 2024 (UTC)", color=MUTED)
    ax.set_ylabel(f"% of ROTI points ≥ {ROTI_THRESHOLD} TECU/min", color=MUTED)
    ax.set_title("Share of measurements showing irregularities, by hour", fontsize=10.5, color=INK)
    ax.grid(axis="y", color="#e5e5e5", lw=0.8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)

    fig.suptitle("Storm-day data check: Madrigal GNSS TEC (1° × 1° × 5 min) and ROTI, 11 May 2024. Real data.",
                 fontsize=12, color=INK)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=130)
    print(f"\nsaved {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
