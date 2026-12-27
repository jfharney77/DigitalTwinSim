"""The ``atime-off`` scenario: a file in daily use, on a cluster that does not
record reads, is demoted by a rule that is right about what it is told."""

from __future__ import annotations

import hashlib
import json

from fastapi.testclient import TestClient

from twinkit.testing import TraceProfile, assert_deterministic, assert_trace_invariants
from twinkit.viz import assert_viz

from app.anatomy import ANATOMY
from app.engine import COLD_DAYS, FILE_PATH, scenario_infos, simulate, target_pool
from app.leveling import registry, resolve
from app.main import app

PHASES = ["ingest", "age-flash", "policy-h", "age-hybrid", "policy-a", "recall", "steady"]
PROFILE = TraceProfile(phases=PHASES, anatomy=ANATOMY, clock="elapsed_days")
#: sha256 of the default trace without its prose, taken before this scenario
#: was built.
DEFAULT_NUMBERS_PIN = "00520ac57585a9e27f6db8cac3f80e022737a233630dc5f5968fad4afe9a7c44"
client = TestClient(app)


def off():
    return simulate(access_time_tracking=False)


def test_scenario_trace_invariants():
    assert_trace_invariants(off(), PROFILE)
    assert_deterministic(off)


def test_the_default_numbers_did_not_move():
    payload = [
        {k: v for k, v in s.model_dump().items() if k not in ("description", "label")}
        for s in simulate()
    ]
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    assert hashlib.sha256(blob.encode()).hexdigest() == DEFAULT_NUMBERS_PIN


def test_a_file_read_daily_still_reaches_the_archive():
    trace = off()
    assert all(s.true_days_since_access <= 1 for s in trace)
    assert all(s.days_since_access == s.true_days_since_access for s in trace)
    assert all(s.recorded_days_since_access == s.elapsed_days for s in trace)
    assert all(s.reads_per_day == 12 for s in trace)
    assert [s.file_pool for s in trace] == [
        "flash", "flash", "h710", "h710", "a310", "a310", "a310",
    ]


def test_the_policy_is_right_about_what_it_is_told():
    for s in off():
        assert target_pool(s.elapsed_days, s.true_days_since_access) != "a310"
        if s.phase in ("policy-h", "policy-a", "steady"):
            assert s.file_pool == target_pool(s.elapsed_days, s.recorded_days_since_access)


def test_the_move_happens_at_the_first_run_that_matches():
    moved = next(s for s in off() if s.file_pool == "a310")
    assert moved.elapsed_days == COLD_DAYS
    assert target_pool(COLD_DAYS - 1, COLD_DAYS - 1) == "h710"
    before = off()[moved.step - 1]
    assert (before.read_mbps, moved.read_mbps, moved.read_limiter) == (12_000, 8_000, "cpu")


def test_the_path_never_changes_in_either_run():
    for trace in (simulate(), off()):
        assert all(s.path_changes == 0 and s.file_path == FILE_PATH for s in trace)


def test_scenario_info_is_read_off_the_runs():
    (info,) = scenario_infos()
    assert (info.final_pool, info.final_read_mbps) == ("a310", off()[-1].read_mbps)
    assert (info.tracking_on_pool, info.tracking_on_read_mbps) == ("h710", 12_000)
    assert "assum" in info.summary.lower()


def test_scenario_prose_is_authored_and_quotes_its_numbers():
    reg = registry()
    for s in off():
        assert {1, 3, 5} <= set(reg[s.description]), s.phase
        for level in (1, 3, 5):
            assert f"{s.read_mbps:,}" in resolve(s.description, level), (s.phase, level)


def test_the_routes():
    assert [s["id"] for s in client.get("/api/scenarios").json()] == ["atime-off"]
    assert client.get("/api/namespace?scenario=nope").status_code == 404
    default = client.get("/api/namespace").json()
    assert "recordedDaysSinceAccess" not in default["trace"][0]
    for level in range(1, 6):
        body = client.get(f"/api/namespace?scenario=atime-off&level={level}").json()
        assert body["trace"][4]["recordedDaysSinceAccess"] == COLD_DAYS
        assert body["trace"][4]["trueDaysSinceAccess"] == 0
        assert_viz(body, tolerance=0)


def test_default_step_three_says_tracking_must_be_on():
    step = simulate()[3]
    for level in (1, 3, 5):
        assert "tracking" in resolve(step.description, level).lower()
