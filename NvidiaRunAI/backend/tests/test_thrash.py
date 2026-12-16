"""An owner that keeps coming back (TI-054): the closed form against a
minute-by-minute simulation, and what a minimum runtime and a grace period do
and do not change."""

from __future__ import annotations

import itertools

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app import thrash as th
from app.leveling import leveled, resolve
from app.main import app
from app.models import ThrashInput
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)

GRID = [
    ThrashInput(period=p, owner_minutes=o, checkpoint=k, restart=r,
                min_runtime=m, grace=g)
    for p, o, k, r, m, g in itertools.product(
        (20, 30, 47, 120), (5, 10), (7, 15, 30, 45), (0, 2, 9),
        (0, 18, 25, 60, 200), (0, 1, 2, 5),
    )
]


def step_minute_by_minute(q: ThrashInput) -> dict:
    """The same day with no closed form: one minute at a time."""
    saved = borrower = owner = jobs = waited = 0
    state, run, progress, unsaved, owner_left, hold = "run", 0, 0, 0, 0, 0
    due = q.period - q.owner_minutes  # when the next owner job asks
    for minute in range(th.DAY_MINUTES):
        if state == "run" and minute >= due and run >= q.min_runtime:
            if q.grace and run > q.restart:
                state, hold = "write", min(q.grace, 2)
            else:
                state, owner_left, unsaved = "owner", q.owner_minutes, 0
                jobs += 1
                waited += minute - due
        if state == "run":
            borrower += 1
            run += 1
            if run > q.restart:
                progress += 1
                unsaved += 1
                if progress % q.checkpoint == 0:
                    saved += unsaved
                    unsaved = 0
        elif state == "write":
            borrower += 1
            hold -= 1
            if hold == 0:
                if q.grace >= 2:
                    saved += unsaved
                unsaved = 0
                state = "owner_next"
        else:
            owner += 1
            owner_left -= 1
            if owner_left == 0:
                state, run, progress, unsaved = "run", 0, 0, 0
                due = minute + 1 + q.period - q.owner_minutes
        if state == "owner_next" and minute + 1 < th.DAY_MINUTES:
            state, owner_left = "owner", q.owner_minutes
            jobs += 1
            waited += minute + 1 - due
    return dict(saved_minutes=saved, borrower_minutes=borrower,
                owner_minutes=owner, owner_jobs=jobs, waited=waited)


def test_the_module_is_pure():
    assert_engine_is_pure(th)


def test_the_closed_form_equals_the_minute_by_minute_day():
    for q in GRID:
        d, sim = th.day_totals(q), step_minute_by_minute(q)
        for key in ("saved_minutes", "borrower_minutes", "owner_minutes", "owner_jobs"):
            assert d[key] == sim[key], (q, key, d[key], sim[key])
        assert d["owner_wait"] * d["owner_jobs"] == sim["waited"], q


def test_the_strip_covers_the_day_and_agrees_with_the_totals():
    for q in GRID:
        strip = th.segments(q)
        assert strip[0].start == 0 and strip[-1].end == th.DAY_MINUTES
        for a, b in zip(strip, strip[1:]):
            assert a.end == b.start, q
        r = th.thrash(q)
        assert sum(s.end - s.start for s in strip if s.kind == "saved") * 8 == r.saved_gpu_minutes
        assert r.busy_gpu_minutes_that_saved_nothing == (
            r.restart_gpu_minutes + r.lost_gpu_minutes
            + r.writing_gpu_minutes + r.open_gpu_minutes
        )
        assert r.borrower_gpu_minutes == r.saved_gpu_minutes + r.busy_gpu_minutes_that_saved_nothing
        assert r.borrower_gpu_minutes + r.owner_gpu_minutes == 8 * th.DAY_MINUTES


def test_nothing_is_saved_exactly_when_the_window_is_short_of_restart_plus_interval():
    for q in GRID:
        if q.grace:
            continue
        held = max(q.period - q.owner_minutes, q.min_runtime)
        assert (th.day_totals(q)["saved_minutes"] == 0) == (held < q.restart + q.checkpoint), q


