"""IONOSPHERE BLINDSPOT: Streamlit app.

#10 shell, #16 station map, #21 model output on the map, #23 layer toggles and legends,
#27 data-loss test (station-mask controls), #29 suggested sites, #33 benchmark panel and scorecard.

Run: streamlit run app.py   (expects the raw Madrigal files in data/raw/, see README)
"""
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import benchmark
import evaluation
import mapviz
import placement
import uncertainty
from model import GPR

ROOT = Path(__file__).resolve().parent  # paths work wherever streamlit is started from
RAW = ROOT / "data/raw"
TEC_FILE = RAW / "gps240511g.003.hdf5"
SITE_FILE = RAW / "site_20240511.002.h5"
RESULTS = ROOT / "results"
DAY0 = pd.Timestamp("2024-05-11", tz="UTC")
REACH_DEG = benchmark.REACH_DEG  # existing receivers count if they are within 10 deg of the box
RANDOM_SEEDS = range(20)  # the method spec asks for at least 20 seeds for the random baseline
VIEW = placement.VIEW_KM  # a new receiver sees every cell within 536 km (30 deg cutoff, 350 km shell)
POLICY_NAMES = {"none": "No new receivers", "random": "Random", "farthest_point": "Farthest point",
                "greedy_variance": "Greedy (uncertainty)"}
INK, MUTED, BLUE, GREY = mapviz.INK, mapviz.MUTED, mapviz.BLUE, "#b3b3b3"
# One colour per policy, fixed by identity (same as docs/figures/benchmark-11may2024.png)
POLICY_COLOURS = {"none": GREY, "random": "#257de0", "farthest_point": "#f47230", "greedy_variance": "#00b894"}
TRACKED_BENCHMARK = ROOT / "docs/benchmark"  # committed copy of the latest run, for a fresh clone
VALIDATION = ROOT / "docs/validation"  # scripts/validation_check.py: other times, a quiet day, footprints
DAY_NAMES = {"storm": "11 May (storm)", "quiet": "27 Dec (quiet)"}

st.set_page_config(page_title="Ionosphere Blindspot", layout="wide")


def policy_name(p: str) -> str:
    return POLICY_NAMES.get(p, p.replace("_", " ").capitalize())


# ---------------------------------------------------------------- data and model (cached)
@st.cache_data(show_spinner=False)
def load_sites() -> pd.DataFrame:
    with h5py.File(SITE_FILE, "r") as f:
        t = f["Data/Table Layout"][:]
    return pd.DataFrame({"site": t["gps_site"].astype(str), "lat": t["gdlatr"], "lon": t["gdlonr"]})


@st.cache_data(show_spinner="Computing the dip equator...")
def equator(region: str):
    (_, _), (lo0, lo1) = mapviz.BOXES[region]
    lons = np.arange(lo0 - 10, lo1 + 10.5, 1.0)
    return lons, mapviz.dip_equator(lons)


@st.cache_data(show_spinner=False)
def receivers_in_box(region: str) -> int:
    return int(benchmark.load_receivers(region)["in_box"].sum())


@st.cache_data(show_spinner=False)
def candidates(region: str) -> pd.DataFrame:
    return placement.candidate_cells(region)


@st.cache_data(show_spinner=False)
def geojson(region: str) -> dict:
    (la0, la1), (lo0, lo1) = mapviz.BOXES[region]
    return mapviz.cell_geojson(np.arange(la0, la1 + 1.0), np.arange(lo0, lo1 + 1.0))


@st.cache_resource(show_spinner="Fitting the Gaussian process for this time step (a few seconds)...", max_entries=24)
def snapshot(region: str, step: int) -> dict:
    """QA'd observations (box plus 5 deg margin), the raw day cube and the GPR fitted at this step."""
    lat, lon, cube, sites, obs = uncertainty.load_inputs(region, step)
    model = GPR(lat0=float(lat.mean())).fit(obs)
    return dict(lat=lat, lon=lon, cube=cube, sites=sites, obs=obs, model=model)


