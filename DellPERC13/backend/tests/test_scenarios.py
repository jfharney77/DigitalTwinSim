"""The two failure scenarios: a card that does not start, replaced or
refitted. Counts come from ``engine._run``; these tests hold the claims."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.scenarios as scenarios
from app.anatomy import ANATOMY
from app.engine import simulate
from app.main import app as api
from app.scenarios import CARD_REFITTED, CARD_REPLACED, SCENARIOS, simulate_scenario
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASES = {
    CARD_REPLACED: ["charge", "armed", "write", "ack", "parity", "cut", "save",
                    "dark", "deadcard", "replace", "import", "check"],
    CARD_REFITTED: ["charge", "armed", "write", "ack", "parity", "cut", "save",
                    "dark", "deadcard", "restore", "flush", "consistent"],
}


@pytest.mark.parametrize("scenario", list(SCENARIOS))
def test_trace_invariants_and_the_ledger(scenario):
    trace = simulate_scenario(scenario)
    assert_trace_invariants(trace, TraceProfile(phases=PHASES[scenario], anatomy=ANATOMY))
    assert_deterministic(lambda: simulate_scenario(scenario))
    for s in trace:
        assert s.writes_acknowledged == (
            s.writes_on_drives + s.writes_in_cache + s.writes_in_flash
            + s.acknowledged_writes_lost
        ), s.step


@pytest.mark.parametrize("scenario", list(SCENARIOS))
def test_the_script_is_the_default_trace_through_dark(scenario):
    default = simulate()
    dark = next(i for i, s in enumerate(default) if s.phase == "dark")
    assert simulate_scenario(scenario)[: dark + 1] == default[: dark + 1]


def test_module_is_pure():
    assert_engine_is_pure(scenarios, also_ban=("random",))


def test_a_different_card_loses_what_only_the_old_one_held():
    trace = simulate_scenario(CARD_REPLACED)
    dead = next(s for s in trace if s.phase == "deadcard")
    assert dead.server_power and dead.controller_source == "none"
    assert (dead.writes_in_flash, dead.acknowledged_writes_lost) == (20_480, 0)
    end = trace[-1]
    assert (end.writes_on_drives, end.acknowledged_writes_lost) == (14_336, 20_480)
    assert (end.writes_in_cache, end.writes_in_flash) == (0, 0)


def test_the_consistency_check_brings_nothing_back():
    trace = simulate_scenario(CARD_REPLACED)
    check, before = trace[-1], trace[-2]
    assert check.phase == "check"
    assert check.writes_on_drives == before.writes_on_drives
    assert check.acknowledged_writes_lost == before.acknowledged_writes_lost


def test_the_original_card_refitted_loses_nothing():
    trace = simulate_scenario(CARD_REFITTED)
    end = trace[-1]
    assert (end.writes_on_drives, end.acknowledged_writes_lost) == (34_816, 0)
    assert all(s.acknowledged_writes_lost == 0 for s in trace)


def test_the_routes():
    client = TestClient(api)
    listed = client.get("/api/scenarios").json()
    assert [(s["id"], s["writesOnDrives"], s["acknowledgedWritesLost"]) for s in listed] == [
        (CARD_REPLACED, 14_336, 20_480),
        (CARD_REFITTED, 34_816, 0),
    ]
    for s in listed:
        body = client.get(f"/api/write?scenario={s['id']}").json()
        assert body["trace"][-1]["acknowledgedWritesLost"] == s["acknowledgedWritesLost"]
        assert body["policies"] == []
    assert client.get("/api/write?scenario=nope").status_code == 404
    for level in (1, 3, 5):
        assert client.get(f"/api/write?scenario={CARD_REPLACED}&level={level}").status_code == 200


def test_the_prose_is_written_at_three_levels():
    client = TestClient(api)
    by_level = {
        level: client.get(f"/api/write?scenario={CARD_REPLACED}&level={level}").json()
        for level in (1, 3, 5)
    }
    for i, s in enumerate(by_level[3]["trace"]):
        if s["phase"] in ("deadcard", "replace", "import", "check"):
            n, x = (by_level[v]["trace"][i]["description"] for v in (1, 5))
            assert len(n) > len(s["description"]) > len(x), s["phase"]
