"""Compare two benchmark runs, for example the committed run and a rerun on another machine (#40).

    python scripts/compare_runs.py docs/benchmark results/<run_id>

Matches runs by case, removal, k, policy and seed, and reports how far apart the scores are, whether
the same sites were picked, and whether the README results table would change. Exit code 1 if any
number in that table changes at the precision it is shown with.
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import benchmark_figure  # noqa: E402
import placement  # noqa: E402

KEYS = ["case", "removal", "k", "policy", "seed"]
SCORES = ["mae", "rmse", "cov_1sigma", "cov_2sigma"]
COUNTS = ["n_train", "n_lost", "n_revealed", "n_test", "receivers_removed"]


def readme_table(run: Path) -> list[str]:
    m = pd.read_csv(run / "metrics.csv")
    runs = pd.read_csv(run / "runs.csv")
    cases = list(dict.fromkeys(m["case"]))
    policies = [p for p in placement.POLICIES if p in set(m["policy"])]
    table = benchmark_figure.results_table(m, cases, policies, runs["seed"].nunique(), run.name)
    return table.splitlines()[1:]  # the first line names the run


def compare(a: Path, b: Path) -> tuple[list[str], bool]:
    ra, rb = pd.read_csv(a / "runs.csv"), pd.read_csv(b / "runs.csv")
    j = ra.merge(rb, on=KEYS, suffixes=("_a", "_b"), how="outer", indicator=True)
    both = j[j["_merge"] == "both"]
    out = [f"Runs: {len(ra)} in A, {len(rb)} in B, {len(both)} matched, "
           f"{int((j['_merge'] != 'both').sum())} in only one of them.", "",
           "| Score | Largest difference | Runs differing by more than 1e-6 |", "|---|---|---|"]
    for s in SCORES:
        d = (both[f"{s}_a"] - both[f"{s}_b"]).abs()
        out.append(f"| {s} | {d.max():.2e} | {int((d > 1e-6).sum())} of {len(both)} |")
    same = all((both[f"{c}_a"] == both[f"{c}_b"]).all() for c in COUNTS)
    out += ["", f"Cell counts (training, lost, revealed, test, receivers removed) identical in every run: "
                f"{'yes' if same else 'no'}."]
    if (a / "selected_sites.csv").exists() and (b / "selected_sites.csv").exists():
        sa, sb = pd.read_csv(a / "selected_sites.csv"), pd.read_csv(b / "selected_sites.csv")
        key = KEYS + ["rank"]
        s = sa.merge(sb, on=key, suffixes=("_a", "_b"))
        hit = ((s["lat_a"] == s["lat_b"]) & (s["lon_a"] == s["lon_b"])).mean()
        out.append(f"Selected sites identical: {100 * hit:.1f}% of {len(s)} picks.")
    ta, tb = readme_table(a), readme_table(b)
    changed = [(x, y) for x, y in zip(ta, tb) if x != y] + [(x, "") for x in ta[len(tb):]] + \
              [("", y) for y in tb[len(ta):]]
    out += ["", f"README results table (75% removed, k = 5): "
                f"{'identical' if not changed else f'{len(changed)} rows differ'}."]
    for x, y in changed:
        out += [f"  A: {x}", f"  B: {y}"]
    return out, bool(changed)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("a", type=Path, help="run folder with runs.csv and metrics.csv (e.g. docs/benchmark)")
    ap.add_argument("b", type=Path, help="the other run folder")
    args = ap.parse_args(argv)
    lines, changed = compare(args.a, args.b)
    print(f"A: {args.a}\nB: {args.b}\n")
    print("\n".join(lines))
    return 1 if changed else 0


if __name__ == "__main__":
    sys.exit(main())
