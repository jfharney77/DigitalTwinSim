"""Fault finding from the dark-port count (TI-067): the decision table and the
five branches of the one-port-dark scenario."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.diagnosis import (
    CAUSE_IDS,
    CAUSES,
    CPO_STEPS,
    PLUGGABLE_STEPS,
    candidates,
    decision_table,
    ports_per_engine,
)
from app.engine import LANES_PER_ENGINE, PORTS, lanes_per_port, ports_per_els, ports_per_osa
from app.main import app
from app.scenarios import (
    ONE_PORT_DARK,
    ONE_PORT_DARK_PHASES,
    T_FAULT,
    simulate_one_port_dark,
)
from twinkit.testing import TraceProfile, assert_deterministic, assert_trace_invariants

client = TestClient(app)
TRACES = {c: simulate_one_port_dark(c) for c in CAUSE_IDS}
INSIDE = {r.id for r in ANATOMY.regions
          if r.kind in ("asic", "engine", "package", "cooling", "ghost")}


def test_the_table_counts_come_from_the_engine():
    assert ports_per_engine() == LANES_PER_ENGINE // lanes_per_port()
    assert [r.ports_down for r in decision_table()] == [
        1, ports_per_engine(), ports_per_osa(), ports_per_els()]
    assert [ports_per_engine(), ports_per_osa(), ports_per_els()] == [2, 6, 8]
    assert "one optical engine" in candidates(2)
    assert candidates(6) == ["one optical sub-assembly"]
    assert candidates(8) == ["one laser module"]
    assert candidates(3) == []


@pytest.mark.parametrize("cause", CAUSE_IDS)
def test_each_branch_is_a_trace(cause):
    trace = TRACES[cause]
    phases = [p for p in ONE_PORT_DARK_PHASES if p in {s.phase for s in trace}]
    assert_trace_invariants(trace, TraceProfile(phases=phases, anatomy=ANATOMY))
    assert_deterministic(lambda: simulate_one_port_dark(cause))
    for s in trace:
        assert s.ports_up + s.ports_down == PORTS
        assert len(s.dark_ports) + len(s.crossed_ports) == s.ports_down
        assert s.pluggable_transceivers == 0
        assert not set(s.active_regions) & INSIDE, "the procedure never opens the box"
        assert s.slot_empty_minutes <= 30
    lost = 0
    for prev, s in zip(trace, trace[1:]):
        lost += prev.ports_down * (
            (s.elapsed_seconds - max(prev.elapsed_seconds, T_FAULT)) // 60)
        assert s.port_minutes_lost == lost


def test_the_branches_agree_until_an_observation_differs():
    """The cause is hidden: identical observations read identically."""
    first = TRACES["connector"][:2]
    assert all(t[:2] == first for t in TRACES.values())
    stays = [TRACES[c][2] for c in CAUSE_IDS if c != "connector"]
    assert all(s == stays[0] for s in stays)
    assert TRACES["fibre"][3] == TRACES["far-end"][3]
    words = lambda s: (s.label, s.description)
    assert words(TRACES["laser"][3]) == words(TRACES["engine"][3])
    assert words(TRACES["laser"][4]) == words(TRACES["engine"][4])
    assert words(TRACES["laser"][5]) == words(TRACES["engine"][5])


def test_a_connector_fault_is_fixed_with_no_part_and_one_port():
    trace = TRACES["connector"]
    assert max(s.ports_down for s in trace) == 1
    assert trace[-1].ports_down == 0
    assert not any(s.phase == "moduleswap" for s in trace)
    assert CAUSES[0].part_replaced == "nothing"


@pytest.mark.parametrize("cause", ["connector", "fibre", "far-end", "laser"])
def test_repairable_causes_end_with_every_port_up(cause):
    assert TRACES[cause][-1].ports_up == PORTS
    assert cause.replace("-", " ") in TRACES[cause][-1].label


def test_an_engine_fault_is_not_repaired():
    end = TRACES["engine"][-1]
    assert end.ports_down == 1 and end.crossed_ports and not end.repair_at_faceplate
    assert "not separable further" in end.label
    assert "No field repair is documented".lower()[:15] in end.description.lower()


def test_the_listed_sequences_match_the_traces():
    for cause in CAUSE_IDS:
        assert len(CPO_STEPS[cause]) == len(TRACES[cause]) - 1, cause  # not "steady"


def test_the_pluggable_sequence_is_never_longer():
    for cause in CAUSE_IDS:
        extra = len(CPO_STEPS[cause]) - len(PLUGGABLE_STEPS[cause])
        assert extra == (2 if cause in ("laser", "engine") else 0), cause


def test_the_endpoints():
    plain = client.get(f"/api/lightpath?scenario={ONE_PORT_DARK}").json()
    named = client.get(f"/api/lightpath?scenario={ONE_PORT_DARK}&cause=connector").json()
    assert plain == named and plain["scenario"] == ONE_PORT_DARK
    engine = client.get(f"/api/lightpath?scenario={ONE_PORT_DARK}&cause=engine").json()
    assert engine["trace"][-1]["crossedPorts"]
    assert client.get(f"/api/lightpath?scenario={ONE_PORT_DARK}&cause=gremlins").status_code == 404
    assert client.get("/api/lightpath?cause=laser").status_code == 404
    body = client.get("/api/diagnosis").json()
    assert [c["id"] for c in body["causes"]] == CAUSE_IDS
    assert body["sources"] and body["notes"]


def test_the_prose_is_leveled():
    for cause in CAUSE_IDS:
        by = {n: client.get(
            f"/api/lightpath?scenario={ONE_PORT_DARK}&cause={cause}&level={n}"
        ).json()["trace"] for n in (1, 3, 5)}
        for a, b, c in zip(by[1], by[3], by[5]):
            assert len({a["description"], b["description"], c["description"]}) == 3, (cause, a["step"])
            assert len(a["description"]) > len(c["description"])
    one, five = (client.get(f"/api/diagnosis?level={n}").json() for n in (1, 5))
    assert len(one["summary"]) > len(five["summary"]) and one["notes"] != five["notes"]
