"""The thin client's three guesses at its own box (DCI-213). The physics and
the spec's tables are tested in ``twinkit/tests/test_passive.py``."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import thermal as T
from app.leveling import LEVELS, registry
from app.main import app as api

ROOMS = (15.0, 25.0, 35.0)
MOUNTS = ("flat", "vertical", "behind-monitor")


def _al(room, mount):
    return {p.id: p for p in T.build(room, mount).profiles}["aluminium"]


@pytest.mark.parametrize(
    "room,mount,watts", [(25, "flat", 7.66), (25, "vertical", 6.57), (35, "flat", 4.16), (35, "vertical", 3.62)]
)
def test_the_page_shows_the_spec_table(room, mount, watts):
    assert _al(room, mount).max_power_touch_w == pytest.approx(watts, rel=0.02)


def test_behind_a_monitor_reads_like_a_room_ten_degrees_warmer():
    behind = _al(25.0, "behind-monitor")
    assert behind.max_power_touch_w == _al(35.0, "vertical").max_power_touch_w
    assert behind.max_power_touch_w < _al(25.0, "flat").max_power_touch_w


@pytest.mark.parametrize("room", ROOMS)
@pytest.mark.parametrize("mount", MOUNTS)
def test_the_touch_limit_binds_first_everywhere_the_page_offers(room, mount):
    for p in T.build(room, mount).profiles:
        assert p.binding == "touch", p.id
        assert p.max_power_touch_w < p.max_power_junction_w, p.id


def test_the_spreading_figures():
    s = {x.id: x for x in T.build(25.0, "flat").spreading}
    assert s["plastic-vented"].efficiency_pct == 8.1
    assert s["aluminium"].efficiency_pct == 88.1
    assert s["steel"].efficiency_pct == 52.2
    assert s["plastic-vented"].length_mm == 6.3
    assert s["plastic-vented"].rise_at_base_k == pytest.approx(230, rel=0.02)


def test_the_endpoint_and_its_refusals():
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/thermal?room=25&mount=behind-monitor&level={level}").json()
        assert body["effectiveRoomC"] == 35
        assert body["finding"].strip() and body["unknown"].strip()
    assert client.get("/api/thermal").json()["mount"] == "flat"
    assert client.get("/api/thermal?mount=sideways").status_code == 422
    assert client.get("/api/thermal?room=80").status_code == 422


def test_every_input_says_where_it_came_from():
    statuses = {i.status for i in T.INPUTS}
    assert statuses <= {"intel", "dell", "notebookcheck", "retailer", "estimate"}
    reg = registry()
    for text in (T.FINDING, T.UNKNOWN, T.CONSERVATIVE):
        assert {1, 3, 5} <= set(reg[text])


def test_the_session_trace_carries_no_power_or_temperature():
    body = TestClient(api).get("/api/session").json()
    assert not {"powerW", "hotspotC", "junctionC"} & set(body["trace"][0])
