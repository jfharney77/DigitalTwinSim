"""TI-028: a boost tuned for one hold time, held for another."""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure

from app import overdrive as od
from app.engine import ALL_FRAMES, SCAN_TICKS, TICKS_PER_MS, TICKS_PER_SECOND, simulate
from app.main import app

TUNED = SCAN_TICKS / TICKS_PER_MS
A, B = od.TRANSITIONS["mid"]


def test_the_drive_lands_on_target_at_the_hold_it_was_tuned_for():
    drive = od.drive_for(A, B, TUNED, 3.0)
    # By hand: 1 / (1 - e^(-2.7778/3)) = 1.6578 times the step above L0.
    assert drive == pytest.approx(A + (B - A) / (1 - math.exp(-TUNED / 3)))
    assert drive == pytest.approx(0.6640, abs=5e-4)
    assert od.error_percent(A, B, drive, TUNED, 3.0) == pytest.approx(0, abs=1e-9)


def test_fixed_overshoot_grows_with_the_hold():
    drive = od.drive_for(A, B, TUNED, 3.0)
    errors = [
        od.error_percent(A, B, drive, 1000 / hz, 3.0)
        for hz in (360, 300, 240, 180, 144, 120, 90, 60, 48)
    ]
    assert all(b > a for a, b in zip(errors, errors[1:]))
    assert 60 < errors[-1] < 70
    assert errors[-1] == pytest.approx(65.7, abs=0.5)


def test_variable_errs_only_where_the_hold_changes():
    steady = od.policy_run("variable", [800] * 12)
    assert {r.error_percent for r in steady.frames[1:]} == {0.0}
    run = od.policy_run("variable", [800] * 6 + [1200] * 6)
    wrong = [r.index for r in run.frames[1:] if r.error_percent != 0]
    assert wrong == [5]  # the scan before the first long hold, and only it
    for r in od.policy_run("variable", ALL_FRAMES).frames:
        assert (r.error_percent == 0) == (r.hold_ms == r.expected_hold_ms)


def test_fixed_has_no_error_at_the_tuned_hold():
    run = od.policy_run("fixed", [200] * 8)
    assert {r.error_percent for r in run.frames} == {0.0}


def test_a_clipped_drive_falls_short_at_short_holds():
    run = od.policy_run("fixed", [200, 200, 1500, 1500], transition="full")
    assert all(r.clipped and r.drive == 1.0 for r in run.frames)
    short, long = run.frames[0], run.frames[-1]
    assert short.error_percent == pytest.approx(-100 * math.exp(-TUNED / 3), abs=0.01)
    assert short.error_percent < long.error_percent <= 0


def test_the_holds_are_the_presentations_own_scan_gaps():
    gaps = od.scan_gaps(ALL_FRAMES)
    assert len(gaps) == len(ALL_FRAMES) and gaps[-1][1] is None
    # Each gap after a scan is the gap before some later scan, and none is
    # outside the panel's range.
    assert all(SCAN_TICKS <= g <= TICKS_PER_SECOND // 48 for g, _ in gaps)


def test_the_endpoint_leaves_the_trace_alone():
    client = TestClient(app)
    before = client.get("/api/frames").json()
    body = client.get("/api/overdrive").json()
    assert [p["policy"] for p in body["policies"]] == list(od.POLICIES)
    assert all(len(p["frames"]) == len(ALL_FRAMES) - 1 for p in body["policies"])
    worst = {p["policy"]: p["worstPercent"] for p in body["policies"]}
    assert worst["off"] < 0 < worst["fixed"]
    one = client.get("/api/overdrive?policy=fixed&tau_ms=5&transition=full").json()
    assert [p["policy"] for p in one["policies"]] == ["fixed"] and one["tauMs"] == 5
    for scenario in ("below-the-floor", "blur-cliff"):
        assert client.get(f"/api/overdrive?scenario={scenario}").status_code == 200
    assert client.get("/api/overdrive?scenario=nope").status_code == 404
    assert client.get("/api/overdrive?policy=nope").status_code == 422
    assert client.get("/api/overdrive?tau_ms=0").status_code == 422
    assert client.get("/api/frames").json() == before
    assert simulate() == simulate()


def test_the_copy_is_labelled_and_the_module_is_pure():
    assert_engine_is_pure(od, also_ban=("random",))
    client = TestClient(app)
    for level in range(1, 6):
        body = client.get(f"/api/overdrive?level={level}").json()
        assert body["note"] and body["limits"]
    assert "estimate" in client.get("/api/overdrive").json()["note"]
