"""Async HTTP client for the GenieACS NBI REST API."""

from __future__ import annotations

import base64
import ipaddress
import json
import logging
import math
from datetime import UTC, datetime
from typing import Any
from urllib.parse import quote

import aiohttp

from .const import (
    DEFAULT_TASK_TIMEOUT,
    DEFAULT_TIMEOUT,
    OPTICAL_RX_PATHS,
    OPTICAL_TX_PATHS,
    PARAM_HARDWARE_VERSION,
    PARAM_MANUFACTURER,
    PARAM_MODEL,
    PARAM_SERIAL,
    PARAM_SOFTWARE_VERSION,
    PARAM_UPTIME,
    PARAM_WAN_IP,
    PARAM_WAN_PPP_IP,
    PARAM_WIFI_SSID_TR098,
    PARAM_WIFI_SSID_TR181,
    TR098_ROOT,
    TR181_ROOT,
)

_LOGGER = logging.getLogger(__name__)

DEVICE_PROJECTION = (
    "_id,_deviceId,_lastInform,_registered,_tags,"
    "Device.DeviceInfo,InternetGatewayDevice.DeviceInfo,"
    "Device.WANDevice,InternetGatewayDevice.WANDevice,"
    "Device.IP.Interface,Device.PPP.Interface,"
    "Device.WiFi.SSID,InternetGatewayDevice.LANDevice.1.WLANConfiguration.1.SSID,"
    "Device.Optical.Interface"
)


class GenieAcsError(Exception):
    """Base exception for GenieACS errors."""


class GenieAcsConnectionError(GenieAcsError):
    """Raised when the NBI is unreachable or times out."""


class GenieAcsAuthError(GenieAcsError):
    """Raised on authentication failure (HTTP 401)."""


def parse_last_inform(last_inform: Any) -> datetime | None:
    """Parse a GenieACS _lastInform value (ISO string or epoch ms) to UTC datetime."""
    if last_inform is None:
        return None
    try:
        if isinstance(last_inform, str):
            parsed = datetime.fromisoformat(last_inform)
            if parsed.tzinfo is None:
                return parsed.replace(tzinfo=UTC)
            return parsed.astimezone(UTC)
        if isinstance(last_inform, (int, float)) and not isinstance(last_inform, bool):
            return datetime.fromtimestamp(last_inform / 1000, tz=UTC)
    except (ValueError, TypeError, OSError):
        return None
    return None


def _extract_value(node: Any) -> Any | None:
    """Unwrap a GenieACS leaf node ({'_value': ...}) or return the scalar value."""
    if node is None:
        return None
    if isinstance(node, dict):
        if "_value" in node:
            return node["_value"]
        return None
    return node


def _get_nested(data: dict[str, Any], full_path: str) -> Any | None:
    """Traverse a dotted path in a GenieACS device document and return its value."""
    node: Any = data
    for part in full_path.split("."):
        if isinstance(node, dict):
            node = node.get(part)
        else:
            return None
    return _extract_value(node)


def _is_valid_wan_ip(value: Any) -> bool:
    """Return True if value looks like a non-empty, non-loopback, non-unspecified IP."""
    if not isinstance(value, str):
        return False
    candidate = value.strip()
    if not candidate or candidate == "0.0.0.0":
        return False
    try:
        addr = ipaddress.ip_address(candidate)
    except ValueError:
        return False
    return not addr.is_loopback and not addr.is_unspecified and not addr.is_link_local


def _safe_float(value: Any) -> float | None:
    """Convert a value to a finite float, returning None on failure."""
    if value is None or isinstance(value, bool):
        return None
    try:
        parsed = float(value)
    except (ValueError, TypeError):
        return None
    return parsed if math.isfinite(parsed) else None


