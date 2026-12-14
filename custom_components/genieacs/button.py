"""Button platform for GenieACS."""

from __future__ import annotations

import logging
from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from typing import Any

from homeassistant.components.button import (
    ButtonDeviceClass,
    ButtonEntity,
    ButtonEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import GenieAcsConfigEntry
from .api import GenieAcsApiClient, GenieAcsError
from .coordinator import GenieAcsCoordinator
from .entity import GenieAcsEntity

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True, kw_only=True)
class GenieAcsButtonDescription(ButtonEntityDescription):
    """Describe a GenieACS button entity."""

    press_fn: Callable[
        [GenieAcsApiClient, str, dict[str, Any]], Coroutine[Any, Any, None]
    ]


BUTTON_DESCRIPTIONS: tuple[GenieAcsButtonDescription, ...] = (
    GenieAcsButtonDescription(
        key="reboot",
        translation_key="reboot",
        device_class=ButtonDeviceClass.RESTART,
        icon="mdi:restart",
        press_fn=lambda client, did, _data: client.async_reboot_device(did),
    ),
    GenieAcsButtonDescription(
        key="refresh",
        translation_key="refresh",
        icon="mdi:refresh",
        entity_category=EntityCategory.DIAGNOSTIC,
        press_fn=lambda client, did, data: client.async_refresh_device(
            did, data.get("root")
        ),
    ),
    GenieAcsButtonDescription(
        key="summon",
        translation_key="summon",
        icon="mdi:bell-ring-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
        press_fn=lambda client, did, data: client.async_summon_device(
            did, data.get("root")
        ),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GenieAcsConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up GenieACS buttons from a config entry with dynamic discovery."""
    coordinator: GenieAcsCoordinator = entry.runtime_data
    known_devices: set[str] = set()

    @callback
    def _async_add_new_devices() -> None:
        new_ids = set(coordinator.data) - known_devices
        if not new_ids:
            return
        known_devices.update(new_ids)
        entities = [
            GenieAcsButton(coordinator, device_id, description)
            for device_id in sorted(new_ids)
            for description in BUTTON_DESCRIPTIONS
        ]
        async_add_entities(entities)

    _async_add_new_devices()
    entry.async_on_unload(coordinator.async_add_listener(_async_add_new_devices))


class GenieAcsButton(GenieAcsEntity, ButtonEntity):
    """A button that triggers an action on a GenieACS device."""

    entity_description: GenieAcsButtonDescription

    def __init__(
        self,
        coordinator: GenieAcsCoordinator,
        device_id: str,
        description: GenieAcsButtonDescription,
    ) -> None:
        """Initialize the button."""
        super().__init__(coordinator, device_id)
        self.entity_description = description
        self._attr_unique_id = f"{device_id}_{description.key}"

    async def async_press(self) -> None:
        """Handle the button press."""
        try:
            await self.entity_description.press_fn(
                self.coordinator.client, self._device_id, self.device_data or {}
            )
        except GenieAcsError as err:
            raise HomeAssistantError(
                f"Failed to execute '{self.entity_description.key}' on '{self._device_id}': {err}"
            ) from err
        await self.coordinator.async_request_refresh()
