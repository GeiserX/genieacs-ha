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

- Discovers every CPE your GenieACS manages through the NBI REST API and creates one Home Assistant device per CPE.
- Online binary sensor: on when the device reported within the last 5 minutes.
- Sensors for WAN IP, uptime, firmware, manufacturer, model and serial number.
- Reboot and Refresh parameters buttons that send TR-069 tasks.
- Reads both TR-181 (`Device.`) and TR-098 (`InternetGatewayDevice.`) parameter trees.
- Optional HTTP Basic auth for the NBI; polls every 60 seconds.

## Quick start

1. In HACS, search for **GenieACS**, download it and restart Home Assistant. Or open it in HACS directly:

   [![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=GeiserX&repository=genieacs-ha&category=integration)

2. Go to **Settings > Devices & services > Add integration** and search for **GenieACS**.
3. Enter your NBI URL, for example `http://genieacs:7557`. If your NBI needs Basic auth, put it behind HTTPS and use an `https://` URL, so the credentials are not sent in clear text.

Manual install and what a working setup looks like are in [Getting started](https://geiserx.github.io/genieacs-ha/getting-started/).

## Documentation

The full documentation is at [geiserx.github.io/genieacs-ha](https://geiserx.github.io/genieacs-ha/).

- [Getting started](https://geiserx.github.io/genieacs-ha/getting-started/): prerequisites, HACS and manual install, configuration, first run
- [Usage](https://geiserx.github.io/genieacs-ha/usage/): the entities, TR-181 and TR-098, an example automation
- [How it works](https://geiserx.github.io/genieacs-ha/how-it-works/): every request to GenieACS, the parameter behind each sensor, where the credentials are kept
- [Troubleshooting](https://geiserx.github.io/genieacs-ha/troubleshooting/): each setup error and odd sensor with its fix, and what to put in a bug report
- [Development](https://geiserx.github.io/genieacs-ha/development/): tests, CI checks, building the docs, releases

## Related projects

GenieACS family: [genieacs-container](https://github.com/GeiserX/genieacs-container), [genieacs-ansible](https://github.com/GeiserX/genieacs-ansible), [genieacs-mcp](https://github.com/GeiserX/genieacs-mcp), [genieacs-services](https://github.com/GeiserX/genieacs-services), [genieacs-sim-container](https://github.com/GeiserX/genieacs-sim-container); the full list is in [genieacs-container's related projects](https://github.com/GeiserX/genieacs-container/blob/main/docs/related.md). Other Home Assistant integrations: [cashpilot-ha](https://github.com/GeiserX/cashpilot-ha), [duplicacy-ha](https://github.com/GeiserX/duplicacy-ha), [pumperly-ha](https://github.com/GeiserX/pumperly-ha).

## Support this project

**Disclosure.** The hosting and hardware links below are affiliate or referral links: if you sign up or buy through them, the maintainer earns a commission at no extra cost to you.

- Seeed's current referral promotions at [Seeed Studio](https://www.seeedstudio.com/?ref=z9chjIn) (code `z9chjIn`; they vary and are not always on): Home Assistant Green to run Home Assistant and this integration, and mini PCs to host GenieACS at home.
- 20% off your first plan at [Hostinger VPS](https://www.hostinger.com/vps-hosting?REFERRALCODE=ZETQINFOOMAB) (code `ZETQINFOOMAB`): a Linux VPS, ready for Docker, to run the GenieACS instance this integration reads.

Every GeiserX discount and way to help is on [geiserx.github.io/referrals](https://geiserx.github.io/referrals/), and the [support page](https://geiserx.github.io/genieacs-ha/support/) lists the offers that fit this integration.

[CashPilot](https://github.com/GeiserX/CashPilot) is a self-hosted dashboard that runs passive-income apps on hardware you already have. What it earns depends on your country, ISP and hardware. Its sign-up links are referral links that also support these projects.

A star on GitHub helps other people find the project. You can also back the work on [GitHub Sponsors](https://github.com/sponsors/geiserx), [Patreon](https://www.patreon.com/geiser) or [Buy Me a Coffee](https://www.buymeacoffee.com/geiser).

## License

[GPL-3.0-or-later](https://github.com/GeiserX/genieacs-ha/blob/main/LICENSE)
