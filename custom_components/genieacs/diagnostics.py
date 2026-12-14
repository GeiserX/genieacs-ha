"""Diagnostics support for GenieACS."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntry

from . import GenieAcsConfigEntry
from .const import DOMAIN

TO_REDACT: set[str] = {
    CONF_USERNAME,
    CONF_PASSWORD,
    "Authorization",
    "Password",
    "PreSharedKey",
    "KeyPassphrase",
    "X_HW_KeyPassphrase",
    "ConnectionRequestPassword",
    "ConnectionRequestUsername",
    "STUNPassword",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: GenieAcsConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a GenieACS config entry."""
    coordinator = entry.runtime_data
    devices_summary = {
        device_id: {k: v for k, v in data.items() if k != "raw"}
        for device_id, data in coordinator.data.items()
    }
    return {
        "entry": {
            "data": async_redact_data(dict(entry.data), TO_REDACT),
            "options": dict(entry.options),
        },
        "coordinator": {
            "last_update_success": coordinator.last_update_success,
            "device_count": len(coordinator.data),
            "online_threshold": coordinator.online_threshold,
        },
        "devices": async_redact_data(devices_summary, TO_REDACT),
    }


async def async_get_device_diagnostics(
    hass: HomeAssistant, entry: GenieAcsConfigEntry, device: DeviceEntry
) -> dict[str, Any]:
    """Return diagnostics for a single GenieACS CPE device."""
    coordinator = entry.runtime_data
    device_id = next(
        (ident[1] for ident in device.identifiers if ident[0] == DOMAIN),
        None,
    )
    device_data = coordinator.data.get(device_id) if device_id else None
    return {
        "device_id": device_id,
        "data": async_redact_data(device_data or {}, TO_REDACT),
    }
