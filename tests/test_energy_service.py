import csv
import io
from datetime import date, timedelta

import pytest

from conftest import DESK, LAMP
from core.controller import AuthError
from core.energy_service import EnergyService


@pytest.fixture
def energy(started):
    service = EnergyService(started.plugs, started.store, started.runner)
    service.load()
    return service


def test_totals_cost_and_partial_answers(started, energy):
    assert energy.view("quarter", None)["reporting"] == 0
    started.runner.drain()
    energy.set_price(0.5)
    view = energy.view("quarter", None)
    assert (view["reporting"], view["plugs"], view["loading"]) == (2, 2, False)
    assert view["today"]["wh"] == 840 and view["today"]["cost"] == pytest.approx(0.42)
    assert energy.view("quarter", [DESK])["today"]["wh"] == 420
    assert energy.view("quarter", [])["today"]["wh"] is None


def test_older_history_is_fetched_once(started, energy):
    started.runner.drain()
    controller = started.controllers[0]
    assert len(controller.named("full")) == 2 and started.store.backfilled(DESK)
    EnergyService(started.plugs, started.store, started.runner).load()
    started.runner.drain()
    assert len(controller.named("full")) == 2 and len(controller.named("daily")) == 4


def test_failed_backfill_is_tried_again_and_keeps_stored_days(started, energy):
    started.runner.errors["full"] = TimeoutError()
    started.runner.drain()
    assert not started.store.backfilled(DESK)
    view = energy.view("quarter", None)
    assert view["lines"][0]["wh"][0] == 420 and "Older history unavailable" in view["stored"]


def test_reload_waits_a_minute_unless_it_failed(started, energy):
    started.runner.drain()
    energy.load()
    assert not started.runner.pending
    started.runner.errors["hourly"] = ConnectionError()
    energy._loaded_at = None
    energy.load()
    started.runner.drain()
    assert "unreachable" in energy.view("hours", None)["error"]
    energy.load()
    assert started.runner.pending


def test_refused_login_reaches_the_plug_service(started, energy):
    started.runner.errors["energy"] = AuthError()
    started.runner.finish("energy")
    assert not started.plugs.can_send()


def test_removed_plug_drops_late_answers(started, energy):
    late = list(started.runner.pending)
    started.runner.pending = []
    started.store.save_devices([d for d in started.store.devices() if d.ip == DESK])
    started.plugs._load_devices()
    started.plugs.changed.emit()
    started.runner.drain()
    for coro, callback in late:
        coro.close()
        callback(None, ConnectionError())
    view = energy.view("quarter", None)
    assert view["plugs"] == 1 and view["error"] == ""


def test_missing_day_is_zero_but_days_before_the_first_are_unknown(started, energy):
    started.runner.drain()
    today = date.today()
    start = today - timedelta(days=min(3, (today - date(today.year, (today.month - 1) // 3 * 3 + 1, 1)).days))
    if (today - start).days < 3:
        pytest.skip("quarter is too young")
    for table_ip in (DESK, LAMP):
        started.store._db.execute("DELETE FROM daily_energy WHERE ip = ?", (table_ip,))
    started.store.save_daily(DESK, [(start, 10), (today, 30)])
    started.store.save_daily(LAMP, [(start + timedelta(days=1), 5)])
    energy._rows = {ip: started.store.daily(ip) for ip in (DESK, LAMP)}
    view = energy.view("quarter", None)
    lines = {line["name"]: line["wh"][:view["known"]] for line in view["lines"]}
    assert lines == {"Desk": [10, 0, 30], "Lamp": [None, 5, 0]}


def test_csv_holds_the_chosen_plugs_only(started, energy):
    started.runner.drain()
    both = list(csv.reader(io.StringIO(energy.csv("hours", None))))
    one = list(csv.reader(io.StringIO(energy.csv("hours", [LAMP]))))
    assert len(both) == len(one) == 4
    assert "10" in "".join(both[1]) or "0.01" in "".join(both[1])
    assert both[1] != one[1]
