"""Config flow for Air Pointer for LG webOS TV."""

from collections.abc import Mapping
from typing import Any

from aiowebostv import WebOsClient, WebOsTvError, WebOsTvPairError
import probatio

from homeassistant.config_entries import (
    SOURCE_REAUTH,
    SOURCE_RECONFIGURE,
    ConfigFlow,
    ConfigFlowResult,
)
from homeassistant.const import CONF_CLIENT_SECRET, CONF_HOST
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import DOMAIN, WEBOSTV_DOMAIN


class AirPointerConfigFlow(ConfigFlow, domain=DOMAIN):
    """Pair with a TV."""

    VERSION = 2

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Add a TV."""
        if not self.hass.config_entries.async_entries(WEBOSTV_DOMAIN):
            return self.async_abort(reason="no_tv")
        return await self._async_pair("user", user_input, None)

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Pair again, or for the first time after an update from version 0.1."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the address and pair."""
        host = self._get_reauth_entry().data.get(CONF_HOST)
        return await self._async_pair("reauth_confirm", user_input, host)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the address of the TV."""
        host = self._get_reconfigure_entry().data.get(CONF_HOST)
        return await self._async_pair("reconfigure", user_input, host)

    async def _async_pair(
        self, step_id: str, user_input: dict[str, Any] | None, host: str | None
    ) -> ConfigFlowResult:
        """Show the form, then pair with the TV."""
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            key = None
            if self.source == SOURCE_RECONFIGURE:
                key = self._get_reconfigure_entry().data.get(CONF_CLIENT_SECRET)
            client = WebOsClient(
                host, key, client_session=async_get_clientsession(self.hass)
            )
            try:
                await client.connect()
                uuid = client.tv_info.hello["deviceUUID"]
                model = client.tv_info.system.get("modelName")
            except WebOsTvPairError:
                errors["base"] = "error_pairing"
            except WebOsTvError:
                errors["base"] = "cannot_connect"
            else:
                return await self._async_save(
                    uuid,
                    f"LG {model}" if model else "LG webOS TV",
                    {CONF_HOST: host, CONF_CLIENT_SECRET: client.client_key},
                )
            finally:
                await client.disconnect()
        return self.async_show_form(
            step_id=step_id,
            data_schema=self.add_suggested_values_to_schema(
                probatio.Schema({probatio.Required(CONF_HOST): cv.string}),
                {CONF_HOST: host},
            ),
            errors=errors,
        )

    async def _async_save(
        self, uuid: str, title: str, data: dict[str, Any]
    ) -> ConfigFlowResult:
        """Create the entry, or update the one being paired again."""
        await self.async_set_unique_id(uuid, raise_on_progress=False)
        if self.source not in (SOURCE_REAUTH, SOURCE_RECONFIGURE):
            self._abort_if_unique_id_configured(updates=data)
            return self.async_create_entry(title=title, data=data)
        if self.source == SOURCE_REAUTH:
            entry = self._get_reauth_entry()
        else:
            entry = self._get_reconfigure_entry()
        if entry.unique_id is None:  # added by version 0.1, without a TV
            self._abort_if_unique_id_configured()
            return self.async_update_reload_and_abort(
                entry, unique_id=uuid, title=title, data=data
            )
        self._abort_if_unique_id_mismatch(reason="wrong_device")
        return self.async_update_reload_and_abort(entry, data=data)
