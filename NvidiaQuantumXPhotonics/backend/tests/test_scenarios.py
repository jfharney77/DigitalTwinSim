"""The laser-source-fails scenario (app/scenarios.py), in the house style:
full-trace assertions, and the HTTP layer only for the endpoint contract.

The happy path shows a laser module failing in one step. This trace plays the
failure out. What must hold because it happened: the repair is at the
faceplate and never inside the chassis, and the affected ports are counted.
"""

from __future__ import annotations

import hashlib
import json

import pytest
from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.engine import (
    CPO_PATH,
    ELS_MODULES,
    ORIGINAL_STEPS,
    LASERS_PER_ELS,
    PLUGGABLE_PATH,
    PORTS,
    lasers,
    FAILED_ELS,
    ports_lost,
    ports_of,
    simulate,
)
from app.main import app
from app.scenarios import (
    FACEPLATE_SIDE,
    HEALTHY,
    HEALTHY_PHASES,
    LASER_SOURCE_FAILS,
    LASER_SOURCE_FAILS_PHASES,
    ONE_PORT_DARK,
    SCENARIOS,
    SLOT_EMPTY_LIMIT_MINUTES,
    T_FAULT,
    T_RELIT,
    simulate_laser_source_fails,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=LASER_SOURCE_FAILS_PHASES, anatomy=ANATOMY)

# The fields LightState had before the scenario existed, and the sha256 of
# the happy-path trace over exactly those fields, taken before scenarios.py
# was written and before models.py or engine.py were touched. Editing the
# happy path's prose or numbers on purpose means updating this on purpose.
ORIGINAL_FIELDS = [
    "activeRegions", "cfElectricalLossDb", "cfLasersLit", "cfOpticsWatts",
    "cfPluggableTransceivers", "cfPortsDown", "cycleCost", "description",
    "elapsedSeconds", "electricalLossDb", "label", "lasersLit", "opticsWatts",
    "phase", "pluggableTransceivers", "portsDown", "portsUp",
    "repairAtFaceplate", "step",
]
HEALTHY_SHA256 = "9b51d83a97371302ef0ee5dd6d90af163c4bf9fcb8180d7c5dbc2cc24b292ccc"
SCENARIO_FIELDS = {
    "failedEls": None,
    "slotEmptyMinutes": 0,
    "portMinutesLost": 0,
}
# What the package and the liquid loop are called on the map. The scenario
# must never light them: that would be a repair inside the chassis.
# DCI-126: the drawing fields. They are empty except on the two fault steps,
# where they name the marks the map draws.
DRAWING_FIELDS = {
    "failedOsa": None,
    "darkPorts": [],
    "crossedPorts": [],
}
# DCI-130: the resiliency model's result, None except on its own step.
RESILIENCY_FIELDS = {
    "resiliency": None,
}
INSIDE_THE_CHASSIS = {
    r.id for r in ANATOMY.regions
    if r.kind in ("asic", "engine", "package", "cooling", "ghost")
}

client = TestClient(app)


@pytest.fixture(scope="module")
def trace():
    return simulate_laser_source_fails()


def _down(trace):
    return [s for s in trace if s.ports_down > 0]


# --- the shared invariants ---------------------------------------------------


def test_trace_invariants(trace):
    assert_trace_invariants(trace, PROFILE)
    assert_deterministic(simulate_laser_source_fails)


def test_the_scenario_module_is_as_pure_as_the_engine():
    import app.scenarios as scenarios_module

    assert_engine_is_pure(scenarios_module)


# --- the happy path is untouched ----------------------------------------------


def test_the_happy_path_is_byte_identical_to_before():
    """The scenario extended LightState additively. Over the fields that
    existed before, the happy path must hash to what it hashed to then.

    DCI-130 appended one step, ``resiliency``, after the eleven that existed
    then. The hash is unchanged and is taken over those eleven; the appended
    step is the only other one and is pinned in test_availability.py."""
    trace = simulate()
    assert [s.phase for s in trace[ORIGINAL_STEPS:]] == ["resiliency"]
    dumped = [s.model_dump(by_alias=True) for s in trace[:ORIGINAL_STEPS]]
    original = [{k: d[k] for k in ORIGINAL_FIELDS} for d in dumped]
    blob = json.dumps(original, sort_keys=True, ensure_ascii=False)
    assert hashlib.sha256(blob.encode()).hexdigest() == HEALTHY_SHA256


