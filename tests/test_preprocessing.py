
import numpy as np
import pytest

from src.preprocessing import (
    clean_array,
    normalize_longitude,
    remove_invalid_coordinates,
    create_coverage_mask,
)


def test_clean_array():
    result = clean_array([1.0, np.inf, -np.inf, 3.0])

    np.testing.assert_allclose(result[[0, 3]], [1.0, 3.0])
    assert np.isnan(result[1])
    assert np.isnan(result[2])


def test_clean_array_with_nan():
    result = clean_array([1.0, np.nan, 3.0])

    assert np.isnan(result[1])

def normalize_longitude(longitude):
    """Normalize finite longitude values to [-180, 180)."""
    longitude = np.asarray(longitude, dtype=float)

    result = np.full(longitude.shape, np.nan, dtype=float)
    valid = np.isfinite(longitude)

    result[valid] = ((longitude[valid] + 180) % 360) - 180

    return result


def normalize_longitude(longitude):
    """Normalize finite longitude values to [-180, 180)."""
    longitude = np.asarray(longitude, dtype=float)

    result = np.full(longitude.shape, np.nan, dtype=float)
    valid = np.isfinite(longitude)

    result[valid] = (
        (longitude[valid] + 180) % 360
    ) - 180

    return result


def test_remove_invalid_coordinates():
    lat, lon = remove_invalid_coordinates(
        [10, 95, 20, np.nan],
        [190, 30, np.inf, 40],
    )

    np.testing.assert_allclose(lat, [10])
    np.testing.assert_allclose(lon, [-170])


def test_remove_invalid_coordinates_boundaries():
    lat, lon = remove_invalid_coordinates(
        [-90, 90, 91],
        [-180, 180, 0],
    )

    np.testing.assert_allclose(lat, [-90, 90])
    np.testing.assert_allclose(lon, [-180, -180])


def test_remove_invalid_coordinates_shape_mismatch():
    with pytest.raises(ValueError):
        remove_invalid_coordinates(
            [10, 20],
            [30],
        )


def test_create_coverage_mask():
    result = create_coverage_mask(
        [1.0, np.nan, np.inf, 4.0]
    )

    np.testing.assert_array_equal(
        result, [True, False, False, True]
    )


def test_empty_array():
    result = clean_array([])

    assert result.size == 0


def test_coverage_mask_empty_array():
    result = create_coverage_mask([])

    assert result.size == 0
def test_normalize_longitude_invalid_values():
    result = normalize_longitude(
        [190, np.nan, np.inf, -190]
    )

    np.testing.assert_allclose(
        result[[0, 3]], [-170, 170]
    )

    assert np.isnan(result[1])
    assert np.isnan(result[2])