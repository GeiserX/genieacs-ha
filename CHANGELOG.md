# Changelog

All notable changes to this project are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.0] - 2026-12-14

### Added
- **Options flow**: configure the polling interval (10 to 3600 seconds) and the Online threshold (30 to 86400 seconds) from the Home Assistant UI, with automatic entry reload.
- **Reconfigure flow**: update the NBI URL, HTTP Basic auth credentials, and SSL certificate verification without removing the integration.
- **Reauthentication flow**: when the NBI returns HTTP 401 during polling, the coordinator raises `ConfigEntryAuthFailed` and Home Assistant prompts for updated credentials.
- **SSL verification option**: optional `verify_ssl` toggle in setup and reconfigure flows for HTTPS reverse proxies with self-signed certificates.
- **Diagnostics support**: config entry and per-device diagnostics downloads with automatic redaction of credentials, authorization headers, and TR-069 Wi-Fi and CWMP passwords.
- **Dynamic device discovery**: newly registered CPEs appear automatically on the next poll without reloading the integration.
- **TR-181 and PPPoE WAN IP extraction**: resolves WAN IP across TR-098 IP and PPPoE connections, multi-instance WAN connections, TR-181 `Device.PPP.Interface`, and TR-181 `Device.IP.Interface` (skipping loopback and preferring globally routable addresses).
- **New sensors**: Last inform (`timestamp`), Hardware version, Wi-Fi SSID, Tags, and opt-in Optical RX power and Optical TX power (`dBm`, disabled by default).
- **Connection request button**: sends a lightweight `getParameterValues` summon task for `DeviceInfo.UpTime`.
- **Domain services**: `genieacs.refresh_object` and `genieacs.set_parameter` with full `services.yaml` definitions.
- **Device registry metadata**: populates `serial_number` and `hw_version` in `DeviceInfo`.
- **Repository quality guards**: `pyproject.toml` with `ruff`, `mypy`, and `pytest` settings, plus lint, type-check, and Python 3.12/3.13 coverage gates in CI.

### Fixed
- URL-encode GenieACS device IDs in `/devices/{id}/tasks` paths so IDs containing spaces, slashes, or `#` do not break requests.
- Add explicit HTTP timeouts (15s for reads, 20s for tasks) and wrap `TimeoutError` and invalid JSON responses into `GenieAcsError` subclasses.
- Replace deprecated `aiohttp.BasicAuth` usage with explicit `Authorization: Basic` headers.
- Validate NBI URLs (`http://` or `https://` with a host) during setup and reconfigure.
- Wrap button and service API errors into `HomeAssistantError` so Home Assistant displays a clean UI error.

## [1.0.3] - 2026-05-21

### Fixed
- Fall back to `_deviceId` fields when `DeviceInfo` leaves have not been fetched yet.
- Send dot-free `refreshObject` paths under the device's reported data model root only.

## [1.0.2] - 2026-04-15

### Changed
- Added HACS default store metadata and brand icons.

## [1.0.1] - 2026-03-20

### Fixed
- Improved documentation and test coverage.

## [1.0.0] - 2026-02-10

### Added
- Initial release with Online binary sensor, WAN IP, uptime, firmware, manufacturer, model, and serial number sensors, plus Reboot and Refresh parameters buttons.
