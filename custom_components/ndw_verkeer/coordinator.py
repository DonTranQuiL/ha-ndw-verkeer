"""DataUpdateCoordinator for NDW Verkeer.

Every feed is fetched with a conditional GET (ETag / If-Modified-Since). A 304
costs nothing; a 200 is streamed through ``datex.StreamParser`` in the
executor chunk by chunk, so the event loop never parses XML. Only the items
that pass the location/search filter are kept and persisted with
``helpers.storage.Store``, together with the feed validators, so a restart can
revalidate with a 304 instead of downloading 13 MB again.
"""

from __future__ import annotations

import asyncio
import copy
import gzip
import hashlib
import json
import logging
import os
import zlib
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any
from xml.etree.ElementTree import ParseError

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import (
    CONF_INCLUDE_HISTORY,
    CONF_INCLUDE_INCIDENTS,
    CONF_INSTANCE_NAME,
    CONF_LOCATION,
    CONF_NEAR_KM,
    CONF_PLANNED_HORIZON_DAYS,
    CONF_RADIUS_KM,
    CONF_SCAN_INTERVAL,
    CONF_SEARCH_TERMS,
    CONF_USE_HOME,
    DEFAULT_NEAR_KM,
    DEFAULT_RADIUS_KM,
    DOMAIN,
    FEEDS,
    FETCH_TIMEOUT,
    LIVE_SCAN_INTERVAL,
    STORAGE_VERSION,
    VILD_FILE,
    normalize_planned_horizon_days,
    normalize_scan_interval,
)
from .datex import (
    FilterContext,
    StreamParser,
    end_passed,
    merge_into,
    parse_dt,
)

_LOGGER = logging.getLogger(__name__)

CHUNK_SIZE = 256 * 1024
# Bump when the parser output changes, so cached items are thrown away.
PARSER_VERSION = 5  # 5: detour text; 4: open-ended situations kept while in the feed
_VILD_KEY = f"{DOMAIN}_vild"


class FeedError(Exception):
    """A feed could not be fetched or parsed."""


@dataclass
class FeedState:
    """Conditional-request validators and the filtered items of one feed."""

    etag: str | None = None
    last_modified: str | None = None
    checked: float = 0.0  # monotonic-ish epoch seconds of the last attempt
    items: dict[str, dict[str, Any]] | None = None
    last_status: int | None = None
    last_error: str | None = None
    situations_seen: int = 0
    # What the last check of this feed turned out to be: "fresh" (200, parsed),
    # "unchanged" (304), "error", or None before the first check.
    result: str | None = None
    updated_at: datetime | None = None  # last time new data was downloaded
    checked_at: datetime | None = None  # last time we asked NDW

    def as_summary(self) -> dict[str, Any]:
        """Small, JSON friendly view used by the entities and the card."""
        return {
            "state": self.result or "pending",
            "http_status": self.last_status,
            "error": self.last_error,
            "checked": self.checked_at.isoformat() if self.checked_at else None,
            "updated": self.updated_at.isoformat() if self.updated_at else None,
            "situations_seen": self.situations_seen,
        }

    def as_store(self) -> dict[str, Any]:
        return {
            "etag": self.etag,
            "last_modified": self.last_modified,
            "items": self.items or {},
            "situations_seen": self.situations_seen,
        }


@dataclass
class NDWData:
    """What the entities read."""

    items: list[dict[str, Any]] = field(default_factory=list)
    incidents: list[dict[str, Any]] = field(default_factory=list)
    status: str = "ok"  # ok | partial | error


def split_terms(raw: str | None) -> list[str]:
    """Comma separated search terms -> lower-case list."""
    return [t.strip().lower() for t in (raw or "").split(",") if t.strip()]


def _load_vild(path: str) -> dict[str, list]:
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        return json.load(handle)["points"]


async def async_get_vild(hass: HomeAssistant) -> dict[str, list]:
    """Load the bundled VILD (AlertC) location table once per HA run."""
    if (cached := hass.data.get(_VILD_KEY)) is not None:
        return cached
    path = os.path.join(os.path.dirname(__file__), VILD_FILE)
    try:
        vild = await hass.async_add_executor_job(_load_vild, path)
    except (OSError, ValueError, KeyError) as err:
        _LOGGER.warning("Could not load the VILD location table: %s", err)
        vild = {}
    hass.data[_VILD_KEY] = vild
    return vild


def _format_local(value: str | None) -> tuple[str, str | None]:
    """UTC ISO -> ("DD-MM-YYYY HH:MM" in HA's time zone, local ISO)."""
    parsed = parse_dt(value)
    if parsed is None:
        return "Onbekend", None
    local = dt_util.as_local(parsed)
    return local.strftime("%d-%m-%Y %H:%M"), local.isoformat()