@st.cache_resource(show_spinner="Removing receivers and refitting...", max_entries=48)
def scenario(region: str, step: int, share: float, seed: int) -> dict:
    """The model after losing a share of the receivers inside the box (share 0 = all of them), its grid and scores.

    Same rule as benchmark.py: a nested random share of the in-box receivers is removed, and an in-box cell is
    lost when every receiver within VIEW_KM of it was removed. Cells no receiver sees are kept.
    """
    s = snapshot(region, step)
    lat, lon, obs, cube, sites = s["lat"], s["lon"], s["obs"], s["cube"], s["sites"]
    receivers = benchmark.load_receivers(region)  # within REACH_DEG of the box
    removed = benchmark.lose_receivers(receivers, share, seed) if share else np.zeros(len(receivers), bool)
    lost = np.zeros(len(obs), bool)
    if removed.any():
        inbox = mapviz.in_box(obs, mapviz.BOXES[region]).to_numpy()
        lost[inbox] = benchmark.lost_cells(obs[inbox], receivers, removed)
        gone = set(zip(receivers.loc[removed, "lat"].round(4), receivers.loc[removed, "lon"].round(4)))
        sites = sites[[(a, b) not in gone for a, b in zip(sites["lat"].round(4), sites["lon"].round(4))]]
    model = s["model"].refit_fixed(obs[~lost]) if lost.any() else s["model"]
    hidden = np.zeros((lat.size, lon.size), bool)
    scores = None
    if lost.any():
        t = obs[lost]
        hidden[np.rint(t["lat"] - lat[0]).astype(int), np.rint(t["lon"] - lon[0]).astype(int)] = True
        cube = cube.copy()
        cube[hidden, step] = np.nan  # lost cells count as unmeasured now
        mean, std = model.predict(t["lat"].to_numpy(), t["lon"].to_numpy())
        scores = evaluation.score(t["value"].to_numpy(), mean, std)
    ds = uncertainty.build_snapshot(model, lat, lon, cube, sites, step=step)
    return dict(model=model, ds=ds, post=placement.GridPosterior(model, lat, lon), hidden=hidden, scores=scores,
                removed=receivers[removed].reset_index(drop=True), remaining=receivers[~removed].reset_index(drop=True),
                in_box_removed=int((removed & receivers["in_box"].to_numpy()).sum()))


def suggest(policy: str, region: str, k: int, seed: int, post, existing: pd.DataFrame) -> pd.DataFrame:
    """Ranked picks. Model-based policies get the GridPosterior (box grid, covariance, footprints)."""
    picks = placement.select_sites(policy, candidates(region), existing[["lat", "lon"]], k, seed, model=post)
    if not len(picks):
        return picks
    picks["place"] = np.where(picks["island"] != "", picks["island"], picks["country"])
    d = placement.haversine_km(picks["lat"].to_numpy()[:, None], picks["lon"].to_numpy()[:, None],
                               existing["lat"].to_numpy()[None, :], existing["lon"].to_numpy()[None, :])
    picks["km_to_receiver"] = d.min(axis=1)
    return picks


@st.cache_data(show_spinner="Scoring every placement policy...", max_entries=48)
def policy_scores(region: str, step: int, share: float, seed: int, k: int) -> pd.DataFrame:
    """Mean reducible std in the box after adding k receivers, per policy (random: over 20 seeds)."""
    sc = scenario(region, step, share, seed)
    post, existing = sc["post"], sc["remaining"]
    rows = []
    for name in placement.POLICIES:
        vals = []
        for sd in (RANDOM_SEEDS if name == "random" else [seed]):
            picks = placement.select_sites(name, candidates(region), existing[["lat", "lon"]], k, sd, model=post)
            red = post.after_receivers(picks["lat"], picks["lon"])
            vals.append(float(red.mean()))
        rows.append(dict(policy=name, mean=np.mean(vals), sd=np.std(vals) if len(vals) > 1 else np.nan, runs=len(vals)))
    return pd.DataFrame(rows)


