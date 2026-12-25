---
title: "End-to-end Home Assistant verification and journey report"
description: "Walkthrough of config, reconfigure, reauth, options, entities, services, dynamic discovery, and diagnostics tested against real Home Assistant and mock NBI."
---

# User journey report

Date: 2026-12-14
Build walked: `custom_components/genieacs` `v1.1.0` (branch `feat/upgrade-and-tidy-v1.1.0`)
Runtime: real `homeassistant==2025.1.4` on Python 3.12.14 against a live `aiohttp` HTTP server simulating the GenieACS NBI REST API on localhost.

## Surfaces and personas

| Surface | Entry point | Origin | Persona |
|---------|-------------|--------|---------|
| Manual install | Copy `custom_components/genieacs/` into HA `config/custom_components/` | `docs/getting-started.md` | Self-hosting user |
| HA Config flow | Add integration `genieacs` | `docs/getting-started.md` | New user |
| HA Entities & device page | Device registry + sensor/binary_sensor/button states | `docs/usage.md` | New & advanced user |
| HA Services | `genieacs.refresh_object`, `genieacs.set_parameter` | `docs/usage.md`, `services.yaml` | Advanced user |
| HA Options, Reconfigure, Reauth | Entry options, reconfigure flow, 401 reauth flow | `docs/getting-started.md` | Self-hosting user |
| HA Diagnostics | Config entry & device diagnostics downloads | `docs/troubleshooting.md` | Self-hosting user |
| Unit test & lint CLI | `ruff`, `mypy`, `pytest` | `docs/development.md` | Contributor |

## Journey results

| # | Journey | Surface | Outcome | Evidence |
|---|---------|---------|---------|----------|
| 0 | Install custom component and load manifest in real HA | Manual install | **done** | HA loaded `custom_components/genieacs` `v1.1.0` with no errors |
| 1 | Submit malformed NBI URL (`not-a-url`) | Config flow | **done** | Returned form error `nbi_url: invalid_url` |
| 2 | Submit unreachable NBI URL (`http://127.0.0.1:1`) | Config flow | **done** | Returned form error `base: cannot_connect` |
| 3 | Submit wrong Basic auth password | Config flow | **done** | Returned form error `base: invalid_auth` |
| 4 | Complete setup with valid URL and Basic auth, then discover TR-181 ONT and TR-098 PPPoE router | Config flow + Entities | **done** | Entry `LOADED`, 2 devices created, WAN IPs (`81.2.69.142`, `203.0.113.55`), SSID, tags, hardware version populated, optical sensors disabled by default |
| 5 | Attempt to add duplicate NBI URL | Config flow | **done** | Aborted with `already_configured` |
| 6 | Press Reboot, Refresh parameters, and Connection request buttons on device with `/` in `_id` | Button entities | **done** | All 3 POST tasks reached NBI with URL-encoded `_id` (`001122-FiberONT/1-SN100`) and expected payloads |
| 7 | Call `genieacs.refresh_object` and `genieacs.set_parameter` | Services | **done** | Trailing dot stripped (`Device.Optical`), `setParameterValues` queued with `xsd:unsignedInt` |
| 8 | Register a new CPE in GenieACS and poll | Dynamic discovery | **done** | `binary_sensor.newmfg_fastbox_online` appeared (`on`) without reload |
| 9 | Simulate ACS HTTP 500 outage and recovery | Coordinator | **done** | Entities transitioned to `unavailable` on 500 and returned to `on` after recovery |
| 10 | Download config entry and device diagnostics | Diagnostics | **done** | `username`, `password`, and `KeyPassphrase` replaced with `**REDACTED**` |
| 11 | Change `online_threshold` to 10800 s via Options flow | Options flow | **done** | Entry reloaded and 2-hour-old device transitioned from `off` to `on` |
| 12 | Update `verify_ssl` via Reconfigure flow with blank password | Reconfigure flow | **done** | Aborted with `reconfigure_successful`, existing password preserved, `verify_ssl` set to `False` |
| 13 | Rotate NBI password so poll hits HTTP 401, then complete Reauth flow | Reauth flow | **done** | Coordinator triggered reauth flow, submitting new credentials aborted with `reauth_successful` and reloaded entry |
| 14 | Unload integration entry | Lifecycle | **done** | Platforms unloaded and domain services unregistered cleanly |

## Findings

| Severity | Finding | Evidence | Status |
|----------|---------|----------|--------|
| **blocker** | `custom_components/genieacs/sensor.py` imported `UnitOfPower.DBM`, which does not exist in real Home Assistant (`AttributeError: type object 'UnitOfPower' has no attribute 'DBM'`). Unit tests missed it because `tests/conftest.py` mocked `UnitOfPower.DBM`. | First real-HA run crashed on platform import during Journey 4. | **Fixed** (`SIGNAL_STRENGTH_DECIBELS_MILLIWATT` in `sensor.py` and `tests/conftest.py`). Re-walked all 15 journeys: all passed. |

## What held

- URL encoding for device IDs containing `/` and spaces worked end to end through real Home Assistant's button and service calls.
- Real Home Assistant's options reload listener, reconfigure flow, and 401-triggered reauth flow all completed without deprecation warnings.
- Dynamic device discovery added newly registered CPEs on the next coordinator refresh without manual reload.
- Diagnostics redaction stripped credentials and nested TR-069 Wi-Fi passphrases.

## Unverified areas

- Physical TR-069 CPE hardware (real ISP router/ONT behind CWMP) was simulated by an in-process HTTP NBI server rather than a live GenieACS + MongoDB + CPE stack.
- Browser UI layout in Home Assistant's Lovelace frontend (visual rendering, keyboard navigation, screen reader) was not walked with a browser.
- HACS store download UI flow requires a live HACS instance. HACS repository metadata is checked by `validate-hacs` in CI.

## What an agent cannot judge

Agents cannot judge how clear the options labels feel to a first-time Home Assistant user or how a real screen reader announces them. Production polling latency against thousands of CPEs also needs real user testing.

Tell us where you paused, guessed, waited, or saw a result you did not trust.
