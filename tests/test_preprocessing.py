
import numpy as np
import pytest

from src import data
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


def test_clean_array_empty():
    result = clean_array([])
    assert result.size == 0


def test_normalize_longitude():
    result = normalize_longitude([190, -190, 180, -180])

    np.testing.assert_allclose(
        result,
        [-170, 170, -180, -180],
    )


def test_normalize_longitude_invalid_values():
    result = normalize_longitude([190, np.nan, np.inf, -190])

    np.testing.assert_allclose(
        result[[0, 3]],
        [-170, 170],
    )

    assert np.isnan(result[1])
    assert np.isnan(result[2])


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
    with pytest.raises(ValueError, match="shapes must match"):
        remove_invalid_coordinates([10, 20], [30])


def test_create_coverage_mask():
    result = create_coverage_mask(
        [1.0, np.nan, np.inf, 4.0]
    )

    np.testing.assert_array_equal(
        result,
        [True, False, False, True],
    )


def test_coverage_mask_empty_array():
    result = create_coverage_mask([])
    assert result.size == 0


def test_quality_flags_invalid_timestamp():
    flags = data._quality_flags(
        [10.0, 10.0],
        [20.0, 20.0],
        [np.nan, np.inf],
        [1.0, 2.0],
    )

    np.testing.assert_array_equal(flags, [2, 2])


def test_quality_flags_nonfinite_measurement():
    flags = data._quality_flags(
        [10.0, 10.0],
        [20.0, 20.0],
        [1000.0, 1000.0],
        [np.nan, np.inf],
    )

    np.testing.assert_array_equal(flags, [4, 4])


def test_quality_flags_combined_failures():
    flags = data._quality_flags(
        [95.0],
        [20.0],
        [np.nan],
        [np.inf],
    )

    np.testing.assert_array_equal(flags, [7])


def test_quality_flags_roti_outside_range():
    flags = data._quality_flags(
        [10.0, 10.0, 10.0],
        [20.0, 20.0, 20.0],
        [1000.0, 1000.0, 1000.0],
        [-0.1, 0.5, 12.0],
        roti_range_check=True,
    )

    np.testing.assert_array_equal(flags, [8, 0, 8])
