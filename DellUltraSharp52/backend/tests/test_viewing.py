"""The panel from the seat (TI-026, app/viewing.py)."""

from __future__ import annotations

import math

import pytest
from twinkit.testing import assert_engine_is_pure

from app import viewing as v

W52 = v.WIDTH_MM["u5226kw"]
R = 4200.0
EDGE = W52 / 2


def test_widths_come_from_the_panel_figures():
    assert W52 == pytest.approx(6144 / 129 * 25.4)
    assert W52 == pytest.approx(1209.8, abs=0.1)
    assert v.WIDTH_MM["u3225qe"] == 697.31


def test_the_outer_edge_from_750_mm():
    c = v.column(EDGE, 750, R)
    assert c["azimuth_deg"] == pytest.approx(40.5, abs=0.5)
    assert c["incidence_deg"] == pytest.approx(32, abs=0.5)
    assert c["range_mm"] == pytest.approx(929, abs=1)
    assert c["width_ratio"] == pytest.approx(0.68, abs=0.005)
    assert c["height_ratio"] == pytest.approx(0.81, abs=0.005)


def test_sitting_at_the_radius_every_column_faces_the_eye():
    for i in range(-20, 21):
        c = v.column(EDGE * i / 20, R, R)
        assert c["incidence_deg"] == pytest.approx(0, abs=1e-6)
        assert c["width_ratio"] == pytest.approx(1, abs=1e-9)


@pytest.mark.parametrize("radius", [None, 1e12])
def test_a_flat_panel_is_plain_trigonometry(radius):
    d = 750
    for s in (-EDGE, -200.0, 0.0, 350.0, EDGE):
        c = v.column(s, d, radius)
        theta = math.atan(s / d)
        assert c["azimuth_deg"] == pytest.approx(math.degrees(theta), abs=1e-5)
        assert c["incidence_deg"] == pytest.approx(math.degrees(abs(theta)), abs=1e-3)
        assert c["width_ratio"] == pytest.approx(math.cos(theta) ** 2, abs=1e-6)
        assert c["height_ratio"] == pytest.approx(math.cos(theta), abs=1e-6)


@pytest.mark.parametrize("radius", [R, None])
@pytest.mark.parametrize("distance", list(v.slider_distances()))
def test_size_is_one_at_the_centre_and_falls_to_the_edge(distance, radius):
    cols = [v.column(EDGE * i / 200, distance, radius) for i in range(201)]
    for key in ("width_ratio", "height_ratio"):
        sizes = [c[key] for c in cols]
        assert sizes[0] == pytest.approx(1)
        assert all(a > b for a, b in zip(sizes, sizes[1:]))


@pytest.mark.parametrize("radius", [R, None])
def test_moving_back_brings_the_edge_towards_one(radius):
    sizes = [v.column(EDGE, d, radius)["width_ratio"] for d in v.slider_distances()]
    assert all(a < b < 1 for a, b in zip(sizes, sizes[1:]))


def test_the_curve_buys_a_little_over_flat():
    s = v.seat("u5226kw", 750)
    curved, flat = s["screen"]["edge"], s["flat"]["edge"]
    assert flat["width_ratio"] < curved["width_ratio"] < flat["width_ratio"] + 0.1
    assert s["screen"]["field_deg"] == pytest.approx(81, abs=0.5)


def test_regions_follow_the_layouts_and_mirror_each_other():
    layouts = {l["layout"]: l["regions"] for l in v.seat("u5226kw", 750)["screen"]["layouts"]}
    assert [len(layouts[k]) for k in ("1x1", "2x1", "2x2")] == [1, 2, 4]
    left, right = layouts["2x1"]
    assert (left["first_column_px"], left["last_column_px"]) == (0, 3071)
    assert right["first_column_px"] == 3072
    assert left["mean_width_ratio"] == pytest.approx(right["mean_width_ratio"], abs=1e-4)
    assert left["worst_width_ratio"] < left["mean_width_ratio"] < 1
    # Top and bottom share their columns, and only eye-level geometry is used.
    q = layouts["2x2"]
    assert q[0]["mean_width_ratio"] == q[2]["mean_width_ratio"]
    small = v.seat("u3225qe", 750)
    assert small["flat"] is None
    assert [l["layout"] for l in small["screen"]["layouts"]] == ["1x1", "2x1"]


def test_every_slider_stop_is_served_and_matches_a_direct_ask():
    out = v.viewing("u5226kw", 750)
    assert [s["distance_mm"] for s in out["seats"]] == list(range(500, 1201, 50))
    assert out["seat"] in out["seats"]
    assert v.viewing("u5226kw", 900)["seat"] in out["seats"]


@pytest.mark.parametrize("bad", [(0, R), (750, 0.0), (750, -1.0)])
def test_nonsense_is_refused(bad):
    with pytest.raises(ValueError):
        v.column(10.0, *bad)


def test_the_route_bounds_and_unknown_monitor():
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    body = client.get("/api/viewing").json()
    assert body["seat"]["distanceMm"] == 750 and body["radiusIsAssumed"] is False
    assert client.get("/api/viewing?monitor=u3225qe").json()["radiusIsAssumed"] is True
    assert client.get("/api/viewing?distance_mm=499").status_code == 422
    assert client.get("/api/viewing?distance_mm=1201").status_code == 422
    assert client.get("/api/viewing?monitor=nope").status_code == 404


def test_the_module_is_pure():
    assert_engine_is_pure(v)
