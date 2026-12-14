"""Tests for the GenieACS integration __init__ module."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.genieacs import (
    PLATFORMS,
    _async_update_listener,
    async_setup_entry,
    async_unload_entry,
)
from custom_components.genieacs.const import CONF_NBI_URL, CONF_VERIFY_SSL

from .conftest import MOCK_DEVICE_NORMALIZED


def test_platforms_list() -> None:
    """Test the PLATFORMS list contains expected platforms."""
    assert "binary_sensor" in PLATFORMS
    assert "button" in PLATFORMS
    assert "sensor" in PLATFORMS
    assert len(PLATFORMS) == 3


@pytest.mark.asyncio
async def test_async_setup_entry_success() -> None:
    """Test successful setup of a config entry."""
    mock_session = MagicMock()

    mock_client = MagicMock()
    mock_client.async_get_devices = AsyncMock(return_value=[MOCK_DEVICE_NORMALIZED])
    mock_client.nbi_url = "http://genieacs:7557"

    hass = MagicMock()
    hass.config_entries = MagicMock()
    hass.config_entries.async_forward_entry_setups = AsyncMock()
    hass.services = MagicMock()
    hass.services.has_service = MagicMock(return_value=False)

    entry = MagicMock()
    entry.data = {
        CONF_NBI_URL: "https://genieacs:7557",
        "username": "admin",
        "password": "secret",
        CONF_VERIFY_SSL: False,
    }
    entry.options = {}
    entry.runtime_data = None

    with (
        patch(
            "custom_components.genieacs.async_get_clientsession",
            return_value=mock_session,
        ) as mock_get_session,
        patch(
            "custom_components.genieacs.GenieAcsApiClient",
            return_value=mock_client,
        ),
        patch(
            "custom_components.genieacs.GenieAcsCoordinator",
        ) as mock_coord_cls,
        patch(
            "custom_components.genieacs.async_setup_services",
            new=AsyncMock(),
        ) as mock_setup_services,
    ):
        mock_coordinator = MagicMock()
        mock_coordinator.async_config_entry_first_refresh = AsyncMock()
        mock_coord_cls.return_value = mock_coordinator

        result = await async_setup_entry(hass, entry)

    assert result is True
    mock_get_session.assert_called_once_with(hass, verify_ssl=False)
    mock_coordinator.async_config_entry_first_refresh.assert_awaited_once()
    hass.config_entries.async_forward_entry_setups.assert_awaited_once_with(
        entry, PLATFORMS
    )
    mock_setup_services.assert_awaited_once_with(hass)
    assert entry.runtime_data is mock_coordinator


@pytest.mark.asyncio
async def test_async_setup_entry_no_auth() -> None:
    """Test setup when no credentials are provided."""
    mock_session = MagicMock()

    mock_client = MagicMock()
    mock_client.async_get_devices = AsyncMock(return_value=[])
    mock_client.nbi_url = "http://genieacs:7557"

    hass = MagicMock()
    hass.config_entries = MagicMock()
    hass.config_entries.async_forward_entry_setups = AsyncMock()

    entry = MagicMock()
    entry.data = {CONF_NBI_URL: "http://genieacs:7557"}
    entry.options = {}
    entry.runtime_data = None

    with (
        patch(
            "custom_components.genieacs.async_get_clientsession",
            return_value=mock_session,
        ) as mock_get_session,
        patch(
            "custom_components.genieacs.GenieAcsApiClient",
            return_value=mock_client,
        ) as mock_client_cls,
        patch(
            "custom_components.genieacs.GenieAcsCoordinator",
        ) as mock_coord_cls,
        patch(
            "custom_components.genieacs.async_setup_services",
            new=AsyncMock(),
        ),
    ):
        mock_coordinator = MagicMock()
        mock_coordinator.async_config_entry_first_refresh = AsyncMock()
        mock_coord_cls.return_value = mock_coordinator

        result = await async_setup_entry(hass, entry)

    assert result is True
    mock_get_session.assert_called_once_with(hass, verify_ssl=True)
    call_kwargs = mock_client_cls.call_args
    assert call_kwargs.kwargs.get("username") is None


@pytest.mark.asyncio
async def test_async_update_listener_reloads_entry() -> None:
    """Test options update listener triggers config entry reload."""
    hass = MagicMock()
    hass.config_entries.async_reload = AsyncMock()
    entry = MagicMock()
    entry.entry_id = "entry-1"

    await _async_update_listener(hass, entry)
    hass.config_entries.async_reload.assert_awaited_once_with("entry-1")


@pytest.mark.asyncio
async def test_async_unload_entry_unloads_services_when_last() -> None:
    """Test unloading the last config entry removes domain services."""
    hass = MagicMock()
    hass.config_entries = MagicMock()
    hass.config_entries.async_unload_platforms = AsyncMock(return_value=True)
    entry = MagicMock()
    entry.entry_id = "entry-1"
    hass.config_entries.async_entries = MagicMock(return_value=[entry])

    with patch(
        "custom_components.genieacs.async_unload_services",
        new=AsyncMock(),
    ) as mock_unload_services:
        result = await async_unload_entry(hass, entry)

    assert result is True
    hass.config_entries.async_unload_platforms.assert_awaited_once_with(
        entry, PLATFORMS
    )
    mock_unload_services.assert_awaited_once_with(hass)


@pytest.mark.asyncio
async def test_async_unload_entry_keeps_services_if_another_entry_exists() -> None:
    """Test unloading one entry keeps services when another entry remains."""
    hass = MagicMock()
    hass.config_entries = MagicMock()
    hass.config_entries.async_unload_platforms = AsyncMock(return_value=True)
    entry1 = MagicMock(entry_id="entry-1")
    entry2 = MagicMock(entry_id="entry-2")
    hass.config_entries.async_entries = MagicMock(return_value=[entry1, entry2])

    with patch(
        "custom_components.genieacs.async_unload_services",
        new=AsyncMock(),
    ) as mock_unload_services:
        result = await async_unload_entry(hass, entry1)

    assert result is True
    mock_unload_services.assert_not_awaited()


@pytest.mark.asyncio
async def test_async_unload_entry_failure() -> None:
    """Test unload returns False when platform unloading fails."""
    hass = MagicMock()
    hass.config_entries = MagicMock()
    hass.config_entries.async_unload_platforms = AsyncMock(return_value=False)

    entry = MagicMock()

    result = await async_unload_entry(hass, entry)
    assert result is False
