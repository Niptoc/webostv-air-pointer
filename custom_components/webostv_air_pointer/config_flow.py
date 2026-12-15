"""Config flow for Air Pointer for LG webOS TV."""

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .const import DOMAIN, WEBOSTV_DOMAIN


class AirPointerConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add the integration: there is nothing to configure."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for a confirmation."""
        if not self.hass.config_entries.async_entries(WEBOSTV_DOMAIN):
            return self.async_abort(reason="no_tv")
        if user_input is None:
            return self.async_show_form(step_id="user")
        return self.async_create_entry(title="Air Pointer", data={})
