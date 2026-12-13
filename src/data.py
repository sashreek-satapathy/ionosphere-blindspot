
from pathlib import Path

import h5py
import numpy as np
import pandas as pd

from src.preprocessing import normalize_longitude


# Project directories
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DATA_DIR = PROJECT_ROOT / "data" / "processed"

REQUIRED_DATASETS = [
    "gps240511g.003.hdf5",
    "site_20240511.002.h5",
    "roti_132_2024.h5",
]

# Canonical observation schema
OBSERVATION_COLUMNS = [
    "station_id",
    "lat",
    "lon",
    "timestamp",
    "observable",
    "value",
    "quality_flag",
    "source",
]

# Quality flags are bit flags:
# 0 = accepted
# 1 = invalid latitude or longitude
# 2 = invalid timestamp
# 4 = non-finite measurement
# 8 = ROTI outside the accepted range [0, 10] TECU/min


def _dataset_path(filename):
    """Return a required dataset path or raise a clear error."""
    filepath = RAW_DATA_DIR / filename

    if not filepath.is_file():
        raise FileNotFoundError(
            f"Required dataset not found: {filepath}"
        )

    return filepath


def _empty_observations():
    """Return an empty DataFrame with the canonical schema."""
    return pd.DataFrame(columns=OBSERVATION_COLUMNS)


def _quality_flags(
    latitude,
    longitude,
    timestamp,
    values,
    roti_range_check=False,
):
    """Generate bitwise QA flags without silently dropping records."""
    latitude = np.asarray(latitude, dtype=float)
    longitude = np.asarray(longitude, dtype=float)
    timestamp = np.asarray(timestamp, dtype=float)
    values = np.asarray(values, dtype=float)

    if not (
        latitude.shape
        == longitude.shape
        == timestamp.shape
        == values.shape
    ):
        raise ValueError(
            "Latitude, longitude, timestamp and values "
            "must have matching shapes."
        )

    flags = np.zeros(values.shape, dtype=np.uint8)

    invalid_coordinates = (
        ~np.isfinite(latitude)
        | ~np.isfinite(longitude)
        | (latitude < -90)
        | (latitude > 90)
        | (longitude < -180)
        | (longitude >= 180)
    )
    flags[invalid_coordinates] |= 1

    flags[~np.isfinite(timestamp)] |= 2
    flags[~np.isfinite(values)] |= 4

    if roti_range_check:
        outside_range = (
            np.isfinite(values)
            & ((values < 0) | (values > 10))
        )
        flags[outside_range] |= 8

    return flags


def check_datasets():
    """Check whether all required datasets are available."""
    available = []
    missing = []

    print("\nIONOSPHERE BLINDSPOT - DATA CHECK")
    print("-" * 45)

    for filename in REQUIRED_DATASETS:
        filepath = RAW_DATA_DIR / filename

        if filepath.is_file():
            print(f"[FOUND]   {filename}")
            available.append(filepath)
        else:
            print(f"[MISSING] {filename}")
            missing.append(filename)

    print("-" * 45)
    print(f"Available datasets: {len(available)}")
    print(f"Missing datasets: {len(missing)}")

    return available, missing


def load_tec():
    """Load TEC grid coordinates, timestamps and measurements."""
    filepath = _dataset_path(REQUIRED_DATASETS[0])

    with h5py.File(filepath, "r") as file:
        required = [
            "Data/Array Layout/gdlat",
            "Data/Array Layout/glon",
            "Data/Array Layout/timestamps",
            "Data/Array Layout/2D Parameters/tec",
        ]

        missing = [key for key in required if key not in file]

        if missing:
            raise KeyError(
                f"Missing HDF5 datasets in {filepath.name}: {missing}"
            )

        group = file["Data/Array Layout"]

        latitude = group["gdlat"][:]
        longitude = group["glon"][:]
        timestamps = group["timestamps"][:]
        tec = group["2D Parameters/tec"][:]

    return latitude, longitude, timestamps, tec


