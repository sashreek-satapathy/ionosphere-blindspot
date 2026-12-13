"""Candidate cells for new receivers: land plus islands (issue #30). Run once; output is committed.

Rule (decided 13 Dec 2026): a 1 deg x 1 deg cell can host a new receiver if any part of it is
land, or if it contains one of the inhabited islands listed below. Open ocean cannot.

Land comes from Natural Earth 1:110m Admin 0 countries (public domain, naturalearthdata.com),
read from the copy bundled with the pyogrio package. Islands too small for 1:110m are listed by
hand. Cell labels are treated as centres (lat - 0.5 .. lat + 0.5), as everywhere in this project.

Needs geopandas + pyogrio (not in requirements.txt; only this generator uses them):
    pip install geopandas==1.2.1 pyogrio==0.13.0 && python scripts/make_candidate_cells.py
Writes data/candidate_cells.csv: region, lat, lon, land_fraction, country, island, candidate.
"""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mapviz import BOXES  # noqa: E402

OUT = ROOT / "data/candidate_cells.csv"
SUB = np.arange(-0.45, 0.5, 0.1)  # 10 x 10 sample points inside each cell

# Inhabited or instrumentable islands inside the boxes, approximate centre (lat, lon)
ISLANDS = {
    "Brazil": {
        "Fernando de Noronha (BR)": (-3.85, -32.42),
        "Atol das Rocas (BR)": (-3.86, -33.80),
        "Isla Margarita (VE)": (10.96, -63.85),
        "Trinidad (TT)": (10.45, -61.25),
        "Tobago (TT)": (11.25, -60.67),
        "Grenada (GD)": (12.05, -61.75),
        "Bonaire (BQ)": (12.15, -68.27),
        "Curaçao (CW)": (12.17, -68.98),
        # Trindade (-20.51, -29.32) and St Peter and St Paul (0.92, -29.35) lie just east of the box
    },
    "India": {
        "Agatti, Lakshadweep (IN)": (10.86, 72.19),
        "Kavaratti, Lakshadweep (IN)": (10.57, 72.64),
        "Androth, Lakshadweep (IN)": (10.81, 73.68),
        "Minicoy, Lakshadweep (IN)": (8.28, 73.05),
        "Malé (MV)": (4.18, 73.51),
        "Hanimaadhoo (MV)": (6.75, 73.17),
        "Diglipur, North Andaman (IN)": (13.27, 92.97),
        "Port Blair, South Andaman (IN)": (11.62, 92.73),
        "Car Nicobar (IN)": (9.17, 92.82),
        "Campbell Bay, Great Nicobar (IN)": (7.01, 93.93),
        "Coco Islands (MM)": (14.13, 93.37),
    },
}


def cell_of(x):
    return int(np.floor(x + 0.5))


def main():
    import geopandas as gpd
    import pyogrio
    from shapely import contains_xy

    shp = os.path.join(os.path.dirname(pyogrio.__file__), "tests/fixtures/naturalearth_lowres/naturalearth_lowres.shp")
    world = gpd.read_file(shp)
    rows = []
    for region, ((la0, la1), (lo0, lo1)) in BOXES.items():
        islands = {(cell_of(a), cell_of(b)): name for name, (a, b) in ISLANDS[region].items()}
        for lat in range(la0, la1 + 1):
            for lon in range(lo0, lo1 + 1):
                py, px = np.meshgrid(lat + SUB, lon + SUB, indexing="ij")
                px, py = px.ravel(), py.ravel()
                hits = np.zeros(px.size, int) - 1
                for k, geom in enumerate(world.geometry):
                    hits[(hits < 0) & contains_xy(geom, px, py)] = k
                land = hits >= 0
                country = world.name.iloc[np.bincount(hits[land]).argmax()] if land.any() else ""
                island = islands.get((lat, lon), "")
                rows.append(dict(region=region, lat=lat, lon=lon, land_fraction=round(float(land.mean()), 2),
                                 country=country, island=island, candidate=bool(land.any() or island)))
    df = pd.DataFrame(rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    for region, g in df.groupby("region"):
        print(f"{region}: {len(g)} cells, {int((g.land_fraction > 0).sum())} with land, "
              f"{int(((g.land_fraction == 0) & (g.island != '')).sum())} island-only, {int(g.candidate.sum())} candidates")
    print(f"saved {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
