"""Full-trace invariants for the R760xd2 airflow engine, the spec's worked
tables pinned as tests of the zone functions, and the calibration held to
Dell's own boundary."""

from __future__ import annotations

import itertools

import pytest

from app import engine
from app.anatomy import ANATOMY
from app.engine import (
    CPU_TARGET_C,
    HDD_BUSY_W,
    HDD_IDLE_W,
    HDD_LIMIT_C,
    heat_sink_k_per_w,
    judge,
    m_cp_for,
    margins,
    settle,
    simulate,
    zone_rise,
    zones,
)
from app.rules import CONFIG_IDS, TDPS, Build
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASES = ["build", "rules", "front-row", "middle-row", "processors", "rear-module", "fans-settle", "exhaust"]
PROFILE = TraceProfile(phases=PHASES, anatomy=ANATOMY)
REFUSED_PROFILE = TraceProfile(phases=PHASES[:2], anatomy=ANATOMY)

ALLOWED = [Build(), Build(tdp=150), Build(tdp=185, config="cfg2"), Build(tdp=150, config="cfg3", gpu="a2", room_c=30),
           Build(tdp=165, config="cfg2", rear=False, room_c=45), Build(tdp=125, config="cfg1-4x25", room_c=25)]
REFUSED = [Build(tdp=185, config="cfg2", room_c=45), Build(tdp=165), Build(config="cfg3", gpu="a2", room_c=35)]


@pytest.mark.parametrize("build", ALLOWED)
def test_trace_invariants_for_allowed_builds(build):
    assert_trace_invariants(simulate(build), PROFILE)


@pytest.mark.parametrize("build", REFUSED)
def test_a_refused_build_stops_at_the_rules(build):
    trace = simulate(build)
    assert_trace_invariants(trace, REFUSED_PROFILE)
    assert len(trace) == 2 and trace[-1].phase == "rules"
    assert all(s.system_watts == 0 for s in trace)


def test_engine_is_pure_and_deterministic():
    assert_engine_is_pure(engine)
    assert_deterministic(simulate)


# --- The spec's worked tables, as tests of the zone functions ---------------

def test_m_cp_at_60_and_100_percent():
    """Six fans at R760Thermal's 22 CFM: 45.1 W/K at 60 %, 75.1 W/K at 100 %."""
    assert round(m_cp_for(0.6), 1) == 45.1
    assert round(m_cp_for(1.0), 1) == 75.1


@pytest.mark.parametrize("watts,front60,mid60,mid100", [
    (6, 1.60, 3.19, 1.92), (8, 2.13, 4.26, 2.56), (10, 2.66, 5.32, 3.19),
])
def test_air_rise_across_the_drive_rows(watts, front60, mid60, mid100):
    assert round(zone_rise(12, watts, m_cp_for(0.6)), 2) == front60
    assert round(2 * zone_rise(12, watts, m_cp_for(0.6)), 2) == mid60
    assert round(2 * zone_rise(12, watts, m_cp_for(1.0)), 2) == mid100


@pytest.mark.parametrize("room,tdp,case", [
    (35, 125, 66.8), (35, 150, 72.3), (35, 185, 80.0),
    (40, 125, 71.8), (40, 150, 77.3), (40, 185, 85.0),
    (45, 125, 76.8), (45, 150, 82.3), (45, 185, 90.0),
])
def test_bulk_air_processor_case(room, tdp, case):
    """8 W drives at 60 % and the 0.22 K/W standard heat sink: room + 4.26 K + P x 0.22.
    The bulk number alone is small; the twin adds the wall's impedance and the wake."""
    assert round(heat_sink_k_per_w(0.6), 2) == 0.22
    assert round(room + 2 * zone_rise(12, 8, m_cp_for(0.6)) + tdp * 0.22, 1) == case


# --- Physics invariants --------------------------------------------------------

@pytest.mark.parametrize("build", ALLOWED)
def test_heat_in_equals_heat_out_on_the_exhaust_step(build):
    trace = simulate(build)
    last = trace[-1]
    want = last.inlet_c + last.system_watts / last.m_cp_w_per_k
    assert abs(last.exhaust_c - want) <= 0.1
    z = zones(build, settle(build)[0])
    assert abs(z.exhaust - (build.room_c + z.system_w / z.m_cp)) < 1e-9


