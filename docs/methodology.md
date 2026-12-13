
# Methodology

## 1. Project objective

IONOSPHERE BLINDSPOT investigates how sparse GNSS receiver coverage affects the reconstruction of ionospheric Total Electron Content (TEC) during the geomagnetic storm of 11 May 2024.

Brazil is used as the initial test region, with India as an application region.

## 2. Data sources

The project expects three HDF5 datasets:

- `gps240511g.003.hdf5`: gridded TEC measurements.
- `site_20240511.002.h5`: GNSS receiver locations.
- `roti_132_2024.h5`: Rate of TEC Index measurements.

Raw datasets are stored in `data/raw/` and are not committed to version control.

Actual data availability and file integrity must be checked before a scientific experiment is run.

## 3. Data preprocessing

The preprocessing workflow includes:

1. Loading measurements and geographic coordinates.
2. Removing missing and non-finite values.
3. Checking latitude and longitude ranges.
4. Normalizing longitude coordinates where necessary.
5. Converting ROTI from TECU per second to TECU per minute when required.
6. Maintaining separate TEC and ROTI measurement tables.

ROTI is not treated as a substitute for TEC.

## 4. Reconstruction methods

The initial reconstruction methods are:

### Inverse Distance Weighting (IDW)

Estimates an unknown TEC value using distance-weighted observations from known locations.

### Mean baseline

Uses the mean of available observations as a simple reference prediction.

### Nearest-neighbor baseline

Uses the observation geographically closest to the target location.

## 5. Receiver placement

Receiver placement strategies currently include:

- Random placement.
- Farthest-point placement.

The objective is to compare reconstruction quality under different spatial sampling configurations.

## 6. Evaluation metrics

Reconstruction performance is evaluated using:

- Mean Absolute Error (MAE).
- Root Mean Squared Error (RMSE).
- Mean Bias.

Metrics are calculated using locations where both reference and predicted values are valid.

## 7. Uncertainty

Prediction uncertainty is initially estimated using quantiles of absolute reconstruction errors.

The selected quantile is configured in `configs/experiment.yaml`.

Empirical coverage must be evaluated before describing prediction intervals as calibrated.

## 8. Reproducibility

Experiments should record:

- Configuration settings.
- Data sources and preprocessing choices.
- Random seeds.
- Reconstruction methods.
- Evaluation metrics.
- Output files and run logs.

## 9. Limitations

Scientific conclusions require validation against the actual HDF5 datasets.

Synthetic or unit-test data can verify software behavior but cannot establish real-world reconstruction accuracy.
