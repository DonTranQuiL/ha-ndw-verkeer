"""Sensors for NDW Verkeer."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import NDWConfigEntry, NDWVerkeerCoordinator, filter_planned_horizon
from .entity import NDWEntity

PARALLEL_UPDATES = 0

# Big lists stay out of the recorder database.
_BIG_ATTRIBUTES = frozenset({"items", "history", "incidents", "feeds"})


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NDWConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the sensors."""
    coordinator = entry.runtime_data
    entities: list[SensorEntity] = [
        NDWMainSensor(coordinator),
        NDWActiveSensor(coordinator),
        NDWStatusSensor(coordinator),
        NDWLastUpdateSensor(coordinator),
        NDWErrorCountSensor(coordinator),
    ]
    if coordinator.include_incidents:
        entities.append(NDWIncidentSensor(coordinator))
    async_add_entities(entities)


class NDWMainSensor(NDWEntity, SensorEntity):
    """Master sensor: state = type of the first item (1.0.x compatible).

    ``items`` holds the full filtered list for the dashboard card, unless the
    optional ``planned_horizon_days`` option hides far-future planned works.
    """

    _attr_name = None
    _attr_translation_key = "situations"
    _unrecorded_attributes = _BIG_ATTRIBUTES

    def __init__(self, coordinator: NDWVerkeerCoordinator) -> None:
        # Unique id kept from 1.0.x so the entity id does not change.
        super().__init__(coordinator, "latest_hinder")

    @property
    def native_value(self) -> str:
        items = self.coordinator.data.items
        return items[0].get("type", "Hinder gevonden") if items else "Geen meldingen"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        items = data.items
        attrs: dict[str, Any] = {
            "count": len(items),
            "active_count": sum(1 for i in items if i.get("active")),
            "near_count": sum(1 for i in items if i.get("near")),
            "radius_km": self.coordinator.radius_km
            if self.coordinator.home is not None
            else 0,
            # Optional horizon (default 0 = unlimited). Only this attribute is
            # shortened; the counts above and the state stay on the full list.
            "items": filter_planned_horizon(
                items, self.coordinator.planned_horizon_days, dt_util.utcnow()
            ),
            "incidents": data.incidents,
            # For the Lovelace card: where "home" is, what counts as nearby
            # and how the last check of every feed went.
            "near_km": self.coordinator.near_km,
            "status": data.status,
            "last_success": self.coordinator.last_success.isoformat()
            if self.coordinator.last_success
            else None,
            "feeds": self.coordinator.feed_summary(),
        }
        if self.coordinator.include_history:
            # 1.0.x: remaining matches after the first one (deprecated).
            attrs["history"] = items[1:]
        if self.coordinator.home is not None:
            attrs["home_latitude"], attrs["home_longitude"] = self.coordinator.home
        if items:
            latest = items[0]
            for key in ("id", "type", "start", "end", "description", "location"):
                attrs[key] = latest.get(key, "")
            attrs["municipality"] = latest.get("municipality", "")
        return attrs


class NDWActiveSensor(NDWEntity, SensorEntity):
    """Number of situations that are active right now."""

    _attr_translation_key = "active"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: NDWVerkeerCoordinator) -> None:
        super().__init__(coordinator, "active")

    @property
    def native_value(self) -> int:
        return sum(1 for i in self.coordinator.data.items if i.get("active"))


class NDWIncidentSensor(NDWEntity, SensorEntity):
    """Live incidents (accidents, broken-down vehicles, jams) in the area."""

    _attr_translation_key = "incidents"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset({"items"})

    def __init__(self, coordinator: NDWVerkeerCoordinator) -> None:
        super().__init__(coordinator, "incidents")

    @property
    def native_value(self) -> int:
        return len(self.coordinator.data.incidents)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        incidents = self.coordinator.data.incidents
        attrs: dict[str, Any] = {"items": incidents}
        if incidents:
            nearest = incidents[0]
            attrs["nearest_location"] = nearest.get("location", "")
            attrs["nearest_distance_km"] = nearest.get("distance_km")
        return attrs


class _DiagnosticSensor(NDWEntity, SensorEntity):
    """Diagnostics stay available when updates fail, so the failure shows."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def available(self) -> bool:
        return True


class NDWStatusSensor(_DiagnosticSensor):
    """ok / partial / error for the last update round."""

    _attr_translation_key = "last_update_status"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["ok", "partial", "error"]
    _unrecorded_attributes = frozenset({"feeds"})

    def __init__(self, coordinator: NDWVerkeerCoordinator) -> None:
        super().__init__(coordinator, "diag_last_update_status")

    @property
    def native_value(self) -> str:
        if not self.coordinator.last_update_success:
            return "error"
        return self.coordinator.data.status if self.coordinator.data else "error"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs: dict[str, Any] = {
            f"feed_{key}": state.last_error or state.last_status
            for key, state in self.coordinator.feeds.items()
        }
        attrs["feeds"] = self.coordinator.feed_summary()
        return attrs


class NDWLastUpdateSensor(_DiagnosticSensor):
    """Time of the last update round in which NDW answered."""

    _attr_translation_key = "last_update_time"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator: NDWVerkeerCoordinator) -> None:
        super().__init__(coordinator, "diag_last_update_time")

    @property
    def native_value(self) -> datetime | None:
        return self.coordinator.last_success


class NDWErrorCountSensor(_DiagnosticSensor):
    """Consecutive update rounds with at least one failed feed."""

    _attr_translation_key = "error_count"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: NDWVerkeerCoordinator) -> None:
        super().__init__(coordinator, "diag_error_count")

    @property
    def native_value(self) -> int:
        return self.coordinator.error_count