class GenieAcsApiClient:
    """Async client for the GenieACS NBI."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        nbi_url: str,
        username: str | None = None,
        password: str | None = None,
    ) -> None:
        """Initialize the API client."""
        self._session = session
        self._nbi_url = nbi_url.rstrip("/")
        self._headers: dict[str, str] = {}
        if username and password:
            token = base64.b64encode(f"{username}:{password}".encode()).decode("ascii")
            self._headers["Authorization"] = f"Basic {token}"

    @property
    def nbi_url(self) -> str:
        """Return the normalized NBI base URL."""
        return self._nbi_url

    @property
    def has_auth(self) -> bool:
        """Return True if HTTP Basic authentication headers are configured."""
        return "Authorization" in self._headers

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def async_test_connection(self) -> bool:
        """Test the connection to the NBI by fetching one device ID."""
        await self._request("GET", "/devices/", params={"projection": "_id", "limit": "1"})
        return True

    async def async_get_devices(self) -> list[dict[str, Any]]:
        """Fetch all devices with projected fields."""
        raw: Any = await self._request(
            "GET", "/devices/", params={"projection": DEVICE_PROJECTION}
        )
        if not isinstance(raw, list):
            raise GenieAcsError("Unexpected response format from GenieACS NBI")
        return [self._normalize_device(d) for d in raw if isinstance(d, dict)]

    async def async_get_device(self, device_id: str) -> dict[str, Any]:
        """Fetch a single device by its _id."""
        query = json.dumps({"_id": device_id})
        raw: Any = await self._request(
            "GET", "/devices/", params={"query": query, "projection": DEVICE_PROJECTION}
        )
        if not isinstance(raw, list) or not raw:
            raise GenieAcsError(f"Device {device_id} not found")
        return self._normalize_device(raw[0])

    async def async_reboot_device(self, device_id: str) -> None:
        """Send a reboot task to a device."""
        await self._post_task(device_id, {"name": "reboot"})

    async def async_refresh_device(self, device_id: str, root: str | None) -> None:
        """Ask GenieACS to re-read DeviceInfo under the device's own data model root.

        GenieACS faults the whole task on a path with a trailing dot ("Invalid
        parameter path"), and a root the CPE does not have makes the CPE fault,
        so send exactly one dot-free path under the root the device reported.
        """
        if root not in (TR181_ROOT, TR098_ROOT):
            raise GenieAcsError(
                f"Device {device_id} has not reported its data model yet; cannot refresh it"
            )
        await self._post_task(
            device_id,
            {"name": "refreshObject", "objectName": f"{root}.DeviceInfo"},
        )

    async def async_summon_device(self, device_id: str, root: str | None) -> None:
        """Trigger a lightweight connection request (summon) to a device."""
        if root not in (TR181_ROOT, TR098_ROOT):
            raise GenieAcsError(
                f"Device {device_id} has not reported its data model yet; cannot summon it"
            )
        await self._post_task(
            device_id,
            {
                "name": "getParameterValues",
                "parameterNames": [f"{root}.{PARAM_UPTIME}"],
            },
        )

    async def async_refresh_object(self, device_id: str, object_name: str) -> None:
        """Send a refreshObject task for an arbitrary TR-069 object path."""
        cleaned = object_name.strip().rstrip(".")
        if not cleaned:
            raise GenieAcsError("Object name must not be empty")
        await self._post_task(
            device_id,
            {"name": "refreshObject", "objectName": cleaned},
        )

    async def async_set_parameter(
        self,
        device_id: str,
        parameter_name: str,
        value: Any,
        value_type: str = "xsd:string",
    ) -> None:
        """Send a setParameterValues task to update a TR-069 parameter."""
        cleaned = parameter_name.strip().rstrip(".")
        if not cleaned:
            raise GenieAcsError("Parameter name must not be empty")
        await self._post_task(
            device_id,
            {
                "name": "setParameterValues",
                "parameterValues": [[cleaned, value, value_type]],
            },
        )

    async def _post_task(self, device_id: str, payload: dict[str, Any]) -> None:
        """Queue a task for a device with URL-encoded device ID."""
        encoded_id = quote(device_id, safe="")
        await self._request(
            "POST",
            f"/devices/{encoded_id}/tasks",
            params={"connection_request": "", "timeout": "3000"},
            json_data=payload,
            timeout=DEFAULT_TASK_TIMEOUT,
        )

    # ------------------------------------------------------------------
    # Parameter helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _get_param(device: dict[str, Any], suffix: str) -> Any | None:
        """Retrieve a TR-069 parameter value checking both TR-181 and TR-098 roots."""
        for root in (TR181_ROOT, TR098_ROOT):
            parts = f"{root}.{suffix}".split(".")
            node: Any = device
            for part in parts:
                if isinstance(node, dict):
                    node = node.get(part)
                else:
                    node = None
                    break
            if node is None:
                continue
            if isinstance(node, dict) and "_value" in node:
                return node["_value"]
            return node
        return None

    @staticmethod
    def _detect_root(raw: dict[str, Any]) -> str | None:
        """Return the data model root the device reported, or None if neither is known."""
        for root in (TR181_ROOT, TR098_ROOT):
            if isinstance(raw.get(root), dict):
                return root
        return None

    @classmethod
    def _extract_wan_ip(cls, raw: dict[str, Any]) -> str | None:
        """Extract external WAN IP across TR-098 (IP/PPPoE) and TR-181 (IP/PPP)."""
        # 1. Fast path: standard primary IP and PPPoE connections
        for suffix in (PARAM_WAN_IP, PARAM_WAN_PPP_IP):
            val = cls._get_param(raw, suffix)
            if _is_valid_wan_ip(val):
                return str(val).strip()

        # 2. Scan all TR-098/TR-181 WANDevice connection instances
        for root in (TR181_ROOT, TR098_ROOT):
            root_tree = raw.get(root)
            wan_devices = (
                root_tree.get("WANDevice") if isinstance(root_tree, dict) else None
            )
            if not isinstance(wan_devices, dict):
                continue
            for wan_dev in wan_devices.values():
                if not isinstance(wan_dev, dict):
                    continue
                conn_devs = wan_dev.get("WANConnectionDevice")
                if not isinstance(conn_devs, dict):
                    continue
                for conn_dev in conn_devs.values():
                    if not isinstance(conn_dev, dict):
                        continue
                    for branch in ("WANIPConnection", "WANPPPConnection"):
                        conns = conn_dev.get(branch)
                        if not isinstance(conns, dict):
                            continue
                        for conn in conns.values():
                            if not isinstance(conn, dict):
                                continue
                            ip = _extract_value(conn.get("ExternalIPAddress"))
                            if _is_valid_wan_ip(ip):
                                return str(ip).strip()

        # 3. TR-181 Device.PPP.Interface.*.IPCP.LocalIPAddress
        device_tree = raw.get(TR181_ROOT)
        if isinstance(device_tree, dict):
            ppp_ifaces = (
                device_tree.get("PPP", {}).get("Interface")
                if isinstance(device_tree.get("PPP"), dict)
                else None
            )
            if isinstance(ppp_ifaces, dict):
                for iface in ppp_ifaces.values():
                    if not isinstance(iface, dict):
                        continue
                    ipcp = iface.get("IPCP")
                    if isinstance(ipcp, dict):
                        ip = _extract_value(ipcp.get("LocalIPAddress"))
                        if _is_valid_wan_ip(ip):
                            return str(ip).strip()

            # 4. TR-181 Device.IP.Interface.*.IPv4Address.*.IPAddress
            ip_ifaces = (
                device_tree.get("IP", {}).get("Interface")
                if isinstance(device_tree.get("IP"), dict)
                else None
            )
            if isinstance(ip_ifaces, dict):
                fallback_private: str | None = None
                for iface in ip_ifaces.values():
                    if not isinstance(iface, dict):
                        continue
                    addrs = iface.get("IPv4Address")
                    if not isinstance(addrs, dict):
                        continue
                    for addr_obj in addrs.values():
                        if not isinstance(addr_obj, dict):
                            continue
                        ip = _extract_value(addr_obj.get("IPAddress"))
                        if not _is_valid_wan_ip(ip):
                            continue
                        ip_str = str(ip).strip()
                        if ipaddress.ip_address(ip_str).is_global:
                            return ip_str
                        if fallback_private is None:
                            fallback_private = ip_str
                if fallback_private is not None:
                    return fallback_private

        return None

    @staticmethod
    def _extract_wifi_ssid(raw: dict[str, Any]) -> str | None:
        """Extract the primary Wi-Fi SSID from TR-181 or TR-098."""
        for path in (
            f"{TR181_ROOT}.{PARAM_WIFI_SSID_TR181}",
            f"{TR098_ROOT}.{PARAM_WIFI_SSID_TR098}",
        ):
            val = _get_nested(raw, path)
            if isinstance(val, str) and val.strip():
                return val.strip()
        return None

    @staticmethod
    def _extract_optical_power(
        raw: dict[str, Any], paths: tuple[tuple[str, float], ...]
    ) -> float | None:
        """Extract optical power in dBm from TR-181 or common ONT vendor paths."""
        for path, divisor in paths:
            val = _safe_float(_get_nested(raw, path))
            if val is not None:
                return round(val / divisor, 4) if divisor != 1.0 else val
        return None

    def _normalize_device(self, raw: dict[str, Any]) -> dict[str, Any]:
        """Convert raw GenieACS device data into a flat dict.

        Manufacturer, model and serial fall back to the `_deviceId` the CPE sends
        in every Inform, so they are known before the DeviceInfo leaves are fetched.
        """
        device_id: str = raw.get("_id", "unknown")
        ident = raw.get("_deviceId")
        if not isinstance(ident, dict):
            ident = {}
        manufacturer = self._get_param(raw, PARAM_MANUFACTURER) or ident.get("_Manufacturer")
        model = self._get_param(raw, PARAM_MODEL) or ident.get("_ProductClass")
        serial = self._get_param(raw, PARAM_SERIAL) or ident.get("_SerialNumber")
        firmware = self._get_param(raw, PARAM_SOFTWARE_VERSION)
        hardware_version = self._get_param(raw, PARAM_HARDWARE_VERSION)
        uptime = self._get_param(raw, PARAM_UPTIME)
        wan_ip = self._extract_wan_ip(raw)
        wifi_ssid = self._extract_wifi_ssid(raw)
        optical_rx_power = self._extract_optical_power(raw, OPTICAL_RX_PATHS)
        optical_tx_power = self._extract_optical_power(raw, OPTICAL_TX_PATHS)
        last_inform = raw.get("_lastInform")
        raw_tags = raw.get("_tags")
        tags = (
            [str(t) for t in raw_tags if isinstance(t, str)]
            if isinstance(raw_tags, list)
            else []
        )

        return {
            "device_id": device_id,
            "root": self._detect_root(raw),
            "manufacturer": manufacturer,
            "model": model,
            "serial": serial,
            "firmware": firmware,
            "hardware_version": hardware_version,
            "uptime": uptime,
            "wan_ip": wan_ip,
            "wifi_ssid": wifi_ssid,
            "optical_rx_power": optical_rx_power,
            "optical_tx_power": optical_tx_power,
            "tags": tags,
            "last_inform": last_inform,
            "raw": raw,
        }

    # ------------------------------------------------------------------
    # HTTP helpers
    # ------------------------------------------------------------------

    async def _request(
        self,
        method: str,
        path: str,
        params: dict[str, str] | None = None,
        json_data: dict[str, Any] | None = None,
        timeout: int = DEFAULT_TIMEOUT,
    ) -> Any:
        """Execute an HTTP request against the NBI."""
        url = f"{self._nbi_url}{path}"
        request_timeout = aiohttp.ClientTimeout(total=timeout)
        try:
            async with self._session.request(
                method,
                url,
                params=params,
                json=json_data,
                headers=self._headers or None,
                timeout=request_timeout,
            ) as resp:
                if resp.status == 401:
                    raise GenieAcsAuthError("Invalid credentials for GenieACS NBI")
                resp.raise_for_status()
                if resp.content_type == "application/json":
                    return await resp.json()
                text = await resp.text()
                if text:
                    return json.loads(text)
                return None
        except GenieAcsAuthError:
            raise
        except (TimeoutError, aiohttp.ClientError) as err:
            raise GenieAcsConnectionError(
                f"Error communicating with GenieACS NBI at {url}: {err}"
            ) from err
        except (ValueError, json.JSONDecodeError) as err:
            raise GenieAcsError(
                f"Invalid JSON response from GenieACS NBI at {url}: {err}"
            ) from err
