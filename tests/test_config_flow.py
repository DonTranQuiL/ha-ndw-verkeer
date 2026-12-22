"""Config and options flow."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType, InvalidData

from custom_components.ndw_verkeer.const import (
    CONF_INCLUDE_HISTORY,
    CONF_INSTANCE_NAME,
    CONF_LOCATION,
    CONF_RADIUS_KM,
    CONF_SCAN_INTERVAL,
    CONF_SEARCH_TERMS,
    CONF_USE_HOME,
    DOMAIN,
)

from .conftest import make_entry, options


def _user_input(**overrides):
    data = {CONF_INSTANCE_NAME: "Kerkrade", **options()}
    data.update(overrides)
    return data


async def _start(hass: HomeAssistant):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}
    )
    assert result["type"] is FlowResultType.FORM
    return result


async def test_user_flow_creates_entry(hass: HomeAssistant, home) -> None:
    result = await _start(hass)
    with patch("custom_components.ndw_verkeer.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], _user_input(**{CONF_SEARCH_TERMS: " A76 , ,Heerlen "})
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "NDW Verkeer (Kerkrade)"
    assert result["data"] == {CONF_INSTANCE_NAME: "Kerkrade"}
    assert result["options"][CONF_SEARCH_TERMS] == "A76, Heerlen"
    assert result["options"][CONF_RADIUS_KM] == 10.0
    assert result["options"][CONF_INCLUDE_HISTORY] is False
    assert result["result"].version == 3


async def test_user_flow_requires_radius_or_terms(hass: HomeAssistant, home) -> None:
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        _user_input(**{CONF_RADIUS_KM: 0, CONF_SEARCH_TERMS: " , "}),
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "radius_or_terms"}


async def test_user_flow_rejects_blank_name(hass: HomeAssistant, home) -> None:
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _user_input(**{CONF_INSTANCE_NAME: "   "})
    )
    assert result["errors"] == {CONF_INSTANCE_NAME: "required"}


async def test_user_flow_rejects_short_interval(hass: HomeAssistant, home) -> None:
    result = await _start(hass)
    with pytest.raises(InvalidData):
        await hass.config_entries.flow.async_configure(
            result["flow_id"], _user_input(**{CONF_SCAN_INTERVAL: 300})
        )


async def test_user_flow_needs_a_home_location(hass: HomeAssistant) -> None:
    await hass.config.async_update(latitude=0, longitude=0)
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _user_input()
    )
    assert result["errors"] == {CONF_USE_HOME: "no_home_location"}
    with patch("custom_components.ndw_verkeer.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            _user_input(
                **{
                    CONF_USE_HOME: False,
                    CONF_LOCATION: {"latitude": 50.88, "longitude": 5.98},
                }
            ),
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_duplicate_name_aborts(hass: HomeAssistant, home) -> None:
    make_entry().add_to_hass(hass)
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _user_input()
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_options_flow(hass: HomeAssistant, home) -> None:
    entry = make_entry()
    entry.add_to_hass(hass)
    with patch("custom_components.ndw_verkeer.async_setup_entry", return_value=True):
        result = await hass.config_entries.options.async_init(entry.entry_id)
        assert result["type"] is FlowResultType.FORM
        bad = await hass.config_entries.options.async_configure(
            result["flow_id"], options(**{CONF_RADIUS_KM: 0, CONF_SEARCH_TERMS: ""})
        )
        assert bad["errors"] == {"base": "radius_or_terms"}
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], options(**{CONF_RADIUS_KM: 5, CONF_SEARCH_TERMS: "A76"})
        )
        await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_RADIUS_KM] == 5.0
    assert entry.options[CONF_SEARCH_TERMS] == "A76"
    assert entry.options[CONF_INCLUDE_HISTORY] is True


async def test_options_flow_history_toggle(hass: HomeAssistant, home) -> None:
    """Existing entries default history to on; new entries default it to off."""
    existing = make_entry()
    existing.add_to_hass(hass)
    assert CONF_INCLUDE_HISTORY not in existing.options
    with patch("custom_components.ndw_verkeer.async_setup_entry", return_value=True):
        form = await hass.config_entries.options.async_init(existing.entry_id)
        history_key = next(
            k for k in form["data_schema"].schema if k.schema == CONF_INCLUDE_HISTORY
        )
        assert history_key.default() is True
        result = await hass.config_entries.options.async_configure(
            form["flow_id"], options(**{CONF_INCLUDE_HISTORY: False})
        )
        await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert existing.options[CONF_INCLUDE_HISTORY] is False

    new_entry = make_entry(**{CONF_INCLUDE_HISTORY: False})
    new_entry.add_to_hass(hass)
    with patch("custom_components.ndw_verkeer.async_setup_entry", return_value=True):
        form = await hass.config_entries.options.async_init(new_entry.entry_id)
        history_key = next(
            k for k in form["data_schema"].schema if k.schema == CONF_INCLUDE_HISTORY
        )
        assert history_key.default() is False
        result = await hass.config_entries.options.async_configure(
            form["flow_id"], options(**{CONF_INCLUDE_HISTORY: True})
        )
        await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert new_entry.options[CONF_INCLUDE_HISTORY] is True
