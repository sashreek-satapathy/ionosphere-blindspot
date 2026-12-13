# System Architecture

## 1. Overview

IONOSPHERE BLINDSPOT is a Python research project for studying VTEC reconstruction and monitoring blind spots under sparse GNSS receiver coverage during the geomagnetic storm of 11 May 2024.

The implementation is organized into top-level modules for data ingestion, preprocessing, reconstruction, receiver placement, evaluation, uncertainty, and visualization.

## 2. Project structure

```text
ionosphere-blindspot/
├── data/
│   ├── raw/
│   └── processed/
├── docs/
│   ├── architecture.md
│   ├── methodology.md
│   └── method-spec.md
├── outputs/
├── scripts/
├── tests/
├── app.py
├── data.py
├── evaluation.py
├── mapviz.py
├── model.py
├── placement.py
├── preprocessing.py
├── uncertainty.py
└── requirements.txt
```

## 3. Main components

### Data ingestion

`data.py` checks required HDF5 datasets and provides loaders for gridded TEC, receiver locations, and ROTI observations.

### Preprocessing

`preprocessing.py` provides array cleaning, longitude normalization, coordinate validation, and coverage-mask utilities.

### Reconstruction