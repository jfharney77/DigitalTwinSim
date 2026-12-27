"""The move planner (DCI-243): a share-and-queue estimate of when the 90 TB
policy move can run. Every table value of the spec is pinned, the planner is
compared with the independent ``tools/f910_move_schedule.py``, and the
places where a page read on 2026-12-19 or the arithmetic disagrees with the
spec are pinned as both figures."""

from __future__ import annotations

import importlib.util
import math
import random
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.move_plan as mp
from app.leveling import LEVELS
from app.main import app as api
from twinkit.testing import assert_engine_is_pure

SCRIPT = Path(__file__).resolve().parents[3] / "tools" / "f910_move_schedule.py"
_spec = importlib.util.spec_from_file_location("f910_move_schedule", SCRIPT)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

client = TestClient(api)


def _plans(start=22, target=5.0):
    return {p.id: p for p in mp.plans(start, target)}


def test_the_module_is_pure():
    assert_engine_is_pure(mp)


# --- the spec's tables -----------------------------------------------------------


def test_the_rate_is_write_bound_at_twelve():
    assert mp.write_amplification() == 1.5
    assert mp.read_rate_gbps() == 16 and mp.write_rate_gbps() == 18
    assert mp.r_max_gbps() == 12 and mp.bound_by() == "write"
    assert mp.MOVE_TB * mp.write_amplification() == 135


@pytest.mark.parametrize("level, phi, gbps, hours", [
    ("LOW", 0.1, 1.2, 20.83), ("MEDIUM", 0.3, 3.6, 6.94), ("HIGH", 0.6, 7.2, 3.47),
])
def test_the_level_table(level, phi, gbps, hours):
    row = next(r for r in mp.levels() if r.id == level)
    assert (row.phi, row.rate_gbps, row.hours_for_move) == (phi, gbps, hours)
    # The spec rounds 20.83 to 20.8.
    assert abs(mp.hours_for(90, phi) - hours) < 0.01


@pytest.mark.parametrize("load, phi, ms", [
    (0.10, 0.3, 3.84),   # night, MEDIUM
    (0.30, 0.1, 3.84),   # shoulder, LOW
    (0.45, 0.0, 4.19),   # working day, no job
    (0.10, 0.6, 7.68),   # HIGH at night: over
    (0.45, 0.1, 5.12),   # LOW by day: over
])
def test_the_five_p99_checks(load, phi, ms):
    assert round(mp.p99_ms(load, phi), 2) == ms


@pytest.mark.parametrize("load, cap, level", [
    (0.10, 0.439, "MEDIUM"), (0.30, 0.239, "LOW"), (0.45, 0.089, "PAUSED"),
])
def test_the_largest_share_that_fits(load, cap, level):
    assert round(mp.phi_max(load, 5.0), 3) == cap
    assert mp.best_level(load, 5.0) == level


def test_the_greedy_plan_runs_medium_all_night_and_ends_before_five():
    greedy = _plans()["greedy"]
    assert greedy.total_h == 6.94 and greedy.finishes_at == "04:56"
    assert greedy.finish_day == 1 and not greedy.breaks_target and greedy.paused_hours == 0
    assert {h.level for h in greedy.hours if h.tb_this_hour > 0} == {"MEDIUM"}
    assert greedy.worst_p99_ms == 3.84 and greedy.moved_tb == 90


def test_low_around_the_clock_and_high_at_night():
    plans = _plans()
    low, high = plans["dell-default"], plans["high"]
    assert low.total_h == 20.83 and low.breaks_target and low.worst_p99_ms == 5.12
    assert high.total_h == 3.47 and high.finishes_at == "01:28"
    assert high.breaks_target and high.worst_p99_ms == 7.68


def test_high_through_the_working_day_saturates_the_bottleneck():
    """0.45 of clients and 0.6 of job is more than the whole server."""
    high = _plans(13, 5.0)["high"]
    assert high.saturated and high.breaks_target and high.worst_p99_ms is None
    assert high.hours[0].over_target and high.hours[0].p99_ms is None


def test_low_by_day_finishes_on_the_third_day():
    day = _plans()["low-by-day"]
    assert day.finish_day == 3 and day.finishes_at == "11:50" and day.breaks_target


# --- where the spec and the arithmetic part --------------------------------------


