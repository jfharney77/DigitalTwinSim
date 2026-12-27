"""The /api/sun answer: it reports the engine's readings, and its captions
follow the reading level."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.leveling import LEVELS
from app.main import app

client = TestClient(app)


def get(query: str = "") -> dict:
    r = client.get(f"/api/sun{query}")
    assert r.status_code == 200, r.text
    return r.json()


@pytest.mark.parametrize("policy", ["screen-first", "clock-first"])
def test_default_answer_is_the_as_held_face_in_clear_sun(policy):
    body = get(f"?policy={policy}")
    assert body["directWm2"] == 1000 and body["policy"] == policy
    assert body["reading"]["angleDeg"] == 60.0
    assert [r["angleDeg"] for r in body["sweep"]] == list(range(81))
    assert body["reading"]["limit"] == "skin"


def test_square_on_answer_says_over_the_limit():
    r = get("?angle=0")["reading"]
    assert r["overLimit"] is True and r["limit"] == "over-limit"
    assert round(r["shellC"], 1) == 53.6


def test_bad_requests_are_refused():
    assert client.get("/api/sun?angle=81").status_code == 422
    assert client.get("/api/sun?angle=-1").status_code == 422
    assert client.get("/api/sun?policy=brightest").status_code == 404


def test_captions_differ_by_level_and_say_what_is_left_out():
    bodies = {level: get(f"?level={level}") for level in LEVELS}
    for key in ("summary", "note"):
        assert len({bodies[1][key], bodies[3][key], bodies[5][key]}) == 3
    for zone in ("over", "skin", "free"):
        assert len(bodies[1]["zones"][zone]) > len(bodies[5]["zones"][zone])
    assert "larger" in bodies[3]["note"]


def test_the_weaker_sun_releases_at_about_32_degrees():
    body = get("?direct=500")
    assert 30 < body["releaseAngleDeg"] < 34
    assert body["asHeldAngleDeg"] == 0 and body["floorsAngleDeg"] == 0
