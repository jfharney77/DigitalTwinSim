"""The room inside the engine (DCI-283): ``cooling-stop`` and
``cooling-start`` events, the room's trace fields, the aisle coupling, and
the ride-out lab's lesson.

Opt-in: a run with no ``cooling-stop`` event is byte-identical to what it
was before the events existed (the golden digests of every existing route
pin that; ``test_ridethrough.py`` pins a room with no event). Derivation and
deviations: ``spec_room_ride_through.md`` §10 and §11.
"""

from __future__ import annotations

import math
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

import app.room as room_module
from app import ridethrough
from app.engine import _aisle_at, aisle_params, aisle_point_no_supply, simulate
from app.labs import GAMING_ATTEMPTS, LABS_BY_ID, REFERENCE_SOLUTIONS, grade_scenario
from app.main import app
from app.models import (
    ROOM_STATE,
    AisleSimState,
    Environment,
    RoomAisleSimState,
    RoomSettings,
    RoomSimState,
    Scenario,
    SimEvent,
    SimState,
)
from app.presets import BALANCED, HPC
from app.room import SEALED_FLOW_FLOOR, build_room
from twinkit import roomthermal as rt
from twinkit.aisle import point as aisle_point, residual
from twinkit.testing import assert_engine_is_pure

OUTAGE = [SimEvent(at_s=120, action="cooling-stop"),
          SimEvent(at_s=720, action="cooling-start")]


def _run(on_ups: str = "none", loop: float = 0.5, events=OUTAGE, **env) -> Scenario:
    return Scenario(
        config=BALANCED, workload=HPC, duration_s=1500, events=events,
        environment=Environment(room=RoomSettings(on_ups=on_ups, loop_water_m3=loop), **env),
    )


def test_the_room_module_is_pure() -> None:
    assert_engine_is_pure(room_module)


def test_every_tick_class_has_a_room_version() -> None:
    for base, room in ROOM_STATE.items():
        assert issubclass(room, base) and issubclass(room, RoomSimState)
        assert set(RoomSimState.model_fields) <= set(room.model_fields)
    assert len(set(ROOM_STATE.values())) == len(ROOM_STATE)


def test_only_a_cooling_stop_puts_the_room_in_the_trace() -> None:
    plain = simulate(Scenario(duration_s=60))[0]
    assert type(plain[0]) is SimState
    start_only = simulate(_run(events=[SimEvent(at_s=10, action="cooling-start")]))[0]
    assert type(start_only[0]) is SimState
    stopped = simulate(_run())[0]
    assert all(type(s) is RoomSimState for s in stopped)


def test_the_plant_states_follow_the_events() -> None:
    trace, log, _ = simulate(_run())
    assert {s.cooling for s in trace[:120]} == {"running"}
    assert {s.cooling for s in trace[120:720]} == {"stopped"}
    assert {s.cooling for s in trace[720:]} == {"restarted"}
    # Before the stop the room is held at the supply and the water below it.
    for s in trace[:121]:
        assert s.room_air_c == s.inlet_effective_c == 22.0
        assert s.coil_water_c == pytest.approx(22.0 - 12.0, abs=0.01)
        assert s.loop_water_c == pytest.approx(22.0 - 17.0, abs=0.01)
    # From the stop on, the room's air is the inlet (fixed mode, no recirculation).
    assert all(s.inlet_effective_c == s.room_air_c for s in trace)
    assert max(s.room_air_c for s in trace) > 38.0
    # After the restart the room recovers toward the supply.
    assert trace[-1].room_air_c < trace[720].room_air_c - 10
    messages = [e.message for e in log]
    assert any(m.startswith("Cooling plant stopped with nothing") for m in messages)
    assert any(m.startswith("Cooling plant restarted") for m in messages)


def test_the_event_index_overrides_the_rooms_choice() -> None:
    by_index = simulate(_run("none", events=[
        SimEvent(at_s=120, action="cooling-stop", index=2), OUTAGE[1]]))[0]
    by_room = simulate(_run("fans-and-pumps"))[0]
    # Before the stop each run reports its own room's setting.
    same = [s.model_dump(exclude={"cooling_on_ups"}) for s in by_index]
    assert same == [s.model_dump(exclude={"cooling_on_ups"}) for s in by_room]
    assert {s.cooling_on_ups for s in by_index[:120]} == {"none"}
    assert {s.cooling_on_ups for s in by_index[120:]} == {"fans-and-pumps"}


@pytest.mark.parametrize("on_ups", ridethrough.VARIANTS)
def test_the_engine_room_is_the_routes_room(on_ups: str) -> None:
    """Two couplings of the same room to the same engine: the route feeds
    the air back as set-inlet events in 0.25 K steps, the engine every tick."""
    sc = _run(on_ups)
    trace = simulate(sc)[0]
    answer = ridethrough.compute(sc)
    v = next(x for x in answer["variants"] if x.on_ups == on_ups)
    assert max(abs(s.room_air_c - a) for s, a in zip(trace, v.air_c)) < 0.05
    route_27 = next(c.after_s for c in v.crossings if c.line == "recommended")
    engine_27 = next((s.t - 120 for s in trace if s.room_air_c >= 27.0), None)
    if route_27 is None:
        assert engine_27 is None
    else:
        assert abs(engine_27 - route_27) <= 1.0