def test_the_specs_example():
    r = th.thrash(ThrashInput())
    assert (r.owner_window_minutes, r.first_save_minutes, r.saved_gpu_minutes) == (20, 32, 0)
    assert r.busy_gpu_minutes_that_saved_nothing == r.borrower_gpu_minutes > 0
    # GPUs read as allocated during the wasted windows.
    assert {s.gpus_allocated for s in r.segments} == {8}
    at_15 = th.thrash(ThrashInput(checkpoint=15))
    assert at_15.saved_minutes_per_window == 15 and at_15.cycle_minutes == 30
    assert at_15.saved_gpu_minutes == 26 * 15 * 8


def test_raising_the_minimum_runtime_never_lowers_a_windows_saves_or_the_owners_wait():
    for q in GRID:
        if q.min_runtime:
            continue
        points = th.sweep(q)
        for a, b in zip(points, points[1:]):
            assert b.saved_minutes_per_window >= a.saved_minutes_per_window, q
            assert b.owner_wait_minutes >= a.owner_wait_minutes, q


def test_the_share_of_the_day_kept_can_fall_as_the_minimum_runtime_rises():
    """The spec asked for goodput that never falls. It does fall between two
    saves: the extra minutes are thrown away and push the next window later."""
    by_min = {p.min_runtime: p for p in th.sweep(ThrashInput(checkpoint=15))}
    assert by_min[20].saved_minutes_per_window == by_min[25].saved_minutes_per_window == 15
    assert by_min[25].saved_share < by_min[20].saved_share
    assert by_min[25].owner_wait_minutes == 5
    # It recovers where one more save fits.
    assert by_min[32].saved_minutes_per_window == 30
    assert by_min[32].saved_share > by_min[20].saved_share


def test_grace_shrinks_the_loss_only_when_it_covers_the_write():
    off = th.thrash(ThrashInput())
    short = th.thrash(ThrashInput(grace=1))
    enough = th.thrash(ThrashInput(grace=2))
    assert off.saved_gpu_minutes == short.saved_gpu_minutes == 0
    assert short.owner_wait_minutes_per_job == 1 and off.owner_wait_minutes_per_job == 0
    assert enough.saved_minutes_per_window == 18 and enough.lost_gpu_minutes == 0
    assert enough.owner_wait_minutes_per_job == 2


def test_the_owner_must_leave_a_gap():
    with pytest.raises(ValidationError):
        ThrashInput(period=20, owner_minutes=20)
    assert client.get("/api/thrash?period=20&ownerMinutes=20").status_code == 422
    assert client.post("/api/thrash", json={"period": 20, "ownerMinutes": 20}).status_code == 422
    assert client.get("/api/thrash?period=5").status_code == 422


def test_the_routes_agree_and_read_the_level():
    got = client.get("/api/thrash?checkpoint=15&minRuntime=25&grace=1").json()
    assert got == client.post(
        "/api/thrash", json={"checkpoint": 15, "minRuntime": 25, "grace": 1}
    ).json()
    assert got["inputs"]["minRuntime"] == 25
    assert client.get("/api/thrash?level=1").json()["verdict"] != client.get("/api/thrash?level=5").json()["verdict"]
    assert leveled(th.thrash(ThrashInput()), 3) == th.thrash(ThrashInput())


def test_every_caption_branch_is_authored_at_five_levels():
    seen = set()
    for q in (ThrashInput(), ThrashInput(checkpoint=15, min_runtime=10, grace=1),
              ThrashInput(min_runtime=60, grace=2),
              ThrashInput(checkpoint=15, min_runtime=60)):
        r = th.thrash(q)
        seen |= {r.intro, r.verdict, r.min_runtime_caption, r.grace_caption, r.guarantee}
    assert len(seen) == 12  # intro, 3 verdicts, 4 minimums, 3 graces, guarantee
    for text in seen:
        assert len({resolve(text, level) for level in range(1, 6)}) == 5
