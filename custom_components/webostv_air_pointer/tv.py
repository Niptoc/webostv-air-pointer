"""Connection to a TV, owned by this integration."""

import asyncio

from aiowebostv import WebOsClient, WebOsTvError

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_CLIENT_SECRET, CONF_HOST
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

IDLE = 300  # seconds without a command before the connection is closed

type AirPointerConfigEntry = ConfigEntry[Tv]


class TvOffError(Exception):
    """The TV answers but its screen is off."""


class Tv:
    """Connect to a TV when it is used and disconnect when it is not."""

    def __init__(self, hass: HomeAssistant, entry: AirPointerConfigEntry) -> None:
        """Initialize the connection, without opening it."""
        self._hass = hass
        self._entry = entry
        self._client = WebOsClient(
            entry.data[CONF_HOST],
            entry.data[CONF_CLIENT_SECRET],
            client_session=async_get_clientsession(hass),
        )
        self._used = 0.0
        self._timer: asyncio.TimerHandle | None = None

    async def connect(self) -> bool:
        """Open the connection if needed, return True if it was not open."""
        self._used = self._hass.loop.time()
        if self._timer is None:
            self._timer = self._hass.loop.call_later(IDLE, self._check_idle)
        if self._client.is_connected():
            return False
        if not await self._client.connect():
            raise WebOsTvError("The connection was closed")
        if (key := self._client.client_key) != self._entry.data[CONF_CLIENT_SECRET]:
            self._hass.config_entries.async_update_entry(
                self._entry, data={**self._entry.data, CONF_CLIENT_SECRET: key}
            )
        return True

    async def move(self, d_x: int, d_y: int) -> None:
        """Move the cursor."""
        self._check_on()
        await self._client.move(d_x, d_y)

    async def click(self) -> None:
        """Click where the cursor is."""
        self._check_on()
        await self._client.click()

    async def disconnect(self) -> None:
        """Close the connection."""
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None
        await self._client.disconnect()

    def _check_on(self) -> None:
        if not self._client.tv_state.is_on:
            raise TvOffError

    @callback
    def _check_idle(self) -> None:
        self._timer = None
        if (left := self._used + IDLE - self._hass.loop.time()) > 0:
            self._timer = self._hass.loop.call_later(left, self._check_idle)
        else:
            self._hass.async_create_task(self.disconnect())