def test_the_happy_path_never_touches_the_scenario_fields():
    """Every added field sits at its nothing-is-wrong default on every happy
    step, and nothing was added beyond the declared set."""
    for s in simulate():
        d = s.model_dump(by_alias=True)
        assert set(d) == (
            set(ORIGINAL_FIELDS) | set(SCENARIO_FIELDS) | set(DRAWING_FIELDS)
            | set(RESILIENCY_FIELDS)
        )
        # DCI-130: the model's result rides on its own step and no other.
        for field, default in RESILIENCY_FIELDS.items():
            assert (d[field] == default) == (s.phase != "resiliency"), s.step
        for field, default in SCENARIO_FIELDS.items():
            assert d[field] == default, f"step {s.step}: {field} = {d[field]!r}"
        # The drawing fields are empty wherever no port is down.
        if s.ports_down == 0:
            for field, default in DRAWING_FIELDS.items():
                assert d[field] == default, f"step {s.step}: {field}"


def test_the_scenario_darkens_the_failed_modules_own_ports(trace):
    """DCI-126: while the module is dark the map's dark ticks are that
    module's block, nothing is crossed (the repair is at the faceplate) and
    no sub-assembly is marked."""
    for s in trace:
        assert len(s.dark_ports) == s.ports_down, s.step
        assert s.crossed_ports == [] and s.failed_osa is None, s.step
        if s.failed_els is not None:
            assert s.dark_ports == ports_of("els", s.failed_els - 1), s.step


def test_the_default_request_is_the_happy_path():
    plain = client.get("/api/lightpath").json()
    named = client.get(f"/api/lightpath?scenario={HEALTHY}").json()
    assert plain == named
    assert plain["scenario"] == HEALTHY
    assert [s["phase"] for s in plain["trace"]] == HEALTHY_PHASES


# --- what must hold because the failure happened -------------------------------


def test_the_repair_is_at_the_faceplate_on_every_step(trace):
    """THE point. No step of the repair needs the chassis open."""
    for s in trace:
        assert s.repair_at_faceplate is True, f"step {s.step} ({s.phase})"


def test_no_step_reaches_inside_the_chassis(trace):
    """The map agrees with the flag: nothing on the ASIC package and not the
    liquid loop is ever lit, only the faceplate side."""
    for s in trace:
        lit = set(s.active_regions)
        assert not lit & INSIDE_THE_CHASSIS, f"step {s.step}: {lit}"
        assert lit <= set(FACEPLATE_SIDE)
        assert "els-bank" in lit


def test_the_affected_ports_are_counted(trace):
    """Eight ports, by the engine's own arithmetic on NVIDIA's mapping, on
    every step from the fault until the links retrain; none otherwise."""
    expected = ports_lost(CPO_PATH, "els")
    assert expected == 8
    for s in trace:
        failed = T_FAULT <= s.elapsed_seconds < T_RELIT
        assert s.ports_down == (expected if failed else 0), s.step
        assert s.ports_up + s.ports_down == PORTS, s.step
    assert [s.phase for s in _down(trace)] == LASER_SOURCE_FAILS_PHASES[1:7]


def test_exactly_one_module_of_lasers_is_dark_while_the_ports_are(trace):
    for s in trace:
        dark = lasers() - s.lasers_lit
        assert dark == (LASERS_PER_ELS if s.ports_down else 0), s.step
        assert (s.failed_els is not None) == (s.ports_down > 0), s.step
    assert 1 <= FAILED_ELS <= ELS_MODULES
    assert {s.failed_els for s in _down(trace)} == {FAILED_ELS}


def test_the_outage_ledger_is_ports_down_times_minutes_down(trace):
    """port_minutes_lost is rebuilt here from the clock and the port count,
    step by step, and must match; it never falls and it stops at the retrain."""
    running = 0
    for prev, s in zip(trace, trace[1:]):
        minutes = (s.elapsed_seconds - prev.elapsed_seconds) // 60
        running += prev.ports_down * minutes
        assert s.port_minutes_lost == running, f"step {s.step}"
        assert s.port_minutes_lost >= prev.port_minutes_lost
    assert trace[0].port_minutes_lost == 0
    assert trace[-1].port_minutes_lost == 8 * (T_RELIT - T_FAULT) // 60 == 2136


