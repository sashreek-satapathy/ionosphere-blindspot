"""scripts/compare_runs.py: a run compared with itself is identical; a changed score is caught."""
import shutil
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import compare_runs  # noqa: E402

RUN = ROOT / "docs/benchmark"
pytestmark = pytest.mark.skipif(not (RUN / "runs.csv").exists(), reason="no committed benchmark run")


def test_a_run_matches_itself():
    lines, changed = compare_runs.compare(RUN, RUN)
    assert not changed
    assert any("identical" in line for line in lines)


def test_a_changed_readme_number_is_caught(tmp_path):
    for f in ("runs.csv", "metrics.csv"):
        shutil.copy(RUN / f, tmp_path / f)
    m = pd.read_csv(tmp_path / "metrics.csv")
    hit = (m["removal"] == 0.75) & (m["k"] == 5) & (m["policy"] == "greedy_variance")
    m.loc[hit, "mae_mean"] += 0.05
    m.to_csv(tmp_path / "metrics.csv", index=False)
    _, changed = compare_runs.compare(RUN, tmp_path)
    assert changed
