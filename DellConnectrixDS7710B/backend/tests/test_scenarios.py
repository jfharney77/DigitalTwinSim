"""The half-zoned scenario: a zone missed on fabric B stays invisible until
fabric A stops."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.engine import HOSTS, LATE_HOST, SWITCH_A, SWITCH_B, Switch, paths_up, simulate
from app.main import app
from app.scenarios import HALF_ZONED, SCENARIOS, simulate_scenario
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "boot", "login", "zoning", "io", "grow", "pod", "io2",
    "unitfail", "hostdown", "zonefix", "failover", "steady",
]
#: From the mistake until the zone is added.
FAULT = ("pod", "io2", "unitfail", "hostdown")

client = TestClient(app)


def _trace():
    return simulate_scenario(HALF_ZONED)


def _phase(name):
    return next(s for s in _trace() if s.phase == name)


def test_trace_invariants():
    assert_trace_invariants(_trace(), TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY))
    assert_deterministic(lambda: simulate_scenario(HALF_ZONED))
    assert [s.phase for s in _trace()] == PHASE_ORDER


def test_scenarios_module_is_pure():
    import app.scenarios as module

    assert_engine_is_pure(module)


def test_the_steps_before_the_mistake_are_the_default_trace():
    for ours, default in zip(_trace()[:6], simulate()[:6]):
        for name in type(default).model_fields:
            assert getattr(ours, name) == getattr(default, name), (default.step, name)


def test_zone_pairs_decide_paths():
    switches = (Switch(SWITCH_A, "A", 16, 9, True), Switch(SWITCH_B, "B", 16, 9, True))
    on_a = frozenset({(LATE_HOST, SWITCH_A)})
    assert paths_up(LATE_HOST, switches) == 2
    assert paths_up(LATE_HOST, switches, zones=on_a) == 1
    assert paths_up(LATE_HOST, switches[1:], zones=on_a) == 0
    assert paths_up(LATE_HOST, switches, zones=frozenset()) == 0


def test_hosts_without_a_path_is_one_only_while_a_is_down_and_b_unzoned():
    counts = {s.phase: s.hosts_without_a_path for s in _trace()}
    assert counts == {p: (1 if p in ("unitfail", "hostdown") else 0) for p in PHASE_ORDER}


def test_fewest_paths_is_the_only_warning_before_the_failure():
    for name in ("pod", "io2"):
        s = _phase(name)
        assert s.hosts_without_a_path == 0 and s.min_paths_per_lun == 1
        assert s.hosts_in_service == len(HOSTS) and s.switches_up == [SWITCH_A, SWITCH_B]
        assert len(s.online_ports_a) == len(s.online_ports_b) == 9
    # With A down the unzoned host has none; with the zone added everyone has one.
    fewest = {s.phase: s.min_paths_per_lun for s in _trace() if s.phase in PHASE_ORDER[6:]}
    assert fewest == {"pod": 1, "io2": 1, "unitfail": 0, "hostdown": 0,
                      "zonefix": 1, "failover": 1, "steady": 2}


def test_the_empty_cell_is_exactly_host_7_on_fabric_b():
    for s in _trace():
        if s.phase not in FAULT:
            continue
        empty = [(row.host, fabric) for row in s.path_checks
                 for fabric, cell in (("A", row.fabric_a), ("B", row.fabric_b))
                 if cell == "none"]
        assert empty == [(LATE_HOST, "B")], s.phase
    for name in ("zonefix", "failover"):
        rows = _phase(name).path_checks
        assert {(r.fabric_a, r.fabric_b) for r in rows} == {("switch-down", "path")}
    assert all((r.fabric_a, r.fabric_b) == ("path", "path") for r in _phase("steady").path_checks)


def test_path_checks_agree_with_the_counters():
    for s in _trace():
        live = [sum(c == "path" for c in (r.fabric_a, r.fabric_b)) for r in s.path_checks]
        assert sum(live[: s.hosts_in_service]) == s.paths_up, s.step


def test_the_two_zone_sets_differ_by_one_during_the_fault():
    for s in _trace():
        differ = s.zones_configured_a - s.zones_configured_b
        assert differ == (1 if s.phase in FAULT else 0), s.phase
    # The counters for zones in force: a stopped switch enforces none.
    assert [(_phase(p).zones_a, _phase(p).zones_b) for p in FAULT] == [
        (7, 6), (7, 6), (0, 6), (0, 6)]


def test_routes():
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == list(SCENARIOS)
    assert listed[0]["hostsWithoutAPathAtUnitFailure"] == 1
    body = client.get(f"/api/fabric?scenario={HALF_ZONED}").json()
    assert body["scenario"] == HALF_ZONED and len(body["trace"]) == len(PHASE_ORDER)
    assert body["trace"][7]["pathChecks"][6] == {"host": "host-7", "fabricA": "path", "fabricB": "none"}
    default = client.get("/api/fabric").json()
    assert "scenario" not in default and "pathChecks" not in default["trace"][0]
    for bad in ("nope", ""):
        assert client.get(f"/api/fabric?scenario={bad}").status_code == 404
    with pytest.raises(ValueError):
        simulate_scenario("nope")


def test_every_level_resolves():
    at = {n: client.get(f"/api/fabric?scenario={HALF_ZONED}&level={n}").json() for n in (1, 3, 5)}
    for i in range(6, len(PHASE_ORDER)):
        assert len({at[n]["trace"][i]["description"] for n in at}) == 3, i
    assert at[1]["intro"] != at[5]["intro"]
