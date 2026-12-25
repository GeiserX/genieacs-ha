---
title: "Entities, TR-181/TR-098 support, services, and automations"
description: "Reference for Online, WAN IP, uptime, diagnostic, and opt-in optical sensors, task buttons, refresh_object and set_parameter services, and offline alerts."
---

# Usage

## Entities

For each CPE device managed by GenieACS, the integration creates 16 entities:

| Entity | Type | Category | Description |
|--------|------|----------|-------------|
| Online | Binary Sensor | Primary | `on` when the device reported within the Online threshold (default 5 minutes) |
| WAN IP address | Sensor | Primary | External IP address from TR-098 IP/PPPoE or TR-181 IP/PPP interfaces |
| Uptime | Sensor | Primary | Device uptime in seconds |
| Firmware | Sensor | Diagnostic | Software version |
| Hardware version | Sensor | Diagnostic | Hardware revision |
| Manufacturer | Sensor | Diagnostic | Device manufacturer |
| Model | Sensor | Diagnostic | Device model name |
| Serial number | Sensor | Diagnostic | Device serial number |
| Last inform | Sensor | Diagnostic | UTC timestamp of the last CWMP inform |
| Wi-Fi SSID | Sensor | Diagnostic | Primary Wi-Fi SSID |
| Tags | Sensor | Diagnostic | Comma-separated GenieACS tags on the device |
| Optical RX power | Sensor | Diagnostic (opt-in) | Fiber receive power in `dBm` (disabled by default) |
| Optical TX power | Sensor | Diagnostic (opt-in) | Fiber transmit power in `dBm` (disabled by default) |
| Reboot | Button | Primary | Send a TR-069 reboot command to the device |
| Refresh parameters | Button | Diagnostic | Re-read `DeviceInfo` parameters from the device |
| Connection request | Button | Diagnostic | Send a lightweight summon (`getParameterValues` on `DeviceInfo.UpTime`) |

To enable the optical power sensors for a fiber ONT, open the device page in Home Assistant, expand **Diagnostic**, select the sensor, and enable it.

Buttons queue a task in GenieACS and send a connection request. A reachable device runs the task within seconds, and an unreachable device runs it at its next inform.

## TR-181 and TR-098

TR-069 devices use one of two parameter tree roots:

- **TR-181**: `Device.` (newer standard)
- **TR-098**: `InternetGatewayDevice.` (older standard)

The integration checks `Device.` first and `InternetGatewayDevice.` second. WAN IP extraction covers TR-098 `WANIPConnection` and `WANPPPConnection` across multiple connection instances, TR-181 `Device.PPP.Interface`, and TR-181 `Device.IP.Interface` (skipping loopback and preferring globally routable addresses). [How it works](how-it-works.md#parameters) lists every path.

## Services

The integration registers two services for advanced TR-069 automations:

- `genieacs.refresh_object`: queue a `refreshObject` task for a specific `device_id` and `object_name` (for example `Device.DeviceInfo`).
- `genieacs.set_parameter`: queue a `setParameterValues` task for a `device_id`, `parameter_name`, `parameter_value`, and optional `parameter_type` (default `xsd:string`).

## Example automation

Notify when a router stops reporting to GenieACS for 10 minutes. With the default 5-minute Online threshold, the sensor turns off after 5 minutes and the trigger waits 5 more minutes. Replace the entity ID with your device's Online sensor:

```yaml
automation:
  - alias: "Router offline"
    triggers:
      - trigger: state
        entity_id: binary_sensor.acme_router_x1_online
        to: "off"
        for: "00:05:00"
    actions:
      - action: notify.notify
        data:
          message: "The router has not reported to GenieACS for 10 minutes."
```
