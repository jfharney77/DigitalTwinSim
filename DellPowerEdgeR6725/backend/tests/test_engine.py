"""Full-trace invariants for the PowerEdge R6725 cooling engine: assert over
whole simulate() traces, no HTTP layer."""

from __future__ import annotations

import hashlib
import json

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    AIR_RISE_K,
    CHASSIS_HEIGHT_M,
    CHASSIS_WIDTH_M,
    COLD_PLATE_CAPTURE,
    CP_AIR,
    DIMM_SIZES_GB,
    DIMM_SLOTS,
    DIMMS_PER_CHANNEL,
    FACE_AREA_M2,
    FACE_AREA_TWO_U_M2,
    RHO_AIR,
    SOCKETS,
    STORE_PSU_WATTS,
    Draw,
    airflow_m3s,
    build_order,
    dimm_gb_for,
    face_velocity_ms,
    full_draw,
    memory_gb,
    pick_psu,
    simulate,
    split,
)
from app.matrix import ASHRAE_IDS, CHASSIS_IDS, CPU_BY_MODEL, CPUS, MATRIX, cell, verdict
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = ["pick-cpu", "thermal-config", "ambient-class", "power-on", "load", "steady"]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
#: A refused order stops at the step that refuses it.
REFUSED_PROFILE = TraceProfile(phases=PHASE_ORDER[:3], anatomy=ANATOMY)
KIND = {r.id: r.kind for r in ANATOMY.regions}

#: One order of each kind the tables can give.
AIR_ORDER = ("9015", "10x25", "A2")
CAPPED_ORDER = ("9575F", "10x25", "A2")
BIG_ON_AIR = ("9965", "8xe3s", "A2")
HOT_ROOM = ("9115", "no-bp", "A3")
REFUSED_WATTS = ("9355", "10x25", "A3")
REFUSED_CHASSIS = ("9015", "10x25", "A4")
UNLISTED = ("9455", "10x25", "A2")
BUILDABLE = [(), AIR_ORDER, CAPPED_ORDER, BIG_ON_AIR, HOT_ROOM]
REFUSED = [REFUSED_WATTS, REFUSED_CHASSIS, UNLISTED]


def _first(trace, phase: str) -> int:
    return next(i for i, s in enumerate(trace) if s.phase == phase)


def _kinds(state) -> set[str]:
    return {KIND[r] for r in state.active_regions}


