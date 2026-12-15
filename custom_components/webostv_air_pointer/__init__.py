"""Air Pointer for LG webOS TV: aim the TV cursor with a phone."""

from pathlib import Path

from homeassistant.components import frontend, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .const import CARD_URL, DOMAIN
from .websocket import ws_connect

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def _card_url(hass: HomeAssistant) -> str:
    """Return the card URL, versioned so that updates are not served from a cache."""
    integration = await async_get_integration(hass, DOMAIN)
    return f"{CARD_URL}?v={integration.version}"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the card file and the WebSocket command."""
    path = Path(__file__).parent / "frontend" / "card.js"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, str(path), True)]
    )
    websocket_api.async_register_command(hass, ws_connect)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Load the card on every dashboard."""
    frontend.add_extra_js_url(hass, await _card_url(hass))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Stop loading the card."""
    frontend.remove_extra_js_url(hass, await _card_url(hass))
    return True
