"""Constants for the NDW Verkeer integration."""

from __future__ import annotations

import math
from typing import Any, Final

DOMAIN: Final = "ndw_verkeer"
# Config entry version: 1 = 1.0.x, 2 = first 1.1 beta, 3 = radius around home.
ENTRY_VERSION: Final = 3
MANUFACTURER: Final = "NDW Opendata"

# Config entry keys
CONF_INSTANCE_NAME: Final = "instance_name"
CONF_SEARCH_TERMS: Final = "search_terms"
CONF_SCAN_INTERVAL: Final = "scan_interval"
CONF_RADIUS_KM: Final = "radius_km"
CONF_NEAR_KM: Final = "near_km"
CONF_USE_HOME: Final = "use_home_location"
CONF_LOCATION: Final = "location"
CONF_INCLUDE_INCIDENTS: Final = "include_incidents"
CONF_INCLUDE_HISTORY: Final = "include_history"
CONF_PLANNED_HORIZON_DAYS: Final = "planned_horizon_days"

# Defaults. NDW regenerates the planning feed every 15 minutes, so polling it
# faster than that only produces fresh 13 MB downloads; the small live feeds
# (closures + actueel beeld) change every minute and are polled on their own,
# shorter timer. Unchanged feeds cost a 304 thanks to ETag/If-Modified-Since.
DEFAULT_SCAN_INTERVAL: Final = 3600
MIN_SCAN_INTERVAL: Final = 900
MAX_SCAN_INTERVAL: Final = 86400
LIVE_SCAN_INTERVAL: Final = 300
LEGACY_DEFAULT_SCAN_INTERVAL: Final = 18000
DEFAULT_RADIUS_KM: Final = 10.0
DEFAULT_NEAR_KM: Final = 1.0
DEFAULT_INCLUDE_HISTORY: Final = False
# 0 = unlimited: items keeps every planned work, as before 1.3.
DEFAULT_PLANNED_HORIZON_DAYS: Final = 0
MAX_PLANNED_HORIZON_DAYS: Final = 365
MAX_RADIUS_KM: Final = 100.0
FETCH_TIMEOUT: Final = 180

# NDW open data feeds (DATEX II v3, gzip). The former wegwerkzaamheden.xml.gz
# returns 404 and is no longer used.
FEED_PLANNED: Final = (
    "https://opendata.ndw.nu/planningsfeed_wegwerkzaamheden_en_evenementen.xml.gz"
)
FEED_CLOSURES: Final = (
    "https://opendata.ndw.nu/tijdelijke_verkeersmaatregelen_afsluitingen.xml.gz"
)
FEED_LIVE: Final = "https://opendata.ndw.nu/actueel_beeld.xml.gz"

# feed key -> (url, kind). kind "planned" and "closures" produce works/closures,
# "live" only produces incidents (accidents, broken-down vehicles, jams).
FEEDS: Final = {
    "planned": FEED_PLANNED,
    "closures": FEED_CLOSURES,
    "live": FEED_LIVE,
}

PLATFORMS: Final = ["binary_sensor", "sensor"]

STORAGE_VERSION: Final = 1
VILD_FILE: Final = "data/vild_points.json.gz"

# Placeholder search terms from the 1.0.x example default
# "Gemeente, wegnummer". They are not places, so the migration drops them.
LEGACY_PLACEHOLDER_TERMS: Final = frozenset({"gemeente", "wegnummer"})


def normalize_scan_interval(raw: Any) -> int:
    """Planning-feed interval -> one inside [MIN, MAX].

    The 1.0.x default (5 h), values above the 24 h maximum (seen: 180000000 s)
    and invalid values become the 1 h default. Used by the migration and when
    the coordinator reads the options.
    """
    try:
        scan = int(float(raw))
    except (TypeError, ValueError):
        return DEFAULT_SCAN_INTERVAL
    if scan == LEGACY_DEFAULT_SCAN_INTERVAL or scan > MAX_SCAN_INTERVAL:
        return DEFAULT_SCAN_INTERVAL
    return max(scan, MIN_SCAN_INTERVAL)


def normalize_planned_horizon_days(raw: Any) -> int:
    """planned_horizon_days option -> whole days in [0, MAX]; 0 = unlimited.

    Missing or invalid values mean unlimited, so entries saved before 1.3
    keep the full items list.
    """
    if raw is None or isinstance(raw, bool):
        return DEFAULT_PLANNED_HORIZON_DAYS
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return DEFAULT_PLANNED_HORIZON_DAYS
    if not math.isfinite(value):
        return DEFAULT_PLANNED_HORIZON_DAYS
    return min(max(int(value), 0), MAX_PLANNED_HORIZON_DAYS)