def benchmark_run() -> Path | None:
    """Newest local run in results/, else the committed copy in docs/benchmark/."""
    runs = sorted(p.parent for p in RESULTS.glob("*/metrics.csv")) if RESULTS.exists() else []
    if runs:
        return runs[-1]
    return TRACKED_BENCHMARK if (TRACKED_BENCHMARK / "metrics.csv").exists() else None


def run_label(run: Path) -> str:
    rid = run / "RUN_ID"
    return rid.read_text().strip() if rid.exists() else run.name


# ---------------------------------------------------------------- page
st.title("Ionosphere Blindspot")
st.caption('Blind Spot Hackathon 2026 · Kickoff phrase: **"After the headlines."**')
st.warning("Research prototype only. Not for navigation, aviation, or safety use.")
st.markdown(
    "The **10–11 May 2024 superstorm** made headlines when GPS guidance failed on farms, then the news moved on. "
    "The low-latitude ionosphere, where GNSS is disrupted most, is still the least-observed on Earth. "
    "This tool shows where the receiver network leaves blind spots and where new receivers would close them.")
st.info("Observations are real Madrigal data. Receiver-loss tests and proposed receiver outcomes are modelled "
        "scenarios, not measurements from deployed receivers.")

missing = [p.name for p in (TEC_FILE, SITE_FILE) if not p.exists()]
if missing:
    st.error(f"Missing data files in `data/raw/`: {', '.join(missing)}. See the README section *Data and provenance*.")
    st.stop()
st.markdown(f"**The gap:** on 11 May 2024 the Madrigal receiver list has **{receivers_in_box('India')} receivers "
            f"inside the India box** and {receivers_in_box('Brazil')} inside the Brazil box. Brazil is the test bench, "
            "where receivers can be removed and the map checked against the data they took with them. India is where "
            "the suggested sites matter.")

with st.sidebar:
    st.header("View")
    region = st.radio("Region", list(mapviz.BOXES), index=list(mapviz.BOXES).index("India"),
                      format_func=lambda r: f"{r} ({mapviz.ROLE[r]})",
                      help="India is the application. Brazil, with a dense network, is the test bench where "
                           "receivers can be removed and the lost data checked.")
    default_t = {"Brazil": 0, "India": 15 * 12 + 6}[region]  # about 21 local time in each box
    labels = [f"{i // 12:02d}:{5 * (i % 12):02d}" for i in range(288)]
    step = labels.index(st.select_slider(
        "Time on 11 May 2024 (UTC)", options=labels, value=labels[default_t], key=f"time_{region}",
        help="5-minute steps. Default is about 21 local time in the box. Each new time refits the model."))
    when = DAY0 + pd.Timedelta(minutes=5 * step)
    st.markdown(f"**{when:%H:%M} UTC** (≈ {(when + pd.Timedelta(hours=np.mean(mapviz.BOXES[region][1]) / 15)):%H:%M} local)")
    layer = st.radio("Map layer", list(mapviz.LAYERS), help="\n\n".join(
        f"**{n}:** {v['about']}" for n, v in mapviz.LAYERS.items()))
    show_rx = st.checkbox("Show receivers", value=True)

    st.divider()
    st.header("New receivers")
    options = [p for p in placement.POLICIES if p != "none"]
    policy = st.selectbox("Placement policy", options, index=options.index("farthest_point"), format_func=policy_name,
                          help="Candidates are 1° cells on land or an inhabited island, never open ocean.")
    k = st.slider("Budget: new receivers (k)", 1, 10, 5)
    show_after = st.checkbox("Map uncertainty after adding them", value=False,
                             help="Applies to the Uncertainty layer. Same colour scale as before, so the drop is visible.")

    st.divider()
    st.header("Data-loss test")
    share = st.select_slider("Receivers lost inside the box", options=[0, 25, 50, 75], value=0,
                             format_func=lambda v: f"{v}%",
                             help=f"Removes this share of the receivers inside the box (random; 50% includes the 25%). "
                                  f"A cell's data is lost when every receiver within {VIEW:.0f} km of it is removed. "
                                  "The model is refit without those cells and scored on them, and new receivers are "
                                  "placed around the receivers that remain. Same rule as the benchmark.") / 100
    seed = st.number_input("Seed", min_value=0, max_value=99, value=0,
                           help="Used by the random policy and to choose which receivers are lost.")
    st.divider()
    st.caption("Input observations: Madrigal GNSS TEC for 11 May 2024. Counterfactual scenarios are simulated.")

