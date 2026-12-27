"""The main window. Its browser exists only while the window is in use."""
import logging
import time
from collections.abc import Callable
from pathlib import Path

import shiboken6
from PySide6.QtCore import QFile, QIODevice, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QGuiApplication
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineCore import QWebEngineProfile, QWebEngineScript
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication, QLabel, QMainWindow, QSystemTrayIcon

from web.bridge import Bridge
from web.page import AppPage, RequestGuard
from web.scheme import INDEX_URL, SCHEME, FileHandler

KEEP_HIDDEN_MS = 60_000
CRASH_PAUSE_S = 10
BACKGROUND = {"light": "#f0f0f0", "dark": "#0f0f0f"}  # --bg in frontend/src/styles/tokens.css
READ_THEME = "document.documentElement.dataset.theme || 'system'"

log = logging.getLogger(__name__)


def _script(name: str, source: str) -> QWebEngineScript:
    script = QWebEngineScript()
    script.setName(name)
    script.setSourceCode(source)
    script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentCreation)
    script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
    return script


def _channel_source() -> str:
    file = QFile(":/qtwebchannel/qwebchannel.js")
    file.open(QIODevice.OpenModeFlag.ReadOnly)
    return bytes(file.readAll().data()).decode()


class WebWindow(QMainWindow):
    visible_changed = Signal(bool)
    theme_seen = Signal(str)  # "system", "light" or "dark", as chosen in the page

    def __init__(
        self, bridge: Bridge, root: Path, storage: Path, theme: Callable[[], str], *,
        first_script: str = "", dev_url: str = "",
    ) -> None:
        """`root` holds the built pages, `storage` what the browser keeps. `first_script` runs before each page."""
        super().__init__()
        self._bridge = bridge
        self._root = root
        self._storage = storage
        self._theme = theme
        self._first_script = first_script
        self._dev_url = dev_url
        self._profile: QWebEngineProfile | None = None
        self._view: QWebEngineView | None = None
        self._loaded_once = False
        self._crashed_at = 0.0
        self._forget = QTimer(self, interval=KEEP_HIDDEN_MS, singleShot=True)
        self._forget.timeout.connect(self.drop_page)
        self.setMinimumSize(420, 480)
        self.resize(1200, 820)

    def show_window(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def showEvent(self, event) -> None:
        self._forget.stop()
        if self._view is None:
            self._make_page()
        self.visible_changed.emit(True)
        super().showEvent(event)

    def hideEvent(self, event) -> None:
        if not event.spontaneous():  # minimizing keeps the page
            self._forget.start()
        self._read_theme()
        self.visible_changed.emit(False)
        super().hideEvent(event)

    def closeEvent(self, event) -> None:
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.hide()
            event.ignore()
        else:
            event.accept()
            QApplication.quit()

    def drop_page(self) -> None:
        """Frees the browser's memory. Call it before the app ends too: a page must go before its profile."""
        if self._view is not None:
            view, self._view = self._view, None
            shiboken6.delete(view)

    def _make_profile(self) -> QWebEngineProfile:
        profile = QWebEngineProfile(self._storage.parent.name, self)
        profile.setPersistentStoragePath(str(self._storage))
        profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.MemoryHttpCache)
        # Qt keeps no Python reference: a dropped guard stops guarding, without an error.
        self._files = FileHandler(self._root, profile)
        self._guard = RequestGuard(self._dev_url, profile)
        profile.installUrlSchemeHandler(SCHEME, self._files)
        profile.setUrlRequestInterceptor(self._guard)
        return profile

    def _make_page(self) -> None:
        self._profile = self._profile or self._make_profile()
        self._loaded_once = False
        self._view = QWebEngineView(self)
        page = AppPage(self._profile, self._dev_url, self._view)
        color = self._background()
        page.setBackgroundColor(color)
        self.setStyleSheet(f"QMainWindow {{ background: {color.name()}; }}")
        page.scripts().insert(_script("channel", _channel_source()))
        if self._first_script:
            page.scripts().insert(_script("first", self._first_script))
        channel = QWebChannel(page)
        channel.registerObject("host", self._bridge)
        page.setWebChannel(channel)
        page.loadFinished.connect(self._loaded)
        page.renderProcessTerminated.connect(self._crashed)
        self._view.setPage(page)
        if not self._dev_url:
            self._view.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self.setCentralWidget(self._view)
        self._view.setFocus()
        page.setUrl(QUrl(self._dev_url or INDEX_URL))

    def _background(self) -> QColor:
        theme = self._theme()
        if theme not in BACKGROUND:
            dark = QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
            theme = "dark" if dark else "light"
        return QColor(BACKGROUND[theme])

    def _read_theme(self) -> None:
        if self._view is not None:
            self._view.page().runJavaScript(READ_THEME, self._on_theme)

    def _on_theme(self, theme) -> None:
        if theme in ("system", *BACKGROUND):
            self.theme_seen.emit(theme)

    def _loaded(self, ok: bool) -> None:
        self._loaded_once |= ok
        if not self._loaded_once:  # a refused link later on also counts as a failed load
            log.error("The pages could not be loaded from %s", self._dev_url or self._root)
            QTimer.singleShot(0, lambda: self._fail("The app's pages could not be loaded. Install the app again."))

    def _fail(self, text: str) -> None:
        self.drop_page()
        label = QLabel(text, alignment=Qt.AlignmentFlag.AlignCenter, wordWrap=True)
        self.setCentralWidget(label)

    def _crashed(self, status, code: int) -> None:
        log.error("The page process ended: %s, code %s", status, code)
        again = time.monotonic() - self._crashed_at > CRASH_PAUSE_S
        self._crashed_at = time.monotonic()
        QTimer.singleShot(0, self._restart if again else lambda: self._fail("The page stopped. Start the app again."))

    def _restart(self) -> None:
        self.drop_page()
        if self.isVisible():
            self._make_page()
