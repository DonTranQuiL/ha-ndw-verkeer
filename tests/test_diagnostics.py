"""Diagnostics download."""

from __future__ import annotations

from homeassistant.core import HomeAssistant

from custom_components.ndw_verkeer.diagnostics import (
    async_get_config_entry_diagnostics,
)

from .conftest import make_entry, mock_feeds


async def test_diagnostics(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    mock_feeds(aioclient_mock)
    entry = make_entry(
        use_home_location=False, location={"latitude": 50.866, "longitude": 6.063}
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["options"]["location"] == "**REDACTED**"
    assert diag["feeds"]["planned"]["last_status"] == 200
    assert diag["feeds"]["planned"]["situations_seen"] == 8
    assert diag["count"] == 6
    assert all(item["latitude"] == "**REDACTED**" for item in diag["sample"])
