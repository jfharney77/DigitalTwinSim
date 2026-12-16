"""The room grid (TI-099): all 88 builds against a room and an altitude."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.rules import CONFIGS, MAX_ALTITUDE_M, TDPS, build_ceiling_c, lit_up_to_m, orderable

client = TestClient(app)

ALTITUDES = (0, 900, 1600, 2400, 3048)
ROOMS = (5, 20, 25, 28, 30, 31.5, 32, 35, 36, 40, 45, 46, 50)
STARRED = {("4x35", 225), ("4x35-rear", 225)}


def count(room, altitude):
    return sum(c.lit for c in orderable(room, altitude))


@pytest.mark.parametrize("room, want", [
    (25, [86, 86, 86, 86, 77]),
    (30, [86, 86, 77, 77, 0]),
    (32, [77, 77, 77, 2, 0]),
    (35, [77, 77, 20, 0, 0]),
])
def test_the_counts(room, want):
    assert [count(room, h) for h in ALTITUDES] == want


def test_the_count_never_rises_with_room_or_altitude():
    heights = range(0, MAX_ALTITUDE_M + 1, 100)
    table = [[count(room, h) for h in list(heights) + [MAX_ALTITUDE_M]] for room in ROOMS]
    for row in table:
        assert row == sorted(row, reverse=True)
    for column in zip(*table):
        assert list(column) == sorted(column, reverse=True)


@pytest.mark.parametrize("altitude", ALTITUDES + (1234, 3000, 3043))
def test_every_cell_is_build_ceiling_c(altitude):
    cells = orderable(35, altitude)
    assert [(c.config, c.tdp) for c in cells] == [(c.id, t) for c in CONFIGS for t in TDPS]
    assert len(cells) == 88
    for c in cells:
        got = build_ceiling_c(c.config, c.tdp, altitude)
        if got is None:
            assert not c.supported and c.ceiling_c is None and c.margin_c is None
        else:
            assert (c.ceiling_c, c.limit_class) == got
            assert c.margin_c == pytest.approx(got[0] - 35)


def test_the_starred_cells_are_dark_at_every_input():
    for room in ROOMS:
        for h in ALTITUDES:
            cells = orderable(room, h)
            assert {(c.config, c.tdp) for c in cells if not c.supported} == STARRED
            assert not any(c.lit for c in cells if not c.supported)


@pytest.mark.parametrize("room", ROOMS)
def test_the_drop_out_altitude_is_the_last_lit_metre(room):
    for c in CONFIGS:
        for t in TDPS:
            if (c.id, t) in STARRED:
                continue
            last = lit_up_to_m(c.id, t, room)
            reaches = lambda h: build_ceiling_c(c.id, t, h)[0] >= room - 1e-9  # noqa: E731
            if last is None:
                assert not reaches(0)
                continue
            assert reaches(last)
            assert last == MAX_ALTITUDE_M or not reaches(last + 1)


def test_the_route_answers_get_and_post_identically():
    for level in (1, 3, 5):
        got = client.get(f"/api/orderable?level={level}&room=30&altitude=2400")
        posted = client.post(f"/api/orderable?level={level}", json={"room": 30, "altitude": 2400})
        assert got.status_code == posted.status_code == 200
        assert got.json() == posted.json()
    body = client.get("/api/orderable").json()
    assert (body["roomC"], body["altitudeM"], body["count"], body["total"], body["supported"]) == (35, 1600, 20, 88, 86)
    assert "summarised" in body["sourceNote"]


@pytest.mark.parametrize("body", [{"room": 4}, {"room": 51}, {"altitude": -1}, {"altitude": 3049}])
def test_inputs_outside_the_range_are_refused(body):
    assert client.post("/api/orderable", json=body).status_code == 422