def test_the_room_keeps_its_energy_books() -> None:
    """With no envelope and no restart, every joule the row put in after the
    stop is in the room's four nodes."""
    sc = _run("fans-and-pumps", events=OUTAGE[:1])
    sc.environment.room.envelope = "none"
    trace = simulate(sc)[0]
    heat = [s.ac_power_w * 20 for s in trace]
    room = build_room(sc.environment.room, 20, heat[120], 0)
    last = trace[-1]
    end = rt.State(last.room_air_c, last.metal_c, last.coil_water_c,
                   last.loop_water_c, ())
    stored = rt.stored_j(room, end, rt.steady(room, 22.0, heat[120]))
    assert stored == pytest.approx(sum(heat[120:-1]), rel=2e-4)


def test_the_route_strips_the_engines_events() -> None:
    with_events = ridethrough.compute(_run("fans"))
    without = ridethrough.compute(_run("fans", events=[]))
    assert with_events["variants"] == without["variants"]


def test_set_inlet_is_ignored_once_the_room_sets_the_inlet() -> None:
    events = OUTAGE + [SimEvent(at_s=300, action="set-inlet", value=15)]
    trace, log, _ = simulate(_run(events=events))
    plain = simulate(_run())[0]
    assert [s.model_dump() for s in trace] == [s.model_dump() for s in plain]
    assert any("ignored" in e.message for e in log)


def test_ride_through_is_the_time_to_the_next_line() -> None:
    trace = simulate(_run())[0]
    s, prev = trace[130], trace[129]
    rate = s.room_air_c - prev.room_air_c
    # The fields are rounded to 0.01 K, so the rate read from them is coarse.
    assert s.ride_through_s == pytest.approx((27.0 - s.room_air_c) / rate, rel=0.1)
    assert all(x.ride_through_s is None for x in trace[:121])


def test_wire_keys() -> None:
    body = TestClient(app).post("/api/simulate", json=_run().model_dump(by_alias=True)).json()
    tick = body["trace"][200]
    for key in ("roomAirC", "metalC", "coilWaterC", "loopWaterC", "cooling",
                "coolingOnUps", "rideThroughS"):
        assert key in tick


# --- The aisle coupling ---------------------------------------------------------

def _aisle(on_ups: str) -> list:
    return simulate(_run(on_ups, recirculation_mode="aisle"))[0]


def test_with_the_cooling_units_fans_stopped_the_aisle_has_no_supply() -> None:
    trace = _aisle("none")
    assert all(type(s) is RoomAisleSimState for s in trace)
    # 0.03 m² of gaps in a wall the row's fans can pull 150 Pa across: the
    # share of the free-air flow is √(K²/(K² + Q²/a)) at any speed (the
    # aisle is solved at the speed the fans ended the last tick on).
    p = aisle_params(BALANCED, Environment(recirculation_mode="aisle"), 6, 700.0)
    k2 = (p.discharge_coeff * p.leak_area_m2) ** 2 * 2 / p.rho
    share = math.sqrt(k2 / (k2 + p.nominal_m3s ** 2 / p.shutoff_pa))
    assert share == pytest.approx(0.235, abs=0.001)
    for prev, s in zip(trace[120:719], trace[121:720]):
        assert s.aisle_supply_m3s == 0
        assert s.recirc_pct == 100
        assert s.aisle_pressure_pa < 0
        assert s.inlet_effective_c == s.room_air_c
        assert s.aisle_server_m3s == pytest.approx(
            share * p.nominal_m3s * prev.fan_rpm_pct / 100, rel=0.01)
    # Before the stop and after the restart the aisle is pressurised again.
    assert trace[100].aisle_supply_m3s > 0 and trace[100].recirc_pct == 0
    assert trace[1400].aisle_supply_m3s == trace[100].aisle_supply_m3s


def test_the_no_supply_point_solves_twinkits_own_balance() -> None:
    env = Environment(recirculation_mode="aisle", inlet_c=30.0)
    for area in (0.0, 0.01, 0.03, 0.1, 0.3):
        p = replace(aisle_params(BALANCED, env.model_copy(update={"leak_area_m2": area}),
                                 6, 700.0), supply_m3s=0.0)
        for omega in (0.3, 0.6, 1.0):
            pt = aisle_point_no_supply(p, omega)
            assert _aisle_at(p, omega) == pt
            assert pt.inlet_c == 30.0 and pt.leak_m3s == -pt.server_m3s
            if area > 0:
                assert residual(p, omega, pt.pressure_pa) == pytest.approx(0.0, abs=1e-9)
            else:
                assert pt.server_m3s == pytest.approx(
                    SEALED_FLOW_FLOOR * omega * p.nominal_m3s)
            assert 0 < pt.server_m3s <= omega * p.nominal_m3s
    # With a supply the ordinary point is used, unchanged.
    p = aisle_params(BALANCED, env, 6, 700.0)
    assert _aisle_at(p, 0.6) == aisle_point(p, 0.6)


