"""Tests for the GenieACS API client."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any
from urllib.parse import unquote

import pytest
from aiohttp import ClientSession
from aiohttp.test_utils import TestServer
from aiohttp.web import Application, Request, Response, json_response

from custom_components.genieacs.api import (
    DEVICE_PROJECTION,
    GenieAcsApiClient,
    GenieAcsAuthError,
    GenieAcsConnectionError,
    GenieAcsError,
    parse_last_inform,
)
from custom_components.genieacs.const import PARAM_WAN_IP

from .conftest import (
    MOCK_DEVICE_RAW,
    MOCK_DEVICE_RAW_DEVICEID_ONLY,
    MOCK_DEVICE_RAW_TR098,
)

# ---------------------------------------------------------------------------
# Connection / auth
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_test_connection_success() -> None:
    """Test successful connection test."""
    app = Application()

    async def handle(request: Request) -> Response:
        return json_response([{"_id": "test"}])

    app.router.add_get("/devices/", handle)

    async with TestServer(app) as server, ClientSession() as session:
        client = GenieAcsApiClient(session, str(server.make_url("")))
        result = await client.async_test_connection()
        assert result is True


@pytest.mark.asyncio
async def test_test_connection_auth_error() -> None:
    """Test 401 raises GenieAcsAuthError."""
    app = Application()

    async def handle(request: Request) -> Response:
        return Response(status=401)

    app.router.add_get("/devices/", handle)

    async with TestServer(app) as server, ClientSession() as session:
        client = GenieAcsApiClient(session, str(server.make_url("")))
        with pytest.raises(GenieAcsAuthError):
            await client.async_test_connection()


@pytest.mark.asyncio
async def test_connection_error() -> None:
    """Test unreachable server raises GenieAcsConnectionError."""
    async with ClientSession() as session:
        client = GenieAcsApiClient(session, "http://127.0.0.1:1")
        with pytest.raises(GenieAcsConnectionError):
            await client.async_test_connection()


@pytest.mark.asyncio
async def test_auth_header_sent() -> None:
    """Test that basic auth header is sent when credentials are configured."""
    app = Application()
    received_auth: dict[str, str | None] = {"header": None}

    async def handle(request: Request) -> Response:
        received_auth["header"] = request.headers.get("Authorization")
        return json_response([{"_id": "x"}])

    app.router.add_get("/devices/", handle)

    async with TestServer(app) as server, ClientSession() as session:
        client = GenieAcsApiClient(
            session, str(server.make_url("")), username="admin", password="secret"
        )
        await client.async_test_connection()
        assert received_auth["header"] == "Basic YWRtaW46c2VjcmV0"


# ---------------------------------------------------------------------------
# Constructor
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_url_trailing_slash_stripped() -> None:
    """Test that trailing slashes are stripped."""
    async with ClientSession() as session:
        client = GenieAcsApiClient(session, "http://genieacs:7557/")
        assert client.nbi_url == "http://genieacs:7557"


@pytest.mark.asyncio
async def test_auth_setup_with_credentials() -> None:
    """Test that auth is configured when credentials are provided."""
    async with ClientSession() as session:
        client = GenieAcsApiClient(
            session, "http://genieacs:7557", username="admin", password="secret"
        )
        assert client.has_auth is True


@pytest.mark.asyncio
async def test_no_auth_without_credentials() -> None:
    """Test that auth is disabled without credentials."""
    async with ClientSession() as session:
        client = GenieAcsApiClient(session, "http://genieacs:7557")
        assert client.has_auth is False


@pytest.mark.asyncio
async def test_no_auth_with_empty_username() -> None:
    """Test that auth is disabled when username is empty string."""
    async with ClientSession() as session:
        client = GenieAcsApiClient(session, "http://x:7557", username="", password="pass")
        assert client.has_auth is False


@pytest.mark.asyncio
async def test_no_auth_with_empty_password() -> None:
    """Test that auth is disabled when password is empty string."""
    async with ClientSession() as session:
        client = GenieAcsApiClient(session, "http://x:7557", username="admin", password="")
        assert client.has_auth is False


# ---------------------------------------------------------------------------
# get_devices
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_devices_normalizes() -> None:
    """Test that get_devices normalizes raw device data."""
    app = Application()

    async def handle(request: Request) -> Response:
        return json_response([MOCK_DEVICE_RAW])

    app.router.add_get("/devices/", handle)

    async with TestServer(app) as server, ClientSession() as session:
        client = GenieAcsApiClient(session, str(server.make_url("")))
        devices = await client.async_get_devices()
        assert len(devices) == 1
        d = devices[0]
        assert d["device_id"] == "001122-TestRouter-AABBCC"
        assert d["manufacturer"] == "TestMfg"
        assert d["model"] == "TestModel"
        assert d["serial"] == "AABBCC"
        assert d["firmware"] == "1.2.3"
        assert d["hardware_version"] == "HW-1.0"
        assert d["uptime"] == 86400
        assert d["wan_ip"] == "1.2.3.4"
        assert d["wifi_ssid"] == "HomeWiFi-5G"
        assert d["optical_rx_power"] == -18.5
        assert d["optical_tx_power"] == 2.1
        assert d["tags"] == ["fiber", "living-room"]
        assert d["last_inform"] == "2026-01-01T12:00:00.000Z"
        assert d["raw"] == MOCK_DEVICE_RAW


@pytest.mark.asyncio
async def test_get_devices_empty() -> None:
    """Test get_devices with no devices returns empty list."""
    app = Application()

    async def handle(request: Request) -> Response:
        return json_response([])

    app.router.add_get("/devices/", handle)

    async with TestServer(app) as server, ClientSession() as session:
        client = GenieAcsApiClient(session, str(server.make_url("")))
        devices = await client.async_get_devices()
        assert devices == []


@pytest.mark.asyncio
async def test_get_devices_unexpected_payload_raises() -> None:
    """Test get_devices raises GenieAcsError if NBI returns a non-list JSON payload."""
    app = Application()

    async def handle(request: Request) -> Response:
        return json_response({"error": "unexpected"})

    app.router.add_get("/devices/", handle)

    async with TestServer(app) as server, ClientSession() as session:
        client = GenieAcsApiClient(session, str(server.make_url("")))
        with pytest.raises(GenieAcsError, match="Unexpected response"):
            await client.async_get_devices()


@pytest.mark.asyncio
async def test_get_devices_multiple() -> None:
    """Test get_devices with multiple devices."""
    app = Application()

    async def handle(request: Request) -> Response:
        return json_response([MOCK_DEVICE_RAW, MOCK_DEVICE_RAW_TR098])

    app.router.add_get("/devices/", handle)

    async with TestServer(app) as server, ClientSession() as session:
        client = GenieAcsApiClient(session, str(server.make_url("")))
        devices = await client.async_get_devices()
        assert len(devices) == 2
        assert devices[0]["device_id"] == "001122-TestRouter-AABBCC"
        assert devices[1]["device_id"] == "TR098-Router-112233"


@pytest.mark.asyncio
async def test_get_devices_sends_projection() -> None:
    """Test that get_devices sends the projection parameter."""
    app = Application()
    received_params: dict[str, str] = {}

    async def handle(request: Request) -> Response:
        received_params.update(request.query)
        return json_response([])

    app.router.add_get("/devices/", handle)

    async with TestServer(app) as server, ClientSession() as session:
        client = GenieAcsApiClient(session, str(server.make_url("")))
        await client.async_get_devices()
        assert "projection" in received_params


# ---------------------------------------------------------------------------
# get_device
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_device_found() -> None:
    """Test fetching a single device by ID."""
    app = Application()

    async def handle(request: Request) -> Response:
        return json_response([MOCK_DEVICE_RAW])

    app.router.add_get("/devices/", handle)

    async with TestServer(app) as server, ClientSession() as session:
        client = GenieAcsApiClient(session, str(server.make_url("")))
        device = await client.async_get_device("001122-TestRouter-AABBCC")
        assert device["device_id"] == "001122-TestRouter-AABBCC"


@pytest.mark.asyncio
async def test_get_device_not_found() -> None:
    """Test that get_device raises on empty result."""
    app = Application()

    async def handle(request: Request) -> Response:
        return json_response([])

    app.router.add_get("/devices/", handle)

    async with TestServer(app) as server, ClientSession() as session:
        client = GenieAcsApiClient(session, str(server.make_url("")))
        with pytest.raises(GenieAcsError, match="not found"):
            await client.async_get_device("nonexistent")


@pytest.mark.asyncio
async def test_get_device_sends_query() -> None:
    """Test that get_device sends a JSON query filter."""
    app = Application()
    received_params: dict[str, str] = {}

    async def handle(request: Request) -> Response:
        received_params.update(request.query)
        return json_response([MOCK_DEVICE_RAW])

    app.router.add_get("/devices/", handle)

    async with TestServer(app) as server, ClientSession() as session:
        client = GenieAcsApiClient(session, str(server.make_url("")))
        await client.async_get_device("my-device")
        assert "query" in received_params
        parsed = json.loads(received_params["query"])
        assert parsed == {"_id": "my-device"}


# ---------------------------------------------------------------------------
# reboot / refresh / summon / custom tasks & URL encoding
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_reboot_device() -> None:
    """Test reboot sends a POST task."""
    app = Application()
    received: dict[str, Any] = {}

    async def handle(request: Request) -> Response:
        received["data"] = await request.json()
        received["params"] = dict(request.query)
        return json_response({})

    app.router.add_post("/devices/{device_id}/tasks", handle)

    async with TestServer(app) as server, ClientSession() as session:
        client = GenieAcsApiClient(session, str(server.make_url("")))
        await client.async_reboot_device("test-device")
        assert received["data"]["name"] == "reboot"
        assert "connection_request" in received["params"]


@pytest.mark.asyncio
async def test_task_url_encodes_device_id() -> None:
    """Device IDs with spaces, slashes, or special chars are URL-encoded in task paths."""
    app = Application()
    received: dict[str, Any] = {}

    async def handle(request: Request) -> Response:
        received["raw_path"] = request.raw_path
        received["device_id"] = unquote(request.match_info["device_id"])
        return json_response({})

    app.router.add_post("/devices/{device_id}/tasks", handle)

    special_id = "001122-Archer C7/v2-SN#1"
    async with TestServer(app) as server, ClientSession() as session:
        client = GenieAcsApiClient(session, str(server.make_url("")))
        await client.async_reboot_device(special_id)
    assert "001122-Archer%20C7%2Fv2-SN%231" in received["raw_path"]
    assert received["device_id"] == special_id


@pytest.mark.asyncio
@pytest.mark.parametrize("root", ["Device", "InternetGatewayDevice"])
async def test_refresh_device_only_touches_own_root(root: str) -> None:
    """Refresh sends one refreshObject under the device's root, never the other root."""
    app = Application()
    received: dict[str, Any] = {}

    async def handle(request: Request) -> Response:
        received["data"] = await request.json()
        return json_response({})

    app.router.add_post("/devices/{device_id}/tasks", handle)

    async with TestServer(app) as server, ClientSession() as session:
        client = GenieAcsApiClient(session, str(server.make_url("")))
        await client.async_refresh_device("test-device", root)
    body = received["data"]
    assert body == {"name": "refreshObject", "objectName": f"{root}.DeviceInfo"}
    paths = [body.get("objectName"), *body.get("parameterNames", [])]
    for path in filter(None, paths):
        assert path.split(".")[0] == root
        assert not path.endswith(".")


