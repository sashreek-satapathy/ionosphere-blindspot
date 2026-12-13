
import numpy as np


def clean_array(data):
    """Replace invalid and infinite values with NaN."""
    array = np.array(data, dtype=float, copy=True)
    array[~np.isfinite(array)] = np.nan
    return array


def normalize_longitude(longitude):
    """Normalize finite longitude values to [-180, 180)."""
    longitude = np.asarray(longitude, dtype=float)

    result = np.full(longitude.shape, np.nan, dtype=float)
    valid = np.isfinite(longitude)

    result[valid] = ((longitude[valid] + 180) % 360) - 180

    return result


def remove_invalid_coordinates(latitude, longitude):
    """Keep only valid geographic coordinates."""
    latitude = np.asarray(latitude, dtype=float)
    longitude = normalize_longitude(longitude)

    if latitude.shape != longitude.shape:
        raise ValueError("Latitude and longitude shapes must match.")

    valid = (
        np.isfinite(latitude)
        & np.isfinite(longitude)
        & (latitude >= -90)
        & (latitude <= 90)
    )

    return latitude[valid], longitude[valid]


def create_coverage_mask(data):
    """Return True where measurements are finite and available."""
    array = np.asarray(data, dtype=float)
    return np.isfinite(array)

import numpy as np

from src.preprocessing import (
    clean_array,
    normalize_longitude,
    remove_invalid_coordinates,
    create_coverage_mask,
)