@pytest.mark.parametrize("args", BUILDABLE)
def test_trace_invariants(args):
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle, and deterministic."""
    assert_trace_invariants(simulate(*args), PROFILE)
    assert_deterministic(lambda: simulate(*args))


@pytest.mark.parametrize("args", REFUSED)
def test_a_refused_order_ends_where_it_is_refused(args):
    """Never silently allowed: three configurator steps, no watt drawn, no
    power-on, and the last label says why."""
    trace = simulate(*args)
    assert_trace_invariants(trace, REFUSED_PROFILE)
    assert [s.phase for s in trace] == PHASE_ORDER[:3]
    assert all(s.system_watts == 0 for s in trace)
    order = build_order(*args)
    assert order.refused and not order.dlc_required
    assert (order.psu_watts, order.psu_mode, order.conditions) == (0, "", [])
    last = trace[-1].label
    assert last.startswith("Refused") or last.startswith("No verdict"), last


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_the_default_trace_is_pinned():
    """The default order's numbers, byte for byte. If this digest moves, a
    number the course or a smoke route may quote has moved with it."""
    rows = [
        [s.step, s.phase, s.cpu_watts, s.memory_watts, s.drives_watts, s.other_watts,
         s.system_watts, s.heat_to_liquid_watts, s.heat_to_air_watts, s.cold_plates,
         s.airflow_m3h, s.face_velocity_ms, s.face_velocity_two_u_ms,
         s.all_air_velocity_ms, s.elapsed_seconds, s.cycle_cost]
        for s in simulate()
    ]
    assert rows[6] == [6, "load", 1000, 144, 80, 120, 1344, 1000, 344, 2, 51.3, 0.77, 0.38, 3.0, 720, 3]
    digest = hashlib.sha256(json.dumps(rows).encode()).hexdigest()
    assert digest == PINNED_DIGEST, digest


PINNED_DIGEST = "ab9da1f3a3df86b1e3e44bc314cd10b24f2fd2a1d6a3df2ec5404495badefa59"


# --- The spec's four invariants ----------------------------------------------


def test_liquid_plus_air_is_the_draw_on_every_step_of_every_order():
    """heat_to_liquid + heat_to_air == system_watts, and the draw is the sum
    of its four consumers: all 480 orders, every step."""
    for part in CPUS:
        for chassis in CHASSIS_IDS:
            for ashrae in ASHRAE_IDS:
                for s in simulate(part.model, chassis, ashrae):
                    where = (part.model, chassis, ashrae, s.step)
                    assert s.heat_to_liquid_watts + s.heat_to_air_watts == s.system_watts, where
                    assert s.cpu_watts + s.memory_watts + s.drives_watts + s.other_watts == s.system_watts, where
                    assert s.cpu_to_liquid_watts + s.cpu_to_air_watts == s.cpu_watts, where
                    assert s.heat_to_liquid_watts == s.cpu_to_liquid_watts, "only processors are on liquid"


def test_dlc_is_required_exactly_where_the_matrix_says():
    """Table-driven both ways: the order's flag, the cold plates in the trace
    and the lit coolant tubes all follow the matrix cell, for every
    store-listed processor in every chassis."""
    for part in CPUS:
        for chassis in CHASSIS_IDS:
            order = build_order(part.model, chassis, "A2")
            want = cell(part.model, chassis) == "D"
            assert order.dlc_required == want == verdict(part.model, chassis, "A2").dlc_required
            trace = simulate(part.model, chassis, "A2")
            assert trace[0].cold_plates == 0, "nothing is fitted before the matrix answers"
            for s in trace[1:]:
                assert s.cold_plates == (SOCKETS if want else 0), (part.model, chassis, s.step)
                assert ("coolant" in _kinds(s)) == (want and s.step != 2), (part.model, chassis, s.step)
            assert all(s.heat_to_liquid_watts == 0 for s in trace) == (not want or order.refused)


def test_every_store_listed_processor_gets_the_matrix_verdict_in_the_trace():
    """The acceptance check: the thermal-config step of the default-chassis
    trace says what the matrix says, for all twenty."""
    for part in CPUS:
        trace = simulate(part.model)
        step = trace[_first(trace, "thermal-config")]
        code = cell(part.model, "10x25")
        if part.model not in MATRIX:
            assert step.label == "Dell's matrix has no row for this processor"
        elif code == "D":
            assert "requires liquid" in step.label
        else:
            fan = {"S": "STD", "V": "HPR Silver", "P": "HPR Platinum"}[code[0]]
            assert f"the {fan} fan" in step.label
            assert ("capped at 30 °C" in step.label) == code.endswith("*")
    assert simulate("9015")[-1].heat_to_liquid_watts == 0
    assert simulate("9965")[-1].heat_to_liquid_watts == 2 * CPU_BY_MODEL["9965"].tdp_watts


def test_memory_is_slots_times_module_size_at_one_dimm_per_channel():
    assert (DIMM_SLOTS, DIMMS_PER_CHANNEL) == (24, 1)
    assert [memory_gb(size) for size in DIMM_SIZES_GB] == [384, 768, 1536, 2304, 3072, 6144]
    for ashrae in ASHRAE_IDS:
        order = build_order("9015", "no-bp", ashrae)
        assert order.dimm_slots == 24
        assert order.memory_gb == 24 * order.dimm_gb
        assert order.dimm_gb in DIMM_SIZES_GB
    assert dimm_gb_for("A2") == 64
    assert dimm_gb_for("A3") == dimm_gb_for("A4") == 32, "64 GB and larger are not supported in the hot classes"


# --- The arithmetic, against hand calculations --------------------------------


def test_the_face_is_dells_chassis_drawing():
    assert (CHASSIS_WIDTH_M, CHASSIS_HEIGHT_M) == (0.434, 0.0428)
    assert FACE_AREA_M2 == pytest.approx(0.0185752)
    assert FACE_AREA_TWO_U_M2 == 2 * FACE_AREA_M2


def test_airflow_against_a_hand_calculation():
    """1,344 W into air warming by 20 K: 1344 / (1.2 * 1005 * 20) =
    0.055721 m^3/s = 200.6 m^3/h, and 3.00 m/s through 0.0185752 m^2."""
    assert (RHO_AIR, CP_AIR, AIR_RISE_K) == (1.2, 1005.0, 20.0)
    assert airflow_m3s(1344) == pytest.approx(0.0557214, rel=1e-5)
    assert airflow_m3s(1344) * 3600 == pytest.approx(200.6, abs=0.05)
    assert face_velocity_ms(1344) == pytest.approx(2.99977, rel=1e-4)
    # Limits: no heat needs no air, and the relation is linear in the watts.
    assert airflow_m3s(0) == 0
    assert airflow_m3s(688) == pytest.approx(2 * airflow_m3s(344))
    # A larger allowed rise needs proportionally less air.
    assert airflow_m3s(1000, rise_k=40) == pytest.approx(airflow_m3s(1000) / 2)


def test_twice_the_height_is_half_the_speed_on_every_step():
    for args in BUILDABLE:
        for s in simulate(*args):
            assert face_velocity_ms(s.heat_to_air_watts, FACE_AREA_TWO_U_M2) == pytest.approx(
                face_velocity_ms(s.heat_to_air_watts) / 2
            )
            assert abs(s.face_velocity_two_u_ms - s.face_velocity_ms / 2) <= 0.006, "rounded to 0.01"
            assert s.face_velocity_ms == round(face_velocity_ms(s.heat_to_air_watts), 2)
            assert s.airflow_m3h == round(airflow_m3s(s.heat_to_air_watts) * 3600, 1)
            assert s.all_air_velocity_ms == round(face_velocity_ms(s.system_watts), 2)


def test_liquid_spares_the_fans_and_air_builds_get_no_such_relief():
    liquid, air = simulate()[-1], simulate(*BIG_ON_AIR)[-1]
    assert liquid.all_air_velocity_ms > 3 * liquid.face_velocity_ms
    assert air.all_air_velocity_ms == air.face_velocity_ms
    assert air.heat_to_air_watts == air.system_watts


def test_the_split_function():
    draw = Draw(cpu=1000, memory=144, drives=80, other=120)
    assert draw.system == 1344
    assert split(draw, liquid=True) == (1000, 344)
    assert split(draw, liquid=False) == (0, 1344)
    assert COLD_PLATE_CAPTURE == 1.0, "the twin's reading; see the README before changing it"


def test_processor_watts_are_dells_tdp_and_nothing_else_moves_them():
    for part in CPUS:
        assert full_draw(part.model, "10x25").cpu == 2 * part.tdp_watts
    trace = simulate()
    full = trace[_first(trace, "steady")]
    assert full.cpu_watts == 2 * CPU_BY_MODEL["9755"].tdp_watts == 1000
    assert [s.cpu_watts for s in trace] == sorted(s.cpu_watts for s in trace), "power only ramps up"


def test_the_psu_pick_is_the_smallest_store_rating_that_carries_the_peak():
    assert STORE_PSU_WATTS == (800, 1100, 1500)
    assert pick_psu(594) == (800, "1+1")
    assert pick_psu(800) == (800, "1+1")
    assert pick_psu(801) == (1100, "1+1")
    assert pick_psu(1344) == (1500, "1+1")
    assert pick_psu(1572) == (1500, "2+0"), "past the largest listed rating the pair shares the load"
    for part in CPUS:
        for chassis in CHASSIS_IDS:
            order = build_order(part.model, chassis, "A2")
            if order.refused:
                continue
            peak = full_draw(part.model, chassis).system
            assert peak <= order.psu_watts * (1 if order.psu_mode == "1+1" else 2)


# --- What lights when ----------------------------------------------------------


@pytest.mark.parametrize("args", BUILDABLE)
def test_a_powered_processor_always_has_its_cooler_and_the_fans(args):
    for s in simulate(*args):
        if s.cpu_watts > 0:
            assert {"cpu", "coldplate", "cooling", "power"} <= _kinds(s), s.step
        if s.system_watts > 0:
            assert "cooling" in _kinds(s), "the fans turn whenever anything draws power, standby included"


def test_steady_is_the_longest_stage_and_changes_no_number():
    for args in BUILDABLE:
        trace = simulate(*args)
        longest = max(trace, key=lambda s: s.cycle_cost)
        assert longest.phase == "steady"
        assert [s.cycle_cost for s in trace].count(longest.cycle_cost) == 1
        full, steady = trace[-2], trace[-1]
        assert (full.system_watts, full.heat_to_liquid_watts) == (steady.system_watts, steady.heat_to_liquid_watts)


def test_the_order_carries_all_24_alternatives():
    order = build_order()
    assert len(order.alternatives) == len(CHASSIS_IDS) * len(ASHRAE_IDS) == 24
    mine = [a for a in order.alternatives if (a.chassis_id, a.ashrae) == (order.chassis_id, order.ashrae)]
    assert mine == [order.verdict]
    assert sum(a.kind == "dlc-required" for a in order.alternatives) == 4
    assert "Require DLC" in order.reason


def test_hot_class_orders_carry_the_tables_conditions():
    order = build_order(*HOT_ROOM)
    assert order.verdict.max_inlet_c == 40 and order.verdict.fan == "HPR Silver"
    assert len(order.conditions) == 6 and order.dimm_gb == 32
    assert build_order(*AIR_ORDER).conditions == []


def test_camel_case_wire_keys():
    data = simulate()[6].model_dump(by_alias=True)
    for key in (
        "cpuWatts", "memoryWatts", "drivesWatts", "otherWatts", "systemWatts",
        "heatToLiquidWatts", "heatToAirWatts", "cpuToLiquidWatts", "cpuToAirWatts",
        "coldPlates", "airflowM3H", "faceVelocityMs", "faceVelocityTwoUMs",
        "allAirVelocityMs", "elapsedSeconds", "cycleCost", "activeRegions",
    ):
        assert key in data, key
    order = build_order().model_dump(by_alias=True)
    for key in ("cpuModel", "cpuTdpWatts", "chassisId", "dlcRequired", "classMaxInletC", "psuWatts"):
        assert key in order, key
    assert "maxInletC" in order["verdict"] and "chassisId" in order["alternatives"][0]
