"""Physical sanity check of the 11 May 2024 storm-day TEC data (issue #17).

Checks that values, coordinates and times make physical sense before modelling:
  1. value ranges and reported errors (negative, implausibly high, large dtec)
  2. 5-minute jumps and single-cell spikes against neighbours
  3. local-time behaviour (daytime maximum, night minimum)
  4. equatorial ionization anomaly (EIA): crest and trough positions in dip latitude,
     compared with the quiet-time expectation of crests near +-15 deg dip latitude
Prints a summary and writes docs/figures/physics-check-11may2024.png.

Usage: python scripts/physics_check.py   (expects the raw files in data/raw/)
"""
import datetime as dt
import sys
import warnings
from pathlib import Path

import h5py
import matplotlib
import numpy as np
import ppigrf

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]  # works from any folder
TEC_FILE = ROOT / "data/raw/gps240511g.003.hdf5"
OUT = ROOT / "docs/figures/physics-check-11may2024.png"
DATE = dt.datetime(2024, 5, 11)  # naive, as ppigrf expects
DAY0_UNIX = dt.datetime(2024, 5, 11, tzinfo=dt.timezone.utc).timestamp()  # 00:00 UTC; same on any machine
SHELL_KM = 350  # thin-shell height of the Madrigal product
BOXES = {"Brazil": ((-35, 12), (-75, -30)), "India": ((0, 35), (65, 100))}
QUIET_CREST_DIPLAT = 15.0  # typical quiet-time EIA crest distance from the dip equator

# Kp, GFZ Potsdam definitive values (https://kp.gfz.de/), 3-hour intervals starting 00 UTC
KP = {
    "2024-05-10": [2.667, 2.667, 2.333, 2.000, 3.667, 7.667, 8.667, 8.667],
    "2024-05-11": [9.000, 8.333, 8.333, 9.000, 8.667, 8.333, 7.667, 7.667],
}

# QA thresholds (physical plausibility, see the science brief)
TEC_MAX = 200.0  # TECU, above this is not physical for the topside-free thin shell
DTEC_LARGE = 5.0  # TECU, reported error too large to trust the cell
JUMP_5MIN = 20.0  # TECU change in one cell within 5 minutes
SPIKE_NEIGHBOUR = 25.0  # TECU away from the median of its 3x3 neighbours

BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e5e5e5"


def dip_latitude(lat, lon):
    """Dip (magnetic) latitude from IGRF inclination: tan(dip lat) = 0.5 * tan(I)."""
    LON, LAT = np.meshgrid(lon, lat)
    Be, Bn, Bu = ppigrf.igrf(LON.ravel(), LAT.ravel(), SHELL_KM, DATE)
    inc = np.arctan2(-np.ravel(Bu), np.hypot(np.ravel(Be), np.ravel(Bn)))
    return np.degrees(np.arctan(0.5 * np.tan(inc))).reshape(LAT.shape)


def crest_positions(dlat, vals):
    """Median VTEC in 1-degree dip-latitude bins; return bins, profile, crests and trough."""
    bins = np.arange(-40, 41)
    prof = np.full(len(bins), np.nan)
    for k, b in enumerate(bins):
        sel = np.isfinite(vals) & (np.abs(dlat - b) < 0.5)
        if sel.sum() >= 5:
            prof[k] = np.median(vals[sel])
    out = {}
    for side, mask in (("north", bins >= 3), ("south", bins <= -3), ("trough", np.abs(bins) <= 5)):
        p = np.where(mask, prof, np.nan)
        if np.isfinite(p).any():
            k = np.nanargmin(p) if side == "trough" else np.nanargmax(p)
            out[side] = (int(bins[k]), float(prof[k]))
    return bins, prof, out


