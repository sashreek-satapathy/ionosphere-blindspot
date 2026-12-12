# IONOSPHERE BLINDSPOT

> Blind Spot Hackathon 2026 · Kickoff phrase: **"(paste phrase here)"**
> Research prototype — not for navigation, aviation or safety use.

**Problem (one sentence):** _(frozen in hour 0)_

**How it connects to the kickoff phrase:** _(one paragraph)_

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
| ⬜ [#6 EPIC · Validation & claims](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues/6) | 0/0 |
| ⬜ [#7 EPIC · Demo & submission](https://github.com/sashreek-satapathy/ionosphere-blindspot/issues/7) | 0/0 |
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
| Madrigal GNSS TEC, binned 1° × 1° × 5 min (`gps241227g.002.hdf5`) | CEDAR Madrigal, MIT Haystack | VTEC (TECU) | Brazil, lat −35° to +12°, lon −75° to −30° | 27 Dec 2024, 17:00 and 23:55 UTC | Real |
| Madrigal receiver site list (`site_20241227.001.h5`) | CEDAR Madrigal, MIT Haystack | Receiver locations | Same box | 27 Dec 2024 | Real |
| Madrigal ROTI (`roti_362_2024.h5`) | CEDAR Madrigal, MIT Haystack | ROTI (TECU/s, shown as TECU/min) | Same box | 27 Dec 2024 | Real |

Data citation: Anthea Coster, MIT/Haystack Observatory. (2024) Data from the CEDAR Madrigal database. Available from https://w3id.org/cedar?experiment_list=experiments4/2024/gps/27dec24&file_list=gps241227g.002.hdf5

The raw files (`gps241227g.002.hdf5`, `site_20241227.001.h5`, `roti_362_2024.h5`) were downloaded from Madrigal on 12 Dec 2026, before kickoff. They are public data, not code, and are not stored in this repository. Put them in `data/raw/` and check them with `shasum -a 256 data/raw/*`:

| File | SHA-256 |
|---|---|
| `gps241227g.002.hdf5` | `7c2861bbd29517f1c0362b531fd57ff5588fa932043af5450d2a5cec76059b0b` |
| `site_20241227.001.h5` | `7d400e981a474f16be54283804e35b241097fd9dfd4442b14517da7b5e778b27` |
| `roti_362_2024.h5` | `8e209f5ab343faa7be42cabd58c35f44294309bedb660fcbab361f3b6ba5d03a` |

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