@pytest.mark.asyncio
async def test_refresh_device_unknown_root_sends_nothing() -> None:
    """Without a known root, refresh raises instead of guessing a path."""
    app = Application()
    calls: list[Any] = []

    async def handle(request: Request) -> Response:
        calls.append(await request.json())
        return json_response({})

    app.router.add_post("/devices/{device_id}/tasks", handle)

    async with TestServer(app) as server, ClientSession() as session:
        client = GenieAcsApiClient(session, str(server.make_url("")))
        with pytest.raises(GenieAcsError, match="data model"):
            await client.async_refresh_device("test-device", None)
    assert calls == []


@pytest.mark.asyncio
@pytest.mark.parametrize("root", ["Device", "InternetGatewayDevice"])
async def test_summon_device(root: str) -> None:
    """Summon sends a lightweight getParameterValues task under the device's root."""
    app = Application()
    received: dict[str, Any] = {}

    async def handle(request: Request) -> Response:
        received["data"] = await request.json()
        return json_response({})

    app.router.add_post("/devices/{device_id}/tasks", handle)

    async with TestServer(app) as server, ClientSession() as session:
        client = GenieAcsApiClient(session, str(server.make_url("")))
        await client.async_summon_device("test-device", root)
    assert received["data"] == {
        "name": "getParameterValues",
        "parameterNames": [f"{root}.DeviceInfo.UpTime"],
    }


