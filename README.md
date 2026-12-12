# IONOSPHERE BLINDSPOT

> Blind Spot Hackathon 2026 · Kickoff phrase: **"After the headlines."**
> Research prototype — not for navigation, aviation or safety use.

**Event studied: the 10–11 May 2024 geomagnetic superstorm ("Gannon" storm). Main data day: 11 May 2024.** Not December 2024.

**Problem (one sentence):** The low-latitude ionosphere, where GNSS is disrupted most during storms like May 2024, is the least-observed on Earth, and nobody publishes an open, tested way to decide where new receivers would close those blind spots.

**How it connects to the kickoff phrase:** The May 2024 superstorm made headlines when GPS guidance failed on farms mid-planting, then the news moved on with no fix in place. We find the ionospheric blind spots that storm exposed, in real data over Brazil (test bench) and India (application), and show where new receivers would close them.

## Progress

<!-- PROGRESS:START -->
![progress](https://img.shields.io/badge/progress-16%25-red)

**Overall:** `███░░░░░░░░░░░░░░░░░` **16%** — 6 of 37 tasks done

| Milestone | Progress | Done |
|---|---|---|
| [H0 · Kickoff & freeze problem](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/1) | `████████░░░░` 67% | 2/3 |
| [H1 · Feasibility gate](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/2) | `████████░░░░` 67% | 2/3 |
| [H10 · Placement optimizer](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/7) | `░░░░░░░░░░░░` 0% | 0/3 |
| [H12 · Baselines & evaluation](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/8) | `░░░░░░░░░░░░` 0% | 0/3 |
| [H14 · Scientific audit](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/9) | `░░░░░░░░░░░░` 0% | 0/2 |
| [H16 · Polish core flow](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/10) | `░░░░░░░░░░░░` 0% | 0/3 |
| [H18 · README & reproducibility](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/11) | `░░░░░░░░░░░░` 0% | 0/2 |
| [H2 · Data pipeline & first map](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/3) | `██████░░░░░░` 50% | 2/4 |
| [H20 · Demo & Q&A](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/12) | `░░░░░░░░░░░░` 0% | 0/2 |
| [H22 · Freeze & submit](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/13) | `░░░░░░░░░░░░` 0% | 0/2 |
| [H4 · Reconstruction](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/4) | `░░░░░░░░░░░░` 0% | 0/4 |
| [H6 · Uncertainty & blind spots](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/5) | `░░░░░░░░░░░░` 0% | 0/3 |
| [H8 · Masking experiment](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/6) | `░░░░░░░░░░░░` 0% | 0/3 |

| Owner | Progress | Done | Open tasks |
|---|---|---|---|
| Sashreek | `███░░░░░░░░░` 25% | 3/12 | [view](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues?q=is%3Aopen+label%3Aowner%3Asashreek) |
| Logan | `██░░░░░░░░░░` 17% | 2/12 | [view](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues?q=is%3Aopen+label%3Aowner%3Alogan) |
| Prithwijit | `█░░░░░░░░░░░` 7% | 1/15 | [view](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues?q=is%3Aopen+label%3Aowner%3Aprithwijit) |
| Rudra | `███░░░░░░░░░` 21% | 3/14 | [view](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues?q=is%3Aopen+label%3Aowner%3Arudra) |

| Epic | Status |
|---|---|
| ✅ [#1 EPIC · Science & data decision](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues/1) | 3/3 |
| ⬜ [#2 EPIC · Model & uncertainty](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues/2) | 0/4 |
| ⬜ [#3 EPIC · Optimizer & benchmark](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues/3) | 0/4 |
| ⬜ [#4 EPIC · Platform & integration](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues/4) | 0/8 |
| 🔄 [#5 EPIC · Streamlit app](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues/5) | 2/8 |
| 🔄 [#6 EPIC · Validation & claims](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues/6) | 1/5 |
| ⬜ [#7 EPIC · Demo & submission](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues/7) | 0/5 |
<!-- PROGRESS:END -->

## 1. Why does this matter?

## 2. Who else is working on it?

| Work | What it already does | What we test that it doesn't, in this form |
|---|---|---|
| NASA CCMC ITMAP | | |
| JPL GIM / GAIM | | |
| IGS ionosphere products | | |
| USU-GAIM | | |
| WBMOD | | |

## 3. Why is 24 hours enough?

## Demo

- Video (2–3 min): _link_
- Live app: _link or "run locally"_

## Quick start

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/data_check.py                              # checks the raw data, draws the data-check figure
python run_experiment.py --config configs/default.yaml   # reproduces the benchmark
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

**Get the data:** Madrigal → World-wide GNSS Receiver Network → 2024 → May → 11 → *World-wide TEC from GPS/GLONASS: 2024-05-11*. Or download all three from the team mirror: **[Google Drive folder with the raw files](https://drive.google.com/drive/folders/1g-Ub9JXVrjwF3DM3cIOUgIESdY-LfFmK?usp=sharing)**. Madrigal is the original source; the mirror only saves time.

Save the three files in `data/raw/` and check them with `shasum -a 256 data/raw/*`. The checksums must match:

| File | SHA-256 |
|---|---|
| `gps240511g.003.hdf5` | `fa728b30d75fc06ff58994431b8f12534284ec03eca6b0b61bfabf56c0171000` |
| `site_20240511.002.h5` | `1e43a07d765cac452b6d353522b5963e9a9103ddeff3eba4c8954927e6fcc563` |
| `roti_132_2024.h5` | `50e5e89d48e9873c1efab191b259652b028c99541b4dee9b57a17db3f2a76e0b` |

**Data citations** (format given by Madrigal; the PI asks to be contacted before the data is used in publications):

- Anthea Coster, MIT/Haystack Observatory. (2024) Data from the CEDAR Madrigal database. Available from https://w3id.org/cedar?experiment_list=experiments4/2024/gps/11may24&file_list=gps240511g.003.hdf5
- Anthea Coster, MIT/Haystack Observatory. (2024) Data from the CEDAR Madrigal database. Available from https://w3id.org/cedar?experiment_list=experiments4/2024/gps/11may24&file_list=site_20240511.002.h5
- Anthea Coster, MIT/Haystack Observatory. (2024) Data from the CEDAR Madrigal database. Available from https://w3id.org/cedar?experiment_list=experiments4/2024/gps/11may24&file_list=roti_132_2024.h5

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

## Method

- Reconstruction:
- Uncertainty:
- Blind-spot score:
- Placement policy:
- Baselines:
- Evaluation protocol (splits, seeds, removal levels):

## Results

_Only numbers produced by `run_experiment.py`. Run id and config are listed for each._

| Policy | MAE | RMSE | 1σ coverage | Runs |
|---|---|---|---|---|

## Limitations

- Not S4 / σφ; TEC-related observability only (ROTI as a proxy if used).
- Region- and event-specific; not a global or real-time product.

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
- Wang et al. 2022, "Ground GNSS Station Selection to Generate the Global Ionosphere Maps Using the Information Content", *Space Weather*: https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2020SW002675
- Dashora et al. 2022, "Designing an Optimal GNSS Receiver Network for Space Weather Studies Using Unsupervised Machine Learning Algorithm", *Radio Science* (Indian region): https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2022RS007548
- Gaussian-process TEC maps from sparse stations, *Acta Geodaetica et Geophysica*: https://link.springer.com/article/10.1007/s40328-021-00368-y
- Near-real-time VTEC maps for Latin America (INPE TECMAP): https://arxiv.org/pdf/1909.05213
- VTEC estimates with uncertainty: https://arxiv.org/html/2503.06144v1
- Sensor placement with greedy variance reduction (environmental data): https://arxiv.org/pdf/2211.10381 · generic GP placement tools `sgp-tools`: https://github.com/itskalvik/sgp-tools
- Operational map products for context: NASA CCMC ITMAP https://ccmc.gsfc.nasa.gov/tools/ITMAP/ · JPL GIM/GAIM https://www.jpl.nasa.gov/go/iono/ · IGS products https://igs.org/products/ · USU-GAIM https://ccmc.gsfc.nasa.gov/models/USU-GAIM~2.4.3/ · WBMOD https://ccmc.gsfc.nasa.gov/models/WBMOD~17/

**Physics and thresholds**
- ROTI categories and the 0.25 TECU/min indicator: https://f1000research.com/articles/12-44 · https://www.frontiersin.org/journals/astronomy-and-space-sciences/articles/10.3389/fspas.2023.1125950/pdf
- ROTI versus S4 and its limits: https://doi.org/10.1029/2018JA026353 · https://doi.org/10.1029/2021RS007420
- Plasma bubble drift over Brazil: https://frontiersin.org/articles/10.3389/fspas.2023.1252511/pdf · https://doaj.org/article/b76b5797ab7041b18b0d2cf103acb49f
- Anisotropic, non-stationary VTEC correlation in kriging: https://angeo.copernicus.org/articles/33/1071/2015/angeo-33-1071-2015.pdf
- Madrigal GNSS TEC product: https://www.haystack.mit.edu/geospace/geospace-projects/using-gnss-to-measure-ionospheric-tec
- Brazilian GNSS network RBMC (IBGE): https://www.ibge.gov.br/en/geosciences/geodetic-positioning/geodetic-networks/20079-brazilian-network-for-continuous-monitoring-gnss-systems.html
- Geomagnetic indices (Kp, Ap, F10.7): GFZ Potsdam, https://kp.gfz.de/

**Software**
- IGRF magnetic field via `ppigrf`; numpy, h5py, scipy, scikit-learn, matplotlib, plotly, streamlit.

## AI tools used

_The rules ask every team to say which AI tools were used and how. List each tool and what it was used for._

| Tool | Used for |
|---|---|

## Pre-existing code declaration

Written before kickoff and **not** part of the scored project:

- Repository tooling only: issue templates, PR template, `.github/workflows/progress.yml` and `scripts/update_progress.py` (progress tracking for our issue board).
- Planning documents (research notes, specs) were prepared privately and are not code.

All project code in this repository was written after kickoff; see the commit history.
