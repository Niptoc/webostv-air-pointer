"""WebSocket session between the card and a TV."""

import struct
from typing import Any

from aiohttp import ClientError
from aiowebostv import WebOsClient
from aiowebostv.exceptions import WebOsTvError
import probatio

from homeassistant.auth.permissions.const import POLICY_CONTROL
from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import Unauthorized
from homeassistant.helpers import config_validation as cv, entity_registry as er

from .const import DOMAIN, WEBOSTV_DOMAIN
from .pointer import PointerPacer, decode


def get_client(hass: HomeAssistant, entity_id: str) -> WebOsClient | None:
    """Return the connected client of a webostv media player, None if the TV is off."""
    entity = er.async_get(hass).async_get(entity_id)
    if (
        entity is None
        or entity.platform != WEBOSTV_DOMAIN
        or entity.config_entry_id is None
    ):
        return None
    entry = hass.config_entries.async_get_entry(entity.config_entry_id)
    if entry is None or entry.state is not ConfigEntryState.LOADED:
        return None
    client: WebOsClient = entry.runtime_data.client
    return client if client.is_connected() and client.tv_state.is_on else None


@websocket_api.websocket_command(
    {
        probatio.Required("type"): f"{DOMAIN}/connect",
        probatio.Required("entity_id"): cv.entity_id,
    }
)
@callback
def ws_connect(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Open a pointer session: the card then sends small binary frames."""
    entity_id: str = msg["entity_id"]
    if not connection.user.permissions.check_entity(entity_id, POLICY_CONTROL):
        raise Unauthorized(entity_id=entity_id)

    failed = False

    @callback
    def report(error: str | None) -> None:
        """Tell the card when the TV stops or starts answering."""
        nonlocal failed
        if failed != (error is not None):
            failed = error is not None
            connection.send_event(msg["id"], {"error": error})

    async def send(method: str, *args: int) -> None:
        if (client := get_client(hass, entity_id)) is None:
            pacer.clear()
            report("tv_unavailable")
            return
        try:
            await getattr(client, method)(*args)
        except (WebOsTvError, ClientError, ConnectionError):
            # aiowebostv 1.x lets connection errors through
            pacer.clear()
            report("command_failed")
        else:
            report(None)

    pacer = PointerPacer(
        lambda d_x, d_y: send("move", d_x, d_y), lambda: send("click")
    )

    @callback
    def on_frame(
        _hass: HomeAssistant,
        _connection: websocket_api.ActiveConnection,
        payload: bytes,
    ) -> None:
        try:
            pacer.push(*decode(payload))
        except struct.error:
            return

    handler_id, remove_handler = connection.async_register_binary_handler(on_frame)
    task = hass.async_create_background_task(pacer.run(), f"{DOMAIN} {entity_id}")

    @callback
    def close() -> None:
        remove_handler()
        task.cancel()

    connection.subscriptions[msg["id"]] = close
    connection.send_result(msg["id"])
    connection.send_event(msg["id"], {"handler_id": handler_id})
