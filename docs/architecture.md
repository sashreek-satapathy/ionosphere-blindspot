# System Architecture

## 1. Overview

IONOSPHERE BLINDSPOT is a Python research project for studying VTEC reconstruction and monitoring blind spots under sparse GNSS receiver coverage during the geomagnetic storm of 11 May 2024.

The implementation is organized into top-level modules for data ingestion, preprocessing, reconstruction, receiver placement, evaluation, uncertainty, and visualization.

## 2. Project structure

```text
ionosphere-blindspot/
├── .github/workflows/      progress.yml (issue board); clean-clone.yml (second-machine test, #40)
├── data/
│   ├── raw/                 Madrigal files (not committed; see README Data)
│   ├── candidate_cells.csv  land and island cells where a receiver can go
│   ├── SHA256SUMS           checksums of the three raw files (cd data && shasum -a 256 -c SHA256SUMS)
│   └── SHA256SUMS-quiet-day checksums of the two 27 Dec 2024 files used only by the validation check
├── docs/
│   ├── architecture.md
│   ├── methodology.md
│   ├── method-spec.md       canonical method specification
│   ├── benchmark/           committed copy of the latest benchmark run
│   ├── audit/               leakage, failure cases, calibration by magnetic latitude (scripts/audit_check.py); logan-review.md is Logan's written review
│   ├── robustness/          every hour, the app across settings, fresh seeds (scripts/robustness_check.py)
│   ├── validation/          footprints, every 3 h of a storm and a quiet day, paired tests, calibration (scripts/validation_check.py)
│   ├── demo-script.md       shot list and narration for the 2-minute video
│   └── figures/
├── results/                 benchmark runs, results/<run_id>/ (not committed)
├── scripts/                 data and physics checks, figure scripts, audit, robustness, validation, run comparison
├── tests/
├── app.py
├── benchmark.py
├── data.py
├── evaluation.py
├── mapviz.py
├── model.py
├── placement.py
├── preprocessing.py
├── splits.py
├── uncertainty.py
└── requirements.txt
```

## 3. Main components

### Data ingestion

`data.py` checks the three HDF5 files and returns the canonical observations table (station_id, lat, lon,
timestamp in UTC, observable, value, quality_flag, source). `create_observations(region, step)` gives one
5-minute sample: gridded VTEC with the #17 QA flags and the ROTI rows from the same 5 minutes, for the region
plus a 5° margin. `load_sites()` returns receiver IDs and coordinates.

### Preprocessing

`preprocessing.py` provides array cleaning, longitude normalization, coordinate validation, and coverage-mask
utilities.

### Reconstruction

`model.py`: `IDW` (baseline) and `GPR` (Constant × Matérn 3/2 + white noise, inputs in km). Both fit one
snapshot and predict mean and standard deviation (NaN for IDW).

### Uncertainty and blind-spot score

`uncertainty.py` loads a region and step, fits the GPR and returns an xarray Dataset with mean, std, coverage
and the blind-spot score.

### Placement

`placement.py`: candidate cells, the policies in `POLICIES` (none, random, farthest point, greedy uncertainty
reduction) behind one `select_sites` entry point, and `GridPosterior`, which updates the GPR uncertainty for
new receivers without refitting. A new receiver measures every 1° cell within 536 km.

### Benchmark

`splits.py` makes the spatial-block training, tuning and final-test splits. `benchmark.py` removes receivers,
places new ones with every policy and scores them on the final-test blocks with `evaluation.py`; it writes
`results/<run_id>/` (config.json, runs.csv, metrics.csv, selected_sites.csv).

### App

`app.py` (Streamlit) shows the map layers drawn by `mapviz.py`, the suggested sites and the benchmark.
