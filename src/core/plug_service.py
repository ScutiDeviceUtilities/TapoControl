"""The plugs as the app knows them: sign-in, polling, switching, timers and alerts. No window code."""
import itertools
import logging
import time
from collections import deque
from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import QObject, QTimer, Signal

from core.alerts import AlertEngine, AlertSettings
from core.async_runner import AsyncRunner
from core.controller import AuthError, EnergySummary, TapoController
from core.messages import action_error
from core.power_history import FETCH_EVERY_S, PowerHistory
from core.power_lines import HISTORY_HOURS, LIVE_SPAN, READING_SECONDS
from core.store import DeviceInfo, Store

RECENT = LIVE_SPAN // READING_SECONDS  # readings kept for the live chart
OFFLINE_AFTER = 3  # failed readings in a row before looking for a new address
RESCAN_COOLDOWN_S = 60
MESSAGE_MS = 5000

NO_LOGIN = "Connect your plugs with the email and password of your Tapo app."
REJECTED = "Login failed. Check your Tapo email and password."
NO_ANSWER = "Login saved, but no plug answered yet, so it is not checked."

log = logging.getLogger(__name__)


@dataclass(eq=False)
class Switching:
    """One press of a power switch, until the plug confirms it."""

    on: bool
    sent: bool = False


def alert_settings(store: Store) -> AlertSettings:
    return AlertSettings(
        int(store.setting("alert_watts", "0")),
        int(store.setting("alert_minutes", "0")),
        store.setting("alert_offline", "0") == "1",
    )


