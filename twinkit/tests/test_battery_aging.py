"""twinkit.battery_aging (DCI-063): the virtual-time integrator is exact under
constant conditions, fade only grows, and the three lessons hold as
inequalities. The numbers below the lessons are pinned too, but they are
pinned to constants that were not checked against the paper; the
inequalities are what must survive a re-fit."""

from __future__ import annotations

import ast
import math

import pytest

from twinkit import battery_aging as B

YEAR = 365


def docked(temp_c: float = 30.0) -> list[B.Use]:
    return [B.Use("hold", 24, temp_c), B.Use("cycle", 0, temp_c, 50 / 365, 0.3)]


def mobile(temp_c: float = 30.0, cycles: float = 1.0) -> list[B.Use]:
    return [B.Use("hold", 16, temp_c), B.Use("cycle", 8, temp_c, cycles, 0.8)]


def loss(uses, mode, years, hold=80.0):
    r = B.age(B.segments(uses, mode, hold), int(YEAR * years))
    return 1 - r.health


def test_module_imports_only_math():
    tree = ast.parse(open(B.__file__, encoding="utf-8").read())
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            mods.add(node.module.split(".")[0])
    assert mods <= {"math", "typing", "__future__"}


@pytest.mark.parametrize("soc, temp, days", [(80, 30, 365), (100, 25, 1000), (50, 45, 30), (90, 35, 2000)])
def test_stepped_calendar_equals_the_closed_form(soc, temp, days):
    stepped = B.age([B.Segment(6, soc, temp)] * 4, days).calendar_loss
    closed = B.calendar_closed_form(B.ocv(soc), temp, days)
    assert stepped == pytest.approx(closed, rel=1e-9)


@pytest.mark.parametrize("mean, dod, cycles, days", [(60, 0.8, 1, 365), (85, 0.3, 0.2, 1500), (35, 0.3, 3, 100)])
def test_stepped_cycle_equals_the_closed_form(mean, dod, cycles, days):
    day = [B.Segment(0, mean, 30, cycles / 2, dod, mean)] * 2
    stepped = B.age(day, days).cycle_loss
    ah = cycles * dod * B.DEFAULT_MODEL.cell_ah * days
    assert stepped == pytest.approx(B.cycle_closed_form(B.ocv(mean), dod, ah), rel=1e-9)


def test_the_spec_closed_form_check():
    """DCI-063 section 4: 5.439 % after one year at 4.00 V and 30 C, both ways."""
    assert round(100 * B.calendar_closed_form(4.00, 30, 365), 3) == 5.439
    assert round(100 * B.age([B.Segment(24, 80, 30)], 365).calendar_loss, 3) == 5.439


def test_stress_consequences():
    # 58.0 kJ/mol; about double per 10 C near room temperature.
    assert 6976 * 8.314 / 1000 == pytest.approx(58.0, abs=0.05)
    assert B.alpha(4.0, 40) / B.alpha(4.0, 30) == pytest.approx(2.09, abs=0.01)
    # Linear in V, zero at a0/a1 = 3.149 V.
    assert B.alpha(23.75 / 7.543, 30) == 0.0
    # 4.20 V -> 4.00 V: 0.81 (DCI-063 printed 0.83; the arithmetic gives 0.810).
    assert B.alpha(4.0, 30) / B.alpha(4.2, 30) == pytest.approx(0.810, abs=0.001)
    # Cycle stress is least at V0.
    v0 = B.DEFAULT_MODEL.v0
    assert B.beta(v0, 0.5) < min(B.beta(v0 - 0.1, 0.5), B.beta(v0 + 0.1, 0.5))


def test_the_three_lessons():
    a, b, c = (loss(docked(), "standard", 3), loss(docked(), "primarily-ac", 3, 80), loss(docked(), "primarily-ac", 3, 50))
    d = loss(docked(40), "standard", 3)
    e, f = loss(mobile(), "standard", 3), loss(mobile(), "adaptive", 3)
    for years in (1, 3, 5):  # 1. holding lower extends a docked pack's life, at every age
        assert loss(docked(), "primarily-ac", years, 50) < loss(docked(), "primarily-ac", years, 80) < loss(docked(), "standard", years)
    # 2. ten degrees costs more than Primarily AC Use saves
    assert d - a > a - b
    # 3. for a mobile user the mode saves a smaller share of the loss
    assert (e - f) / e < (a - b) / a
    assert c < b < a < d