@pytest.mark.asyncio
async def test_summon_device_unknown_root_raises() -> None:
    """Summon raises when device data model root is unknown."""
    async with ClientSession() as session:
        client = GenieAcsApiClient(session, "http://127.0.0.1:7557")
        with pytest.raises(GenieAcsError, match="data model"):
            await client.async_summon_device("test-device", None)


@pytest.mark.asyncio
async def test_refresh_object_strips_trailing_dot() -> None:
    """refresh_object strips trailing dots before sending to GenieACS."""
    app = Application()
    received: dict[str, Any] = {}

    async def handle(request: Request) -> Response:
        received["data"] = await request.json()
        return json_response({})

    app.router.add_post("/devices/{device_id}/tasks", handle)

    async with TestServer(app) as server, ClientSession() as session:
        client = GenieAcsApiClient(session, str(server.make_url("")))
        await client.async_refresh_object("dev1", "Device.WANDevice.")
    assert received["data"] == {
        "name": "refreshObject",
        "objectName": "Device.WANDevice",
    }


@pytest.mark.asyncio
async def test_refresh_object_empty_raises() -> None:
    """refresh_object rejects empty object paths."""
    async with ClientSession() as session:
        client = GenieAcsApiClient(session, "http://127.0.0.1:7557")
        with pytest.raises(GenieAcsError, match="must not be empty"):
            await client.async_refresh_object("dev1", "  .  ")


