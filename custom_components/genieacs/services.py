"""Services for the GenieACS integration."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError

from .api import GenieAcsError
from .const import (
    ATTR_DEVICE_ID,
    ATTR_OBJECT_NAME,
    ATTR_PARAMETER_NAME,
    ATTR_PARAMETER_TYPE,
    ATTR_PARAMETER_VALUE,
    DOMAIN,
    SERVICE_REFRESH_OBJECT,
    SERVICE_SET_PARAMETER,
)

if TYPE_CHECKING:
    from .coordinator import GenieAcsCoordinator

_LOGGER = logging.getLogger(__name__)

SERVICE_REFRESH_OBJECT_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_DEVICE_ID): str,
        vol.Required(ATTR_OBJECT_NAME): str,
    }
)

SERVICE_SET_PARAMETER_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_DEVICE_ID): str,
        vol.Required(ATTR_PARAMETER_NAME): str,
        vol.Required(ATTR_PARAMETER_VALUE): vol.Any(str, int, float, bool),
        vol.Optional(ATTR_PARAMETER_TYPE, default="xsd:string"): str,
    }
)


def _find_coordinator_for_device(
    hass: HomeAssistant, device_id: str
) -> GenieAcsCoordinator:
    """Find the loaded GenieACS coordinator managing a given device_id."""
    entries = hass.config_entries.async_entries(DOMAIN)
    fallback: GenieAcsCoordinator | None = None
    for entry in entries:
        coordinator: GenieAcsCoordinator | None = getattr(entry, "runtime_data", None)
        if coordinator is None:
            continue
        if device_id in coordinator.data:
            return coordinator
        if fallback is None:
            fallback = coordinator
    if fallback is not None and len(entries) == 1:
        return fallback
    raise HomeAssistantError(f"GenieACS device '{device_id}' was not found")


async def async_setup_services(hass: HomeAssistant) -> None:
    """Register GenieACS domain services."""
    if hass.services.has_service(DOMAIN, SERVICE_REFRESH_OBJECT):
        return

    async def handle_refresh_object(call: ServiceCall) -> None:
        device_id: str = call.data[ATTR_DEVICE_ID]
        object_name: str = call.data[ATTR_OBJECT_NAME]
        coordinator = _find_coordinator_for_device(hass, device_id)
        try:
            await coordinator.client.async_refresh_object(device_id, object_name)
        except GenieAcsError as err:
            raise HomeAssistantError(
                f"Failed to refresh '{object_name}' on '{device_id}': {err}"
            ) from err
        await coordinator.async_request_refresh()

    async def handle_set_parameter(call: ServiceCall) -> None:
        device_id: str = call.data[ATTR_DEVICE_ID]
        param_name: str = call.data[ATTR_PARAMETER_NAME]
        param_value: Any = call.data[ATTR_PARAMETER_VALUE]
        param_type: str = call.data[ATTR_PARAMETER_TYPE]
        coordinator = _find_coordinator_for_device(hass, device_id)
        try:
            await coordinator.client.async_set_parameter(
                device_id, param_name, param_value, param_type
            )
        except GenieAcsError as err:
            raise HomeAssistantError(
                f"Failed to set '{param_name}' on '{device_id}': {err}"
            ) from err
        await coordinator.async_request_refresh()

    hass.services.async_register(
        DOMAIN,
        SERVICE_REFRESH_OBJECT,
        handle_refresh_object,
        schema=SERVICE_REFRESH_OBJECT_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_PARAMETER,
        handle_set_parameter,
        schema=SERVICE_SET_PARAMETER_SCHEMA,
    )


async def async_unload_services(hass: HomeAssistant) -> None:
    """Remove GenieACS domain services when no config entries remain."""
    if hass.services.has_service(DOMAIN, SERVICE_REFRESH_OBJECT):
        hass.services.async_remove(DOMAIN, SERVICE_REFRESH_OBJECT)
    if hass.services.has_service(DOMAIN, SERVICE_SET_PARAMETER):
        hass.services.async_remove(DOMAIN, SERVICE_SET_PARAMETER)
