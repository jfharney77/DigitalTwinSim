"""DCI-173: the turbo model against its closed forms."""

from __future__ import annotations

import math

import pytest
from hypothesis import given
from hypothesis import strategies as st

from twinkit import turbo
from twinkit.proptest import property_settings
from twinkit.testing import assert_engine_is_pure
from twinkit.turbo import (
    BoxThermal,
    Rail,
    TurboParams,
    average_after_gap,
    cooler_resistance,
    cooler_watts,
    simulate_turbo,
    sustained_watts,
    thermal_seconds,
    turbo_seconds,
)

DT = 0.05
INTEL = TurboParams(pl1_w=125, pl2_w=250)
UNLIMITED = TurboParams(pl1_w=250, pl2_w=250)
RAIL = Rail(amps=18)


def box(rating: float, c_h: float, inlet: float = 35.0) -> BoxThermal:
    return BoxThermal(r_ha_k_per_w=cooler_resistance(rating), c_h_j_per_k=c_h, inlet_c=inlet)


def changes(samples):
    return [(s.seconds, s.binding) for i, s in enumerate(samples)
            if i == 0 or samples[i - 1].binding != s.binding]


def test_the_module_is_pure():
    assert_engine_is_pure(turbo)


def test_turbo_length_closed_form():
    assert turbo_seconds(INTEL, 250) == pytest.approx(36.53, abs=0.005)
    assert RAIL.cap_w == pytest.approx(194.4)
    assert turbo_seconds(INTEL, RAIL.cap_w) == pytest.approx(54.72, abs=0.005)
    assert math.isinf(turbo_seconds(INTEL, 125))
    assert turbo_seconds(INTEL, 250, 125) == 0.0


@pytest.mark.parametrize("rail,expected", [(None, 36.53), (RAIL, 54.72)])
def test_the_simulation_ends_turbo_where_the_closed_form_says(rail, expected):
    got = changes(simulate_turbo(INTEL, box(125, 550), None, DT, rail=rail, duration_s=100))
    assert got[1][1] == "budget"
    assert got[1][0] == pytest.approx(expected, abs=DT)


@pytest.mark.parametrize("gap,average,burst", [(30, 77.3, 18.1), (60, 49.4, 26.5)])
def test_a_pause_rearms_only_part_of_the_turbo(gap, average, burst):
    start = average_after_gap(INTEL, gap)
    assert start == pytest.approx(average, abs=0.05)
    assert turbo_seconds(INTEL, 250, start) == pytest.approx(burst, abs=0.05)
    # The same from the simulation: run a burst out, pause, run again.
    pieces = [(100.0, None), (100.0 + gap, 10.0), (200.0 + gap, None)]
    samples = simulate_turbo(INTEL, box(250, 1200), pieces, DT, duration_s=160 + gap)
    again = [s for s in samples if s.seconds >= 100 + gap]
    end = next(s.seconds for s in again if s.binding == "budget")
    assert end - (100 + gap) == pytest.approx(burst, abs=0.1)


def test_time_to_the_junction_limit():
    cooler = box(65, 360)
    idle = turbo.idle_heatsink_c(INTEL, cooler)
    assert thermal_seconds(cooler, 250, idle) == pytest.approx(36.9, abs=0.1)
    after_burst = turbo.heatsink_after(cooler, 250, idle, turbo_seconds(INTEL, 250))
    handover = turbo_seconds(INTEL, 250) + thermal_seconds(cooler, 125, after_burst)
    assert handover == pytest.approx(122.2, abs=0.2)
    got = changes(simulate_turbo(INTEL, cooler, None, DT, duration_s=200))
    assert [b for _, b in got] == ["turbo", "budget", "thermal"]
    assert got[2][0] == pytest.approx(handover, abs=0.2)
    assert math.isinf(thermal_seconds(box(250, 1200), 250, idle))


def test_the_65w_cooler_is_still_at_125_watts_when_the_heatsink_takes_over():
    samples = simulate_turbo(INTEL, box(65, 360), None, DT, duration_s=600)
    at = {round(s.seconds): s.power_w for s in samples if abs(s.seconds - round(s.seconds)) < 1e-6}
    assert at[122] == 125
    assert at[150] == pytest.approx(98, abs=1)
    assert samples[-1].power_w == pytest.approx(65, abs=0.5)
    assert samples[-1].junction_c == pytest.approx(105, abs=0.01)


def test_a_tower_with_pl1_equal_to_pl2_never_leaves_turbo():
    samples = simulate_turbo(UNLIMITED, box(250, 1200), None, DT, duration_s=600)
    assert {s.binding for s in samples} == {"turbo"}
    assert samples[-1].junction_c == pytest.approx(104.3, abs=0.2)


def test_demand_below_every_limit_binds_nothing():
    samples = simulate_turbo(INTEL, box(125, 550), 40.0, DT, duration_s=20)
    assert {s.binding for s in samples} == {"demand"}
    assert all(s.power_w == 40 for s in samples)


def test_leakage_is_a_sensitivity():
    got = turbo.leakage_sensitivity(box(65, 360))
    assert got["loopGain"] == pytest.approx(1.24, abs=0.01)
    assert got["switchingWatts"] == pytest.approx(19, abs=0.5)


def test_clock_by_the_cube_law():
    assert turbo.clock_ratio(125, 250) == pytest.approx(0.794, abs=0.001)
    assert turbo.clock_ratio(65, 250) == pytest.approx(0.638, abs=0.001)


ratings = st.floats(40, 280)
inlets = st.floats(5, 45)


@property_settings(60)
@given(rating=ratings, c_h=st.floats(100, 1500), inlet=inlets,
       pl1=st.floats(30, 150), extra=st.floats(0, 150), amps=st.one_of(st.none(), st.floats(6, 40)))
def test_the_package_never_exceeds_any_limiter(rating, c_h, inlet, pl1, extra, amps):
    params = TurboParams(pl1_w=pl1, pl2_w=pl1 + extra)
    cooler = box(rating, c_h, inlet)
    rail = None if amps is None else Rail(amps=amps)
    for s in simulate_turbo(params, cooler, None, 0.1, rail=rail, duration_s=90):
        assert s.power_w <= params.pl2_w + 1e-9
        if rail is not None:
            assert s.power_w <= rail.cap_w + 1e-9
        assert s.junction_c <= cooler.tj_max_c + 1e-6


@property_settings(100)
@given(small=ratings, more=st.floats(0, 100), inlet=inlets, warmer=st.floats(0, 20))
def test_sustained_power_rises_with_the_cooler_and_falls_with_the_air(small, more, inlet, warmer):
    base = sustained_watts(INTEL, box(small, 400, inlet))
    assert sustained_watts(INTEL, box(small + more, 400, inlet)) >= base - 1e-9
    assert sustained_watts(INTEL, box(small, 400, inlet + warmer)) <= base + 1e-9
    assert cooler_watts(box(small, 400)) == pytest.approx(small)


def test_the_units_of_the_closed_forms():
    from twinkit.units import parse

    assert (parse("K/W") * parse("J/K")) == parse("s")