class PlugService(QObject):
    changed = Signal()
    notice = Signal(str)

    def __init__(
        self, store: Store, runner: AsyncRunner,
        make_controller: Callable[[str, str], TapoController] = TapoController, parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._store = store
        self._runner = runner
        self._make_controller = make_controller
        self.controller: TapoController | None = None
        self.generation = 0  # goes up with each sign-in; answers of an earlier account are dropped
        self.auth_required = False
        self.signing_in = False
        self.scanning = False
        self.watched = True  # a window shows the plugs, so energy totals are worth asking for
        self.email = ""
        self.message = ""
        self.devices: dict[str, DeviceInfo] = {}
        self.live: dict[str, tuple[bool, float]] = {}  # ip -> (on, watts) of the plugs that answer
        self.recent: dict[str, deque[tuple[float, float]]] = {}
        self.energy: dict[str, EnergySummary] = {}
        self.switching: dict[str, Switching] = {}
        self.timers: dict[str, tuple[float, bool]] = {}  # ip -> (deadline, on); only those set in this app
        self.timing: set[str] = set()  # plugs that have not answered a timer change yet
        self.timer_failed: dict[str, bool] = {}
        self._colors: dict[str, int] = {}
        self._inflight: set[str] = set()
        self._failures: dict[str, int] = {}
        self._last_rescan: float | None = None
        self._alerts = AlertEngine()
        self._energy_fetched: dict[str, float] = {}
        self.history = PowerHistory(self, store)
        self.timer = QTimer(self, interval=READING_SECONDS * 1000)
        self.timer.timeout.connect(self.refresh)
        self._message_timer = QTimer(self, interval=MESSAGE_MS, singleShot=True)
        self._message_timer.timeout.connect(lambda: self._say("", emit=True))

    # Sign-in

    def start(self) -> None:
        self._load_devices()
        self._restore_recent()
        account = self._store.account()
        if account is None:
            self._stop(NO_LOGIN)
            return
        self.email = account[0]
        self.controller = self._make_controller(*account)
        self._connect()

    def sign_in(self, email: str, password: str) -> None:
        try:
            self._store.save_account(email, password)
        except Exception as error:
            log.error("The login could not be saved: %s", type(error).__name__)
            self._say("The login could not be saved. Try again.", emit=True)
            return
        self.email = email
        self.controller = self._make_controller(email, password)
        self.generation += 1
        self._inflight.clear()
        self.switching.clear()
        self.timing.clear()
        self.energy.clear()
        self._energy_fetched.clear()
        self.history.ask_again()
        self.scanning = False
        self.signing_in = True
        self._connect()

    def _connect(self) -> None:
        self.auth_required = False
        self._say("")
        self.timer.start()
        self.changed.emit()
        if self.devices:
            self.refresh()
        else:
            self.scan()

    def _stop(self, message: str) -> None:
        """Nothing goes to the plugs until the next sign-in: they lock themselves after repeated failed logins."""
        self.auth_required = True
        self.signing_in = False
        self.scanning = False
        self.switching.clear()
        self.live.clear()  # nothing keeps these readings current now
        self.timer.stop()
        self._say(message, emit=True)

    def can_send(self) -> bool:
        return self.controller is not None and not self.auth_required

    def submit(self, coro: Coroutine[Any, Any, Any], callback: Callable[[Any, BaseException | None], None]) -> None:
        generation = self.generation

        def completed(result, error):
            if generation == self.generation:
                callback(result, error)

        self._runner.submit(coro, completed)

    def report(self, error: BaseException) -> None:
        if not isinstance(error, AuthError):
            self._say(action_error(error), emit=True)
        elif not self.auth_required:
            self._stop(REJECTED)

    def _say(self, message: str, *, brief: bool = False, emit: bool = False) -> None:
        self._message_timer.stop()
        self.message = message
        if brief:
            self._message_timer.start()
        if emit:
            self.changed.emit()

    # What a window shows

    def state(self) -> dict:
        now = time.time()
        months = [self.energy[ip].month_wh for ip in self.devices if ip in self.energy]
        return {
            "email": self.email,
            "signedIn": self.can_send(),
            "signingIn": self.signing_in,
            "message": self.message,
            "scanning": self.scanning,
            "plugs": [self._plug_state(d, now) for d in self.devices.values()],
            "watts": sum(watts for _, watts in self.live.values()),
            "monthWh": sum(months) if months else None,
            "price": self._store.price_per_kwh(),
        }

    def _plug_state(self, device: DeviceInfo, now: float) -> dict:
        ip = device.ip
        live, switching, energy = self.live.get(ip), self.switching.get(ip), self.energy.get(ip)
        deadline, timer_on = self.timers.get(ip, (0.0, False))
        return {
            "ip": ip,
            "name": device.alias,
            "model": device.model,
            "online": live is not None,
            "on": switching.on if switching else bool(live and live[0]),
            "watts": live[1] if live else None,
            "pending": switching is not None,
            "todayWh": energy.today_wh if energy else None,
            "timer": {"at": deadline, "on": timer_on} if deadline > now else None,
            "color": self.color(ip),
        }

    def names(self) -> dict[str, str]:
        return {ip: d.alias for ip, d in self.devices.items()}

    def color(self, ip: str) -> int:
        """A plug keeps its place in the colour order while others come and go."""
        return self._colors[self._identity(self.devices[ip])]

    @staticmethod
    def _identity(device: DeviceInfo) -> str:
        return device.device_id or device.ip

    # Actions

    def scan(self, *, automatic: bool = False) -> None:
        """An automatic scan keeps plugs it does not find: the network may be down, or a plug without power."""
        if not self.can_send() or self.scanning:
            return
        self.scanning = True
        self._say("", emit=True)
        self.submit(self.controller.discover(), lambda found, error: self._on_scanned(found, error, automatic))

    def set_power(self, ip: str, on: bool) -> None:
        if not self.can_send() or ip not in self.devices:
            return
        current = self.switching.get(ip)
        if current and current.on == on:
            return
        switching = self.switching[ip] = Switching(on)
        self._say("", emit=True)

        def done(_result, error):
            if self.switching.get(ip) is not switching:
                return
            if error:
                del self.switching[ip]
                return self.report(error)
            switching.sent = True
            if ip not in self._inflight:  # otherwise the reading under way asks again when it ends
                self._read(ip)

        self.submit(self.controller.set_power(ip, on), done)

    def set_all_power(self, on: bool) -> None:
        for ip in list(self.devices):
            self.set_power(ip, on)

    def set_timer(self, ip: str, minutes: int, on: bool) -> None:
        if self.can_send() and ip in self.devices:
            self._change_timer(ip, self.controller.set_timer(ip, minutes, on), (minutes * 60, on))

    def clear_timer(self, ip: str) -> None:
        if self.can_send() and ip in self.devices:
            self._change_timer(ip, self.controller.clear_timer(ip), None)

    def _change_timer(self, ip: str, request: Coroutine, timer: tuple[int, bool] | None) -> None:
        self._say("")
        self.timing.add(ip)

        def done(_result, error):
            self.timing.discard(ip)
            self.timer_failed[ip] = bool(error)
            if error:
                return self.report(error)
            if timer:
                self.timers[ip] = (time.time() + timer[0], timer[1])
            else:
                self.timers.pop(ip, None)
            self.changed.emit()

        self.submit(request, done)

    def rename(self, ip: str, name: str) -> None:
        self._store.set_nickname(ip, name)
        self._load_devices()
        self.changed.emit()

    # Readings

    def refresh(self) -> None:
        if not self.can_send():
            return
        for ip in self.devices:
            if ip not in self._inflight:
                self._read(ip)
        if self.watched:
            self.fetch_energy()

    def watch(self, on: bool) -> None:
        """Whether a window shows the plugs."""
        self.watched = on
        if on:
            self.fetch_energy()

    def _read(self, ip: str) -> None:
        if not self.can_send() or ip not in self.devices:
            return
        self._inflight.add(ip)
        switching = self.switching.get(ip)
        # A reading that began before the plug took the press cannot confirm it.
        confirms = switching if switching and switching.sent else None
        self.submit(self.controller.snapshot(ip), lambda r, e: self._on_reading(ip, r, e, confirms))

    def _on_reading(
        self, ip: str, reading: tuple[bool, float] | None, error: BaseException | None, confirms: Switching | None,
    ) -> None:
        self._inflight.discard(ip)
        if confirms and self.switching.get(ip) is confirms:
            del self.switching[ip]
        if error:
            self.live.pop(ip, None)
            if isinstance(error, AuthError):
                return self.report(error)
            self._failures[ip] = self._failures.get(ip, 0) + 1
            if self.signing_in and not self._inflight:
                self.signing_in = False
                self._say(NO_ANSWER)
            self._maybe_rescan(ip)
        elif reading:
            self._failures.pop(ip, None)
            if self.signing_in:  # the first answer from a plug confirms the login
                self.signing_in = False
                self._say("Signed in. Your plugs are connected.", brief=True)
            elif self.message == NO_ANSWER:
                self._say("")
            now = time.time()
            self.live[ip] = reading
            self.recent.setdefault(ip, deque(maxlen=RECENT)).append((now, reading[1]))
            self._store.add_sample(ip, now, reading[1])
        self._check_alerts(ip)
        self.changed.emit()
        waiting = self.switching.get(ip)
        if waiting and waiting.sent:
            self._read(ip)

    def _on_scanned(self, devices: list[DeviceInfo] | None, error: BaseException | None, automatic: bool) -> None:
        self.scanning = False
        if error:
            self.signing_in = False
            return self.report(error)
        self._store.save_devices(devices, keep_missing=automatic)
        self._load_devices()
        if automatic:
            pass  # the plugs show their own state
        elif devices:
            self._say(f"Found {len(devices)} plug{'s' if len(devices) != 1 else ''}", brief=True)
        elif self.signing_in:
            self.signing_in = False
            self._say("Login saved, but no plug was found, so it is not checked. Scan again when a plug is on.")
        else:
            self._say("No P110 plug found")
        self.changed.emit()
        self.refresh()

    def _load_devices(self) -> None:
        self.devices = {d.ip: d for d in self._store.devices()}
        for known in (self.live, self._failures, self.energy, self.switching):
            for ip in known.keys() - self.devices.keys():
                del known[ip]
        used = {self._identity(d) for d in self.devices.values()}
        self._colors = {key: slot for key, slot in self._colors.items() if key in used}
        for device in self.devices.values():
            taken = set(self._colors.values())
            self._colors.setdefault(self._identity(device), next(n for n in itertools.count() if n not in taken))

    def _restore_recent(self) -> None:
        """The live chart does not restart empty."""
        now = time.time()
        self._store.prune_samples(now - HISTORY_HOURS * 3600)
        for ip in self.devices:
            self.recent[ip] = deque(self._store.recent_samples(ip, now - LIVE_SPAN), maxlen=RECENT)

    def _maybe_rescan(self, ip: str) -> None:
        """A plug that keeps failing may have a new address."""
        now = time.monotonic()
        rested = self._last_rescan is None or now - self._last_rescan >= RESCAN_COOLDOWN_S
        if self._failures[ip] >= OFFLINE_AFTER and rested:
            self._last_rescan = now
            self.scan(automatic=True)

    def _check_alerts(self, ip: str) -> None:
        name = self.devices[ip].alias if ip in self.devices else ip
        offline = self._failures.get(ip, 0) >= OFFLINE_AFTER
        for message in self._alerts.check(
            ip, name, self.live.get(ip), offline, alert_settings(self._store), time.time()
        ):
            self.notice.emit(message)

    def fetch_energy(self) -> None:
        """Today's and this month's totals, at most once a minute per plug."""
        if not self.can_send():
            return
        for ip in self.devices:
            last = self._energy_fetched.get(ip)
            if last is not None and time.monotonic() - last < FETCH_EVERY_S:
                continue
            self._energy_fetched[ip] = time.monotonic()
            self.submit(self.controller.energy(ip), lambda r, e, ip=ip: self._on_energy(ip, r, e))

    def _on_energy(self, ip: str, summary: EnergySummary | None, error: BaseException | None) -> None:
        if isinstance(error, AuthError):
            self.report(error)
        elif summary and ip in self.devices:  # any other failure keeps the old value
            self.energy[ip] = summary
            self.changed.emit()

    def power(self, hours: int) -> dict:
        return self.history.view(hours)
