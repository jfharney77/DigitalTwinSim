"""The shared-part scenario (TI-093): a supply is swapped hot and costs no
server; the power distribution board is swapped cold and costs all four."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import scenarios as scenarios_module
from app.anatomy import ANATOMY
from app.engine import PSU_WATTS, count_down, simulate
from app.leveling import LEVELS, leveled
from app.main import app
from app.models import ScenarioPowerOnResponse
from app.scenarios import INTROS, SCENARIO_ROWS, SHARED_PART
from app.viz import SCENARIO_VIZ
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASES = [
    "running", "supply-fault", "supply-restored", "board-fault",
    "board-service", "board-restored", "standby", "staggered", "steady",
]
PROFILE = TraceProfile(phases=PHASES, anatomy=ANATOMY)
SOURCES = json.loads((Path(__file__).resolve().parents[2] / "sources.json").read_text())
client = TestClient(app)


def run():
    return simulate(SHARED_PART)


def step(phase):
    return next(s for s in run() if s.phase == phase)


def test_the_scenario_is_a_legal_deterministic_trace():
    assert_trace_invariants(run(), PROFILE)
    assert_deterministic(run)
    assert_engine_is_pure(scenarios_module)


def test_every_named_region_exists():
    known = {r.id for r in ANATOMY.regions}
    for s in run():
        assert set(s.active_regions) | set(s.failed_regions) <= known, s.step
        assert not set(s.active_regions) & set(s.failed_regions), s.step


def test_a_supply_failure_changes_no_sled():
    running = next(s for s in simulate() if s.phase == "running")
    for phase in ("running", "supply-fault", "supply-restored"):
        s = step(phase)
        assert s.sleds_in_os == 4, phase
        assert s.sled_watts == running.sled_watts, phase
        assert s.power_watts == running.power_watts == 1034, phase
        assert s.servers_down_for_one_repair == 0, phase
    fault = step("supply-fault")
    assert fault.psus_online == 1 and fault.failed_regions == ["psu-1"]
    assert fault.power_watts <= PSU_WATTS


def test_a_board_failure_takes_all_four():
    for phase in ("board-fault", "board-service", "board-restored"):
        s = step(phase)
        assert s.sleds_in_os == 0 and s.bmcs_up == 0, phase
        assert s.power_watts == 0 and s.psus_online == 0, phase
        assert s.servers_down_for_one_repair == 4, phase
    assert step("board-fault").failed_regions == ["power-dist"]
    assert step("steady").sleds_in_os == 4
    assert step("steady").servers_down_for_one_repair == 4


def test_the_counter_is_computed_from_the_sled_phases():
    assert count_down(["os"] * 4) == 0
    assert count_down(["os", "post", "off", "os"]) == 2
    trace = run()
    for repair_phase, after in (("supply-fault", 0), ("board-fault", 4)):
        s = step(repair_phase)
        assert max(count_down(s.sled_phases), 0) == after == s.servers_down_for_one_repair
    for s in trace:
        assert s.servers_down_for_one_repair >= count_down(s.sled_phases), s.step


def test_the_two_hero_counters_stay_zero():
    for s in run():
        assert s.shared_beyond_plant == 0 and s.neighbours_disturbed == 0, s.step


def test_wall_power_is_the_four_sleds_plus_the_plant():
    for s in run():
        assert s.power_watts == sum(s.sled_watts) + s.plant_watts, s.step


def test_the_boots_are_staggered_again():
    assert step("staggered").sled_phases == ["os", "post", "post", "standby"]


def test_the_default_trace_carries_no_scenario_field():
    body = client.get("/api/poweron").json()
    for state in body["trace"]:
        assert "failedRegions" not in state
        assert "serversDownForOneRepair" not in state


def test_the_routes():
    listed = client.get("/api/scenarios").json()
    assert [(s["id"], s["serversDownForOneRepair"]) for s in listed] == [(SHARED_PART, 4)]
    body = client.get(f"/api/poweron?scenario={SHARED_PART}").json()
    assert [s["serversDownForOneRepair"] for s in body["trace"]] == [0, 0, 0, 4, 4, 4, 4, 4, 4]
    assert body["trace"][1]["failedRegions"] == ["psu-1"]
    assert client.get("/api/poweron?scenario=no-such").status_code == 404
    with pytest.raises(KeyError):
        simulate("no-such")


def test_the_scenario_charts_read_real_fields_and_no_durations():
    viz = SCENARIO_VIZ[SHARED_PART]
    trace = run()
    assert viz.timeline is None
    for chart in viz.charts:
        dumped = trace[0].model_dump(by_alias=True)
        assert set(chart.fields) <= set(dumped), chart.fields
    for row in viz.ledgers[0].rows:
        if row.values is not None:
            assert len(row.values) == len(trace)


def test_every_step_is_leveled():
    response = ScenarioPowerOnResponse(trace=run(), intro=INTROS[SHARED_PART][1])
    base = response.model_dump()["trace"]
    for level in LEVELS:
        out = leveled(response, level)
        assert out.trace[3].servers_down_for_one_repair == 4
        if level != 3:
            for a, b in zip(base, out.model_dump()["trace"]):
                assert a["description"] != b["description"], (level, a["step"])
            assert out.intro != response.intro


#: Each "hot swap" or "power off first" claim the scenario makes, and the line
#: of sources.json that carries it.
SERVICE_CLAIMS = {
    "a supply is hot-swappable": "\"hot-swappable PSU\"",
    "the fans are not hot swappable": "Fan modules are not hot swappable",
    "the board comes out with the system off": "discharge after you power off the system",
}


@pytest.mark.parametrize("claim,line", SERVICE_CLAIMS.items())
def test_each_service_claim_is_tied_to_a_source_line(claim, line):
    assert any(line in s for entry in SOURCES for s in entry["supports"]), claim


def test_no_text_calls_the_fans_hot_swappable():
    paths = ("/api/anatomy", "/api/catalog", "/api/tour", "/api/usecases",
             "/api/poweron", f"/api/poweron?scenario={SHARED_PART}")
    for path in paths:
        for level in LEVELS:
            joiner = "&" if "?" in path else "?"
            text = client.get(f"{path}{joiner}level={level}").text.lower()
            assert "hot-swap fan" not in text, (path, level)
            assert "hot swappable fan" not in text, (path, level)


def test_a_board_fault_is_labelled_an_assumption():
    assert SCENARIO_ROWS[SHARED_PART]()[3]["phase"] == "board-fault"
    assert "assumption" in step("board-fault").description
