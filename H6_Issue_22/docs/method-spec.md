# Reconstruction and blind spots

## 1. Grid

Each snapshot uses 1° Madrigal cell centres on 11 May 2024. The Brazil
box spans −35° to 12° latitude and −75° to −30° longitude (48 × 46).
The India box spans 0° to 35° latitude and 65° to 100° longitude (36 × 36).
Step 0 is 00:00 UTC. Each subsequent step advances five minutes.

## 2. Reconstruction

| Method | Role | Settings |
| --- | --- | --- |
| IDW | Baseline | power p = 2, neighbours = None (all valid cells in one snapshot) |
| GPR | Reconstruction and uncertainty | Constant × Matérn 3/2 + white noise, separate latitude and longitude scales bounded at 200–2000 km, two optimizer restarts, seed 0 |

Use great-circle distances in km. At zero distance, return the observed
VTEC, averaging coincident measurements. Retain only finite coordinates
and values with quality_flag equal to zero when supplied.

IDW returns NaN for standard deviation. Score held-out predictions with
`evaluation.score(truth, mean)` and omit uncertainty coverage for IDW.

For both models pass a single VTEC snapshot with lat, lon in degrees and
value in TECU. The caller selects the region, time and training rows.

For the Brazil reference use GPR(lat0=-11.5), include the 5° training
margin, and apply the project QA rules before fitting. Use the prediction
standard deviation for evaluation.score(truth, mean, std). For receiver
placement and blind spots use model.reducible_std(std) in TECU.
model.refit_fixed(obs) returns a separate fit with the same projection
and kernel. Use model.km_xy(lat, lon) with model.gp.kernel_ and model.gp.L_.

## 3. Uncertainty and blind-spot score

For each snapshot, fit the GPR at the centre latitude of the box using
quality-screened VTEC in the box plus a 5° margin. Predict only inside
the box. The app reads an xarray Dataset with dimensions (lat, lon).

| Variable | Meaning |
| --- | --- |
| `mean` | Predicted VTEC in TECU |
| `std` | Full predictive standard deviation in TECU, including noise |
| `coverage` | 1 for a finite raw VTEC measurement at this step, 0 otherwise, before quality filtering |
| `blindspot` | Relative score from 0 to 1, higher where monitoring is weaker |

Use equal weights of **1/3 each** because there is no physical reason
to give any one component more weight than the others.

1. Subtract the fitted noise variance from the predictive variance. Compute
   `U = sqrt(max(std² − noise_sd², 0))`.
2. Calculate `D`, the great-circle distance in km to the nearest listed
   receiver inside the box expanded by 10° on each side.
3. Compute `M`, the fraction of all 288 five-minute steps at this cell
   without a finite raw VTEC reading on the same UTC day.

`blindspot = (norm01(U) + norm01(D) + M) / 3`

Scale U and D independently using (value − minimum) / (maximum − minimum)
over the prediction box for this snapshot. A constant component contributes
zero. M already lies in [0, 1]. An empty receiver selection or incomplete
time axis is an error.

Display coverage separately from uncertainty. A measurement can be present
even when the model is uncertain. The score describes gaps relative to the
current box and snapshot. It is not a probability or a receiver siting decision.
The full-day component makes the score retrospective.