def test_a_drive_failure_three_hours_in():
    """The spec: 38.9 TB moved at 01:00, and if the rebuild runs past 06:00
    "the remaining 51 TB rolls to the next night (another 3.9 h)". That is
    the night-only plan. The spec's own greedy rule also runs LOW on the
    shoulders, which moves 25.92 TB by 22:00, so greedy ends at 23:56 on the
    second night, two hours sooner."""
    plans = _plans()
    greedy, night = plans["drive-fails"], plans["drive-fails-night-only"]
    assert greedy.hours[2].tb_so_far == 38.88
    assert [h.idle_reason for h in greedy.hours[3:9]] == ["rebuild"] * 6
    assert night.total_h == 27.94 and night.finishes_at == "01:56" and night.finish_day == 2
    assert round(night.total_h - 24, 2) == 3.94          # the spec's "another 3.9 h"
    assert greedy.total_h == 25.94 and greedy.finishes_at == "23:56" and greedy.finish_day == 1
    assert greedy.nights == 2 and night.nights == 2
    assert not greedy.breaks_target and not night.breaks_target


def test_low_and_medium_are_dells_shares_and_high_is_assumed():
    """The spec says Dell publishes no fraction. The SmartPools paper read on
    2026-12-19 gives two: Low 10 percent or less, Medium 30 percent or less
    of Job Engine allocated resources, and High "maximum", with no number."""
    by_id = {r.id: r for r in mp.levels()}
    assert by_id["LOW"].provenance == "sourced" and "10 percent or less" in by_id["LOW"].note
    assert by_id["MEDIUM"].provenance == "sourced" and "30 percent or less" in by_id["MEDIUM"].note
    assert by_id["HIGH"].provenance == "assumption" and "no number" in by_id["HIGH"].note
    for row in by_id.values():
        assert "assum" in row.note            # the mapping to the bottleneck is the twin's


def test_the_back_end_is_not_the_bound_and_a_port_is_twelve_and_a_half():
    """The spec gives 25 GB/s "each" for the two 100 GbE ports; 100 Gb/s is
    12.5 GB/s, so 25 GB/s is the pair."""
    assert mp.BACKEND_PORT_GBPS == 100 / 8
    assert mp.backend_gbps_per_target_node() == 6.0
    assert mp.backend_gbps_per_target_node() < mp.BACKEND_PORTS * mp.BACKEND_PORT_GBPS


def test_bursty_reads_take_the_conclusion_away():
    """The spec asks how a burstier service time moves phi_max and to keep
    the conclusion as a bracket. With a hyperexponential read of cv2 = 4 the
    idle server's own p99 is 5.37 ms, so a 5 ms target is met at no load and
    no level fits; at 8 ms only LOW fits by night, three nights."""
    assert round(mp.bursty_p99_ms(0.0, 4.0), 2) == 5.37
    five, eight = mp.bracket(4.0, 5.0), mp.bracket(4.0, 8.0)
    assert not five.attainable and five.night_level == "PAUSED" and five.nights_for_move is None
    assert eight.attainable and eight.night_level == "LOW" and eight.nights_for_move == 3
    plain = mp.bracket(1.0, 5.0)
    assert plain.night_level == "MEDIUM" and plain.nights_for_move == 1 and plain.load_limit == 0.539


def test_the_bursty_tail_is_a_distribution_and_meets_mm1_at_cv2_one():
    for load in (0.0, 0.2, 0.5, 0.8):
        assert mp.bursty_tail(load, 4.0, 0.0) == pytest.approx(1.0)
        assert mp.bursty_tail(load, 4.0, 1e4) < 1e-9
        ts = [0.1 * i for i in range(200)]
        tails = [mp.bursty_tail(load, 4.0, t) for t in ts]
        assert all(a > b for a, b in zip(tails, tails[1:]))
        # cv2 just above 1 is M/M/1 to three figures.
        assert mp.bursty_p99_ms(load, 1.0001) == pytest.approx(mp.bursty_p99_ms(load, 1.0), rel=1e-3)
    # Mean response from the tail equals Pollaczek-Khinchine's.
    load, cv2, s = 0.4, 4.0, mp.SERVICE_MS
    dt = 0.002
    mean = sum(mp.bursty_tail(load, cv2, i * dt) for i in range(1, 60000)) * dt + dt / 2
    assert mean == pytest.approx(s * (1 + load * (1 + cv2) / (2 * (1 - load))), rel=2e-3)


