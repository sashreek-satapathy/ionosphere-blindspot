# IONOSPHERE BLINDSPOT

> Blind Spot Hackathon 2026 · Kickoff phrase: **"After the headlines."** Build for a problem that left the news but never got solved. Your project has to connect to it.
> Research prototype — not for navigation, aviation or safety use.

**Event studied: the 10–11 May 2024 geomagnetic superstorm ("Gannon" storm). Main data day: 11 May 2024.** A geomagnetically quiet day, 27 Dec 2024, is used only as a comparison in the validation check.

**Problem (one sentence):** Low-latitude GNSS coverage is sparse in places where storm-time ionospheric structure matters; this prototype tests, on one real storm day, how to map that uncertainty and compare candidate receiver placements.

**What this adds (one sentence):** a data-denial test on a real storm day: we remove real receivers from Brazil's dense network, let each placement policy add new ones, and score how much of the lost map accuracy each wins back on cells no receiver revealed, so the policy suggested for India, where the network is thin, has first been checked against real data.

**The gap, in India:** on 11 May 2024 the Madrigal receiver list has **13 receivers inside the India box** (lat 0–35°, lon 65–100°) and 220 inside the Brazil box. India is the application; Brazil is the test bench where the method can be checked.

**How it connects to the kickoff phrase:** The May 2024 superstorm made headlines when GPS guidance failed on farms mid-planting, then the news moved on with no fix in place. We find the ionospheric blind spots that storm exposed, in real data over Brazil (test bench) and India (application), and show where new receivers would close them. Sources for the storm, the farm failures and what followed are under *References: The headline*.

## Progress

