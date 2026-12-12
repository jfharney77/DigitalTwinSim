"""DCI-173 on this tower: the shared model, additive to the power trace."""

from __future__ import annotations

from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure

from app import turbo
from app.engine import CPU_PEAK_W, simulate
from app.main import app

client = TestClient(app)


def profiles(mode):
    return {p["id"]: p for p in client.get(f"/api/turbo?mode={mode}").json()["profiles"]}


def test_pure():
    assert_engine_is_pure(turbo)


def test_the_default_is_the_flat_figure_the_trace_uses():
    body = client.get("/api/turbo").json()
    assert body["mode"] == "fixed"
    (flat,) = body["profiles"]
    assert {s["powerW"] for s in flat["samples"]} == {CPU_PEAK_W}
    assert max(s.cpu_watts for s in simulate()) == CPU_PEAK_W


def test_budget_mode_draws_two_minutes():
    got = profiles("budget")
    dell, intel = got["dell-unlimited"], got["intel-pl1"]
    assert dell["samples"][-1]["seconds"] == 120
    assert {s["binding"] for s in dell["samples"]} == {"turbo"}
    assert dell["sustainedW"] == 250
    assert [c["binding"] for c in intel["changes"]] == ["turbo", "budget"]
    assert abs(intel["changes"][1]["seconds"] - 36.5) <= 0.1
    assert intel["sustainedW"] == 125


def test_every_input_names_its_source():
    for mode in turbo.MODES:
        for p in profiles(mode).values():
            assert p["parameters"] and all(row["source"] for row in p["parameters"])


def test_an_unknown_mode_is_refused():
    assert client.get("/api/turbo?mode=magic").status_code == 422
