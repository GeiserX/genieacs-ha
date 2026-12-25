---
title: "Repository audit report: security, lint, and CI hardening"
description: "Audit summary for v1.1.0 covering URL-encoded device IDs, SSL verification, redacted diagnostics, TR-181 WAN IP extraction, ruff, mypy, and CI coverage gates."
---

# Tidy-repo audit report

Date: 2026-12-14
Target: `GeiserX/genieacs-ha` (`v1.0.3` -> `v1.1.0`)

## Scope and map

Mapped in scope:

- `custom_components/genieacs/` (`__init__.py`, `api.py`, `coordinator.py`, `config_flow.py`, `diagnostics.py`, `services.py`, `services.yaml`, `entity.py`, `binary_sensor.py`, `sensor.py`, `button.py`, `const.py`, `strings.json`, `translations/en.json`, `manifest.json`)
- `tests/` (all unit tests and HA shims in `conftest.py`)
- `.github/workflows/tests.yml`, `requirements-test.txt`, `pyproject.toml`, `.gitignore`, `CHANGELOG.md`
- Living docs: `README.md`, `CLAUDE.md`, `AGENTS.md`, `docs/index.md`, `docs/getting-started.md`, `docs/usage.md`, `docs/how-it-works.md`, `docs/troubleshooting.md`, `docs/development.md`, `zensical.toml`

Out of scope:

- `custom_components/genieacs/brand/` and `docs/images/` (binary brand assets)
- `overrides/main.html` and `docs/stylesheets/theme.css` (shared Zensical theme assets)
- `.github/scripts/site-check.py` and `.github/workflows/docs.yml` (shared docs template)
- `LICENSE` and `SECURITY.md`

## Baseline recorded

- `pytest tests/ -v --cov=custom_components`: 150 passed, 100% coverage, 3 deprecation warnings (`aiohttp.BasicAuth`, `auth=` kwarg, `pytest-asyncio` fixture loop scope).
- `ruff check custom_components tests`: 45 errors (unused imports, unsorted imports, `FURB162`).
- `mypy --ignore-missing-imports custom_components`: 1 error (`config_flow.py:28` `domain=DOMAIN` kwarg).

## Lenses run and verified findings

| Lens | Finding | Resolution |
|------|---------|------------|
| Security | `api.py` interpolated raw `device_id` into `/devices/{device_id}/tasks`, breaking on spaces, slashes, or `#`. | URL-encode with `urllib.parse.quote(device_id, safe="")`. |
| Security | No `verify_ssl` toggle for self-signed HTTPS reverse proxies. | Added `CONF_VERIFY_SSL` (default `True`) in setup and reconfigure flows. |
| Security | No diagnostics redaction support. | Added `diagnostics.py` redacting credentials, `Authorization`, and TR-069 passphrases. |
| Correctness | HTTP requests had no timeout and did not catch `TimeoutError` or `JSONDecodeError`. | Added 15 s read / 20 s task timeouts and wrapped both into `GenieAcsError` subclasses. |
| Correctness | HTTP 401 during coordinator polling raised `UpdateFailed` instead of `ConfigEntryAuthFailed`. | Coordinator now raises `ConfigEntryAuthFailed`, triggering HA's reauth flow. |
| Correctness | `config_flow.py` accepted malformed URLs without `http://` or `https://`. | Added `_validate_and_normalize_url` returning `invalid_url`. |
| Correctness | Button press API failures leaked raw `GenieAcsError` instead of `HomeAssistantError`. | Wrapped `GenieAcsError` into `HomeAssistantError` in `button.py` and `services.py`. |
| Correctness | `WAN IP address` only checked TR-098 `WANIPConnection.1`, leaving TR-181 and PPPoE devices empty. | Added extraction for TR-098 PPPoE, multi-instance WAN connections, TR-181 `PPP.Interface`, and TR-181 `IP.Interface` (preferring globally routable IPs). |
| Correctness | New GenieACS devices required manual integration reload. | Added coordinator listeners for dynamic device discovery across all three platforms. |
| Correctness | Real HA E2E check caught `UnitOfPower.DBM` (`AttributeError` in real Home Assistant). | Switched optical sensors to `SIGNAL_STRENGTH_DECIBELS_MILLIWATT`. |
| Dead weight & lint | 45 ruff errors (unused imports including `aiohttp`, `DOMAIN`, `Any`, unsorted imports) and `aiohttp.BasicAuth` deprecation warnings. | Cleaned all imports and replaced `aiohttp.BasicAuth` with explicit `Authorization: Basic` headers. |
| Structure & HA standards | `entity.py` read private `client._nbi_url`, `DataUpdateCoordinator` omitted `config_entry`, and options/reconfigure/reauth flows or services were missing. | Added public `client.nbi_url`, passed `config_entry`, added options/reconfigure/reauth flows, `serial_number`/`hw_version` in `DeviceInfo`, and `refresh_object`/`set_parameter` services. |
| Repo hygiene & CI | No `pyproject.toml`, no ruff/mypy CI gate, no `--cov-fail-under=90`, missing cache ignores in `.gitignore`, no `CHANGELOG.md`. | Added `pyproject.toml`, CI `lint` job, Python 3.12+3.13 test matrix with 90% coverage gate, updated `.gitignore`, and added `CHANGELOG.md`. |

## Guards added

| Guard | Location | Red proof |
|-------|----------|-----------|
| `ruff check custom_components tests` | `pyproject.toml`, `.github/workflows/tests.yml` | Failed with 45 errors on the baseline `v1.0.3` codebase before fixes. |
| `mypy custom_components` | `pyproject.toml`, `.github/workflows/tests.yml` | Failed with 1 type error on baseline `config_flow.py:28` before fixes. |
| `pytest --cov-fail-under=90` | `.github/workflows/tests.yml` | Enforces >=90% coverage on every PR across Python 3.12 and 3.13 (current: 96.96%). |
| Real Home Assistant import/E2E walk | `docs/user-journeys.md` | Failed immediately on `UnitOfPower.DBM` against `homeassistant==2025.1.4` before switching to `SIGNAL_STRENGTH_DECIBELS_MILLIWATT`. |
| `zensical build --strict` + `site-check.py` | `.github/workflows/docs.yml` | Verified locally with 0 errors and all pages linked in `zensical.toml`. |

## Contract inventory (before vs after)

All `v1.0.3` public contracts remain intact and backward-compatible:

- Domain `genieacs`, config entry key `nbi_url`, optional `username`/`password`, default poll 60 s, default online threshold 300 s.
- All 9 existing entity unique IDs (`<device_id>_online`, `wan_ip`, `uptime`, `firmware`, `manufacturer`, `model`, `serial`, `reboot`, `refresh`) and device identifier `(DOMAIN, device_id)` are unchanged.
- All new features (options flow, reconfigure flow, reauth flow, `verify_ssl`, diagnostics, dynamic discovery, 6 new sensors, `summon` button, `refresh_object` and `set_parameter` services) are strictly additive.

## Blocked units and open decisions

- None. All planned units completed and verified.
