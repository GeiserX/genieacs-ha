---
title: "Fix NBI connection, auth, offline, Unknown, and task issues"
description: "Resolve invalid URL, NBI connection and SSL errors, HTTP 401 reauth prompts, unavailable entities, offline false alarms, Unknown sensors, and queued tasks."
---

# Troubleshooting

## Invalid URL

The setup and reconfigure forms require an `http://` or `https://` URL with a host, for example `http://genieacs:7557`. Leading and trailing whitespace and trailing slashes are removed automatically.

## Unable to connect to the GenieACS NBI

The form shows this error when Home Assistant cannot reach the URL or the request times out after 15 seconds. It also appears if SSL verification fails or the NBI returns an HTTP error other than 401.

- The form defaults to `http://localhost:7557`. On Home Assistant OS and in Docker, `localhost` is Home Assistant's own container. Use the hostname or IP address of the machine running GenieACS.
- Use the NBI port (`7557` by default), not the GenieACS UI port (`3000`) or the CWMP port (`7547`).
- If you use an HTTPS reverse proxy with a self-signed certificate, uncheck **Verify SSL certificate** in setup or **Reconfigure**.
- From the Home Assistant host, this command must print a JSON list:

  ```bash
  curl 'http://genieacs:7557/devices/?projection=_id&limit=1'
  ```

## Invalid credentials

The NBI returned HTTP 401. Check the username and password. Credentials are sent only when both fields are filled in. If credentials rotated after initial setup, Home Assistant triggers the reauthentication flow automatically so you can update them in place.

## This GenieACS instance is already configured

Each NBI URL can be added once. Trailing slashes are removed before comparison, so `http://genieacs:7557/` and `http://genieacs:7557` match the same instance. Use **Reconfigure** on the existing entry to change its URL or credentials.

## Entities are unavailable

- All entities unavailable: the last poll failed because the NBI is down, timed out, or returned an error. The Home Assistant log records `Cannot reach GenieACS NBI` or `Error fetching GenieACS devices`. Entities recover automatically on the next successful poll.
- One device's entities unavailable: GenieACS no longer lists that device, usually because it was removed from the ACS.

## Online is off although the device works

Online is `on` when the device reported within the configured Online threshold (default 300 seconds). If your device's `ManagementServer.PeriodicInformInterval` is longer than 300 seconds, Online turns off between reports.

Either raise **Online threshold** under **Settings > Devices & services > GenieACS > Configure**, or lower `PeriodicInformInterval` in GenieACS.

## A sensor shows Unknown

The integration displays what GenieACS has stored. If a parameter is missing on the device's page in the GenieACS UI, it will also be Unknown in Home Assistant.

- For Firmware, Hardware version, or Uptime, press **Refresh parameters** on the device.
- For WAN IP address, the integration checks TR-098 `WANIPConnection` and `WANPPPConnection`, TR-181 `Device.PPP.Interface`, and TR-181 `Device.IP.Interface`. If a supported path is empty in GenieACS, call `genieacs.refresh_object` on that WAN object. If your device stores its external IP under an unsupported vendor subtree, inspect the device diagnostics download and open an issue with the path so extractor support can be added.
- Optical RX and TX power sensors are disabled by default. Enable them on the device page under **Diagnostic** for fiber ONTs.

## Reboot, Refresh parameters, or Connection request does nothing

GenieACS queued the task, and the device did not answer the 3-second connection request (often because it sits behind NAT). The task runs at the device's next inform. You can inspect queued tasks at `http://genieacs:7557/tasks/?query={"device":"<device ID>"}`.

If Home Assistant cannot reach the NBI at all when you press a button, Home Assistant displays an error notification.

## Reporting a bug

Open an [issue](https://github.com/GeiserX/genieacs-ha/issues) with:

- the Home Assistant version and integration version (`version` in `custom_components/genieacs/manifest.json`)
- the GenieACS version
- the device manufacturer, model, and data model (`Device.` or `InternetGatewayDevice.`)
- the redacted diagnostics download from Home Assistant (**Download diagnostics** on the integration or device page)
- relevant debug log lines from `custom_components.genieacs`:

  ```yaml
  logger:
    logs:
      custom_components.genieacs: debug
  ```

Review the download and remove any remaining credentials, public IP addresses, or serial numbers before pasting. Report security issues through the [security policy](https://github.com/GeiserX/genieacs-ha/blob/main/SECURITY.md), never in a public issue.