@pytest.mark.asyncio
async def test_set_parameter() -> None:
    """set_parameter sends a setParameterValues task."""
    app = Application()
    received: dict[str, Any] = {}

    async def handle(request: Request) -> Response:
        received["data"] = await request.json()
        return json_response({})

    app.router.add_post("/devices/{device_id}/tasks", handle)

    async with TestServer(app) as server, ClientSession() as session:
        client = GenieAcsApiClient(session, str(server.make_url("")))
        await client.async_set_parameter(
            "dev1",
            "Device.ManagementServer.PeriodicInformInterval",
            300,
            "xsd:unsignedInt",
        )
    assert received["data"] == {
        "name": "setParameterValues",
        "parameterValues": [
            ["Device.ManagementServer.PeriodicInformInterval", 300, "xsd:unsignedInt"]
        ],
    }


@pytest.mark.asyncio
async def test_set_parameter_empty_name_raises() -> None:
    """set_parameter rejects empty parameter names."""
    async with ClientSession() as session:
        client = GenieAcsApiClient(session, "http://127.0.0.1:7557")
        with pytest.raises(GenieAcsError, match="must not be empty"):
            await client.async_set_parameter("dev1", "", "val")


# ---------------------------------------------------------------------------
# _get_param & WAN IP / Wi-Fi / Optical extraction
# ---------------------------------------------------------------------------


def test_get_param_tr181() -> None:
    """Test parameter extraction with TR-181 root."""
    result = GenieAcsApiClient._get_param(MOCK_DEVICE_RAW, "DeviceInfo.Manufacturer")
    assert result == "TestMfg"


def test_get_param_tr098() -> None:
    """Test parameter extraction with TR-098 root."""
    result = GenieAcsApiClient._get_param(MOCK_DEVICE_RAW_TR098, "DeviceInfo.Manufacturer")
    assert result == "OldMfg"


def test_get_param_missing() -> None:
    """Test parameter extraction for a missing param."""
    result = GenieAcsApiClient._get_param({}, "DeviceInfo.Manufacturer")
    assert result is None


def test_get_param_uptime() -> None:
    """Test uptime parameter extraction."""
    result = GenieAcsApiClient._get_param(MOCK_DEVICE_RAW, "DeviceInfo.UpTime")
    assert result == 86400


def test_get_param_wan_ip() -> None:
    """Test WAN IP parameter extraction through nested path."""
    result = GenieAcsApiClient._get_param(MOCK_DEVICE_RAW, PARAM_WAN_IP)
    assert result == "1.2.3.4"