def test_a_contained_row_chokes_when_the_cooling_units_fans_stop() -> None:
    """A supply ratio of 1 pressurises the aisle and the cooling units push
    air through the servers, so their fans sit at the floor. Stop the
    cooling units' fans and the row has only the gaps to breathe through:
    its fans go flat out and it throttles, which an open room never does."""
    off, on = _aisle("none"), _aisle("fans")
    assert off[119].fan_rpm_pct == on[119].fan_rpm_pct == 15.0
    assert max(s.fan_rpm_pct for s in off[120:140]) == 100.0
    assert max(s.fan_rpm_pct for s in on[120:720]) < 20.0
    assert type(on[200]) is RoomAisleSimState and isinstance(on[200], AisleSimState)
    throttled = {m: simulate(_run("none", recirculation_mode=m))[2].throttle_seconds
                 for m in ("fixed", "aisle")}
    assert throttled["fixed"] == 0 and throttled["aisle"] > 300


def test_with_the_fans_on_the_ups_the_aisle_breathes_the_rooms_air() -> None:
    trace = _aisle("fans")
    for s in trace[121:720]:
        assert s.aisle_supply_m3s > 0
        assert s.inlet_effective_c == pytest.approx(s.room_air_c, abs=0.01)


# --- The ride-out lab -------------------------------------------------------------

LAB = "ride-out-the-restart"


def _graded(on_ups: str, loop: float):
    return grade_scenario(LAB, _run(on_ups, loop))


def test_water_behind_stopped_pumps_is_no_buffer() -> None:
    peaks = {loop: _graded("fans", loop).metrics["maxInletC"] for loop in (0.25, 0.5, 5.0)}
    assert len(set(peaks.values())) == 1
    assert peaks[0.5] == pytest.approx(32.11, abs=0.01)


def test_the_smallest_loop_is_the_routes_min_loop() -> None:
    passes, fails = _graded("fans-and-pumps", 0.12), _graded("fans-and-pumps", 0.11)
    assert passes.passed and passes.metrics["maxInletC"] == pytest.approx(26.90, abs=0.01)
    assert not fails.passed
    assert [c.id for c in fails.criteria if not c.passed] == ["inlet"]
    assert fails.metrics["maxInletC"] == pytest.approx(27.14, abs=0.01)
    min_loop = ridethrough.compute(_run("fans-and-pumps"))["min_loop_m3"]
    assert min_loop == 0.12


def test_the_start_fails_only_on_the_inlet() -> None:
    start = Scenario.model_validate(LABS_BY_ID[LAB].start)
    r = grade_scenario(LAB, start)
    assert [c.id for c in r.criteria if not c.passed] == ["inlet"]
    assert r.metrics["maxInletC"] == pytest.approx(32.11, abs=0.01)


def test_the_outage_is_measured_from_the_trace() -> None:
    m = grade_scenario(LAB, REFERENCE_SOLUTIONS[LAB]).metrics
    assert m["outageS"] == 600 and m["outageStartS"] == 120
    assert m["coolingStopped"] == 1
    assert m["leastRowHeatW"] == pytest.approx(14240.0, abs=1)
    split = _run("fans-and-pumps", 0.12, events=[
        SimEvent(at_s=120, action="cooling-stop"), SimEvent(at_s=420, action="cooling-start"),
        SimEvent(at_s=500, action="cooling-stop"), SimEvent(at_s=900, action="cooling-start")])
    m = grade_scenario(LAB, split).metrics
    assert m["outageS"] == 400 and m["outageStartS"] == 500


def test_a_run_without_an_outage_measures_none() -> None:
    m = grade_scenario(LAB, Scenario(duration_s=30)).metrics
    assert m["coolingStopped"] == 0 and m["outageS"] == 0 and m["outageStartS"] == -1


def test_easing_the_load_during_the_outage_is_not_a_way_through() -> None:
    """90 % load while the cooling is off still averages over the work floor
    and stays under 27 °C on less water than the par: only the row's least
    heat after the stop catches it."""
    r = grade_scenario(LAB, GAMING_ATTEMPTS[LAB]["ease the load while the cooling is off"])
    assert r.metrics["workRateW"] >= 450 and r.metrics["maxInletC"] <= 27
    assert [c.id for c in r.criteria if not c.passed] == ["row-heat"]


def test_constraints_that_an_attempt_trips_alone() -> None:
    lone = set()
    for sc in GAMING_ATTEMPTS[LAB].values():
        failed = [c.id for c in grade_scenario(LAB, sc).criteria if not c.passed]
        assert failed
        if len(failed) == 1:
            lone.add(failed[0])
    assert {"inlet", "outage-length", "coil-water", "envelope-real",
            "row-heat", "supply-temp"} <= lone
