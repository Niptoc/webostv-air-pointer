"""Run the integration inside Home Assistant, with a fake TV."""

import asyncio
import struct
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from aiowebostv import (
    WebOsTvCommandError,
    WebOsTvConnectionError,
    WebOsTvPairError,
)
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.config_entries import ConfigEntryDisabler, ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component

from custom_components.webostv_air_pointer import tv as tv_module

DOMAIN = "webostv_air_pointer"
HOST = "192.0.2.10"
UUID = "tv-uuid"
DATA = {"host": HOST, "client_secret": "own-key"}


class FakeTv:
    """What the TV does, whatever the number of clients."""

    def __init__(self):
        self.uuid = UUID
        self.key = "own-key"
        self.is_on = True
        self.connect_error = None
        self.move = AsyncMock()
        self.click = AsyncMock()
        self.clients = []

    def __call__(self, host, client_key=None, client_session=None):
        client = FakeClient(self, host, client_key)
        self.clients.append(client)
        return client

    @property
    def connected(self):
        return [client for client in self.clients if client.is_connected()]


class FakeClient:
    """Stand-in for aiowebostv.WebOsClient."""

    def __init__(self, tv, host, client_key):
        self.host, self.client_key, self._tv = host, client_key, tv
        self.first_key = client_key
        self.move, self.click = tv.move, tv.click
        self.tv_info = SimpleNamespace(
            hello={"deviceUUID": tv.uuid}, system={"modelName": "OLED55C1"}
        )
        self._connected = False

    @property
    def tv_state(self):
        return SimpleNamespace(is_on=self._tv.is_on)

    def is_connected(self):
        return self._connected

    async def connect(self):
        if self._tv.connect_error:
            raise self._tv.connect_error
        self.client_key = self._tv.key
        self._connected = True
        return True

    async def disconnect(self):
        self._connected = False


@pytest.fixture(name="tv")
def fake_tv():
    tv = FakeTv()
    with (
        patch(f"custom_components.{DOMAIN}.tv.WebOsClient", tv),
        patch(f"custom_components.{DOMAIN}.config_flow.WebOsClient", tv),
    ):
        yield tv


@pytest.fixture(name="entity_id")
def webostv_player(hass):
    """Add the media player of the core integration, without its internals."""
    entry = MockConfigEntry(
        domain="webostv", unique_id=UUID, disabled_by=ConfigEntryDisabler.USER
    )
    entry.add_to_hass(hass)
    return (
        er.async_get(hass)
        .async_get_or_create("media_player", "webostv", UUID, config_entry=entry)
        .entity_id
    )


async def setup(hass, **kwargs):
    """Load an entry of this integration."""
    values = {"version": 2, "unique_id": UUID, "data": DATA, **kwargs}
    entry = MockConfigEntry(domain=DOMAIN, **values)
    entry.add_to_hass(hass)
    assert await async_setup_component(hass, "http", {})
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def open_session(ws, entity_id):
    """Open a session like the card, and return a function that sends frames."""
    await ws.send_json_auto_id({"type": f"{DOMAIN}/connect", "entity_id": entity_id})
    assert (await ws.receive_json())["success"]
    handler = (await ws.receive_json())["event"]["handler_id"]

    async def send(d_x, d_y, click=0):
        await ws.send_bytes(bytes([handler]) + struct.pack("<hhB", d_x, d_y, click))

    return send


async def start(hass, source, entry=None):
    context = {"source": source}
    if entry:
        context["entry_id"] = entry.entry_id
    return await hass.config_entries.flow.async_init(
        DOMAIN, context=context, data=entry.data if source == "reauth" else None
    )


async def submit(hass, flow, host=HOST):
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"host": host}
    )
    await hass.async_block_till_done()
    return result


async def test_needs_the_core_integration(hass):
    flow = await start(hass, "user")
    assert flow["type"] is FlowResultType.ABORT
    assert flow["reason"] == "no_tv"


async def test_pairing(hass, tv, entity_id):
    assert await async_setup_component(hass, "http", {})
    flow = await start(hass, "user")
    assert flow["type"] is FlowResultType.FORM

    tv.connect_error = WebOsTvPairError("refused")
    flow = await submit(hass, flow)
    assert flow["errors"] == {"base": "error_pairing"}
    tv.connect_error = WebOsTvConnectionError("off")
    flow = await submit(hass, flow)
    assert flow["errors"] == {"base": "cannot_connect"}

    tv.connect_error = None
    done = await submit(hass, flow)
    assert done["type"] is FlowResultType.CREATE_ENTRY
    assert done["title"] == "LG OLED55C1"
    assert done["data"] == DATA
    assert done["result"].unique_id == UUID
    assert done["result"].state is ConfigEntryState.LOADED
    assert all(client.first_key is None for client in tv.clients[:3])
    assert not tv.connected

    again = await submit(hass, await start(hass, "user"))
    assert again["reason"] == "already_configured"


