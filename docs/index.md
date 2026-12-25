---
title: "GenieACS Home Assistant integration for TR-069 routers"
description: "Monitor and control GenieACS TR-069 routers, ONTs, and gateways in Home Assistant with Online, WAN IP, uptime, firmware, optical power, and task buttons."
hide:
  - navigation
---

# GenieACS for Home Assistant { .gha-visually-hidden }

<p align="center">
  <img src="images/banner.svg" alt="genieacs-ha: your routers, right inside Home Assistant" width="100%">
</p>

<p align="center">
  <a href="https://hacs.xyz/"><img alt="HACS: Default" src="https://img.shields.io/badge/HACS-Default-41BDF5?style=flat-square"></a>
  <a href="https://github.com/GeiserX/genieacs-ha/stargazers"><img alt="GitHub Stars" src="https://img.shields.io/github/stars/GeiserX/genieacs-ha?style=flat-square&logo=github"></a>
  <a href="https://github.com/GeiserX/genieacs-ha/releases"><img alt="Release" src="https://img.shields.io/github/v/release/GeiserX/genieacs-ha?style=flat-square"></a>
  <a href="https://github.com/GeiserX/genieacs-ha/blob/main/LICENSE"><img alt="License: GPL-3.0-or-later" src="https://img.shields.io/github/license/GeiserX/genieacs-ha?style=flat-square"></a>
</p>

---

**genieacs-ha** brings the routers, ONTs, and gateways that your [GenieACS](https://genieacs.com/) server manages into Home Assistant. Each CPE becomes a Home Assistant device with an Online sensor, WAN IP, uptime, firmware, hardware version, Wi-Fi SSID, tags, opt-in optical power sensors, and task buttons. It polls the GenieACS NBI on a configurable schedule and installs nothing on the routers. Start with [Getting started](getting-started.md), then read [Usage](usage.md) for entities, services, and automations.

<div class="grid cards" markdown>

-   :material-download: **[Install with HACS](getting-started.md#install-with-hacs)**

    ---

    Search for GenieACS in HACS, download it, and restart Home Assistant. A manual copy works too.

-   :material-play-circle-outline: **[First run](getting-started.md#configure)**

    ---

    Enter the NBI URL, optional credentials, and SSL verification setting, then tune poll options if needed.

-   :material-home-assistant: **[Usage](usage.md)**

    ---

    All 16 entities per device, TR-181 and TR-098 support, domain services, and example automations.

-   :material-cogs: **[How it works](how-it-works.md)**

    ---

    Every NBI request, every TR-069 parameter path, diagnostics redaction, and credential handling.

</div>

## What you get in Home Assistant

For each device that GenieACS manages, Home Assistant creates one device named after its manufacturer and model, with 16 entities:

- **Online** binary sensor: on while the device has reported within the configured threshold (default 5 minutes).
- **WAN IP address** and **Uptime** sensors.
- **Firmware**, **Hardware version**, **Manufacturer**, **Model**, **Serial number**, **Last inform**, **Wi-Fi SSID**, and **Tags** diagnostic sensors.
- **Optical RX power** and **Optical TX power** diagnostic sensors (in `dBm`, disabled by default for non-fiber devices).
- **Reboot**, **Refresh parameters**, and **Connection request** buttons that queue TR-069 tasks in GenieACS.

[Usage](usage.md#entities) lists every entity, and [How it works](how-it-works.md#parameters) maps each sensor to its TR-069 path.

## How it runs

```mermaid
flowchart LR
    HA[Home Assistant<br/>GenieACS integration]
    N[GenieACS NBI<br/>port 7557]
    D[Routers, ONTs, gateways<br/>TR-069]
    HA -->|GET every 60 s<br/>POST a task on a button or service| N
    N <-->|CWMP| D
```

- One NBI request per poll returns every device that GenieACS manages.
- New devices that GenieACS registers later appear automatically on the next poll without a manual reload.
- Pressing a button or calling a service queues a task in GenieACS and sends a connection request. A reachable device runs it within seconds, and an unreachable device runs it at its next inform.
- The integration never connects to a router directly. It reads what GenieACS has stored.

## What it does not do

- It does not provide dedicated UI forms for port forwards or firmware uploads. Use the GenieACS UI for fleet provisioning, `genieacs.set_parameter` for targeted TR-069 changes, or [genieacs-mcp](https://geiserx.github.io/genieacs-mcp/) for assistant-driven management.

## Privacy and security

- It sends requests to the NBI URL you enter and nowhere else. There is no cloud service and no telemetry.
- The NBI URL and optional credentials stay in Home Assistant's config entry storage. Basic auth is readable on the network unless you use an `https://` URL.
- Diagnostics downloads redact usernames, passwords, authorization headers, and TR-069 Wi-Fi or CWMP passphrases.
- Anyone who can press buttons or call services in Home Assistant can reboot or update a device. Keep Reboot buttons off shared dashboards. [How it works](how-it-works.md#credentials-and-access) has the details.

## Getting help

- Setup fails or a sensor looks wrong: see [Troubleshooting](troubleshooting.md).
- Something else: open an [issue](https://github.com/GeiserX/genieacs-ha/issues) with the details listed in [Reporting a bug](troubleshooting.md#reporting-a-bug). Report security issues through the [security policy](https://github.com/GeiserX/genieacs-ha/blob/main/SECURITY.md), never in a public issue.
- Running the tests or sending a fix: see [Development](development.md).

## The GenieACS family

[genieacs-container](https://geiserx.github.io/genieacs-container/) runs GenieACS in Docker or Kubernetes, and [genieacs-sim-container](https://github.com/GeiserX/genieacs-sim-container) simulates devices for testing. [genieacs-mcp](https://geiserx.github.io/genieacs-mcp/) lets an AI assistant manage them, [genieacs-ansible](https://github.com/GeiserX/genieacs-ansible) manages them from Ansible, and [genieacs-services](https://github.com/GeiserX/genieacs-services) runs GenieACS under systemd or Supervisord. The full list is on [genieacs-container's related projects](https://geiserx.github.io/genieacs-container/related/) page.

## Useful tools & discounts

Home Assistant hardware, a VPS for your GenieACS instance, and other tools from the same author: see [Tools & Discounts](tools.md).

## License

genieacs-ha is released under the [GPL-3.0-or-later](https://github.com/GeiserX/genieacs-ha/blob/main/LICENSE) license.
