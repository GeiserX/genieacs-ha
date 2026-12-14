"""Tests for GenieACS sensor platform."""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest

from custom_components.genieacs.sensor import (
    SENSOR_DESCRIPTIONS,
    GenieAcsSensor,
    _format_tags,
    _safe_int,
    async_setup_entry,
)

from .conftest import MOCK_DEVICE_NORMALIZED, make_coordinator

DESCRIPTIONS_BY_KEY = {d.key: d for d in SENSOR_DESCRIPTIONS}


def test_safe_int_variants() -> None:
    """Test _safe_int conversion across valid and invalid inputs."""
    assert _safe_int(42) == 42
    assert _safe_int("100") == 100
    assert _safe_int(None) is None
    assert _safe_int("abc") is None
    assert _safe_int(42.7) == 42
    assert _safe_int("") is None
    assert _safe_int([1, 2]) is None
    assert _safe_int(0) == 0
    assert _safe_int(-5) == -5
    assert _safe_int("-10") == -10
    assert _safe_int(True) is None


def test_format_tags() -> None:
    """Test _format_tags joins non-empty tags, caps at 255 chars, or returns None."""
    assert _format_tags(["fiber", "vip"]) == "fiber, vip"
    assert _format_tags([]) is None
    assert _format_tags([""]) is None
    assert _format_tags(None) is None
    long_tags = [f"tag-{i:02d}-" + "x" * 24 for i in range(10)]
    formatted = _format_tags(long_tags)
    assert formatted is not None
    assert len(formatted) <= 255
    assert formatted.endswith("...")


def test_tags_sensor_exposes_full_tag_list_attribute() -> None:
    """Tags sensor exposes full list as extra_state_attributes even when truncated."""
    long_tags = [f"tag-{i:02d}-" + "x" * 24 for i in range(10)]
    coordinator = make_coordinator(
        devices={"dev1": {**MOCK_DEVICE_NORMALIZED, "tags": long_tags}}
    )
    tags_sensor = GenieAcsSensor(coordinator, "dev1", DESCRIPTIONS_BY_KEY["tags"])
    assert len(tags_sensor.native_value) <= 255
    assert tags_sensor.extra_state_attributes == {"tags": long_tags}
    wan_sensor = GenieAcsSensor(coordinator, "dev1", DESCRIPTIONS_BY_KEY["wan_ip"])
    assert wan_sensor.extra_state_attributes is None


def test_sensor_descriptions_count_and_keys() -> None:
    """Test all 12 sensor descriptions are present with expected keys."""
    assert len(SENSOR_DESCRIPTIONS) == 12
    assert [d.key for d in SENSOR_DESCRIPTIONS] == [
        "wan_ip",
        "uptime",
        "firmware",
        "manufacturer",
        "model",
        "serial",
        "last_inform",
        "hardware_version",
        "wifi_ssid",
        "tags",
        "optical_rx_power",
        "optical_tx_power",
    ]


def test_sensor_description_metadata() -> None:
    """Test key metadata on sensor descriptions."""
    assert DESCRIPTIONS_BY_KEY["wan_ip"].icon == "mdi:ip-network"
    assert DESCRIPTIONS_BY_KEY["uptime"].native_unit_of_measurement == "s"
    assert DESCRIPTIONS_BY_KEY["firmware"].entity_category == "diagnostic"
    assert DESCRIPTIONS_BY_KEY["last_inform"].device_class == "timestamp"
    assert DESCRIPTIONS_BY_KEY["optical_rx_power"].entity_registry_enabled_default is False
    assert DESCRIPTIONS_BY_KEY["optical_tx_power"].entity_registry_enabled_default is False
    assert DESCRIPTIONS_BY_KEY["optical_rx_power"].native_unit_of_measurement == "dBm"


