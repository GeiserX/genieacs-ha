"""Tests for GenieACS button platform."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.exceptions import HomeAssistantError

from custom_components.genieacs.api import GenieAcsConnectionError
from custom_components.genieacs.button import (
    BUTTON_DESCRIPTIONS,
    GenieAcsButton,
    async_setup_entry,
)

from .conftest import MOCK_DEVICE_NORMALIZED, make_coordinator

DESCRIPTIONS_BY_KEY = {d.key: d for d in BUTTON_DESCRIPTIONS}


def test_button_descriptions() -> None:
    """Test reboot, refresh, and summon button descriptions."""
    assert [d.key for d in BUTTON_DESCRIPTIONS] == ["reboot", "refresh", "summon"]
    assert DESCRIPTIONS_BY_KEY["reboot"].icon == "mdi:restart"
    assert DESCRIPTIONS_BY_KEY["refresh"].icon == "mdi:refresh"
    assert DESCRIPTIONS_BY_KEY["summon"].icon == "mdi:bell-ring-outline"


def test_button_unique_ids() -> None:
    """Test unique_id composition."""
    coordinator = make_coordinator()
    assert GenieAcsButton(coordinator, "d1", DESCRIPTIONS_BY_KEY["reboot"])._attr_unique_id == "d1_reboot"
    assert GenieAcsButton(coordinator, "d1", DESCRIPTIONS_BY_KEY["refresh"])._attr_unique_id == "d1_refresh"
    assert GenieAcsButton(coordinator, "d1", DESCRIPTIONS_BY_KEY["summon"])._attr_unique_id == "d1_summon"


@pytest.mark.asyncio
async def test_reboot_press_calls_api() -> None:
    """Test pressing reboot calls async_reboot_device."""
    client = MagicMock()
    client.async_reboot_device = AsyncMock()
    client.nbi_url = "http://x:7557"

    coordinator = make_coordinator(client=client)
    coordinator.async_request_refresh = AsyncMock()

    button = GenieAcsButton(coordinator, "dev-123", DESCRIPTIONS_BY_KEY["reboot"])
    await button.async_press()

    client.async_reboot_device.assert_awaited_once_with("dev-123")
    coordinator.async_request_refresh.assert_awaited_once()


@pytest.mark.asyncio
async def test_refresh_press_passes_device_root() -> None:
    """Pressing refresh passes the root from the coordinator's device data."""
    client = MagicMock()
    client.async_refresh_device = AsyncMock()
    client.nbi_url = "http://x:7557"

    coordinator = make_coordinator(client=client)
    coordinator.async_request_refresh = AsyncMock()

    button = GenieAcsButton(
        coordinator, "001122-TestRouter-AABBCC", DESCRIPTIONS_BY_KEY["refresh"]
    )
    await button.async_press()

    client.async_refresh_device.assert_awaited_once_with(
        "001122-TestRouter-AABBCC", "Device"
    )
    coordinator.async_request_refresh.assert_awaited_once()


@pytest.mark.asyncio
async def test_summon_press_calls_api() -> None:
    """Pressing summon calls async_summon_device with device root."""
    client = MagicMock()
    client.async_summon_device = AsyncMock()
    client.nbi_url = "http://x:7557"

    coordinator = make_coordinator(client=client)
    coordinator.async_request_refresh = AsyncMock()

    button = GenieAcsButton(
        coordinator, "001122-TestRouter-AABBCC", DESCRIPTIONS_BY_KEY["summon"]
    )
    await button.async_press()

    client.async_summon_device.assert_awaited_once_with(
        "001122-TestRouter-AABBCC", "Device"
    )
    coordinator.async_request_refresh.assert_awaited_once()


@pytest.mark.asyncio
async def test_button_press_wraps_api_error_as_home_assistant_error() -> None:
    """GenieAcsError during button press is surfaced as HomeAssistantError."""
    client = MagicMock()
    client.async_reboot_device = AsyncMock(side_effect=GenieAcsConnectionError("down"))
    client.nbi_url = "http://x:7557"

    coordinator = make_coordinator(client=client)
    coordinator.async_request_refresh = AsyncMock()

    button = GenieAcsButton(coordinator, "dev-123", DESCRIPTIONS_BY_KEY["reboot"])
    with pytest.raises(HomeAssistantError, match="Failed to execute 'reboot'"):
        await button.async_press()


@pytest.mark.asyncio
async def test_async_setup_entry_creates_and_discovers_buttons() -> None:
    """Test setup creates 3 buttons per device and dynamically adds new devices."""
    coordinator = make_coordinator(devices={"dev1": MOCK_DEVICE_NORMALIZED})

    entry = MagicMock()
    entry.runtime_data = coordinator

    added: list[GenieAcsButton] = []
    hass = MagicMock()
    await async_setup_entry(hass, entry, added.extend)

    assert len(added) == 3
    keys = {b._attr_unique_id.split("_", 1)[1] for b in added if b._attr_unique_id}
    assert keys == {"reboot", "refresh", "summon"}

    coordinator.data["dev2"] = {**MOCK_DEVICE_NORMALIZED, "device_id": "dev2"}
    coordinator.async_update_listeners()
    assert len(added) == 6
