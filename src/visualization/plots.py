import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path


def plot_tec_map(latitude, longitude, tec, output_path):
    """Create and save a geographic TEC scatter plot."""

    latitude = np.asarray(latitude, dtype=float)
    longitude = np.asarray(longitude, dtype=float)
    tec = np.asarray(tec, dtype=float)

    valid = (
        np.isfinite(latitude)
        & np.isfinite(longitude)
        & np.isfinite(tec)
    )

    if not np.any(valid):
        raise ValueError("No valid TEC measurements to plot.")

    fig, ax = plt.subplots(figsize=(9, 6))

    scatter = ax.scatter(
        longitude[valid],
        latitude[valid],
        c=tec[valid],
        cmap="viridis",
        s=25,
    )

    fig.colorbar(scatter, ax=ax, label="TEC (TECU)")
    ax.set_xlabel("Longitude (degrees)")
    ax.set_ylabel("Latitude (degrees)")
    ax.set_title("Ionospheric TEC Reconstruction")
    ax.grid(alpha=0.3)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)

    return output_path