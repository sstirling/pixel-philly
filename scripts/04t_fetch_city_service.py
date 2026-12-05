"""Download the City data behind the service-vehicle layer (viewer/city.js).

Three City of Philadelphia ArcGIS feature services, citywide, all public
and anonymous (research and links: docs/city_service_vehicles.md):

- Street_Centerline/FeatureServer/0: every street segment, with seg_id, the
  from/to node ids (fnode_, tnode_) that make it a graph, class and oneway.
  Trash trucks and sweepers walk this graph; plow replays look segments up
  by seg_id. Metadata: https://metadata.phila.gov/#home/datasetdetails/5543865a20583086178c4ee5/
- PickupPHL_CollectionBoundary/FeatureServer/0-2: rubbish and recycling
  collection-day polygons as StreetSmartPHL uses them. Layer 1 is
  once-a-week areas (COLLDAY); layer 2 is twice-a-week trash areas
  (COLLDAY plus SECONDARY_RUBBISH_DAY); layer 0 is the one twice-a-week
  program outline, kept for reference. The older Rubbish_Recyc_Coll_Bnd
  layer (OpenDataPhilly "Sanitation Collection Day Boundary") has the same
  polygons plus two with no day; PickupPHL is the one the City's own map
  shows, so it is used here.
- Broom_Routes_SweepPHL/FeatureServer/0: mechanical street cleaning
  ("SweepPHL") blocks, each a centerline segment (SEG_ID) with its day(s)
  (Day, EVEN_SIDE_DAY, ODD_SIDE_DAY) and two-hour window (Time). Not on
  OpenDataPhilly; it is the layer the public StreetSmartPHL web map shows.

License: City of Philadelphia open data terms
(https://metadata.phila.gov/#help/help-faqs/what-are-the-terms-of-use/),
credit "City of Philadelphia". Stephen confirmed with the City that this
use is OK (Dec. 5, 2026).

Writes data/raw/city_streets.geojson, city_collection_days_{once,twice,
twice_outline}.geojson and city_broom_routes.geojson, recorded in
data/raw/MANIFEST.json. Like every raw file each is written once; delete one
to re-fetch. New raw files need a new raw-data release snapshot
(scripts/00_get_data.py) before others can rebuild.

Usage: uv run python scripts/04t_fetch_city_service.py
"""

from pixelphilly.projection import CITY_FETCH_BBOX
from pixelphilly.sources import fetch_features, session

# A generic client name with the project URL and no personal contact, the
# same one the live Worker sends (worker/septa-live.js getJson)
session.headers["User-Agent"] = "pixel-philly live map (https://github.com/sstirling/pixel-philly)"

fetch_features("Street_Centerline", 0, CITY_FETCH_BBOX, "city_streets.geojson",
               "City of Philadelphia street centerlines, all classes, citywide (service-vehicle layer)")
for layer, name, what in [
    (1, "once", "once-a-week rubbish and recycling collection-day polygons"),
    (2, "twice", "twice-a-week trash collection-day polygons (with SECONDARY_RUBBISH_DAY)"),
    (0, "twice_outline", "outline of the twice-a-week collection program"),
]:
    fetch_features("PickupPHL_CollectionBoundary", layer, CITY_FETCH_BBOX, f"city_collection_days_{name}.geojson",
                   f"City of Philadelphia PickupPHL {what}", order_by="OBJECTID")
fetch_features("Broom_Routes_SweepPHL", 0, CITY_FETCH_BBOX, "city_broom_routes.geojson",
               "City of Philadelphia SweepPHL mechanical street cleaning routes (block segments with day and window)",
               order_by="OBJECTID")
