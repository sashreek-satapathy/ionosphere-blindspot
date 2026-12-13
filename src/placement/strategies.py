
"""Package interface for receiver placement strategies.

The implementations remain in the original root-level placement.py
module to avoid maintaining duplicate algorithms.
"""

from placement import (
    POLICIES,
    farthest_point_sites,
    haversine_km,
    random_sites,
    select_sites,
)

__all__ = [
    "POLICIES",
    "farthest_point_sites",
    "haversine_km",
    "random_sites",
    "select_sites",
]