try:
    sites = load_sites()
    snap = snapshot(region, step)
    sc = scenario(region, step, share, int(seed))
except Exception as e:  # show a readable error instead of a traceback
    st.error(f"Could not build the map for {region} at {when:%H:%M} UTC: {e}")
    st.stop()

ds, post, model = sc["ds"], sc["post"], sc["model"]
lat, lon = snap["lat"], snap["lon"]
existing = sc["remaining"]
picks = suggest(policy, region, k, int(seed), post, existing)
idx = post.cell_index(picks["lat"], picks["lon"]) if len(picks) else ()
before, after = post.reducible_std(), post.after_receivers(picks["lat"], picks["lon"])
shown = sites[~sites["site"].isin(sc["removed"]["station_id"])]  # receivers still working
inside = mapviz.in_box(shown, mapviz.BOXES[region])

tab_map, tab_bench, tab_data = st.tabs(["Map", "Benchmark", "Data & limits"])

with tab_map:
    c1, c2 = st.columns(2)
    c3, c4 = st.columns(2)
    c1.metric("Receivers in box", f"{int(inside.sum())}",
              delta=f"-{sc['in_box_removed']} removed" if sc["in_box_removed"] else None, delta_color="off")
    cov = ds["coverage"].values
    c2.metric("Cells with data now", f"{100 * cov.mean():.0f}%",
              help=f"{int(cov.sum())} of {cov.size} cells (1° × 1°) have a measurement at {when:%H:%M} UTC"
                   + (", after removing receivers for the data-loss test." if share else "."))
    c3.metric("Mean uncertainty now", f"{before.mean():.1f} TECU",
              help=f"Mean reducible std over the box. The noise floor ({model.noise_sd:.1f} TECU) is left out: "
                   "receivers cannot reduce it.")
    c4.metric(f"With {k} new receivers", f"{after.mean():.1f} TECU",
              delta=f"{100 * (after.mean() / before.mean() - 1):.1f}%", delta_color="inverse",
              help=f"{policy_name(policy)} placement. Each new receiver measures every 1° cell within {VIEW:.0f} km "
                   "(30° elevation cutoff at the 350 km shell); the Gaussian process gives the new uncertainty "
                   "without refitting.")

    values = {"Estimate": ds["mean"].values, "Uncertainty": after if show_after else before,
              "Coverage": cov.astype(float), "Blind-spot score": ds["blindspot"].values}[layer]
    zmax = {"Estimate": float(np.nanpercentile(snap["cube"], 99.5)), "Uncertainty": float(before.max())}.get(layer)
    lons, lats = equator(region)
    fig = mapviz.layer_map(shown, region, lat, lon, values, layer, geojson=geojson(region),
                           equator_lon=lons, equator_lat=lats, zmax=zmax, suggested=picks,
                           hidden=sc["hidden"] if share else None, show_receivers=show_rx, view_km=VIEW,
                           removed=sc["removed"] if share else None)
    st.plotly_chart(fig, width="stretch", config={"scrollZoom": False, "displaylogo": False})
    note = mapviz.LAYERS[layer]["about"]
    if layer == "Uncertainty":
        note += (f" Showing it **after** adding the {k} suggested receivers." if show_after else
                 " Tick *Map uncertainty after adding them* in the sidebar to see the drop.")
    st.caption(f"{note} Stars: suggested new receivers in pick order; dotted circles: what each one sees "
               f"({VIEW:.0f} km). Dark dots: receivers" + ("; crosses: receivers removed in the data-loss test; "
                                                            "open squares: cells whose data was lost with them. "
                                                            if share else ". ") +
               "Dashed orange: magnetic (dip) equator, where the equatorial ionization anomaly is centred.")

    if share and not sc["scores"]:
        st.info(f"Data-loss test: {sc['in_box_removed']} receivers removed, but every measured cell still has a "
                f"working receiver within {VIEW:.0f} km, so no data was lost. Try a larger share or another seed.")
    if sc["scores"]:
        s = sc["scores"]
        st.subheader("Data-loss test: how good is the map where data was lost?")
        d1, d2 = st.columns(2)
        d3, d4 = st.columns(2)
        d1.metric("Lost cells scored", f"{s['n']}",
                  help=f"Cells whose every receiver within {VIEW:.0f} km was removed. Their real values are known, "
                       "so the map can be checked there.")
        d2.metric("Error (MAE / RMSE)", f"{s['mae']:.1f} / {s['rmse']:.1f} TECU")
        d3.metric("Truth within 1σ", f"{100 * s['cov_1sigma']:.0f}%", help="Honest uncertainty gives about 68%.")
        d4.metric("Truth within 2σ", f"{100 * s['cov_2sigma']:.0f}%", help="Honest uncertainty gives about 95%.")
        st.caption("Below 68% / 95% means the map is over-confident where data was lost; above means too cautious.")

    if len(picks):
        st.subheader(f"Suggested sites: {policy_name(policy)}, k = {k}")
        flat_b, flat_a = before.ravel()[idx], after.ravel()[idx]
        st.dataframe(pd.DataFrame({
            "Pick": picks["rank"], "Where": picks["place"], "Lat": picks["lat"].astype(int),
            "Lon": picks["lon"].astype(int), "Nearest receiver (km)": picks["km_to_receiver"].round(0).astype(int),
            "Uncertainty at site now (TECU)": flat_b.round(1), f"After all {k} (TECU)": flat_a.round(1)}),
            hide_index=True, width="stretch")

