"""Graded labs (docs/LAB_PATTERN.md, future_enhancements/27): the shared
invariants, the reader's-scenario trace behind ``POST /api/frames``, and the
presentation facts each lab's lesson depends on staying true."""

from __future__ import annotations

import itertools

from fastapi.testclient import TestClient

import app.labs as labs_module
import app.presets as presets_module
from app.anatomy import ANATOMY
from app.engine import (
    TICKS_PER_SECOND,
    fixed_refresh_table,
    scenario_fixed_refresh_table,
    scenario_hold_ticks,
    scenario_phase_frames,
    scenario_scan_ticks,
    scenario_summary,
    simulate,
    simulate_scenario,
)
from app.labs import (
    GAMING_ATTEMPTS,
    LABS,
    REFERENCE_SOLUTIONS,
    grade_scenario,
    measure,
)
from app.leveling import registry
from app.main import app as api
from app.models import CAP_FPS_CHOICES, MAX_HZ_CHOICES, MIN_HZ_CHOICES, Scenario
from app.presets import EXPLAINS
from twinkit.labs import PASS_FLOOR, Lab, grade
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_lab_invariants,
    assert_trace_invariants,
)
from twinkit.viz import assert_viz

CLIENT = TestClient(api)
PHASE_ORDER = ["idle", "matched", "uneven", "low", "ceiling", "pulsar"]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

GRID = [
    Scenario(min_refresh_hz=mn, max_refresh_hz=mx, frame_cap_fps=cap, low_frames=low)
    for mn, mx, cap, low in itertools.product(
        MIN_HZ_CHOICES, MAX_HZ_CHOICES, (0, 120, 240, 360), (0, 8),
    )
]
NOTHING = GAMING_ATTEMPTS[LABS[0].id]["zero load"]


def _metrics(sc: Scenario) -> dict[str, float]:
    return measure(sc, simulate_scenario(sc), scenario_summary(sc))


def _failed(lab_id: str, sc: Scenario) -> list[str]:
    return [c.id for c in grade_scenario(lab_id, sc).criteria if not c.passed]


# --- the shared invariants ---------------------------------------------------


def test_lab_invariants():
    assert_lab_invariants(
        LABS,
        grade_scenario,
        REFERENCE_SOLUTIONS,
        explain_ids=[e.id for e in EXPLAINS],
        registry=registry(),
        parse_start=Scenario.model_validate,
        gaming_attempts=GAMING_ATTEMPTS,
        module=labs_module,
    )


def test_there_are_three_labs_of_rising_difficulty():
    assert [lab.difficulty for lab in LABS] == [1, 2, 3]


def test_equations_are_the_explain_entries_verbatim():
    by_id = {e.id: e.equation for e in EXPLAINS}
    for lab in LABS:
        for c in lab.criteria:
            assert c.equation == by_id[c.explain_id], (lab.id, c.id)
        assert lab.objective.equation == by_id[lab.objective.explain_id]


def test_the_presets_module_is_pure():
    assert_engine_is_pure(presets_module)


def test_every_lab_has_a_zero_load_gaming_attempt():
    for lab in LABS:
        assert "zero load" in GAMING_ATTEMPTS[lab.id], lab.id


def test_every_metric_a_lab_names_is_measured():
    m = _metrics(Scenario())
    for lab in LABS:
        for c in lab.criteria:
            assert c.metric in m, (lab.id, c.id, c.metric)
        assert lab.objective.metric in m


def test_every_choice_is_a_whole_number_of_ticks():
    from typing import get_args

    from app.models import CapFps, MaxHz, MinHz

    assert get_args(MinHz) == MIN_HZ_CHOICES and get_args(MaxHz) == MAX_HZ_CHOICES
    assert get_args(CapFps) == CAP_FPS_CHOICES
    for hz in (*MIN_HZ_CHOICES, *MAX_HZ_CHOICES, *(c for c in CAP_FPS_CHOICES if c)):
        assert TICKS_PER_SECOND % hz == 0, hz
    assert max(MIN_HZ_CHOICES) < min(MAX_HZ_CHOICES)


# --- the reader's-scenario trace ---------------------------------------------


def test_the_default_scenario_is_the_happy_paths_run():
    """``Scenario()`` is the trace's own panel and frames: every number of
    every step agrees with ``simulate()``. Only the words differ."""
    words = {"label", "description", "cycle_cost"}
    for mine, theirs in zip(simulate_scenario(Scenario()), simulate(), strict=True):
        a, b = mine.model_dump(), theirs.model_dump()
        assert {k: v for k, v in a.items() if k not in words} == {
            k: v for k, v in b.items() if k not in words
        }, mine.phase
    assert scenario_fixed_refresh_table(Scenario()) == fixed_refresh_table()


