"""DCI-373: which night each weekly full runs on.

Every figure is pinned here and recomputed by ``tools/ppo_week_tables.py``,
which shares no code with ``app/week.py``: it regenerates the estate from its
seed, runs its own longest-job-first, finds the week's optimum by packing under
a deadline, and solves small estates exhaustively. Derivation: ``spec_week.md``.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.week as wk
from app.engine import ASSETS
from app.main import app
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)
REPO = Path(__file__).resolve().parents[3]
EVERY, SLICED, DATABASES = wk.MODES


def _tool():
    path = REPO / "tools" / "ppo_week_tables.py"
    spec = importlib.util.spec_from_file_location("ppo_week_tables", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tool = _tool()
ROWS = tool.estate()


def _tool_mode(mode: wk.Mode) -> tuple[tuple[str, ...], int]:
    kinds, sliced = tool.MODES[mode.id]
    return kinds, tool.SLICE_MB if sliced else 0


def _plans() -> dict[str, wk.WeekPlan]:
    return {p.id: p for p in wk.answer().plans}


def test_the_module_is_pure_and_the_tool_shares_no_code():
    assert_engine_is_pure(wk)
    source = (REPO / "tools" / "ppo_week_tables.py").read_text()
    assert "import app" not in source and "from app" not in source
    assert "sys.path" not in source


def test_the_frozen_estate_is_what_the_seed_draws():
    assert len(wk.ESTATE) == ASSETS == 240
    assert [(a.id, a.kind, a.size_mb, a.change_pct, a.splittable) for a in wk.ESTATE] == ROWS
    body = wk.answer()
    assert (body.total_tb, body.incremental_tb) == (63.761, 1.844)
    largest = {k.id: k.largest_gb for k in body.kinds}
    assert largest == {"vm": 904.91, "db": 1241.61, "nas": 2758.639}
    assert {k.id: k.count for k in body.kinds} == {"vm": 180, "db": 40, "nas": 20}


def test_the_spec_table_reproduces():
    p = _plans()
    table = {
        "every-asset/one-night": (8.5455, 0.2473),
        "every-asset/by-bytes": (5.8945, 3.1118),
        "every-asset/by-hours": (5.8945, 3.6832),
        "nas-sliced/one-night": (8.5469, 0.2473),
        "nas-sliced/by-bytes": (2.653, 1.9311),
        "nas-sliced/by-hours": (2.653, 2.3508),
        "databases-only/one-night": (2.9468, 0.2473),
        "databases-only/by-bytes": (2.653, 1.8558),
        "databases-only/by-hours": (2.653, 1.9268),
    }
    assert {k: (v.busiest_h, v.quietest_h) for k, v in p.items()} == table


def test_even_bytes_are_not_even_hours():
    nights = _plans()["every-asset/by-bytes"].nights
    gbs = [n.full_gb for n in nights]
    assert max(gbs) - min(gbs) < 25          # every night within 25 GB of 9.1 TB
    assert 9099 <= min(gbs) and max(gbs) <= 9125
    hours = [n.makespan_h for n in nights]
    assert max(hours) / min(hours) > 1.89


def test_the_floors_and_what_sets_them():
    p = _plans()
    unsplit = p["every-asset/by-hours"]
    assert (unsplit.floor_h, unsplit.floor_work_h, unsplit.floor_job_h) == (5.8945, 1.4275, 5.8945)
    assert (unsplit.floor_binding, unsplit.floor_limiter.asset_id) == ("longest-job", "nas-003")
    for mode in ("nas-sliced", "databases-only"):
        plan = p[f"{mode}/by-hours"]
        assert plan.floor_h == plan.floor_job_h == 2.653
        assert (plan.floor_limiter.asset_id, plan.floor_limiter.what) == ("db-008", "full")
    assert p["databases-only/by-hours"].floor_work_h == 0.6249
    # Slicing leaves no NAS slice longer than 200 GB of work.
    sliced = wk.problem(SLICED)
    nas = [a for a in wk.ESTATE if a.kind == "nas"]
    assert max(max(wk.full_jobs_mb(a, sliced.slice_mb)) for a in nas) <= 200_000
    assert all(sum(wk.full_jobs_mb(a, sliced.slice_mb)) == a.size_mb for a in nas)
    assert len(wk.full_jobs_mb(nas[2], sliced.slice_mb)) == 14      # 2,759 GB
    # Only kinds with a source are ever split.
    assert [k.id for k in wk.KINDS.values() if k.splittable] == ["nas"]
    assert all(len(wk.full_jobs_mb(a, sliced.slice_mb)) == 1 for a in wk.ESTATE if a.kind != "nas")


def test_every_night_is_at_least_both_of_its_bounds():
    for plan in _plans().values():
        for n in plan.nights:
            assert n.makespan_h >= n.work_bound_h - 1e-4
            assert n.makespan_h >= n.job_bound_h
            assert n.gap_h >= 0
            assert n.binding == ("work" if n.work_bound_h > n.job_bound_h else "longest-job")
        assert plan.busiest_h >= plan.floor_h
        assert plan.at_floor == (plan.gap_h == 0)


def test_the_tool_evaluates_every_night_to_the_same_megabyte():
    for mode in wk.MODES:
        p = wk.problem(mode)
        kinds, slice_mb = _tool_mode(mode)
        for assignment in (wk.one_night(p), wk.by_bytes(p), wk.by_hours(p).assignment):
            mine = [p.makespan(assignment, n) for n in range(p.nights)]
            assert mine == tool.evaluate(ROWS, kinds, slice_mb, list(assignment))


def test_the_tool_proves_the_floor_is_the_optimum_and_the_backend_reaches_it():
    plans = _plans()
    for mode in wk.MODES:
        p = wk.problem(mode)
        kinds, slice_mb = _tool_mode(mode)
        assert p.floor() == tool.week_floor(ROWS, kinds, slice_mb)
        week = tool.best_week(ROWS, kinds, slice_mb)
        # The tool packs every night under the floor, so the floor is optimal.
        assert week["proved"] and week["deadline"] == p.floor()[0]
        for n in range(7):
            jobs = sorted(tool.night_sizes(ROWS, kinds, slice_mb, week["nights_of"], n), reverse=True)
            assert tool.fits_ffd(jobs, wk.STREAMS, p.floor()[0])
        # One megabyte short and Sunday, which holds the limiting job, no longer packs.
        sunday = sorted(tool.night_sizes(ROWS, kinds, slice_mb, week["nights_of"], 0), reverse=True)
        assert not tool.fits_ffd(sunday, wk.STREAMS, p.floor()[0] - 1)
        search = wk.by_hours(p)
        assert max(p.makespan(search.assignment, n) for n in range(7)) == p.floor()[0]
        assert search.stopped_by == "floor" and search.swaps_accepted == 0
        assert plans[f"{mode.id}/by-hours"].at_floor
        # Even by bytes also reaches it here: the floor is one job, not the spread.
        assert plans[f"{mode.id}/by-bytes"].at_floor
        assert not plans[f"{mode.id}/one-night"].at_floor


def test_lpt_is_bracketed_on_all_63_nights():
    proved = 0
    worst = 0
    for mode in wk.MODES:
        p = wk.problem(mode)
        kinds, slice_mb = _tool_mode(mode)
        for assignment in (wk.one_night(p), wk.by_bytes(p), wk.by_hours(p).assignment):
            for n in range(7):
                jobs = tool.night_sizes(ROWS, kinds, slice_mb, list(assignment), n)
                lower, best, lpt = tool.bracket(jobs, wk.STREAMS)
                assert lower <= best <= lpt == p.makespan(assignment, n)
                # The backend's own bound is never above the tool's.
                assert wk.night_bound(jobs, wk.STREAMS) <= lower
                proved += lpt == lower
                worst = max(worst, lpt - lower)
    # LPT is proved optimal on 36 nights and is within 3.1 minutes on the rest.
    assert proved == 36
    assert worst == 23_448 and round(worst / 1000 / wk.GB_PER_HOUR, 4) == 0.0501


def test_all_fulls_on_one_night_is_between_8_52_and_8_55_hours():
    kinds, slice_mb = _tool_mode(EVERY)
    jobs = tool.night_sizes(ROWS, kinds, slice_mb, [0] * 240, 0)
    lower, best, lpt = tool.bracket(jobs, wk.STREAMS)
    h = lambda mb: round(mb / 1000 / wk.GB_PER_HOUR, 4)  # noqa: E731
    assert (h(lower), h(best), h(lpt)) == (8.5151, 8.5192, 8.5455)
    # LPT is not optimal here: a packing 1.6 minutes shorter exists.
    assert best < lpt
    assert not _plans()["every-asset/one-night"].fits_window


def test_lpt_stays_inside_grahams_factor_on_small_nights():
    worst = 0.0
    exact_hits = 0
    for jobs, streams in tool.small_nights():
        optimum = tool.exact_makespan(jobs, streams)
        lpt = wk.lpt(jobs, streams)
        assert lpt == tool.longest_first(jobs, streams)
        assert optimum <= lpt <= wk.graham_factor(streams) * optimum + 1e-9
        assert wk.night_bound(jobs, streams) <= optimum
        worst = max(worst, lpt / optimum)
        exact_hits += lpt == optimum
    assert round(worst, 4) == 1.1264
    # LPT is optimal on 269 of the 400 and at worst 12.6% over.
    assert exact_hits == 269
    assert wk.graham_factor(16) == pytest.approx(1.3125)


def test_the_week_heuristic_against_every_assignment_of_small_estates():
    """120 seeded estates small enough to try every assignment with every
    night solved exactly. Even by hours is optimal on 116 and at worst 2.7%
    over; even by bytes is optimal on 110 and at worst 15.7% over."""
    ratio_hours: list[float] = []
    ratio_bytes: list[float] = []
    for e in tool.small_estates():
        kinds, sliced = tool.MODES[e["mode"]]
        optimum = tool.exact_week(
            e["rows"], kinds, tool.SLICE_MB if sliced else 0, e["streams"], e["nights"]
        )
        mode = next(m for m in wk.MODES if m.id == e["mode"])
        p = wk.problem(
            mode, streams=e["streams"], nights=e["nights"],
            assets=tuple(wk.Asset(*row) for row in e["rows"]),
        )
        assert p.floor()[0] <= optimum
        for assign, ratios in ((wk.by_hours(p).assignment, ratio_hours),
                               (wk.by_bytes(p), ratio_bytes)):
            top = max(p.makespan(assign, n) for n in range(p.nights))
            assert top >= optimum
            ratios.append(top / optimum)
    assert len(ratio_hours) == 120
    assert (sum(r == 1 for r in ratio_hours), round(max(ratio_hours), 4)) == (116, 1.0269)
    assert (sum(r == 1 for r in ratio_bytes), round(max(ratio_bytes), 4)) == (110, 1.1572)


def test_the_swap_search_runs_when_work_binds_and_never_makes_a_night_worse():
    # Four streams: the week's work, not one job, sets the sliced floor.
    p = wk.problem(SLICED, streams=4)
    floor, work, job = p.floor()
    assert work > job
    greedy = wk.by_hours(p, swap_budget=0)
    full = wk.by_hours(p)
    top = lambda s: max(p.makespan(s.assignment, n) for n in range(7))  # noqa: E731
    assert greedy.stopped_by == "budget" and greedy.swaps_accepted == 0
    assert floor <= top(full) <= top(greedy)
    assert full.swaps_accepted >= 1 and full.evaluations <= wk.SWAP_BUDGET
    # No proof here: the plan is within 0.01 h of the floor and says so.
    plan = next(x for x in wk.answer(streams=4).plans if x.id == "nas-sliced/by-hours")
    assert not plan.at_floor and 0 < plan.gap_h < 0.01


def test_change_rates_drawn_at_random_do_not_fill_a_2_75_hour_window():
    kinds, slice_mb = _tool_mode(SLICED)
    mine = list(wk.by_hours(wk.problem(SLICED)).assignment)
    assert tool.overrun_trials(ROWS, kinds, slice_mb, mine, 2.75) == [0] * 7
    # The tool's own packing fills Sunday to the floor and is less forgiving.
    packed = tool.best_week(ROWS, kinds, slice_mb)["nights_of"]
    assert tool.overrun_trials(ROWS, kinds, slice_mb, packed, 2.75) == [1, 0, 0, 0, 0, 0, 0]


def test_more_streams_never_raise_the_floor_and_cannot_beat_the_longest_job():
    last = None
    for streams in (1, 2, 4, 8, 16, 32, 64):
        floor, _, job = wk.problem(EVERY, streams=streams).floor()
        assert floor >= job == 2_758_639
        assert last is None or floor <= last
        last = floor
    assert last == 2_758_639


def test_the_endpoint_serves_nine_plans_and_labels_its_estimates():
    body = client.get("/api/week").json()
    assert (body["streams"], body["gbPerHour"], body["sliceGb"], body["windowH"]) == (16, 468.0, 200, 8.0)
    assert len(body["plans"]) == 9 and len(body["assets"]) == 240
    assert [m["id"] for m in body["modes"]] == ["every-asset", "nas-sliced", "databases-only"]
    assert [m["fulls"] for m in body["modes"]] == [240, 240, 40]
    assert "estimates" in body["note"] and "not Dell's" in body["note"]
    assert all(s["url"].startswith("https://www.dell.com/en-us/infohub/") for s in body["sources"])
    for plan in body["plans"]:
        assert len(plan["nights"]) == 7 and len(plan["assignment"]) == 240
        assert sum(n["fulls"] for n in plan["nights"]) == (40 if plan["mode"] == "databases-only" else 240)
        assert all(n["limiter"]["assetId"] for n in plan["nights"])
    # Databases-only leaves VMs and NAS without a weekly full.
    db_only = next(p for p in body["plans"] if p["id"] == "databases-only/by-hours")
    assert db_only["assignment"].count(-1) == 200
    # Levels change the prose and nothing else.
    novice = client.get("/api/week", params={"level": 1}).json()
    assert novice["rule"] != body["rule"] and novice["plans"] == body["plans"]


def test_parameters_are_validated_and_move_the_answer():
    assert client.get("/api/week", params={"streams": 0}).status_code == 422
    assert client.get("/api/week", params={"gb_per_hour": 1}).status_code == 422
    fast = client.get("/api/week", params={"gb_per_hour": 936}).json()
    plan = next(p for p in fast["plans"] if p["id"] == "every-asset/by-hours")
    assert plan["busiestH"] == pytest.approx(5.8945 / 2, abs=1e-4)
    coarse = client.get("/api/week", params={"slice_gb": 1500}).json()
    plan = next(p for p in coarse["plans"] if p["id"] == "nas-sliced/by-hours")
    # At 1,500 GB the 1,465 GB share is under the slice size and runs whole:
    # it, not the largest database, is the floor.
    assert (plan["floorLimiter"]["assetId"], plan["floorLimiter"]["what"]) == ("nas-006", "full")
    assert plan["floorH"] == 3.1293
