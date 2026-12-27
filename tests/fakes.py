"""Stand-ins for the plugs: nothing here touches the network or the keyring."""
import asyncio
import time
from datetime import date

from core.controller import EnergySummary, UsageSummary


class FakeController:
    def __init__(self):
        self.calls = []

    def named(self, name):
        return [call for call in self.calls if call[0] == name]

    async def _answer(self, value, *call):
        self.calls.append(call)
        return value

    def snapshot(self, ip):
        return self._answer((True, 34.8), "snapshot", ip)

    def set_power(self, ip, on):
        return self._answer(None, "power", ip, on)

    def discover(self):
        return self._answer([], "discover")

    def energy(self, ip):
        return self._answer(EnergySummary(420, 12680), "energy", ip)

    def set_timer(self, ip, minutes, on):
        return self._answer(None, "timer", ip, minutes, on)

    def clear_timer(self, ip):
        return self._answer(None, "clear_timer", ip)

    def usage(self, ip):
        return self._answer(UsageSummary(700, 3000, 300, 1200), "usage", ip)

    def power_history(self, ip, hours):
        now = time.time()
        return self._answer([(now - 1200, 30.0), (now - 900, 40.0)], "history", ip, hours)

    def hourly_today(self, ip):
        return self._answer([5, 0, 7], "hourly", ip)

    def daily_history(self, ip):
        return self._answer([(date.today(), 420)], "daily", ip)

    def full_history(self, ip):
        return self._answer([(date(2026, 1, 5), 100)], "full", ip)


class FakeRunner:
    """Holds requests until the test answers them. `errors` maps a request name to its error."""

    def __init__(self):
        self.pending = []
        self.errors = {}

    def submit(self, coro, callback):
        self.pending.append((coro, callback))

    def names(self):
        return [coro.cr_frame.f_locals["call"][0] for coro, _ in self.pending]

    def finish(self, only=None):
        pending, self.pending = self.pending, []
        for coro, callback in pending:
            name = coro.cr_frame.f_locals["call"][0]
            if only and name != only:
                self.pending.append((coro, callback))
            elif name in self.errors:
                coro.close()
                callback(None, self.errors[name])
            else:
                callback(asyncio.run(coro), None)

    def drain(self):
        for _ in range(20):
            if not self.pending:
                return
            self.finish()
        raise AssertionError("requests never end")

    def close(self):
        for coro, _ in self.pending:
            coro.close()
        self.pending.clear()