# --- properties ------------------------------------------------------------------


def _random_profile(rng: random.Random) -> tuple[float, ...]:
    return tuple(round(rng.uniform(0.0, 0.7), 2) for _ in range(24))


def test_the_greedy_plan_never_runs_a_level_over_the_target():
    rng = random.Random(243)
    for _ in range(300):
        profile = _random_profile(rng)
        target = rng.choice([3.0, 4.0, 5.0, 6.5, 8.0, 12.0])
        start = rng.randrange(24)
        p = mp.plan("greedy", plan_id="t", title="t", rule="t", start_hour=start,
                    target_ms=target, profile=profile)
        assert not p.breaks_target
        for h in p.hours:
            if h.phi > 0:
                assert mp.p99_ms(h.client_load, h.phi) <= target + 1e-9
                # ... and the next level up would not have fit.
                higher = [s for s in mp.LEVEL_SHARES.values() if s > h.phi]
                if higher:
                    assert mp.p99_ms(h.client_load, min(higher)) > target
            elif h.idle_reason == "clients":
                assert mp.p99_ms(h.client_load, mp.LEVEL_SHARES["LOW"]) > target


def test_more_client_load_never_shortens_a_plan_and_a_looser_target_never_lengthens_it():
    rng = random.Random(910)

    def total(profile, target, start):
        p = mp.plan("greedy", plan_id="t", title="t", rule="t", start_hour=start,
                    target_ms=target, profile=profile)
        return p.total_h if p.finished else math.inf

    for _ in range(200):
        profile = _random_profile(rng)
        start = rng.randrange(24)
        busier = tuple(min(0.99, x + rng.uniform(0.0, 0.2)) for x in profile)
        assert total(busier, 5.0, start) >= total(profile, 5.0, start)
        assert total(profile, 8.0, start) <= total(profile, 5.0, start) <= total(profile, 4.0, start)


def test_greedy_is_as_fast_as_any_plan_that_keeps_the_target():
    """Each hour's choice constrains no other, so the pointwise largest
    admissible share finishes first. Checked against random admissible
    schedules, hour by hour."""
    rng = random.Random(7)
    shares = [0.0, *mp.LEVEL_SHARES.values()]
    for _ in range(100):
        profile = _random_profile(rng)
        start = rng.randrange(24)
        greedy = mp.plan("greedy", plan_id="t", title="t", rule="t", start_hour=start, profile=profile)
        if not greedy.finished:
            continue
        horizon = math.ceil(greedy.total_h)
        moved = 0.0
        for i in range(horizon):
            load = profile[(start + i) % 24]
            ok = [s for s in shares if s == 0.0 or mp.p99_ms(load, s) <= 5.0 + 1e-9]
            moved += mp.tb_per_hour(rng.choice(ok))
        assert moved <= sum(mp.tb_per_hour(h.phi) for h in greedy.hours[:horizon]) + 1e-9


def test_every_plan_moves_the_whole_directory_and_the_hours_add_up():
    for start in (0, 9, 20, 22):
        for target in (4.0, 5.0, 8.0):
            for p in mp.plans(start, target):
                assert p.finished and p.moved_tb == 90
                assert sum(h.tb_this_hour for h in p.hours) == pytest.approx(90, abs=0.2)
                assert len(p.hours) >= 24
                assert [h.index for h in p.hours] == list(range(len(p.hours)))
                assert all(h.hour == (start + h.index) % 24 for h in p.hours)
                so_far = [h.tb_so_far for h in p.hours]
                assert so_far == sorted(so_far)


def test_a_target_nothing_meets_is_reported_and_not_planned():
    p = _plans(22, 2.4)["greedy"]
    assert not p.finished and p.total_h is None and p.moved_tb == 0
    body = client.get("/api/move-plan?target=2.4").json()
    assert "no" in body["reading"].lower()


# --- against the independent implementation --------------------------------------


def test_the_tool_shares_no_code_with_the_backend():
    source = SCRIPT.read_text()
    assert "import app" not in source and "from app" not in source
    assert "DellPowerScaleF910" not in source.split('"""', 2)[2]


