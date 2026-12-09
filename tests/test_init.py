"""Setup, unload, migration and actions."""

from __future__ import annotations

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ndw_verkeer.const import (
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


async def test_migrate_v1_entry_keeps_search_term_behaviour(
    hass: HomeAssistant, aioclient_mock, home, frozen_now, tmp_path
) -> None:
    """A 1.0.x entry keeps matching its terms nationwide (radius 0)."""
    mock_feeds(aioclient_mock)
    legacy_cache = hass.config.path(".ndw_verkeer_Oud.json")
    with open(legacy_cache, "w", encoding="utf-8") as handle:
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

    assert entry.version == 2
    assert entry.data == {CONF_INSTANCE_NAME: "Oud"}
    assert entry.options[CONF_RADIUS_KM] == 0.0
    assert entry.options[CONF_SEARCH_TERMS] == "Emmen"
    assert entry.options[CONF_SCAN_INTERVAL] == 3600  # old 5 h default
    assert entry.options[CONF_INCLUDE_INCIDENTS] is True
    ids = [i["id"] for i in entry.runtime_data.data.items]
    assert ids == ["NDW03_653976"]  # Emmen, 190 km from home: terms only
    import os

    assert not os.path.exists(legacy_cache)
    # Entity ids from 1.0.x are kept.
    assert hass.states.get("sensor.ndw_verkeer_oud") is not None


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
    entry = MockConfigEntry(domain=DOMAIN, version=3, data={CONF_INSTANCE_NAME: "X"})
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
