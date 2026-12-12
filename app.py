"""IONOSPHERE BLINDSPOT: Streamlit app (issue #10 shell, #16 station map).

Run: streamlit run app.py   (expects the raw Madrigal files in data/raw/, see README)
"""
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
import streamlit as st

import mapviz

RAW = Path("data/raw")
TEC_FILE = RAW / "gps240511g.003.hdf5"
SITE_FILE = RAW / "site_20240511.002.h5"
DAY0 = pd.Timestamp("2024-05-11", tz="UTC")

st.set_page_config(page_title="Ionosphere Blindspot", layout="wide")


# Data access. Temporary readers until the shared data interface (data.py, #13/#14) lands;
# then these two functions call it instead.
@st.cache_data(show_spinner=False)
def load_sites() -> pd.DataFrame:
    with h5py.File(SITE_FILE, "r") as f:
        t = f["Data/Table Layout"][:]
    return pd.DataFrame({"site": t["gps_site"].astype(str), "lat": t["gdlatr"], "lon": t["gdlonr"]})


@st.cache_resource(show_spinner="Reading the TEC file...")
def load_box_tec(region: str):
    """VTEC cube for one region box: (lat, lon, time), NaN where there is no data."""
    (la0, la1), (lo0, lo1) = mapviz.BOXES[region]
    with h5py.File(TEC_FILE, "r") as f:
        g = f["Data/Array Layout"]
        lat, lon = g["gdlat"][:], g["glon"][:]
        la, lo = (lat >= la0) & (lat <= la1), (lon >= lo0) & (lon <= lo1)
        tec = g["2D Parameters/tec"][np.where(la)[0].min():np.where(la)[0].max() + 1]
    return lat[la], lon[lo], tec[:, lo, :]


@st.cache_data(show_spinner="Computing the dip equator...")
def equator(region: str):
    (_, _), (lo0, lo1) = mapviz.BOXES[region]
    lons = np.arange(lo0 - 10, lo1 + 10.5, 1.0)
    return lons, mapviz.dip_equator(lons)


# Header
st.title("Ionosphere Blindspot")
st.caption('Blind Spot Hackathon 2026 · Kickoff phrase: **"After the headlines."** · '
           "Research prototype, not for navigation, aviation or safety use.")
st.markdown(
    "The **10–11 May 2024 superstorm** made headlines when GPS guidance failed on farms, then the news moved on. "
    "The low-latitude ionosphere, where GNSS is disrupted most, is still the least-observed on Earth. "
    "This tool shows where the receiver network leaves blind spots and where new receivers would close them.")

missing = [p.name for p in (TEC_FILE, SITE_FILE) if not p.exists()]
if missing:
    st.error(f"Missing data files in `data/raw/`: {', '.join(missing)}. See the README section *Data and provenance*.")
    st.stop()

# Controls
with st.sidebar:
    st.header("View")
    region = st.radio("Region", list(mapviz.BOXES), format_func=lambda r: f"{r} ({mapviz.ROLE[r]})")
    default_t = {"Brazil": 0, "India": 15 * 12 + 6}[region]  # ~21 local time in each box
    labels = [f"{i // 12:02d}:{5 * (i % 12):02d}" for i in range(288)]
    step = labels.index(st.select_slider(
        "Time on 11 May 2024 (UTC)", options=labels, value=labels[default_t], key=f"time_{region}",
        help="5-minute steps. Default is about 21 local time in the box."))
    when = DAY0 + pd.Timedelta(minutes=5 * step)
    st.markdown(f"**{when:%H:%M} UTC** (≈ {(when + pd.Timedelta(hours=np.mean(mapviz.BOXES[region][1]) / 15)):%H:%M} local)")
    st.divider()
    st.caption("All data is real: Madrigal GNSS TEC for 11 May 2024. Nothing on this page is synthetic.")

sites = load_sites()
blat, blon, cube = load_box_tec(region)
snap = cube[:, :, step]
n_cells = snap.size
n_data = int(np.isfinite(snap).sum())
inside = mapviz.in_box(sites, mapviz.BOXES[region])

tab_map, tab_unc, tab_place, tab_bench, tab_data = st.tabs(
    ["Network map", "Uncertainty", "Placement", "Benchmark", "Data & sources"])

with tab_map:
    rarely = int((np.isfinite(cube).mean(axis=2) < 0.1).sum())
    c1, c2, c3 = st.columns(3)
    c1.metric("Receivers in box", f"{int(inside.sum())}")
    c2.metric("Cells with data now", f"{100 * n_data / n_cells:.0f}%",
              help=f"{n_data} of {n_cells} map cells (1° × 1°) have a measurement at {when:%H:%M} UTC.")
    c3.metric("Rarely observed cells", f"{100 * rarely / n_cells:.0f}%",
              help=f"{rarely} of {n_cells} cells have data less than 10% of the day: the blind spots.")
    lons, lats = equator(region)
    st.plotly_chart(mapviz.station_map(sites, region, lons, lats), width="stretch",
                    config={"scrollZoom": False, "displaylogo": False})
    st.caption("Dark dots: receivers inside the box. Grey: outside. Dashed orange: magnetic (dip) equator, "
               "where the equatorial ionization anomaly is centred.")

with tab_unc:
    st.info("Reconstruction and uncertainty map: arrives with the GPR model (#19, #22).")

with tab_place:
    st.info("Suggested receiver sites: arrives with the placement policies (#28, #29). "
            "Random and farthest-point baselines are ready in `placement.py`.")

with tab_bench:
    st.info("Benchmark scorecard: arrives with the experiment runner (#26, #33). Scores come from `evaluation.py`.")

with tab_data:
    st.markdown(
        "- **TEC:** Madrigal GNSS TEC, binned 1° × 1° × 5 min (`gps240511g.003.hdf5`), 11 May 2024.\n"
        "- **Receivers:** Madrigal site list (`site_20240511.002.h5`).\n"
        "- **Dip equator:** IGRF via `ppigrf`, 350 km, 11 May 2024.\n"
        "- Data citation: Anthea Coster, MIT/Haystack Observatory. (2024) Data from the CEDAR Madrigal database.\n\n"
        "Full provenance, checksums and references are in the repository README.")
