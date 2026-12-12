# IONOSPHERE BLINDSPOT

> Blind Spot Hackathon 2026 · Kickoff phrase: **"After the headlines."**
> Research prototype — not for navigation, aviation or safety use.

**Event studied: the 10–11 May 2024 geomagnetic superstorm ("Gannon" storm). Main data day: 11 May 2024.** Not December 2024.

**Problem (one sentence):** The low-latitude ionosphere, where GNSS is disrupted most during storms like May 2024, is the least-observed on Earth, and nobody publishes an open, tested way to decide where new receivers would close those blind spots.

**How it connects to the kickoff phrase:** The May 2024 superstorm made headlines when GPS guidance failed on farms mid-planting, then the news moved on with no fix in place. We find the ionospheric blind spots that storm exposed, in real data over Brazil (test bench) and India (application), and show where new receivers would close them.

## Progress

<!-- PROGRESS:START -->
![progress](https://img.shields.io/badge/progress-0%25-red)

**Overall:** `░░░░░░░░░░░░░░░░░░░░` **0%** — 0 of 37 tasks done

| Milestone | Progress | Done |
|---|---|---|
| [H0 · Kickoff & freeze problem](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/1) | `░░░░░░░░░░░░` 0% | 0/3 |
| [H1 · Feasibility gate](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/2) | `░░░░░░░░░░░░` 0% | 0/3 |
| [H10 · Placement optimizer](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/7) | `░░░░░░░░░░░░` 0% | 0/3 |
| [H12 · Baselines & evaluation](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/8) | `░░░░░░░░░░░░` 0% | 0/3 |
| [H14 · Scientific audit](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/9) | `░░░░░░░░░░░░` 0% | 0/2 |
| [H16 · Polish core flow](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/10) | `░░░░░░░░░░░░` 0% | 0/3 |
| [H18 · README & reproducibility](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/11) | `░░░░░░░░░░░░` 0% | 0/2 |
| [H2 · Data pipeline & first map](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/3) | `░░░░░░░░░░░░` 0% | 0/4 |
| [H20 · Demo & Q&A](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/12) | `░░░░░░░░░░░░` 0% | 0/2 |
| [H22 · Freeze & submit](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/13) | `░░░░░░░░░░░░` 0% | 0/2 |
| [H4 · Reconstruction](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/4) | `░░░░░░░░░░░░` 0% | 0/4 |
| [H6 · Uncertainty & blind spots](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/5) | `░░░░░░░░░░░░` 0% | 0/3 |
| [H8 · Masking experiment](https://github.com/sashreek-satapathy/ionosphere-blindspot/milestone/6) | `░░░░░░░░░░░░` 0% | 0/3 |

| Owner | Progress | Done | Open tasks |
|---|---|---|---|
| Sashreek | `░░░░░░░░░░░░` 0% | 0/12 | [view](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues?q=is%3Aopen+label%3Aowner%3Asashreek) |
| Logan | `░░░░░░░░░░░░` 0% | 0/12 | [view](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues?q=is%3Aopen+label%3Aowner%3Alogan) |
| Prithwijit | `░░░░░░░░░░░░` 0% | 0/15 | [view](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues?q=is%3Aopen+label%3Aowner%3Aprithwijit) |
| Rudra | `░░░░░░░░░░░░` 0% | 0/14 | [view](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues?q=is%3Aopen+label%3Aowner%3Arudra) |

| Epic | Status |
|---|---|
| ⬜ [#1 EPIC · Science & data decision](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues/1) | 0/3 |
| ⬜ [#2 EPIC · Model & uncertainty](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues/2) | 0/4 |
| ⬜ [#3 EPIC · Optimizer & benchmark](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues/3) | 0/4 |
| ⬜ [#4 EPIC · Platform & integration](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues/4) | 0/8 |
| ⬜ [#5 EPIC · Streamlit app](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues/5) | 0/8 |
| ⬜ [#6 EPIC · Validation & claims](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues/6) | 0/5 |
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
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python run_experiment.py --config configs/default.yaml   # reproduces the benchmark
streamlit run app.py                                    # opens the app
```

## Data and provenance

| Dataset | Source / URL | Observable | Region | Time window | Real or synthetic |
|---|---|---|---|---|---|
| Madrigal GNSS TEC, binned 1° × 1° × 5 min (`gps240511g.00?.hdf5`) | CEDAR Madrigal, MIT Haystack | VTEC (TECU) | Brazil (lat −35° to +12°, lon −75° to −30°) and India (lat 0° to 35°, lon 65° to 100°) | 11 May 2024 (storm day) | Real |
| Madrigal receiver site list (`site_20240511.001.h5`) | CEDAR Madrigal, MIT Haystack | Receiver locations | Same boxes | 11 May 2024 | Real |

Data citation: Anthea Coster, MIT/Haystack Observatory. (2024) Data from the CEDAR Madrigal database, World-wide GNSS Receiver Network, experiment of 11 May 2024. Exact file link and SHA-256 checksums are added here once downloaded.

Raw files are public data, not code, and are not stored in this repository. Download them from Madrigal (World-wide GNSS Receiver Network → 2024 → May → 11) into `data/raw/`.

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

| Member | Role |
|---|---|
| Sashreek Satapathy | Coordinator · physical modelling |
| Logan | Statistical modelling & optimization |
| Prithwijit | Technical lead & integration |
| Rudra Jadhav | Geospatial + UI |

## AI tools used

_The rules ask every team to say which AI tools were used and how. List each tool and what it was used for._

| Tool | Used for |
|---|---|

## Pre-existing code declaration

Written before kickoff and **not** part of the scored project:

- Repository tooling only: issue templates, PR template, `.github/workflows/progress.yml` and `scripts/update_progress.py` (progress tracking for our issue board).
- Planning documents (research notes, specs) were prepared privately and are not code.

All project code in this repository was written after kickoff; see the commit history.
