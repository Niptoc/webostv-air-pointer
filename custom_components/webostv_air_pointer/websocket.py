"""WebSocket session between the card and a TV."""

import struct
from typing import Any

from aiowebostv import WebOsTvConnectionError, WebOsTvError, WebOsTvPairError
import probatio

from homeassistant.auth.permissions.const import POLICY_CONTROL
from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import Unauthorized
from homeassistant.helpers import config_validation as cv, entity_registry as er

from .const import DOMAIN, WEBOSTV_DOMAIN
from .pointer import PointerPacer, decode
from .tv import AirPointerConfigEntry, TvOffError


def get_entry(hass: HomeAssistant, entity_id: str) -> AirPointerConfigEntry | None:
    """Return the entry paired with the TV of a webostv media player."""
    entity = er.async_get(hass).async_get(entity_id)
    if entity is None or entity.platform != WEBOSTV_DOMAIN:
        return None
    # Both integrations identify a TV by the UUID it reports.
    return hass.config_entries.async_entry_for_domain_unique_id(
        DOMAIN, entity.unique_id
    )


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

    if get_entry(hass, entity_id) is None:
        connection.send_error(msg["id"], "not_paired", "Pair this TV with Air Pointer")
        return

    last_error: str | None = None

    @callback
    def report(error: str | None) -> None:
        """Tell the card when the TV stops or starts answering."""
        nonlocal last_error
        if error != last_error:
            last_error = error
            connection.send_event(msg["id"], {"error": error})

    async def send(method: str | None, *args: int) -> None:
        """Send a command, or only open the connection."""
        entry = get_entry(hass, entity_id)
        if entry is None or entry.state is not ConfigEntryState.LOADED:
            pacer.clear()
            report("not_paired")
            return
        try:
            if await entry.runtime_data.connect():
                # Do not replay what was aimed blindly while connecting
                pacer.clear()
            if method is not None:
                await getattr(entry.runtime_data, method)(*args)
        except WebOsTvPairError:
            pacer.clear()
            report("not_paired")
            entry.async_start_reauth(hass)
        except (TvOffError, WebOsTvConnectionError):
            pacer.clear()
            report("tv_unavailable")
        except WebOsTvError:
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

    async def run() -> None:
        # Connect ahead, so that the first gesture is not late
        await send(None)
        await pacer.run()

    handler_id, remove_handler = connection.async_register_binary_handler(on_frame)
    connection.send_result(msg["id"])
    connection.send_event(msg["id"], {"handler_id": handler_id})
    # Started last: it can report an error at once
    task = hass.async_create_background_task(run(), f"{DOMAIN} {entity_id}")

    @callback
    def close() -> None:
        remove_handler()
        task.cancel()

    connection.subscriptions[msg["id"]] = close
