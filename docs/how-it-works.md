---
title: "GenieACS NBI requests, TR-069 parameter paths, and security"
description: "How the integration polls GenieACS NBI on port 7557, maps TR-181 and TR-098 parameters, queues URL-encoded tasks, and redacts credentials in diagnostics."
---

# How it works

The integration never talks to a router directly. It reads device data from the GenieACS NBI (Northbound Interface) REST API on port 7557. When you press a button or call a service, it queues a task in GenieACS, which handles the TR-069 session.

## What talks to what

```mermaid
flowchart LR
    HA[Home Assistant<br/>GenieACS integration]
    N[GenieACS NBI<br/>port 7557]
    D[Routers, ONTs, gateways<br/>TR-069]
    HA -->|GET every 60 s<br/>POST a task on a button or service| N
    N <-->|CWMP| D
```

## What it asks GenieACS

| When | Request to the NBI |
|------|--------------------|
| You submit setup, reconfigure, or reauth | `GET /devices/?projection=_id&limit=1` (15 s timeout) |
| Each poll (default every 60 s) and after a task | `GET /devices/` with projected `_id`, `_deviceId`, `_lastInform`, `_registered`, `_tags`, `DeviceInfo`, `WANDevice`, `Device.IP.Interface`, `Device.PPP.Interface`, `Device.WiFi.SSID`, `InternetGatewayDevice.LANDevice.1.WLANConfiguration.1.SSID`, and `Device.Optical.Interface` |
| You press **Reboot** | `POST /devices/<encoded device ID>/tasks?connection_request=&timeout=3000` with `{"name": "reboot"}` (130 s timeout) |
| You press **Refresh parameters** | The same `POST` with `{"name": "refreshObject", "objectName": "<root>.DeviceInfo"}` under the device's reported root |
| You press **Connection request** | The same `POST` with `{"name": "getParameterValues", "parameterNames": ["<root>.DeviceInfo.UpTime"]}` |
| You call `genieacs.refresh_object` or `genieacs.set_parameter` | The same `POST` with a `refreshObject` or `setParameterValues` task body |

Device IDs are URL-encoded in task paths so IDs containing spaces, slashes, or `#` work safely. For tasks, GenieACS sends a connection request and waits up to 3 seconds. A reachable device runs the task at once, and an unreachable device runs it at its next inform.

## Parameters

Each value comes from GenieACS's stored copy of the device document, checked under `Device.` (TR-181) first and `InternetGatewayDevice.` (TR-098) second.

| Entity | Where the value comes from |
|--------|----------------------------|
| Online | GenieACS `_lastInform`: on when newer than the configured threshold (default 300 s) |
| Last inform | Parsed UTC timestamp from `_lastInform` (ISO-8601 or epoch milliseconds) |
| Firmware | `DeviceInfo.SoftwareVersion` |
| Hardware version | `DeviceInfo.HardwareVersion` |
| Manufacturer | `DeviceInfo.Manufacturer`, falling back to `_deviceId._Manufacturer` |
| Model | `DeviceInfo.ModelName`, falling back to `_deviceId._ProductClass` |
| Serial number | `DeviceInfo.SerialNumber`, falling back to `_deviceId._SerialNumber` |
| Uptime | `DeviceInfo.UpTime`, in seconds |
| WAN IP address | TR-098 `WANIPConnection` / `WANPPPConnection` `ExternalIPAddress`, TR-181 `Device.PPP.Interface.*.IPCP.LocalIPAddress`, or TR-181 `Device.IP.Interface.*.IPv4Address.*.IPAddress` (skipping loopback, preferring globally routable IPs) |
| Wi-Fi SSID | `Device.WiFi.SSID.1.SSID` or `InternetGatewayDevice.LANDevice.1.WLANConfiguration.1.SSID` |
| Tags | GenieACS `_tags` array, joined with `, ` |
| Optical RX power | `Device.Optical.Interface.1.OpticalSignalLevel` (thousandths of dBm), `Device.Optical.Interface.1.RxPower`, or TR-098 ONT vendor paths (`X_GponInterafceConfig.RXPower`, `X_HW_OpticalInfo.RxPower`, `X_ZTE-COM_OpticalInfo.RxPower`) |
| Optical TX power | `Device.Optical.Interface.1.TransmitOpticalLevel` (thousandths of dBm), `Device.Optical.Interface.1.TxPower`, or TR-098 ONT vendor paths (`X_GponInterafceConfig.TXPower`, `X_HW_OpticalInfo.TxPower`, `X_ZTE-COM_OpticalInfo.TxPower`) |

## What Home Assistant gets

- One device per GenieACS CPE, identified by its GenieACS `_id`, with manufacturer, model, serial number, hardware version, software version, and a configuration link to the NBI URL.
- 16 entities per device with unique IDs of the form `<device ID>_<key>`.
- New devices that GenieACS learns about later are added automatically on the next coordinator poll.
- When a poll fails because the NBI is unreachable, entities turn unavailable until the next successful poll. When the NBI returns HTTP 401, Home Assistant triggers the reauthentication flow.

## Credentials and access

- The NBI URL, optional username and password, and `verify_ssl` setting are stored in Home Assistant's config entry storage.
- Credentials are sent in an `Authorization: Basic` header on every request only when both username and password are set. Use an `https://` URL whenever credentials are enabled.
- Config entry and device diagnostics redact usernames, passwords, `Authorization` headers, and TR-069 keys such as `PreSharedKey`, `KeyPassphrase`, `Password`, and `ConnectionRequestPassword`.
- Anyone who can press buttons or invoke services in Home Assistant can reboot or modify a device.
