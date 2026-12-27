"""DCI-173 in the 1U box: additive to the session trace."""

from __future__ import annotations

from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure

from app import turbo
from app.engine import PSU_WATTS, simulate
from app.main import app

client = TestClient(app)


def profiles(query=""):
    return {p["id"]: p for p in client.get(f"/api/turbo{query}").json()["profiles"]}


def test_pure():
    assert_engine_is_pure(turbo)


def test_turbo_then_the_rating_the_trace_uses():
    long_job = profiles()["long-job"]
    assert [c["binding"] for c in long_job["changes"]] == ["turbo", "budget"]
    assert abs(long_job["changes"][1]["seconds"] - 36.5) <= 0.1
    assert long_job["sustainedW"] == 125
    assert long_job["samples"][-1]["powerW"] == 125


def test_a_pause_gives_back_only_part_of_the_turbo():
    changes = profiles()["build-and-test"]["changes"]
    start = next(c for c in changes if c["seconds"] >= 90 and c["binding"] == "turbo")
    end = next(c for c in changes if c["seconds"] > start["seconds"] and c["binding"] == "budget")
    assert abs((end["seconds"] - start["seconds"]) - 18.1) <= 0.2


def test_cooler_air_lowers_the_temperature_and_not_the_watts():
    warm, cool = profiles("?inlet=35")["long-job"], profiles("?inlet=22")["long-job"]
    assert cool["sustainedW"] == warm["sustainedW"]
    assert cool["samples"][-1]["junctionC"] < warm["samples"][-1]["junctionC"]


def test_one_supply_still_carries_the_burst():
    assert max(s.rack_watts for s in simulate()) + 125 <= PSU_WATTS


def test_every_input_names_its_source():
    for p in profiles().values():
        assert all(row["source"] for row in p["parameters"])
