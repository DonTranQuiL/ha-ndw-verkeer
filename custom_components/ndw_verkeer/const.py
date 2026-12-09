"""Constants for the NDW Verkeer integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "ndw_verkeer"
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
