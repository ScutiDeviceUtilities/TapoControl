import time

import pytest

from conftest import DESK, LAMP
from core import plug_service
from core.controller import AuthError
from core.plug_service import NO_ANSWER, NO_LOGIN, REJECTED
from core.store import DeviceInfo


def plug(rig, ip=DESK):
    return next(p for p in rig.plugs.state()["plugs"] if p["ip"] == ip)


def test_start_reads_every_plug_with_the_saved_login(started):
    assert started.controllers[0].login == ("me@example.com", "right")
    state = started.plugs.state()
    assert state["signedIn"] and state["message"] == ""
    assert [p["online"] for p in state["plugs"]] == [True, True]
    assert state["watts"] == pytest.approx(69.6) and state["monthWh"] == 25360


def test_no_saved_login_sends_nothing(rig, passwords):
    passwords.clear()
    rig.plugs.start()
    state = rig.plugs.state()
    assert (state["signedIn"], state["message"]) == (False, NO_LOGIN)
    assert not rig.runner.pending and not rig.plugs.timer.isActive()
    assert len(state["plugs"]) == 2


def test_rejected_login_stops_everything(rig):
    rig.runner.errors["snapshot"] = AuthError()
    rig.plugs.start()
    rig.runner.finish()
    state = rig.plugs.state()
    assert (state["signedIn"], state["message"]) == (False, REJECTED)
    assert not rig.plugs.timer.isActive()
    rig.runner.drain()
    for action in (
        rig.plugs.refresh, rig.plugs.scan, rig.plugs.fetch_energy,
        lambda: rig.plugs.set_power(DESK, False), lambda: rig.plugs.power(24), lambda: rig.plugs.set_all_power(False),
    ):
        action()
    assert not rig.runner.pending


def test_new_login_recovers_and_drops_answers_of_the_old_one(rig):
    rig.plugs.start()
    old = list(rig.runner.pending)
    rig.runner.pending = []
    rig.plugs.sign_in("new@example.com", "other")
    assert rig.plugs.state()["signingIn"]
    for coro, callback in old:
        coro.close()
        callback(None, AuthError())
    assert rig.plugs.can_send() and rig.plugs.state()["signingIn"]
    rig.runner.finish("snapshot")
    state = rig.plugs.state()
    assert state["signedIn"] and not state["signingIn"] and state["email"] == "new@example.com"
    assert rig.controllers[1].login == ("new@example.com", "other")


def test_login_without_any_answer_says_it_is_not_checked(rig):
    rig.plugs.start()
    rig.runner.drain()
    rig.runner.errors["snapshot"] = TimeoutError()
    rig.plugs.sign_in("me@example.com", "x")
    rig.runner.finish("snapshot")
    assert rig.plugs.state()["message"] == NO_ANSWER and not rig.plugs.signing_in


def test_unsaved_login_changes_nothing(started, monkeypatch):
    def fail(*_):
        raise RuntimeError("vault closed")

    monkeypatch.setattr(started.store, "save_account", fail)
    started.plugs.sign_in("new@example.com", "secret")
    state = started.plugs.state()
    assert state["email"] == "me@example.com" and state["signedIn"] and not state["signingIn"]
    assert "could not be saved" in state["message"]


def test_switch_waits_for_a_reading_that_began_after_the_press(started):
    plugs, runner = started.plugs, started.runner
    plugs.refresh()
    plugs.set_power(DESK, False)
    assert plug(started)["pending"] and plug(started)["on"] is False
    runner.finish("snapshot")  # began before the press
    assert plug(started)["pending"]
    runner.finish("power")
    runner.finish("snapshot")
    assert not plug(started)["pending"]
    assert not plug(started, LAMP)["pending"]


def test_failed_switch_goes_back(started):
    started.runner.errors["power"] = TimeoutError()
    started.plugs.set_power(DESK, False)
    started.runner.finish()
    assert plug(started)["on"] and not plug(started)["pending"]
    assert "did not answer in time" in started.plugs.state()["message"]


def test_second_press_wins_over_the_first(started):
    started.plugs.set_power(DESK, False)
    started.plugs.set_power(DESK, False)
    started.plugs.set_power(DESK, True)
    assert started.runner.names() == ["power", "power"]
    started.runner.finish("power")
    assert plug(started)["on"]


def test_third_failure_rescans_once_a_minute(started, monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(plug_service.time, "monotonic", lambda: now[0])
    started.runner.errors["snapshot"] = TimeoutError()
    found = started.controllers[0]
    found.discover = lambda: found._answer([DeviceInfo("192.168.1.9", "Desk", "P110", "a")], "discover")
    started.plugs.rename(DESK, "Office")

    def fail():
        started.plugs.refresh()
        started.runner.finish("snapshot")

    fail()
    fail()
    assert "discover" not in started.runner.names()
    fail()
    fail()
    assert started.runner.names().count("discover") == 1
    started.runner.drain()
    assert started.plugs.names() == {"192.168.1.9": "Office", LAMP: "Lamp"}


def test_automatic_scan_that_finds_nothing_keeps_the_plugs(started):
    """The PC starts before its network is up."""
    started.runner.errors["snapshot"] = TimeoutError()
    for _ in range(4):
        started.plugs.refresh()
        started.runner.finish()
    assert started.controllers[0].named("discover") and set(started.plugs.devices) == {DESK, LAMP}
    started.runner.errors.clear()
    started.plugs.refresh()
    started.runner.drain()
    assert plug(started)["online"]


def test_scan_by_the_user_forgets_missing_plugs(started):
    started.plugs.scan()
    started.runner.drain()
    assert started.plugs.state()["plugs"] == []


def test_colour_stays_when_a_plug_moves_or_leaves(started):
    colors = started.plugs._colors.copy()
    started.store.save_devices([DeviceInfo("192.168.1.9", "Zed", "P110", "b")])
    started.plugs._load_devices()
    assert started.plugs.color("192.168.1.9") == colors["b"]


def test_timer_shows_only_after_the_plug_took_it(started):
    started.plugs.set_timer(DESK, 30, False)
    assert plug(started)["timer"] is None
    started.runner.finish()
    timer = plug(started)["timer"]
    assert timer["on"] is False and timer["at"] == pytest.approx(time.time() + 1800, abs=5)
    started.plugs.clear_timer(DESK)
    started.runner.finish()
    assert plug(started)["timer"] is None


def test_alert_fires_once(started):
    notices = []
    started.plugs.notice.connect(notices.append)
    started.store.set_setting("alert_watts", "30")
    for _ in range(3):
        started.plugs.refresh()
        started.runner.finish("snapshot")
    assert len(notices) == 2 and any("Desk" in text for text in notices)


def test_hidden_window_does_not_ask_for_totals(started, monkeypatch):
    started.plugs.watch(False)
    monkeypatch.setattr(plug_service.time, "monotonic", lambda: 1e9)
    started.plugs.refresh()
    assert set(started.runner.names()) == {"snapshot"}
    started.plugs.watch(True)
    assert started.runner.names().count("energy") == 2


def test_long_power_view_falls_back_to_own_readings(started):
    started.runner.errors["history"] = TimeoutError()
    started.plugs.power(24)
    started.runner.finish()
    view = started.plugs.power(24)
    assert [line["name"] for line in view["lines"]] == ["Overall", "Desk", "Lamp"]
    assert "no stored power history" in view["note"] and view["span"] == 86400
    assert view["lines"][0]["points"][-1][1] == pytest.approx(69.6)
