# CLAUDE.md — genieacs-ha

## Overview
Home Assistant custom integration for managing TR-069 CPE devices (routers, ONTs, gateways) through a GenieACS instance. Connects to the GenieACS NBI REST API (port 7557) to surface device status, WAN IP (TR-098 IP/PPPoE and TR-181 IP/PPP), uptime, firmware, hardware version, Wi-Fi SSID, tags, opt-in optical RX/TX power, task buttons, and domain services.

## Tech Stack
- Python 3.12+ (Home Assistant custom component)
- HACS (default store, since 2026-05-21)
- pytest, ruff, mypy, Codecov
- Zensical docs site (`zensical.toml`)
- GitHub Actions CI (`tests.yml`, `validate.yml`, `docs.yml`)

## Development
```bash
pip install -r requirements-test.txt
ruff check custom_components tests
mypy custom_components
pytest tests/ -v --cov=custom_components --cov-fail-under=90
```

Install from the HACS default store or copy `custom_components/genieacs/` into the Home Assistant `config/custom_components/` directory.

## Architecture
- `custom_components/genieacs/__init__.py` — entry setup, options reload listener, service lifecycle
- `custom_components/genieacs/api.py` — async NBI client, URL-encoded task calls, TR-181/TR-098 parameter and WAN IP/optical extraction
- `custom_components/genieacs/coordinator.py` — `DataUpdateCoordinator` with configurable scan interval, online threshold, and `ConfigEntryAuthFailed` on HTTP 401
- `custom_components/genieacs/config_flow.py` — user, reconfigure, reauth, and options flows
- `custom_components/genieacs/diagnostics.py` — config entry and device diagnostics with credential redaction
- `custom_components/genieacs/services.py` & `services.yaml` — `genieacs.refresh_object` and `genieacs.set_parameter`
- `custom_components/genieacs/entity.py` — shared `GenieAcsEntity` and `DeviceInfo`
- `custom_components/genieacs/binary_sensor.py`, `sensor.py`, `button.py` — entity platforms with dynamic device discovery
- `custom_components/genieacs/const.py` — constants, parameter paths, defaults
- `custom_components/genieacs/strings.json` & `translations/en.json` — UI strings (must stay identical)
- `tests/` — pytest suite with lightweight HA shims in `conftest.py`
- `docs/` — Zensical documentation site and audit reports (`docs/tidy-report.md`, `docs/user-journeys.md`)

## Key Rules
- Requires a running GenieACS instance with NBI accessible (default port 7557)
- Minimum Home Assistant version: 2024.1 (tested against Home Assistant 2025.1+)
- Keep `strings.json` and `translations/en.json` byte-for-byte in sync
- Always URL-encode `device_id` when constructing `/devices/{id}/tasks` paths
- Never hardcode ACS URLs or credentials; configured via HA config flow
- Every Markdown page under `docs/` must be listed in `zensical.toml` `nav` (or excluded in `exclude_docs`) so `.github/scripts/site-check.py` passes
- Part of the broader GenieACS ecosystem (container, MCP, ansible, sim)

<!-- BEGIN BEADS INTEGRATION v:1 profile:minimal hash:6cd5cc61 -->
## Beads Issue Tracker

This project uses **bd (beads)** for issue tracking. Run `bd prime` to see full workflow context and commands.

### Quick Reference

```bash
bd ready              # Find available work
bd show <id>          # View issue details
bd update <id> --claim  # Claim work
bd close <id>         # Complete work
```

### Rules

- Use `bd` for ALL task tracking — do NOT use TodoWrite, TaskCreate, or markdown TODO lists
- Run `bd prime` for detailed command reference and session close protocol
- Use `bd remember` for persistent knowledge — do NOT use MEMORY.md files

**Architecture in one line:** issues live in a local Dolt DB; sync uses `refs/dolt/data` on your git remote; `.beads/issues.jsonl` is a passive export. See https://github.com/gastownhall/beads/blob/main/docs/core-concepts/sync-concepts.md for details and anti-patterns.

## Agent Context Profiles

The managed Beads block is task-tracking guidance, not permission to override repository, user, or orchestrator instructions.

- **Conservative (default)**: Use `bd` for task tracking. Do not run git commits, git pushes, or Dolt remote sync unless explicitly asked. At handoff, report changed files, validation, and suggested next commands.
- **Minimal**: Keep tool instruction files as pointers to `bd prime`; use the same conservative git policy unless active instructions say otherwise.
- **Team-maintainer**: Only when the repository explicitly opts in, agents may close beads, run quality gates, commit, and push as part of session close. A current "do not commit" or "do not push" instruction still wins.

## Session Completion

This protocol applies when ending a Beads implementation workflow. It is subordinate to explicit user, repository, and orchestrator instructions.

1. **File issues for remaining work** - Create beads for anything that needs follow-up
2. **Run quality gates** (if code changed) - Tests, linters, builds
3. **Update issue status** - Close finished work, update in-progress items
4. **Handle git/sync by active profile**:
   ```bash
   # Conservative/minimal/default: report status and proposed commands; wait for approval.
   git status

   # Team-maintainer opt-in only, unless current instructions forbid it:
   git pull --rebase
   git push
   git status
   ```
5. **Hand off** - Summarize changes, validation, issue status, and any blocked sync/commit/push step

**Critical rules:**
- Explicit user or orchestrator instructions override this Beads block.
- Do not commit or push without clear authority from the active profile or the current user request.
- If a required sync or push is blocked, stop and report the exact command and error.
<!-- END BEADS INTEGRATION -->

## Where the tracker syncs

This repo is public, so its tracker syncs only to the private remote named by `sync.remote` in `.beads/config.yaml`. The block above says sync uses "your git remote". Here that never means this GitHub repo. Don't add it as a Dolt remote and don't push `refs/dolt/*` to it.