def test_get_param_non_dict_node() -> None:
    """Test _get_param returns None when encountering a non-dict node."""
    raw = {"Device": {"DeviceInfo": "not_a_dict"}}
    result = GenieAcsApiClient._get_param(raw, "DeviceInfo.Manufacturer")
    assert result is None


def test_get_param_raw_value_without_value_key() -> None:
    """Test _get_param returns the node directly if no _value key."""
    raw = {"Device": {"DeviceInfo": {"Manufacturer": "DirectValue"}}}
    result = GenieAcsApiClient._get_param(raw, "DeviceInfo.Manufacturer")
    assert result == "DirectValue"


def test_extract_wan_ip_pppoe_tr098() -> None:
    """Test WAN IP extraction from TR-098 WANPPPConnection."""
    raw = {
        "_id": "pppoe-dev",
        "InternetGatewayDevice": {
            "WANDevice": {
                "1": {
                    "WANConnectionDevice": {
                        "1": {
                            "WANPPPConnection": {
                                "1": {
                                    "ExternalIPAddress": {"_value": "203.0.113.42"}
                                }
                            }
                        }
                    }
                }
            }
        },
    }
    assert GenieAcsApiClient._extract_wan_ip(raw) == "203.0.113.42"


def test_extract_wan_ip_tr098_second_connection() -> None:
    """Test WAN IP extraction from non-primary WANConnectionDevice instance."""
    raw = {
        "_id": "multi-wan",
        "InternetGatewayDevice": {
            "WANDevice": {
                "1": {
                    "WANConnectionDevice": {
                        "1": {
                            "WANIPConnection": {
                                "1": {"ExternalIPAddress": {"_value": "0.0.0.0"}}
                            }
                        },
                        "2": {
                            "WANIPConnection": {
                                "1": {"ExternalIPAddress": {"_value": "198.51.100.7"}}
                            }
                        },
                    }
                }
            }
        },
    }
    assert GenieAcsApiClient._extract_wan_ip(raw) == "198.51.100.7"


def test_extract_wan_ip_tr181_ip_interface_prefers_public() -> None:
    """TR-181 Device.IP.Interface skips loopback and prefers public IP over private."""
    raw = {
        "_id": "tr181-dev",
        "Device": {
            "IP": {
                "Interface": {
                    "1": {"IPv4Address": {"1": {"IPAddress": {"_value": "127.0.0.1"}}}},
                    "2": {"IPv4Address": {"1": {"IPAddress": {"_value": "192.168.1.1"}}}},
                    "3": {"IPv4Address": {"1": {"IPAddress": {"_value": "81.2.69.142"}}}},
                }
            }
        },
    }
    assert GenieAcsApiClient._extract_wan_ip(raw) == "81.2.69.142"


def test_extract_wan_ip_tr181_ip_interface_falls_back_to_private() -> None:
    """TR-181 Device.IP.Interface falls back to CGNAT/private IP if no public IP exists."""
    raw = {
        "_id": "cgnat-dev",
        "Device": {
            "IP": {
                "Interface": {
                    "1": {"IPv4Address": {"1": {"IPAddress": {"_value": "127.0.0.1"}}}},
                    "2": {"IPv4Address": {"1": {"IPAddress": {"_value": "10.20.30.40"}}}},
                }
            }
        },
    }
    assert GenieAcsApiClient._extract_wan_ip(raw) == "10.20.30.40"


def test_extract_wan_ip_tr181_ppp_interface() -> None:
    """TR-181 Device.PPP.Interface.*.IPCP.LocalIPAddress is extracted."""
    raw = {
        "_id": "tr181-ppp",
        "Device": {
            "PPP": {
                "Interface": {
                    "1": {"IPCP": {"LocalIPAddress": {"_value": "203.0.113.5"}}}
                }
            }
        },
    }
    assert GenieAcsApiClient._extract_wan_ip(raw) == "203.0.113.5"


def test_extract_optical_huawei_tr098() -> None:
    """Optical RX/TX power is extracted from Huawei ONT TR-098 vendor paths."""
    raw = {
        "_id": "huawei-ont",
        "InternetGatewayDevice": {
            "WANDevice": {
                "1": {
                    "X_GponInterafceConfig": {
                        "RXPower": {"_value": "-20.4"},
                        "TXPower": {"_value": "1.8"},
                    }
                }
            }
        },
    }
    client = GenieAcsApiClient.__new__(GenieAcsApiClient)
    norm = client._normalize_device(raw)
    assert norm["optical_rx_power"] == -20.4
    assert norm["optical_tx_power"] == 1.8