def test_the_slot_is_never_empty_past_the_manuals_limit(trace):
    assert SLOT_EMPTY_LIMIT_MINUTES == 30
    for prev, s in zip(trace, trace[1:]):
        assert s.slot_empty_minutes <= SLOT_EMPTY_LIMIT_MINUTES
        assert s.slot_empty_minutes >= prev.slot_empty_minutes
    by_phase = {s.phase: s for s in trace}
    assert by_phase["extract"].slot_empty_minutes == 0
    assert by_phase["seat"].slot_empty_minutes == 15
    assert by_phase["restored"].slot_empty_minutes == 15


def test_the_hero_counter_survives_the_failure(trace):
    """The twin's own invariant: no pluggable transceiver, on any step."""
    for s in trace:
        assert s.pluggable_transceivers == 0
        assert s.cf_pluggable_transceivers == 72


def test_the_pluggable_build_loses_two_ports_to_the_same_fault(trace):
    """Blast radius, from the engine's functions: the same eight lasers are
    one twin-port module there."""
    expected = ports_lost(PLUGGABLE_PATH, "els")
    assert expected == 2
    for s in trace:
        assert s.cf_ports_down == (expected if s.ports_down else 0)
        assert 576 - s.cf_lasers_lit == (LASERS_PER_ELS if s.ports_down else 0)


def test_the_wait_for_service_is_the_longest_stage(trace):
    longest = max(trace, key=lambda s: s.cycle_cost)
    assert longest.phase == "servicecall"


def test_the_trace_ends_as_it_began(trace):
    first, last = trace[0], trace[-1]
    for field in ("ports_up", "lasers_lit", "optics_watts", "ports_down"):
        assert getattr(first, field) == getattr(last, field), field
    assert last.ports_up == PORTS


# --- the endpoints -----------------------------------------------------------


def test_scenarios_endpoint_lists_the_happy_path_first():
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == [
        HEALTHY, LASER_SOURCE_FAILS, ONE_PORT_DARK, "thermal"]
    failure = listed[1]
    assert failure["phases"] == LASER_SOURCE_FAILS_PHASES
    assert failure["sources"], "a failure scenario must cite its sources"
    for src in failure["sources"]:
        assert src["url"].startswith("https://networking-docs.nvidia.com/")
    assert len(SCENARIOS) == 4


def test_the_scenario_trace_is_served(trace):
    body = client.get(f"/api/lightpath?scenario={LASER_SOURCE_FAILS}").json()
    assert body["scenario"] == LASER_SOURCE_FAILS
    assert [s["phase"] for s in body["trace"]] == LASER_SOURCE_FAILS_PHASES
    assert body["trace"][3]["portsDown"] == 8
    assert body["trace"][-1]["portMinutesLost"] == 2136
    assert body["intro"] != client.get("/api/lightpath").json()["intro"]


def test_an_unknown_scenario_is_a_404():
    r = client.get("/api/lightpath?scenario=no-such-thing")
    assert r.status_code == 404
    assert "/api/scenarios" in r.json()["detail"]


def test_the_scenario_copy_says_what_is_the_twins_reading():
    """The scenario must say, in its own copy at every level, that part of
    it is not documented behaviour."""
    for level in (1, 3, 5):
        listed = client.get(f"/api/scenarios?level={level}").json()
        intro = listed[1]["intro"].lower()
        assert "manual" in intro and "twin" in intro, level


def test_the_scenario_prose_is_leveled(trace):
    by_level = {
        level: client.get(
            f"/api/lightpath?scenario={LASER_SOURCE_FAILS}&level={level}"
        ).json()["trace"]
        for level in (1, 3, 5)
    }
    for i in range(len(trace)):
        novice, standard, expert = (by_level[k][i]["description"] for k in (1, 3, 5))
        assert len({novice, standard, expert}) == 3, i
        assert len(novice) > len(expert), i
        # Numbers are the same at every level.
        assert by_level[1][i]["portsDown"] == by_level[5][i]["portsDown"]
