"""Diagnostics download for NDW Verkeer (replaces the 1.0.x debug file)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .const import CONF_LOCATION
from .coordinator import NDWConfigEntry

TO_REDACT = {CONF_LOCATION, "latitude", "longitude"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: NDWConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator = entry.runtime_data
    data = coordinator.data
    return {
        "options": async_redact_data(dict(entry.options), TO_REDACT),
        "home_known": coordinator.home is not None,
        "radius_km": coordinator.radius_km,
        "search_terms": coordinator.search_terms,
        "last_update_success": coordinator.last_update_success,
        "last_success": coordinator.last_success.isoformat()
        if coordinator.last_success
        else None,
        "error_count": coordinator.error_count,
        "feeds": {
            key: {
                "last_status": state.last_status,
                "last_error": state.last_error,
                "etag": state.etag,
                "last_modified": state.last_modified,
                "situations_seen": state.situations_seen,
                "items_kept": len(state.items or {}),
            }
            for key, state in coordinator.feeds.items()
        },
        "status": data.status if data else None,
        "count": len(data.items) if data else 0,
        "incidents": len(data.incidents) if data else 0,
        "sample": async_redact_data(data.items[:5], TO_REDACT) if data else [],
    }
