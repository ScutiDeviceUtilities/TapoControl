import os
from pathlib import Path
from types import SimpleNamespace

os.environ["QT_QPA_PLATFORM"] = "offscreen"

import keyring
import pytest
from PySide6.QtWidgets import QApplication

from core.plug_service import PlugService
from core.store import DeviceInfo, Store
from fakes import FakeController, FakeRunner

DESK, LAMP = "192.168.1.2", "192.168.1.3"


@pytest.fixture(scope="session")
def qt():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def passwords(monkeypatch):
    """The keyring as a dict."""
    saved = {}
    monkeypatch.setattr(keyring, "get_password", lambda _service, email: saved.get(email))
    monkeypatch.setattr(keyring, "set_password", lambda _service, email, password: saved.update({email: password}))
    return saved


@pytest.fixture
def rig(qt, passwords):
    """A plug service with two known plugs and a saved login; not started yet."""
    store = Store(Path(":memory:"))
    store.save_account("me@example.com", "right")
    store.save_devices([DeviceInfo(DESK, "Desk", "P110", "a"), DeviceInfo(LAMP, "Lamp", "P110", "b")])
    runner, controllers = FakeRunner(), []

    def make(email, password):
        controllers.append(FakeController())
        controllers[-1].login = (email, password)
        return controllers[-1]

    plugs = PlugService(store, runner, make)
    yield SimpleNamespace(plugs=plugs, store=store, runner=runner, controllers=controllers)
    plugs.timer.stop()
    runner.close()
    store.close()


@pytest.fixture
def started(rig):
    rig.plugs.start()
    rig.runner.drain()
    return rig
