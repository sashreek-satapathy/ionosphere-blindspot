import numpy as np
import pandas as pd
import pytest

import mapviz


def test_dip_equator_matches_igrf_values_for_the_event():
    # Values from the physics check (IGRF-14, 350 km, 11 May 2024)
    lat = mapviz.dip_equator([-75, -50, -30, 77])
    assert lat == pytest.approx([-10.95, -0.15, 8.85, 6.95], abs=0.1)


def test_box_outline_is_closed_and_on_the_edges():
    lat, lon = mapviz.box_outline(mapviz.BOXES["Brazil"])
    assert (lat[0], lon[0]) == pytest.approx((lat[-1], lon[-1]))
    assert lat.min() == -35 and lat.max() == 12 and lon.min() == -75 and lon.max() == -30


def test_station_map_counts_receivers_inside_box():
    sites = pd.DataFrame({"site": ["a", "b", "c"], "lat": [-10, 5, 40], "lon": [-50, -70, 10]})
    fig = mapviz.station_map(sites, "Brazil", np.array([-80.0, -20.0]), np.array([-12.0, 9.0]))
    names = [t.name for t in fig.data]
    assert "Receivers in Brazil box (2)" in names
    assert any(n.startswith("Dip equator") for n in names)


def test_cell_geojson_squares_are_closed_and_clockwise():
    gj = mapviz.cell_geojson(np.array([0.0, 1.0]), np.array([10.0, 11.0, 12.0]))
    assert len(gj["features"]) == 6
    ring = np.array(gj["features"][4]["geometry"]["coordinates"][0])  # row 1, col 1: centre (1, 11)
    assert (ring[0] == ring[-1]).all()
    assert ring[:, 0].min() == 10.5 and ring[:, 1].max() == 1.5
    x, y = ring[:, 0], ring[:, 1]
    assert np.sum(x[:-1] * y[1:] - x[1:] * y[:-1]) < 0  # negative signed area = clockwise


def test_layer_map_puts_field_under_markers_and_numbers_sites():
    sites = pd.DataFrame({"site": ["a", "b"], "lat": [-10.0, 40.0], "lon": [-50.0, 0.0]})
    lat, lon = np.arange(-35.0, 13.0), np.arange(-75.0, -29.0)
    vals = np.random.default_rng(0).uniform(0, 1, (lat.size, lon.size))
    hidden = np.zeros_like(vals, bool)
    hidden[:2, :3] = True
    sug = pd.DataFrame({"lat": [-5.0, -20.0], "lon": [-60.0, -45.0], "rank": [1, 2], "place": ["X", "Y"],
                        "km_to_receiver": [500.0, 400.0]})
    fig = mapviz.layer_map(sites, "Brazil", lat, lon, vals, "Blind-spot score", suggested=sug, hidden=hidden)
    assert fig.data[0].type == "choropleth" and len(fig.data[0].z) == vals.size
    assert fig.data[0].zmax == 1
    assert list(fig.data[-1].text) == ["1", "2"]
    assert any(t.name.startswith("Hidden") and len(t.lat) == 6 for t in fig.data)
    fig2 = mapviz.layer_map(sites, "Brazil", lat, lon, vals, "Estimate", zmax=90, show_receivers=False)
    assert not any(str(t.name).startswith("Receivers") for t in fig2.data)


def test_view_circles_are_drawn_at_the_right_distance():
    from placement import haversine_km

    la, lo = mapviz.circle(-10, -50, 536)
    assert np.allclose(haversine_km(-10, -50, la, lo), 536, atol=0.5)
    sites = pd.DataFrame({"site": ["a"], "lat": [-10.0], "lon": [-50.0]})
    lat, lon = np.arange(-35.0, 13.0), np.arange(-75.0, -29.0)
    sug = pd.DataFrame({"lat": [-5.0, -20.0], "lon": [-60.0, -45.0], "rank": [1, 2]})
    fig = mapviz.layer_map(sites, "Brazil", lat, lon, np.zeros((lat.size, lon.size)), "Estimate",
                           suggested=sug, view_km=536)
    rings = [t for t in fig.data if str(t.name).startswith("What each new receiver sees")]
    assert len(rings) == 1 and sum(v is None for v in rings[0].lat) == 2
