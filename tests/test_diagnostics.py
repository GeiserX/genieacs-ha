"""Tests for GenieACS diagnostics."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceEntry

from custom_components.genieacs.const import CONF_NBI_URL, DOMAIN
from custom_components.genieacs.diagnostics import (
    async_get_config_entry_diagnostics,
    async_get_device_diagnostics,
)

from .conftest import MOCK_DEVICE_NORMALIZED, make_coordinator


@pytest.mark.asyncio
async def test_config_entry_diagnostics_redacts_credentials() -> None:
    """Config entry diagnostics redacts username and password."""
    coordinator = make_coordinator()
    entry = ConfigEntry(
        data={
            CONF_NBI_URL: "https://acs.example.com:7557",
            "username": "admin",
            "password": "super-secret-password",
        },
        options={"scan_interval": 30},
    )
    entry.runtime_data = coordinator

    diag = await async_get_config_entry_diagnostics(MagicMock(), entry)

    assert diag["entry"]["data"]["username"] == "**REDACTED**"
    assert diag["entry"]["data"]["password"] == "**REDACTED**"
    assert diag["entry"]["data"][CONF_NBI_URL] == "https://acs.example.com:7557"
    assert diag["entry"]["options"] == {"scan_interval": 30}
    assert diag["coordinator"]["device_count"] == 1
    assert diag["coordinator"]["last_update_success"] is True
    assert "raw" not in diag["devices"]["001122-TestRouter-AABBCC"]


@pytest.mark.asyncio
async def test_config_entry_diagnostics_redacts_url_credentials() -> None:
    """Config entry diagnostics strips credentials embedded in nbi_url."""
    coordinator = make_coordinator()
    entry = ConfigEntry(
        data={CONF_NBI_URL: "https://user:embedded-secret@acs.example.com:7557/nbi"},
    )
    entry.runtime_data = coordinator

    diag = await async_get_config_entry_diagnostics(MagicMock(), entry)

    assert "embedded-secret" not in diag["entry"]["data"][CONF_NBI_URL]
    assert diag["entry"]["data"][CONF_NBI_URL] == (
        "https://**REDACTED**@acs.example.com:7557/nbi"
    )


@pytest.mark.asyncio
async def test_device_diagnostics_redacts_sensitive_tr069_keys() -> None:
    """Device diagnostics returns device data with sensitive TR-069 keys redacted."""
    raw_with_secret = {
        **MOCK_DEVICE_NORMALIZED,
        "raw": {
            "_id": "001122-TestRouter-AABBCC",
            "Device": {
                "WiFi": {"Security": {"KeyPassphrase": {"_value": "my-wifi-pass"}}},
                "ManagementServer": {"ConnectionRequestPassword": {"_value": "cpe-pass"}},
                "WANDevice": {
                    "1": {
                        "WANConnectionDevice": {
                            "1": {
                                "WANPPPConnection": {
                                    "1": {"Username": {"_value": "ppp-login"}}
                                }
                            }
                        }
                    }
                },
            },
        },
    }
    coordinator = make_coordinator(
        devices={"001122-TestRouter-AABBCC": raw_with_secret}
    )
    entry = ConfigEntry(data={CONF_NBI_URL: "http://acs:7557"})
    entry.runtime_data = coordinator

    device = DeviceEntry(identifiers={(DOMAIN, "001122-TestRouter-AABBCC")})
    diag = await async_get_device_diagnostics(MagicMock(), entry, device)

    assert diag["device_id"] == "001122-TestRouter-AABBCC"
    wifi_sec = diag["data"]["raw"]["Device"]["WiFi"]["Security"]
    assert wifi_sec["KeyPassphrase"] == "**REDACTED**"
    mgmt = diag["data"]["raw"]["Device"]["ManagementServer"]
    assert mgmt["ConnectionRequestPassword"] == "**REDACTED**"
    ppp = diag["data"]["raw"]["Device"]["WANDevice"]["1"]["WANConnectionDevice"]["1"][
        "WANPPPConnection"
    ]["1"]
    assert ppp["Username"] == "**REDACTED**"


@pytest.mark.asyncio
async def test_device_diagnostics_unknown_device() -> None:
    """Device diagnostics returns empty data when device identifier is unknown."""
    coordinator = make_coordinator(devices={})
    entry = ConfigEntry(data={CONF_NBI_URL: "http://acs:7557"})
    entry.runtime_data = coordinator

    device = DeviceEntry(identifiers={("other_domain", "abc")})
    diag = await async_get_device_diagnostics(MagicMock(), entry, device)

    assert diag == {"device_id": None, "data": {}}
