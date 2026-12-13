"""Data layer (#13, #14): Madrigal files to the canonical observations table.

One sample end to end: create_observations("Brazil", step=0) returns gridded VTEC at that 5-minute step
and the ROTI rows from the same 5 minutes, for the region plus a 5 deg margin, with the columns
station_id, lat, lon, timestamp (UTC), observable ("vtec" or "roti"), value, quality_flag, source.
Rows that fail QA stay in with a nonzero quality_flag (bits below); models keep quality_flag == 0.
Run python data.py to check the files and load one sample.
"""
from pathlib import Path
import warnings

import h5py
import numpy as np
import pandas as pd

from preprocessing import normalize_longitude


# Project directories
PROJECT_ROOT = Path(__file__).resolve().parent
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DATA_DIR = PROJECT_ROOT / "data" / "processed"

REQUIRED_DATASETS = [
    "gps240511g.003.hdf5",
    "site_20240511.002.h5",
    "roti_132_2024.h5",
]

TEC_STEP_SECONDS = 300  # Madrigal TEC maps and ROTI rows are both stamped every 5 minutes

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


# Quality flag bits:
# 1  = invalid coordinates
# 2  = invalid timestamp
# 4  = non-finite measurement
# 8  = ROTI outside [0, 10] TECU/min
# 16 = TEC uncertainty above 5 TECU
# 32 = TEC spike above 25 TECU from 3x3 neighbour median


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
    dtec=None,
    spike_mask=None,
):
    """Generate bitwise QA flags without dropping records."""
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

    if dtec is not None:
        dtec = np.asarray(dtec, dtype=float)

        if dtec.shape != values.shape:
            raise ValueError(
                "dtec must have the same shape as values."
            )

        flags[np.isfinite(dtec) & (dtec > 5.0)] |= 16

    if spike_mask is not None:
        spike_mask = np.asarray(spike_mask, dtype=bool)

        if spike_mask.shape != values.shape:
            raise ValueError(
                "spike_mask must have the same shape as values."
            )

        flags[spike_mask] |= 32

    return flags


def _tec_spike_mask(values):
    """Flag spikes using the median of the surrounding 3x3 neighbours.

    The centre cell is excluded. At least three finite neighbours
    are required. A spike is more than 25 TECU from the median.
    """
    values = np.asarray(values, dtype=float)

    if values.ndim != 2:
        raise ValueError("TEC snapshot must be a 2D array.")

    padded = np.pad(values, 1, constant_values=np.nan)

    neighbours = np.stack([
        padded[
            1 + i:1 + i + values.shape[0],
            1 + j:1 + j + values.shape[1],
        ]
        for i in (-1, 0, 1)
        for j in (-1, 0, 1)
        if (i, j) != (0, 0)
    ])

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        median = np.nanmedian(neighbours, axis=0)

    neighbour_count = np.isfinite(neighbours).sum(axis=0)

    return (
        np.isfinite(values)
        & (neighbour_count >= 3)
        & (np.abs(values - median) > 25.0)
    )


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


def _time_indices(timestamps, step=None, start_time=None, end_time=None):
    """Return time indices selected by index and/or UTC time bounds."""
    timestamps = np.asarray(timestamps, dtype=float)
    mask = np.ones(len(timestamps), dtype=bool)

    if step is not None:
        if (
            isinstance(step, bool)
            or not isinstance(step, (int, np.integer))
            or step < 0
            or step >= len(timestamps)
        ):
            raise ValueError(
                "step must be a valid non-negative time index."
            )

        mask[:] = False
        mask[step] = True

    utc_timestamps = pd.to_datetime(
        timestamps,
        unit="s",
        utc=True,
    )

    if start_time is not None:
        start = pd.to_datetime(start_time, utc=True)
        mask &= utc_timestamps >= start

    if end_time is not None:
        end = pd.to_datetime(end_time, utc=True)
        mask &= utc_timestamps <= end

    if start_time is not None and end_time is not None:
        if pd.to_datetime(start_time, utc=True) > pd.to_datetime(
            end_time, utc=True
        ):
            raise ValueError("start_time must not be after end_time.")

    return np.flatnonzero(mask)


