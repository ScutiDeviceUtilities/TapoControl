"""Energy totals and history of the plugs: loading, one-time backfill, ranges, forecasts and CSV."""
import time
from collections.abc import Callable
from datetime import date, timedelta

from PySide6.QtCore import QObject, Signal

from core.async_runner import AsyncRunner
from core.controller import AuthError, EnergySummary, UsageSummary, monthly_totals, quarter_start
from core.export import history_csv
from core.forecast import forecast_days, forecast_months
from core.messages import energy_error
from core.plug_service import PlugService
from core.store import Store

RANGES = {"hours": "hour", "quarter": "day", "year": "month", "all": "month"}  # range -> what one column holds
RELOAD_AFTER_S = 60
FORECAST_NOTE = "Lighter dashed columns are a forecast: "

Key = date | int  # a day, the first day of a month, or an hour


def _minutes(minutes: int) -> str:
    return f"{minutes // 60} h {minutes % 60:02d} m"


def _label(key: Key, kind: str) -> str:
    if kind == "hour":
        return f"{key:02d}:00"
    return key.strftime("%Y-%m" if kind == "month" else "%Y-%m-%d")


class EnergyService(QObject):
    changed = Signal()

    def __init__(self, plugs: PlugService, store: Store, runner: AsyncRunner, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._plugs = plugs
        self._store = store
        self._runner = runner
        self._revision = 0  # goes up when the account or the set of plugs changes
        self._source: tuple | None = None
        self._loaded_at: float | None = None
        self._waiting = 0
        self._clear()
        plugs.changed.connect(self._follow_plugs)

    def _clear(self) -> None:
        self._summaries: dict[str, EnergySummary] = {}
        self._usages: dict[str, UsageSummary] = {}
        self._rows: dict[str, list[tuple[date, int]]] = {}
        self._hours: dict[str, list[int]] = {}
        self._loading_older: set[str] = set()
        self._older_failed = False
        self._error = ""

    @property
    def loading(self) -> bool:
        return self._waiting > 0

    def _follow_plugs(self) -> None:
        if self._source is not None and self._source != self._current_source():
            self.load()

    def _current_source(self) -> tuple:
        return self._plugs.generation, self._plugs.can_send(), frozenset(self._plugs.devices)

    def load(self) -> None:
        """Ask every plug, at most once a minute. Known values stay until their answer comes."""
        source = self._current_source()
        if source != self._source:
            self._source = source
            self._revision += 1
            self._loaded_at = None
            self._waiting = 0
            self._clear()
            self._rows = {ip: self._store.daily(ip) for ip in self._plugs.devices}
        elif self._waiting or (
            self._loaded_at is not None and time.monotonic() - self._loaded_at < RELOAD_AFTER_S and not self._error
        ):
            return
        self._error = ""
        if self._plugs.can_send():
            self._loaded_at = time.monotonic()
            controller = self._plugs.controller
            for ip in self._plugs.devices:
                self._ask(controller.energy(ip), self._summaries, ip)
                self._ask(controller.usage(ip), self._usages, ip, quiet=True)
                self._ask(controller.hourly_today(ip), self._hours, ip)
                # The current quarter shows first; older ones are fetched once, afterwards.
                self._request(controller.daily_history(ip), lambda rows, error, ip=ip: self._on_days(ip, rows, error))
        self.changed.emit()

    def _request(self, coro, handler: Callable) -> None:
        revision = self._revision
        self._waiting += 1

        def done(result, error):
            if revision != self._revision:
                return
            self._waiting -= 1
            handler(result, error)
            self.changed.emit()

        self._runner.submit(coro, done)

    def _ask(self, coro, target: dict, ip: str, *, quiet: bool = False) -> None:
        def answered(result, error):
            if error:
                self._failed(error, quiet=quiet)
            else:
                target[ip] = result

        self._request(coro, answered)

    def _failed(self, error: BaseException, *, quiet: bool = False) -> None:
        if isinstance(error, AuthError):
            self._plugs.report(error)
        elif not quiet:
            self._error = energy_error(error)

    def _on_days(self, ip: str, rows: list[tuple[date, int]] | None, error: BaseException | None) -> None:
        if error:  # the stored days stay visible
            self._failed(error)
            return
        self._store.save_daily(ip, rows or [])
        self._rows[ip] = self._store.daily(ip)
        if not self._store.backfilled(ip) and ip not in self._loading_older and self._plugs.can_send():
            self._loading_older.add(ip)
            self._request(
                self._plugs.controller.full_history(ip), lambda older, failed: self._on_older(ip, older, failed),
            )

    def _on_older(self, ip: str, rows: list[tuple[date, int]] | None, error: BaseException | None) -> None:
        self._loading_older.discard(ip)
        self._older_failed = bool(error)
        if error:
            self._failed(error, quiet=True)
            return
        self._store.save_daily(ip, rows or [])
        self._store.set_backfilled(ip)
        self._rows[ip] = self._store.daily(ip)

    # What a window shows

    def view(self, range_: str, ips: list[str] | None) -> dict:
        names = self._chosen(ips)
        kind = RANGES[range_]
        per_plug = {ip: dict(self._plug_rows(range_, ip)) for ip in names}
        keys = sorted({key for rows in per_plug.values() for key in rows})
        forecasts = {ip: dict(self._forecast(range_, ip)) for ip in names}
        future = sorted({key for rows in forecasts.values() for key in rows})
        lines = []
        for ip, rows in per_plug.items():
            first = min(rows, default=None)  # nothing before the plug's first day; a missing day after it is 0
            known = [rows.get(key, 0) if first is not None and key >= first else None for key in keys]
            lines.append({
                "id": ip, "name": names[ip], "color": self._plugs.color(ip),
                "wh": [*known, *(forecasts[ip].get(key) for key in future)],
            })
        summaries = [self._summaries[ip] for ip in names if ip in self._summaries]
        return {
            "today": self._total([(s.today_wh, s.today_minutes) for s in summaries]),
            "month": self._total([(s.month_wh, s.month_minutes) for s in summaries]),
            "reporting": len(summaries),
            "plugs": len(names),
            "usage": self._usage_text(names),
            "stored": self._stored_text(names),
            "kind": kind,
            "keys": [_label(key, kind) for key in [*keys, *future]],
            "known": len(keys),
            "lines": lines,
            "note": self._forecast_note(kind) if future else "",
            "error": self._error,
            "loading": self.loading,
        }

    def csv(self, range_: str, ips: list[str] | None) -> str:
        totals: dict[Key, int] = {}
        for ip in self._chosen(ips):
            for key, wh in self._plug_rows(range_, ip):
                totals[key] = totals.get(key, 0) + wh
        return history_csv(sorted(totals.items()), RANGES[range_], self._store.price_per_kwh())

    def set_price(self, price: float) -> None:
        self._store.set_price_per_kwh(price)
        self.changed.emit()

    def _chosen(self, ips: list[str] | None) -> dict[str, str]:
        names = self._plugs.names()
        return names if ips is None else {ip: name for ip, name in names.items() if ip in ips}

    def _total(self, parts: list[tuple[int, int]]) -> dict:
        if not parts:
            return {"wh": None, "minutes": None, "cost": None}
        wh = sum(part[0] for part in parts)
        price = self._store.price_per_kwh()
        return {"wh": wh, "minutes": sum(part[1] for part in parts), "cost": wh / 1000 * price if price else None}

    def _usage_text(self, names: dict[str, str]) -> str:
        usages = [self._usages[ip] for ip in names if ip in self._usages]
        if not usages:
            return ""
        return (
            f"Last 7 days: {sum(u.wh_7d for u in usages) / 1000:.2f} kWh, "
            f"on {_minutes(sum(u.minutes_7d for u in usages))}. "
            f"Last 30 days: {sum(u.wh_30d for u in usages) / 1000:.2f} kWh, "
            f"on {_minutes(sum(u.minutes_30d for u in usages))}."
        )

    def _stored_text(self, names: dict[str, str]) -> str:
        if self._loading_older & names.keys():
            return "Loading older history…"
        if self._older_failed:
            return "Older history unavailable for a plug"
        firsts = [self._rows[ip][0][0] for ip in names if self._rows.get(ip)]
        if not firsts:
            return "" if self._waiting else "No daily history stored"
        first = min(firsts)
        return f"{(date.today() - first).days + 1} days stored since {first:%d %b %Y}"

    def _plug_rows(self, range_: str, ip: str) -> list[tuple[Key, int]]:
        if range_ == "hours":
            return list(enumerate(self._hours.get(ip, [])))
        rows, today = self._rows.get(ip, []), date.today()
        if range_ == "quarter":
            return [row for row in rows if row[0] >= quarter_start(today)]
        if range_ == "year":
            start = (today.replace(day=1) - timedelta(days=335)).replace(day=1)
            rows = [row for row in rows if row[0] >= start]
        return monthly_totals(rows)

    def _forecast(self, range_: str, ip: str) -> list[tuple[date, int]]:
        """From everything stored, not only the chosen range."""
        if range_ == "hours":
            return []
        rows = self._rows.get(ip, [])
        if range_ == "quarter":
            return forecast_days(dict(rows), date.today())
        return forecast_months(dict(monthly_totals(rows)), date.today())

    @staticmethod
    def _forecast_note(kind: str) -> str:
        if kind == "day":
            return FORECAST_NOTE + "each weekday's average over the last four weeks."
        return FORECAST_NOTE + "the average of the last three full months."
