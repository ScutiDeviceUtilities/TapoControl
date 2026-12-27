import json

import pytest

from agent_tools import build_tools
from agents.tools import ToolBox, Waiting, input_schema
from app_api import build_methods
from conftest import DESK, LAMP
from core.controller import AuthError
from core.energy_service import EnergyService
from core.store import DeviceInfo
from web.bridge import ApiError


class Box:
    def __init__(self, rig):
        self.rig, self.saved = rig, ""
        energy = EnergyService(rig.plugs, rig.store, rig.runner)
        autostart = type("Autostart", (), {"is_enabled": staticmethod(lambda: False)})
        self.methods = build_methods(rig.plugs, energy, rig.store, autostart, lambda: None)
        self.box = self.load()

    def load(self):
        energy = EnergyService(self.rig.plugs, self.rig.store, self.rig.runner)
        categories = build_tools(self.rig.plugs, energy, self.methods)
        return ToolBox(categories, lambda: self.saved, lambda text: setattr(self, "saved", text))

    def all_on(self):
        self.box.set_enabled(True)
        for category in self.box.categories:
            self.box.set_category(category.id, True)
        return self

    def call(self, tool, **arguments):
        answer = self.box.call(tool, arguments)
        if isinstance(answer, Waiting):
            self.rig.runner.drain()
            assert answer.done()
            answer = answer.result()
        json.dumps(answer)
        return answer


@pytest.fixture
def agent(started):
    return Box(started)


def names(box):
    return {tool.name for tool in box.allowed()}


def test_nothing_is_allowed_until_the_user_switches_it_on(agent):
    assert names(agent.box) == set()
    with pytest.raises(ApiError):
        agent.box.call("list_plugs", {})
    agent.box.set_enabled(True)
    assert names(agent.box) == {"list_plugs", "get_energy", "get_power_history", "get_app_settings"}
    assert all(tool.reads for tool in agent.box.allowed())


def test_three_levels_of_switches(agent):
    box = agent.box
    box.set_enabled(True)
    box.set_category("power", True)
    box.set_tool("set_all_plugs_power", False)
    assert "set_plug_power" in names(box) and "set_all_plugs_power" not in names(box)
    box.set_category("power", False)
    assert "set_plug_power" not in names(box)
    box.set_category("power", True)
    assert "set_all_plugs_power" not in names(box)  # the tool keeps its own switch
    assert names(agent.load()) == names(box)  # and a restart keeps all of them
    box.set_enabled(False)
    assert names(agent.load()) == set()
    for change in (box.set_tool, box.set_category):
        with pytest.raises(ApiError):
            change("nope", True)


@pytest.mark.parametrize("text", [
    "{", "[]", "5", '{"enabled": "yes"}', '{"enabled": 1}',
    '{"enabled": true, "categories": {"read": 1, "power": "on"}}',
    '{"enabled": true, "categories": {"read": false, "gone": true}}',
])
def test_damaged_settings_allow_nothing(agent, text):
    agent.saved = text
    assert names(agent.load()) == set()


def test_every_tool_has_a_schema_and_no_tool_reaches_the_login(agent):
    tools = [tool for category in agent.box.categories for tool in category.tools]
    assert len({tool.name for tool in tools}) == len(tools)
    for tool in tools:
        assert input_schema(tool.run)["type"] == "object" and tool.description
        assert not any(word in tool.name for word in ("sign", "login", "password", "mcp"))
    schema = input_schema(next(t for t in tools if t.name == "get_energy").run)
    assert schema["required"] == ["range"] and len(schema["properties"]["range"]["enum"]) == 4


def test_switching_waits_for_the_plug(agent, started):
    agent.all_on()
    waiting = agent.box.call("set_plug_power", {"plug": "desk", "on": True})
    assert not waiting.done()
    started.runner.finish("power")
    assert not waiting.done()
    started.runner.finish("snapshot")
    assert waiting.done() and waiting.result()["plugs"][0]["name"] == "Desk"


def test_switch_that_is_not_confirmed_is_an_error(agent, started):
    agent.all_on()
    with pytest.raises(ApiError, match="Desk"):
        agent.call("set_plug_power", plug=DESK, on=False)  # the fake plug stays on
    started.runner.errors["power"] = TimeoutError()
    with pytest.raises(ApiError, match="did not answer in time"):
        agent.call("set_plug_power", plug=DESK, on=False)


def test_refused_login_ends_the_wait_and_later_calls(agent, started):
    agent.all_on()
    started.runner.errors["power"] = AuthError()
    with pytest.raises(ApiError, match="Login failed"):
        agent.call("set_plug_power", plug=DESK, on=False)
    with pytest.raises(ApiError, match="Login failed"):
        agent.call("set_plug_timer", plug=DESK, minutes=5, turn_on=False)
    assert agent.call("list_plugs")["connected"] is False


def test_timers(agent, started):
    agent.all_on()
    assert agent.call("set_plug_timer", plug="Lamp", minutes=5, turn_on=False)["plug"]["timer"]["turns_on"] is False
    assert agent.call("clear_plug_timer", plug="Lamp")["plug"]["timer"] is None
    started.runner.errors["timer"] = TimeoutError()
    with pytest.raises(ApiError):
        agent.call("set_plug_timer", plug="Lamp", minutes=5, turn_on=False)


def test_unknown_and_doubtful_plugs_are_refused(agent, started):
    agent.all_on()
    with pytest.raises(ApiError, match="no such plug"):
        agent.call("set_plug_power", plug="Fridge", on=False)
    started.store.save_devices([DeviceInfo(DESK, "Lamp", "P110", "a"), DeviceInfo(LAMP, "lamp", "P110", "b")])
    started.plugs._load_devices()
    with pytest.raises(ApiError, match="Several"):
        agent.call("set_plug_power", plug="Lamp", on=False)
    assert not started.runner.pending


@pytest.mark.parametrize("name, arguments", [
    ("set_plug_power", {"plug": "Desk"}), ("set_plug_power", {"plug": "Desk", "on": "yes"}),
    ("set_plug_power", {"plug": "Desk", "on": True, "x": 1}),
    ("set_plug_timer", {"plug": "Desk", "minutes": 0, "turn_on": True}),
    ("set_energy_price", {"price_per_kwh": -1}), ("get_energy", {"range": "week"}),
])
def test_wrong_arguments(agent, started, name, arguments):
    agent.all_on()
    with pytest.raises(ApiError) as error:
        agent.box.call(name, arguments)
    assert error.value.code == "bad_request" and not started.runner.pending


def test_reading_and_managing(agent):
    agent.all_on()
    used = agent.call("get_energy", range="hours", plug="Desk")
    assert used["today"]["wh"] == 420 and used["plugs"] == [{"name": "Desk", "wh": [5, 0, 7]}]
    assert len(agent.call("get_power_history", plug="Desk")["time_and_watts"]) >= 2
    assert agent.call("rename_plug", plug="Desk", name="Office")["plug"]["name"] == "Office"
    assert agent.call("set_energy_price", price_per_kwh=0.3)["price_per_kwh"] == 0.3
    changed = agent.call("set_alerts", above_watts=900, on_longer_than_minutes=0, when_offline=True)
    assert changed["alert_above_watts"] == 900 and changed["alert_when_offline"] is True
    assert agent.call("scan_plugs")["plugs"] == []
