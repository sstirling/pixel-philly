"""Which files, and which map scale, belong to a map version.

The overlay builders (scripts/35, 36, 40 and 41) were written for v18 and
read v18's files by name. v19 (Dec. 3, 2026) is the same look at 0.2 m/px
instead of 0.293, and both versions stay hosted, so each builder now takes a
version and gets its paths and scale from here.

Two facts this module encodes, both from the v19 rebuild (CHANGELOG, Dec. 1):
- The region configs (config/<region>.json camera.meters_per_pixel) moved to
  0.2, so they describe the newest map only. A map built at another scale
  gets its scale from map.json "meters_per_pixel" when it records one, or
  from V18_MPP for v18 (map.json predates that key).
- Each region's v18 working folders moved to <region>_v18 (output/ and
  data/processed/); the plain folder names hold v19's files. working_dir
  picks the archived folder when one exists for the version.
"""

import json
from pathlib import Path

from .projection import REPO_ROOT, V18_MPP, load_config

PHILLY = "philly"
# Two points well inside every version's map (City Hall and Germantown); the
# ratio of their map px distances in two maps is the ratio of the scales,
# because every version shares one camera and projection origin and differs
# only by meters per pixel (a pure scale)
_CHECK_POINTS = ((-75.16355, 39.9524), (-75.1745, 40.0370))


def map_dir(version: str, area: str = PHILLY) -> Path:
    return REPO_ROOT / "output" / area / "tiles" / version


def map_json(version: str, area: str = PHILLY) -> Path:
    return map_dir(version, area) / "map.json"


def frozen_json(version: str, area: str = PHILLY) -> Path:
    return REPO_ROOT / "output" / area / f"FROZEN_{version}.json"


def overlays_dir(version: str, area: str = PHILLY) -> Path:
    return REPO_ROOT / "output" / area / "overlays" / version


def working_dir(base: Path, region: str, version: str) -> Path:
    """A region's working folder for a version under base (output/ or
    data/processed/): base/<region>_<version> when it was archived there,
    otherwise base/<region>, where the newest version's files live."""
    archived = Path(base) / f"{region}_{version}"
    return archived if archived.is_dir() else Path(base) / region


def measured_mpp(version: str, area: str = PHILLY) -> float:
    """The version's meters per pixel as its own lon/lat fit shows it,
    relative to v18's 0.293: an independent check on map_mpp."""
    from .viewer_geo import lonlat_to_px

    def span(v):
        fit = json.loads(map_json(v, area).read_text())["fit"]
        (x0, x1), (y0, y1) = (lonlat_to_px(fit, [p[0] for p in _CHECK_POINTS], [p[1] for p in _CHECK_POINTS]))
        return float(((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5)

    return V18_MPP * span("v18") / span(version)


def map_mpp(version: str, area: str = PHILLY) -> float:
    """Meters per pixel of a built map version.

    map.json "meters_per_pixel" when present; V18_MPP for v18; otherwise the
    region configs (all of the version's regions must agree), cross-checked
    against the map's own fit so configs moved on to a later scale can't
    relabel an older map."""
    meta = json.loads(map_json(version, area).read_text())
    if "meters_per_pixel" in meta:
        return float(meta["meters_per_pixel"])
    if version == "v18":
        return V18_MPP
    regions = json.loads(frozen_json(version, area).read_text())["regions_in_precedence_order"]
    found = {load_config(r)["camera"]["meters_per_pixel"] for r in regions}
    if len(found) != 1:
        raise ValueError(f"{version}: region configs disagree on meters_per_pixel: {sorted(found)}")
    mpp = float(found.pop())
    if map_json("v18", area).exists():
        got = measured_mpp(version, area)
        if abs(got / mpp - 1) > 2e-3:
            raise ValueError(f"{version}: configs say {mpp} m/px but the map's fit measures {got:.4f}; "
                             "the configs have moved to another version's scale")
    return mpp
