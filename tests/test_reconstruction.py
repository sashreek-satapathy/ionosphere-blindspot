import numpy as np
import pandas as pd

from model import IDW


def test_idw_returns_exact_value_at_known_location():
    obs = pd.DataFrame({
        "lat": [0, 1],
        "lon": [0, 1],
        "value": [10, 20],
        "observable": ["vtec", "vtec"],
        "quality_flag": [0, 0],
        "timestamp": [pd.Timestamp("2024-05-11", tz="UTC")] * 2,
    })

    mean, _ = IDW().fit(obs).predict([0], [0])

    np.testing.assert_allclose(mean, [10])


def test_idw_uses_nearest_observation():
    obs = pd.DataFrame({
        "lat": [0, 10],
        "lon": [0, 10],
        "value": [10, 20],
        "observable": ["vtec", "vtec"],
        "quality_flag": [0, 0],
        "timestamp": [pd.Timestamp("2024-05-11", tz="UTC")] * 2,
    })

    mean, _ = IDW().fit(obs).predict([0.1], [0.1])

    assert mean[0] < 15