def create_tec_observations(
    region=None,
    pad_deg=5,
    step=None,
    start_time=None,
    end_time=None,
):
    """Create TEC observations using selective HDF5 snapshot reading.

    Only the selected time snapshots and geographic grid window are
    read into memory. A one-cell border is included around the
    selected area so 3x3 spike detection uses surrounding neighbours.
    """
    from mapviz import BOXES

    if (
        isinstance(pad_deg, bool)
        or not isinstance(pad_deg, (int, float, np.integer, np.floating))
        or not np.isfinite(pad_deg)
        or pad_deg < 0
    ):
        raise ValueError(
            "pad_deg must be a non-negative finite number."
        )

    filepath = _dataset_path(REQUIRED_DATASETS[0])

    required = [
        "Data/Array Layout/gdlat",
        "Data/Array Layout/glon",
        "Data/Array Layout/timestamps",
        "Data/Array Layout/2D Parameters/tec",
        "Data/Array Layout/2D Parameters/dtec",
    ]

    with h5py.File(filepath, "r") as file:
        missing = [key for key in required if key not in file]

        if missing:
            raise KeyError(
                f"Missing HDF5 datasets in {filepath.name}: {missing}"
            )

        group = file["Data/Array Layout"]
        tec_dataset = group["2D Parameters/tec"]
        dtec_dataset = group["2D Parameters/dtec"]

        latitude = np.asarray(group["gdlat"][:], dtype=float)
        longitude = normalize_longitude(group["glon"][:])
        timestamps = np.asarray(group["timestamps"][:], dtype=float)

        expected_shape = (
            len(latitude),
            len(longitude),
            len(timestamps),
        )

        if (
            tuple(tec_dataset.shape) != expected_shape
            or tuple(dtec_dataset.shape) != expected_shape
        ):
            raise ValueError(
                "Unexpected TEC or dtec array shape. "
                f"Expected {expected_shape}, received "
                f"TEC {tec_dataset.shape} and "
                f"dtec {dtec_dataset.shape}."
            )

        time_indices = _time_indices(
            timestamps,
            step=step,
            start_time=start_time,
            end_time=end_time,
        )

        if not len(time_indices):
            return _empty_observations()

        lat_mask = np.ones(len(latitude), dtype=bool)
        lon_mask = np.ones(len(longitude), dtype=bool)

        if region is not None:
            if region not in BOXES:
                raise ValueError(
                    f"Unknown region {region!r}. "
                    f"Choose from {list(BOXES)}."
                )

            (lat_min, lat_max), (lon_min, lon_max) = BOXES[region]

            lat_mask = (
                (latitude >= lat_min - pad_deg)
                & (latitude <= lat_max + pad_deg)
            )
            lon_mask = (
                (longitude >= lon_min - pad_deg)
                & (longitude <= lon_max + pad_deg)
            )

        lat_indices = np.flatnonzero(lat_mask)
        lon_indices = np.flatnonzero(lon_mask)

        if not len(lat_indices) or not len(lon_indices):
            return _empty_observations()

        # Read a contiguous bounding window plus one grid cell
        # around it for correct neighbour-based spike detection.
        lat_start = max(0, int(lat_indices.min()) - 1)
        lat_stop = min(len(latitude), int(lat_indices.max()) + 2)
        lon_start = max(0, int(lon_indices.min()) - 1)
        lon_stop = min(len(longitude), int(lon_indices.max()) + 2)

        local_lat_indices = lat_indices - lat_start
        local_lon_indices = lon_indices - lon_start

        local_latitude = latitude[lat_indices]
        local_longitude = longitude[lon_indices]

        lat_grid, lon_grid = np.meshgrid(
            local_latitude,
            local_longitude,
            indexing="ij",
        )

        rows = []

        for time_index in time_indices:
            # Read only this snapshot and the required spatial window.
            snapshot = np.asarray(
                tec_dataset[
                    lat_start:lat_stop,
                    lon_start:lon_stop,
                    int(time_index),
                ],
                dtype=float,
            )
            error_snapshot = np.asarray(
                dtec_dataset[
                    lat_start:lat_stop,
                    lon_start:lon_stop,
                    int(time_index),
                ],
                dtype=float,
            )

            if (
                snapshot.shape != (lat_stop - lat_start, lon_stop - lon_start)
                or error_snapshot.shape != snapshot.shape
            ):
                raise ValueError(
                    "Unexpected TEC snapshot shape while reading HDF5."
                )

            # Detect spikes before applying the requested region mask.
            local_spike_mask = _tec_spike_mask(snapshot)

            values = snapshot[
                np.ix_(local_lat_indices, local_lon_indices)
            ]
            errors = error_snapshot[
                np.ix_(local_lat_indices, local_lon_indices)
            ]
            spike_mask = local_spike_mask[
                np.ix_(local_lat_indices, local_lon_indices)
            ]

            lat_values = lat_grid.ravel()
            lon_values = lon_grid.ravel()
            measurement_values = values.ravel()
            error_values = errors.ravel()
            spike_values = spike_mask.ravel()

            timestamp_values = np.full(
                len(measurement_values),
                timestamps[time_index],
                dtype=float,
            )

            flags = _quality_flags(
                lat_values,
                lon_values,
                timestamp_values,
                measurement_values,
                dtec=error_values,
                spike_mask=spike_values,
            )

            station_ids = [
                f"grid_{i}_{j}"
                for i in lat_indices
                for j in lon_indices
            ]

            rows.append(
                pd.DataFrame(
                    {
                        "station_id": station_ids,
                        "lat": lat_values,
                        "lon": lon_values,
                        "timestamp": pd.to_datetime(
                            timestamp_values,
                            unit="s",
                            utc=True,
                        ),
                        "observable": "vtec",
                        "value": measurement_values,
                        "quality_flag": flags,
                        "source": REQUIRED_DATASETS[0],
                    },
                    columns=OBSERVATION_COLUMNS,
                )
            )

    if not rows:
        return _empty_observations()

    return pd.concat(rows, ignore_index=True)


