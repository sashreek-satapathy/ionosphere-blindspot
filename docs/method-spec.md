# Reconstruction methods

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
