import h5py
import numpy as np
from pathlib import Path

from src import data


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

def test_create_tec_observations(tmp_path, monkeypatch):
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

    observations = data.create_tec_observations()

    assert len(observations) == 8
    assert list(observations.columns) == [
        "latitude", "longitude", "timestamp", "tec"
    ]
    assert observations["tec"].min() == 10.0
    assert observations["tec"].max() == 23.0

def test_create_observations_filters_and_converts_roti(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(data, "RAW_DATA_DIR", tmp_path)

    filepath = tmp_path / data.REQUIRED_DATASETS[2]

    dtype = np.dtype([
        ("ut1_unix", "f8"),
        ("gdlat", "f8"),
        ("glon", "f8"),
        ("roti", "f8"),
    ])

    records = np.array([
        (1000, 10.0, 20.0, 0.01),   # Valid: 0.6 TECU/min
        (1300, 95.0, 20.0, 0.01),   # Invalid latitude
        (1600, 10.0, 20.0, 0.20),   # Above 10 TECU/min
        (1900, 10.0, 20.0, 0.02),   # Valid: 1.2 TECU/min
    ], dtype=dtype)

    with h5py.File(filepath, "w") as file:
        file.create_dataset(
            "Data/Table Layout",
            data=records,
        )

    for filename in data.REQUIRED_DATASETS[:2]:
        (tmp_path / filename).touch()

    observations = data.create_observations()

    assert len(observations) == 2
    np.testing.assert_allclose(
        observations["roti_tecu_per_min"].to_numpy(),
        [0.6, 1.2],
    )


def test_load_sites(tmp_path, monkeypatch):
    monkeypatch.setattr(data, "RAW_DATA_DIR", tmp_path)
    filepath = tmp_path / data.REQUIRED_DATASETS[1]

    dtype = np.dtype([
        ("gdlatr", "f8"),
        ("gdlonr", "f8"),
    ])
    records = np.array([
        (10.0, 20.0),
        (-15.0, 35.0),
    ], dtype=dtype)

    with h5py.File(filepath, "w") as file:
        file.create_dataset("Data/Table Layout", data=records)

    sites = data.load_sites()

    assert len(sites) == 2
    assert list(sites.columns) == ["latitude", "longitude"]
    assert sites.iloc[0]["latitude"] == 10.0
    assert sites.iloc[1]["longitude"] == 35.0