@pytest.mark.parametrize("build", ALLOWED)
def test_the_air_only_warms_along_the_path(build):
    z = zones(build, settle(build)[0])
    assert build.room_c < z.front_air < z.middle_air < z.rear_air <= z.exhaust
    assert z.middle_disk > z.front_disk, "the same disk runs hotter in the middle row"
    assert z.cpu_inlet > z.middle_air, "the processors sit in the wake, hotter than bulk air"


def test_the_settled_duty_holds_every_part_and_is_the_lowest_that_does():
    for build in ALLOWED:
        duty, setter = settle(build)
        if setter == "over-limit":
            continue
        assert max(margins(zones(build, duty)).values()) <= 1e-6
        if setter != "floor":
            assert max(margins(zones(build, duty - 0.005)).values()) > 0
            assert setter == max(margins(zones(build, duty)), key=margins(zones(build, duty)).get)


def test_more_fan_means_cooler_everywhere():
    b = Build()
    lo, hi = zones(b, 0.5), zones(b, 1.0)
    assert hi.cpu_case < lo.cpu_case and hi.middle_disk < lo.middle_disk and hi.rear_disk < lo.rear_disk


def test_drive_figures_are_the_datasheets():
    assert (HDD_BUSY_W, HDD_IDLE_W, HDD_LIMIT_C) == (10.0, 6.01, 60.0)


# --- Calibration: the twin lands on Dell's side of every readable cell ---------

@pytest.mark.parametrize("cfg", CONFIG_IDS)
@pytest.mark.parametrize("tdp", TDPS)
def test_the_twins_air_agrees_with_every_table_3_cell(tdp, cfg):
    """At 35 °C with the cell's rear module fitted, the twin's air holds the
    build at full fan speed exactly where Table 3 supports it."""
    supported = not (tdp >= 165 and cfg.startswith("cfg1"))
    over = max(margins(zones(Build(tdp=tdp, config=cfg, room_c=35), 1.0)).values())
    assert (over <= 0) is supported, (tdp, cfg, round(over, 2))


def test_the_twins_air_agrees_with_the_a4_185_w_bar():
    """A4 (45 °C, no rear module): 185 W fails at full speed, 165 W holds;
    at A3 (40 °C) 185 W holds."""
    hot = lambda tdp, room: max(margins(zones(Build(tdp=tdp, config="cfg2", rear=False, room_c=room), 1.0)).values())
    assert hot(185, 45) > 0
    assert hot(165, 45) <= 0
    assert hot(185, 40) <= 0


def test_a_disk_sets_the_fans_in_the_default_build():
    """The acceptance criterion: a guided scenario ends with a disk, not a
    processor, setting the fan speed."""
    s = judge(Build())
    assert not s.refused and s.sets_fans == "rear-disk"
    last = simulate()[6]
    assert last.phase == "fans-settle" and last.sets_fans == "rear-disk"
    assert last.label.startswith("A disk sets the fans")
    assert last.cpu_margin_k > 0


def test_a_processor_sets_the_fans_without_the_rear_cage():
    assert judge(Build(tdp=185, config="cfg2", rear=False)).sets_fans == "cpu"


def test_values_appear_only_once_the_air_reaches_them():
    trace = simulate()
    assert trace[2].middle_air_c is None and trace[3].middle_air_c is not None
    assert trace[3].cpu_case_c is None and trace[4].cpu_case_c is not None
    assert trace[4].rear_disk_c is None and trace[5].rear_disk_c is not None
    assert trace[6].exhaust_c is None and trace[7].exhaust_c is not None
    assert [s.system_watts for s in trace[2:]] == sorted(s.system_watts for s in trace[2:])


def test_cpu_target_is_labelled_calibrated_not_a_datasheet():
    import inspect

    src = inspect.getsource(engine)
    assert "CPU_TARGET_C = 86.0" in src and "calibrated, not a datasheet" in src
    assert CPU_TARGET_C == 86.0


@pytest.mark.parametrize("tdp,cfg,rear,room", list(itertools.product(TDPS, CONFIG_IDS, (True, False), (25, 35, 45)))[::7])
def test_judge_is_total_over_the_options(tdp, cfg, rear, room):
    s = judge(Build(tdp=tdp, config=cfg, rear=rear, room_c=room))
    assert s.reason
