import time

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QPushButton,
    QSystemTrayIcon,
    QVBoxLayout,
)

from core.async_runner import AsyncRunner
from core.controller import AuthError, TapoController
from core.energy_service import EnergyService
from core.plug_service import PlugService
from core.power_history import FETCH_EVERY_S
from core.power_lines import LIVE_SPAN, READING_SECONDS
from core.store import Store
from ui.charts import Line, LineColors, LineToggles, LiveChart
from ui.history_dialog import HistoryPanel
from ui.devices_page import DevicesPage
from ui.page_layout import ChoiceBox
from ui.login_dialog import LoginPanel
from ui.overview_page import OverviewPage
from ui.plug_card import DeviceControlRow, PlugCard, mark_first, timer_note
from ui.settings_panel import SettingsPanel
from ui.side_tabs import SideTabs
from ui import tokens as t
from ui.theme import power_icon, theme

SAMPLES = LIVE_SPAN // READING_SECONDS
WINDOWS = (("Last 10 minutes", 0, "10m"), ("Last hour", 1, "1h"), ("Last 24 hours", 24, "24h"))  # label, hours, short
PAGES = {  # page kind -> (header title, one line about it)
    "overview": ("Overview", "Power and usage across all your plugs."),
    "devices": ("Devices", "Switch plugs, rename them and set timers."),
    "energy": ("Energy", "Usage history and cost."),
    "account": ("Account", "The Tapo account that signs in to your plugs."),
    "settings": ("Settings", "Start-up and notifications."),
}


def _of_service(name: str) -> property:
    return property(lambda self: getattr(self._plugs, name), lambda self, value: setattr(self._plugs, name, value))


