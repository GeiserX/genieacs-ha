"""Binary sensor platform for GenieACS."""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import GenieAcsConfigEntry
from .api import parse_last_inform
from .coordinator import GenieAcsCoordinator
from .entity import GenieAcsEntity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GenieAcsConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up GenieACS binary sensors from a config entry with dynamic discovery."""
    coordinator: GenieAcsCoordinator = entry.runtime_data
    known_devices: set[str] = set()

    @callback
    def _async_add_new_devices() -> None:
        new_ids = set(coordinator.data) - known_devices
        if not new_ids:
            return
        known_devices.update(new_ids)
        entities = [
            GenieAcsOnlineBinarySensor(coordinator, device_id)
            for device_id in sorted(new_ids)
        ]
        async_add_entities(entities)

    _async_add_new_devices()
    entry.async_on_unload(coordinator.async_add_listener(_async_add_new_devices))


class GenieAcsOnlineBinarySensor(GenieAcsEntity, BinarySensorEntity):
    """Binary sensor indicating whether a CPE device is online."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_translation_key = "online"

    def __init__(
        self,
        coordinator: GenieAcsCoordinator,
        device_id: str,
    ) -> None:
        """Initialize the binary sensor."""
        super().__init__(coordinator, device_id)
        self._attr_unique_id = f"{device_id}_online"

    @property
    def is_on(self) -> bool | None:
        """Return True if the device reported within the configured threshold."""
        data = self.device_data
        if data is None:
            return None
        informed_at = parse_last_inform(data.get("last_inform"))
        if informed_at is None:
            return False
        threshold = datetime.now(UTC) - timedelta(
            seconds=self.coordinator.online_threshold
        )
        return informed_at >= threshold
