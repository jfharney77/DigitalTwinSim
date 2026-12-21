"""DCI-283: when the cooling stops. The room model is ``twinkit.roomthermal``
(its own tests pin the catalog spec's table); this file pins the twin's side:
the engine is untouched, the route's numbers, the coupling to the engine, and
agreement with ``tools/room_ridethrough_tables.py``, which shares no code
with either. Derivation: ``spec_room_ride_through.md``.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import ridethrough
from app.constants import CONSTANTS
from app.room_constants import ROOM_CONSTANTS
from app.engine import simulate
from app.main import app
from app.models import Environment, RoomSettings, Scenario
from app.presets import BALANCED, GUIDED_SCENARIOS, HPC
from twinkit.testing import assert_engine_is_pure

REPO = Path(__file__).resolve().parents[3]
GUIDED = next(g for g in GUIDED_SCENARIOS if g.id == "cooling-stops")


def _tool():
    path = REPO / "tools" / "room_ridethrough_tables.py"
    spec = importlib.util.spec_from_file_location("room_ridethrough_tables", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def answer() -> dict:
    return ridethrough.compute(GUIDED.scenario)


def _variant(answer: dict, on_ups: str):
    return next(v for v in answer["variants"] if v.on_ups == on_ups)


def _after(variant, line: str, which: str = "crossings"):
    return next(c.after_s for c in getattr(variant, which) if c.line == line)


# --- The engine does not know the room exists --------------------------------

def test_an_environment_without_a_room_serializes_as_it_always_did() -> None:
    assert "room" not in Environment().model_dump()
    assert "room" not in Environment().model_dump(by_alias=True)
    assert "room" not in Scenario().model_dump(by_alias=True)["environment"]
    with_room = Environment(room=RoomSettings()).model_dump(by_alias=True)
    assert with_room["room"]["onUps"] == "none"
    assert Environment.model_validate(with_room).room == RoomSettings()


def test_the_engine_ignores_the_room() -> None:
    bare = GUIDED.scenario.model_copy(update={"environment": Environment()})
    a = simulate(GUIDED.scenario)
    b = simulate(bare)
    assert [s.model_dump() for s in a[0]] == [s.model_dump() for s in b[0]]
    assert a[2] == b[2]


def test_the_room_constants_are_not_in_the_served_constants_table() -> None:
    # /api/constants is golden-pinned and the engine's units check walks
    # CONSTANTS; the room's table is separate so neither moved.
    assert not set(ROOM_CONSTANTS) & set(CONSTANTS)
    assert all(not k.startswith("room_") for k in CONSTANTS)


def test_every_room_constant_is_an_estimate_with_a_reason_or_names_a_source() -> None:
    for name, c in ROOM_CONSTANTS.items():
        assert c.unit.strip() and c.blurb.strip(), name
        assert len(c.source) > 20, name
        assert c.estimated == ("estimate" in c.source.lower()), name
    assert [n for n, c in ROOM_CONSTANTS.items() if not c.estimated] == ["room_a1_allowable_c"]


def test_the_module_is_pure() -> None:
    assert_engine_is_pure(ridethrough)


# --- The guided scenario's numbers --------------------------------------------

def test_the_rows_heat_is_the_engines_wall_power(answer: dict) -> None:
    trace, _, _ = simulate(GUIDED.scenario)
    assert answer["server_heat_w"] == pytest.approx(trace[120].ac_power_w, abs=0.05)
    assert answer["row_heat_w"] == pytest.approx(20 * trace[120].ac_power_w, abs=1.0)
    assert answer["row_heat_w"] / 1000 == pytest.approx(14.3, abs=0.05)
    room = answer["room"]
    assert room.air_kj_per_k == pytest.approx(86.8, abs=0.05)
    assert room.metal_kj_per_k == pytest.approx(396.0)
    assert room.envelope_w_per_k == pytest.approx(432.0)
    assert room.coil_water_c == pytest.approx(10.0)
    assert room.loop_water_c == pytest.approx(5.0)
    # Air alone: 0.16 K/s.
    assert answer["row_heat_w"] / (room.air_kj_per_k * 1000) == pytest.approx(0.164, abs=0.002)


def test_cooling_stops_narration_numbers(answer: dict) -> None:
    none, fans, both = (_variant(answer, k) for k in ridethrough.VARIANTS)
    assert _after(none, "recommended") == pytest.approx(48, abs=1)
    assert _after(none, "a2") / 60 == pytest.approx(6.4, abs=0.05)
    assert none.peak_air_c == pytest.approx(38.5, abs=0.05)
    assert _after(fans, "recommended") / 60 == pytest.approx(4.6, abs=0.05)
    assert fans.peak_air_c == pytest.approx(32.1, abs=0.05)
    assert _after(fans, "a2") is None
    assert both.peak_air_c == pytest.approx(23.8, abs=0.05)
    assert _after(both, "recommended") is None
    # "adds up to 0.9 kW": the row's own fans speeding up.
    assert (none.server.peak_row_heat_w - answer["row_heat_w"]) / 1000 == pytest.approx(0.9, abs=0.05)
    # The question's answer: 0.1 m³ is not enough, 0.12 is.
    assert answer["min_loop_m3"] == pytest.approx(0.12)


def test_the_question_can_be_checked_by_experiment(answer: dict) -> None:
    args = (20, answer["row_heat_w"], 22.0, 0, "fans-and-pumps", 600)
    small = RoomSettings(loop_water_m3=0.10)
    enough = RoomSettings(loop_water_m3=0.12)
    assert ridethrough.peak_air_c(small, *args) > 27.0
    assert ridethrough.peak_air_c(enough, *args) < 27.0


def test_the_specs_three_times_beside_the_twins(answer: dict) -> None:
    """The catalog spec asks for 35 °C at about 7, 14 and 51 minutes. With
    no restart and the heat held, this room gives 6.8, 14.2 and 75.8: the
    first two agree, and the third is longer because the spec treated air,
    metal and water as one lump (spec_room_ride_through.md §6)."""
    spec_min = {"none": 7.0, "fans": 14.0, "fans-and-pumps": 51.0}
    real_min = {"none": 6.8, "fans": 14.2, "fans-and-pumps": 75.8}
    for key in ridethrough.VARIANTS:
        got = _after(_variant(answer, key), "a2", "unbroken") / 60
        assert got == pytest.approx(real_min[key], abs=0.05)
    assert real_min["none"] == pytest.approx(spec_min["none"], rel=0.05)
    assert real_min["fans"] == pytest.approx(spec_min["fans"], rel=0.05)
    assert real_min["fans-and-pumps"] > 1.4 * spec_min["fans-and-pumps"]


def test_each_thing_on_the_ups_buys_time(answer: dict) -> None:
    none, fans, both = (_variant(answer, k) for k in ridethrough.VARIANTS)
    assert none.peak_air_c > fans.peak_air_c > both.peak_air_c
    for line in ("recommended", "a1", "a2", "shutdown"):
        times = [_after(v, line, "unbroken") for v in (none, fans, both)]
        assert all(t is not None for t in times)
        assert times == sorted(times) and len(set(times)) == 3


def test_before_the_stop_nothing_moves_and_after_the_restart_it_recovers(answer: dict) -> None:
    for v in answer["variants"]:
        assert set(v.air_c[:121]) == {22.0}
        assert len(v.air_c) == GUIDED.scenario.duration_s + 1   # ticks 0..duration, as the trace
        assert v.ride_through_s[60] is None
    none = _variant(answer, "none")
    assert none.peak_after_s == pytest.approx(600, abs=5)
    # Recovery is slow: the chiller has a quarter of the row's heat to spare.
    assert none.air_c[-1] < 25.0 and none.air_c[-1] < none.air_c[-60]
    # While the air is rising the gauge counts down to the next line.
    assert none.ride_through_s[125] is not None and none.ride_through_s[125] < 120


def test_the_room_and_the_engine_agree(answer: dict) -> None:
    for v in answer["variants"]:
        assert v.coupling_residual_k < ridethrough.COUPLING_TOLERANCE_K
    # The scenario the panel offers to play is the selected variant: its
    # inlet follows the room's air to within one event step.
    played = answer["coupled_scenario"]
    assert played.environment.room is None
    trace, _, _ = simulate(played)
    air = _variant(answer, "none").air_c
    assert max(abs(s.inlet_effective_c - a) for s, a in zip(trace, air)) <= 0.3
    assert all(e.action == "set-inlet" and e.at_s > 120 for e in played.events)


def test_left_alone_the_row_powers_itself_off() -> None:
    scenario = Scenario(
        config=BALANCED, workload=HPC, duration_s=3600,
        environment=Environment(room=RoomSettings(restart_after_s=None)),
    )
    got = ridethrough.compute(scenario)
    none, fans, both = (_variant(got, k) for k in ridethrough.VARIANTS)
    assert none.server.shutdown_reason == "inlet air over limit"
    assert none.server.shutdown_after_s / 60 == pytest.approx(39.3, abs=0.2)
    assert fans.server.shutdown_after_s / 60 == pytest.approx(56.9, abs=0.2)
    assert both.server.shutdown_after_s is None
    assert none.server.peak_fan_rpm_pct == 100.0
    # Once the row is off the heat is gone and the room stops warming.
    assert none.row_heat_w[-1] == 0.0
    assert none.air_c[-1] < none.peak_air_c
    for v in got["variants"]:
        assert v.coupling_residual_k < ridethrough.COUPLING_TOLERANCE_K
    assert got["min_loop_m3"] is None and got["restart_at_s"] is None


def test_the_range_brackets_the_base(answer: dict) -> None:
    assert answer["base_s"] == pytest.approx(408.1, abs=0.5)
    assert answer["shortest_s"] < answer["base_s"] < answer["longest_s"]
    rows = {r.id: r for r in answer["sensitivity"]}
    # Fans off: the water is not in play, so moving it changes nothing,
    # and the metal and its coupling matter most.
    for key in ("coil", "loop", "coil_approach", "loop_approach"):
        assert rows[key].low_s == rows[key].high_s
    assert rows["metal"].low_s < answer["base_s"] < rows["metal"].high_s
    assert rows["coupling"].low_s == answer["shortest_s"]
    assert rows["film"].high_s == answer["longest_s"]
    # Concrete behind a 4 W/(m²·K) film is nearly a sink that never warms.
    assert rows["envelope"].high_s / answer["base_s"] < 1.05


def test_the_independent_tool_agrees_and_the_document_is_current() -> None:
    tool = _tool()
    assert tool.problems() == []


# --- The route ----------------------------------------------------------------

client = TestClient(app)


def test_the_route_answers_and_carries_reading_levels() -> None:
    body = GUIDED.scenario.model_dump(by_alias=True)
    r = client.post("/api/ridethrough", json=body)
    assert r.status_code == 200
    data = r.json()
    assert [v["onUps"] for v in data["variants"]] == list(ridethrough.VARIANTS)
    assert data["minLoopM3"] == 0.12
    assert data["settings"]["volumeM3"] == 72.0
    assert set(data["constants"]) == set(ROOM_CONSTANTS)
    assert all(c["estimated"] for k, c in data["constants"].items()
               if k != "room_a1_allowable_c")
    notes = {client.post(f"/api/ridethrough?level={n}", json=body).json()["note"]
             for n in (1, 3, 5)}
    assert len(notes) == 3


def test_a_scenario_with_no_room_gets_the_default_room() -> None:
    bare = GUIDED.scenario.model_copy(update={"environment": Environment()})
    a = client.post("/api/ridethrough", json=bare.model_dump(by_alias=True)).json()
    b = client.post("/api/ridethrough", json=GUIDED.scenario.model_dump(by_alias=True)).json()
    assert a["variants"] == b["variants"]
    assert "room" not in a["scenario"]["environment"]


def test_the_simulate_route_is_what_it_was_for_a_scenario_with_a_room() -> None:
    bare = GUIDED.scenario.model_copy(update={"environment": Environment()})
    a = client.post("/api/simulate", json=GUIDED.scenario.model_dump(by_alias=True)).json()
    b = client.post("/api/simulate", json=bare.model_dump(by_alias=True)).json()
    assert a == b
