"""The room and the echo canceller's tail (DCI-255, ``app/room.py``)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.room as room
from app.leveling import LEVELS
from app.main import app
from twinkit.testing import assert_deterministic, assert_engine_is_pure

ROOMS = {r.id: r for r in room.room_response().rooms}


def test_the_module_is_pure_and_deterministic():
    assert_engine_is_pure(room, also_ban=("random",))
    assert_deterministic(room.room_response)


# 4 x 3 x 2.7 m, worked by hand: V = 32.4, S = 61.8.
@pytest.mark.parametrize(
    "id_, absorption, t60, at_128, at_256, tail_ms, taps",
    [
        ("bare", 6.18, 0.8441, 9.10, 18.20, 422.0, 6753),
        ("furnished", 15.45, 0.3376, 22.75, 45.49, 168.8, 2701),
    ],
)
def test_the_office_table(id_, absorption, t60, at_128, at_256, tail_ms, taps):
    r = ROOMS[id_]
    assert (r.volume, r.surface) == (32.4, 61.8)
    assert r.absorption == pytest.approx(absorption, abs=0.01)
    assert r.sabine_seconds == pytest.approx(t60, abs=0.0001)
    assert [t.decay_db for t in r.tails] == pytest.approx([at_128, at_256], abs=0.01)
    assert r.tail_for_target_ms == pytest.approx(tail_ms, abs=0.1)
    assert r.taps_for_target == taps


def test_t60_is_inverse_in_absorption_and_decay_is_linear_in_time():
    assert room.sabine_t60(32.4, 61.8, 0.1) == pytest.approx(
        2.5 * room.sabine_t60(32.4, 61.8, 0.25)
    )
    assert room.decay_db(0.2, 0.5) == pytest.approx(2 * room.decay_db(0.1, 0.5))
    assert room.decay_db(0.5, 0.5) == 60.0
    assert room.decay_db(room.tail_for(30, 0.7), 0.7) == pytest.approx(30)


def test_taps_are_tail_times_rate():
    assert room.taps(0.128, 16_000) == 2048
    assert room.taps(0.256, 16_000) == 4096


def test_the_filter_and_the_suppressor_share_the_target():
    for r in ROOMS.values():
        for t in r.tails:
            if t.decay_db < room.TARGET_DB:
                assert t.decay_db + t.residual_echo_db == pytest.approx(30, abs=0.011)
                assert t.tail_ms < r.tail_for_target_ms
            else:
                assert t.residual_echo_db == 0
                assert t.tail_ms >= r.tail_for_target_ms


def test_at_256_ms_only_the_bare_office_leaves_echo_behind():
    left = {r.id: r.tails[-1].residual_echo_db for r in ROOMS.values()}
    assert left["bare"] == pytest.approx(11.80, abs=0.01)
    assert left["furnished"] == 0 and left["meeting"] == 0


def test_eyring_is_shorter_and_does_not_change_which_rooms_fit():
    for r in ROOMS.values():
        assert r.eyring_seconds < r.sabine_seconds
        assert (0.5 * r.eyring_seconds <= 0.256) == (0.5 * r.sabine_seconds <= 0.256)


@pytest.mark.parametrize("bad", [(0, 1, 0.1), (1, 0, 0.1), (1, 1, 0), (1, 1, 1.1)])
def test_impossible_rooms_are_refused(bad):
    with pytest.raises(ValueError):
        room.sabine_t60(*bad)


def test_the_endpoint_says_the_tail_is_not_dells_at_every_level():
    client = TestClient(app)
    for level in LEVELS:
        body = client.get(f"/api/room?level={level}").json()
        assert len(body["rooms"]) == 3
        assert "Dell" in body["caveat"]
        assert {"volumeM3", "surfaceM2", "absorptionM2", "sabineSeconds"} <= set(body["rooms"][0])
        assert "residualEchoDb" in body["rooms"][0]["tails"][0]
