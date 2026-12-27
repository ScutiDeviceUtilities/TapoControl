import json
import logging
import os
import sys
import tempfile
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

from PySide6.QtCore import QLockFile
from PySide6.QtNetwork import QLocalServer, QLocalSocket, QNetworkAccessManager
from PySide6.QtWidgets import QApplication

from agent_tools import INSTRUCTIONS, build_tools
from agents.api import Key, mcp_methods
from agents.server import McpServer
from agents.tools import ToolBox
from app_api import build_methods
from core import autostart
from core.async_runner import AsyncRunner
from core.energy_service import EnergyService
from core.plug_service import PlugService
from core.store import Store, default_db_path
from icon import power_icon
from tray import Tray
from web.bridge import Bridge, Feed
from web.scheme import register_scheme
from web.updates import app_version, update_methods
from web.window import WebWindow

FROZEN = getattr(sys, "frozen", False)
DEV_URL = "http://localhost:26511"
MCP_PORT = 26513
INSTANCE_NAME = "TapoControl-single-instance"
SHOW = b"show"
WAIT_MS = 500


def acquire_instance_lock(path: str | None = None) -> QLockFile | None:
    """The one lock every copy races for; None when another copy holds it. Keep the result alive while running."""
    lock = QLockFile(path or str(Path(tempfile.gettempdir()) / "TapoControl.lock"))
    lock.setStaleLockTime(0)  # a lock is stale only when its process is gone, never because it is old
    return lock if lock.tryLock(0) else None


def notify_running_instance(name: str = INSTANCE_NAME, show: bool = True) -> bool:
    """Tell a copy that is already running to open its window. True when one answered."""
    socket = QLocalSocket()
    socket.connectToServer(name)
    if not socket.waitForConnected(WAIT_MS):
        return False
    if show:
        socket.write(SHOW)
        socket.waitForBytesWritten(WAIT_MS)
    socket.disconnectFromServer()
    return True


def serve_instance(window: WebWindow, name: str = INSTANCE_NAME) -> QLocalServer | None:
    """Listen for later launches, and open the window when one asks."""
    server = QLocalServer(window)

    def connected() -> None:
        socket = server.nextPendingConnection()

        def read() -> None:
            if socket.readAll().data() == SHOW:
                window.show_window()

        socket.readyRead.connect(read)
        socket.disconnected.connect(socket.deleteLater)
        read()  # the client may have written and left before this slot ran

    server.newConnection.connect(connected)
    return server if server.listen(name) else None  # None: the name is taken


def app_folder() -> Path:
    return Path(sys._MEIPASS) if FROZEN else Path(__file__).resolve().parents[1]


def pages_folder() -> Path:
    return app_folder() / "frontend" / "dist"


def browser_folder() -> Path:
    return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "TapoControl" / "browser"


def old_theme_script(theme: str) -> str:
    """Hands the theme chosen before version 0.3 to the page, once."""
    return f"""if (!localStorage.getItem("tapo.theme-moved")) {{
        localStorage.setItem("tapo.theme-moved", "1");
        const theme = {json.dumps(theme)};
        if (theme === "light" || theme === "dark") localStorage.setItem("tapo.theme", theme);
    }}"""


def start_log(folder: Path) -> None:
    handler = RotatingFileHandler(folder / "app.log", maxBytes=500_000, backupCount=1, encoding="utf-8", delay=True)
    logging.basicConfig(
        level=logging.WARNING, handlers=[handler], format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def main() -> None:
    if FROZEN:
        os.environ.pop("QTWEBENGINE_REMOTE_DEBUGGING", None)
    register_scheme()
    app = QApplication(sys.argv)
    app.setApplicationName("TapoControl")
    app.setWindowIcon(power_icon())
    app.setQuitOnLastWindowClosed(False)  # window hides to tray
    minimized = "--minimized" in sys.argv  # autostart keeps the window in the tray
    lock = acquire_instance_lock()
    if lock is None:  # a copy is running: ask it to open its window, then leave
        for _ in range(10):  # it may still be starting its server
            if notify_running_instance(show=not minimized):
                break
            time.sleep(0.2)
        sys.exit(0)
    store = Store(default_db_path())
    start_log(default_db_path().parent)
    runner = AsyncRunner()
    plugs = PlugService(store, runner)
    energy = EnergyService(plugs, store, runner)
    methods = build_methods(plugs, energy, store, autostart, lambda: window)
    box = ToolBox(
        build_tools(plugs, energy, methods), lambda: store.setting("mcp"), lambda text: store.set_setting("mcp", text),
    )
    key = Key(store.mcp_key, store.save_mcp_key)
    mcp = McpServer("tapocontrol", INSTRUCTIONS, box, key.read, runner, MCP_PORT)
    updates = update_methods(QNetworkAccessManager(app), "TapoControl", app_version(app_folder() / "pyproject.toml"))
    bridge = Bridge(methods | updates | mcp_methods(mcp, box, key))
    window = WebWindow(
        bridge, pages_folder(), browser_folder(), lambda: store.setting("theme", "system"),
        first_script=old_theme_script(store.setting("theme", "system")),
        dev_url=DEV_URL if "--dev" in sys.argv and not FROZEN else "",
    )
    window.setWindowTitle("TapoControl")
    window.theme_seen.connect(lambda theme: store.set_setting("theme", theme))
    state_feed = Feed(bridge, "state", plugs.state, window)
    energy_feed = Feed(bridge, "energy", lambda: None, window)
    mcp_feed = Feed(bridge, "mcp", bridge.methods["mcp"], window)
    mcp.changed.connect(mcp_feed.poke)
    plugs.changed.connect(state_feed.poke)
    energy.changed.connect(energy_feed.poke)
    for follow in (state_feed.set_active, energy_feed.set_active, mcp_feed.set_active, plugs.watch):
        window.visible_changed.connect(follow)
    plugs.watch(False)
    tray = Tray(window, plugs)
    tray.show()
    serve_instance(window)
    if not minimized:
        window.show()
    plugs.start()
    mcp.follow_switch()
    code = app.exec()
    tray.hide()
    window.drop_page()
    store.close()
    lock.unlock()
    sys.exit(code)