def test_worked_table_with_the_unchecked_constants():
    """DCI-063 section 6, as this build computes it (health %, 1/3/5 years).
    Profile E differs from the spec by 0.2 to 0.8 points: the spec did not
    say how it split the mobile day."""
    want = {
        ("A", "standard", 80): (91.6, 81.8, 73.8),
        ("B", "primarily-ac", 80): (93.3, 85.4, 78.9),
        ("C", "primarily-ac", 50): (94.9, 88.9, 84.0),
        ("D", "standard", 80): (84.3, 65.2, 49.4),
        ("E", "standard", 80): (83.5, 68.2, 56.6),
        ("F", "adaptive", 80): (85.2, 72.1, 62.2),
    }
    for (key, mode, hold), row in want.items():
        uses = docked(40) if key == "D" else mobile() if key in "EF" else docked()
        got = tuple(round(100 * B.age(B.segments(uses, mode, hold), YEAR * y).health, 1) for y in (1, 3, 5))
        assert got == row, key


@pytest.mark.parametrize("mode, hold", [("standard", 80), ("primarily-ac", 50), ("primarily-ac", 80), ("adaptive", 80), ("express", 80)])
@pytest.mark.parametrize("profile", ["docked", "mobile"])
def test_health_is_monotone(mode, hold, profile):
    def run(days=3 * YEAR, temp=30.0, cycles=1.0, hold_pct=hold):
        uses = docked(temp) if profile == "docked" else mobile(temp, cycles)
        if profile == "docked" and cycles != 1.0:
            uses = [uses[0], uses[1]._replace(cycles=uses[1].cycles * cycles)]
        try:
            return B.age(B.segments(uses, mode, hold_pct), days)
        except ValueError:
            return None

    base = run()
    if base is None:  # a mobile day deeper than the held charge is refused
        assert profile == "mobile" and mode == "primarily-ac"
        return
    # In days: the monthly series never rises.
    assert all(x >= y for x, y in zip(base.monthly, base.monthly[1:]))
    for t0, t1 in [(10, 20), (20, 30), (30, 40), (40, 45)]:
        assert run(temp=t1).health <= run(temp=t0).health
    for c0, c1 in [(0.5, 1.0), (1.0, 2.0)]:
        assert run(cycles=c1).health <= run(cycles=c0).health
    if mode == "primarily-ac" and profile == "docked":
        healths = [run(hold_pct=h).health for h in range(50, 81, 5)]
        assert healths == sorted(healths, reverse=True)


def test_express_is_standard_here_and_the_ranges_are_dells():
    assert loss(docked(), "express", 3) == loss(docked(), "standard", 3)
    with pytest.raises(ValueError):
        B.segments(docked(), "primarily-ac", 90)
    with pytest.raises(ValueError):
        B.segments(mobile(), "primarily-ac", 60)  # an 80 % day from 60 %
    with pytest.raises(ValueError):
        B.segments(docked(), "custom")
    assert B.segments(docked(), "custom", custom_stop_pct=70)[0].soc_pct == 70


def test_segment_order_moves_the_answer_only_slightly():
    """The virtual-time result depends on segment order within a day; the
    listed order is canonical. Over three years the two orders of the mobile
    day differ by less than 0.05 points of health."""
    seg = B.segments(mobile(), "standard")
    one = B.age(seg, 3 * YEAR).health
    two = B.age(list(reversed(seg)), 3 * YEAR).health
    assert abs(one - two) < 5e-4


def test_years_to_80_is_where_health_crosses():
    r = B.age(B.segments(docked(), "standard"), YEAR)
    assert r.years_to_80 == pytest.approx(3.43, abs=0.01)
    before = B.age(B.segments(docked(), "standard"), int(r.years_to_80 * YEAR) - 1).health
    after = B.age(B.segments(docked(), "standard"), int(r.years_to_80 * YEAR) + 1).health
    assert before > 0.80 >= after
    assert B.age([B.Segment(24, 20, 0)], YEAR).years_to_80 is None
