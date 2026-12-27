"""What the power charts show: this app's readings joined with the history each plug keeps itself."""
from __future__ import annotations

import time
from dataclasses import asdict
from typing import TYPE_CHECKING

from core import power_lines
from core.controller import AuthError
from core.power_lines import HISTORY_HOURS, PlugPower, PowerLine
from core.store import Store

if TYPE_CHECKING:
    from core.plug_service import PlugService

FETCH_EVERY_S = 60


class PowerHistory:
    def __init__(self, plugs: PlugService, store: Store) -> None:
        self._plugs = plugs
        self._store = store
        self._stored: dict[str, list[tuple[float, float]]] = {}
        self._fetched: dict[str, tuple[int, float]] = {}  # ip -> (hours, monotonic time)
        self._failed: set[str] = set()
        self.asking: set[str] = set()
        self._profiles: dict[str, tuple[float, dict]] = {}

    def ask_again(self) -> None:
        self._fetched.clear()
        self.asking.clear()

    def view(self, hours: int) -> dict:
        self.fetch(hours)
        return {
            "lines": [asdict(line) for line in self.lines(hours)],
            "span": power_lines.span(hours),
            "interval": power_lines.interval(hours),
            "note": self.note(),
        }

    def note(self) -> str:
        if not self._failed & self._plugs.devices.keys():
            return ""
        return "A plug has no stored power history, so dashed parts are estimated from its usual day."

    def lines(self, hours: int) -> list[PowerLine]:
        now = time.time()
        plugs = []
        for ip, device in self._plugs.devices.items():
            if hours:
                own = self._store.recent_samples(ip, now - HISTORY_HOURS * 3600)
            else:
                own = list(self._plugs.recent.get(ip, ()))
            on = bool(self._plugs.live.get(ip, (False,))[0])
            plugs.append(PlugPower(
                ip, device.alias, self._plugs.color(ip), on, own, self._stored.get(ip, []), self._profile(ip),
            ))
        return power_lines.power_lines(plugs, hours, now)

    def _profile(self, ip: str) -> dict:
        """The plug's usual day, read again at most once a minute."""
        cached = self._profiles.get(ip)
        if cached is None or time.monotonic() - cached[0] > FETCH_EVERY_S:
            cached = self._profiles[ip] = (time.monotonic(), self._store.profile(ip))
        return cached[1]

    def fetch(self, hours: int) -> None:
        """A whole day for a long view; one hour to estimate across a gap in the live one."""
        if not self._plugs.can_send():
            return
        for ip in self._plugs.devices:
            wanted = HISTORY_HOURS if hours else int(power_lines.has_gap(list(self._plugs.recent.get(ip, ()))))
            last = self._fetched.get(ip)
            if not wanted or (last and last[0] >= wanted and time.monotonic() - last[1] < FETCH_EVERY_S):
                continue
            self._fetched[ip] = (wanted, time.monotonic())
            self.asking.add(ip)
            request = self._plugs.controller.power_history(ip, wanted)
            self._plugs.submit(request, lambda r, e, ip=ip: self._on_answer(ip, r, e))

    def _on_answer(self, ip: str, points: list[tuple[float, float]] | None, error: BaseException | None) -> None:
        self.asking.discard(ip)
        if isinstance(error, AuthError):
            return self._plugs.report(error)
        if error or not points:  # the chart keeps this app's readings and the usual day
            self._failed.add(ip)
        else:
            self._failed.discard(ip)
            self._stored[ip] = points
        self._plugs.changed.emit()
