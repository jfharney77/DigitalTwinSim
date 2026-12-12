"""The below-the-floor failure scenario (app/scenarios.py), in the house
style: full-trace assertions, and the HTTP layer only for the endpoint
checks at the bottom.

The happy trace proves that inside the panel's range nothing tears and
nothing waits. This one holds the frame rate under the range, where the
display can no longer wait, and checks what must still be true there.
"""

from __future__ import annotations

import hashlib
import json

from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.engine import HOLD_TICKS, SCAN_TICKS, present_variable, simulate
from app.leveling import resolve
from app.main import app
from app.scenarios import (
    ALL_FRAMES,
    DEEP,
    FALLING,
    HELD,
    PHASE_ORDER,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    simulate_below_the_floor,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

# sha256 of the happy path's trace as served at reading level 3 (and 1 and
# 5), taken before engine.py was touched for this scenario, then re-pinned on
# 2026-12-05 when DCI-020 relabelled the idle step's prose. No number moved:
# tests/test_trace_decision.py holds the numbers-only digest from before.
HAPPY_SHA256 = {
    1: "e1fb62335ea99f5e487b21385852e1a8e00046171ec4594a176b547e99526252",
    3: "0204f28a7c501a94b1c26e5545a97f89f93fddb8d954d22e89a1ced3de45ea01",
    5: "d776a9fe522c7d256d70d24aad28655c96ce2845dfd2ff181ea0f43130f0b1bc",
}
HAPPY_KEYS = [
    "fixedRefreshTable", "holdTicks", "intro", "introTitle", "maxRefreshHz",
    "minRefreshHz", "pulsarMinHz", "pulseDutyPercent", "scanTicks",
    "ticksPerSecond", "trace", "viz",
]


def _without_blur(x):
    """The trace without DCI-224's fields, so the pins below still say that
    nothing that existed before them moved."""
    if isinstance(x, dict):
        return {k: _without_blur(v) for k, v in x.items() if k not in ("blurPx", "heldBlurPx")}
    if isinstance(x, list):
        return [_without_blur(i) for i in x]
    return x


def _digest(trace) -> str:
    blob = json.dumps(trace, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()


def _phase(name: str):
    return next(s for s in simulate_below_the_floor() if s.phase == name)


# --- the shared invariants ---------------------------------------------------


def test_trace_invariants():
    assert_trace_invariants(simulate_below_the_floor(), PROFILE)
    assert_deterministic(simulate_below_the_floor)


def test_the_scenario_module_is_as_pure_as_the_engine():
    import app.scenarios as scenarios_module

    assert_engine_is_pure(scenarios_module, also_ban=("random",))


# --- the happy path is untouched ----------------------------------------------


def test_the_happy_path_is_byte_identical_to_before():
    client = TestClient(app)
    for level, want in HAPPY_SHA256.items():
        body = client.get(f"/api/frames?level={level}").json()
        assert sorted(body) == HAPPY_KEYS, "the happy response gained or lost a key"
        assert _digest(_without_blur(body["trace"])) == want, f"level {level}"
    assert client.get("/api/frames").json() == client.get("/api/frames?scenario=frames").json()
    assert [s.phase for s in simulate()] == ["idle", "matched", "uneven", "low", "ceiling", "pulsar"]


# --- what must hold because the frame rate is under the floor --------------------


def test_no_frame_is_torn_on_any_step():
    """Frames are repeated, none torn: on the variable-refresh path the
    torn count is zero for every frame, not only the in-range ones."""
    for s in simulate_below_the_floor():
        assert s.variable.torn_frames == 0 and s.variable.step_torn_frames == 0
        assert s.torn_frames == 0 and s.ms_waited_for_refresh == 0


def test_the_repeat_count_is_exact():
    """Recount the repeats from the list of scan starts: every scan is
    either a new frame or a repeat, and the trace's totals say the same."""
    records, scans = present_variable(ALL_FRAMES)
    repeats_from_scans = len(scans) - 1 - len(ALL_FRAMES)  # scans[0] is the desktop's
    last = simulate_below_the_floor()[-1]
    assert last.repeated_scans == repeats_from_scans == 37
    assert last.variable.repeat_scans == repeats_from_scans
    assert last.variable.scans == len(ALL_FRAMES) + repeats_from_scans == 67
    assert sum(r["repeats"] for r in records) == repeats_from_scans
    running = 0
    for s in simulate_below_the_floor():
        running += sum(f.variable_repeats for f in s.frames)
        assert s.repeated_scans == running
        assert s.variable.scans == s.frames_rendered + running


def test_the_panel_is_never_left_past_its_hold_limit_or_rescanned_too_soon():
    _records, scans = present_variable(ALL_FRAMES)
    gaps = [b - a for a, b in zip(scans, scans[1:])]
    assert min(gaps) >= SCAN_TICKS and max(gaps) <= HOLD_TICKS
    assert max(gaps) == HOLD_TICKS, "the floor is reached, not merely approached"


def test_no_repeat_before_the_floor_and_a_fixed_number_under_it():
    assert _phase("falling").repeated_scans == 0
    assert all(d <= HOLD_TICKS for d in FALLING)
    assert all(d > HOLD_TICKS for d in HELD + DEEP)
    held, deep = _phase("held"), _phase("deep")
    # One repeat per frame at 30 fps once the guess has settled (the first
    # frame's guess is the shorter interval before it), three at 15 fps.
    assert [f.variable_repeats for f in held.frames][1:] == [1] * (len(HELD) - 1)
    assert [f.variable_repeats for f in deep.frames] == [3] * len(DEEP)
    assert all(f.variable_wait_ticks == 0 for f in held.frames + deep.frames)


def test_every_frame_under_the_floor_is_counted_below_the_range():
    last = simulate_below_the_floor()[-1]
    assert last.frames_in_range == len(FALLING) == 8
    assert last.frames_below_range == len(ALL_FRAMES) - len(FALLING) == 22
    assert last.frames_above_range == 0
    assert last.frames_rendered == len(ALL_FRAMES) == 30


def test_the_wait_at_the_crossing_is_counted_and_bounded():
    """A frame that arrives during a repeat scan waits, and that wait is
    shown outside the in-range counters. It is never longer than a scan."""
    crossing = _phase("crossing")
    assert crossing.repeat_collisions == 2
    assert crossing.ms_waited_outside_range == 2.639
    assert all(f.variable_wait_ticks < SCAN_TICKS for f in crossing.frames)
    assert simulate_below_the_floor()[-1].ms_waited_outside_range == 2.639


def test_the_time_ledger_closes_on_every_path_at_every_step():
    for s in simulate_below_the_floor():
        for path in (s.fixed_tearing, s.fixed_vsync, s.variable):
            assert path.elapsed_ticks == path.render_ticks + path.wait_ticks


def test_the_longest_dwell_is_the_held_step_and_is_unique():
    costs = {s.phase: s.cycle_cost for s in simulate_below_the_floor()}
    assert max(costs, key=costs.get) == "held"
    assert list(costs.values()).count(max(costs.values())) == 1


def test_the_new_prose_is_leveled_and_the_levels_differ():
    for s in simulate_below_the_floor():
        novice, standard, expert = (resolve(s.description, n) for n in (1, 3, 5))
        assert len({novice, standard, expert}) == 3, s.phase
        assert len(novice) > len(expert), s.phase


def test_the_scenario_says_what_is_documented_and_what_is_not():
    assert "Documented" in SCENARIO.basis and "twin's reading" in SCENARIO.basis
    assert SCENARIO.sources, "a failure scenario cites what it rests on"
    anatomy_urls = {src.url for src in ANATOMY.sources}
    assert {src.url for src in SCENARIO.sources} <= anatomy_urls


# --- the endpoints -------------------------------------------------------------


def test_the_endpoint_serves_the_scenario_lists_it_and_404s_an_unknown_id():
    client = TestClient(app)
    assert [s["id"] for s in client.get("/api/scenarios").json()] == [
        s.id for s in SCENARIOS
    ] == ["frames", SCENARIO_ID, "blur-cliff"]  # tests/test_blur.py
    body = client.get(f"/api/frames?scenario={SCENARIO_ID}").json()
    assert body["scenario"]["id"] == SCENARIO_ID
    assert [s["phase"] for s in body["trace"]] == PHASE_ORDER
    assert body["trace"][-1]["repeatedScans"] == 37
    assert len(body["fixedRefreshTable"]) == 3
    assert client.get("/api/frames?scenario=no-such").status_code == 404
    for level in (1, 3, 5):
        assert client.get(f"/api/frames?scenario={SCENARIO_ID}&level={level}").status_code == 200
