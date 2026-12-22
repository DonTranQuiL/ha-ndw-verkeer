"""The NDW Verkeer integration."""

from __future__ import annotations

import logging
import os
from typing import Any

import voluptuous as vol
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .const import (
    CONF_INCLUDE_HISTORY,
    CONF_INCLUDE_INCIDENTS,
    CONF_INSTANCE_NAME,
    CONF_NEAR_KM,
    CONF_RADIUS_KM,
    CONF_SCAN_INTERVAL,
    CONF_SEARCH_TERMS,
    CONF_USE_HOME,
    DEFAULT_NEAR_KM,
    DEFAULT_RADIUS_KM,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    ENTRY_VERSION,
    LEGACY_PLACEHOLDER_TERMS,
    MAX_RADIUS_KM,
    PLATFORMS,
    normalize_scan_interval,
)
from .coordinator import NDWConfigEntry, NDWVerkeerCoordinator, async_get_vild

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
CARD_URL_BASE = f"/{DOMAIN}"
CARD_FILE = "ndw_verkeer-card.js"
ATTR_CONFIG_ENTRY_ID = "config_entry_id"
SERVICE_SCHEMA = vol.Schema({vol.Optional(ATTR_CONFIG_ENTRY_ID): cv.string})


def _legacy_files(hass: HomeAssistant, instance_name: str) -> list[str]:
    """Cache/debug files written by 1.0.x in the config folder root."""
    return [
        hass.config.path(f".ndw_verkeer_{instance_name}.json"),
        hass.config.path(f".ndw_verkeer_debug_{instance_name}.txt"),
    ]


def _remove_files(paths: list[str]) -> None:
    for path in paths:
        try:
            os.remove(path)
        except FileNotFoundError:
            pass
        except OSError as err:
            _LOGGER.warning("Could not remove %s: %s", path, err)


def _target_entries(hass: HomeAssistant, call: ServiceCall) -> list[NDWConfigEntry]:
    entries = [
        entry
        for entry in hass.config_entries.async_entries(DOMAIN)
        if entry.state is ConfigEntryState.LOADED
    ]
    if entry_id := call.data.get(ATTR_CONFIG_ENTRY_ID):
        entries = [entry for entry in entries if entry.entry_id == entry_id]
        if not entries:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="entry_not_loaded",
                translation_placeholders={"entry_id": entry_id},
            )
    return entries


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the bundled card and the actions once."""
    integration = await async_get_integration(hass, DOMAIN)
    www = os.path.join(os.path.dirname(__file__), "www")
    try:
        await hass.http.async_register_static_paths(
            [StaticPathConfig(CARD_URL_BASE, www, True)]
        )
        from homeassistant.components.frontend import add_extra_js_url

        # Version in the URL so browsers drop the old card after an update.
        add_extra_js_url(hass, f"{CARD_URL_BASE}/{CARD_FILE}?v={integration.version}")
    except Exception as err:
        _LOGGER.warning("Could not register the NDW Verkeer card: %s", err)

    async def handle_refresh(call: ServiceCall) -> None:
        for entry in _target_entries(hass, call):
            await entry.runtime_data.async_force_refresh()

    async def handle_clear_files(call: ServiceCall) -> None:
        for entry in _target_entries(hass, call):
            coordinator = entry.runtime_data
            await coordinator.async_clear_cache()
            await hass.async_add_executor_job(
                _remove_files, _legacy_files(hass, coordinator.instance_name)
            )
            await coordinator.async_force_refresh()

    hass.services.async_register(DOMAIN, "refresh", handle_refresh, SERVICE_SCHEMA)
    hass.services.async_register(
        DOMAIN, "clear_files", handle_clear_files, SERVICE_SCHEMA
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: NDWConfigEntry) -> bool:
    """Set up NDW Verkeer from a config entry."""
    vild = await async_get_vild(hass)
    coordinator = NDWVerkeerCoordinator(hass, entry, vild)
    await coordinator.async_load_cache()
    # Always revalidates: unchanged feeds answer 304 and the cached items are
    # reused, changed feeds are downloaded. Raises ConfigEntryNotReady when NDW
    # cannot be reached at all, so HA retries instead of showing stale data.
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: NDWConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


def _migrate_radius(old_version: int, old: dict[str, Any]) -> float:
    """Radius around the home zone.

    1.0.x had no radius. The first 1.1 beta set it to 0 when search terms
    existed, which turned migrated entries into a nationwide term search.
    Only a radius the user set explicitly in that beta is kept.
    """
    if old_version >= 2:
        try:
            radius = float(old.get(CONF_RADIUS_KM) or 0)
        except (TypeError, ValueError):
            radius = 0.0
        if 0 < radius <= MAX_RADIUS_KM:
            return radius
    return DEFAULT_RADIUS_KM


def _migrate_terms(raw: Any) -> str:
    """Drop the 1.0.x placeholder terms "Gemeente" and "wegnummer"."""
    return ", ".join(
        term.strip()
        for term in str(raw or "").split(",")
        if term.strip() and term.strip().lower() not in LEGACY_PLACEHOLDER_TERMS
    )


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Migrate older entries to version 3 (radius around home).

    v1 (1.0.x): search terms only, stored in data and/or options.
    v2 (1.1.0-beta.1 on this branch): radius 0 when terms existed.
    Both get the default radius of 10 km around the home zone. Search terms
    are kept (minus placeholders) as the fallback for situations without a
    location.
    """
    if entry.version > ENTRY_VERSION:
        return False
    if entry.version < ENTRY_VERSION:
        old_version = entry.version
        data = dict(entry.data)
        old = {**data, **entry.options}
        terms = _migrate_terms(old.get(CONF_SEARCH_TERMS))
        options = {
            key: value
            for key, value in entry.options.items()
            if key not in (CONF_INSTANCE_NAME,)
        }
        options.update(
            {
                CONF_SEARCH_TERMS: terms,
                CONF_SCAN_INTERVAL: normalize_scan_interval(
                    old.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
                ),
                CONF_RADIUS_KM: _migrate_radius(old_version, old),
            }
        )
        options.setdefault(CONF_NEAR_KM, DEFAULT_NEAR_KM)
        options.setdefault(CONF_USE_HOME, True)
        options.setdefault(CONF_INCLUDE_INCIDENTS, True)
        options.setdefault(CONF_INCLUDE_HISTORY, True)
        new_data = {CONF_INSTANCE_NAME: data.get(CONF_INSTANCE_NAME, entry.title)}
        hass.config_entries.async_update_entry(
            entry, data=new_data, options=options, version=ENTRY_VERSION
        )
        # The 1.0.x cache and debug files in /config are no longer used; the
        # feed state lives in .storage now.
        await hass.async_add_executor_job(
            _remove_files, _legacy_files(hass, new_data[CONF_INSTANCE_NAME])
        )
        _LOGGER.info(
            "Migrated NDW Verkeer entry %s from version %s to version %s",
            entry.title,
            old_version,
            ENTRY_VERSION,
        )
    return True
