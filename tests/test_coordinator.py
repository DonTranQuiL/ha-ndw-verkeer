"""Coordinator: conditional requests, failures, expiry and the cache."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import aiohttp
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant

from custom_components.ndw_verkeer.const import FEED_LIVE, FEED_PLANNED
from custom_components.ndw_verkeer.coordinator import NDWVerkeerCoordinator

from .conftest import make_entry, mock_feeds


async def _setup(hass: HomeAssistant, entry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_first_refresh_parses_all_feeds(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    mock_feeds(aioclient_mock)
    entry = make_entry()
    await _setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    data = entry.runtime_data.data
    ids = [item["id"] for item in data.items]
    assert "NDW03_655718" in ids
    assert "NDW03_653976" not in ids  # Emmen, far away
    assert data.status == "ok"
    assert aioclient_mock.call_count == 3


async def test_times_are_local(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    mock_feeds(aioclient_mock)
    entry = make_entry()
    await _setup(hass, entry)
    item = next(i for i in entry.runtime_data.data.items if i["id"] == "NDW03_655718")
    # 06:00 UTC is 07:00 in Amsterdam (CET); 1.0.x showed 06:00.
    assert item["start"] == "09-12-2026 07:00"
    assert item["start_iso"] == "2026-12-09T07:00:00+01:00"
    assert item["end"] == "18-12-2026 16:00"


async def test_not_modified_reuses_items_and_sends_validators(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    mock_feeds(aioclient_mock)
    entry = make_entry()
    await _setup(hass, entry)
    coordinator = entry.runtime_data
    before = [i["id"] for i in coordinator.data.items]

    aioclient_mock.clear_requests()
    mock_feeds(aioclient_mock, status=304, live_status=304)
    await coordinator.async_force_refresh()

    assert coordinator.last_update_success
    assert [i["id"] for i in coordinator.data.items] == before
    headers = {str(call[1]): call[3] for call in aioclient_mock.mock_calls}
    assert headers[FEED_PLANNED]["If-None-Match"] == '"planning_sample.xml.gz"'
    assert "If-Modified-Since" in headers[FEED_PLANNED]


async def test_planning_feed_is_only_polled_on_its_own_interval(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    mock_feeds(aioclient_mock)
    entry = make_entry()
    await _setup(hass, entry)
    aioclient_mock.clear_requests()
    mock_feeds(aioclient_mock, status=304, live_status=304)
    frozen_now.tick(timedelta(minutes=5))
    await entry.runtime_data.async_refresh()
    urls = {str(call[1]) for call in aioclient_mock.mock_calls}
    assert FEED_PLANNED not in urls
    assert FEED_LIVE in urls


async def test_all_feeds_failing_raises_update_failed(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    mock_feeds(aioclient_mock)
    entry = make_entry()
    await _setup(hass, entry)
    coordinator = entry.runtime_data

    aioclient_mock.clear_requests()
    for url in (FEED_PLANNED, FEED_LIVE):
        aioclient_mock.get(url, exc=aiohttp.ClientError("boom"))
    from custom_components.ndw_verkeer.const import FEED_CLOSURES

    aioclient_mock.get(FEED_CLOSURES, status=503)
    await coordinator.async_force_refresh()

    assert coordinator.last_update_success is False
    assert coordinator.error_count == 1
    state = hass.states.get("sensor.ndw_verkeer_kerkrade")
    assert state.state == "unavailable"
    status = hass.states.get("sensor.ndw_verkeer_kerkrade_last_update_status")
    assert status.state == "error"
    assert (
        hass.states.get("sensor.ndw_verkeer_kerkrade_consecutive_errors").state == "1"
    )


async def test_one_feed_failing_is_partial(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    mock_feeds(aioclient_mock)
    entry = make_entry()
    await _setup(hass, entry)
    coordinator = entry.runtime_data
    aioclient_mock.clear_requests()
    mock_feeds(aioclient_mock, status=304, live_status=500)
    await coordinator.async_force_refresh()
    assert coordinator.last_update_success
    assert coordinator.data.status == "partial"
    assert coordinator.feeds["live"].last_error == "HTTP 500"
    assert coordinator.data.items  # planned + closures still there


async def test_first_refresh_failure_retries_setup(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    for url in (FEED_PLANNED, FEED_LIVE):
        aioclient_mock.get(url, exc=aiohttp.ClientError("down"))
    from custom_components.ndw_verkeer.const import FEED_CLOSURES

    aioclient_mock.get(FEED_CLOSURES, exc=TimeoutError())
    entry = make_entry()
    await _setup(hass, entry)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_corrupt_feed_is_an_error(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    from custom_components.ndw_verkeer.const import FEED_CLOSURES

    for url in (FEED_PLANNED, FEED_CLOSURES, FEED_LIVE):
        aioclient_mock.get(url, content=b"not gzip at all")
    entry = make_entry()
    await _setup(hass, entry)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_expired_items_disappear_without_a_download(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    mock_feeds(aioclient_mock)
    entry = make_entry()
    await _setup(hass, entry)
    coordinator = entry.runtime_data
    assert "NDW03_655718" in [i["id"] for i in coordinator.data.items]

    # Ends 2026-12-18 15:00 UTC. Feeds unchanged (304), yet it must go.
    frozen_now.move_to("2026-12-19T12:00:00+00:00")
    aioclient_mock.clear_requests()
    mock_feeds(aioclient_mock, status=304, live_status=304)
    await coordinator.async_force_refresh()
    assert "NDW03_655718" not in [i["id"] for i in coordinator.data.items]


async def test_restart_revalidates_cache_instead_of_serving_it(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    mock_feeds(aioclient_mock)
    entry = make_entry()
    await _setup(hass, entry)
    ids = [i["id"] for i in entry.runtime_data.data.items]
    frozen_now.tick(timedelta(seconds=30))  # let the delayed Store save run
    await hass.async_block_till_done()
    await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()

    aioclient_mock.clear_requests()
    mock_feeds(aioclient_mock, status=304, live_status=304)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    # Every feed was asked (conditionally) at startup; nothing skipped.
    assert aioclient_mock.call_count == 3
    for call in aioclient_mock.mock_calls:
        assert "If-None-Match" in call[3]
    assert [i["id"] for i in entry.runtime_data.data.items] == ids


async def test_cached_open_ended_item_expires_after_90_days(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    """304 reuse must not keep a forgotten open-ended situation forever."""
    from custom_components.ndw_verkeer.coordinator import item_expired

    now = datetime(2026, 12, 9, 20, 30, tzinfo=UTC)
    assert not item_expired({"start": "2026-11-01T00:00:00+00:00", "end": None}, now)
    assert item_expired({"start": "2026-06-01T00:00:00+00:00", "end": None}, now)
    assert item_expired({"start": None, "end": "2026-12-01T00:00:00+00:00"}, now)
    assert not item_expired({"start": None, "end": None}, now)

    mock_feeds(aioclient_mock)
    entry = make_entry()
    await _setup(hass, entry)
    coordinator = entry.runtime_data
    planned = coordinator.feeds["planned"]
    planned.items["OLD_OPEN"] = {
        "id": "OLD_OPEN",
        "start": "2026-01-01T00:00:00+00:00",
        "end": None,
    }
    aioclient_mock.clear_requests()
    mock_feeds(aioclient_mock, status=304, live_status=304)
    await coordinator.async_force_refresh()
    assert "OLD_OPEN" not in [i["id"] for i in coordinator.data.items]


async def test_huge_stored_interval_is_normalised(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    mock_feeds(aioclient_mock)
    entry = make_entry(scan_interval=180000000)
    await _setup(hass, entry)
    # Entries on the current version are not migrated; normalised at runtime.
    assert entry.runtime_data.scan_interval == 3600

    entry2 = make_entry(scan_interval=60)
    assert NDWVerkeerCoordinator(hass, entry2, {}).__dict__["scan_interval"] == 900
