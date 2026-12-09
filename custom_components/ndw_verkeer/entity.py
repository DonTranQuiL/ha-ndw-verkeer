"""Base entity: every NDW Verkeer entity lives under one named device."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER
from .coordinator import NDWVerkeerCoordinator


class NDWEntity(CoordinatorEntity[NDWVerkeerCoordinator]):
    """Common device info and naming."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: NDWVerkeerCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"NDW Verkeer ({coordinator.instance_name})",
            manufacturer=MANUFACTURER,
            model="DATEX II open data",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://opendata.ndw.nu/",
        )