<!-- PROGRESS:START -->
![progress](https://img.shields.io/badge/progress-92%25-yellowgreen)

**Overall:** `██████████████████░░` **92%** — 34 of 37 tasks done

| Milestone | Progress | Done |
|---|---|---|
| [H0 · Kickoff & freeze problem](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/1) | `████████████` 100% | 3/3 |
| [H1 · Feasibility gate](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/2) | `████████████` 100% | 3/3 |
| [H10 · Placement optimizer](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/7) | `████████████` 100% | 3/3 |
| [H12 · Baselines & evaluation](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/8) | `████████████` 100% | 3/3 |
| [H14 · Scientific audit](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/9) | `████████████` 100% | 2/2 |
| [H16 · Polish core flow](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/10) | `████████████` 100% | 3/3 |
| [H18 · README & reproducibility](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/11) | `██████░░░░░░` 50% | 1/2 |
| [H2 · Data pipeline & first map](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/3) | `████████████` 100% | 4/4 |
| [H20 · Demo & Q&A](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/12) | `██████░░░░░░` 50% | 1/2 |
| [H22 · Freeze & submit](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/13) | `██████░░░░░░` 50% | 1/2 |
| [H4 · Reconstruction](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/4) | `████████████` 100% | 4/4 |
| [H6 · Uncertainty & blind spots](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/5) | `████████████` 100% | 3/3 |
| [H8 · Masking experiment](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/6) | `████████████` 100% | 3/3 |

| Owner | Progress | Done | Open tasks |
|---|---|---|---|
| Sashreek | `██████████░░` 85% | 11/13 | [view](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues?q=is%3Aopen+label%3Aowner%3Asashreek) |
| Logan | `███████████░` 92% | 11/12 | [view](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues?q=is%3Aopen+label%3Aowner%3Alogan) |
| Prithwijit | `██████████░░` 86% | 12/14 | [view](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues?q=is%3Aopen+label%3Aowner%3Aprithwijit) |
| Rudra | `██████████░░` 86% | 12/14 | [view](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues?q=is%3Aopen+label%3Aowner%3Arudra) |

| Epic | Status |
|---|---|
| ✅ [#1 EPIC · Science & data decision](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues/1) | 3/3 |
| ✅ [#2 EPIC · Model & uncertainty](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues/2) | 4/4 |
| ✅ [#3 EPIC · Optimizer & benchmark](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues/3) | 4/4 |
| ✅ [#4 EPIC · Platform & integration](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues/4) | 8/8 |
| ✅ [#5 EPIC · Streamlit app](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues/5) | 8/8 |
| ✅ [#6 EPIC · Validation & claims](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues/6) | 5/5 |
| 🔄 [#7 EPIC · Demo & submission](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues/7) | 2/5 |
<!-- PROGRESS:END -->

## 1. Why does this matter?

GNSS signals pass through the ionosphere, so storm-time changes in total electron content can degrade positioning and guidance. The May 2024 superstorm brought this risk into public view when farmers reported compromised GPS guidance. A map based only on the locations where measurements exist can hide the difference between observed and inferred regions.

This project makes that distinction visible. We use measured TEC over Brazil, where the network supports a blocked holdout test, and India, where coverage is sparse. The app shows estimated TEC, model uncertainty, observed coverage, and a blind-spot score, then compares hypothetical receiver placements. It is a one-day research prototype, not a real-time warning system or a substitute for operational ionospheric products.

## 2. Who else is working on it?

The closest prior work chooses where GNSS stations should go; the products after it map the ionosphere from the stations that exist. They are context and prior work, not direct competitors to a small, event-specific receiver-placement experiment.

| Work | What it already does | What we test alongside it |
|---|---|---|
| [Wang, Huang and Fang 2022](https://doi.org/10.1029/2020SW002675), *Space Weather* | Selects ground GNSS stations for global ionosphere maps by their information content. | Adding receivers at 1° in two low-latitude regions, with each choice scored on real data held out after real receivers are removed. |
| [Dashora and Harsha 2022](https://doi.org/10.1029/2022RS007548), *Radio Science* | Designs a GNSS receiver network for space-weather studies over India with unsupervised machine learning. | Where to add receivers to the existing network over India, with the placement rules first tested in Brazil against storm-day data. |
| [NASA CCMC ITMAP](https://ccmc.gsfc.nasa.gov/tools/ITMAP/) | Provides an interactive view of ionospheric model and data products. | A reproducible holdout test of sparse observations and candidate receiver additions for one storm day. |
| [JPL GIM / GAIM](https://www.jpl.nasa.gov/go/iono/) | Produces global ionospheric maps and model-based estimates. | How uncertainty and coverage vary across two selected low-latitude regions, with receiver-loss tests. |
| [IGS ionosphere products](https://igs.org/products/) | Provides global ionosphere products derived from GNSS observations for geodetic use. | A comparison of placement policies using held-out 4° blocks kept out of training and placement selection. |
| [USU-GAIM](https://ccmc.gsfc.nasa.gov/models/USU-GAIM~2.4.3/) | Assimilates observations into a physics-based global assimilation model. | A lightweight Gaussian-process reconstruction and explicitly bounded counterfactual placement experiment. |
| [WBMOD](https://ccmc.gsfc.nasa.gov/models/WBMOD~17/) | Models scintillation effects associated with ionospheric irregularities. | TEC observability and receiver placement; this project does not claim to model scintillation or replace WBMOD. |

**Why these do not answer our question.** Global ionospheric maps are built from the receivers that already exist. The IGS maps, for example, are given on a 2.5° × 5° grid (Hernández-Pajares et al. 2009), coarser than the 1° Madrigal cells used here, so the steep gradients around the anomaly crests are smoothed. A map, even one with an error estimate, says how well TEC is known where receivers already are. It does not say where one more receiver would reduce the error most, or whether that choice beats a simpler rule. That needs a counterfactual test: remove or add receivers and score the map on data held out from it. That test is what this project runs, for two low-latitude regions on a storm day and, in the validation check, on a quiet day.

## 3. Why is 24 hours enough?

The goal is a focused prototype, not a global operational service. The study is deliberately bounded to one public storm-day dataset, two regions, three representative time snapshots in the reported benchmark, and four placement policies. The processing, model, tests, benchmark runner, checksums, and app are in this repository; the raw files are obtainable from Madrigal or the linked team mirror.

The benchmark is 1,920 runs (3 snapshots × 4 removal levels × 2 budgets × 4 policies × 20 seeds) and takes about seven minutes on a laptop. The validation check adds 4,240 runs (1,680 for 7 receiver footprints on the benchmark snapshots, 2,560 at every 3 hours of the storm day and of a quiet day) in about 10 minutes on 10 cores. That makes a full rerun practical within a hackathon day once the raw files are available. The limited time is not evidence that the scientific question is fully settled: the limitations below describe the event, spatial resolution, model calibration, and idealized receiver-footprint assumptions.

## Demo

- Video: not yet recorded; see [issue #41](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues/41). Shot list and narration: [docs/demo-script.md](docs/demo-script.md).
- Live app: run locally with `streamlit run app.py` (needs the raw files in `data/raw/`, see Data and provenance).

What the app shows, for India (it opens there) or Brazil at any 5-minute step on 11 May 2024:
- **Map:** four layers from the Gaussian process fitted at that step: VTEC estimate, uncertainty (reducible std), coverage (measured now) and blind-spot score, with receivers, the region box and the dip equator.
- **New receivers:** numbered stars for each placement policy and budget k (1–10), picked from land and island cells only, with a dotted circle for what each one sees (536 km), and the uncertainty before and after adding them.
- **Data-loss test:** removes 25–75% of the receivers inside the box, with the same rule as the benchmark: a cell's data is lost when every receiver within 536 km of it is removed. It refits, scores the map on the lost cells (MAE, RMSE, share of truth within 1σ and 2σ) and places new receivers around the receivers that remain.
- **Benchmark:** uncertainty after adding k receivers for every policy (random over 20 seeds), with a before/after scorecard; the measured-error benchmark (from `results/<run_id>/` or the committed copy in `docs/benchmark/`); and whether new receivers still help at every 3 hours of the storm day and of a quiet day (from `docs/validation/`).

## Quick start

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt                          # or requirements-lock.txt: every package at the tested version
# put the three data files in data/raw/ (see "Data and provenance" below), then:
(cd data && shasum -a 256 -c SHA256SUMS)                 # each of the three files must say OK
python scripts/data_check.py                              # checks the raw data, draws the data-check figure
python benchmark.py                                     # reproduces the benchmark (about 7 minutes, writes results/<run_id>/)
python scripts/benchmark_figure.py                      # benchmark figure and the tracked copy in docs/benchmark/
python scripts/validation_check.py                      # footprint, other times, quiet day, paired tests, calibration (about 10 minutes; needs the two quiet-day files too)
streamlit run app.py                                    # opens the app
```

## Data and provenance

All data is real, public and from one day: **11 May 2024**, during the 10–11 May 2024 geomagnetic superstorm. Raw files are not stored in this repository.

| File | What it is | Size | Used for |
|---|---|---|---|
| `gps240511g.003.hdf5` | Madrigal GNSS TEC, binned 1° × 1° × 5 min (vertical TEC, TECU) | 158 MB | The map we reconstruct (Brazil and India boxes) |
| `site_20240511.002.h5` | Madrigal list of receivers used that day | 0.1 MB | Real receiver locations |
| `roti_132_2024.h5` | Madrigal ROTI (rate of TEC index) per receiver–satellite pierce point, from 30 s TEC. Units TECU/s; we multiply by 60 | 651 MB | Where irregularities (likely plasma bubbles) disturbed GNSS |

Regions: **Brazil** (lat −35° to +12°, lon −75° to −30°) is the test bench, because it has enough receivers to hold data out and check predictions. **India** (lat 0° to 35°, lon 65° to 100°) is the application, where public coverage is thinnest.

**Quiet-day comparison (validation check only):** 27 Dec 2024, when Kp stayed at or below 1.3 all day (GFZ; Matzka et al. 2021), against Kp 9 on 11 May 2024. It is used only by `scripts/validation_check.py`, not by the app or the reported benchmark. Get it from Madrigal the same way (2024 → December → 27):

| File | What it is | Size | SHA-256 |
|---|---|---|---|
| `gps241227g.002.hdf5` | Madrigal GNSS TEC, 1° × 1° × 5 min, 27 Dec 2024 | 145 MB | `7c2861bbd29517f1c0362b531fd57ff5588fa932043af5450d2a5cec76059b0b` |
| `site_20241227.001.h5` | Madrigal list of receivers used that day | 0.1 MB | `7d400e981a474f16be54283804e35b241097fd9dfd4442b14517da7b5e778b27` |

Check them with `(cd data && shasum -a 256 -c SHA256SUMS-quiet-day)`. These two files are not on the team mirror.

**Get the data:** Madrigal → World-wide GNSS Receiver Network → 2024 → May → 11 → *World-wide TEC from GPS/GLONASS: 2024-05-11*. Madrigal first asks for a name, email and affiliation (no password; kept as a browser cookie). Or download all three from the team mirror: **[Google Drive folder with the raw files](https://drive.google.com/drive/folders/1g-Ub9JXVrjwF3DM3cIOUgIESdY-LfFmK?usp=sharing)**. Madrigal is the original source; the mirror only saves time.

Save the three files in `data/raw/` and check them with `cd data && shasum -a 256 -c SHA256SUMS` (each must say OK). The checksums are:

| File | SHA-256 |
|---|---|
| `gps240511g.003.hdf5` | `fa728b30d75fc06ff58994431b8f12534284ec03eca6b0b61bfabf56c0171000` |
| `site_20240511.002.h5` | `1e43a07d765cac452b6d353522b5963e9a9103ddeff3eba4c8954927e6fcc563` |
| `roti_132_2024.h5` | `50e5e89d48e9873c1efab191b259652b028c99541b4dee9b57a17db3f2a76e0b` |

**Data citations** (format given by Madrigal; the PI asks to be contacted before the data is used in publications):

- Anthea Coster, MIT/Haystack Observatory. (2024) Data from the CEDAR Madrigal database. Available from https://w3id.org/cedar?experiment_list=experiments4/2024/gps/11may24&file_list=gps240511g.003.hdf5
- Anthea Coster, MIT/Haystack Observatory. (2024) Data from the CEDAR Madrigal database. Available from https://w3id.org/cedar?experiment_list=experiments4/2024/gps/11may24&file_list=site_20240511.002.h5
- Anthea Coster, MIT/Haystack Observatory. (2024) Data from the CEDAR Madrigal database. Available from https://w3id.org/cedar?experiment_list=experiments4/2024/gps/11may24&file_list=roti_132_2024.h5
- Anthea Coster, MIT/Haystack Observatory. (2024) Data from the CEDAR Madrigal database. Available from https://w3id.org/cedar?experiment_list=experiments4/2024/gps/27dec24&file_list=gps241227g.002.hdf5
- Anthea Coster, MIT/Haystack Observatory. (2024) Data from the CEDAR Madrigal database. Available from https://w3id.org/cedar?experiment_list=experiments4/2024/gps/27dec24&file_list=site_20241227.001.h5

**Land and islands for candidate sites:** `data/candidate_cells.csv` (committed) marks which 1° cells can host a new receiver. Land comes from Natural Earth 1:110m Admin 0 countries (public domain, https://www.naturalearthdata.com/), read from the copy bundled with the `pyogrio` package. Islands too small for that scale (Fernando de Noronha, Lakshadweep, Andaman and Nicobar, Maldives and others) are listed by hand in `scripts/make_candidate_cells.py`, which rebuilds the file (`pip install geopandas pyogrio` first; only that script needs them).

### Data check (hour 1)

`python scripts/data_check.py` reproduces these numbers and the figure below.

| | Brazil | India |
|---|---|---|
| Map cells in box | 2208 | 1296 |
| Receivers in box (site list) | 220 | 13 |
| Cells with data at ~21 local time | 1242 (56%) at 00:00 UTC | 175 (14%) at 15:30 UTC |
| Cells with data less than 10% of the day | 166 (8%) | 649 (50%) |
| Cells with data more than 90% of the day | 349 | 0 |
| ROTI points (after dropping > 10 TECU/min as cycle slips) | 877,915 | 44,338 |
| Share of ROTI points ≥ 0.25 TECU/min | 36–48% from 00 to 05 UTC (Brazilian night of 10–11 May), still 19–31% until 09 UTC; 2–5% in daytime | 2–7% all day |

![Storm-day data check](docs/figures/storm-data-check-11may2024.png)

What we can and cannot say from this:
- Brazil has enough real data for a holdout test. India does not: half its cells have data less than 10% of the day, and no cell has data most of the day. That is the blind spot.
- Over Brazil, irregularities were widespread through the storm night and lasted until about 06 local time. ROTI is only measured where receivers are, so the irregularity map is itself limited by coverage.
- We have not compared with a quiet May night, so we do not claim how much of this the storm caused. Published studies disagree on whether the storm strengthened plasma bubbles (see references).

### Uncertainty check (hour 6)

`python scripts/uncertainty_check.py` (about 40 s) fits a Gaussian process (anisotropic Matérn 3/2 plus white noise, length scales bounded at 200–2000 km, trained on each box plus a 5° margin) to single snapshots. It then tests the predicted uncertainty by hiding 20% of the 4° × 4° blocks of real data (5 seeds) and checking how many hidden values fall inside the predicted band.

| | Brazil 00:00 UTC (storm night) | Brazil 17:00 UTC (storm day) | India 15:30 UTC |
|---|---|---|---|
| Observed cells in the box (after QA) | 1216 | 1505 | 173 |
| Correlation length, latitude / longitude | 777 / 1057 km | 1020 / 1413 km | 1165 / 1705 km |
| Noise floor (white-noise term) | 4.9 TECU | 2.4 TECU | 3.4 TECU |
| Hidden cells within 1σ / 2σ (ideal 68 / 95%) | 83 / 96% | 73 / 94% | 66 / 93% |
| Weakest band, within 1σ / 2σ | north of +10° dip lat: 63 / 83% | −10° to +10° dip lat: 63 / 90% | −10° to +10° dip lat: 39 / 84% |
| Holdout MAE / RMSE | 4.10 / 5.91 TECU | 2.13 / 2.82 TECU | 3.09 / 4.09 TECU |

![Uncertainty check](docs/figures/uncertainty-check-11may2024.png)

What we can and cannot say from this:
- Overall the uncertainty is honest at 2σ (93–96% of hidden values inside), and slightly cautious at 1σ.
- It is not equally honest everywhere. Near the equatorial anomaly the model is overconfident: errors there are larger than it predicts. The model assumes VTEC is equally smooth everywhere, but storm-time gradients are steepest around the crests and the magnetic equator.
- Most of the uncertainty is geometry: where the reducible part is high is mostly where data are far away (rank correlation 0.76 over Brazil at night, 0.80 over India).
- The noise floor doubles on the storm night (4.9 vs 2.4 TECU), far above the reported measurement error (median dtec 0.92 TECU). It is structure smaller than a 1° cell, the same night when 36% of Brazil's ROTI points showed irregularities (2–5% in daytime). A new receiver cannot remove this part at our resolution.
- The highest blind-spot scores are open ocean at the box corners, where no receiver can go. Restricted to land and islands (the candidate rule below), the top five over Brazil are the Andes edge of Peru (twice), Colombia, Venezuela and Fernando de Noronha; over India they are Sindh (Pakistan), Gujarat, Car Nicobar, central India and Rajasthan. No receiver in the site list sits on Brazil's Atlantic islands (nearest to Fernando de Noronha: 380 km).

### Site check (hour 10)

`python scripts/site_check.py` picks 10 new sites per region with the geometry-only baselines and checks where they fall.

- **Candidate rule (#30): land plus islands.** A cell qualifies if any part of it is land, or it holds a listed island; open ocean never does. That gives 1366 of 2208 cells over Brazil and 726 of 1296 over India.
- **The rule matters.** Under the old rule (any cell), farthest-point put all 10 Brazilian picks and 6 of 10 Indian picks in open ocean. Under the new rule all 10 are on land or an island in both regions.
- **Brazil, farthest-point:** NW South America (Colombia, Venezuela, Guyana), the Andes edge (Peru, Bolivia) and two gaps in the Brazilian Amazon, 439–690 km from the nearest receiver. Five of the ten lie north of +9° dip latitude, under the northern crest, which is where the uncertainty check found the model overconfident.
- **India, farthest-point:** four in India (Gujarat, central India, Maharashtra coast, Rajasthan), Great Nicobar, the Coco Islands, the Maldives, and three in neighbouring countries (Afghanistan, Pakistan, Thailand), 730–1369 km from the nearest receiver. The rule is land, not national territory. An India-only network would filter on the `country` column.
- **Random picks land near existing receivers** (median 106 km over Brazil), because most land cells are already near the network.
- Farthest-point ignores physics and favours the box edges. It is a baseline; the model-based policy (#28) is what should beat it.

![Site check](docs/figures/site-check-11may2024.png)
- India's map looks calm because it has so little data (the model learns very long correlation lengths from 173 cells), not because its ionosphere was calm. Its uncertainty is a lower bound.

## Method

- Reconstruction: Gaussian process regression (Rasmussen and Williams 2006) per 5-minute snapshot (`model.GPR`): Constant × Matérn 3/2 + white noise, separate latitude and longitude length scales bounded at 200–2000 km, inputs in km, trained on the box plus a 5° margin. IDW (power 2; Shepard 1968) is the baseline (`model.IDW`).
- Uncertainty: the GPR predictive std; the part above the fitted noise floor (reducible std) is what new receivers can lower.
- Blind-spot score: mean of three parts, equal weights: reducible predictive std (the part above the noise floor) and distance to the nearest receiver, each scaled to 0–1 inside the box, plus the share of the day the cell has no data. Equal weights because no part has a physical reason to dominate; see `scripts/uncertainty_check.py`.
- Candidate sites: any 1° cell with land (Natural Earth 1:110m) or a listed island; never open ocean (`placement.candidate_cells`, #30).
- New receiver model: it measures every 1° cell within 536 km, the ground distance to its farthest pierce point at the 350 km shell of the Madrigal product (Rideout and Coster 2006) with a 30° elevation cutoff (`placement.view_radius_km`). Its effect on uncertainty comes from the Gaussian process without refitting (`placement.GridPosterior`).
- Placement policies (`placement.POLICIES`): random, farthest point (each pick is the candidate farthest from every receiver and earlier pick; Gonzalez 1985), and greedy uncertainty reduction (Krause, Singh and Guestrin 2008; each pick removes the most total GPR uncertainty across the box, overlapping 536 km footprints counted once; the 60 most promising candidates are scored exactly at each step). All pick from the same land and island cells.
- Baselines: no new receivers; random placement over 20 seeds.
- Evaluation protocol (`benchmark.py`): per case and seed, split the quality-checked cells into training, tuning and final-test 4° blocks (20% each held out, final test drawn first; spatial blocks as in Roberts et al. 2017; `splits.py`). Remove 0/25/50/75% of the receivers inside the box (nested); a training cell is lost when every receiver within 536 km of it is removed. Place k = 5 or 10 new receivers per policy on land or island cells that are not final-test cells; each reveals the held-out tuning and lost cells within 536 km. Refit with the kernel learned on the training cells and score MAE, RMSE and 1σ/2σ coverage on the final-test cells, which are never revealed. 3 cases × 4 removal levels × 2 budgets × 20 seeds.

## Results

_Only numbers produced by `benchmark.py`. Run `20261213T0834Z-b6ac04b` (commit b6ac04b, 1920 runs, 440 s on a laptop); config, per-run scores and summary are in [docs/benchmark/](docs/benchmark/). The table below is generated by `scripts/benchmark_figure.py`._

![Benchmark: MAE after losing receivers, per placement policy](docs/figures/benchmark-11may2024.png)

75% of the receivers inside the box removed, then 5 new receivers placed. Scores are on final-test 4° blocks that no
receiver reveals, mean over 20 seeds. The change is paired by seed against placing nothing, with a 95% interval.
"Won back" is the share of the error added by the removal that the new receivers remove. It can pass 100% because a new
receiver also reveals held-out tuning cells that were never in training, not only the cells that were lost.

<!-- generated by scripts/benchmark_figure.py from run 20261213T0834Z-b6ac04b; do not edit by hand -->
| Case | Policy | MAE (TECU) | RMSE (TECU) | Change vs none | Won back | Within 1σ / 2σ | Runs |
|---|---|---|---|---|---|---|---|
| Brazil 00:00 UTC (storm night) | No new receivers | 4.78 | 7.05 |  |  | 83% / 96% | 20 |
|  | Random | 4.69 | 6.91 | −0.09 ± 0.09 | 50% | 82% / 96% | 20 |
|  | Farthest point | 4.62 | 6.73 | −0.16 ± 0.10 | 93% | 81% / 95% | 20 |
|  | Greedy (uncertainty) | **4.59** | 6.75 | −0.19 ± 0.13 | 106% | 81% / 95% | 20 |
| Brazil 17:00 UTC (storm day) | No new receivers | 2.22 | 3.00 |  |  | 75% / 95% | 20 |
|  | Random | 2.18 | 2.95 | −0.04 ± 0.03 | 60% | 74% / 94% | 20 |
|  | Farthest point | 2.16 | 2.93 | −0.06 ± 0.03 | 85% | 73% / 94% | 20 |
|  | Greedy (uncertainty) | **2.15** | 2.92 | −0.07 ± 0.03 | 101% | 74% / 94% | 20 |
| India 15:30 UTC (night) | No new receivers | 3.63 | 4.65 |  |  | 68% / 94% | 20 |
|  | Random | 3.57 | 4.57 | −0.07 ± 0.09 | 39% | 66% / 92% | 20 |
|  | Farthest point | 3.46 | 4.30 | −0.18 ± 0.12 | 100% | 66% / 95% | 20 |
|  | Greedy (uncertainty) | **3.39** | 4.23 | −0.24 ± 0.13 | 135% | 68% / 95% | 20 |

What this shows, and what it does not:

- Greedy uncertainty reduction has the lowest error in all three cases and wins back 101–135% of the added error,
  against 85–100% for farthest point and 39–60% for random. Greedy and farthest point beat placing nothing in every case
  (95% intervals exclude zero); random's interval includes zero in Brazil at night and in India.
- Greedy beats random clearly in Brazil by day (−0.03 ± 0.02 TECU) and in India (−0.17 ± 0.13 TECU); in Brazil at night
  the interval includes zero (−0.10 ± 0.14 TECU).
- Greedy versus farthest point: greedy is 0.01–0.06 TECU better at 75% removal and wins in 55–65% of seeds, but no
  interval excludes zero. Paired Wilcoxon tests with Holm correction (validation check below) find greedy significantly
  better in 3 of 24 benchmark settings (Brazil by day, 10 receivers, 0–50% removal, about −0.04 TECU) and significantly
  worse in none.
- The effects are small: with 5 new receivers, up to 0.25 TECU on errors of 2–5 TECU (up to 0.29 TECU with 10). With all
  receivers kept (0% removal) and 5 new receivers, only the Brazil-by-day gains (random and greedy) clear their intervals.
- With 10 new receivers, greedy still has the lowest error at 75% removal in all three cases (wins back 144–163%, farthest
  point 109–131%, random 91–113%). Random catches up with farthest point, and beats it in Brazil by day at 0–50% removal.
  Full table: [docs/benchmark/metrics.csv](docs/benchmark/metrics.csv) and the app's Benchmark tab.
- Uncertainty is close to nominal in India (1σ 63–68%, nominal 68%) and conservative in Brazil (1σ 73–83%); 2σ is
  92–96% everywhere (nominal 95%).
- On 20 fresh seeds (20–39) that the reported run never used, every policy again beats placing nothing at 75% removal with 5 new receivers (all 95% intervals exclude zero), and greedy again has the lowest error, although in Brazil by day only by 0.001 TECU. Random's gain is not stable across seed sets: it wins back 100% in Brazil at night on the fresh seeds (50% on seeds 0–19), and its intervals exclude zero there and in India. So the gap between random and the other two policies is smaller than the table above suggests. Details: [docs/robustness/summary.md](docs/robustness/summary.md) (`scripts/robustness_check.py`), which also runs the model at every hour of the day and the app across its settings, without errors.
- Best on average is not safest in the bad cases (the mean-versus-tail question and the restart check follow Satapathy 2026). Over 40 seeds, the worst 20% of seeds (CVaR at 20%) on the Brazil storm night lose 0.21 TECU with greedy (single worst seed +0.57) against 0.11 with farthest point and 0.15 with random; in India greedy and farthest point are similar (+0.05 and +0.06) and random is worst (+0.12). Refitting every kernel with 10 optimizer restarts instead of 2 (seeds 0–9) finds the same optimum in all 30 fits and leaves every benchmark number unchanged; in 4 of those 10 India fits the east–west length scale sits at its 2000 km upper bound. Details: [docs/robustness/summary.md](docs/robustness/summary.md).
- Reproduced on a second machine: a fresh Linux runner (GitHub Actions, `.github/workflows/clean-clone.yml`) downloaded the data from the mirror, matched the checksums, passed all tests and reran the full benchmark. All 1920 runs match this run to within 1e-6 TECU, with the same 10,800 site picks and an identical table above ([run 49116692663](https://github.com/sashreek-satapathy/ionosphere-blindspot/actions/runs/49116692663); `scripts/compare_runs.py`).
- The table above is one storm day, three snapshots and two regions, with each new receiver seeing every cell within
  536 km. The validation check below widens all three.

### Validation beyond the reported benchmark

_`scripts/validation_check.py`: 4,240 runs in 672 s on 10 cores, 0 failures. 75% of the receivers inside the box removed,
5 new receivers, seeds 0–19. Every table is in [docs/validation/summary.md](docs/validation/summary.md)._

- **Receiver footprint.** A real receiver gets one pierce point per satellite in view, not every cell within 536 km. With
  the planners unchanged, we let the new receivers reveal less. The direction of the result holds; its size does not.
  If they reveal only 10% of the cells within 536 km, every policy still lowers the error on average in all three cases,
  but farthest point and greedy win back 23–50% of the lost error instead of 85–135%, and only farthest point in Brazil by
  day stays significant after correction. With a 274 km radius (50° elevation cutoff) they win back 39–96%; with 782 km
  (20°), 104–173%. The won-back numbers in the table above are an upper end.
- **Other times and a quiet day.** Every 3 hours of the storm day (Kp 9) and of 27 Dec 2024 (Kp at most 1.3), in both
  regions: farthest point lowers the error on average at 30 of 32 times and greedy at 31, significantly at 12 each
  after correction (at many times losing the receivers cost under 0.05 TECU, so there was little to win back). Greedy has
  the lowest error at 20 of 32 times. The gain is not storm-specific: the largest are on the storm day in India in the
  afternoon (farthest point −0.69 TECU at 12:00 UTC) and on the quiet day in India in the afternoon (greedy −0.59 TECU)
  and Brazil in the evening (greedy −0.53 TECU).
- **Is greedy worth its cost?** Over the 32 conditions as units, greedy's error is below farthest point's in 23, by a
  median of 0.02 TECU (Wilcoxon signed-rank test over conditions, p = 0.003): a consistent but small edge, significant
  within a single condition only once. It takes 1.2 s to choose 5 sites against 0.007 s for farthest point. For a planner,
  farthest point does nearly as well for almost no cost; greedy is worth it only when its small extra gain matters. The
  app defaults to farthest point.
- **Over-confidence near the equatorial anomaly.** Pooled over each day, 1σ coverage is near nominal at the anomaly
  crests (5–20° dip latitude) in India (63–68%) and too cautious in Brazil (75%). The clearer problem is the tails: at the
  India crests, 2σ holds 87–91% of the held-out truth instead of 95%, on the storm day and the quiet day alike. Rescaling
  σ on the tuning cells, one factor per band, brings 1σ at the crests to 65–68% but leaves 2σ there at 86–90%. The
  errors are heavier-tailed than a Gaussian, so no single scale fixes both. 1σ coverage at the crests falls below 60% at
  3 of the 32 times, all in India. It is not a storm effect: the quiet day is slightly worse than the storm day there.

## Limitations

- Not S4 / σφ; TEC-related observability only (ROTI as a proxy if used).
- Region- and event-specific; not a global or real-time product.
- The Gaussian process assumes VTEC is equally smooth everywhere and its errors are Gaussian. At the anomaly crests over India its 2σ band holds 87–91% of held-out truth instead of 95%, and rescaling σ fixes 1σ but not 2σ: the errors are heavier-tailed than the model assumes (validation check). A heavier-tailed likelihood, or a kernel whose smoothness changes with dip latitude, is the next step.
- Structure smaller than a 1° cell (4.9 TECU on the storm night) cannot be reconstructed or removed by any receiver placement at this resolution.
- A new receiver is assumed to measure every 1° cell within 536 km (30° elevation cutoff at the 350 km shell) in every 5-minute step. A real receiver sees one pierce point per visible satellite, so this is optimistic; counting only the receiver's own cell would be the pessimistic case. Cells seen by two new receivers count once. The validation check measures the effect: if a new receiver reveals only 10% of those cells, farthest point and greedy win back 23–50% of the lost error instead of 85–135%.
- Two days (one storm, one quiet) and two regions. The quiet day is in December and the storm in May, so differences between them mix storm effects with season.

## Team

We are all tech leads: everyone codes and reviews. Science is led by Sashreek and Logan.

| Member | Focus |
|---|---|
| Sashreek Satapathy | Physics and data checks, baselines, limitations, audit |
| Logan | Statistics: GPR model, uncertainty, greedy placement |
| Prithwijit | Data loader, benchmark runner, integration, clean-clone test |
| Rudra Jadhav | Streamlit app, maps, placement view, demo visuals |

## How we work (commit history)

- Everyone commits **from their own GitHub account**, so the history shows who built what.
- One task per commit or pull request, with a message that says what changed and the issue it closes, e.g. `GPR reconstruction with predictive std (closes #18)`.
- No raw data, secrets or generated results in git. `data/raw/` and `results/` are ignored.
- History is never rewritten (no force-push): the rules ask us to keep the full history.
- `github-actions[bot]` commits titled `chore: update progress` only refresh the progress table above.

## References

**The headline (May 2024 storm and GNSS failures)**
- Space.com, "Powerful solar storms are a nightmare for farmers": https://www.space.com/the-universe/sun/wonky-row-crops-and-possessed-tractors-the-surprising-impact-of-solar-storms-on-modern-farming
- Fox Weather, "Extreme solar storms took tractors in circles while farmers were planting crops" (NOAA SWPC quotes): https://www.foxweather.com/earth-space/extreme-solar-storms-disrupted-us-crop-planting
- Business Insider, John Deere dealership on compromised RTK guidance: https://businessinsider.in/retail/news/john-deere-dealership-says-a-solar-storm-left-gps-tracking-on-farmers-tractors-extremely-compromised/amp_articleshow/110095469.cms
- MPR News (June 2026), Gannon storm cost to corn growers and lack of upgrades since: https://www.mprnews.org/story/2026/06/11/gannon-solar-storm-cost-corn-growers-a-billion-dollars

**The storm over South America**
- Super equatorial plasma bubble over the American sector during the May 2024 storm, *Space Weather* (Dec 2024): https://doaj.org/article/ebcb981103124634ba345559186e1996
- FAPESP-indexed study of the May 2024 storm's ionospheric effects over Brazil: https://bv.fapesp.br/en/publicacao/276288/
- Comparison of intense Solar Cycle 25 storms, *Annales Geophysicae* (2026): https://angeo.copernicus.org/articles/44/489/2026/

**Who else works on this (prior work we build on)**
- Wang, Huang and Fang (2022), "Ground GNSS Station Selection to Generate the Global Ionosphere Maps Using the Information Content", *Space Weather* 20(1), e2020SW002675: https://doi.org/10.1029/2020SW002675
- Dashora and Harsha (2022), "Designing an Optimal GNSS Receiver Network for Space Weather Studies Using Unsupervised Machine Learning Algorithm", *Radio Science* 57(12), e2022RS007548 (Indian region): https://doi.org/10.1029/2022RS007548
- Gaussian-process TEC maps from sparse stations, *Acta Geodaetica et Geophysica*: https://link.springer.com/article/10.1007/s40328-021-00368-y
- Near-real-time VTEC maps for Latin America (INPE TECMAP): https://arxiv.org/pdf/1909.05213
- VTEC estimates with uncertainty: https://arxiv.org/html/2503.06144v1
- Sensor placement with greedy variance reduction (environmental data): https://arxiv.org/pdf/2211.10381 · generic GP placement tools `sgp-tools`: https://github.com/itskalvik/sgp-tools
- Hernández-Pajares, M., Juan, J. M., Sanz, J., Orus, R., Garcia-Rigo, A., Feltens, J. et al. (2009), "The IGS VTEC maps: a reliable source of ionospheric information since 1998", *Journal of Geodesy* 83, 263–275. https://doi.org/10.1007/s00190-008-0266-1 (grid of the IGS global maps)
- Operational map products for context: NASA CCMC ITMAP https://ccmc.gsfc.nasa.gov/tools/ITMAP/ · JPL GIM/GAIM https://www.jpl.nasa.gov/go/iono/ · IGS products https://igs.org/products/ · USU-GAIM https://ccmc.gsfc.nasa.gov/models/USU-GAIM~2.4.3/ · WBMOD https://ccmc.gsfc.nasa.gov/models/WBMOD~17/

**Physics and thresholds**
- ROTI categories and the 0.25 TECU/min indicator: https://f1000research.com/articles/12-44 · https://www.frontiersin.org/journals/astronomy-and-space-sciences/articles/10.3389/fspas.2023.1125950/pdf
- ROTI versus S4 and its limits: https://doi.org/10.1029/2018JA026353 · https://doi.org/10.1029/2021RS007420
- Plasma bubble drift over Brazil: https://frontiersin.org/articles/10.3389/fspas.2023.1252511/pdf · https://doaj.org/article/b76b5797ab7041b18b0d2cf103acb49f
- Anisotropic, non-stationary VTEC correlation in kriging: https://angeo.copernicus.org/articles/33/1071/2015/angeo-33-1071-2015.pdf
- Madrigal GNSS TEC product: https://www.haystack.mit.edu/geospace/geospace-projects/using-gnss-to-measure-ionospheric-tec
- Brazilian GNSS network RBMC (IBGE): https://www.ibge.gov.br/en/geosciences/geodetic-positioning/geodetic-networks/20079-brazilian-network-for-continuous-monitoring-gnss-systems.html
- Geomagnetic indices (Kp, Ap, F10.7): GFZ Potsdam, https://kp.gfz.de/
- Matzka, J., Stolle, C., Yamazaki, Y., Bronkalla, O. and Morschhauser, A. (2021), "The geomagnetic Kp index and derived indices of geomagnetic activity", *Space Weather* 19(5), e2020SW002641. https://doi.org/10.1029/2020SW002641 (the Kp values in the physics check and the choice of the quiet day, 27 Dec 2024)
- Rideout, W. and Coster, A. (2006), "Automated GPS processing for global total electron content data", *GPS Solutions* 10, 219–228. https://doi.org/10.1007/s10291-006-0029-5 (the Madrigal TEC product and its 350 km shell)
- Pi, X., Mannucci, A. J., Lindqwister, U. J. and Ho, C. M. (1997), "Monitoring of global ionospheric irregularities using the worldwide GPS network", *Geophysical Research Letters* 24(18), 2283–2286. https://doi.org/10.1029/97GL02273 (ROTI)
- IGRF-14, the International Geomagnetic Reference Field (IAGA Working Group V-MOD), coefficients read with `ppigrf`: https://www.ncei.noaa.gov/products/international-geomagnetic-reference-field (dip equator and dip latitude)

**Method**
- Rasmussen, C. E. and Williams, C. K. I. (2006), *Gaussian Processes for Machine Learning*, MIT Press. http://gaussianprocess.org/gpml/ (Gaussian process regression, Matérn kernel)
- Shepard, D. (1968), "A two-dimensional interpolation function for irregularly-spaced data", *Proceedings of the 23rd ACM National Conference*, 517–524. https://doi.org/10.1145/800186.810616 (IDW baseline)
- Gonzalez, T. F. (1985), "Clustering to minimize the maximum intercluster distance", *Theoretical Computer Science* 38, 293–306. https://doi.org/10.1016/0304-3975(85)90224-5 (farthest-point placement)
- Krause, A., Singh, A. and Guestrin, C. (2008), "Near-optimal sensor placements in Gaussian processes: theory, efficient algorithms and empirical studies", *Journal of Machine Learning Research* 9, 235–284. https://jmlr.org/papers/v9/krause08a.html (greedy uncertainty-reduction placement)
- Roberts, D. R. et al. (2017), "Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure", *Ecography* 40, 913–929. https://doi.org/10.1111/ecog.02881 (spatial block holdout)

**Evaluation**
- Rockafellar, R. T. and Uryasev, S. (2000), "Optimization of conditional value-at-risk", *Journal of Risk* 2(3), 21–41. https://doi.org/10.21314/JOR.2000.038 (CVaR: the worst-20%-of-seeds measure in docs/robustness/)
- Satapathy, S. (2026). When does tail-risk optimization change a quantum gate? An equivalence boundary for mean and CVaR control. Zenodo. https://doi.org/10.5281/zenodo.23381379 (Source of two robustness checks in docs/robustness/: judging each placement policy by its worst seeds as well as its average, and testing whether the optimizer's restart budget drives the results.)

- Wilcoxon, F. (1945), "Individual comparisons by ranking methods", *Biometrics Bulletin* 1(6), 80–83. https://doi.org/10.2307/3001968 (signed-rank test for the paired policy comparisons, validation check)
- Holm, S. (1979), "A simple sequentially rejective multiple test procedure", *Scandinavian Journal of Statistics* 6(2), 65–70. https://www.jstor.org/stable/4615733 (correction for testing many conditions at once)
- Efron, B. (1979), "Bootstrap methods: another look at the jackknife", *The Annals of Statistics* 7(1), 1–26. https://doi.org/10.1214/aos/1176344552 (bootstrap intervals of the paired differences)

**Software**
- Harris, C. R. et al. (2020), "Array programming with NumPy", *Nature* 585, 357–362. https://doi.org/10.1038/s41586-020-2649-2
- Virtanen, P. et al. (2020), "SciPy 1.0: fundamental algorithms for scientific computing in Python", *Nature Methods* 17, 261–272. https://doi.org/10.1038/s41592-019-0686-2
- Pedregosa, F. et al. (2011), "Scikit-learn: machine learning in Python", *Journal of Machine Learning Research* 12, 2825–2830. https://jmlr.org/papers/v12/pedregosa11a.html (the Gaussian process)
- McKinney, W. (2010), "Data structures for statistical computing in Python", *Proceedings of the 9th Python in Science Conference*, 56–61. https://doi.org/10.25080/Majora-92bf1922-00a (pandas)
- Hoyer, S. and Hamman, J. (2017), "xarray: N-D labeled arrays and datasets in Python", *Journal of Open Research Software* 5(1), 10. https://doi.org/10.5334/jors.148
- Hunter, J. D. (2007), "Matplotlib: a 2D graphics environment", *Computing in Science & Engineering* 9(3), 90–95. https://doi.org/10.1109/MCSE.2007.55
- h5py https://www.h5py.org · Plotly https://plotly.com/python/ · Streamlit https://streamlit.io · pytest https://docs.pytest.org · ppigrf https://github.com/IAGA-VMOD/ppigrf · gdown (data download in the clean-clone workflow) https://github.com/wkentaro/gdown
- Natural Earth 1:110m Admin 0 countries, public domain: https://www.naturalearthdata.com/ (read with geopandas, https://geopandas.org, and pyogrio for the candidate-cell file only).

## AI tools used

| Team member | AI tool | Used for |
|---|---|---|
| Sashreek Satapathy | Claude (Anthropic), via Claude Code | The science, ideation, logic and algorithms are Sashreek's, and part of the code. Claude Code, run under his direction, wrote and ran the rest of the code, the checks and the documentation (data checks, benchmark, robustness and validation checks, app features, README) and managed the repository (issues, merges, CI). |
| Logan | GPT-6.3 Astra (OpenAI) | Wrote and ran code and documentation under Logan's direction. |
| Prithwijit Mallik | GPT-6 (OpenAI) | Finding and fixing bugs, reading error messages, improving and organising Python scripts, running tests and reproducibility checks, and reviewing documentation. He reviewed and tested every suggestion before using it. |
| Rudra Jadhav | GitHub Copilot | UI polish of the app (#56) and the README sections on motivation, related work and scope (#57). |

## Pre-existing code declaration

Written before kickoff and **not** part of the scored project:

- Repository tooling only: issue templates, PR template, `.github/workflows/progress.yml` and `scripts/update_progress.py` (progress tracking for our issue board).
- Planning documents (research notes, specs) were prepared privately and are not code.

All project code in this repository was written after kickoff; see the commit history.
