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
                      legend=dict(orientation="h", yanchor="bottom", y=-0.12, x=0, bgcolor="white",
                                  font=dict(color=INK)))  # white like the map, so dark symbols show in either theme
    return fig


# Field layers (#21, #23). One hue per layer, light = low, dark = high.
LAYERS = {
    "Estimate": dict(unit="VTEC (TECU)", scale="Blues",
                     about="Reconstructed vertical TEC from the Gaussian process fitted at this time step."),
    "Uncertainty": dict(unit="Reducible std (TECU)", scale="Oranges",
                        about="Model uncertainty above the noise floor: the part new receivers can reduce."),
    "Coverage": dict(unit="Measured now", scale=[[0, "#f7f7f7"], [0.5, "#f7f7f7"], [0.5, "#8c8c8c"], [1, "#8c8c8c"]],
                     about="Cells with a measurement at this time step. Coverage is data, not model confidence."),
    "Blind-spot score": dict(unit="Blind-spot score (0–1)", scale="Purples",
                             about="Equal thirds of reducible std, distance to the nearest receiver and the share "
                                   "of the day without data. Higher = weaker monitoring."),
}


def cell_geojson(lat, lon, size_deg: float = 1.0) -> dict:
    """GeoJSON squares for a regular grid (cell centres on lat x lon), id = flat index.

    Rings run clockwise, as plotly's geo maps expect."""
    h = size_deg / 2
    feats = []
    for i, la in enumerate(lat):
        for j, lo in enumerate(lon):
            ring = [[lo - h, la - h], [lo - h, la + h], [lo + h, la + h], [lo + h, la - h], [lo - h, la - h]]
            feats.append({"type": "Feature", "id": str(i * len(lon) + j),
                          "geometry": {"type": "Polygon", "coordinates": [ring]}})
    return {"type": "FeatureCollection", "features": feats}


def circle(lat0: float, lon0: float, radius_km: float, n: int = 73):
    """Lat/lon points of a great circle of radius_km around (lat0, lon0), closed."""
    r = 6371.0
    d, p1, l1 = radius_km / r, np.radians(lat0), np.radians(lon0)
    b = np.linspace(0, 2 * np.pi, n)
    p2 = np.arcsin(np.sin(p1) * np.cos(d) + np.cos(p1) * np.sin(d) * np.cos(b))
    l2 = l1 + np.arctan2(np.sin(b) * np.sin(d) * np.cos(p1), np.cos(d) - np.sin(p1) * np.sin(p2))
    return np.degrees(p2), np.degrees(l2)


def layer_map(sites: pd.DataFrame, region: str, lat, lon, values, layer: str, geojson=None,
              equator_lon=None, equator_lat=None, zmax=None, suggested: pd.DataFrame | None = None,
              hidden=None, show_receivers: bool = True, view_km: float | None = None,
              removed: pd.DataFrame | None = None) -> go.Figure:
    """The station map with a field layer underneath, lost cells and numbered suggested sites on top.

    values: (len(lat), len(lon)) grid. hidden: boolean grid of cells whose data was lost in the data-loss test.
    removed: receivers removed in the data-loss test (lat, lon), drawn as crosses.
    suggested: ranked sites with lat, lon, rank (and optionally place, km_to_receiver).
    view_km: if given, a dotted circle of that radius around each suggested site (what it can see).
    """
    spec = LAYERS[layer]
    lat, lon, values = np.asarray(lat), np.asarray(lon), np.asarray(values, dtype=float)
    geojson = geojson or cell_geojson(lat, lon)
    LAT, LON = np.meshgrid(lat, lon, indexing="ij")
    fig = station_map(sites if show_receivers else sites.iloc[:0], region, equator_lon, equator_lat)
    if not show_receivers:
        fig.data = tuple(t for t in fig.data if not str(t.name).startswith("Receivers"))
    binary = layer == "Coverage"
    colorbar = dict(title=dict(text=spec["unit"], side="right"), thickness=12, len=0.75, outlinewidth=0)
    if binary:
        colorbar.update(tickvals=[0.25, 0.75], ticktext=["No data", "Measured"])
    field = go.Choropleth(
        geojson=geojson, locations=[str(n) for n in range(values.size)], z=values.ravel(),
        colorscale=spec["scale"], zmin=0, zmax=1 if binary or layer == "Blind-spot score" else zmax,
        marker_line_width=0, colorbar=colorbar, customdata=np.c_[LAT.ravel(), LON.ravel()],
        hovertemplate=("%{customdata[0]:.0f}°, %{customdata[1]:.0f}°<br>"
                       + ("%{z:.0f}" if binary else "%{z:.2f}") + f" {spec['unit']}<extra></extra>"),
        name=layer, showscale=True)
    fig.add_trace(field)
    fig.data = (fig.data[-1],) + fig.data[:-1]  # field underneath everything else
    if hidden is not None and np.any(hidden):
        h = np.asarray(hidden, dtype=bool)
        fig.add_trace(go.Scattergeo(lat=LAT[h], lon=LON[h], mode="markers", hoverinfo="skip",
                                    marker=dict(symbol="square-open", size=7, color=INK, line=dict(width=1)),
                                    name=f"Lost with the removed receivers ({int(h.sum())} cells)"))
    if show_receivers and removed is not None and len(removed):
        fig.add_trace(go.Scattergeo(lat=removed["lat"], lon=removed["lon"], mode="markers", hoverinfo="skip",
                                    marker=dict(symbol="x-thin", size=7, color=MUTED, line=dict(width=1.5, color=MUTED)),
                                    name=f"Receivers removed ({len(removed)})"))
    if view_km and suggested is not None and len(suggested):
        ring_lat, ring_lon = [], []
        for la, lo in zip(suggested["lat"], suggested["lon"]):
            cl, co = circle(la, lo, view_km)
            ring_lat += list(cl) + [None]
            ring_lon += list(co) + [None]
        fig.add_trace(go.Scattergeo(lat=ring_lat, lon=ring_lon, mode="lines", hoverinfo="skip",
                                    line=dict(color=INK, width=1, dash="dot"),
                                    name=f"What each new receiver sees ({view_km:.0f} km)"))
    if suggested is not None and len(suggested):
        place = suggested["place"] if "place" in suggested else [""] * len(suggested)
        km = suggested["km_to_receiver"] if "km_to_receiver" in suggested else [np.nan] * len(suggested)
        fig.add_trace(go.Scattergeo(
            lat=suggested["lat"], lon=suggested["lon"], mode="markers+text",
            text=suggested["rank"].astype(str), textposition="top right",
            textfont=dict(color=INK, size=13), customdata=np.c_[place, km],
            marker=dict(symbol="star", size=18, color=INK, line=dict(width=1.5, color="white")),
            hovertemplate="Site %{text}: %{customdata[0]}<br>%{lat:.0f}°, %{lon:.0f}°<br>"
                          "%{customdata[1]:.0f} km to the nearest receiver<extra></extra>",
            name=f"Suggested new receivers ({len(suggested)})"))
    fig.update_layout(height=600)
    return fig
