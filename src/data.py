
from pathlib import Path

import h5py
import numpy as np
import pandas as pd


# Project directories
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DATA_DIR = PROJECT_ROOT / "data" / "processed"


# Required datasets
REQUIRED_DATASETS = [
    "gps240511g.003.hdf5",
    "site_20240511.002.h5",
    "roti_132_2024.h5",
]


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
    filepath = RAW_DATA_DIR / REQUIRED_DATASETS[0]

    with h5py.File(filepath, "r") as file:
        group = file["Data/Array Layout"]

        latitude = group["gdlat"][:]
        longitude = group["glon"][:]
        timestamps = group["timestamps"][:]
        tec = group["2D Parameters/tec"][:]

    return latitude, longitude, timestamps, tec

def create_tec_observations():
    """Convert the TEC grid into a normalized observation table."""
    latitude, longitude, timestamps, tec = load_tec()

    lat_grid, lon_grid = np.meshgrid(
        latitude,
        longitude,
        indexing="ij",
    )

    time_count = len(timestamps)

    observations = pd.DataFrame({
        "latitude": np.repeat(lat_grid.ravel(), time_count),
        "longitude": np.repeat(lon_grid.ravel(), time_count),
        "timestamp": np.tile(timestamps, lat_grid.size),
        "tec": tec.reshape(-1),
    })

    observations = observations.replace(
        [np.inf, -np.inf], np.nan
    )

    observations = observations.dropna(
        subset=["latitude", "longitude", "timestamp", "tec"]
    )

    observations = observations[
        observations["latitude"].between(-90, 90)
        & observations["longitude"].between(-180, 180)
    ].copy()

    return observations.reset_index(drop=True)


def load_sites():
    """Load GNSS receiver coordinates."""
    filepath = RAW_DATA_DIR / REQUIRED_DATASETS[1]

    with h5py.File(filepath, "r") as file:
        table = file["Data/Table Layout"][:]

    return pd.DataFrame({
        "latitude": table["gdlatr"],
        "longitude": table["gdlonr"],
    })

def load_roti():
    """Load ROTI measurements in chunks and filter invalid records."""
    filepath = RAW_DATA_DIR / REQUIRED_DATASETS[2]
    chunks = []

    with h5py.File(filepath, "r") as file:
        dataset = file["Data/Table Layout"]

        for start in range(0, dataset.shape[0], 2_000_000):
            chunk = dataset.fields(
                ["ut1_unix", "gdlat", "glon", "roti"]
            )[start:start + 2_000_000]

            observations = pd.DataFrame({
                "timestamp": chunk["ut1_unix"],
                "latitude": chunk["gdlat"],
                "longitude": chunk["glon"],
                "roti_tecu_per_min": chunk["roti"] * 60.0,
            })

            observations = observations.replace(
                [np.inf, -np.inf], np.nan
            )

            observations = observations.dropna()

            observations = observations[
                observations["latitude"].between(-90, 90)
                & observations["longitude"].between(-180, 180)
                & observations["roti_tecu_per_min"].between(0, 10)
            ]

            if not observations.empty:
                chunks.append(observations)

    columns = [
        "timestamp",
        "latitude",
        "longitude",
        "roti_tecu_per_min",
    ]

    if not chunks:
        return pd.DataFrame(columns=columns)

    return pd.concat(chunks, ignore_index=True)



def create_observations():
    """Create a normalized ROTI observation table."""
    _, missing = check_datasets()

    if missing:
        raise FileNotFoundError(
            "Missing required datasets: " + ", ".join(missing)
        )

    observations = load_roti()

    observations = observations.replace(
        [np.inf, -np.inf], np.nan
    )

    observations = observations.dropna(
        subset=["timestamp", "latitude", "longitude",
                "roti_tecu_per_min"]
    )

    observations = observations[
        observations["latitude"].between(-90, 90)
        & observations["longitude"].between(-180, 180)
        & observations["roti_tecu_per_min"].between(0, 10)
    ].copy()

    return observations.reset_index(drop=True)


if __name__ == "__main__":
    check_datasets()

from src.preprocessing import clean_array, create_coverage_mask


def test_clean_array():
    result = clean_array([1.0, np.inf, -np.inf, 3.0])
    np.testing.assert_allclose(
        result[[0, 3]], [1.0, 3.0]
    )
    assert np.isnan(result[1])
    assert np.isnan(result[2])


def test_create_coverage_mask():
    result = create_coverage_mask([1.0, np.nan, np.inf, 4.0])
    np.testing.assert_array_equal(
        result, [True, False, False, True]
    )