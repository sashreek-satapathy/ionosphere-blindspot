# Methodology

## 1. Project objective

IONOSPHERE BLINDSPOT investigates how sparse GNSS receiver coverage affects ionospheric Vertical Total Electron Content (VTEC) reconstruction during the geomagnetic storm of 11 May 2024.

Brazil is the reference test region, while India is the application region.

## 2. Data sources

The project uses three HDF5 datasets:

- `gps240511g.003.hdf5`: gridded TEC measurements.
- `site_20240511.002.h5`: GNSS receiver locations.
- `roti_132_2024.h5`: Rate of TEC Index measurements.

Raw datasets are stored in `data/raw/` and are not committed to version control.

ROTI is a separate indicator of ionospheric irregularities and is not treated as a substitute for VTEC.

## 3. Grid and temporal resolution

Each snapshot uses 1° Madrigal grid-cell centres for 11 May 2024.

- Brazil: latitude −35° to +12°, longitude −75° to −30° (48 × 46).
- India: latitude 0° to 35°, longitude 65° to 100° (36 × 36).
- Temporal resolution: five minutes.
- Step 0 corresponds to 00:00 UTC.
- A complete day contains 288 five-minute steps.

## 4. Reconstruction methods

Both methods operate on a single VTEC snapshot. The caller selects the region, time step, and training observations.

### Inverse Distance Weighting (IDW)

IDW is the baseline reconstruction method.

- Power parameter: 2.
- Neighbours: all valid observations in the snapshot.
- Distances: great-circle distances in kilometres.
- Coincident observations are averaged.
- Standard deviation is returned as NaN.

### Gaussian Process Regression (GPR)

GPR is the principal reconstruction and uncertainty method.

The kernel consists of a constant multiplied by a Matérn 3/2 kernel, with white-noise variance.

The specified settings are:

- Separate latitude and longitude length scales.
- Length-scale bounds: 200–2000 km.
- Two optimizer restarts.
- Random seed: 0.

For the Brazil reference, use `GPR(lat0=-11.5)` and include the 5° training margin.

Only finite coordinates and values with `quality_flag` equal to zero, when supplied, are retained.

## 5. Evaluation

Reconstruction performance is evaluated using:

- Mean Absolute Error (MAE).
- Root Mean Squared Error (RMSE).
- Predictive uncertainty coverage when standard deviation is available.

Use `evaluation.score(truth, mean)` for IDW and omit uncertainty coverage.

For GPR, use `evaluation.score(truth, mean, std)`.

## 6. Uncertainty and blind-spot score

For each snapshot, fit GPR using quality-screened VTEC inside the region expanded by a 5° training margin. Predictions are made only inside the target region.

The output is an xarray Dataset with dimensions `(lat, lon)` and the following variables:

| Variable | Meaning |
|---|---|
| `mean` | Predicted VTEC in TECU |
| `std` | Full predictive standard deviation in TECU, including noise |
| `coverage` | 1 for a finite raw VTEC measurement at this step, otherwise 0, before quality filtering |
| `blindspot` | Relative score from 0 to 1; higher values indicate weaker monitoring |

The blind-spot score combines three equally weighted components:

1. **Reducible predictive uncertainty (U):** subtract fitted noise variance from predictive variance and take the square root.
2. **Receiver distance (D):** great-circle distance to the nearest listed receiver inside the region expanded by 10°.
3. **Missing-data fraction (M):** fraction of all 288 daily five-minute steps without a finite raw VTEC reading at that cell.

Normalize U and D independently to the range 0–1 over the prediction region for the current snapshot. A constant component contributes zero. M is already between 0 and 1.

The final score is the arithmetic mean of these three components, each with weight 1/3.

An empty receiver selection or incomplete daily time axis is an error.

Coverage is displayed separately from uncertainty. A measurement can be present even when model uncertainty is high. The blind-spot score is relative to the region and snapshot; it is not a probability or a receiver-siting decision. Its full-day missing-data component makes it retrospective.

## 7. Limitations and validation

The analysis is specific to the selected event, regions, datasets, and modelling assumptions. The blind-spot score should not be interpreted as a probability or as a direct receiver-placement recommendation.

Synthetic tests can verify software behavior but cannot establish scientific reconstruction accuracy. Scientific performance must be validated against the real HDF5 datasets before results are reported.

## 8. Canonical specification

The authoritative implementation settings and scientific definitions are maintained in `docs/method-spec.md`. This document provides a methodological overview and does not replace that specification.

The holdout benchmark (receiver removal, placement, final-test scoring) is described in the README's Method section and implemented in `benchmark.py`.
