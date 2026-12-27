"""Watt lines of the power charts: readings, estimates for the gaps and a short forecast."""
from collections.abc import Sequence
from dataclasses import dataclass, field

from core.controller import merge_power
from core.profile import Profile, fill_gaps, forecast_power, total_series

Points = list[tuple[float, float]]  # (epoch seconds, watts)

READING_SECONDS = 5
LIVE_SPAN = 600
LONG_INTERVAL = 300  # the plug stores averages of five minutes
HISTORY_HOURS = 24  # how far back a chart can be moved
GAP_INTERVALS = 2.5
OVERALL = "overall"


@dataclass(frozen=True)
class PlugPower:
    """What is known about one plug: `own` readings of this app and `stored` averages of the plug."""

    ip: str
    name: str
    color: int | None
    on: bool
    own: Points
    stored: Points
    profile: Profile


@dataclass(frozen=True)
class PowerLine:
    id: str
    name: str
    color: int | None  # None is the sum of all plugs
    points: Points
    estimates: Points = field(default_factory=list)
    forecast: Points = field(default_factory=list)


def span(hours: int) -> int:
    """Seconds in view; 0 hours is the live window."""
    return hours * 3600 or LIVE_SPAN


def interval(hours: int) -> int:
    return LONG_INTERVAL if hours else READING_SECONDS


def has_gap(points: Sequence[tuple[float, float]]) -> bool:
    return any(b[0] - a[0] > GAP_INTERVALS * READING_SECONDS for a, b in zip(points, points[1:], strict=False))


def _history(plug: PlugPower, hours: int) -> tuple[Points, Points]:
    """(readings, estimates) of one plug."""
    if hours:
        points = merge_power(plug.stored, plug.own)
        return points, fill_gaps(points, [], plug.profile, 1.5 * LONG_INTERVAL)
    estimates = list(plug.stored)
    if plug.own:
        estimates += fill_gaps(plug.own, plug.stored, plug.profile, GAP_INTERVALS * READING_SECONDS)
    return plug.own, estimates


def power_lines(plugs: Sequence[PlugPower], hours: int, now: float) -> list[PowerLine]:
    """The sum of every plug first, then one line per plug."""
    if not plugs:
        return []
    horizon = span(hours) / 4  # the forecast fills a quarter of the view
    lines, holds = [], []  # a plug that is off, or has no usual day yet, holds its last reading in the sum
    for plug in plugs:
        points, estimates = _history(plug, hours)
        on = plug.on and bool(points)
        forecast = forecast_power(points[-1], plug.profile, now, horizon) if on else []
        holds.append(points[-1][1] if on else 0.0)
        lines.append(PowerLine(plug.ip, plug.name, plug.color, points, estimates, forecast))
    grid = next((line.forecast for line in lines if line.forecast), [])
    ahead = [
        (ts, sum(line.forecast[i][1] if line.forecast else hold for line, hold in zip(lines, holds, strict=True)))
        for i, (ts, _) in enumerate(grid)
    ]
    total = total_series([line.points for line in lines], interval(hours))
    return [PowerLine(OVERALL, "Overall", None, total, [], ahead), *lines]
