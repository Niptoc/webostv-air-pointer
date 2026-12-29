"""Air Pointer for LG webOS TV: aim the TV cursor with a phone."""

from pathlib import Path

from homeassistant.components import frontend, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import CONF_CLIENT_SECRET, EVENT_HOMEASSISTANT_STOP
from homeassistant.core import Event, HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .const import CARD_URL, DOMAIN
from .tv import AirPointerConfigEntry, Tv
from .websocket import ws_connect

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Load the card on every dashboard and register its WebSocket command."""
    path = Path(__file__).parent / "frontend" / "card.js"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, str(path), True)]
    )
    # Versioned so that updates are not served from a cache
    integration = await async_get_integration(hass, DOMAIN)
    frontend.add_extra_js_url(hass, f"{CARD_URL}?v={integration.version}")
    websocket_api.async_register_command(hass, ws_connect)
    return True


async def async_migrate_entry(
    hass: HomeAssistant, entry: AirPointerConfigEntry
) -> bool:
    """Accept entries of version 1, which had no pairing: setup asks for one."""
    if entry.version > 2:
        return False
    hass.config_entries.async_update_entry(entry, version=2)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: AirPointerConfigEntry) -> bool:
    """Prepare the connection to the TV: it opens when a card is used."""
    if CONF_CLIENT_SECRET not in entry.data:
        raise ConfigEntryAuthFailed("Air Pointer is not paired with the TV yet")
    tv = entry.runtime_data = Tv(hass, entry)

    async def stop(_event: Event) -> None:
        await tv.disconnect()

    entry.async_on_unload(
        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, stop)
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: AirPointerConfigEntry) -> bool:
    """Close the connection to the TV."""
    await entry.runtime_data.disconnect()
    return True