def main():
    missing = [p.name for p in (TEC_FILE,) if not p.is_file()]
    if missing:
        sys.exit("Missing data files in data/raw/: " + ", ".join(missing) + ". Download them as described in the README section 'Data and provenance', then check them with: shasum -a 256 data/raw/*")
    with h5py.File(TEC_FILE, "r") as f:
        g = f["Data/Array Layout"]
        lat, lon, ts = g["gdlat"][:], g["glon"][:], g["timestamps"][:]
        tec, dtec = g["2D Parameters/tec"][:], g["2D Parameters/dtec"][:]
        t1, t2 = f["Data/Table Layout"].fields(["ut1_unix", "ut2_unix"])[0]

    print("== Coordinates and time")
    print(f"  lat {lat.min():.0f}..{lat.max():.0f}, lon {lon.min():.0f}..{lon.max():.0f} (1 deg cells)")
    print(f"  {len(ts)} time steps, first bin {dt.datetime.utcfromtimestamp(t1)}-{dt.datetime.utcfromtimestamp(t2):%H:%M} UTC "
          f"(timestamps = bin start, UTC), last {dt.datetime.utcfromtimestamp(ts[-1])}")

    results = {}
    for name, ((a, b), (c, d)) in BOXES.items():
        la, lo = (lat >= a) & (lat <= b), (lon >= c) & (lon <= d)
        v, e = tec[la][:, lo], dtec[la][:, lo]
        blat, blon = lat[la], lon[lo]
        fin = np.isfinite(v)
        n = fin.sum()
        print(f"\n== {name}: {n} cell-times with data")
        print(f"  VTEC range {np.nanmin(v):.1f} to {np.nanmax(v):.1f} TECU; negative: {(v < 0).sum()}; above {TEC_MAX:.0f}: {(v > TEC_MAX).sum()}")
        print(f"  dtec median {np.nanmedian(e):.2f}, 99th pct {np.nanpercentile(e, 99):.2f}; dtec > {DTEC_LARGE:.0f} TECU: "
              f"{(e > DTEC_LARGE).sum()} ({100 * (e > DTEC_LARGE).sum() / n:.2f}%)")

        jumps = np.abs(np.diff(v, axis=2))
        jf = np.isfinite(jumps)
        print(f"  5-min change: median {np.nanmedian(jumps):.2f}, 99th pct {np.nanpercentile(jumps, 99):.1f} TECU; "
              f"> {JUMP_5MIN:.0f} TECU: {(jumps > JUMP_5MIN).sum()} of {jf.sum()} ({100 * (jumps > JUMP_5MIN).sum() / jf.sum():.2f}%)")

        pad = np.pad(v, ((1, 1), (1, 1), (0, 0)), constant_values=np.nan)
        neigh = np.stack([pad[1 + i:pad.shape[0] - 1 + i, 1 + j:pad.shape[1] - 1 + j]
                          for i in (-1, 0, 1) for j in (-1, 0, 1) if (i, j) != (0, 0)])
        with np.errstate(all="ignore"), warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)  # all-NaN neighbourhoods
            med = np.nanmedian(neigh, axis=0)
            nn = np.isfinite(neigh).sum(axis=0)
        ok = fin & (nn >= 3)
        spikes = ok & (np.abs(v - med) > SPIKE_NEIGHBOUR)
        print(f"  spikes vs 3x3 neighbours (> {SPIKE_NEIGHBOUR:.0f} TECU, >= 3 neighbours): {spikes.sum()} of {ok.sum()} "
              f"({100 * spikes.sum() / ok.sum():.2f}%)")

        # local-time behaviour
        lt = ((ts[None, :] - DAY0_UNIX) / 3600 + blon[:, None] / 15) % 24  # (lon, time)
        lt_all = np.broadcast_to(lt[None, :, :], v.shape)
        lt_bins = np.arange(24)
        lt_med = np.array([np.nanmedian(v[(lt_all >= h) & (lt_all < h + 1)]) if ((lt_all >= h) & (lt_all < h + 1) & fin).any()
                           else np.nan for h in lt_bins])
        print(f"  median VTEC by local time: max {np.nanmax(lt_med):.1f} at {lt_bins[np.nanargmax(lt_med)]:02d} LT, "
              f"min {np.nanmin(lt_med):.1f} at {lt_bins[np.nanargmin(lt_med)]:02d} LT")

        dlat = dip_latitude(blat, blon)
        results[name] = dict(v=v, blat=blat, blon=blon, dlat=dlat, lt_med=lt_med, fin=fin)

    # EIA: Brazilian storm evening (00 UTC = ~21 LT on 10 May) and afternoon (17 UTC = ~14 LT)
    br = results["Brazil"]
    print("\n== EIA over Brazil (dip-latitude profiles, median per 1 deg bin)")
    profiles = {}
    for label, (h, m) in {"00:00 UTC (~21 LT, Kp 9)": (0, 0), "17:00 UTC (~14 LT, Kp 7.7)": (17, 0)}.items():
        i = h * 12 + m // 5
        bins, prof, pos = crest_positions(br["dlat"], br["v"][:, :, i])
        profiles[label] = (bins, prof)
        print(f"  {label}: " + ", ".join(f"{k} at {p[0]:+d} deg dip lat ({p[1]:.0f} TECU)" for k, p in pos.items()))
    print(f"  quiet-time expectation: crests near +-{QUIET_CREST_DIPLAT:.0f} deg dip latitude")

    # figure
    fig = plt.figure(figsize=(13, 9.5), constrained_layout=True)
    gs = fig.add_gridspec(2, 2)

    ax = fig.add_subplot(gs[0, 0])
    kp = KP["2024-05-10"] + KP["2024-05-11"]
    x = np.arange(16) * 3 - 24
    ax.bar(x + 1.5, kp, width=2.8, color=[ORANGE if k >= 8 else BLUE for k in kp])
    ax.axvline(0, color=INK, lw=1, ls="--")
    ax.text(0.5, 9.3, "Brazil map / profile\n00 UTC 11 May", fontsize=8, color=INK)
    ax.axvline(17, color=MUTED, lw=1, ls=":")
    ax.set_xticks(range(-24, 25, 6), [f"{h % 24:02d}" for h in range(-24, 25, 6)])
    ax.set_ylim(0, 10.5)
    ax.set_xlabel("UTC hour (10 May → 11 May 2024)", color=MUTED)
    ax.set_ylabel("Kp (GFZ)", color=MUTED)
    ax.set_title("Storm strength: Kp 9 is the top of the scale (orange: Kp ≥ 8)", fontsize=10.5, color=INK)
    ax.grid(axis="y", color=GRID)

    ax = fig.add_subplot(gs[0, 1])
    snap = br["v"][:, :, 0]
    mesh = ax.pcolormesh(br["blon"], br["blat"], snap, shading="nearest", cmap="Blues", vmin=0, vmax=90)
    cs = ax.contour(br["blon"], br["blat"], br["dlat"], levels=[-15, 0, 15], colors=[MUTED, ORANGE, MUTED],
                    linestyles=["--", "-", "--"], linewidths=1.3)
    ax.clabel(cs, fmt={-15: "−15° dip lat", 0: "dip equator", 15: "+15°"}, fontsize=8)
    ax.set_aspect("equal")
    ax.set_title("Brazil 00:00 UTC 11 May (~21 LT): VTEC with dip equator\nand the quiet-time crest lines (±15°)",
                 fontsize=10.5, color=INK)
    ax.set_xlabel("Longitude (°)", color=MUTED)
    ax.set_ylabel("Latitude (°)", color=MUTED)
    fig.colorbar(mesh, ax=ax, label="VTEC (TECU)", shrink=0.8)

    ax = fig.add_subplot(gs[1, 0])
    for (label, (bins, prof)), color in zip(profiles.items(), (ORANGE, BLUE)):
        ax.plot(bins, prof, color=color, lw=2, label=label)
    for s in (-QUIET_CREST_DIPLAT, QUIET_CREST_DIPLAT):
        ax.axvline(s, color=MUTED, ls="--", lw=1)
    ax.axvline(0, color=INK, lw=0.8)
    ax.set_xlabel("Dip latitude (°)", color=MUTED)
    ax.set_ylabel("Median VTEC (TECU)", color=MUTED)
    ax.set_title("Brazil: VTEC across the magnetic equator (dashed: quiet-time crests)", fontsize=10.5, color=INK)
    ax.legend(fontsize=8, loc="upper left")
    ax.grid(color=GRID)

    ax = fig.add_subplot(gs[1, 1])
    for name, color in (("Brazil", BLUE), ("India", ORANGE)):
        lm = results[name]["lt_med"]
        ax.plot(np.arange(24) + 0.5, lm, color=color, lw=2)
        k = np.nanargmax(lm)
        ax.text(k + 0.8, lm[k], name, color=INK, fontsize=9, va="bottom")
    ax.set_xticks(range(0, 25, 3))
    ax.set_xlabel("Local time (h)", color=MUTED)
    ax.set_ylabel("Median VTEC (TECU)", color=MUTED)
    ax.set_title("Daily cycle on 11 May 2024 by local time", fontsize=10.5, color=INK)
    ax.grid(color=GRID)

    fig.suptitle("Physical sanity check, 11 May 2024 storm day (Madrigal GNSS TEC, real data)", fontsize=12, color=INK)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=130)
    print(f"\nsaved {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
