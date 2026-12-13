import numpy as np


def mean_baseline(known_values, target_count):
    """Fill target locations with the mean of known values."""
    values = np.asarray(known_values, dtype=float)
    values = values[np.isfinite(values)]

    if len(values) == 0:
        return np.full(target_count, np.nan)

    return np.full(target_count, np.mean(values))


def nearest_neighbor_baseline(
    known_lat,
    known_lon,
    known_values,
    target_lat,
    target_lon,
):
    """Estimate target values using the nearest known location."""
    from src.reconstruction.idw import haversine_distance

    known_lat = np.asarray(known_lat, dtype=float)
    known_lon = np.asarray(known_lon, dtype=float)
    known_values = np.asarray(known_values, dtype=float)

    target_lat = np.asarray(target_lat, dtype=float)
    target_lon = np.asarray(target_lon, dtype=float)

    valid = (
        np.isfinite(known_lat)
        & np.isfinite(known_lon)
        & np.isfinite(known_values)
    )

    known_lat = known_lat[valid]
    known_lon = known_lon[valid]
    known_values = known_values[valid]

    if len(known_values) == 0:
        return np.full(target_lat.shape, np.nan)

    estimates = np.full(target_lat.shape, np.nan)

    for index in np.ndindex(target_lat.shape):
        distances = haversine_distance(
            known_lat,
            known_lon,
            target_lat[index],
            target_lon[index],
        )
        estimates[index] = known_values[np.argmin(distances)]

    return estimates
