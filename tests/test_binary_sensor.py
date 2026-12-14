"""Tests for GenieACS binary sensor platform."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock

import pytest
from homeassistant.config_entries import ConfigEntry

from custom_components.genieacs.binary_sensor import (
    GenieAcsOnlineBinarySensor,
    async_setup_entry,
)
from custom_components.genieacs.const import (
    CONF_ONLINE_THRESHOLD,
    ONLINE_THRESHOLD_SECONDS,
)

from .conftest import MOCK_DEVICE_NORMALIZED, make_coordinator


def test_online_threshold_is_300_seconds() -> None:
    """Verify the default online threshold constant."""
    assert ONLINE_THRESHOLD_SECONDS == 300


def test_sensor_metadata() -> None:
    """Test unique_id, device_class, and translation_key."""
    coordinator = make_coordinator()
    sensor = GenieAcsOnlineBinarySensor(coordinator, "001122-TestRouter-AABBCC")
    assert sensor._attr_unique_id == "001122-TestRouter-AABBCC_online"
    assert sensor._attr_device_class == "connectivity"
    assert sensor._attr_translation_key == "online"


def test_is_on_recent_and_old_iso() -> None:
    """Test online/offline with ISO timestamps."""
    recent = datetime.now(UTC).isoformat()
    coordinator = make_coordinator(devices={"dev1": {**MOCK_DEVICE_NORMALIZED, "last_inform": recent}})
    assert GenieAcsOnlineBinarySensor(coordinator, "dev1").is_on is True

    old = (datetime.now(UTC) - timedelta(hours=1)).isoformat()
    coordinator = make_coordinator(devices={"dev1": {**MOCK_DEVICE_NORMALIZED, "last_inform": old}})
    assert GenieAcsOnlineBinarySensor(coordinator, "dev1").is_on is False


def test_is_on_respects_custom_online_threshold() -> None:
    """Test online sensor honors configured online_threshold option."""
    ten_mins_ago = (datetime.now(UTC) - timedelta(minutes=10)).isoformat()
    entry = ConfigEntry(options={CONF_ONLINE_THRESHOLD: 900})
    coordinator = make_coordinator(
        devices={"dev1": {**MOCK_DEVICE_NORMALIZED, "last_inform": ten_mins_ago}},
        entry=entry,
    )
    assert GenieAcsOnlineBinarySensor(coordinator, "dev1").is_on is True


def test_is_on_z_suffix_and_epoch_ms() -> None:
    """Test Z suffix and epoch millisecond timestamps."""
    recent_z = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    coordinator = make_coordinator(devices={"dev1": {**MOCK_DEVICE_NORMALIZED, "last_inform": recent_z}})
    assert GenieAcsOnlineBinarySensor(coordinator, "dev1").is_on is True

    now_ms = int(datetime.now(UTC).timestamp() * 1000)
    coordinator = make_coordinator(devices={"dev1": {**MOCK_DEVICE_NORMALIZED, "last_inform": now_ms}})
    assert GenieAcsOnlineBinarySensor(coordinator, "dev1").is_on is True

    old_ms = int((datetime.now(UTC) - timedelta(hours=1)).timestamp() * 1000)
    coordinator = make_coordinator(devices={"dev1": {**MOCK_DEVICE_NORMALIZED, "last_inform": old_ms}})
    assert GenieAcsOnlineBinarySensor(coordinator, "dev1").is_on is False


def test_is_on_missing_and_invalid() -> None:
    """Test None, invalid strings, and missing devices."""
    coordinator = make_coordinator(devices={"dev1": {**MOCK_DEVICE_NORMALIZED, "last_inform": None}})
    assert GenieAcsOnlineBinarySensor(coordinator, "dev1").is_on is False

    coordinator = make_coordinator(devices={"dev1": {**MOCK_DEVICE_NORMALIZED, "last_inform": "bad"}})
    assert GenieAcsOnlineBinarySensor(coordinator, "dev1").is_on is False

    coordinator = make_coordinator(devices={})
    assert GenieAcsOnlineBinarySensor(coordinator, "missing-device").is_on is None


@pytest.mark.asyncio
async def test_async_setup_entry_creates_and_discovers_entities() -> None:
    """Test setup creates binary sensors and discovers newly added devices."""
    coordinator = make_coordinator(
        devices={"dev1": MOCK_DEVICE_NORMALIZED}
    )

    entry = MagicMock()
    entry.runtime_data = coordinator

    added: list[GenieAcsOnlineBinarySensor] = []
    hass = MagicMock()
    await async_setup_entry(hass, entry, added.extend)

    assert len(added) == 1
    assert isinstance(added[0], GenieAcsOnlineBinarySensor)

    coordinator.data["dev2"] = {**MOCK_DEVICE_NORMALIZED, "device_id": "dev2"}
    coordinator.async_update_listeners()
    assert len(added) == 2
