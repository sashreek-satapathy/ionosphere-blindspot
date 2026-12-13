"""Benchmark figure and tracked copy of the latest benchmark run (#32).

Reads results/<run_id>/ (the newest run unless a folder is given), copies config.json, metrics.csv
and runs.csv to docs/benchmark/ so the README numbers can be checked, and draws
docs/figures/benchmark-11may2024.png.

Run: python scripts/benchmark_figure.py [results/<run_id>]
"""
import shutil
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import placement  # noqa: E402

INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
# One colour per policy, fixed by identity (reference palette slots 1-3); "none" is the grey reference.
COLOURS = {"none": "#8c8c8c", "random": "#257de0", "farthest_point": "#f47230", "greedy_variance": "#00b894"}
NAMES = {"none": "No new receivers", "random": "Random (20 seeds)", "farthest_point": "Farthest point",
         "greedy_variance": "Greedy (uncertainty)"}
K = 5


def latest_run() -> Path:
    runs = sorted(p.parent for p in (ROOT / "results").glob("*/metrics.csv"))
    if not runs:
        sys.exit("no benchmark run in results/: run python benchmark.py first")
    return runs[-1]


def recovery(m: pd.DataFrame, case: str, k: int, policy: str, removal: float = 0.75) -> float:
    """Share of the MAE lost to receiver removal that the policy wins back."""
    s = m[(m["case"] == case) & (m["k"] == k)].set_index(["removal", "policy"])["mae_mean"]
    lost = s[(removal, "none")] - s[(0.0, "none")]
    return (s[(removal, "none")] - s[(removal, policy)]) / lost if lost > 0 else np.nan


def main(run: Path):
    m = pd.read_csv(run / "metrics.csv")
    runs = pd.read_csv(run / "runs.csv")
    out = ROOT / "docs/benchmark"
    out.mkdir(parents=True, exist_ok=True)
    for f in ("config.json", "metrics.csv", "runs.csv"):
        shutil.copy(run / f, out / f)
    (out / "RUN_ID").write_text(run.name + "\n")

    cases = list(dict.fromkeys(m["case"]))
    policies = [p for p in placement.POLICIES if p in set(m["policy"])]
    n_seeds = runs["seed"].nunique()
    fig, axes = plt.subplots(2, len(cases), figsize=(5.2 * len(cases), 7.6), constrained_layout=True)
    for j, case in enumerate(cases):
        d = m[(m["case"] == case) & (m["k"] == K)]
        top, bottom = axes[0, j], axes[1, j]
        for p in policies:
            e = d[d["policy"] == p].sort_values("removal")
            x = 100 * e["removal"]
            top.plot(x, e["mae_mean"], color=COLOURS.get(p, INK), lw=2, marker="o", ms=6,
                     ls="--" if p == "none" else "-", label=NAMES.get(p, p), zorder=3)
            if p != "none":
                ci = 1.96 * e["mae_vs_none_sd"] / np.sqrt(n_seeds)
                bottom.errorbar(x + (2 if p == "farthest_point" else -2 if p == "random" else 0), e["mae_vs_none"],
                                yerr=ci, color=COLOURS.get(p, INK), lw=2, marker="o", ms=6, capsize=3,
                                label=NAMES.get(p, p), zorder=3)
        bottom.axhline(0, color=MUTED, lw=1, zorder=1)
        top.set_title(case, fontsize=11, color=INK)
        top.set_ylabel("Error on held-out cells, MAE (TECU)\naxis zoomed: differences are 0.1–0.2 TECU" if j == 0 else "", color=INK)
        bottom.set_ylabel(f"Change vs no new receivers (TECU)\nbelow 0 = better; bars: 95% CI over {n_seeds} seeds"
                          if j == 0 else "", color=INK)
        for ax in (top, bottom):
            ax.set_xticks([0, 25, 50, 75])
            ax.set_xticklabels(["0%", "25%", "50%", "75%"])
            ax.set_xlabel("Receivers inside the box removed", color=INK)
            ax.grid(axis="y", color=GRID, lw=0.8)
            ax.tick_params(colors=MUTED)
            for side in ("top", "right"):
                ax.spines[side].set_visible(False)
            for side in ("left", "bottom"):
                ax.spines[side].set_color("#bbbbbb")
        rec = ", ".join(f"{NAMES.get(p, p).split(' (')[0].lower()} {100 * recovery(m, case, K, p):.0f}%"
                        for p in policies if p != "none")
        bottom.set_title(f"At 75% removed, won back: {rec}", fontsize=9, color=MUTED)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=len(labels), frameon=False, bbox_to_anchor=(0.5, -0.04),
               labelcolor=INK)
    fig.suptitle(f"Placing {K} new receivers after losing old ones, 11 May 2024 storm (Madrigal GNSS TEC, real data). "
                 "Each new receiver sees 536 km; scores are on final-test 4° blocks it never reveals.",
                 fontsize=11, color=INK)
    dest = ROOT / "docs/figures/benchmark-11may2024.png"
    fig.savefig(dest, dpi=130, bbox_inches="tight")
    print(f"run {run.name}: wrote {dest.relative_to(ROOT)} and docs/benchmark/")
    for case in cases:
        for k in sorted(m["k"].unique()):
            print(f"  {case}, k={k}: " + ", ".join(
                f"{p} wins back {100 * recovery(m, case, k, p):.0f}%" for p in policies if p != "none"))


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else latest_run())
