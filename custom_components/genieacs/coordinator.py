"""DataUpdateCoordinator for GenieACS."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    GenieAcsApiClient,
    GenieAcsAuthError,
    GenieAcsConnectionError,
    GenieAcsError,
)
from .const import (
    CONF_ONLINE_THRESHOLD,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    ONLINE_THRESHOLD_SECONDS,
)

_LOGGER = logging.getLogger(__name__)

type GenieAcsConfigEntry = ConfigEntry[GenieAcsCoordinator]


class GenieAcsCoordinator(DataUpdateCoordinator[dict[str, dict[str, Any]]]):
    """Coordinator that polls GenieACS NBI for device data."""

    config_entry: GenieAcsConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        client: GenieAcsApiClient,
        entry: GenieAcsConfigEntry | None = None,
    ) -> None:
        """Initialize the coordinator."""
        options = entry.options if entry is not None else {}
        scan_interval = int(options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))
        self.online_threshold = int(
            options.get(CONF_ONLINE_THRESHOLD, ONLINE_THRESHOLD_SECONDS)
        )
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(seconds=scan_interval),
        )
        self.client = client

    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        """Fetch devices from GenieACS and return a dict keyed by device_id."""
        try:
            devices = await self.client.async_get_devices()
        except GenieAcsAuthError as err:
            raise ConfigEntryAuthFailed(
                f"Authentication failed for GenieACS NBI: {err}"
            ) from err
        except GenieAcsConnectionError as err:
            raise UpdateFailed(f"Cannot reach GenieACS NBI: {err}") from err
        except GenieAcsError as err:
            raise UpdateFailed(f"Error fetching GenieACS devices: {err}") from err

        return {d["device_id"]: d for d in devices}
