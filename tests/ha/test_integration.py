"""Run the integration inside Home Assistant, with a fake TV."""

import asyncio
import struct
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from aiowebostv.exceptions import WebOsTvCommandError
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.config_entries import ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component

DOMAIN = "webostv_air_pointer"


def add_tv(hass):
    """Add a loaded webostv entry with its media player."""
    client = AsyncMock()
    client.is_connected = Mock(return_value=True)
    client.clear_state_update_callbacks = Mock()
    client.tv_state = SimpleNamespace(is_on=True)
    entry = MockConfigEntry(domain="webostv", state=ConfigEntryState.LOADED)
    entry.add_to_hass(hass)
    entry.runtime_data = SimpleNamespace(client=client)
    entity = er.async_get(hass).async_get_or_create(
        "media_player", "webostv", "tv", config_entry=entry
    )
    return client, entity.entity_id


async def add_integration(hass):
    """Add the integration as a user would."""
    assert await async_setup_component(hass, "http", {})
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert flow["type"] is FlowResultType.FORM
    done = await hass.config_entries.flow.async_configure(flow["flow_id"], {})
    assert done["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    return done["result"]


async def test_needs_a_tv(hass):
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert flow["type"] is FlowResultType.ABORT
    assert flow["reason"] == "no_tv"


async def test_card_is_served_and_loaded(hass, hass_client_no_auth):
    add_tv(hass)
    entry = await add_integration(hass)
    assert entry.state is ConfigEntryState.LOADED
    urls = [u for u in hass.data[DATA_EXTRA_MODULE_URL].urls if DOMAIN in u]
    assert len(urls) == 1
    response = await (await hass_client_no_auth()).get(urls[0])
    assert response.status == 200
    assert "webostv-air-pointer-card" in await response.text()
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert not [u for u in hass.data[DATA_EXTRA_MODULE_URL].urls if DOMAIN in u]


async def test_session(hass, hass_ws_client):
    client, entity_id = add_tv(hass)
    await add_integration(hass)
    ws = await hass_ws_client(hass)
    await ws.send_json_auto_id({"type": f"{DOMAIN}/connect", "entity_id": entity_id})
    assert (await ws.receive_json())["success"]
    handler = (await ws.receive_json())["event"]["handler_id"]

    await ws.send_bytes(bytes([handler]) + struct.pack("<hhB", 30, -10, 0))
    await asyncio.sleep(0.4)
    moves = [call.args for call in client.move.await_args_list]
    assert (sum(m[0] for m in moves), sum(m[1] for m in moves)) == (30, -10)
    assert len(moves) > 1

    await ws.send_bytes(bytes([handler]) + struct.pack("<hhB", 0, 0, 1))
    await asyncio.sleep(0.1)
    client.click.assert_awaited_once()

    client.tv_state.is_on = False
    await ws.send_bytes(bytes([handler]) + struct.pack("<hhB", 5, 5, 0))
    assert (await ws.receive_json())["event"] == {"error": "tv_unavailable"}


@pytest.mark.parametrize("error", [WebOsTvCommandError("x"), ConnectionResetError()])
async def test_session_survives_a_failed_command(hass, hass_ws_client, error):
    client, entity_id = add_tv(hass)
    await add_integration(hass)
    ws = await hass_ws_client(hass)
    await ws.send_json_auto_id({"type": f"{DOMAIN}/connect", "entity_id": entity_id})
    assert (await ws.receive_json())["success"]
    handler = (await ws.receive_json())["event"]["handler_id"]
    click = bytes([handler]) + struct.pack("<hhB", 0, 0, 1)

    client.click.side_effect = error
    await ws.send_bytes(click)
    assert (await ws.receive_json())["event"] == {"error": "command_failed"}
    client.click.side_effect = None
    await ws.send_bytes(click)
    assert (await ws.receive_json())["event"] == {"error": None}


async def test_permission(hass, hass_ws_client, hass_read_only_access_token):
    _, entity_id = add_tv(hass)
    await add_integration(hass)
    ws = await hass_ws_client(hass, hass_read_only_access_token)
    await ws.send_json_auto_id({"type": f"{DOMAIN}/connect", "entity_id": entity_id})
    assert (await ws.receive_json())["error"]["code"] == "unauthorized"
