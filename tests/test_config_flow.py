"""Tests for the GenieACS config, reconfigure, reauth, and options flows."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.config_entries import ConfigEntry

from custom_components.genieacs.api import (
    GenieAcsAuthError,
    GenieAcsConnectionError,
)
from custom_components.genieacs.config_flow import (
    STEP_USER_DATA_SCHEMA,
    GenieAcsConfigFlow,
    GenieAcsOptionsFlow,
    _validate_and_normalize_url,
)
from custom_components.genieacs.const import (
    CONF_NBI_URL,
    CONF_ONLINE_THRESHOLD,
    CONF_SCAN_INTERVAL,
    CONF_VERIFY_SSL,
    DEFAULT_NBI_URL,
    DOMAIN,
)

# ---------------------------------------------------------------------------
# Constants & URL validation
# ---------------------------------------------------------------------------


def test_domain_constant() -> None:
    """Test the domain is correctly defined."""
    assert DOMAIN == "genieacs"


def test_default_nbi_url() -> None:
    """Test the default NBI URL."""
    assert DEFAULT_NBI_URL == "http://localhost:7557"


def test_config_flow_version() -> None:
    """Test config flow version is 1."""
    assert GenieAcsConfigFlow.VERSION == 1


def test_config_flow_domain() -> None:
    """Test config flow domain matches."""
    assert GenieAcsConfigFlow.domain == DOMAIN


def test_data_schema_has_nbi_url() -> None:
    """Test that STEP_USER_DATA_SCHEMA includes nbi_url and verify_ssl."""
    keys = [str(k) for k in STEP_USER_DATA_SCHEMA.schema]
    assert any("nbi_url" in k for k in keys)
    assert any("verify_ssl" in k for k in keys)


def test_validate_and_normalize_url() -> None:
    """Test URL validation rejects bad schemes/empty and normalizes valid URLs."""
    assert _validate_and_normalize_url("  http://genieacs:7557/// ") == "http://genieacs:7557"
    assert _validate_and_normalize_url("https://acs.example.com/nbi/") == "https://acs.example.com/nbi"
    assert _validate_and_normalize_url("") is None
    assert _validate_and_normalize_url("genieacs:7557") is None
    assert _validate_and_normalize_url("ftp://genieacs:7557") is None
    assert _validate_and_normalize_url("http://") is None


# ---------------------------------------------------------------------------
# async_step_user
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_step_user_no_input_shows_form() -> None:
    """Test that async_step_user shows a form when no input."""
    flow = GenieAcsConfigFlow()
    flow.hass = MagicMock()

    result = await flow.async_step_user(user_input=None)
    assert result["type"] == "form"
    assert result["step_id"] == "user"
    assert result["errors"] == {}


@pytest.mark.asyncio
async def test_step_user_invalid_url() -> None:
    """Test invalid URL shows invalid_url error."""
    flow = GenieAcsConfigFlow()
    flow.hass = MagicMock()

    result = await flow.async_step_user(user_input={CONF_NBI_URL: "not-a-url"})
    assert result["type"] == "form"
    assert result["errors"] == {CONF_NBI_URL: "invalid_url"}


@pytest.mark.asyncio
async def test_step_user_success() -> None:
    """Test successful config flow creates an entry."""
    flow = GenieAcsConfigFlow()
    flow.hass = MagicMock()

    with (
        patch(
            "custom_components.genieacs.config_flow.async_get_clientsession",
            return_value=MagicMock(),
        ) as mock_get_session,
        patch(
            "custom_components.genieacs.config_flow.GenieAcsApiClient",
        ) as mock_client_cls,
    ):
        mock_client = MagicMock()
        mock_client.async_test_connection = AsyncMock(return_value=True)
        mock_client_cls.return_value = mock_client

        result = await flow.async_step_user(
            user_input={
                CONF_NBI_URL: "https://genieacs:7557/",
                "username": "admin",
                "password": "secret",
                CONF_VERIFY_SSL: False,
            }
        )

    assert result["type"] == "create_entry"
    assert result["title"] == "GenieACS (https://genieacs:7557)"
    assert result["data"][CONF_NBI_URL] == "https://genieacs:7557"
    assert result["data"][CONF_VERIFY_SSL] is False
    mock_get_session.assert_called_once_with(flow.hass, verify_ssl=False)


@pytest.mark.asyncio
async def test_step_user_auth_error() -> None:
    """Test that auth error shows invalid_auth."""
    flow = GenieAcsConfigFlow()
    flow.hass = MagicMock()

    with (
        patch(
            "custom_components.genieacs.config_flow.async_get_clientsession",
            return_value=MagicMock(),
        ),
        patch(
            "custom_components.genieacs.config_flow.GenieAcsApiClient",
        ) as mock_client_cls,
    ):
        mock_client = MagicMock()
        mock_client.async_test_connection = AsyncMock(side_effect=GenieAcsAuthError("bad"))
        mock_client_cls.return_value = mock_client

        result = await flow.async_step_user(user_input={CONF_NBI_URL: "http://genieacs:7557"})

    assert result["type"] == "form"
    assert result["errors"] == {"base": "invalid_auth"}


@pytest.mark.asyncio
async def test_step_user_connection_error() -> None:
    """Test that connection error shows cannot_connect."""
    flow = GenieAcsConfigFlow()
    flow.hass = MagicMock()

    with (
        patch(
            "custom_components.genieacs.config_flow.async_get_clientsession",
            return_value=MagicMock(),
        ),
        patch(
            "custom_components.genieacs.config_flow.GenieAcsApiClient",
        ) as mock_client_cls,
    ):
        mock_client = MagicMock()
        mock_client.async_test_connection = AsyncMock(side_effect=GenieAcsConnectionError("down"))
        mock_client_cls.return_value = mock_client

        result = await flow.async_step_user(user_input={CONF_NBI_URL: "http://genieacs:7557"})

    assert result["type"] == "form"
    assert result["errors"] == {"base": "cannot_connect"}


@pytest.mark.asyncio
async def test_step_user_unknown_error() -> None:
    """Test that unexpected error shows unknown."""
    flow = GenieAcsConfigFlow()
    flow.hass = MagicMock()

    with (
        patch(
            "custom_components.genieacs.config_flow.async_get_clientsession",
            return_value=MagicMock(),
        ),
        patch(
            "custom_components.genieacs.config_flow.GenieAcsApiClient",
        ) as mock_client_cls,
    ):
        mock_client = MagicMock()
        mock_client.async_test_connection = AsyncMock(side_effect=RuntimeError("boom"))
        mock_client_cls.return_value = mock_client

        result = await flow.async_step_user(user_input={CONF_NBI_URL: "http://genieacs:7557"})

    assert result["type"] == "form"
    assert result["errors"] == {"base": "unknown"}


# ---------------------------------------------------------------------------
# async_step_reconfigure
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_step_reconfigure_shows_form() -> None:
    """Reconfigure shows form pre-populated with existing values."""
    flow = GenieAcsConfigFlow()
    flow.hass = MagicMock()
    flow._reconfigure_entry = ConfigEntry(
        data={CONF_NBI_URL: "http://old:7557", "username": "admin", "password": "pw"},
        unique_id="http://old:7557",
    )

    result = await flow.async_step_reconfigure(user_input=None)
    assert result["type"] == "form"
    assert result["step_id"] == "reconfigure"


@pytest.mark.asyncio
async def test_step_reconfigure_keeps_existing_password_when_blank() -> None:
    """Reconfigure preserves existing password when username is unchanged and password left blank."""
    flow = GenieAcsConfigFlow()
    flow.hass = MagicMock()
    flow._reconfigure_entry = ConfigEntry(
        data={CONF_NBI_URL: "http://old:7557", "username": "admin", "password": "secret"},
        unique_id="http://old:7557",
    )

    with (
        patch(
            "custom_components.genieacs.config_flow.async_get_clientsession",
            return_value=MagicMock(),
        ),
        patch(
            "custom_components.genieacs.config_flow.GenieAcsApiClient",
        ) as mock_client_cls,
    ):
        mock_client = MagicMock()
        mock_client.async_test_connection = AsyncMock(return_value=True)
        mock_client_cls.return_value = mock_client

        result = await flow.async_step_reconfigure(
            user_input={
                CONF_NBI_URL: "https://new:7557/",
                "username": "admin",
                "password": "",
                CONF_VERIFY_SSL: False,
            }
        )

    assert result["type"] == "abort"
    assert result["unique_id"] == "https://new:7557"
    assert flow._reconfigure_entry.unique_id == "https://new:7557"
    assert result["title"] == "GenieACS (https://new:7557)"
    assert result["data_updates"] == {
        CONF_NBI_URL: "https://new:7557",
        CONF_VERIFY_SSL: False,
        "username": "admin",
        "password": "secret",
    }


@pytest.mark.asyncio
async def test_step_reconfigure_invalid_url() -> None:
    """Reconfigure rejects invalid and malformed bracketed IPv6 URLs."""
    flow = GenieAcsConfigFlow()
    flow.hass = MagicMock()
    flow._reconfigure_entry = ConfigEntry(
        data={CONF_NBI_URL: "http://old:7557"},
        unique_id="http://old:7557",
    )

    for bad_url in ("bad-url", "http://[::1", "http://:7557"):
        result = await flow.async_step_reconfigure(user_input={CONF_NBI_URL: bad_url})
        assert result["type"] == "form"
        assert result["errors"] == {CONF_NBI_URL: "invalid_url"}


# ---------------------------------------------------------------------------
# async_step_reauth
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_step_reauth_shows_confirm_form() -> None:
    """Reauth entry point displays the confirmation form."""
    flow = GenieAcsConfigFlow()
    flow.hass = MagicMock()
    flow._reauth_entry = ConfigEntry(
        data={CONF_NBI_URL: "https://acs:7557", "username": "admin"},
    )

    result = await flow.async_step_reauth({})
    assert result["type"] == "form"
    assert result["step_id"] == "reauth_confirm"


@pytest.mark.asyncio
async def test_step_reauth_confirm_success() -> None:
    """Reauth confirm updates credentials and reloads entry on success."""
    flow = GenieAcsConfigFlow()
    flow.hass = MagicMock()
    flow._reauth_entry = ConfigEntry(
        data={CONF_NBI_URL: "https://acs:7557", "username": "old", "password": "old"},
    )

    with (
        patch(
            "custom_components.genieacs.config_flow.async_get_clientsession",
            return_value=MagicMock(),
        ),
        patch(
            "custom_components.genieacs.config_flow.GenieAcsApiClient",
        ) as mock_client_cls,
    ):
        mock_client = MagicMock()
        mock_client.async_test_connection = AsyncMock(return_value=True)
        mock_client_cls.return_value = mock_client

        result = await flow.async_step_reauth_confirm(
            user_input={"username": "newuser", "password": "newpassword"}
        )

    assert result["type"] == "abort"
    assert result["data_updates"] == {"username": "newuser", "password": "newpassword"}


@pytest.mark.asyncio
async def test_step_reauth_confirm_auth_failure() -> None:
    """Reauth confirm shows invalid_auth when credentials are still wrong."""
    flow = GenieAcsConfigFlow()
    flow.hass = MagicMock()
    flow._reauth_entry = ConfigEntry(data={CONF_NBI_URL: "https://acs:7557"})

    with (
        patch(
            "custom_components.genieacs.config_flow.async_get_clientsession",
            return_value=MagicMock(),
        ),
        patch(
            "custom_components.genieacs.config_flow.GenieAcsApiClient",
        ) as mock_client_cls,
    ):
        mock_client = MagicMock()
        mock_client.async_test_connection = AsyncMock(side_effect=GenieAcsAuthError("no"))
        mock_client_cls.return_value = mock_client

        result = await flow.async_step_reauth_confirm(
            user_input={"username": "admin", "password": "wrong"}
        )

    assert result["type"] == "form"
    assert result["errors"] == {"base": "invalid_auth"}


# ---------------------------------------------------------------------------
# Options flow
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_options_flow_shows_form_and_saves() -> None:
    """Options flow shows defaults and saves updated scan_interval and online_threshold."""
    entry = ConfigEntry(
        data={CONF_NBI_URL: "http://genieacs:7557"},
        options={CONF_SCAN_INTERVAL: 30, CONF_ONLINE_THRESHOLD: 600},
    )
    options_flow = GenieAcsConfigFlow.async_get_options_flow(entry)
    assert isinstance(options_flow, GenieAcsOptionsFlow)

    form = await options_flow.async_step_init(user_input=None)
    assert form["type"] == "form"
    assert form["step_id"] == "init"

    saved = await options_flow.async_step_init(
        user_input={CONF_SCAN_INTERVAL: 45, CONF_ONLINE_THRESHOLD: 900}
    )
    assert saved["type"] == "create_entry"
    assert saved["data"] == {CONF_SCAN_INTERVAL: 45, CONF_ONLINE_THRESHOLD: 900}
