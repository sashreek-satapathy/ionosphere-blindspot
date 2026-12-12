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