def test_value_fns() -> None:
    """Test value_fn extraction for every sensor description."""
    assert DESCRIPTIONS_BY_KEY["wan_ip"].value_fn(MOCK_DEVICE_NORMALIZED) == "1.2.3.4"
    assert DESCRIPTIONS_BY_KEY["uptime"].value_fn(MOCK_DEVICE_NORMALIZED) == 86400
    assert DESCRIPTIONS_BY_KEY["firmware"].value_fn(MOCK_DEVICE_NORMALIZED) == "1.2.3"
    assert DESCRIPTIONS_BY_KEY["manufacturer"].value_fn(MOCK_DEVICE_NORMALIZED) == "TestMfg"
    assert DESCRIPTIONS_BY_KEY["model"].value_fn(MOCK_DEVICE_NORMALIZED) == "TestModel"
    assert DESCRIPTIONS_BY_KEY["serial"].value_fn(MOCK_DEVICE_NORMALIZED) == "AABBCC"
    assert DESCRIPTIONS_BY_KEY["last_inform"].value_fn(MOCK_DEVICE_NORMALIZED) == datetime(
        2026, 1, 1, 12, 0, 0, tzinfo=UTC
    )
    assert DESCRIPTIONS_BY_KEY["hardware_version"].value_fn(MOCK_DEVICE_NORMALIZED) == "HW-1.0"
    assert DESCRIPTIONS_BY_KEY["wifi_ssid"].value_fn(MOCK_DEVICE_NORMALIZED) == "HomeWiFi-5G"
    assert DESCRIPTIONS_BY_KEY["tags"].value_fn(MOCK_DEVICE_NORMALIZED) == "fiber, living-room"
    assert DESCRIPTIONS_BY_KEY["optical_rx_power"].value_fn(MOCK_DEVICE_NORMALIZED) == -18.5
    assert DESCRIPTIONS_BY_KEY["optical_tx_power"].value_fn(MOCK_DEVICE_NORMALIZED) == 2.1


def test_value_fn_missing_and_string_uptime() -> None:
    """Test missing keys return None and string uptime converts to int."""
    assert DESCRIPTIONS_BY_KEY["wan_ip"].value_fn({"device_id": "x"}) is None
    assert DESCRIPTIONS_BY_KEY["uptime"].value_fn({"uptime": None}) is None
    assert DESCRIPTIONS_BY_KEY["uptime"].value_fn({"uptime": "12345"}) == 12345


def test_sensor_unique_id_and_native_value() -> None:
    """Test sensor unique_id, entity_description, and native_value."""
    coordinator = make_coordinator(devices={"dev1": MOCK_DEVICE_NORMALIZED})
    desc = DESCRIPTIONS_BY_KEY["wan_ip"]
    sensor = GenieAcsSensor(coordinator, "dev1", desc)
    assert sensor._attr_unique_id == "dev1_wan_ip"
    assert sensor.entity_description is desc
    assert sensor.native_value == "1.2.3.4"

    missing_sensor = GenieAcsSensor(coordinator, "missing", desc)
    assert missing_sensor.native_value is None


@pytest.mark.asyncio
async def test_async_setup_entry_creates_sensors_and_discovers_new_devices() -> None:
    """Test initial setup creates sensors and coordinator listener discovers new devices."""
    coordinator = make_coordinator(devices={"dev1": MOCK_DEVICE_NORMALIZED})

    entry = MagicMock()
    entry.runtime_data = coordinator

    added: list[GenieAcsSensor] = []
    hass = MagicMock()
    await async_setup_entry(hass, entry, added.extend)

    assert len(added) == len(SENSOR_DESCRIPTIONS)
    assert all(isinstance(e, GenieAcsSensor) for e in added)

    # Simulate a new device appearing on a subsequent poll
    coordinator.data["dev2"] = {**MOCK_DEVICE_NORMALIZED, "device_id": "dev2"}
    coordinator.async_update_listeners()
    assert len(added) == 2 * len(SENSOR_DESCRIPTIONS)

    # Firing listener again with no new devices does not duplicate entities
    coordinator.async_update_listeners()
    assert len(added) == 2 * len(SENSOR_DESCRIPTIONS)


@pytest.mark.asyncio
async def test_async_setup_entry_no_devices() -> None:
    """Test no sensors when there are no devices."""
    coordinator = make_coordinator(devices={})

    entry = MagicMock()
    entry.runtime_data = coordinator

    added: list[GenieAcsSensor] = []
    hass = MagicMock()
    await async_setup_entry(hass, entry, added.extend)

    assert len(added) == 0