# ---------------------------------------------------------------------------
# parse_last_inform
# ---------------------------------------------------------------------------


def test_parse_last_inform_variants() -> None:
    """parse_last_inform handles ISO strings, Z suffix, epoch ms, naive strings, and invalid."""
    dt_z = parse_last_inform("2026-01-01T12:00:00.000Z")
    assert dt_z == datetime(2026, 1, 1, 12, 0, 0, tzinfo=UTC)

    dt_naive = parse_last_inform("2026-01-01T12:00:00")
    assert dt_naive == datetime(2026, 1, 1, 12, 0, 0, tzinfo=UTC)

    dt_ms = parse_last_inform(1767268800000)
    assert dt_ms == datetime(2026, 1, 1, 12, 0, 0, tzinfo=UTC)

    assert parse_last_inform(None) is None
    assert parse_last_inform("bad-date") is None
    assert parse_last_inform(True) is None
    assert parse_last_inform({}) is None


# ---------------------------------------------------------------------------
# _normalize_device
# ---------------------------------------------------------------------------


def test_normalize_device_minimal() -> None:
    """Test normalization of a device with minimal data."""
    raw = {"_id": "bare-device"}
    client = GenieAcsApiClient.__new__(GenieAcsApiClient)
    result = client._normalize_device(raw)
    assert result["device_id"] == "bare-device"
    assert result["manufacturer"] is None
    assert result["model"] is None
    assert result["serial"] is None
    assert result["firmware"] is None
    assert result["hardware_version"] is None
    assert result["uptime"] is None
    assert result["wan_ip"] is None
    assert result["wifi_ssid"] is None
    assert result["optical_rx_power"] is None
    assert result["optical_tx_power"] is None
    assert result["tags"] == []
    assert result["last_inform"] is None


def test_normalize_device_detects_root() -> None:
    """The normalized device records which data model root it reported."""
    client = GenieAcsApiClient.__new__(GenieAcsApiClient)
    assert client._normalize_device(MOCK_DEVICE_RAW)["root"] == "Device"
    assert client._normalize_device(MOCK_DEVICE_RAW_TR098)["root"] == "InternetGatewayDevice"
    assert client._normalize_device({"_id": "x"})["root"] is None


def test_normalize_device_falls_back_to_device_id() -> None:
    """Before DeviceInfo leaves are fetched, _deviceId supplies manufacturer, model, serial."""
    client = GenieAcsApiClient.__new__(GenieAcsApiClient)
    result = client._normalize_device(MOCK_DEVICE_RAW_DEVICEID_ONLY)
    assert result["manufacturer"] == "SimMfg"
    assert result["model"] == "SimRouter"
    assert result["serial"] == "SN0001"
    assert result["firmware"] == "2.0.0"
    assert result["root"] == "InternetGatewayDevice"
    assert result["uptime"] is None


def test_normalize_device_leaves_win_over_device_id() -> None:
    """DeviceInfo leaves, when present, take precedence over _deviceId."""
    raw = dict(MOCK_DEVICE_RAW)
    raw["_deviceId"] = {
        "_Manufacturer": "IdMfg",
        "_ProductClass": "IdClass",
        "_SerialNumber": "IdSerial",
    }
    client = GenieAcsApiClient.__new__(GenieAcsApiClient)
    result = client._normalize_device(raw)
    assert result["manufacturer"] == "TestMfg"
    assert result["model"] == "TestModel"
    assert result["serial"] == "AABBCC"


def test_normalize_device_ignores_malformed_device_id() -> None:
    """A non-dict _deviceId is ignored rather than crashing."""
    client = GenieAcsApiClient.__new__(GenieAcsApiClient)
    result = client._normalize_device({"_id": "x", "_deviceId": "garbage"})
    assert result["manufacturer"] is None


def test_projection_requests_device_id() -> None:
    """The NBI projection must ask for _deviceId or the fallback never has data."""
    assert "_deviceId" in DEVICE_PROJECTION.split(",")


