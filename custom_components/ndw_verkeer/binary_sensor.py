"""Binary sensor: is there an active situation close to the location?"""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import NDWConfigEntry, NDWVerkeerCoordinator
from .entity import NDWEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NDWConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the binary sensor (only useful with a location)."""
    coordinator = entry.runtime_data
    if coordinator.home is not None:
        async_add_entities([NDWNearbySensor(coordinator)])


class NDWNearbySensor(NDWEntity, BinarySensorEntity):
    """On while a road work, closure or incident is active within near_km."""

    _attr_translation_key = "nearby"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator: NDWVerkeerCoordinator) -> None:
        super().__init__(coordinator, "nearby")

    def _nearby(self) -> list[dict[str, Any]]:
        data = self.coordinator.data
        return [
            item
            for item in [*data.incidents, *data.items]
            if item.get("near") and item.get("active")
        ]

    @property
    def is_on(self) -> bool:
        return bool(self._nearby())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        nearby = sorted(self._nearby(), key=lambda i: i.get("distance_km") or 0)
        return {
            "near_km": self.coordinator.near_km,
            "count": len(nearby),
            "locations": [
                f"{i.get('location') or i.get('municipality') or i['id']}"
                f" ({i.get('distance_km')} km)"
                for i in nearby[:10]
            ],
        }