def test_scenario_traces_hold_the_trace_invariants():
    assert_trace_invariants(simulate_scenario(Scenario()), PROFILE)
    assert_deterministic(lambda: simulate_scenario(Scenario()))
    regions = {r.id for r in ANATOMY.regions}
    for sc in GRID:
        trace = simulate_scenario(sc)
        assert [s.step for s in trace] == list(range(len(trace)))
        order = [PHASE_ORDER.index(s.phase) for s in trace]
        assert order == sorted(set(order)), sc
        clock = [s.elapsed_ms for s in trace]
        assert clock == sorted(clock), sc
        assert all(set(s.active_regions) <= regions for s in trace)


def test_the_ledgers_close_on_every_step_of_every_scenario():
    for sc in GRID:
        total = sum(len(f) for _, f in scenario_phase_frames(sc))
        for s in simulate_scenario(sc):
            for path in (s.fixed_tearing, s.fixed_vsync, s.variable):
                assert path.elapsed_ticks == path.render_ticks + path.wait_ticks
            assert s.frames_rendered == (
                s.frames_in_range + s.frames_below_range + s.frames_above_range
            )
            # The hero counters: nothing in range tears or waits.
            assert s.torn_frames == 0 and s.ms_waited_for_refresh == 0
            assert s.variable.scans == s.frames_rendered + s.repeated_scans
        assert simulate_scenario(sc)[-1].frames_rendered == total


def test_no_scan_is_too_close_or_too_far_apart_on_any_panel():
    from app.engine import _scenario_variable

    for sc in GRID:
        frames = [d for _, fs in scenario_phase_frames(sc) for d in fs]
        _records, scans = _scenario_variable(sc, frames)
        gaps = [b - a for a, b in zip(scans, scans[1:])]
        assert min(gaps) >= scenario_scan_ticks(sc), sc
        assert max(gaps) <= scenario_hold_ticks(sc), sc


def test_scenario_prose_carries_no_number():
    """Prose is keyed to the phase: the same words must be true whatever
    was configured, so a description may not quote a count or a rate."""
    a = simulate_scenario(Scenario())
    b = simulate_scenario(Scenario(min_refresh_hz=24, max_refresh_hz=120, frame_cap_fps=90))
    by_phase = {s.phase: (s.label, s.description) for s in a}
    for s in b:
        assert (s.label, s.description) == by_phase[s.phase]
    shown = {s.description for s in a}
    checked = 0
    for variants in registry().values():
        if variants[3] in shown:
            checked += 1
            for text in variants.values():
                assert not any(ch.isdigit() for ch in text), text
    assert checked == len(a)


def test_an_empty_scenario_still_plays():
    trace = simulate_scenario(NOTHING)
    assert [s.phase for s in trace] == ["idle"]
    assert trace[-1].frames_rendered == 0
    assert scenario_fixed_refresh_table(NOTHING) == []
    assert CLIENT.post("/api/frames", json=NOTHING.model_dump(by_alias=True)).status_code == 200


# --- work -----------------------------------------------------------------------


def test_work_is_zero_at_idle_and_falls_with_an_over_tight_cap():
    assert _metrics(NOTHING)["framesPerSecond"] == 0
    full = _metrics(Scenario(frame_cap_fps=360))["framesPerSecond"]
    capped = _metrics(Scenario(frame_cap_fps=120))["framesPerSecond"]
    crawl = _metrics(Scenario(frame_cap_fps=60))["framesPerSecond"]
    assert 0 < crawl < capped < full


def test_waiting_is_inside_the_work_rate():
    """The rate divides by elapsed time, waits included: the same frames on
    a panel that makes them wait deliver less."""
    wide, narrow = _metrics(Scenario()), _metrics(Scenario(max_refresh_hz=120))
    assert wide["framesShown"] == narrow["framesShown"]
    assert narrow["msWaitedOutsideRange"] > wide["msWaitedOutsideRange"]
    assert narrow["framesPerSecond"] < wide["framesPerSecond"]
    assert wide["unaccountedTicks"] == narrow["unaccountedTicks"] == 0


# --- each lab's lesson stays true in the engine ------------------------------


def test_lab_one_a_cap_at_the_ceiling_costs_nothing():
    lab = "cap-under-the-ceiling"
    start, ref = _metrics(Scenario()), _metrics(REFERENCE_SOLUTIONS[lab])
    assert start["framesAboveRange"] == 16 and ref["framesAboveRange"] == 0
    assert ref["framesPerSecond"] == start["framesPerSecond"]
    assert _failed(lab, Scenario()) == ["none-above"]
    lower = grade_scenario(lab, Scenario(frame_cap_fps=240))
    assert lower.passed and lower.score < grade_scenario(lab, REFERENCE_SOLUTIONS[lab]).score == 100
    assert _failed(lab, Scenario(frame_cap_fps=120)) == ["work"]


def test_lab_two_fewer_repeats_is_not_fewer_collisions():
    lab = "move-the-floor"
    by_floor = {mn: _metrics(Scenario(min_refresh_hz=mn)) for mn in (30, 36, 40, 48)}
    repeats = [by_floor[mn]["repeatedScans"] for mn in (30, 36, 40, 48)]
    assert repeats == sorted(repeats)
    assert by_floor[36]["repeatCollisions"] > by_floor[40]["repeatCollisions"]
    assert _failed(lab, Scenario(min_refresh_hz=36)) == ["few-collisions"]
    partial = grade_scenario(lab, Scenario(min_refresh_hz=40))
    assert partial.passed and PASS_FLOOR <= partial.score < 100
    assert grade_scenario(lab, REFERENCE_SOLUTIONS[lab]).score == 100