def test_normalize_device_unknown_id() -> None:
    """Test normalization when _id is missing."""
    raw: dict[str, Any] = {}
    client = GenieAcsApiClient.__new__(GenieAcsApiClient)
    result = client._normalize_device(raw)
    assert result["device_id"] == "unknown"


# ---------------------------------------------------------------------------
# _request edge cases
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_request_plain_text_json() -> None:
    """Test _request parses JSON from text/plain content type."""
    app = Application()

    async def handle(request: Request) -> Response:
        return Response(
            text='[{"_id": "text-json"}]',
            content_type="text/plain",
        )

    app.router.add_get("/devices/", handle)

    async with TestServer(app) as server, ClientSession() as session:
        client = GenieAcsApiClient(session, str(server.make_url("")))
        result = await client._request("GET", "/devices/")
        assert result == [{"_id": "text-json"}]


@pytest.mark.asyncio
async def test_request_invalid_json_raises_genieacs_error() -> None:
    """Malformed JSON from the NBI raises GenieAcsError instead of JSONDecodeError."""
    app = Application()

    async def handle(request: Request) -> Response:
        return Response(text="not-json", content_type="text/plain")

    app.router.add_get("/bad", handle)

    async with TestServer(app) as server, ClientSession() as session:
        client = GenieAcsApiClient(session, str(server.make_url("")))
        with pytest.raises(GenieAcsError, match="Invalid JSON"):
            await client._request("GET", "/bad")


@pytest.mark.asyncio
async def test_request_empty_response() -> None:
    """Test _request returns None for empty body."""
    app = Application()

    async def handle(request: Request) -> Response:
        return Response(text="", content_type="text/plain")

    app.router.add_get("/empty", handle)

    async with TestServer(app) as server, ClientSession() as session:
        client = GenieAcsApiClient(session, str(server.make_url("")))
        result = await client._request("GET", "/empty")
        assert result is None


@pytest.mark.asyncio
async def test_request_http_500() -> None:
    """Test that a 500 error is wrapped as GenieAcsConnectionError."""
    app = Application()

    async def handle(request: Request) -> Response:
        return Response(status=500)

    app.router.add_get("/fail", handle)

    async with TestServer(app) as server, ClientSession() as session:
        client = GenieAcsApiClient(session, str(server.make_url("")))
        with pytest.raises(GenieAcsConnectionError):
            await client._request("GET", "/fail")


# ---------------------------------------------------------------------------
# Exception hierarchy
# ---------------------------------------------------------------------------


def test_exception_hierarchy() -> None:
    """Test that specific errors inherit from GenieAcsError."""
    assert issubclass(GenieAcsConnectionError, GenieAcsError)
    assert issubclass(GenieAcsAuthError, GenieAcsError)
    assert issubclass(GenieAcsError, Exception)


def test_optical_power_rejects_non_finite_and_scales_tr181() -> None:
    """Optical extractor rejects NaN/Inf and scales TR-181 thousandths of dBm."""
    raw = {
        "Device": {
            "Optical": {
                "Interface": {
                    "1": {
                        "OpticalSignalLevel": {"_value": "nan"},
                        "RxPower": {"_value": -17.25},
                        "TransmitOpticalLevel": {"_value": "inf"},
                        "TxPower": {"_value": 1.8},
                    }
                }
            }
        }
    }
    client = GenieAcsApiClient(None, "http://127.0.0.1:7557")  # type: ignore[arg-type]
    normalized = client._normalize_device({"_id": "ont1", **raw})
    assert normalized["optical_rx_power"] == -17.25
    assert normalized["optical_tx_power"] == 1.8


def test_wan_ip_rejects_unspecified_primary_ppp_and_falls_back() -> None:
    """Unspecified primary WANPPPConnection IP ('::') falls back to valid TR-181 IP."""
    raw = {
        "Device": {
            "WANDevice": {
                "1": {
                    "WANConnectionDevice": {
                        "1": {
                            "WANPPPConnection": {
                                "1": {"ExternalIPAddress": {"_value": "::"}}
                            }
                        }
                    }
                }
            },
            "IP": {
                "Interface": {
                    "1": {
                        "IPv4Address": {
                            "1": {"IPAddress": {"_value": "198.51.100.42"}}
                        }
                    }
                }
            },
        }
    }
    assert GenieAcsApiClient._extract_wan_ip(raw) == "198.51.100.42"
