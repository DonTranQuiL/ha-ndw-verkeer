"""Coordinator: conditional requests, failures, expiry and the cache."""

from __future__ import annotations

import gzip
from datetime import timedelta

import aiohttp
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant

from custom_components.ndw_verkeer.const import FEED_CLOSURES, FEED_LIVE, FEED_PLANNED
from custom_components.ndw_verkeer.coordinator import NDWVerkeerCoordinator

from .conftest import fixture_bytes, make_entry, mock_feeds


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
    summary = coordinator.feed_summary()
    assert {f["state"] for f in summary.values()} == {"unchanged"}
    assert summary["planned"]["http_status"] == 304
    assert summary["planned"]["updated"] is not None  # from the first download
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
    summary = coordinator.feed_summary()
    assert summary["live"]["state"] == "error"
    assert summary["live"]["error"] == "HTTP 500"
    assert summary["planned"]["state"] == "unchanged"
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


def _without_situation(feed: bytes, situation_id: bytes) -> bytes:
    """The same real feed with one <situation> removed (gzip in/out)."""
    raw = gzip.decompress(feed)
    start = raw.index(b'<sit:situation id="' + situation_id)
    end = raw.index(b"</sit:situation>", start) + len(b"</sit:situation>")
    return gzip.compress(raw[:start] + raw[end:])


def _mock_openended(aioclient_mock, planned: bytes | None, status: int = 200) -> None:
    aioclient_mock.clear_requests()
    aioclient_mock.get(
        FEED_PLANNED,
        status=status,
        content=(planned or b"") if status == 200 else b"",
        headers={"ETag": f'"planned-{hash(planned) if planned else "same"}"'},
    )
    for url, name in (
        (FEED_CLOSURES, "closures_sample.xml.gz"),
        (FEED_LIVE, "live_sample.xml.gz"),
    ):
        aioclient_mock.get(
            url, status=200, content=fixture_bytes(name), headers={"ETag": f'"{name}"'}
        )


OPEN_ID = "RWS01_M921673_MAIN"  # open-ended, started 2024-06-28


async def test_open_ended_item_lifecycle_across_downloads_304_and_restart(
    hass: HomeAssistant, aioclient_mock, freezer
) -> None:
    """Kept while in the feed (also on 304 and after restart); gone when NDW drops it."""
    await hass.config.async_update(
        latitude=52.018, longitude=5.125, time_zone="Europe/Amsterdam"
    )
    freezer.move_to("2026-12-09T20:30:00+00:00")
    feed = fixture_bytes("openended_sample.xml.gz")

    _mock_openended(aioclient_mock, feed)
    entry = make_entry()
    await _setup(hass, entry)
    coordinator = entry.runtime_data
    assert OPEN_ID in [i["id"] for i in coordinator.data.items]

    # Unchanged feed (304): still present in the last parsed version.
    _mock_openended(aioclient_mock, None, status=304)
    await coordinator.async_force_refresh()
    assert OPEN_ID in [i["id"] for i in coordinator.data.items]

    # Restart: cache restored, revalidated with 304 -> still there.
    freezer.tick(timedelta(seconds=30))
    await hass.async_block_till_done()
    await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    _mock_openended(aioclient_mock, None, status=304)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = entry.runtime_data
    assert OPEN_ID in [i["id"] for i in coordinator.data.items]

    # NDW removed it from the feed (new download) -> it disappears.
    _mock_openended(aioclient_mock, _without_situation(feed, b"RWS01_SM921673_D2"))
    await coordinator.async_force_refresh()
    assert OPEN_ID not in [i["id"] for i in coordinator.data.items]
    assert coordinator.feeds["planned"].situations_seen == 3  # the other 3 remain

    # And it stays gone after a restart with 304 on the new version.
    freezer.tick(timedelta(seconds=30))
    await hass.async_block_till_done()
    await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    _mock_openended(aioclient_mock, None, status=304)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert OPEN_ID not in [i["id"] for i in entry.runtime_data.data.items]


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


async def test_items_carry_their_feed_and_fresh_state(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    mock_feeds(aioclient_mock)
    entry = make_entry()
    await _setup(hass, entry)
    coordinator = entry.runtime_data
    assert {i["feed"] for i in coordinator.data.items} == {"planned", "closures"}
    assert {i["feed"] for i in coordinator.data.incidents} <= {"live"}
    assert {f["state"] for f in coordinator.feed_summary().values()} == {"fresh"}
    assert all(f["checked"] for f in coordinator.feed_summary().values())
