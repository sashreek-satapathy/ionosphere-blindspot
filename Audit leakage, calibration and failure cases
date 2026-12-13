1. Leakage review

All 60 case-seed splits passed the recorded leakage checks across every removal level.

- Training and final-test overlap: 0
- Tuning and final-test overlap: 0
- Training and tuning overlap: 0
- Selected receiver sites on final-test cells: 0
- Revealable final-test cells: 0

The GP kernel is initially fitted using training observations only. Final-test coordinates are used to exclude those cells from candidate placement, and their measured values remain isolated from model fitting, receiver acquisition and optimization. The 536 km receiver footprint can geometrically overlap final-test cells, but those measurements are excluded from the acquisition pool. One methodological limitation is that kernel hyperparameters are learned before simulated receiver removal and subsequently held fixed. This maintains comparability across placement policies but assumes access to the original training network's fitted hyperparameters. I found no evidence of final-test measurement leakage in the reviewed benchmark.

2. Failure-case analysis

Greedy variance-reduction placement increased final-test mean absolute error (MAE) in 112 of 480 runs (23.3%) relative to adding no receivers. This behavior is consistent with the mathematical objective of the Gaussian process optimizer. Greedy placement minimizes expected posterior variance across the grid. A reduction in posterior variance does not guarantee a reduction in realized prediction error on an individual held-out dataset. The most pronounced failures occurred during the Brazilian storm-night snapshot. With five additional receivers, unsuccessful greedy placements increased MAE by an average of 0.24 TECU, with a maximum increase of 0.62 TECU. Across all cases, unsuccessful greedy runs revealed fewer observations on average (79 versus 99) and selected a greater proportion of island sites (17% versus 11%). These associations suggest that the amount of additional observational information acquired may influence placement effectiveness. They do not establish causation. A further limitation is that the GP assumes a stationary spatial covariance structure. Sharp storm-time electron-content gradients may violate this assumption, allowing the model to become more confident while producing larger reconstruction errors.

3. Uncertainty calibration

For a calibrated Gaussian predictive distribution, approximately 68% and 95% of observations should fall within one and two standard deviations of the predicted mean, respectively.

Calibration varied geographically:

- India: At 5–20° absolute dip latitude, only 54.6% of observations fell within 1σ, indicating overconfidence near the equatorial anomaly crests. Coverage increased to 73.2% at dip latitudes of 20° or greater.
- Brazil, storm night: Approximately 77–83% of observations fell within 1σ across the magnetic latitude bands, indicating conservative uncertainty estimates.
- Brazil, daytime: Approximately 71–72% fell within 1σ near the magnetic equator and anomaly crests, increasing to approximately 83% at higher dip latitudes.

These results demonstrate that uncertainty calibration depends on geographic location and ionospheric conditions. The stationary Matérn covariance model may inadequately represent localized regions of rapid spatial variation.

4. Greedy shortlist validation

The computational shortcut of evaluating the 60 most promising candidates at each iteration produced equal or lower mean reducible uncertainty in 17 of 18 comparisons against evaluating every candidate. The single worse result differed by approximately 0.04 TECU (0.8%). This supports retaining the shortlist for computational efficiency within the tested configurations. Global optimality is not guaranteed.

5. Scientific conclusion

The benchmark supports greedy variance reduction as a method for identifying receiver locations expected to reduce model uncertainty. Its effectiveness depends on the existing observation geometry, the additional measurements acquired and the validity of the fitted covariance model. The results should be interpreted within the limitations of the 1° spatial resolution, the assumed 536 km receiver footprint, fixed kernel hyperparameters and the single storm event studied. Reductions in modeled uncertainty should be reported separately from improvements in measured reconstruction accuracy.