def load_sites():
    """Load GNSS receiver IDs and coordinates from the site dataset."""
    filepath = _dataset_path(REQUIRED_DATASETS[1])

    with h5py.File(filepath, "r") as file:
        key = "Data/Table Layout"

        if key not in file:
            raise KeyError(
                f"Missing HDF5 dataset '{key}' in {filepath.name}"
            )

        table = file[key][:]

    required_fields = {"gps_site", "gdlatr", "gdlonr"}
    available_fields = set(table.dtype.names or ())
    missing_fields = required_fields - available_fields

    if missing_fields:
        raise KeyError(
            f"Missing fields in {filepath.name}: "
            f"{sorted(missing_fields)}"
        )

    def decode_station_id(value):
        if isinstance(value, (bytes, np.bytes_)):
            return value.decode("utf-8").strip()
        return str(value).strip()

    station_ids = [
        decode_station_id(value)
        for value in table["gps_site"]
    ]

    latitude = np.asarray(table["gdlatr"], dtype=float)
    longitude = normalize_longitude(table["gdlonr"])

    return pd.DataFrame(
        {
            "station_id": station_ids,
            "lat": latitude,
            "lon": longitude,
        }
    )


def _first_row_at_or_after(dataset, unix_time):
    """Binary search on ut1_unix. The Madrigal ROTI table is written in time order."""
    lo, hi = 0, dataset.shape[0]
    while lo < hi:
        mid = (lo + hi) // 2
        if float(dataset[mid]["ut1_unix"]) < unix_time:
            lo = mid + 1
        else:
            hi = mid
    return lo


