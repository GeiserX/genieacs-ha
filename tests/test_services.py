"""Tests for GenieACS domain services."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.exceptions import HomeAssistantError

from custom_components.genieacs.api import GenieAcsConnectionError
from custom_components.genieacs.const import (
    ATTR_DEVICE_ID,
    ATTR_OBJECT_NAME,
    ATTR_PARAMETER_NAME,
    ATTR_PARAMETER_TYPE,
    ATTR_PARAMETER_VALUE,
    SERVICE_REFRESH_OBJECT,
    SERVICE_SET_PARAMETER,
)
from custom_components.genieacs.services import (
    async_setup_services,
    async_unload_services,
)

from .conftest import MOCK_DEVICE_NORMALIZED, make_coordinator


def _make_hass_with_services(coordinator: Any) -> tuple[MagicMock, dict[str, Any]]:
    """Build a mock hass that captures registered service handlers."""
    handlers: dict[str, Any] = {}
    hass = MagicMock()
    hass.services.has_service = MagicMock(side_effect=lambda d, s: s in handlers)

    def _register(domain: str, service: str, handler: Any, schema: Any = None) -> None:
        handlers[service] = handler

    def _remove(domain: str, service: str) -> None:
        handlers.pop(service, None)

    hass.services.async_register = MagicMock(side_effect=_register)
    hass.services.async_remove = MagicMock(side_effect=_remove)

    entry = MagicMock()
    entry.runtime_data = coordinator
    hass.config_entries.async_entries = MagicMock(return_value=[entry])
    return hass, handlers


@pytest.mark.asyncio
async def test_setup_and_unload_services() -> None:
    """Services register once and unregister cleanly."""
    coordinator = make_coordinator()
    hass, handlers = _make_hass_with_services(coordinator)

    await async_setup_services(hass)
    assert SERVICE_REFRESH_OBJECT in handlers
    assert SERVICE_SET_PARAMETER in handlers

    # Second call is a no-op
    await async_setup_services(hass)
    assert hass.services.async_register.call_count == 2

    await async_unload_services(hass)
    assert handlers == {}


@pytest.mark.asyncio
async def test_refresh_object_service_calls_client() -> None:
    """refresh_object service calls client.async_refresh_object and refreshes coordinator."""
    client = MagicMock()
    client.async_refresh_object = AsyncMock()
    client.nbi_url = "http://acs:7557"
    coordinator = make_coordinator(client=client)
    coordinator.async_request_refresh = AsyncMock()

    hass, handlers = _make_hass_with_services(coordinator)
    await async_setup_services(hass)

    call = MagicMock()
    call.data = {
        ATTR_DEVICE_ID: MOCK_DEVICE_NORMALIZED["device_id"],
        ATTR_OBJECT_NAME: "Device.WANDevice",
    }
    await handlers[SERVICE_REFRESH_OBJECT](call)

    client.async_refresh_object.assert_awaited_once_with(
        MOCK_DEVICE_NORMALIZED["device_id"], "Device.WANDevice"
    )
    coordinator.async_request_refresh.assert_awaited_once()


@pytest.mark.asyncio
async def test_set_parameter_service_calls_client() -> None:
    """set_parameter service calls client.async_set_parameter and refreshes coordinator."""
    client = MagicMock()
    client.async_set_parameter = AsyncMock()
    client.nbi_url = "http://acs:7557"
    coordinator = make_coordinator(client=client)
    coordinator.async_request_refresh = AsyncMock()

    hass, handlers = _make_hass_with_services(coordinator)
    await async_setup_services(hass)

    call = MagicMock()
    call.data = {
        ATTR_DEVICE_ID: MOCK_DEVICE_NORMALIZED["device_id"],
        ATTR_PARAMETER_NAME: "Device.ManagementServer.PeriodicInformInterval",
        ATTR_PARAMETER_VALUE: 300,
        ATTR_PARAMETER_TYPE: "xsd:unsignedInt",
    }
    await handlers[SERVICE_SET_PARAMETER](call)

    client.async_set_parameter.assert_awaited_once_with(
        MOCK_DEVICE_NORMALIZED["device_id"],
        "Device.ManagementServer.PeriodicInformInterval",
        300,
        "xsd:unsignedInt",
    )
    coordinator.async_request_refresh.assert_awaited_once()


@pytest.mark.asyncio
async def test_service_wraps_api_error() -> None:
    """API errors in services are wrapped as HomeAssistantError."""
    client = MagicMock()
    client.async_refresh_object = AsyncMock(side_effect=GenieAcsConnectionError("down"))
    client.nbi_url = "http://acs:7557"
    coordinator = make_coordinator(client=client)

    hass, handlers = _make_hass_with_services(coordinator)
    await async_setup_services(hass)

    call = MagicMock()
    call.data = {
        ATTR_DEVICE_ID: MOCK_DEVICE_NORMALIZED["device_id"],
        ATTR_OBJECT_NAME: "Device.DeviceInfo",
    }
    with pytest.raises(HomeAssistantError, match="Failed to refresh"):
        await handlers[SERVICE_REFRESH_OBJECT](call)


@pytest.mark.asyncio
async def test_service_unknown_device_with_multiple_entries_raises() -> None:
    """When multiple entries exist and none owns device_id, HomeAssistantError is raised."""
    coord1 = make_coordinator(devices={"dev1": MOCK_DEVICE_NORMALIZED})
    coord2 = make_coordinator(devices={"dev2": MOCK_DEVICE_NORMALIZED})
    hass, handlers = _make_hass_with_services(coord1)
    entry1 = MagicMock(runtime_data=coord1)
    entry2 = MagicMock(runtime_data=coord2)
    hass.config_entries.async_entries = MagicMock(return_value=[entry1, entry2])
    await async_setup_services(hass)

    call = MagicMock()
    call.data = {ATTR_DEVICE_ID: "missing-dev", ATTR_OBJECT_NAME: "Device.DeviceInfo"}
    with pytest.raises(HomeAssistantError, match="was not found"):
        await handlers[SERVICE_REFRESH_OBJECT](call)
