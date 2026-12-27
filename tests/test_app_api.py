import inspect
import json
import logging
from pathlib import Path
from types import SimpleNamespace

import pytest
from PySide6.QtWidgets import QFileDialog

import app_api
from app_api import build_methods
from conftest import DESK
from agents.api import mcp_methods
from core.energy_service import EnergyService
from web.bridge import Bridge
from web.updates import update_methods

METHODS = Path(__file__).parents[1] / "frontend" / "src" / "api" / "methods.json"


@pytest.fixture
def api(started):
    switch = SimpleNamespace(on=False)
    switch.is_enabled = lambda: switch.on
    switch.set_enabled = lambda on: setattr(switch, "on", on)
    energy = EnergyService(started.plugs, started.store, started.runner)
    methods = build_methods(started.plugs, energy, started.store, switch, lambda: None)
    bridge, replies = Bridge(methods), []
    bridge.reply.connect(lambda _id, text: replies.append(json.loads(text)))

    def call(method, **args):
        bridge.call(1, method, json.dumps(args))
        return replies[-1]

    return SimpleNamespace(call=call, methods=methods, switch=switch, rig=started)


def test_names_and_arguments_equal_the_page_list(api):
    listed = json.loads(METHODS.read_text(encoding="utf-8"))
    methods = api.methods | update_methods(None, "", "") | mcp_methods(None, None, None)
    assert {name: list(inspect.signature(method).parameters) for name, method in methods.items()} == listed


@pytest.mark.parametrize("method, args", [
    ("set_power", {"ip": "10.0.0.1", "on": True}),
    ("set_timer", {"ip": "10.0.0.1", "minutes": 5, "on": True}),
    ("set_timer", {"ip": DESK, "minutes": 0, "on": True}),
    ("set_timer", {"ip": DESK, "minutes": 1441, "on": True}),
    ("clear_timer", {"ip": "10.0.0.1"}),
    ("rename", {"ip": "10.0.0.1", "name": "x"}),
    ("rename", {"ip": DESK, "name": "x" * 65}),
    ("power", {"hours": 2}),
    ("energy", {"range": "week"}),
    ("energy", {"range": "all", "ips": ["10.0.0.1"]}),
    ("set_price", {"price": -1}),
    ("sign_in", {"email": " ", "password": "x"}),
    ("save_settings", {"autostart": False, "alertWatts": -1, "alertMinutes": 0, "alertOffline": False}),
])
def test_bad_values_are_refused(api, method, args):
    assert api.call(method, **args)["error"]["code"] == "bad_request"
    assert not api.rig.runner.pending


def test_actions_need_a_login(api):
    api.rig.plugs._stop("Login failed.")
    for method, args in (
        ("scan", {}), ("set_all_power", {"on": False}), ("set_power", {"ip": DESK, "on": False}),
        ("set_timer", {"ip": DESK, "minutes": 5, "on": True}), ("clear_timer", {"ip": DESK}),
    ):
        assert api.call(method, **args)["error"] == {"code": "auth", "message": "Login failed."}
    assert "ok" in api.call("rename", ip=DESK, name="Office")
    assert "Office" in api.rig.plugs.names().values()


def test_password_never_comes_back(api, caplog, monkeypatch):
    secret = "hunter2-secret"
    with caplog.at_level(logging.DEBUG):
        answers = [api.call("sign_in", email="me@example.com", password=secret), api.call("state")]
        api.rig.runner.drain()
        answers.append(api.call("state"))

        def fail(*_):
            raise RuntimeError(f"cannot store {secret}")

        monkeypatch.setattr(api.rig.store, "save_account", fail)
        answers.append(api.call("sign_in", email="me@example.com", password=secret))
    assert answers[0] == {"ok": None} and answers[-1]["error"]["code"] == "failed"
    assert secret not in json.dumps(answers) + caplog.text


def test_settings_round_trip_and_refused_autostart(api):
    values = {"autostart": True, "alertWatts": 1500, "alertMinutes": 60, "alertOffline": True}
    assert api.call("save_settings", **values) == {"ok": None}
    assert api.switch.on and api.call("settings") == {"ok": values}

    def refuse(_on):
        raise OSError("denied")

    api.switch.set_enabled = refuse
    assert api.call("save_settings", **values | {"autostart": False, "alertWatts": 1})["error"]["code"] == "failed"
    assert api.call("settings") == {"ok": values}


def test_export_saves_cancels_and_reports_failure(api, monkeypatch, tmp_path):
    api.call("load_energy")
    api.rig.runner.drain()
    target = [str(tmp_path / "out.csv")]
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (target[0], ""))
    assert api.call("export_csv", range="hours") == {"ok": {"saved": True}}
    assert len((tmp_path / "out.csv").read_text(encoding="utf-8").splitlines()) == 4
    target[0] = ""
    assert api.call("export_csv", range="hours") == {"ok": {"saved": False}}
    target[0] = str(tmp_path / "missing" / "out.csv")
    assert api.call("export_csv", range="hours")["error"]["code"] == "failed"
    assert set(app_api.RANGE_NAMES) == {"hours", "quarter", "year", "all"}
