
import h5py
import numpy as np
import pandas as pd
import pytest

import data


def test_check_datasets_reports_missing_files(tmp_path, monkeypatch):
    monkeypatch.setattr(data, "RAW_DATA_DIR", tmp_path)

    available, missing = data.check_datasets()

    assert available == []
    assert set(missing) == set(data.REQUIRED_DATASETS)


def test_check_datasets_finds_available_file(tmp_path, monkeypatch):
    monkeypatch.setattr(data, "RAW_DATA_DIR", tmp_path)

    filename = data.REQUIRED_DATASETS[0]
    (tmp_path / filename).touch()

    available, missing = data.check_datasets()

    assert len(available) == 1
    assert available[0].name == filename
    assert filename not in missing


def test_create_tec_observations_uses_canonical_schema(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(data, "RAW_DATA_DIR", tmp_path)

    filepath = tmp_path / data.REQUIRED_DATASETS[0]

    with h5py.File(filepath, "w") as file:
        group = file.create_group("Data/Array Layout")

        group.create_dataset("gdlat", data=[-10.0, 10.0])
        group.create_dataset("glon", data=[-40.0, 40.0])
        group.create_dataset("timestamps", data=[1000, 1300])

        params = group.create_group("2D Parameters")
        params.create_dataset(
            "tec",
            data=[
                [[10.0, 11.0], [12.0, 13.0]],
                [[20.0, 21.0], [22.0, 23.0]],
            ],
        )
        params.create_dataset("dtec", data=np.zeros((2, 2, 2)))

    observations = data.create_tec_observations()

    assert list(observations.columns) == data.OBSERVATION_COLUMNS
    assert len(observations) == 8

    assert observations["observable"].eq("vtec").all()
    assert observations["source"].eq(filepath.name).all()
    assert observations["quality_flag"].eq(0).all()
    assert isinstance(observations["timestamp"].dtype, pd.DatetimeTZDtype)
    assert str(observations["timestamp"].dt.tz) == "UTC"

    assert observations["station_id"].iloc[0] == "grid_0_0"
    assert observations["station_id"].iloc[2] == "grid_1_0"

    np.testing.assert_allclose(
        observations["value"].to_numpy(),
        [10, 12, 20, 22, 11, 13, 21, 23],
    )


def test_tec_observations_flag_invalid_coordinates(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(data, "RAW_DATA_DIR", tmp_path)

    filepath = tmp_path / data.REQUIRED_DATASETS[0]

    with h5py.File(filepath, "w") as file:
        group = file.create_group("Data/Array Layout")

        group.create_dataset("gdlat", data=[10.0, 95.0])
        group.create_dataset("glon", data=[20.0])
        group.create_dataset("timestamps", data=[1000])

        params = group.create_group("2D Parameters")
        params.create_dataset(
            "tec",
            data=[
                [[10.0]],
                [[20.0]],
            ],
        )
        params.create_dataset("dtec", data=np.zeros((2, 1, 1)))

    observations = data.create_tec_observations()

    assert len(observations) == 2
    assert observations["quality_flag"].tolist() == [0, 1]
    assert observations["observable"].eq("vtec").all()


def test_tec_observations_reject_unexpected_array_shape(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(data, "RAW_DATA_DIR", tmp_path)

    filepath = tmp_path / data.REQUIRED_DATASETS[0]

    with h5py.File(filepath, "w") as file:
        group = file.create_group("Data/Array Layout")

        group.create_dataset("gdlat", data=[10.0, 20.0])
        group.create_dataset("glon", data=[30.0])
        group.create_dataset("timestamps", data=[1000, 1300])

        params = group.create_group("2D Parameters")
        params.create_dataset("tec", data=np.ones((2, 1, 3)))
        params.create_dataset("dtec", data=np.zeros((2, 1, 3)))

    with pytest.raises(
        ValueError, match="Unexpected TEC or dtec array shape"
    ):
        data.create_tec_observations()


@pytest.mark.parametrize("chunk_size", [0, -1])
def test_load_roti_rejects_invalid_chunk_size(chunk_size):
    with pytest.raises(
        ValueError, match="chunk_size must be a positive integer"
    ):
        data.load_roti(chunk_size=chunk_size)


def test_create_observations_preserves_roti_quality_flags(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(data, "RAW_DATA_DIR", tmp_path)

    filepath = tmp_path / data.REQUIRED_DATASETS[2]

    dtype = np.dtype([
        ("ut1_unix", "f8"),
        ("gdlat", "f8"),
        ("glon", "f8"),
        ("roti", "f8"),
        ("gps_site", "S4"),
    ])

    records = np.array([
        (1000, 10.0, 20.0, 0.01, b"ABCD"),
        (1300, 95.0, 20.0, 0.01, b"EFGH"),
        (1600, 10.0, 20.0, 0.20, b"IJKL"),
        (1900, 10.0, 20.0, 0.02, b"MNOP"),
    ], dtype=dtype)

    with h5py.File(filepath, "w") as file:
        file.create_dataset("Data/Table Layout", data=records)

    observations = data.create_observations()

    assert list(observations.columns) == data.OBSERVATION_COLUMNS
    assert len(observations) == 4

    assert observations["observable"].eq("roti").all()
    assert observations["source"].eq(filepath.name).all()

    np.testing.assert_allclose(
        observations["value"].to_numpy(),
        [0.6, 0.6, 12.0, 1.2],
    )

    assert observations["quality_flag"].tolist() == [0, 1, 8, 0]
    assert observations["station_id"].tolist() == [
        "ABCD", "EFGH", "IJKL", "MNOP"
    ]
    assert str(observations["timestamp"].dt.tz) == "UTC"


def test_load_sites(tmp_path, monkeypatch):
    monkeypatch.setattr(data, "RAW_DATA_DIR", tmp_path)

    filepath = tmp_path / data.REQUIRED_DATASETS[1]

    dtype = np.dtype([
        ("gps_site", "S4"),
        ("gdlatr", "f8"),
        ("gdlonr", "f8"),
    ])

    records = np.array([
        (b"ABCD", 10.0, 200.0),
        (b"EFGH", -15.0, 35.0),
    ], dtype=dtype)

    with h5py.File(filepath, "w") as file:
        file.create_dataset("Data/Table Layout", data=records)

    sites = data.load_sites()

    assert len(sites) == 2
    assert list(sites.columns) == ["station_id", "lat", "lon"]

    assert sites.iloc[0]["station_id"] == "ABCD"
    assert sites.iloc[0]["lat"] == 10.0
    assert sites.iloc[0]["lon"] == -160.0

    assert sites.iloc[1]["station_id"] == "EFGH"
    assert sites.iloc[1]["lon"] == 35.0