def publish_item(item: dict[str, Any], now: datetime) -> dict[str, Any]:
    """Internal item (UTC) -> attribute item (local time, active flag)."""
    out = {k: v for k, v in item.items() if k != "periods"}
    out["start"], out["start_iso"] = _format_local(item.get("start"))
    out["end"], out["end_iso"] = _format_local(item.get("end"))
    start = parse_dt(item.get("start"))
    end = parse_dt(item.get("end"))
    periods = [
        (parse_dt(p[0]), parse_dt(p[1]))
        for p in item.get("periods") or []
        if len(p) == 2
    ]
    periods = [(s, e) for s, e in periods if s and e and e >= now]
    if periods:
        active = any(s <= now <= e for s, e in periods)
        upcoming = min(periods, key=lambda p: p[0])
        current = next((p for p in periods if p[0] <= now <= p[1]), upcoming)
        out["next_start"] = dt_util.as_local(current[0]).isoformat()
        out["next_end"] = dt_util.as_local(current[1]).isoformat()
    else:
        active = (start is None or start <= now) and (end is None or now <= end)
    out["active"] = active
    return out


def within_planned_horizon(
    item: dict[str, Any], horizon_end: datetime, now: datetime
) -> bool:
    """Whether a published item stays in ``items`` with a planned horizon.

    Kept: every active situation, every situation without a start time, and
    every situation that has already started or starts at or before
    ``horizon_end``. ``start_iso`` is the local ISO time published for the
    item; ``parse_dt`` turns it (and any offset) into aware UTC, so the
    comparison with the aware UTC ``now``/``horizon_end`` is safe.
    """
    if item.get("active"):
        return True
    start = parse_dt(item.get("start_iso"))
    if start is None:
        return True
    return start <= now or start <= horizon_end


def filter_planned_horizon(
    items: list[dict[str, Any]], days: int, now: datetime
) -> list[dict[str, Any]]:
    """Items for the ``items`` attribute; ``days`` <= 0 returns them all."""
    if days <= 0:
        return items
    horizon_end = now + timedelta(days=days)
    return [i for i in items if within_planned_horizon(i, horizon_end, now)]


