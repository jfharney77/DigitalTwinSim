"""Trace invariants, and the hall pinned to Dell's numbers."""

from __future__ import annotations

import itertools

import pytest

from app import engine
from app.anatomy import ANATOMY
from app.engine import HALL, ceiling_of, evaluate, simulate, system_watts
from app.rules import CPUS, GPUS, PSU_WATTS, STH_MEASURED_W, Build
from twinkit.testing import TraceProfile, assert_deterministic, assert_engine_is_pure, assert_trace_invariants

PHASES = [p for p, *_ in HALL]
PROFILE = TraceProfile(phases=PHASES, anatomy=ANATOMY)


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)


def test_deterministic():
    assert_deterministic(simulate)


def test_engine_is_pure():
    assert_engine_is_pure(engine)


def test_sea_level_ceilings_are_table_33():
    assert ceiling_of("40")[:3] == (35, 35, "ASHRAE A2")
    assert ceiling_of("80")[:3] == (28, 28, "NVIDIA A100 80 GB, 500 W")


def test_twice_the_memory_seven_degrees_less_room():
    s = simulate()[1]
    assert (s.forty.gpu_memory_gb, s.eighty.gpu_memory_gb) == (160, 320)
    assert s.forty.ceiling_c - s.eighty.ceiling_c == 7
    assert (s.forty.warning_c, s.eighty.warning_c) == (38, 28)


EXPECTED = {
    "two-orders": ("in-support", "in-support"),
    "two-ceilings": ("in-support", "in-support"),
    "cool-hall": ("in-support", "in-support"),
    "at-twenty-eight": ("in-support", "warning"),
    "past-twenty-eight": ("in-support", "out-of-support"),
    "a2-edge": ("in-support", "out-of-support"),
    "high-hall": ("in-support", "out-of-support"),
}


@pytest.mark.parametrize("phase", PHASES)
def test_each_moment_of_the_hall(phase):
    s = next(x for x in simulate() if x.phase == phase)
    assert (s.forty.status, s.eighty.status) == EXPECTED[phase]


def test_the_high_hall_derates_both_and_labels_the_assumption():
    s = simulate()[-1]
    assert (s.altitude_m, s.forty.ceiling_c, s.eighty.ceiling_c) == (1800, 32, 25)
    assert not s.forty.slope_assumed and s.eighty.slope_assumed


def test_the_eighty_never_has_the_warmer_ceiling():
    """Exhaustive over the altitudes the twin accepts, every 50 m."""
    for alt in range(0, 3049, 50):
        assert ceiling_of("80", alt)[0] == ceiling_of("40", alt)[0] - 7, alt


def test_status_rules_over_every_build():
    for g, c, inlet, alt in itertools.product([x.id for x in GPUS], [x.id for x in CPUS],
                                              range(10, 46), (0, 900, 1500, 3048)):
        v = evaluate(Build(g, c, inlet, alt))
        assert v.in_support == (inlet <= v.ceiling_c)
        assert v.margin_c == round(v.ceiling_c - inlet, 2)
        assert v.warning_logged == (inlet >= (28 if g == "80" else 38))
        assert v.gpus_may_lower_power == (g == "80" and inlet >= 28)
        if not v.in_support:
            assert v.status == "out-of-support"
        elif v.warning_logged or v.gpus_may_lower_power:
            assert v.status == "warning"
        else:
            assert v.status == "in-support"
        # The 40 GB build is never warned while in support: its threshold is above A2.
        if g == "40" and v.in_support:
            assert not v.warning_logged
        assert v.slope_assumed == (g == "80" and alt > 900)


def test_watts_add_up_and_exceed_one_supply():
    for g, c in itertools.product(GPUS, CPUS):
        w = system_watts(g.id, c.id)
        assert w == 4 * g.watts + 2 * c.watts + engine.REST_OF_SYSTEM_W
        assert w > PSU_WATTS
    assert system_watts("40", "7763") > STH_MEASURED_W   # ServeTheHome's "over 2.5kW"
    assert system_watts("80", "7763") - system_watts("40", "7763") == 400
