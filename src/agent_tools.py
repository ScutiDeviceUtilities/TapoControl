"""What an AI agent may ask of TapoControl. The login and the switches for agents are left out on purpose."""
from collections.abc import Callable
from datetime import datetime

from agents.tools import Category, Tool, Waiting
from app_api import Range
from core.energy_service import EnergyService
from core.plug_service import PlugService
from web.bridge import ApiError


def _time(at: float, precision: str = "seconds") -> str:
    return datetime.fromtimestamp(at).isoformat("T", precision)


INSTRUCTIONS = (
    "TapoControl switches and measures Tapo P110 smart plugs in the user's home. A plug can power a fridge, a "
    "computer or medical equipment: never switch one off unless the user asked for that plug. "
    "Name a plug by its name or IP from list_plugs."
)


def build_tools(plugs: PlugService, energy: EnergyService, methods: dict[str, Callable]) -> list[Category]:
    """`methods` are the checked methods of app_api."""

    def find(plug: str) -> str:
        wanted = plug.strip().casefold()
        found = [ip for ip, name in plugs.names().items() if wanted in (ip, name.casefold())]
        if len(found) != 1:
            why = "Several plugs have this name; use the IP." if found else "There is no such plug."
            raise ApiError("bad_request", f"{why} Known plugs: {plugs.names()}")
        return found[0]

    def view(plug: dict) -> dict:
        today, timer = plug["todayWh"], plug["timer"]
        return {
            "name": plug["name"], "ip": plug["ip"], "online": plug["online"],
            "on": plug["on"] if plug["online"] else None, "watts": plug["watts"],
            "today_kwh": None if today is None else today / 1000,
            "timer": timer and {"at": _time(timer["at"]), "turns_on": timer["on"]},
        }

    def list_plugs() -> dict:
        state = plugs.state()
        return {
            "connected": state["signedIn"], "message": state["message"], "total_watts": round(state["watts"], 1),
            "plugs": [view(plug) for plug in state["plugs"]],
        }

    def one(ip: str) -> dict:
        return view(next(plug for plug in plugs.state()["plugs"] if plug["ip"] == ip))

    def failed() -> ApiError:
        return ApiError("failed", plugs.message or "The plug did not confirm the change.")

    def switched(ips: list[str], on: bool) -> Waiting:
        def result() -> dict:
            wrong = [ip for ip in ips if plugs.live.get(ip, (not on,))[0] != on]
            if wrong:
                names = [plugs.names().get(ip, ip) for ip in wrong]
                raise ApiError("failed", f"Not confirmed: {names}. {plugs.message}")
            return {"plugs": [one(ip) for ip in ips]}

        return Waiting(lambda: not any(ip in plugs.switching for ip in ips), result)

    def set_plug_power(plug: str, on: bool) -> Waiting:
        ip = find(plug)
        methods["set_power"](ip, on)
        return switched([ip], on)

    def set_all_plugs_power(on: bool) -> Waiting:
        methods["set_all_power"](on)
        return switched(list(plugs.devices), on)

    def timed(ip: str) -> Waiting:
        def result() -> dict:
            if plugs.timer_failed.get(ip):
                raise failed()
            return {"plug": one(ip)}

        return Waiting(lambda: ip not in plugs.timing, result)

    def set_plug_timer(plug: str, minutes: int, turn_on: bool) -> Waiting:
        ip = find(plug)
        methods["set_timer"](ip, minutes, turn_on)
        return timed(ip)

    def clear_plug_timer(plug: str) -> Waiting:
        ip = find(plug)
        methods["clear_timer"](ip)
        return timed(ip)

    def get_energy(range: Range, plug: str | None = None) -> Waiting:
        ips = None if plug is None else [find(plug)]
        energy.load()

        def result() -> dict:
            data = energy.view(range, ips)
            known = data["known"]
            return {
                "today": data["today"], "month": data["month"], "each": data["kind"], "periods": data["keys"][:known],
                "plugs": [{"name": line["name"], "wh": line["wh"][:known]} for line in data["lines"]],
                "note": data["error"],
            }

        return Waiting(lambda: not energy.loading, result)

    def get_power_history(plug: str) -> Waiting:
        ip = find(plug)
        plugs.history.fetch(24)

        def result() -> dict:
            line = next(line for line in plugs.history.lines(24) if line.id == ip)
            points = [[_time(at, "minutes"), round(watts, 1)] for at, watts in line.points]
            return {"plug": line.name, "time_and_watts": points}

        return Waiting(lambda: not plugs.history.asking, result)

    def get_app_settings() -> dict:
        saved = methods["settings"]()
        return {
            "alert_above_watts": saved["alertWatts"], "alert_on_longer_than_minutes": saved["alertMinutes"],
            "alert_when_offline": saved["alertOffline"], "price_per_kwh": plugs.state()["price"],
        }

    def scan_plugs() -> Waiting:
        methods["scan"]()
        return Waiting(lambda: not plugs.scanning, list_plugs)

    def rename_plug(plug: str, name: str) -> dict:
        ip = find(plug)
        methods["rename"](ip, name)
        return {"plug": one(ip)}

    def set_energy_price(price_per_kwh: float) -> dict:
        methods["set_price"](price_per_kwh)
        return get_app_settings()

    def set_alerts(above_watts: int, on_longer_than_minutes: int, when_offline: bool) -> dict:
        methods["save_settings"](methods["settings"]()["autostart"], above_watts, on_longer_than_minutes, when_offline)
        return get_app_settings()

    return [
        Category("read", "Read", "See plugs, use and settings. Changes nothing.", [
            Tool("list_plugs", "List plugs", "All plugs: on or off, watts now, energy today and timer.",
                 list_plugs, True),
            Tool("get_energy", "Energy used", (
                "Energy used by all plugs, or one: totals of today and this month in Wh, and a list. `range`: hours is "
                "today by hour, quarter is this quarter by day, year is 12 months by month, all is every month."
            ), get_energy, True),
            Tool("get_power_history", "Power of the last day", "Watts of one plug over the last 24 hours, "
                 "for questions such as when a machine finished.", get_power_history, True),
            Tool("get_app_settings", "Settings", "Alert limits and the price per kWh.", get_app_settings, True),
        ], on=True),
        Category("power", "Switch power", "Turn plugs on and off.", [
            Tool("set_plug_power", "Switch one plug", "Turns one plug on or off, and waits until the plug confirms it. "
                 "Off cuts the power of what is connected.", set_plug_power),
            Tool("set_all_plugs_power", "Switch all plugs", "Turns every plug on or off. Off cuts the power of "
                 "everything connected; use it only when the user asked for all plugs.", set_all_plugs_power),
        ]),
        Category("timers", "Timers", "Let a plug switch itself later.", [
            Tool("set_plug_timer", "Set a timer", "Switches a plug once, 1 to 1440 minutes from now. `turn_on` false "
                 "switches it off. Replaces a timer that is running.", set_plug_timer),
            Tool("clear_plug_timer", "Clear a timer", "Stops the timer of a plug.", clear_plug_timer),
        ]),
        Category("manage", "Manage", "Change names, alerts, price and the plug list.", [
            Tool("scan_plugs", "Scan for plugs", "Looks for plugs in the network. Plugs that do not answer leave the "
                 "list.", scan_plugs),
            Tool("rename_plug", "Rename a plug", "Changes the name in this app only. An empty name brings back the one "
                 "from the Tapo app.", rename_plug),
            Tool("set_energy_price", "Set the price", "The price per kWh used for every cost; 0 hides costs.",
                 set_energy_price),
            Tool("set_alerts", "Set alerts", "Replaces all alert settings. 0 turns a limit off.", set_alerts),
        ]),
    ]
