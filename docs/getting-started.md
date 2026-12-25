---
title: "Install from HACS and configure the GenieACS NBI URL"
description: "Install GenieACS from the HACS default store or manually, enter your NBI URL, optional Basic auth, and SSL verification, and tune poll and online options."
---

# Getting started

## Prerequisites

- A running GenieACS instance whose NBI Home Assistant can reach (default port `7557`)
- One or more CPE devices connected to GenieACS via TR-069
- [HACS](https://hacs.xyz/) installed, if you install through HACS

## Install with HACS

GenieACS is in the HACS default store, so you do not need to add a custom repository.

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=GeiserX&repository=genieacs-ha&category=integration)

1. Open HACS in Home Assistant.
2. Search for **GenieACS** and open it.
3. Click **Download**.
4. Restart Home Assistant.

## Install manually

1. Copy the `custom_components/genieacs` folder into your Home Assistant `config/custom_components/` directory.
2. Restart Home Assistant.

## Configure

1. Go to **Settings > Devices & services > Add integration**.
2. Search for **GenieACS**.
3. Enter your NBI URL, for example `http://genieacs:7557`. The URL must start with `http://` or `https://`.
4. If your NBI requires authentication, enter the HTTP Basic auth username and password. Basic auth sends credentials in plain text on the network, so use an `https://` URL whenever you set credentials.
5. Leave **Verify SSL certificate** enabled unless your HTTPS reverse proxy uses a self-signed certificate.
6. Submit the form. The integration tests the connection and discovers all managed devices.

If the URL has an invalid scheme, the form reports an invalid URL. If the NBI is down, it reports "Unable to connect to the GenieACS NBI". Wrong credentials report "Invalid credentials". Each NBI URL can be added once.

## Options, reconfigure, and reauthentication

- Open **Settings > Devices & services > GenieACS > Configure** to change the poll interval (10 to 3600 seconds, default 60) and the Online threshold (30 to 86400 seconds, default 300). Saving reloads the integration automatically.
- Open the three-dot menu on the GenieACS entry and choose **Reconfigure** to update the NBI URL, credentials, or SSL verification setting without removing the integration.
- If the NBI starts returning HTTP 401 after credentials rotate, Home Assistant flags the integration and prompts you to enter the new username and password.

## What working looks like

Under **Settings > Devices & services > GenieACS**, Home Assistant lists one device per CPE, named `<manufacturer> <model>` (or its serial number if either is missing). Each device has 16 entities: the Online binary sensor, 12 sensors (2 optical sensors disabled by default), and 3 buttons. [Usage](usage.md) lists every entity. New devices that register in GenieACS appear on the next poll automatically.
