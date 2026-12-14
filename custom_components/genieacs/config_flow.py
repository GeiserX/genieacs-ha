"""Config flow for GenieACS integration."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any
from urllib.parse import urlparse

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import GenieAcsApiClient, GenieAcsAuthError, GenieAcsConnectionError
from .const import (
    CONF_NBI_URL,
    CONF_ONLINE_THRESHOLD,
    CONF_SCAN_INTERVAL,
    CONF_VERIFY_SSL,
    DEFAULT_NBI_URL,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_VERIFY_SSL,
    DOMAIN,
    MAX_ONLINE_THRESHOLD,
    MAX_SCAN_INTERVAL,
    MIN_ONLINE_THRESHOLD,
    MIN_SCAN_INTERVAL,
    ONLINE_THRESHOLD_SECONDS,
)

_LOGGER = logging.getLogger(__name__)

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_NBI_URL, default=DEFAULT_NBI_URL): str,
        vol.Optional(CONF_USERNAME): str,
        vol.Optional(CONF_PASSWORD): str,
        vol.Optional(CONF_VERIFY_SSL, default=DEFAULT_VERIFY_SSL): bool,
    }
)


def _validate_and_normalize_url(raw_url: str) -> str | None:
    """Validate an HTTP(S) NBI URL and strip whitespace and trailing slashes."""
    normalized = raw_url.strip().rstrip("/")
    if not normalized:
        return None
    try:
        parsed = urlparse(normalized)
        hostname = parsed.hostname
    except ValueError:
        return None
    if parsed.scheme not in ("http", "https") or not hostname:
        return None
    return normalized


class GenieAcsConfigFlow(ConfigFlow, domain=DOMAIN):  # type: ignore[call-arg]
    """Handle a config flow for GenieACS."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> GenieAcsOptionsFlow:
        """Create the options flow."""
        return GenieAcsOptionsFlow(config_entry)

    async def _async_test_nbi(
        self,
        nbi_url: str,
        username: str | None,
        password: str | None,
        verify_ssl: bool,
    ) -> dict[str, str]:
        """Validate NBI connectivity and return an errors dict (empty on success)."""
        errors: dict[str, str] = {}
        session = async_get_clientsession(self.hass, verify_ssl=verify_ssl)
        client = GenieAcsApiClient(
            session=session,
            nbi_url=nbi_url,
            username=username,
            password=password,
        )
        try:
            await client.async_test_connection()
        except GenieAcsAuthError:
            errors["base"] = "invalid_auth"
        except GenieAcsConnectionError:
            errors["base"] = "cannot_connect"
        except Exception:
            _LOGGER.exception("Unexpected error during GenieACS connection test")
            errors["base"] = "unknown"
        return errors

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step: NBI URL, credentials, and SSL verification."""
        errors: dict[str, str] = {}

        if user_input is not None:
            nbi_url = _validate_and_normalize_url(user_input[CONF_NBI_URL])
            if nbi_url is None:
                errors[CONF_NBI_URL] = "invalid_url"
            else:
                data = dict(user_input)
                data[CONF_NBI_URL] = nbi_url
                verify_ssl = bool(data.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL))
                data[CONF_VERIFY_SSL] = verify_ssl

                await self.async_set_unique_id(nbi_url)
                self._abort_if_unique_id_configured()

                errors = await self._async_test_nbi(
                    nbi_url=nbi_url,
                    username=data.get(CONF_USERNAME),
                    password=data.get(CONF_PASSWORD),
                    verify_ssl=verify_ssl,
                )
                if not errors:
                    return self.async_create_entry(
                        title=f"GenieACS ({nbi_url})",
                        data=data,
                    )

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle reconfiguration of an existing GenieACS entry."""
        reconfigure_entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}

        if user_input is not None:
            nbi_url = _validate_and_normalize_url(user_input[CONF_NBI_URL])
            if nbi_url is None:
                errors[CONF_NBI_URL] = "invalid_url"
            else:
                verify_ssl = bool(
                    user_input.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL)
                )
                username = user_input.get(CONF_USERNAME) or None
                password = user_input.get(CONF_PASSWORD) or None
                if (
                    username
                    and password is None
                    and username == reconfigure_entry.data.get(CONF_USERNAME)
                ):
                    password = reconfigure_entry.data.get(CONF_PASSWORD)

                if nbi_url != reconfigure_entry.unique_id:
                    await self.async_set_unique_id(nbi_url)
                    self._abort_if_unique_id_configured()

                errors = await self._async_test_nbi(
                    nbi_url=nbi_url,
                    username=username,
                    password=password,
                    verify_ssl=verify_ssl,
                )
                if not errors:
                    updates: dict[str, Any] = {
                        CONF_NBI_URL: nbi_url,
                        CONF_VERIFY_SSL: verify_ssl,
                        CONF_USERNAME: username,
                        CONF_PASSWORD: password,
                    }
                    return self.async_update_reload_and_abort(
                        reconfigure_entry,
                        unique_id=nbi_url,
                        title=f"GenieACS ({nbi_url})",
                        data_updates=updates,
                    )

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_NBI_URL,
                    default=reconfigure_entry.data.get(CONF_NBI_URL, DEFAULT_NBI_URL),
                ): str,
                vol.Optional(
                    CONF_USERNAME,
                    description={
                        "suggested_value": reconfigure_entry.data.get(CONF_USERNAME, "")
                    },
                ): str,
                vol.Optional(CONF_PASSWORD): str,
                vol.Optional(
                    CONF_VERIFY_SSL,
                    default=reconfigure_entry.data.get(
                        CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL
                    ),
                ): bool,
            }
        )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=schema,
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Start reauthentication when the NBI rejects stored credentials."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the reauthentication confirmation form."""
        reauth_entry = self._get_reauth_entry()
        errors: dict[str, str] = {}

        if user_input is not None:
            username = user_input.get(CONF_USERNAME) or None
            password = user_input.get(CONF_PASSWORD) or None
            errors = await self._async_test_nbi(
                nbi_url=reauth_entry.data[CONF_NBI_URL],
                username=username,
                password=password,
                verify_ssl=reauth_entry.data.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL),
            )
            if not errors:
                return self.async_update_reload_and_abort(
                    reauth_entry,
                    data_updates={
                        CONF_USERNAME: username,
                        CONF_PASSWORD: password,
                    },
                )

        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_USERNAME,
                    description={
                        "suggested_value": reauth_entry.data.get(CONF_USERNAME, "")
                    },
                ): str,
                vol.Optional(CONF_PASSWORD): str,
            }
        )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=schema,
            errors=errors,
        )


class GenieAcsOptionsFlow(OptionsFlow):
    """Handle options for GenieACS."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        """Initialize the options flow."""
        self._config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage polling interval and online threshold."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        options = self._config_entry.options
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SCAN_INTERVAL,
                    default=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                ): vol.All(
                    vol.Coerce(int),
                    vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL),
                ),
                vol.Required(
                    CONF_ONLINE_THRESHOLD,
                    default=options.get(
                        CONF_ONLINE_THRESHOLD, ONLINE_THRESHOLD_SECONDS
                    ),
                ): vol.All(
                    vol.Coerce(int),
                    vol.Range(min=MIN_ONLINE_THRESHOLD, max=MAX_ONLINE_THRESHOLD),
                ),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
