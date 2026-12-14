<p align="center">
  <img src="https://raw.githubusercontent.com/GeiserX/genieacs-ha/main/docs/images/banner.svg" alt="GenieACS for Home Assistant" width="900"/>
</p>

# GenieACS for Home Assistant

[![Tests](https://github.com/GeiserX/genieacs-ha/actions/workflows/tests.yml/badge.svg)](https://github.com/GeiserX/genieacs-ha/actions/workflows/tests.yml)
[![License](https://img.shields.io/github/license/GeiserX/genieacs-ha.svg)](https://github.com/GeiserX/genieacs-ha/blob/main/LICENSE)
[![codecov](https://codecov.io/gh/GeiserX/genieacs-ha/graph/badge.svg)](https://codecov.io/gh/GeiserX/genieacs-ha)
[![HACS](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/integration)
[![GitHub Stars](https://img.shields.io/github/stars/GeiserX/genieacs-ha.svg)](https://github.com/GeiserX/genieacs-ha/stargazers)
[![Member of OwnDataClub](https://owndata.club/assets/badge/member.svg)](https://owndata.club/projects/genieacs/)

A Home Assistant custom integration for managing TR-069 CPE devices (routers, ONTs, gateways) through a [GenieACS](https://genieacs.com/) instance. It reads the GenieACS Northbound Interface (NBI) REST API and brings every managed device into Home Assistant.

<p align="center">
  <img src="https://raw.githubusercontent.com/GeiserX/genieacs-ha/main/docs/images/device-page.png" alt="A GenieACS CPE device page in Home Assistant: online state, uptime, WAN IP, firmware, manufacturer and model, with Reboot and Refresh parameters buttons" width="700"/>
</p>

## Features

- Discovers every CPE your GenieACS manages through the NBI REST API and adds new devices automatically on subsequent polls.
- Online binary sensor with configurable threshold (default 5 minutes) and Last inform timestamp sensor.
- Sensors for WAN IP (TR-098 IP/PPPoE and TR-181 IP/PPP), uptime, firmware, hardware version, manufacturer, model, serial number, Wi-Fi SSID, GenieACS tags, and opt-in fiber optical RX/TX power.
- Reboot, Refresh parameters, and Connection request buttons that queue TR-069 tasks.
- Domain services (`genieacs.refresh_object` and `genieacs.set_parameter`) for custom TR-069 automations.
- Options flow (poll interval and Online threshold), reconfigure flow, automatic reauthentication on HTTP 401, optional SSL verification toggle, and redacted diagnostics downloads.

## Quick start

1. In HACS, search for **GenieACS**, download it, and restart Home Assistant. Or open it in HACS directly:

   [![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=GeiserX&repository=genieacs-ha&category=integration)

2. Go to **Settings > Devices & services > Add integration** and search for **GenieACS**.
3. Enter your NBI URL, for example `http://genieacs:7557`. If your NBI needs Basic auth, put it behind HTTPS and use an `https://` URL so credentials are not sent in clear text.

Manual install and what a working setup looks like are in [Getting started](https://geiserx.github.io/genieacs-ha/getting-started/).

## Documentation

The full documentation is at [geiserx.github.io/genieacs-ha](https://geiserx.github.io/genieacs-ha/).

- [Getting started](https://geiserx.github.io/genieacs-ha/getting-started/): prerequisites, HACS and manual install, configuration, options, reconfigure, and reauth
- [Usage](https://geiserx.github.io/genieacs-ha/usage/): entities, services, TR-181 and TR-098 support, and an example automation
- [How it works](https://geiserx.github.io/genieacs-ha/how-it-works/): NBI requests, parameter paths, diagnostics redaction, and credentials
- [Troubleshooting](https://geiserx.github.io/genieacs-ha/troubleshooting/): setup errors, sensor issues, and bug reports
- [Development](https://geiserx.github.io/genieacs-ha/development/): tests, linting, type checking, docs build, and releases

## Related projects

GenieACS family: [genieacs-container](https://github.com/GeiserX/genieacs-container), [genieacs-ansible](https://github.com/GeiserX/genieacs-ansible), [genieacs-mcp](https://github.com/GeiserX/genieacs-mcp), [genieacs-services](https://github.com/GeiserX/genieacs-services), [genieacs-sim-container](https://github.com/GeiserX/genieacs-sim-container); the full list is in [genieacs-container's related projects](https://github.com/GeiserX/genieacs-container/blob/main/docs/related.md). Other Home Assistant integrations: [cashpilot-ha](https://github.com/GeiserX/cashpilot-ha), [duplicacy-ha](https://github.com/GeiserX/duplicacy-ha), [pumperly-ha](https://github.com/GeiserX/pumperly-ha).

## Useful tools & discounts

If you are running GenieACS at home, these tools and discounts pair well with this integration:

- **[Seeed Studio](https://www.seeedstudio.com/?ref=z9chjIn)** — Home Assistant Green to run Home Assistant and this integration, and mini PCs to host GenieACS at home.
- **[Hostinger VPS](https://www.hostinger.com/vps-hosting?REFERRALCODE=ZETQINFOOMAB)** — a Docker-ready Linux VPS to run the GenieACS instance this integration reads; **up to 20% off** your first 12+ month plan (code `ZETQINFOOMAB`).
- **[CashPilot](https://github.com/GeiserX/CashPilot)** — another project by the same author: a self-hosted dashboard that puts idle homelab hardware to work.
- More tools and discounts across GeiserX projects: **[geiserx.github.io/referrals](https://geiserx.github.io/referrals/)**.

<sub>Some links above may be affiliate links — if you use them, the author may earn a small commission at no extra cost to you, which helps keep this project maintained. Direct support: [GitHub Sponsors](https://github.com/sponsors/geiserx) · [Buy Me a Coffee](https://www.buymeacoffee.com/geiser).</sub>

## License

Open-source use is licensed under [GPL-3.0-or-later](https://github.com/GeiserX/genieacs-ha/blob/main/LICENSE).

**Commercial Licensing:** Want to embed or bundle this project inside a closed-source or proprietary product without GPL-3.0 copyleft obligations? Commercial licenses are available — contact [acsdesk@protonmail.com](mailto:acsdesk@protonmail.com).
