import numpy as np


def haversine_distance(lat1, lon1, lat2, lon2):
    """Calculate geographic distance in kilometers."""
    earth_radius = 6371.0

    lat1, lon1, lat2, lon2 = map(
        np.radians, [lat1, lon1, lat2, lon2]
    )

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        np.sin(dlat / 2) ** 2
        + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2) ** 2
    )

    return 2 * earth_radius * np.arcsin(np.sqrt(a))


def idw_interpolate(
    known_lat,
    known_lon,
    known_values,
    target_lat,
    target_lon,
    power=2,
):
    """Estimate values at target locations using IDW."""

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
        distance = haversine_distance(
            known_lat,
            known_lon,
            target_lat[index],
            target_lon[index],
        )

        exact = distance < 1e-10

        if np.any(exact):
            estimates[index] = known_values[exact][0]
            continue

        weights = 1.0 / np.maximum(distance, 1e-10) ** power

        estimates[index] = np.sum(weights * known_values) / np.sum(weights)

    return estimates