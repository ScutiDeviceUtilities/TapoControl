"""A real MCP client against the real server, on a free port of this computer."""
import asyncio
import json
import socket
import threading
import time

import httpx2
import pytest
from mcp.client.client import Client
from mcp.client.streamable_http import streamable_http_client
from PySide6.QtCore import QCoreApplication
from PySide6.QtGui import QGuiApplication

from agents.api import Key, connect_text, mcp_methods
from agents.server import McpServer
from agents.tools import Category, Tool, ToolBox, Waiting
from core.async_runner import AsyncRunner
from web.bridge import ApiError

SECRET = "right-key"


def until(ready, seconds=8):
    end = time.monotonic() + seconds
    while not ready():
        assert time.monotonic() < end, "took too long"
        QCoreApplication.processEvents()
        time.sleep(0.005)


def ask(work):
    """Runs a client on its own thread while the Qt thread keeps working."""
    result = {}

    def run():
        try:
            result["value"] = asyncio.run(work())
        except BaseException as error:
            result["error"] = error

    thread = threading.Thread(target=run)
    thread.start()
    until(lambda: not thread.is_alive(), 15)
    if "error" in result:
        raise result["error"]
    return result["value"]


class Lamp:
    def __init__(self):
        self.on, self.thread, self.asked = False, None, 0

    def look(self) -> dict:
        self.thread = threading.current_thread()
        return {"on": self.on}

    def switch(self, on: bool) -> Waiting:
        def done():
            self.asked += 1
            self.on = on
            return self.asked > 2

        return Waiting(done, self.look)

    def refuse(self) -> dict:
        raise ApiError("failed", "The lamp is broken.")

    def crash(self) -> dict:
        raise RuntimeError("secret detail")


@pytest.fixture
def rig(qt):
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    lamp = Lamp()
    box = ToolBox([Category("all", "All", "", [
        Tool("look", "Look", "Looks.", lamp.look, True), Tool("switch", "Switch", "Switches.", lamp.switch),
        Tool("refuse", "Refuse", "Refuses.", lamp.refuse), Tool("crash", "Crash", "Crashes.", lamp.crash),
    ], on=True)], lambda: '{"enabled": true}', lambda _text: None)
    server = McpServer("lamp", "Be careful.", box, lambda: SECRET, AsyncRunner(), port)
    server.box, server.lamp = box, lamp
    server.follow_switch()
    until(lambda: server._server and server._server.started)
    yield server
    box.set_enabled(False)
    server.follow_switch()
    until(lambda: server._server is None)


def session(rig, work, mode="auto", key=SECRET):
    async def run():
        async with httpx2.AsyncClient(headers={"Authorization": f"Bearer {key}"}) as http:
            async with Client(streamable_http_client(rig.url, http_client=http), mode=mode) as client:
                return await work(client)

    return ask(run)


@pytest.mark.parametrize("mode", ["auto", "legacy"])
def test_old_and_new_clients_list_and_call(rig, mode):
    async def work(client):
        tools = (await client.list_tools()).tools
        return tools, await client.call_tool("look", {}), await client.call_tool("switch", {"on": True})

    tools, looked, switched = session(rig, work, mode)
    assert [tool.name for tool in tools] == ["look", "switch", "refuse", "crash"]
    assert tools[0].annotations.read_only_hint and not tools[1].annotations.read_only_hint
    assert json.loads(looked.content[0].text) == {"on": False} and switched.structured_content == {"on": True}
    assert rig.lamp.thread is threading.main_thread() and rig.lamp.asked == 3


def test_switched_off_tool_is_hidden_and_refused(rig):
    rig.box.set_tool("switch", False)

    async def work(client):
        return (await client.list_tools()).tools, await client.call_tool("switch", {"on": True})

    tools, answer = session(rig, work)
    assert "switch" not in [tool.name for tool in tools]
    assert answer.is_error and "switched off" in answer.content[0].text and not rig.lamp.on


def test_failures_reach_the_agent_without_details(rig):
    async def work(client):
        return await client.call_tool("refuse", {}), await client.call_tool("crash", {})

    refused, crashed = session(rig, work)
    assert refused.is_error and refused.content[0].text == "The lamp is broken."
    assert crashed.is_error and "secret" not in crashed.content[0].text


@pytest.mark.parametrize("headers, status", [
    ({}, 401), ({"Authorization": "Bearer wrong"}, 401), ({"Authorization": SECRET}, 401),
    ({"Authorization": f"Bearer {SECRET}", "Origin": "https://example.com"}, 403),
    ({"Authorization": f"Bearer {SECRET}", "Host": "evil.example"}, 421),
])
def test_wrong_key_web_pages_and_other_hosts_are_refused(rig, headers, status):
    async def work():
        async with httpx2.AsyncClient() as http:
            body = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
            accept = {"Accept": "application/json, text/event-stream"}
            return (await http.post(rig.url, json=body, headers=accept | headers)).status_code

    assert ask(work) == status


def test_overall_switch_closes_the_port_and_opens_it_again(rig):
    rig.box.set_enabled(False)
    rig.follow_switch()
    rig.box.set_enabled(True)  # at once, while it is still stopping
    rig.follow_switch()
    until(lambda: rig._server and rig._server.started)
    assert session(rig, lambda client: client.call_tool("look", {})).structured_content == {"on": False}
    rig.box.set_enabled(False)
    rig.follow_switch()
    until(lambda: not rig.running)
    with socket.socket() as probe:
        assert probe.connect_ex(("127.0.0.1", rig._port)) != 0


def test_taken_port_is_explained(rig):
    second = McpServer("lamp", "", rig.box, lambda: SECRET, rig._runner, rig._port)
    second.follow_switch()
    assert not second.running and "another program" in second.error


def test_no_key_yet_refuses_everyone(rig):
    rig._key = lambda: None
    rig.box.set_enabled(False)
    rig.follow_switch()
    until(lambda: rig._server is None)
    rig.box.set_enabled(True)
    rig.follow_switch()
    until(lambda: rig._server and rig._server.started)

    async def work():
        async with httpx2.AsyncClient() as http:
            values = ("Bearer", "Bearer None")
            return [(await http.post(rig.url, headers={"Authorization": v})).status_code for v in values]

    assert ask(work) == [401, 401]


def test_page_methods_never_return_the_key(rig):
    saved = []
    key = Key(lambda: saved[-1] if saved else None, saved.append)
    methods = mcp_methods(rig, rig.box, key)
    methods["copy_mcp"]("claude")
    assert saved[0] in QGuiApplication.clipboard().text() and rig.url in QGuiApplication.clipboard().text()
    methods["copy_mcp"]("json")
    assert len(saved) == 1 and json.loads(QGuiApplication.clipboard().text())["mcpServers"]["lamp"]["url"] == rig.url
    methods["new_mcp_key"]()
    assert key.read() == saved[1] != saved[0]
    assert not any(value in json.dumps(methods["mcp"]()) for value in saved)
    import tomllib
    codex = tomllib.loads(connect_text("codex", "lamp", rig.url, "k"))["mcp_servers"]["lamp"]
    assert codex["http_headers"]["Authorization"] == "Bearer k"
