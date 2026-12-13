
import numpy as np

from src.reconstruction.idw import idw_interpolate
from src.reconstruction.baselines import (
    mean_baseline,
    nearest_neighbor_baseline,
)


def test_idw_returns_exact_value_at_known_location():
    result = idw_interpolate(
        known_lat=[0, 1],
        known_lon=[0, 1],
        known_values=[10, 20],
        target_lat=[0],
        target_lon=[0],
    )

    np.testing.assert_allclose(result, [10])


def test_mean_baseline_ignores_nan():
    result = mean_baseline([10, 20, np.nan], 2)

    np.testing.assert_allclose(result, [15, 15])


def test_nearest_neighbor_selects_closest_site():
    result = nearest_neighbor_baseline(
        known_lat=[0, 10],
        known_lon=[0, 10],
        known_values=[10, 20],
        target_lat=[0.1],
        target_lon=[0.1],
    )

    np.testing.assert_allclose(result, [10])