def create_tec_observations():
    """Convert TEC grid measurements into canonical observations."""
    latitude, longitude, timestamps, tec = load_tec()

    latitude = np.asarray(latitude, dtype=float)
    longitude = normalize_longitude(longitude)
    timestamps = np.asarray(timestamps, dtype=float)
    tec = np.asarray(tec, dtype=float)

    expected_shape = (
        len(latitude),
        len(longitude),
        len(timestamps),
    )

    if tec.shape != expected_shape:
        raise ValueError(
            "Unexpected TEC array shape. "
            f"Expected {expected_shape} (latitude, longitude, time), "
            f"received {tec.shape}."
        )

    lat_grid, lon_grid = np.meshgrid(
        latitude,
        longitude,
        indexing="ij",
    )

    grid_ids = np.array(
        [
            f"grid_{i}_{j}"
            for i in range(len(latitude))
            for j in range(len(longitude))
        ],
        dtype=object,
    )

    lat_values = np.repeat(lat_grid.ravel(), len(timestamps))
    lon_values = np.repeat(lon_grid.ravel(), len(timestamps))
    time_values = np.tile(timestamps, lat_grid.size)
    measurement_values = tec.reshape(-1)

    flags = _quality_flags(
        lat_values,
        lon_values,
        time_values,
        measurement_values,
    )

    return pd.DataFrame(
        {
            "station_id": np.repeat(grid_ids, len(timestamps)),
            "lat": lat_values,
            "lon": lon_values,
            "timestamp": time_values,
            "observable": "TEC",
            "value": measurement_values,
            "quality_flag": flags,
            "source": REQUIRED_DATASETS[0],
        },
        columns=OBSERVATION_COLUMNS,
    )


def load_sites():
    """Load GNSS receiver coordinates from the site dataset."""
    filepath = _dataset_path(REQUIRED_DATASETS[1])

    with h5py.File(filepath, "r") as file:
        key = "Data/Table Layout"

        if key not in file:
            raise KeyError(
                f"Missing HDF5 dataset '{key}' in {filepath.name}"
            )

        table = file[key][:]

    required_fields = {"gdlatr", "gdlonr"}
    available_fields = set(table.dtype.names or ())
    missing_fields = required_fields - available_fields

    if missing_fields:
        raise KeyError(
            f"Missing fields in {filepath.name}: "
            f"{sorted(missing_fields)}"
        )

    latitude = np.asarray(table["gdlatr"], dtype=float)
    longitude = normalize_longitude(table["gdlonr"])

    return pd.DataFrame(
        {
            "latitude": latitude,
            "longitude": longitude,
        }
    )


def load_roti(chunk_size=2_000_000):
    """Load ROTI measurements in chunks into canonical observations."""
    chunks = []

    if not isinstance(chunk_size, int) or isinstance(chunk_size, bool):
        raise TypeError("chunk_size must be a positive integer.")

    if chunk_size <= 0:
        raise ValueError("chunk_size must be a positive integer.")

    filepath = _dataset_path(REQUIRED_DATASETS[2])

    with h5py.File(filepath, "r") as file:
        key = "Data/Table Layout"

        if key not in file:
            raise KeyError(
                f"Missing HDF5 dataset '{key}' in {filepath.name}"
            )

        dataset = file[key]
        available_fields = set(dataset.dtype.names or ())

        required_fields = {
            "ut1_unix",
            "gdlat",
            "glon",
            "roti",
        }

        missing_fields = required_fields - available_fields

        if missing_fields:
            raise KeyError(
                f"Missing fields in {filepath.name}: "
                f"{sorted(missing_fields)}"
            )

        for start in range(0, dataset.shape[0], chunk_size):
            chunk = dataset.fields(
                ["ut1_unix", "gdlat", "glon", "roti"]
            )[start:start + chunk_size]

            timestamp = np.asarray(chunk["ut1_unix"], dtype=float)
            latitude = np.asarray(chunk["gdlat"], dtype=float)
            longitude = normalize_longitude(chunk["glon"])

            # Source ROTI units: TECU/s.
            # Canonical output units: TECU/min.
            values = np.asarray(chunk["roti"], dtype=float) * 60.0

            flags = _quality_flags(
                latitude,
                longitude,
                timestamp,
                values,
                roti_range_check=True,
            )

            observations = pd.DataFrame(
                {
                    # Receiver ID is not yet verified in the source schema.
                    "station_id": pd.Series(
                        [pd.NA] * len(chunk),
                        dtype="object",
                    ),
                    "lat": latitude,
                    "lon": longitude,
                    "timestamp": timestamp,
                    "observable": "ROTI",
                    "value": values,
                    "quality_flag": flags,
                    "source": REQUIRED_DATASETS[2],
                },
                columns=OBSERVATION_COLUMNS,
            )

            chunks.append(observations)

    if not chunks:
        return _empty_observations()

    return pd.concat(chunks, ignore_index=True)


def create_observations():
    """Create canonical ROTI observations."""
    return load_roti()


if __name__ == "__main__":
    check_datasets()
