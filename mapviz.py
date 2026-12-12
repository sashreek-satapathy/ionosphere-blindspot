"""Map layers for the app (issue #16): receivers, region boxes and the magnetic (dip) equator.

Pure functions that return plotly figures, so the Streamlit app and any notebook or
script draw the same map.
"""
import datetime as dt

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import ppigrf

EVENT_DATE = dt.datetime(2024, 5, 11)
SHELL_KM = 350  # thin-shell height of the Madrigal TEC product

# (lat_min, lat_max), (lon_min, lon_max) in degrees
BOXES = {
    "Brazil": ((-35, 12), (-75, -30)),
    "India": ((0, 35), (65, 100)),
}
ROLE = {"Brazil": "test bench", "India": "application"}

INK, MUTED, BLUE, ORANGE = "#191919", "#666666", "#257de0", "#f47230"


def dip_equator(lons, date=EVENT_DATE, height_km=SHELL_KM, step=0.05):
    """Latitude where the IGRF field is horizontal (inclination = 0) at each longitude.

    Searches -30..+30 degrees latitude on a fine grid; the dip equator stays inside that
    band everywhere on Earth.
    """
    lats = np.arange(-30, 30 + step / 2, step)
    out = []
    for lon in np.atleast_1d(lons):
        be, bn, bu = ppigrf.igrf(float(lon), lats, height_km, date)
        inc = np.degrees(np.arctan2(-np.ravel(bu), np.hypot(np.ravel(be), np.ravel(bn))))
        out.append(lats[np.argmin(np.abs(inc))])
    return np.array(out)


def box_outline(box):
    """Closed lat/lon outline of a region box, densified so it follows the map projection."""
    (la0, la1), (lo0, lo1) = box
    lon = np.r_[np.linspace(lo0, lo1, 30), np.full(30, lo1), np.linspace(lo1, lo0, 30), np.full(30, lo0)]
    lat = np.r_[np.full(30, la0), np.linspace(la0, la1, 30), np.full(30, la1), np.linspace(la1, la0, 30)]
    return lat, lon


def in_box(df: pd.DataFrame, box) -> pd.Series:
    (la0, la1), (lo0, lo1) = box
    return df["lat"].between(la0, la1) & df["lon"].between(lo0, lo1)


def station_map(sites: pd.DataFrame, region: str, equator_lon=None, equator_lat=None,
                pad_deg: float = 8.0) -> go.Figure:
    """Receivers, the selected region box and the dip equator, zoomed to the region.

    sites: DataFrame with lat, lon (and optionally site). Receivers inside the box are
    drawn dark, those outside grey, so the gaps inside the box stand out.
    """
    box = BOXES[region]
    inside = in_box(sites, box)
    fig = go.Figure()
    fig.add_trace(go.Scattergeo(
        lat=sites.loc[~inside, "lat"], lon=sites.loc[~inside, "lon"], mode="markers",
        marker=dict(size=4, color="#b3b3b3"), name="Receivers outside the box",
        hoverinfo="skip"))
    hover = sites.loc[inside, "site"] if "site" in sites else None
    fig.add_trace(go.Scattergeo(
        lat=sites.loc[inside, "lat"], lon=sites.loc[inside, "lon"], mode="markers",
        marker=dict(size=6, color=INK, line=dict(width=1, color="white")),
        name=f"Receivers in {region} box ({int(inside.sum())})",
        text=hover, hovertemplate="%{text}<br>%{lat:.2f}°, %{lon:.2f}°<extra></extra>"))
    blat, blon = box_outline(box)
    fig.add_trace(go.Scattergeo(lat=blat, lon=blon, mode="lines", line=dict(color=BLUE, width=2),
                                name=f"{region} box ({ROLE[region]})", hoverinfo="skip"))
    if equator_lon is not None:
        fig.add_trace(go.Scattergeo(lat=equator_lat, lon=equator_lon, mode="lines",
                                    line=dict(color=ORANGE, width=2, dash="dash"),
                                    name="Dip equator (IGRF, 350 km, 11 May 2024)", hoverinfo="skip"))
    (la0, la1), (lo0, lo1) = box
    fig.update_geos(
        projection_type="equirectangular", showland=True, landcolor="#f2f2f2",
        showocean=True, oceancolor="#ffffff", showcountries=True, countrycolor="#cccccc",
        coastlinecolor="#999999", lataxis_range=[la0 - pad_deg, la1 + pad_deg],
        lonaxis_range=[lo0 - pad_deg, lo1 + pad_deg], showframe=False)
    fig.update_layout(margin=dict(l=0, r=0, t=10, b=0), height=560,
                      legend=dict(orientation="h", yanchor="bottom", y=-0.12, x=0, font=dict(color=INK)))
    return fig