with tab_bench:
    st.subheader(f"Which placement reduces uncertainty most? (k = {k})")
    scores = policy_scores(region, step, share, int(seed), k)
    scores["name"] = scores["policy"].map(policy_name)
    now = float(scores.loc[scores["policy"] == "none", "mean"].iloc[0])
    rand = scores.loc[scores["policy"] == "random", "mean"]
    bar = go.Figure(go.Bar(
        x=scores["name"], y=scores["mean"], width=0.5,
        marker=dict(color=[POLICY_COLOURS.get(p, BLUE) for p in scores["policy"]], line=dict(width=0)),
        error_y=dict(type="data", array=scores["sd"].fillna(0), visible=True, color=MUTED, thickness=1.5, width=6),
        text=[f"{v:.2f}" for v in scores["mean"]], textposition="outside",
        hovertemplate="%{x}: %{y:.2f} TECU<extra></extra>"))
    bar.update_layout(height=380, barcornerradius=4, margin=dict(l=0, r=0, t=10, b=0),
                      yaxis=dict(title="Mean reducible std in the box (TECU)", rangemode="tozero",
                                 zeroline=True, zerolinecolor=MUTED),
                      showlegend=False)
    st.plotly_chart(bar, width="stretch", config={"displaylogo": False})
    st.caption(f"Lower is better. Random is the mean over {len(RANDOM_SEEDS)} seeds (error bar: ±1 standard deviation "
               f"across seeds). Every policy picks from the same land and island cells. Each new receiver measures every "
               f"cell within {VIEW:.0f} km. Computed from the Gaussian "
               f"process at {when:%H:%M} UTC" + (f", with {int(100 * share)}% of the receivers inside the box removed."
                                                  if share else "."))

    card = pd.DataFrame({
        "Policy": scores["name"], "Mean uncertainty (TECU)": scores["mean"].round(2),
        "Change vs now": [f"{100 * (v / now - 1):+.1f}%" for v in scores["mean"]],
        "Change vs random": [f"{100 * (v / rand.iloc[0] - 1):+.1f}%" if len(rand) else "" for v in scores["mean"]],
        "Runs": scores["runs"]})
    st.markdown("**Before / after scorecard**")
    st.dataframe(card, hide_index=True, width="stretch")

    st.subheader("Measured error after losing receivers")
    run = benchmark_run()
    if run is None:
        st.info("No benchmark run yet. Run `python benchmark.py` (about 7 minutes) and reload.")
    else:
        bm = pd.read_csv(run / "metrics.csv")
        kb = min(bm["k"].unique(), key=lambda v: abs(v - k))
        bm = bm[bm["case"].str.startswith(region) & (bm["k"] == kb)]
        st.caption(f"Run `{run_label(run)}` (`python benchmark.py`). A share of the receivers inside the box is "
                   f"removed, then {kb} new receivers are placed by each policy and reveal the held-out data within "
                   f"{VIEW:.0f} km. Error is measured on final-test 4° blocks that are never revealed; 20 seeds. "
                   + ("" if kb == k else f"Showing k = {kb}, the nearest budget in the run."))
        cols = st.columns(bm["case"].nunique())
        for col, (case, d) in zip(cols, bm.groupby("case", sort=False)):
            f = go.Figure()
            for p in [p for p in placement.POLICIES if p in set(d["policy"])]:
                e = d[d["policy"] == p].sort_values("removal")
                f.add_trace(go.Scatter(
                    x=100 * e["removal"], y=e["mae_mean"], mode="lines+markers", name=policy_name(p),
                    line=dict(color=POLICY_COLOURS.get(p, BLUE), width=2, dash="dash" if p == "none" else "solid"),
                    marker=dict(size=8), customdata=e[["mae_vs_none", "beats_none_share"]].to_numpy(),
                    hovertemplate=(f"{policy_name(p)}<br>%{{x:.0f}}% removed: MAE %{{y:.2f}} TECU"
                                   + ("" if p == "none" else "<br>vs no new receivers: %{customdata[0]:+.2f} TECU"
                                      "<br>better in %{customdata[1]:.0%} of seeds") + "<extra></extra>")))
            f.update_layout(title=dict(text=case, font=dict(size=14)), height=340, margin=dict(l=0, r=0, t=40, b=0),
                            xaxis=dict(title="Receivers removed (%)", tickvals=[0, 25, 50, 75]),
                            yaxis=dict(title="MAE on held-out cells (TECU)"), legend=dict(orientation="h", y=-0.3))
            col.plotly_chart(f, width="stretch", config={"displaylogo": False})
        table = bm.assign(
            Case=bm["case"], Removed=(100 * bm["removal"]).round().astype(int).astype(str) + "%",
            Policy=bm["policy"].map(policy_name), MAE=bm["mae_mean"].round(2),
            **{"vs no new receivers": bm["mae_vs_none"].map(lambda v: f"{v:+.2f}").where(bm["policy"] != "none", ""),
               "Better than none in": bm["beats_none_share"].map(lambda v: f"{v:.0%}").where(bm["policy"] != "none", ""),
               "Within 1σ": bm["cov_1sigma_mean"].map(lambda v: f"{v:.0%}"),
               "Within 2σ": bm["cov_2sigma_mean"].map(lambda v: f"{v:.0%}")})
        st.dataframe(table[["Case", "Removed", "Policy", "MAE", "vs no new receivers", "Better than none in",
                            "Within 1σ", "Within 2σ"]], hide_index=True, width="stretch")

    sweep_file = VALIDATION / "sweep_runs.csv"
    if sweep_file.exists():
        st.subheader("Does it hold at other times, and on a quiet day?")
        sw = pd.read_csv(sweep_file)
        sw = sw[sw["region"] == region]
        keys = ["day", "step", "seed"]
        sw = sw[sw["policy"] != "none"].join(sw[sw["policy"] == "none"].set_index(keys)["mae"].rename("mae_none"), on=keys)
        sw["change"] = sw["mae"] - sw["mae_none"]
        g = sw.groupby(["day", "step", "policy"])["change"].agg(["mean", "count"]).reset_index()
        g["when"] = g["day"].map(DAY_NAMES) + " " + g["step"].map(lambda v: f"{v // 12:02d}:00")
        order = [f"{DAY_NAMES[d]} {h:02d}:00" for d in DAY_NAMES for h in sorted(g["step"].unique() // 12)]
        f = go.Figure()
        for p in [p for p in placement.POLICIES if p != "none"]:
            e = g[g["policy"] == p]
            f.add_trace(go.Scatter(
                x=e["when"], y=e["mean"], mode="markers", name=policy_name(p),
                marker=dict(size=10, color=POLICY_COLOURS.get(p, BLUE), line=dict(width=2, color="white")),
                customdata=e["count"],
                hovertemplate=f"{policy_name(p)}<br>%{{x}} UTC: %{{y:+.2f}} TECU vs no new receivers"
                              "<br>mean of %{customdata} seeds<extra></extra>"))
        f.add_hline(y=0, line=dict(color=MUTED, width=1))
        f.update_layout(height=360, margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation="h", y=-0.45),
                        xaxis=dict(categoryorder="array", categoryarray=order, tickangle=-45),
                        yaxis=dict(title="Change in MAE vs none (TECU)", zeroline=False))
        st.plotly_chart(f, width="stretch", config={"displaylogo": False})
        wins = g.assign(b=g["mean"] < 0).groupby("policy")["b"].agg(["sum", "size"])
        st.caption(
            f"{region}, 75% of the receivers inside the box removed, 5 new receivers, mean over 20 seeds, every 3 hours "
            "of the storm day (Kp 9) and of a quiet day (27 Dec 2024, Kp at most 1.3). Below zero: the new receivers "
            "lowered the error on held-out cells. Beats placing nothing on average: "
            + ", ".join(f"{policy_name(p)} at {int(wins.loc[p, 'sum'])} of {int(wins.loc[p, 'size'])} times"
                        for p in placement.POLICIES if p in wins.index)
            + ". From `scripts/validation_check.py`; tests and the footprint check are in `docs/validation/summary.md`.")

with tab_data:
    st.markdown(
        "- **TEC:** Madrigal GNSS TEC, binned 1° × 1° × 5 min (`gps240511g.003.hdf5`), 11 May 2024. "
        "Quality rule: drop cells with dtec > 5 TECU and 3 × 3 spikes > 25 TECU from the neighbour median.\n"
        "- **Receivers:** Madrigal site list (`site_20240511.002.h5`).\n"
        "- **Model:** Gaussian process, Matérn 3/2 + white noise, fitted per time step on the box plus a 5° margin.\n"
        "- **Candidate sites:** land (Natural Earth 1:110m) and listed inhabited islands, never open ocean.\n"
        "- **Dip equator:** IGRF via `ppigrf`, 350 km, 11 May 2024.\n"
        "- Data citation: Anthea Coster, MIT/Haystack Observatory. (2024) Data from the CEDAR Madrigal database.")
    st.markdown("**What this does not show**")
    st.markdown(
        "- The uncertainty scorecard is the model's own estimate, not a measured error. Near the magnetic equator "
        "by day the model is over-confident (about 63% of held-out truth inside 1σ instead of 68%).\n"
        f"- A new receiver is assumed to measure every 1° cell within {VIEW:.0f} km (30° elevation cutoff at 350 km) "
        "in each 5-minute step. A real receiver sees one pierce point per satellite, so this is optimistic. "
        "If it reveals only 10% of those cells, new receivers still lower the error on average in every benchmark "
        "case, but farthest point and greedy win back 23–50% of the lost error instead of 85–135% "
        "(`docs/validation/summary.md`).\n"
        f"- The TEC file is a grid, not one record per receiver, so the data-loss test treats a cell as lost when "
        f"every receiver within {VIEW:.0f} km of it is removed, as the benchmark does.\n"
        "- The app shows 11 May 2024 only. The validation check repeats the benchmark every 3 hours of that day and of "
        "a quiet day (27 Dec 2024): new receivers lower the error on average at 30 (farthest point) and 31 (greedy) of "
        "32 times. Greedy's edge over farthest point is consistent but small (median 0.02 TECU).\n"
        "- At the anomaly crests over India the 2σ band holds 87–91% of held-out truth instead of 95%: the errors there "
        "are heavier-tailed than the model assumes.\n\n"
        "Full provenance, checksums, method and limitations are in the repository README.")
