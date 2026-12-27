"""What the pages may ask of the app: the bridge methods of TapoControl."""
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Literal

from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QFileDialog, QWidget

from core.energy_service import EnergyService
from core.plug_service import PlugService, alert_settings
from core.store import Store
from web.bridge import ApiError

Range = Literal["hours", "quarter", "year", "all"]
RANGE_NAMES = {"hours": "Today by hour", "quarter": "This quarter", "year": "Last 12 months", "all": "All time"}
MAX_MINUTES = 1440
MAX_NAME = 64
MAX_LIMIT = 100_000

log = logging.getLogger(__name__)


def _require(ok: bool, message: str) -> None:
    if not ok:
        raise ApiError("bad_request", message)


def build_methods(
    plugs: PlugService, energy: EnergyService, store: Store, autostart, window: Callable[[], QWidget | None],
) -> dict[str, Callable]:
    """`autostart` is core.autostart or a stand-in; `window` gives the parent for the file dialog."""

    def known(*ips: str) -> None:
        _require(all(ip in plugs.devices for ip in ips), "This plug is not in the list any more.")

    def signed_in() -> None:
        if not plugs.can_send():
            raise ApiError("auth", plugs.message or "Connect your plugs first.")

    def sign_in(email: str, password: str) -> None:
        _require(bool(email.strip() and password), "Enter your Tapo email and password.")
        plugs.sign_in(email.strip(), password)
        if not plugs.signing_in:  # the login was not saved
            raise ApiError("failed", plugs.message)

    def scan() -> None:
        signed_in()
        plugs.scan()

    def set_power(ip: str, on: bool) -> None:
        known(ip)
        signed_in()
        plugs.set_power(ip, on)

    def set_all_power(on: bool) -> None:
        signed_in()
        plugs.set_all_power(on)

    def set_timer(ip: str, minutes: int, on: bool) -> None:
        known(ip)
        _require(1 <= minutes <= MAX_MINUTES, "Choose a time from 1 minute to 24 hours.")
        signed_in()
        plugs.set_timer(ip, minutes, on)

    def clear_timer(ip: str) -> None:
        known(ip)
        signed_in()
        plugs.clear_timer(ip)

    def rename(ip: str, name: str) -> None:
        known(ip)
        _require(len(name.strip()) <= MAX_NAME, f"Use at most {MAX_NAME} characters.")
        plugs.rename(ip, name)

    def power(hours: Literal[0, 1, 24]) -> dict:
        return plugs.power(hours)

    def energy_view(range: Range, ips: list[str] | None = None) -> dict:
        known(*ips or ())
        return energy.view(range, ips)

    def set_price(price: float) -> None:
        _require(0 <= price <= 1000, "Enter a price from 0 to 1000.")
        energy.set_price(price)

    def copy_csv(range: Range, ips: list[str] | None = None) -> dict:
        known(*ips or ())
        QGuiApplication.clipboard().setText(energy.csv(range, ips))
        return {"saved": True}

    def export_csv(range: Range, ips: list[str] | None = None) -> dict:
        known(*ips or ())
        text = energy.csv(range, ips)  # what the page shows now, not after the dialog
        path, _ = QFileDialog.getSaveFileName(
            window(), "Export energy history", f"Energy - {RANGE_NAMES[range]}.csv", "CSV files (*.csv)",
        )
        if not path:
            return {"saved": False}
        try:
            Path(path).write_text(text, encoding="utf-8", newline="")
        except OSError as error:
            log.error("CSV export failed: %s", error)
            raise ApiError("failed", "Could not save the file. Try another location.") from None
        return {"saved": True}

    def settings() -> dict:
        alerts = alert_settings(store)
        return {
            "autostart": autostart.is_enabled(),
            "alertWatts": alerts.max_watts,
            "alertMinutes": alerts.max_on_minutes,
            "alertOffline": alerts.offline,
        }

    start_with_windows = autostart

    def save_settings(autostart: bool, alertWatts: int, alertMinutes: int, alertOffline: bool) -> None:  # noqa: N803
        _require(0 <= alertWatts <= MAX_LIMIT and 0 <= alertMinutes <= MAX_LIMIT, "Enter a limit from 0 to 100,000.")
        if autostart != start_with_windows.is_enabled():
            try:
                start_with_windows.set_enabled(autostart)
            except OSError as error:
                log.error("Start with Windows failed: %s", error)
                raise ApiError("failed", "Windows would not save this setting.") from None
        store.set_setting("alert_watts", str(alertWatts))
        store.set_setting("alert_minutes", str(alertMinutes))
        store.set_setting("alert_offline", "1" if alertOffline else "0")

    return {
        "state": plugs.state,
        "sign_in": sign_in,
        "scan": scan,
        "set_power": set_power,
        "set_all_power": set_all_power,
        "set_timer": set_timer,
        "clear_timer": clear_timer,
        "rename": rename,
        "power": power,
        "load_energy": energy.load,
        "energy": energy_view,
        "set_price": set_price,
        "copy_csv": copy_csv,
        "export_csv": export_csv,
        "settings": settings,
        "save_settings": save_settings,
    }