def load_roti(
    region=None,
    start_time=None,
    end_time=None,
    pad_deg=5,
    chunk_size=2_000_000,
):
    """Load ROTI measurements in chunks into canonical observations.

    region: keep rows inside the region's box plus pad_deg (None keeps every row).
    start_time, end_time: UTC bounds, start_time <= t < end_time. With either bound only the
    rows in that window are read, found by binary search because the table is sorted by
    time. With neither, the whole file is read: 22.5 million rows, several GB in pandas.
    Values: the file states TECU/s; they are multiplied by 60 to give TECU/min.
    """
    if not isinstance(chunk_size, int) or isinstance(chunk_size, bool):
        raise TypeError("chunk_size must be a positive integer.")

    if chunk_size <= 0:
        raise ValueError("chunk_size must be a positive integer.")

    box = None

    if region is not None:
        from mapviz import BOXES

        if region not in BOXES:
            raise ValueError(
                f"Unknown region {region!r}. Choose from {list(BOXES)}."
            )

        (lat_min, lat_max), (lon_min, lon_max) = BOXES[region]
        box = (
            lat_min - pad_deg,
            lat_max + pad_deg,
            lon_min - pad_deg,
            lon_max + pad_deg,
        )

    start = None if start_time is None else pd.to_datetime(start_time, utc=True)
    end = None if end_time is None else pd.to_datetime(end_time, utc=True)

    if start is not None and end is not None and start > end:
        raise ValueError("start_time must not be after end_time.")

    filepath = _dataset_path(REQUIRED_DATASETS[2])
    chunks = []

    with h5py.File(filepath, "r") as file:
        key = "Data/Table Layout"

        if key not in file:
            raise KeyError(
                f"Missing HDF5 dataset '{key}' in {filepath.name}"
            )

        dataset = file[key]

        fields = [
            "ut1_unix",
            "gdlat",
            "glon",
            "roti",
            "gps_site",
        ]
        available_fields = set(dataset.dtype.names or ())
        missing_fields = set(fields) - available_fields

        if missing_fields:
            raise KeyError(
                f"Missing fields in {filepath.name}: "
                f"{sorted(missing_fields)}"
            )

        first, last = 0, dataset.shape[0]

        if start is not None:
            first = _first_row_at_or_after(dataset, start.timestamp())

        if end is not None:
            last = _first_row_at_or_after(dataset, end.timestamp())

        for chunk_start in range(first, last, chunk_size):
            chunk = dataset.fields(fields)[
                chunk_start:min(chunk_start + chunk_size, last)
            ]

            timestamp = np.asarray(chunk["ut1_unix"], dtype=float)
            latitude = np.asarray(chunk["gdlat"], dtype=float)
            longitude = normalize_longitude(chunk["glon"])

            keep = np.ones(len(chunk), dtype=bool)

            if start is not None:
                keep &= timestamp >= start.timestamp()

            if end is not None:
                keep &= timestamp < end.timestamp()

            if box is not None:
                keep &= (
                    (latitude >= box[0])
                    & (latitude <= box[1])
                    & (longitude >= box[2])
                    & (longitude <= box[3])
                )

            if not keep.any():
                continue

            chunk = chunk[keep]
            timestamp = timestamp[keep]
            latitude = latitude[keep]
            longitude = longitude[keep]

            # Source ROTI units: TECU/s.
            # Canonical output units: TECU/min.
            values = np.asarray(chunk["roti"], dtype=float) * 60.0

            station_ids = [
                value.decode("utf-8").strip()
                if isinstance(value, (bytes, np.bytes_))
                else str(value).strip()
                for value in chunk["gps_site"]
            ]

            flags = _quality_flags(
                latitude,
                longitude,
                timestamp,
                values,
                roti_range_check=True,
            )

            chunks.append(
                pd.DataFrame(
                    {
                        "station_id": station_ids,
                        "lat": latitude,
                        "lon": longitude,
                        "timestamp": pd.to_datetime(
                            timestamp,
                            unit="s",
                            utc=True,
                        ),
                        "observable": "roti",
                        "value": values,
                        "quality_flag": flags,
                        "source": REQUIRED_DATASETS[2],
                    },
                    columns=OBSERVATION_COLUMNS,
                )
            )

    if not chunks:
        return _empty_observations()

    return pd.concat(chunks, ignore_index=True)


def create_observations(region, step, pad_deg=5):
    """One 5-minute sample in the canonical schema (#13): gridded VTEC at `step` and the
    ROTI rows from the same 5 minutes, both for the region plus pad_deg.

    VTEC rows that fail QA (#17: dtec above 5 TECU, or more than 25 TECU from the median of
    at least three of the 3x3 neighbours) keep a nonzero quality_flag.
    """
    tec = create_tec_observations(region, pad_deg=pad_deg, step=step)

    if tec.empty:
        return tec

    start = tec["timestamp"].iloc[0]
    roti = load_roti(
        region,
        start_time=start,
        end_time=start + pd.Timedelta(seconds=TEC_STEP_SECONDS),
        pad_deg=pad_deg,
    )

    if roti.empty:
        return tec

    return pd.concat([tec, roti], ignore_index=True)


if __name__ == "__main__":
    _, missing = check_datasets()

    if not missing:
        sample = create_observations("Brazil", step=0)
        good = sample[sample["quality_flag"] == 0]
        print("\nSample: Brazil plus 5 deg, 11 May 2024 00:00 UTC")
        print(sample.groupby("observable").size().rename("rows").to_frame()
              .join(good.groupby("observable").size().rename("pass QA")).to_string())