class NDWVerkeerCoordinator(DataUpdateCoordinator[NDWData]):
    """Fetch, filter and merge the NDW feeds for one config entry."""

    config_entry: NDWConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: NDWConfigEntry, vild: dict[str, list]
    ) -> None:
        options = entry.options
        self.instance_name: str = entry.data[CONF_INSTANCE_NAME]
        self.search_terms = split_terms(options.get(CONF_SEARCH_TERMS))
        self.radius_km = float(options.get(CONF_RADIUS_KM, DEFAULT_RADIUS_KM))
        self.near_km = float(options.get(CONF_NEAR_KM, DEFAULT_NEAR_KM))
        self.include_incidents = bool(options.get(CONF_INCLUDE_INCIDENTS, True))
        self.include_history = bool(options.get(CONF_INCLUDE_HISTORY, True))
        self.planned_horizon_days = normalize_planned_horizon_days(
            options.get(CONF_PLANNED_HORIZON_DAYS)
        )
        self.scan_interval = normalize_scan_interval(options.get(CONF_SCAN_INTERVAL))
        self.home = self._resolve_home(hass, options)
        self._vild = vild
        self.feeds: dict[str, FeedState] = {
            key: FeedState() for key in FEEDS if key != "live" or self.include_incidents
        }
        self.error_count = 0
        self.last_success: datetime | None = None
        self._force = False
        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}"
        )
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {self.instance_name}",
            update_interval=timedelta(
                seconds=min(self.scan_interval, LIVE_SCAN_INTERVAL)
            ),
        )

    @staticmethod
    def _resolve_home(
        hass: HomeAssistant, options: dict[str, Any]
    ) -> tuple[float, float] | None:
        if not options.get(CONF_USE_HOME, True):
            loc = options.get(CONF_LOCATION) or {}
            if "latitude" in loc and "longitude" in loc:
                return float(loc["latitude"]), float(loc["longitude"])
        lat, lon = hass.config.latitude, hass.config.longitude
        if lat is None or lon is None or (lat == 0 and lon == 0):
            return None
        return float(lat), float(lon)

    @property
    def filter_signature(self) -> str:
        """Changes whenever cached items would no longer match the filter."""
        raw = json.dumps(
            [
                PARSER_VERSION,
                self.home,
                self.radius_km,
                self.near_km,
                self.search_terms,
            ]
        )
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

    def _context(self, now: datetime, *, incidents_only: bool) -> FilterContext:
        return FilterContext(
            home=self.home,
            radius_km=self.radius_km if self.home is not None else 0.0,
            near_km=self.near_km,
            terms=self.search_terms,
            vild=self._vild,
            now=now,
            incidents_only=incidents_only,
        )

    async def async_load_cache(self) -> None:
        """Restore validators + items; the first refresh revalidates them."""
        stored = await self._store.async_load()
        if not stored or stored.get("signature") != self.filter_signature:
            return
        for key, raw in (stored.get("feeds") or {}).items():
            if key in self.feeds and isinstance(raw, dict):
                state = self.feeds[key]
                state.etag = raw.get("etag")
                state.last_modified = raw.get("last_modified")
                state.items = raw.get("items") or {}
                state.situations_seen = raw.get("situations_seen", 0)

    def _store_payload(self) -> dict[str, Any]:
        return {
            "signature": self.filter_signature,
            "feeds": {
                key: state.as_store()
                for key, state in self.feeds.items()
                if state.items is not None
            },
        }

    def feed_summary(self) -> dict[str, dict[str, Any]]:
        """Per feed: fresh / unchanged (304) / error, with times."""
        return {key: state.as_summary() for key, state in self.feeds.items()}

    async def async_clear_cache(self) -> None:
        """Forget cached items and validators (service clear_files)."""
        for state in self.feeds.values():
            state.etag = state.last_modified = None
            state.items = None
            state.checked = 0.0
        await self._store.async_remove()

    def _feed_due(self, key: str, now_ts: float, force: bool) -> bool:
        state = self.feeds[key]
        if force or state.items is None or not state.checked:
            return True
        interval = self.scan_interval if key == "planned" else LIVE_SCAN_INTERVAL
        # Small slack so a 300 s timer does not skip a 300 s feed by a hair.
        return now_ts - state.checked >= interval - 15

    async def async_force_refresh(self) -> None:
        """Fetch every feed now (service refresh)."""
        self._force = True
        await self.async_refresh()

    async def _async_update_data(self) -> NDWData:
        now = dt_util.utcnow()
        now_ts = now.timestamp()
        force, self._force = self._force, False
        due = [key for key in self.feeds if self._feed_due(key, now_ts, force)]
        errors: dict[str, str] = {}
        changed = False
        for key in due:
            try:
                changed |= await self._async_fetch_feed(key, now)
            except FeedError as err:
                errors[key] = str(err)
                self.feeds[key].result = "error"
            finally:
                self.feeds[key].checked = now_ts
                self.feeds[key].checked_at = now

        for key, state in self.feeds.items():
            state.last_error = errors.get(key)

        if due and len(errors) == len(due):
            self.error_count += 1
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={
                    "error": "; ".join(f"{k}: {v}" for k, v in errors.items())
                },
            )
        if errors:
            self.error_count += 1
            _LOGGER.warning(
                "Some NDW feeds failed, keeping their last data: %s", errors
            )
        else:
            self.error_count = 0
        self.last_success = now
        if changed:
            self._store.async_delay_save(self._store_payload, 10)
        return self._publish(now, "partial" if errors else "ok")

    async def _async_fetch_feed(self, key: str, now: datetime) -> bool:
        """Fetch one feed. Returns True when new items were parsed."""
        state = self.feeds[key]
        headers: dict[str, str] = {}
        if state.items is not None:
            if state.etag:
                headers["If-None-Match"] = state.etag
            if state.last_modified:
                headers["If-Modified-Since"] = state.last_modified
        session = async_get_clientsession(self.hass)
        try:
            async with asyncio.timeout(FETCH_TIMEOUT):
                async with session.get(FEEDS[key], headers=headers) as response:
                    state.last_status = response.status
                    if response.status == 304 and state.items is not None:
                        _LOGGER.debug("NDW feed %s: 304 Not Modified", key)
                        state.result = "unchanged"
                        return False
                    if response.status != 200:
                        raise FeedError(f"HTTP {response.status}")
                    parser = StreamParser(
                        self._context(now, incidents_only=key == "live")
                    )
                    async for chunk in response.content.iter_chunked(CHUNK_SIZE):
                        await self.hass.async_add_executor_job(parser.feed, chunk)
                    items = await self.hass.async_add_executor_job(parser.close)
                    etag = response.headers.get("ETag")
                    last_modified = response.headers.get("Last-Modified")
        except TimeoutError as err:
            raise FeedError("timeout") from err
        except aiohttp.ClientError as err:
            raise FeedError(str(err) or type(err).__name__) from err
        except (zlib.error, EOFError) as err:
            raise FeedError(f"corrupt gzip: {err}") from err
        except ParseError as err:
            raise FeedError(f"invalid XML: {err}") from err
        state.items = items
        state.etag = etag
        state.last_modified = last_modified
        state.situations_seen = parser.situations_seen
        state.result = "fresh"
        state.updated_at = now
        _LOGGER.debug(
            "NDW feed %s: %s situations, %s kept",
            key,
            parser.situations_seen,
            len(items),
        )
        return True

    def _publish(self, now: datetime, status: str) -> NDWData:
        """Merge feeds, drop what has ended since it was cached, localise times."""
        merged: dict[str, dict[str, Any]] = {}
        incidents: dict[str, dict[str, Any]] = {}
        for key, state in self.feeds.items():
            bucket = incidents if key == "live" else merged
            for item in (state.items or {}).values():
                if end_passed(parse_dt(item.get("end")), now):
                    continue
                clone = copy.deepcopy(item)
                clone["feed"] = key  # lets the card tell closures from works
                merge_into(bucket, clone)
        items = sorted(merged.values(), key=lambda i: (i.get("start") or "", i["id"]))
        live = sorted(
            incidents.values(), key=lambda i: (i.get("distance_km") or 0, i["id"])
        )
        return NDWData(
            items=[publish_item(i, now) for i in items],
            incidents=[publish_item(i, now) for i in live],
            status=status,
        )


NDWConfigEntry = ConfigEntry[NDWVerkeerCoordinator]
