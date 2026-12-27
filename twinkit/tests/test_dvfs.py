"""twinkit.dvfs: a power cap spent through the clock (DCI-253)."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from twinkit import dvfs
from twinkit.dvfs import ClockLaw, Work, even_split, hold_watts, water_fill

LAW = ClockLaw(static_w=100.0, dynamic_w=250.0, x_min=0.4)
WORK = Work(compute=0.45, memory=0.55)
FOUR = [WORK] * 4
EVEN = [1.0, 1.0, 1.0, 1.0]
HOT = [1.0, 1.0, 1.0, 2.0]


def test_the_law_at_its_ends():
    assert LAW.full_watts == 350.0
    assert LAW.floor_watts == pytest.approx(116.0)
    assert LAW.clock_for_watts(350.0) == 1.0
    assert LAW.clock_for_watts(9999.0) == 1.0
    assert LAW.clock_for_watts(116.0) == pytest.approx(0.4)
    assert LAW.clock_for_watts(115.0) is None


def test_clock_and_watts_are_inverses():
    for k in range(40, 101):
        x = k / 100
        assert LAW.clock_for_watts(LAW.watts(x)) == pytest.approx(x, abs=1e-12)


def test_rate_and_clock_are_inverses_and_normalised():
    assert WORK.rate(1.0) == pytest.approx(1.0)
    for k in range(40, 101):
        x = k / 100
        assert WORK.clock_for_rate(WORK.rate(x)) == pytest.approx(x, abs=1e-12)
    assert WORK.clock_for_rate(1.01) is None
    assert WORK.clock_for_rate(1 / 0.55) is None


def test_rate_is_increasing_and_concave_in_watts():
    watts = [116 + 2 * k for k in range(118)]
    r = [WORK.rate(LAW.clock_for_watts(w)) for w in watts]
    d = [b - a for a, b in zip(r, r[1:])]
    assert all(x > 0 for x in d)
    assert all(b < a for a, b in zip(d, d[1:]))


def test_equal_split_beats_every_perturbation_for_identical_loads():
    for cap in (600, 700, 800, 1000, 1200, 1300):
        base = even_split(LAW, FOUR, EVEN, cap)
        each = cap / 4
        for i in range(4):
            for j in range(4):
                if i == j:
                    continue
                for delta in (1.0, 5.0, 20.0):
                    shares = [each] * 4
                    shares[i] += delta
                    shares[j] -= delta
                    if min(shares) < LAW.floor_watts or max(shares) > LAW.full_watts:
                        continue
                    rates = [WORK.rate(LAW.clock_for_watts(w)) for w in shares]
                    assert sum(rates) < sum(base.rates)
                    assert min(rates) < min(base.rates)


def test_water_fill_on_equal_loads_is_the_equal_split():
    for cap in range(470, 1500, 10):
        a = even_split(LAW, FOUR, EVEN, cap)
        b = water_fill(LAW, FOUR, EVEN, cap)
        assert b.service == pytest.approx(a.service, abs=1e-9)
        assert b.clocks == pytest.approx(a.clocks, abs=1e-6)


def test_water_fill_never_overspends_and_never_loses_to_even():
    for loads in (EVEN, HOT, [1.0, 2.0, 3.0, 4.0], [0.5, 1.0, 1.0, 1.0]):
        last = 0.0
        for cap in range(464, 1500, 4):
            a = even_split(LAW, FOUR, loads, cap)
            b = water_fill(LAW, FOUR, loads, cap)
            assert b.watts_used <= cap + 1e-6
            assert a.watts_used <= cap + 1e-6
            assert b.service >= a.service - 1e-9
            assert b.service >= last - 1e-9
            last = b.service


def test_even_service_never_falls_as_the_cap_rises():
    for loads in (EVEN, HOT):
        s = [even_split(LAW, FOUR, loads, cap).service for cap in range(464, 1500, 4)]
        assert all(b >= a - 1e-12 for a, b in zip(s, s[1:]))


def test_water_fill_is_optimal_against_a_coarse_search():
    """No split on a 10 W lattice beats the bisection."""
    for cap in (600, 700, 900):
        best = water_fill(LAW, FOUR, HOT, cap).service
        steps = range(116, 351, 6)
        for w4 in steps:
            rest = (cap - w4) / 3
            if rest < LAW.floor_watts:
                continue
            x4 = LAW.clock_for_watts(w4)
            xr = LAW.clock_for_watts(rest)
            s = min(WORK.rate(xr), WORK.rate(x4) / 2)
            assert s <= best + 1e-9


def test_hot_shard_holds_full_service_down_to_698_watts():
    assert hold_watts(LAW, FOUR, HOT) == pytest.approx(698.0)
    assert water_fill(LAW, FOUR, HOT, 698.0).service == pytest.approx(0.5)
    assert water_fill(LAW, FOUR, HOT, 697.0).service < 0.5
    plan = water_fill(LAW, FOUR, HOT, 1000.0)
    assert plan.watts == pytest.approx((116.0, 116.0, 116.0, 350.0))


def test_below_the_floor_there_is_no_split():
    assert even_split(LAW, FOUR, EVEN, 463.0) is None
    assert water_fill(LAW, FOUR, HOT, 463.0) is None
    assert water_fill(LAW, FOUR, HOT, 464.0) is not None


def test_bad_parameters_are_refused():
    with pytest.raises(ValueError):
        ClockLaw(100.0, 0.0, 0.4)
    with pytest.raises(ValueError):
        ClockLaw(100.0, 250.0, 0.0)
    with pytest.raises(ValueError):
        Work(0.0, 0.5)


def test_the_module_is_pure():
    tree = ast.parse(Path(dvfs.__file__).read_text())
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add((node.module or "").split(".")[0])
    assert imported <= {"__future__", "dataclasses", "typing"}
