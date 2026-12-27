"""TI-119: the office with the air conditioning off."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.engine import GPU_LOAD_DC_WATTS, room_heat, simulate, wall_watts_for
from app.leveling import leveled
from app.thermal import (
    air_capacity_j_k,
    hours_to_limit,
    room_capacity_j_k,
    steady_c,
    steady_rise_k,
    temp_after,
    ua_to_hold,
)
from twinkit.testing import assert_engine_is_pure

ROOT = Path(__file__).resolve().parents[2]
C = room_capacity_j_k(54.0)
LOADS = (13, 165, 285, 330, 1600, 1739)


def test_the_air_in_the_office_holds_about_65_kj_per_kelvin():
    assert air_capacity_j_k(54.0) == pytest.approx(65_000, rel=0.02)


@pytest.mark.parametrize("watts", LOADS)
@pytest.mark.parametrize("ua", (30, 50, 100))
def test_the_settled_rise_is_watts_over_ua_exactly(watts, ua):
    assert steady_rise_k(watts, ua) == watts / ua
    assert steady_c(watts, ua, 23) == 23 + watts / ua
    assert temp_after(1000, watts, ua, 23, C) == pytest.approx(23 + watts / ua)


def test_zero_watts_never_moves_the_room():
    assert all(temp_after(h, 0, 50, 23, C) == 23 for h in (0, 1, 12, 500))
    assert hours_to_limit(0, 50, 23, C, 35) is None


def test_the_room_only_warms_and_more_load_or_less_ua_is_hotter():
    temps = [temp_after(h / 4, 285, 50, 23, C) for h in range(49)]
    assert temps[0] == 23 and temps == sorted(temps)
    assert temp_after(2, 330, 50, 23, C) > temp_after(2, 285, 50, 23, C)
    assert temp_after(2, 285, 40, 23, C) > temp_after(2, 285, 50, 23, C)


def test_capacity_changes_the_time_and_not_the_settled_temperature():
    fast = hours_to_limit(1739, 50, 23, air_capacity_j_k(54.0), 35)
    slow = hours_to_limit(1739, 50, 23, C, 35)
    assert slow == pytest.approx(3 * fast)
    assert temp_after(1000, 1739, 50, 23, C) == pytest.approx(
        temp_after(1000, 1739, 50, 23, C / 3)
    )


@pytest.mark.parametrize("watts", LOADS)
def test_p_over_12_is_the_bound_from_a_23_degree_start(watts):
    ua = watts / 12
    assert ua_to_hold(watts, 23, 35) == ua
    assert hours_to_limit(watts, ua, 23, C, 35) is None
    assert all(temp_after(h, watts, ua, 23, C) <= 35 + 1e-9 for h in range(0, 2000, 7))
    short = ua * 0.999
    hours = hours_to_limit(watts, short, 23, C, 35)
    assert hours is not None and hours > 0
    assert temp_after(hours + 0.1, watts, short, 23, C) > 35
    assert temp_after(hours, watts, short, 23, C) == pytest.approx(35)


def test_the_two_worked_figures_at_50_w_per_kelvin():
    assert steady_c(165, 50, 23) == pytest.approx(26.3)
    assert steady_c(1600, 50, 23) == pytest.approx(55.0)


def test_the_presets_are_the_twins_wall_watts():
    by_id = {b.id: b for b in room_heat().builds}
    phases = {s.phase: s.wall_watts for s in simulate()}
    assert by_id["quiet-idle"].watts == phases["warm"] == 165
    assert by_id["quiet-work"].watts == phases["work"] == 285
    assert by_id["two-quiet"].watts == 330
    assert by_id["gpu"].watts == wall_watts_for(GPU_LOAD_DC_WATTS) == 1739


def test_the_gpu_build_needs_ten_times_the_idle_builds_escape_and_six_times_the_working_one():
    by_id = {b.id: b for b in room_heat().builds}
    assert by_id["quiet-idle"].required_ua == pytest.approx(13.8, abs=0.05)
    assert by_id["gpu"].required_ua == pytest.approx(144.9, abs=0.05)
    assert by_id["gpu"].times_quiet == 10.5
    assert by_id["gpu"].watts / by_id["quiet-work"].watts == pytest.approx(6.1, abs=0.05)
    # No office in the offered range holds the GPU build.
    assert by_id["gpu"].required_ua > room_heat().ua_high


def test_the_temperature_feeds_the_counters_own_test():
    at_50 = {b.id: b for b in room_heat(ua=50).builds}
    assert [b.over_limit for b in at_50.values()] == [False, False, False, True]
    assert at_50["gpu"].hours_to_limit is not None
    assert at_50["quiet-idle"].hours_to_limit is None
    for b in at_50.values():
        assert b.over_limit == (b.steady_c > 35) == (b.hours_to_limit is not None)


def test_the_scripted_28_degrees_has_a_ua_that_would_settle_there():
    out = room_heat()
    assert out.traced_ua == 33.0
    assert steady_c(165, out.traced_ua, 23) == pytest.approx(28)
    assert max(s.room_temp_c for s in simulate()) == out.traced_room_c
    assert room_heat(start=28).traced_ua is None


def test_a_custom_figure_is_added_and_a_preset_is_picked_out():
    assert room_heat(watts=285).selected == "quiet-work"
    assert len(room_heat(watts=285).builds) == 4
    custom = room_heat(watts=900)
    assert custom.selected == "custom" and custom.builds[-1].watts == 900


def test_every_build_reads_differently_at_each_end_of_the_scale():
    out = room_heat()
    novice, expert = leveled(out, 1), leveled(out, 5)
    assert novice.intro != out.intro != expert.intro
    assert all(a != b for a, b in zip(novice.notes, expert.notes))
    assert all(a.basis != b.basis for a, b in zip(novice.builds, expert.builds))


def test_the_model_is_pure():
    import app.thermal

    assert_engine_is_pure(app.thermal)


def test_the_route_answers_and_refuses():
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    default = client.get("/api/room").json()
    assert default["ua"] == 50 and default["startC"] == 23 and default["selected"] == "quiet-idle"
    assert client.get("/api/room?watts=1600&ua=50&start=23").json()["builds"][-1]["steadyC"] == 55
    assert client.get("/api/room?ua=0").status_code == 422
    assert client.get("/api/room?watts=-1").status_code == 422
    assert client.get("/api/room?start=60").status_code == 422


def test_the_slider_only_asks_for_what_static_hosting_snapshots():
    params = json.loads((ROOT / "frontend" / "static.json").read_text(encoding="utf-8"))["params"]
    source = (ROOT / "frontend" / "src" / "heatPlot.ts").read_text(encoding="utf-8")
    body = source.split("export const UA_VALUES = [", 1)[1].split("]", 1)[0]
    values = [v.strip() for v in body.split(",") if v.strip()]
    assert values == params["ua"]
    out = room_heat()
    assert (float(values[0]), float(values[-1])) == (out.ua_low, out.ua_high)
