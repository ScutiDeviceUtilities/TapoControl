"""Tray icon: show the window, switch every plug, quit."""
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from core.plug_service import PlugService
from icon import power_icon
from web.window import WebWindow

NOTICE_MS = 8000


class Tray(QSystemTrayIcon):
    def __init__(self, window: WebWindow, plugs: PlugService) -> None:
        super().__init__(power_icon(), window)
        menu = QMenu(window)
        for text, slot in (
            ("Show", window.show_window),
            ("Turn all on", lambda: plugs.set_all_power(True)),
            ("Turn all off", lambda: plugs.set_all_power(False)),
            ("Quit", QApplication.quit),
        ):
            action = QAction(text, menu)
            action.triggered.connect(slot)
            menu.addAction(action)
        self.setContextMenu(menu)
        self.setToolTip("TapoControl")
        self.activated.connect(
            lambda reason: window.show_window() if reason == QSystemTrayIcon.ActivationReason.Trigger else None
        )
        plugs.notice.connect(
            lambda text: self.showMessage("TapoControl", text, QSystemTrayIcon.MessageIcon.Warning, NOTICE_MS)
        )
