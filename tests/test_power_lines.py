import pytest

from core.power_lines import PlugPower, has_gap, power_lines

NOW = 1_800_000_000.0


def plug(ip, own, on=True, stored=()):
    return PlugPower(ip, ip, 0, on, own, list(stored), {})


def test_overall_is_the_sum():
    own = [(NOW - 10, 10.0), (NOW - 5, 20.0), (NOW, 30.0)]
    lines = power_lines([plug("a", own), plug("b", own)], 0, NOW)
    assert [line.id for line in lines] == ["overall", "a", "b"]
    assert lines[0].points[-1][1] == pytest.approx(60)


def test_no_plugs_and_no_readings():
    assert power_lines([], 0, NOW) == []
    assert power_lines([plug("a", [])], 24, NOW)[1].points == []


def test_plug_averages_estimate_a_gap():
    own = [(NOW - 300, 10.0), (NOW, 30.0)]
    line = power_lines([plug("a", own, stored=[(NOW - 150, 22.0)])], 0, NOW)[1]
    assert (NOW - 150, 22.0) in line.estimates and line.points == own


def test_has_gap():
    assert not has_gap([(0, 1), (5, 1), (17, 1)])
    assert has_gap([(0, 1), (13, 1)])