def test_lab_three_has_to_be_searched():
    lab = "fit-a-narrower-panel"

    def at(mn: int) -> Scenario:
        return Scenario(min_refresh_hz=mn, max_refresh_hz=240, frame_cap_fps=240)

    # The cap alone, at the starting floor, fails on collisions and nothing else.
    assert _failed(lab, at(48)) == ["few-collisions"]
    allowed = [mn for mn in MIN_HZ_CHOICES if mn >= 40]
    passing = {mn: grade_scenario(lab, at(mn)) for mn in allowed}
    passing = {mn: r for mn, r in passing.items() if r.passed}
    assert 40 in passing and 60 in passing and 48 not in passing
    # Fewer collisions is not less waiting: one at 60 Hz waits longer than two at 40.
    m40, m60 = _metrics(at(40)), _metrics(at(60))
    assert m60["repeatCollisions"] < m40["repeatCollisions"]
    assert m60["msWaitedOutsideRange"] > m40["msWaitedOutsideRange"]
    assert max(passing.values(), key=lambda r: r.score).score == passing[40].score == 100
    # No narrower ceiling passes: it gives up too many frames.
    for mx in (m for m in MAX_HZ_CHOICES if m < 240):
        for mn in allowed:
            sc = Scenario(min_refresh_hz=mn, max_refresh_hz=mx, frame_cap_fps=mx)
            assert not grade_scenario(lab, sc).passed, (mn, mx)


# --- the wire ------------------------------------------------------------------


def test_grading_a_lab_needs_only_data():
    """A Lab dumped to JSON plus a metrics dict is the whole grading spec."""
    for lab in LABS:
        again = Lab.model_validate_json(lab.model_dump_json(by_alias=True))
        m = _metrics(REFERENCE_SOLUTIONS[lab.id])
        assert grade(again, m).model_dump() == grade(lab, m).model_dump()


def test_the_api_lists_labs_and_grades_them():
    listed = CLIENT.get("/api/labs").json()
    assert [l["id"] for l in listed] == [lab.id for lab in LABS]
    for lab in listed:
        start = CLIENT.post(f"/api/labs/{lab['id']}/grade", json=lab["start"]).json()
        assert start["passed"] is False and start["score"] < PASS_FLOOR
    assert CLIENT.post("/api/labs/nope/grade", json={}).status_code == 404
    assert CLIENT.post(
        "/api/labs/move-the-floor/grade", json={"minRefreshHz": 47}
    ).status_code == 422


def test_no_solution_is_served():
    listed = CLIENT.get("/api/labs").json()
    assert "reference" not in CLIENT.get("/api/labs").text.lower()
    for lab in LABS:
        ref = REFERENCE_SOLUTIONS[lab.id].model_dump(by_alias=True)
        assert all(l["start"] != ref for l in listed)


def test_lab_prose_changes_with_the_level_and_numbers_do_not():
    by_level = {lv: CLIENT.get(f"/api/labs?level={lv}").json() for lv in (1, 3, 5)}
    for i, lab in enumerate(LABS):
        texts = {by_level[lv][i]["goal"]["statement"] for lv in (1, 3, 5)}
        assert len(texts) == 3, lab.id
        for lv in (1, 5):
            for a, b in zip(by_level[3][i]["criteria"], by_level[lv][i]["criteria"]):
                assert (a["threshold"], a["op"], a["metric"]) == (b["threshold"], b["op"], b["metric"])


def test_post_frames_runs_the_readers_scenario():
    start = LABS[2].start
    body = CLIENT.post("/api/frames", json=start).json()
    assert body["inputs"] == start
    assert body["maxRefreshHz"] == 240 and body["minRefreshHz"] == 48
    assert body["scanTicks"] == TICKS_PER_SECOND // 240
    assert body["trace"][-1]["framesAboveRange"] == body["summary"]["framesAboveRange"] > 16
    assert body["minHzChoices"] == list(MIN_HZ_CHOICES)
    assert_viz(body)
    plain = CLIENT.post("/api/frames", json={}).json()
    happy = CLIENT.get("/api/frames").json()
    assert plain["trace"][-1]["variable"] == happy["trace"][-1]["variable"]
    assert plain["fixedRefreshTable"] == happy["fixedRefreshTable"]
    assert CLIENT.post("/api/frames", json={"maxRefreshHz": 361}).status_code == 422
    novice = CLIENT.post("/api/frames?level=1", json={}).json()
    assert novice["trace"][0]["description"] != plain["trace"][0]["description"]


def test_explain_entries_are_served_at_every_level():
    ids = [e.id for e in EXPLAINS]
    for lv in (1, 3, 5):
        assert [e["id"] for e in CLIENT.get(f"/api/explain?level={lv}").json()] == ids
