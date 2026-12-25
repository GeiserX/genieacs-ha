---
title: "Run ruff, mypy, pytest, HACS checks, and Zensical docs"
description: "Set up a local Python venv, run ruff, mypy, and pytest with a 90% coverage gate, test in Home Assistant with simulated CPEs, and build Zensical docs."
---

# Development

## Layout

- `custom_components/genieacs/`: the integration. `api.py` is the NBI client, `coordinator.py` handles polling and reauth triggers, and `config_flow.py` implements setup, reconfigure, reauth, and options flows. `diagnostics.py` provides redacted diagnostics, and `services.py` and `services.yaml` define domain services. `sensor.py`, `binary_sensor.py`, and `button.py` implement the entity platforms with dynamic discovery, `entity.py` defines shared device metadata, and `const.py` holds constants and parameter paths. `strings.json` and `translations/en.json` hold UI strings and must stay identical.
- `tests/`: the pytest suite. `conftest.py` stubs the Home Assistant modules so tests run in under a second without installing Home Assistant.
- `pyproject.toml`: `pytest`, `ruff`, and `mypy` configuration.
- `docs/` and `zensical.toml`: this documentation site and audit reports.

## Run tests and checks

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements-test.txt
.venv/bin/ruff check custom_components tests
.venv/bin/mypy custom_components
.venv/bin/pytest tests/ -v --cov=custom_components --cov-fail-under=90
```

CI runs `ruff`, `mypy`, and `pytest` on Python 3.12 and 3.13 with a 90% coverage gate. Codecov also checks 90% project and patch coverage ([`codecov.yml`](https://github.com/GeiserX/genieacs-ha/blob/main/codecov.yml)).

## Try it in Home Assistant

Copy `custom_components/genieacs` into the `config/custom_components/` directory of a test Home Assistant instance, restart it, and add the integration. For devices without physical hardware, run GenieACS with [genieacs-container](https://geiserx.github.io/genieacs-container/) and simulated CPEs with [genieacs-sim-container](https://github.com/GeiserX/genieacs-sim-container).

## Checks on every pull request

| Workflow | Job | What it checks |
|----------|-----|----------------|
| Tests | `lint` | `ruff check` on `custom_components` and `tests`, and `mypy` on `custom_components` |
| Tests | `test` | `pytest` on Python 3.12 and 3.13 with `--cov-fail-under=90` |
| Validate | `validate-hacs` | HACS repository validation |
| Validate | `validate-hassfest` | Home Assistant `manifest.json`, `services.yaml`, and translation checks |
| Docs | `build (strict)` | Zensical strict build and `.github/scripts/site-check.py` |

## Build the docs

The site builds with [Zensical](https://zensical.org/):

```bash
python3 -m venv .venv-docs
.venv-docs/bin/pip install -r docs/requirements-docs.txt
.venv-docs/bin/python -m zensical serve
```

The Docs workflow runs `python -m zensical build --clean --strict`, followed by `python -I .github/scripts/site-check.py site`. A push to `main` that changes `docs/` or `zensical.toml` publishes the site.

## Releases

A release is a GitHub release tagged `vX.Y.Z` with the same `version` in `custom_components/genieacs/manifest.json` and a matching entry in `CHANGELOG.md`. HACS offers the newest published release as an update.

## Contributing

Open pull requests against `main`. Report security problems through the [security policy](https://github.com/GeiserX/genieacs-ha/blob/main/SECURITY.md), never in a public issue.