def test_the_tool_agrees_on_the_rate_and_the_percentiles():
    assert tool.amplification() == mp.write_amplification()
    assert tool.full_speed_gbps() == mp.r_max_gbps()
    for load in (0.0, 0.1, 0.3, 0.45):
        for phi in (0.0, 0.1, 0.3, 0.6):
            if load + phi >= 1:
                continue
            assert tool.p99_by_bisection(100 * (load + phi)) == pytest.approx(mp.p99_ms(load, phi), rel=1e-9)


@pytest.mark.parametrize("start, target", [(22, 5.0), (22, 4.0), (22, 8.0), (20, 5.0), (0, 5.0), (0, 8.0), (13, 6.0)])
def test_the_tool_agrees_on_every_plan(start, target):
    theirs = tool.all_plans(start, target)
    for p in mp.plans(start, target):
        other = theirs[p.id]
        assert other["finished"] == p.finished
        assert other["total_h"] == pytest.approx(p.total_h, abs=0.006)
        assert other["finishes_at"] == p.finishes_at and other["finish_day"] == p.finish_day
        assert other["breaks_target"] == p.breaks_target
        assert math.isinf(other["worst_p99_ms"]) == p.saturated
        if not p.saturated:
            assert other["worst_p99_ms"] == pytest.approx(p.worst_p99_ms, abs=0.006)


def test_a_simulated_queue_has_the_percentile_the_formula_gives():
    """The exponential tail is a claim about a queue, so a queue is run:
    400,000 seeded customers through Lindley's recursion."""
    for load, phi in ((0.1, 0.3), (0.1, 0.6)):
        simulated = tool.simulate_p99(100 * (load + phi))
        assert simulated == pytest.approx(mp.p99_ms(load, phi), rel=0.03)


def test_a_simulated_bursty_queue_has_the_percentile_the_closed_form_gives():
    for load in (0.2, 0.4):
        simulated = tool.simulate_p99(100 * load, cv2=4.0)
        assert simulated == pytest.approx(mp.bursty_p99_ms(load, 4.0), rel=0.03)


def test_the_mean_times_ln_100_shortcut_is_not_used_because_it_is_wrong():
    """ln(100) times the Pollaczek-Khinchine mean puts the cv2 = 4 limit at a
    load of 0.319 for 5 ms. Simulated there, the p99 is about 9.5 ms."""
    limit = tool.bursty_load_limit(4.0, 5.0)
    assert round(limit, 3) == 0.319
    assert tool.simulate_p99(100 * limit, cv2=4.0) > 9.0
    assert mp.bursty_p99_ms(limit, 4.0) == pytest.approx(9.46, abs=0.01)


# --- the route -------------------------------------------------------------------


def test_the_route_defaults_to_dells_start_hour_and_names_every_assumption():
    body = client.get("/api/move-plan").json()
    assert body == client.get("/api/move-plan?start=22&target=5").json()
    assert body["startHour"] == 22 and body["targetP99Ms"] == 5
    assert [p["id"] for p in body["plans"]] == [
        "greedy", "dell-default", "high", "low-by-day", "drive-fails", "drive-fails-night-only",
    ]
    kinds = {c["id"]: c["provenance"] for c in body["constants"]}
    assert kinds["read"] == kinds["write"] == kinds["service"] == kinds["target"] == "assumption"
    assert kinds["backend"] == "sourced" and kinds["amp"] == "twin's"
    assert "Estimates" in body["caveat"] and "assumed" in body["caveat"]
    assert len(body["profile"]) == 24
    hour = body["plans"][0]["hours"][0]
    assert {"p99Ms", "tbSoFar", "overTarget", "idleReason", "clientLoad"} <= set(hour)
    assert {"cv2", "idleP99Ms", "nightLevel"} <= set(body["brackets"][0])


def test_the_route_refuses_what_is_out_of_range():
    assert client.get("/api/move-plan?start=24").status_code == 422
    assert client.get("/api/move-plan?target=0").status_code == 422


def test_the_reading_is_leveled_and_quotes_the_plan():
    texts = {}
    for level in LEVELS:
        body = client.get(f"/api/move-plan?level={level}").json()
        texts[level] = body["reading"]
        assert "04:56" in body["reading"] and "6.94" in body["reading"]
    assert len(set(texts.values())) == 5 and len(texts[1]) > len(texts[5])


def test_the_trace_is_untouched_by_the_planner():
    before = client.get("/api/expand").json()
    client.get("/api/move-plan?start=0&target=8")
    assert client.get("/api/expand").json() == before
    assert "movePlan" not in before["trace"][5]
