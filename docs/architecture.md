
# System Architecture

## 1. Overview

IONOSPHERE BLINDSPOT is a Python-based research project for evaluating ionospheric TEC reconstruction under sparse GNSS receiver coverage.

The system separates data ingestion, preprocessing, reconstruction, receiver placement, evaluation, uncertainty estimation, and visualization.

## 2. Project structure

```text
ionosphere-blindspot/
├── configs/
│   └── experiment.yaml
├── data/
│   ├── raw/
│   └── processed/
├── docs/
│   ├── architecture.md
│   └── methodology.md
├── outputs/
│   ├── figures/
│   └── results/
├── src/
│   ├── data.py
│   ├── preprocessing.py
│   ├── reconstruction/
│   │   ├── idw.py
│   │   └── baselines.py
│   ├── placement/
│   │   └── strategies.py
│   ├── evaluation/
│   │   └── metrics.py
│   ├── uncertainty/
│   │   └── calibration.py
│   └── visualization/
│       └── plots.py
├── tests/
├── run_experiment.py
└── requirements.txt
```

The original root-level modules, including `placement.py`, `evaluation.py`, and `app.py`, are retained for compatibility while the package structure is developed.

## 3. Main components

### Data ingestion

`src/data.py` checks required HDF5 files and provides loaders for TEC, receiver locations, and ROTI.

### Preprocessing

`src/preprocessing.py` handles invalid values and geographic coordinate normalization.

### Reconstruction

`src/reconstruction/` contains IDW, mean, and nearest-neighbor reconstruction methods.

### Receiver placement

`src/placement/strategies.py` exposes the existing placement implementations through the package interface.

### Evaluation

`src/evaluation/metrics.py` calculates MAE, RMSE, and bias.

### Uncertainty

`src/uncertainty/calibration.py` provides preliminary error-quantile-based uncertainty estimates.

### Visualization

`src/visualization/plots.py` generates TEC visualization outputs.

### Experiment configuration

`configs/experiment.yaml` defines datasets, regions, reconstruction methods, evaluation metrics, uncertainty settings, and output locations.

### Experiment runner

`run_experiment.py` loads the configuration and prepares output directories. The complete data-to-results workflow remains under development.

## 4. Data flow

```text
HDF5 source datasets
        |
        v
Data ingestion
        |
        v
Preprocessing and quality checks
        |
        v
Receiver placement strategies
        |
        v
TEC reconstruction
        |
        v
Evaluation and uncertainty
        |
        v
Figures, results, and run logs
```

## 5. Testing strategy

Unit tests verify individual components independently of the full scientific datasets.

Integration tests should use small synthetic HDF5 files to validate ingestion and processing.

Real-data validation is required before reporting scientific performance.

## 6. Reproducibility

Experiment settings are stored in YAML. Results should record configuration, random seed, input data information, software versions, and evaluation metrics.
```

Save with **Ctrl+S**.

Tell me when saved.