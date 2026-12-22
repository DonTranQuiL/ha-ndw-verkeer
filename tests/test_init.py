"""Setup, unload, migration and actions."""

from __future__ import annotations

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ndw_verkeer.const import (
    CONF_INCLUDE_HISTORY,
    CONF_INCLUDE_INCIDENTS,
    CONF_INSTANCE_NAME,
    CONF_RADIUS_KM,
    CONF_SCAN_INTERVAL,
    CONF_SEARCH_TERMS,
    DOMAIN,
)

from .conftest import make_entry, mock_feeds


async def test_setup_and_unload(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    mock_feeds(aioclient_mock)
    entry = make_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert hass.services.has_service(DOMAIN, "refresh")
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_migrate_v1_entry_gets_radius_around_home(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    """A 1.0.x entry gets the 10 km radius around home; terms become a fallback."""
    mock_feeds(aioclient_mock)
    legacy_cache = hass.config.path(".ndw_verkeer_Oud.json")
    legacy_debug = hass.config.path(".ndw_verkeer_debug_Oud.txt")
    for path in (legacy_cache, legacy_debug):
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("[]")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="NDW Verkeer (Oud)",
        version=1,
        data={CONF_INSTANCE_NAME: "Oud", CONF_SEARCH_TERMS: "Emmen"},
        options={CONF_SEARCH_TERMS: "Emmen", CONF_SCAN_INTERVAL: 18000},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.version == 3
    assert entry.data == {CONF_INSTANCE_NAME: "Oud"}
    assert entry.options[CONF_RADIUS_KM] == 10.0
    assert entry.options[CONF_SEARCH_TERMS] == "Emmen"
    assert entry.options[CONF_SCAN_INTERVAL] == 3600  # old 5 h default
    assert entry.options[CONF_INCLUDE_INCIDENTS] is True
    assert entry.options[CONF_INCLUDE_HISTORY] is True
    ids = [i["id"] for i in entry.runtime_data.data.items]
    # Emmen is 190 km away: the radius decides for located situations.
    assert "NDW03_653976" not in ids
    assert "NDW03_649318" in ids  # Kerkrade, 1.7 km
    import os

    # The migration deletes the 1.0.x cache and debug files in /config.
    assert not os.path.exists(legacy_cache)
    assert not os.path.exists(legacy_debug)
    # Entity ids from 1.0.x are kept.
    assert hass.states.get("sensor.ndw_verkeer_oud") is not None


@pytest.mark.parametrize("version", [1, 2])
async def test_migrate_users_settings_huge_interval_and_placeholder_term(
    hass: HomeAssistant, home, version: int
) -> None:
    """scan_interval 180000000 and terms "Kerkrade, wegnummer"."""
    options = {CONF_SEARCH_TERMS: "Kerkrade, wegnummer", CONF_SCAN_INTERVAL: 180000000}
    if version == 2:
        options[CONF_RADIUS_KM] = 0.0  # what the first beta set
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=version,
        data={CONF_INSTANCE_NAME: "GM"},
        options=options,
    )
    entry.add_to_hass(hass)
    from custom_components.ndw_verkeer import async_migrate_entry

    assert await async_migrate_entry(hass, entry)
    assert entry.version == 3
    assert entry.options[CONF_SCAN_INTERVAL] == 3600
    assert entry.options[CONF_SEARCH_TERMS] == "Kerkrade"
    assert entry.options[CONF_RADIUS_KM] == 10.0


async def test_migrate_v2_keeps_explicit_radius(hass: HomeAssistant, home) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=2,
        data={CONF_INSTANCE_NAME: "GM"},
        options={CONF_RADIUS_KM: 5.0, CONF_SEARCH_TERMS: "GEMEENTE, Wegnummer, A76"},
    )
    entry.add_to_hass(hass)
    from custom_components.ndw_verkeer import async_migrate_entry

    assert await async_migrate_entry(hass, entry)
    assert entry.options[CONF_RADIUS_KM] == 5.0
    assert entry.options[CONF_SEARCH_TERMS] == "A76"
    assert entry.options[CONF_SCAN_INTERVAL] == 3600


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (180000000, 3600),
        (18000, 3600),
        (600, 900),
        (7200, 7200),
        (86400, 86400),
        ("nonsense", 3600),
        (None, 3600),
    ],
)
def test_migrate_scan_interval(raw, expected) -> None:
    from custom_components.ndw_verkeer.const import normalize_scan_interval

    assert normalize_scan_interval(raw) == expected


async def test_migrate_keeps_custom_interval(hass: HomeAssistant, home) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=1,
        data={CONF_INSTANCE_NAME: "X", CONF_SEARCH_TERMS: "a"},
        options={CONF_SEARCH_TERMS: "a", CONF_SCAN_INTERVAL: 600},
    )
    entry.add_to_hass(hass)
    from custom_components.ndw_verkeer import async_migrate_entry

    assert await async_migrate_entry(hass, entry)
    assert entry.options[CONF_SCAN_INTERVAL] == 900  # raised to the new minimum


async def test_migrate_from_future_version_fails(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, version=4, data={CONF_INSTANCE_NAME: "X"})
    entry.add_to_hass(hass)
    from custom_components.ndw_verkeer import async_migrate_entry

    assert not await async_migrate_entry(hass, entry)


async def test_actions(hass: HomeAssistant, aioclient_mock, home, frozen_now) -> None:
    mock_feeds(aioclient_mock)
    entry = make_entry()
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    aioclient_mock.clear_requests()
    mock_feeds(aioclient_mock, status=304, live_status=304)
    await hass.services.async_call(DOMAIN, "refresh", {}, blocking=True)
    assert aioclient_mock.call_count == 3

    aioclient_mock.clear_requests()
    mock_feeds(aioclient_mock)
    await hass.services.async_call(
        DOMAIN, "clear_files", {"config_entry_id": entry.entry_id}, blocking=True
    )
    # Cache cleared: unconditional downloads.
    assert all("If-None-Match" not in call[3] for call in aioclient_mock.mock_calls)
    assert entry.runtime_data.data.items

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "refresh", {"config_entry_id": "nope"}, blocking=True
        )
