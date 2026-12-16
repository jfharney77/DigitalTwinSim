"""The curve between the trace's burst and its sustained watts (DCI-173)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure

from app import turbo
from app.engine import simulate
from app.main import app

client = TestClient(app)
PROFILES = {p["id"]: p for p in client.get("/api/turbo").json()["profiles"]}


def test_pure():
    assert_engine_is_pure(turbo)


def test_the_curve_starts_and_ends_where_the_trace_does():
    for rail in ("one-rail", "two-rail"):
        for cooler in ("125", "65"):
            trace = {s.phase: s for s in simulate(cooler, rail)}
            profile = PROFILES[f"cooler-{cooler}-{rail}"]
            assert profile["sustainedW"] == trace["sustained"].cpu_watts
            assert profile["samples"][0]["powerW"] == trace["prepare"].cpu_watts


def test_one_rail_lasts_longer_at_a_lower_burst():
    changes = PROFILES["cooler-125-one-rail"]["changes"]
    assert [c["binding"] for c in changes] == ["rail", "budget"]
    assert abs(changes[1]["seconds"] - 54.7) <= 0.1


def test_the_small_cooler_hands_over_twice():
    changes = PROFILES["cooler-65-two-rail"]["changes"]
    assert [c["binding"] for c in changes] == ["turbo", "budget", "thermal"]
    assert abs(changes[2]["seconds"] - 122.2) <= 0.3
    assert PROFILES["cooler-65-two-rail"]["samples"][-1]["powerW"] < 68


def test_the_trace_peak_is_inside_the_burst():
    """Job start to peak is 18 s; the shortest burst lasts 36 s."""
    trace = {s.phase: s for s in simulate()}
    assert trace["peak"].elapsed_seconds - trace["prepare"].elapsed_seconds < 36


def test_on_the_260_watt_unit_the_chart_takes_the_supplys_ceiling():
    body = client.get("/api/turbo?supply=260").json()
    assert "not on the US configurator" in body["notes"][0]
    for p in body["profiles"]:
        assert max(s["powerW"] for s in p["samples"]) == 100
        assert p["changes"][0]["binding"] == "supply"
        assert p["sustainedW"] == (65 if p["id"].startswith("cooler-65") else 100)
    small = next(p for p in body["profiles"] if p["id"] == "cooler-65-one-rail")
    assert [c["binding"] for c in small["changes"]] == ["supply", "thermal"]