class MainWindow(QMainWindow):
    _controller = _of_service("controller")
    _devices = _of_service("devices")
    _state = _of_service("live")
    _energy = _of_service("energy")
    _auth_required = _of_service("auth_required")
    _timer = _of_service("timer")

    def __init__(self, store: Store, runner: AsyncRunner):
        super().__init__()
        self.setWindowTitle("TapoControl")
        self._theme = theme()
        self._theme.changed.connect(self._apply_theme)
        self._store = store
        self._runner = runner
        self._plugs = PlugService(store, runner, lambda *login: TapoController(*login), self)
        self._energy_service = EnergyService(self._plugs, store, runner, self)
        self._cards: dict[str, PlugCard] = {}
        self._colors = LineColors()
        self._trends_fetched: dict[str, float] = {}  # ip -> monotonic time of the last Overview trend

        self._chart = LiveChart(SAMPLES)
        self._window = ChoiceBox()
        self._window.setAccessibleName("Chart range")
        for label, hours, _ in WINDOWS:
            self._window.addItem(label, hours)
        self._window.currentIndexChanged.connect(self._window_changed)
        self._scan = QPushButton("Scan network")
        self._scan.clicked.connect(self.scan)
        self._all_on = QPushButton("Turn all on")
        self._all_off = QPushButton("Turn all off")
        self._all_on.clicked.connect(lambda: self.set_all_power(True))
        self._all_off.clicked.connect(lambda: self.set_all_power(False))
        self._tabs = SideTabs()
        self._logo = self._tabs._brand_icon
        intro = QHBoxLayout()
        intro.setSpacing(t.SP_MD)
        headings = QVBoxLayout()
        headings.setSpacing(t.SP_SM)
        self._headline = QLabel()
        self._headline.setProperty("role", "title")
        self._headline.setWordWrap(True)
        headings.addWidget(self._headline)
        self._subtitle = QLabel()
        self._subtitle.setProperty("tone", "muted")
        self._subtitle.setProperty("role", "small")
        self._subtitle.setWordWrap(True)
        headings.addWidget(self._subtitle)
        intro.addLayout(headings, 1)
        self._live = QLabel("●  Live · every 5s")
        self._live.setProperty("role", "caption")
        intro.addWidget(self._live, 0, Qt.AlignmentFlag.AlignVCenter)
        self._tabs.content.setContentsMargins(t.PAGE_X, t.PAGE_Y, t.PAGE_X, t.PAGE_BOTTOM)
        self._tabs.content.setSpacing(t.SECTION_GAP)
        self._tabs.content.insertLayout(0, intro)
        self._toggles = LineToggles(self._colors)
        self._toggles.changed.connect(self._render_chart)
        self._devices_page = DevicesPage(
            self._chart, self._window, self._toggles, self._scan, self._all_on, self._all_off,
        )
        self._list = self._devices_page.list
        self._list.currentItemChanged.connect(self._selection_changed)
        self._count = self._devices_page.total
        self._empty = self._devices_page.empty
        self._chart_note = self._devices_page.chart_note
        self._overview = OverviewPage(self._colors)
        self._overview.set_ranges([short for _, _, short in WINDOWS])
        self._overview.range_selected.connect(self._window.setCurrentIndex)
        self._window.currentIndexChanged.connect(self._overview.select_range)
        self._overview.card_added.connect(self._connect_card)
        self._overview.scan_requested.connect(self.scan)
        self._history = HistoryPanel(self, store, self._energy_service, self._colors)
        self._login = LoginPanel(self)
        self._settings = SettingsPanel(self, store)
        self._login.submitted.connect(self._save_login)
        self._tabs.addTab(self._overview, "overview", "Overview")
        self._tabs.addTab(self._devices_page, "devices", "Devices")
        self._overview.devices_requested.connect(lambda: self._tabs.setCurrentWidget(self._devices_page))
        self._tabs.addTab(self._history, "energy", "Energy")
        self._tabs.addTab(self._login, "account", "Account", bottom=True)
        self._tabs.addTab(self._settings, "settings", "Settings")
        self._tabs.currentChanged.connect(self._tab_changed)
        self._show_page(self._tabs.currentIndex())
        self.setCentralWidget(self._tabs)
        self.setMinimumSize(760, 640)
        self.resize(1440, 1060)
        status = self.statusBar()
        status.setSizeGripEnabled(False)
        status.hide()  # an idle bar is only a strip of empty space under the sidebar
        status.messageChanged.connect(lambda text: status.setVisible(bool(text)))
        self._setup_tray()
        self._apply_theme()
        self._theme.set_mode(store.setting("theme", "system"))

        self._plugs.changed.connect(self._render)
        self._plugs.notice.connect(
            lambda text: self._tray.showMessage("TapoControl", text, QSystemTrayIcon.MessageIcon.Warning, 8000)
        )
        self._render()

    def _apply_theme(self) -> None:
        icon = power_icon(self._theme.colors.accent)
        self.setWindowIcon(icon)
        self._logo.setPixmap(icon.pixmap(35, 35))
        if hasattr(self, "_tray"):
            self._tray.setIcon(icon)

    def _setup_tray(self) -> None:
        """Closing the window hides it to the tray; Quit in the tray menu exits."""
        self._tray = QSystemTrayIcon(power_icon(self._theme.colors.accent), self)
        menu = QMenu(self)
        for text, slot in (
            ("Show", self.show_window),
            ("Turn all on", lambda: self.set_all_power(True)),
            ("Turn all off", lambda: self.set_all_power(False)),
            ("Quit", QApplication.quit),
        ):
            action = QAction(text, menu)
            action.triggered.connect(slot)
            menu.addAction(action)
        self._tray.setContextMenu(menu)
        self._tray.setToolTip("TapoControl")
        self._tray.activated.connect(
            lambda reason: self.show_window() if reason == QSystemTrayIcon.ActivationReason.Trigger else None
        )
        self._tray.show()

    def show_window(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, event) -> None:
        if self._tray.isVisible():
            self.hide()
            event.ignore()
        else:
            event.accept()
            QApplication.quit()

    def start(self) -> None:
        self._tabs.setCurrentWidget(self._devices_page)
        self._plugs.start()
        self._login.email.setText(self._plugs.email)

    def _save_login(self) -> None:
        self._plugs.sign_in(*self._login.credentials())
        self._login.password.clear()
        if self._plugs.can_send():
            self._tabs.setCurrentWidget(self._devices_page)

    def scan(self) -> None:
        self._plugs.scan()

    def refresh(self) -> None:
        self._plugs.refresh()

    def set_all_power(self, on: bool) -> None:
        self._plugs.set_all_power(on)

    def _on_error(self, error: BaseException) -> None:
        self._plugs.report(error)

    def _fetch_trends(self) -> None:
        """The small graphs of the Overview, at most once a minute."""
        if self._tabs.currentWidget() is not self._overview or not self._plugs.can_send():
            return
        for ip in self._devices:
            last = self._trends_fetched.get(ip)
            if last is not None and time.monotonic() - last < FETCH_EVERY_S:
                continue
            self._trends_fetched[ip] = time.monotonic()
            for request, show in (
                (self._controller.hourly_today(ip), self._overview.set_hours),
                (self._controller.daily_history(ip), self._overview.set_days),
            ):
                self._plugs.submit(request, lambda r, e, ip=ip, show=show: self._on_trend(ip, show, r, e))

    def _on_trend(self, ip: str, show, result, error: BaseException | None) -> None:
        if isinstance(error, AuthError):
            self._plugs.report(error)
        elif not error:
            show(ip, result or [])

    def _render_overview(self) -> None:
        price = self._store.price_per_kwh()
        self._overview.set_plugs(self._plugs.names())
        on = sum(1 for is_on, _ in self._state.values() if is_on)
        total = sum(w for _, w in self._state.values())
        self._overview.show_live(total, on, len(self._state), price)
        sums = [self._energy[ip] for ip in self._devices if ip in self._energy]
        self._overview.show_energy(
            sum(x.today_wh for x in sums) if sums else None, sum(x.month_wh for x in sums) if sums else None, price,
        )
        self._overview.show_device_energy({ip: self._energy[ip].today_wh for ip in self._devices if ip in self._energy})
        self._tabs.show_connection_count(len(self._state))
        for ip, card in self._overview.device_cards.items():
            self._update_card(ip, card)

    def _selected_ip(self) -> str | None:
        item = self._list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _select_ip(self, ip: str) -> None:
        for index in range(self._list.count()):
            item = self._list.item(index)
            if item.data(Qt.ItemDataRole.UserRole) == ip:
                self._list.setCurrentItem(item)
                return

    def _toggle_ip(self, ip: str, on: bool) -> None:
        self._select_ip(ip)
        self._plugs.set_power(ip, on)

    def _timer_note(self, ip: str) -> str:
        deadline, on = self._plugs.timers.get(ip, (0.0, False))
        return timer_note(deadline - time.time(), on) if deadline > time.time() else ""

    def _rename(self) -> None:
        ip = self._selected_ip()
        if not ip:
            return
        name, ok = QInputDialog.getText(
            self, "Rename", "Name (empty = name from Tapo app):", text=self._devices[ip].alias
        )
        if ok:
            self._plugs.rename(ip, name)

    def _show_history(self) -> None:
        self._tabs.setCurrentWidget(self._history)

    def _show_page(self, index: int) -> None:
        """The page headline names the open page, so the icon rail is never the only orientation."""
        kind = self._tabs.kind(index)
        self._headline.setText(PAGES[kind][0])
        self._subtitle.setText(PAGES[kind][1])
        self._live.setVisible(kind in ("overview", "devices"))

    def _tab_changed(self, index: int) -> None:
        self._show_page(index)
        page = self._tabs.widget(index)
        self._plugs.watch(page in (self._overview, self._devices_page))
        if page is self._history:
            self._energy_service.load()
        elif page is self._overview:
            self._fetch_trends()

    def _card_action(self, ip: str, action: str) -> None:
        self._select_ip(ip)
        if action == "rename":
            self._rename()
        else:
            self._show_history()

    def _selection_changed(self, *_args) -> None:
        self._render_cards()

    def _show_message(self) -> None:
        text = self._plugs.message or ("Scanning the network…" if self._plugs.scanning else "")
        if self._auth_required:
            text += " Open Account to sign in."
        if text != self.statusBar().currentMessage():
            self.statusBar().showMessage(text)
        self._login.set_message(
            "Login saved. Checking it with Tapo…" if self._plugs.signing_in else self._plugs.message,
            error=self._auth_required,
        )

    def _render(self) -> None:
        self._show_message()
        self._plugs.history.fetch(self._window.currentData())
        self._fetch_trends()
        selected = self._selected_ip()
        self._list.blockSignals(True)
        for index in reversed(range(self._list.count())):
            item = self._list.item(index)
            ip = item.data(Qt.ItemDataRole.UserRole)
            if ip not in self._devices:
                self._list.takeItem(index)
                self._cards.pop(ip).deleteLater()
        for ip in self._devices:
            if ip in self._cards:
                continue
            card = DeviceControlRow(ip)
            self._connect_card(ip, card)
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, ip)
            item.setSizeHint(QSize(440, card.height()))
            self._list.addItem(item)
            self._list.setItemWidget(item, card)
            self._cards[ip] = card
        self._list.fit_cards()
        mark_first(self._cards[self._list.item(i).data(Qt.ItemDataRole.UserRole)] for i in range(self._list.count()))
        if selected in self._devices:
            self._select_ip(selected)
        elif self._list.count():
            self._list.setCurrentRow(0)
        self._list.blockSignals(False)
        self._empty.setVisible(not self._devices)
        self._list.setVisible(bool(self._devices))
        online = sum(ip in self._state for ip in self._devices)
        total = sum(w for _, w in self._state.values())
        price = self._store.price_per_kwh()
        enabled = self._plugs.can_send()
        self._devices_page.show_status(
            count=len(self._devices), online=online, on=sum(on for on, _ in self._state.values()),
            watts=total, price=price, enabled=enabled,
        )
        self._scan.setEnabled(enabled and not self._plugs.scanning)
        self._scan.setText("Scanning…" if self._plugs.scanning else "Scan network")
        self._all_on.setEnabled(enabled and bool(self._devices))
        self._all_off.setEnabled(enabled and bool(self._devices))
        self._history.render_all()
        self._render_cards()
        self._render_chart()
        self._render_overview()

    def _render_cards(self) -> None:
        for ip, card in self._cards.items():
            self._update_card(ip, card)
        for ip, card in self._overview.device_cards.items():
            if ip in self._devices:
                self._update_card(ip, card)

    def _connect_card(self, ip: str, card: PlugCard) -> None:
        """Both device surfaces use the same confirmed-state actions."""
        card.selected.connect(lambda ip=ip: self._select_ip(ip))
        card.power_requested.connect(lambda on, ip=ip: self._toggle_ip(ip, on))
        card.rename_requested.connect(lambda ip=ip: self._card_action(ip, "rename"))
        card.energy_requested.connect(lambda ip=ip: self._card_action(ip, "energy"))
        card.timer_requested.connect(lambda minutes, on, ip=ip: self._plugs.set_timer(ip, minutes, on))
        card.timer_cancelled.connect(lambda ip=ip: self._plugs.clear_timer(ip))

    def _update_card(self, ip: str, card: PlugCard) -> None:
        card.update_state(
            self._devices[ip].alias, self._state.get(ip), ip == self._selected_ip(),
            ip in self._plugs.switching or not self._plugs.can_send(),
            [watts for _, watts in self._plugs.recent.get(ip, ())], self._store.price_per_kwh(), self._timer_note(ip),
        )
        card.show_today(self._energy[ip].today_wh if ip in self._energy else None)

    def _window_changed(self) -> None:
        self._plugs.history.fetch(self._window.currentData())
        self._render_chart()

    def _render_chart(self) -> None:
        self._toggles.set_plugs(list(self._plugs.names().items()))
        hours = self._window.currentData()
        self._chart_note.setText(self._plugs.history.note())
        span = hours * 3600 if hours else None
        interval = 300 if hours else READING_SECONDS
        keyed_lines = [
            (line.id, Line(
                line.name, [ts for ts, _ in line.points], [watts for _, watts in line.points],
                None if line.color is None else self._colors(line.id), line.estimates, line.forecast,
            ))
            for line in self._plugs.history.lines(hours)
        ]
        title = f"{self._window.currentText()} · average watts" if hours else "Live watts"
        if not self._devices:
            title = "No plugs yet"
        self._chart.show_lines([line for key, line in keyed_lines if self._toggles.shown(key)], title, span, interval)
        if hours:  # the Overview follows the chosen range; plugs that are off still have history
            active = [(ip, line) for ip, line in keyed_lines if ip in self._devices]
        else:
            active = [(ip, line) for ip, line in keyed_lines if ip in self._state and self._state[ip][0]]
        self._overview.show_power(active, title, span, interval)
