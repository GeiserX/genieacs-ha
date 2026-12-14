"""Sensor platform for GenieACS."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    EntityCategory,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import GenieAcsConfigEntry
from .api import parse_last_inform
from .coordinator import GenieAcsCoordinator
from .entity import GenieAcsEntity

_LOGGER = logging.getLogger(__name__)


def _safe_int(value: Any) -> int | None:
    """Convert a value to int, returning None on failure."""
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(value)
    except (ValueError, TypeError):
        return None


MAX_TAGS_STATE_LENGTH = 255


def _format_tags(value: Any) -> str | None:
    """Format a list of GenieACS tags as a comma-separated string (<=255 chars)."""
    if not isinstance(value, list) or not value:
        return None
    cleaned = [str(tag) for tag in value if tag]
    if not cleaned:
        return None
    joined = ", ".join(cleaned)
    if len(joined) <= MAX_TAGS_STATE_LENGTH:
        return joined
    return joined[: MAX_TAGS_STATE_LENGTH - 3].rstrip(", ") + "..."


@dataclass(frozen=True, kw_only=True)
class GenieAcsSensorDescription(SensorEntityDescription):
    """Describe a GenieACS sensor entity."""

    value_fn: Callable[[dict[str, Any]], Any]


SENSOR_DESCRIPTIONS: tuple[GenieAcsSensorDescription, ...] = (
    GenieAcsSensorDescription(
        key="wan_ip",
        translation_key="wan_ip",
        icon="mdi:ip-network",
        value_fn=lambda d: d.get("wan_ip"),
    ),
    GenieAcsSensorDescription(
        key="uptime",
        translation_key="uptime",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        icon="mdi:timer-outline",
        value_fn=lambda d: _safe_int(d.get("uptime")),
    ),
    GenieAcsSensorDescription(
        key="firmware",
        translation_key="firmware",
        icon="mdi:cellphone-arrow-down",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.get("firmware"),
    ),
    GenieAcsSensorDescription(
        key="manufacturer",
        translation_key="manufacturer",
        icon="mdi:domain",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.get("manufacturer"),
    ),
    GenieAcsSensorDescription(
        key="model",
        translation_key="model",
        icon="mdi:router-wireless",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.get("model"),
    ),
    GenieAcsSensorDescription(
        key="serial",
        translation_key="serial",
        icon="mdi:identifier",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.get("serial"),
    ),
    GenieAcsSensorDescription(
        key="last_inform",
        translation_key="last_inform",
        device_class=SensorDeviceClass.TIMESTAMP,
        icon="mdi:clock-check-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: parse_last_inform(d.get("last_inform")),
    ),
    GenieAcsSensorDescription(
        key="hardware_version",
        translation_key="hardware_version",
        icon="mdi:chip",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.get("hardware_version"),
    ),
    GenieAcsSensorDescription(
        key="wifi_ssid",
        translation_key="wifi_ssid",
        icon="mdi:wifi",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.get("wifi_ssid"),
    ),
    GenieAcsSensorDescription(
        key="tags",
        translation_key="tags",
        icon="mdi:tag-multiple-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: _format_tags(d.get("tags")),
    ),
    GenieAcsSensorDescription(
        key="optical_rx_power",
        translation_key="optical_rx_power",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        icon="mdi:laser-pointer",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.get("optical_rx_power"),
    ),
    GenieAcsSensorDescription(
        key="optical_tx_power",
        translation_key="optical_tx_power",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        icon="mdi:laser-pointer",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.get("optical_tx_power"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GenieAcsConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up GenieACS sensors from a config entry with dynamic discovery."""
    coordinator: GenieAcsCoordinator = entry.runtime_data
    known_devices: set[str] = set()

    @callback
    def _async_add_new_devices() -> None:
        new_ids = set(coordinator.data) - known_devices
        if not new_ids:
            return
        known_devices.update(new_ids)
        entities = [
            GenieAcsSensor(coordinator, device_id, description)
            for device_id in sorted(new_ids)
            for description in SENSOR_DESCRIPTIONS
        ]
        async_add_entities(entities)

    _async_add_new_devices()
    entry.async_on_unload(coordinator.async_add_listener(_async_add_new_devices))


class GenieAcsSensor(GenieAcsEntity, SensorEntity):
    """A sensor that reads a value from a GenieACS device."""

    entity_description: GenieAcsSensorDescription

    def __init__(
        self,
        coordinator: GenieAcsCoordinator,
        device_id: str,
        description: GenieAcsSensorDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, device_id)
        self.entity_description = description
        self._attr_unique_id = f"{device_id}_{description.key}"

    @property
    def native_value(self) -> Any:
        """Return the sensor value."""
        data = self.device_data
        if data is None:
            return None
        return self.entity_description.value_fn(data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Expose the complete tag list as an attribute on the tags sensor."""
        if self.entity_description.key != "tags":
            return None
        data = self.device_data
        if data is None:
            return None
        tags = data.get("tags")
        if not isinstance(tags, list):
            return None
        return {"tags": [str(tag) for tag in tags if tag]}