async def test_update_from_version_1(hass, tv, entity_id):
    entry = await setup(hass, version=1, unique_id=None, data={})
    assert entry.state is ConfigEntryState.SETUP_ERROR
    [flow] = hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    assert flow["step_id"] == "reauth_confirm"
    done = await submit(hass, flow)
    assert done["reason"] == "reauth_successful"
    assert (entry.version, entry.unique_id, dict(entry.data)) == (2, UUID, DATA)
    assert entry.state is ConfigEntryState.LOADED


async def test_reconfigure(hass, tv, entity_id):
    entry = await setup(hass)
    done = await submit(hass, await start(hass, "reconfigure", entry), "192.0.2.20")
    assert done["reason"] == "reconfigure_successful"
    assert entry.data == {**DATA, "host": "192.0.2.20"}

    tv.uuid = "other-tv"
    done = await submit(hass, await start(hass, "reconfigure", entry), "192.0.2.30")
    assert done["reason"] == "wrong_device"
    assert entry.data["host"] == "192.0.2.20"


async def test_card_is_served_and_loaded(hass, tv, entity_id, hass_client_no_auth):
    await setup(hass)
    [url] = [u for u in hass.data[DATA_EXTRA_MODULE_URL].urls if DOMAIN in u]
    response = await (await hass_client_no_auth()).get(url)
    assert response.status == 200
    assert "webostv-air-pointer-card" in await response.text()


async def test_session(hass, tv, entity_id, hass_ws_client):
    entry = await setup(hass)
    assert not tv.connected  # nothing is opened until a card is shown
    ws = await hass_ws_client(hass)
    send = await open_session(ws, entity_id)
    await asyncio.sleep(0.05)
    assert [client.first_key for client in tv.connected] == ["own-key"]

    await send(30, -10)
    await asyncio.sleep(0.4)
    moves = [call.args for call in tv.move.await_args_list]
    assert (sum(m[0] for m in moves), sum(m[1] for m in moves)) == (30, -10)
    assert len(moves) > 1
    await send(0, 0, 1)
    await asyncio.sleep(0.1)
    tv.click.assert_awaited_once()
    assert len(tv.connected) == 1

    tv.is_on = False
    await send(5, 5)
    assert (await ws.receive_json())["event"] == {"error": "tv_unavailable"}

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert not tv.connected
    tv.is_on = True
    await send(5, 5)
    assert (await ws.receive_json())["event"] == {"error": "not_paired"}


async def test_connection_closes_when_idle(hass, tv, entity_id, hass_ws_client):
    with patch.object(tv_module, "IDLE", 0.2):
        entry = await setup(hass)
        send = await open_session(await hass_ws_client(hass), entity_id)
        await asyncio.sleep(0.1)
        assert tv.connected
        await send(1, 0)
        await asyncio.sleep(0.15)
        assert tv.connected  # the move postponed the disconnection
        await asyncio.sleep(0.3)
        assert not tv.connected
        await send(0, 0, 1)
        await asyncio.sleep(0.05)
        tv.click.assert_awaited_once()
        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_tv_turned_on_later(hass, tv, entity_id, hass_ws_client):
    tv.connect_error = WebOsTvConnectionError("off")
    await setup(hass)
    ws = await hass_ws_client(hass)
    send = await open_session(ws, entity_id)
    assert (await ws.receive_json())["event"] == {"error": "tv_unavailable"}
    tv.connect_error = None
    await send(0, 0, 1)
    assert (await ws.receive_json())["event"] == {"error": None}
    tv.click.assert_awaited_once()


async def test_session_survives_a_failed_command(hass, tv, entity_id, hass_ws_client):
    await setup(hass)
    ws = await hass_ws_client(hass)
    send = await open_session(ws, entity_id)
    tv.click.side_effect = WebOsTvCommandError("x")
    await send(0, 0, 1)
    assert (await ws.receive_json())["event"] == {"error": "command_failed"}
    tv.click.side_effect = None
    await send(0, 0, 1)
    assert (await ws.receive_json())["event"] == {"error": None}


async def test_pairing_removed_on_the_tv(hass, tv, entity_id, hass_ws_client):
    tv.connect_error = WebOsTvPairError("refused")
    await setup(hass)
    ws = await hass_ws_client(hass)
    await open_session(ws, entity_id)
    assert (await ws.receive_json())["event"] == {"error": "not_paired"}
    [flow] = hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    assert flow["context"]["source"] == "reauth"


async def test_other_tv_is_not_paired(hass, tv, entity_id, hass_ws_client):
    await setup(hass, unique_id="other-tv")
    ws = await hass_ws_client(hass)
    await ws.send_json_auto_id({"type": f"{DOMAIN}/connect", "entity_id": entity_id})
    assert (await ws.receive_json())["error"]["code"] == "not_paired"


async def test_permission(
    hass, tv, entity_id, hass_ws_client, hass_read_only_access_token
):
    await setup(hass)
    ws = await hass_ws_client(hass, hass_read_only_access_token)
    await ws.send_json_auto_id({"type": f"{DOMAIN}/connect", "entity_id": entity_id})
    assert (await ws.receive_json())["error"]["code"] == "unauthorized"
