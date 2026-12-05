"""The cpu-bound scenario: the same click where the CPU is the slower side.

House style: assert over the whole trace. The shared trace invariants come
from twinkit.testing; what stays here is what must hold because the
precondition is missing, and that adding the scenario left the GPU-bound
trace exactly as it was.
"""

from __future__ import annotations

import hashlib
import json

from fastapi.testclient import TestClient

import app.scenarios as scenarios_module
from app.anatomy import ANATOMY
from app.engine import CPU_BOUND, STAGES, frame_timing, ledger, mode_rows
from app.main import app as api
from app.scenarios import (
    DEFAULT_ID,
    PHASE_ORDER,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    saved_ms,
    simulate_cpu_bound,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
client = TestClient(api)

# sha256 of the happy-path trace as served, per reading level, taken before
# the scenario was added (json.dumps, sort_keys, ensure_ascii=False).
HAPPY_DIGESTS = {
    1: "94122ed48edb9b844e56981f61621be901f14c731fd2f38887999b8733eb500d",
    2: "4f5c74581032ba9c16a8d4c95bed054a725fd31e88f317ac9088a1c676e6e9dc",
    3: "d2b7ecabd1100d615f27a1036c06f8748d268a64d01bbc748c61229b80d8217d",
    4: "eb7474ae79f9b4e7439c6d9c6052307414e7b530b889f336549695dca8b3ac0e",
    5: "7ac46964e19de49737f37d7e2603c20e781f97e747d8f90dec578cdc4bc2fc14",
}


def _digest(trace) -> str:
    text = json.dumps(trace, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()


# --- the happy path is untouched ---------------------------------------------


def test_the_happy_path_trace_is_byte_identical_at_every_level():
    for level, digest in HAPPY_DIGESTS.items():
        body = client.get(f"/api/click?level={level}").json()
        assert _digest(body["trace"]) == digest, f"level {level}"
        assert "scenario" not in body


def test_naming_the_default_scenario_changes_nothing():
    assert (
        client.get("/api/click").content
        == client.get(f"/api/click?scenario={DEFAULT_ID}").content
    )


# --- the endpoint ------------------------------------------------------------


def test_scenarios_are_listed_and_served():
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == [DEFAULT_ID, SCENARIO_ID]
    assert [s.id for s in SCENARIOS] == [DEFAULT_ID, SCENARIO_ID]
    body = client.get(f"/api/click?scenario={SCENARIO_ID}").json()
    assert body["scenario"]["id"] == SCENARIO_ID
    assert len(body["trace"]) == len(simulate_cpu_bound())
    for level in range(1, 6):
        assert client.get(f"/api/click?scenario={SCENARIO_ID}&level={level}").status_code == 200


def test_an_unknown_scenario_is_a_404():
    r = client.get("/api/click?scenario=no-such-thing")
    assert r.status_code == 404
    assert "/api/scenarios" in r.json()["detail"]


def test_the_scenario_says_what_is_documented_and_cites_it():
    assert "Documented" in SCENARIO.basis and "reading" in SCENARIO.basis
    cited = {s.url for s in ANATOMY.sources}
    assert SCENARIO.sources and all(s.url in cited for s in SCENARIO.sources)


# --- shared invariants -------------------------------------------------------


def test_trace_invariants():
    assert_trace_invariants(simulate_cpu_bound(), PROFILE)
    assert_deterministic(simulate_cpu_bound)


def test_the_scenario_module_is_pure():
    assert_engine_is_pure(scenarios_module)


# --- what must hold because the CPU is the bottleneck --------------------------


def test_the_cpu_really_is_the_slower_side():
    cpu = CPU_BOUND["sim"] + CPU_BOUND["submit"] + CPU_BOUND["driver"]
    assert cpu > CPU_BOUND["gpu"]
    trace = simulate_cpu_bound()
    assert all(s.frames_per_second == 1000.0 / cpu for s in trace)


def test_reflex_removes_nothing_because_there_was_no_queue():
    """The scenario's own invariant: zero queue and zero back pressure in
    BOTH runs, on every step, so the saving is zero."""
    for s in simulate_cpu_bound():
        assert s.ms_waiting_in_render_queue == 0, f"step {s.step}"
        assert s.cf_ms_waiting_in_render_queue == 0, f"step {s.step}"
        assert s.ms_blocked_by_back_pressure == 0, f"step {s.step}"
        assert s.cf_ms_blocked_by_back_pressure == 0, f"step {s.step}"
        assert s.stage_ms == s.cf_stage_ms, f"step {s.step}"
        assert s.click_age_ms == s.cf_click_age_ms, f"step {s.step}"
    assert saved_ms() == 0
    body = client.get(f"/api/click?scenario={SCENARIO_ID}").json()
    assert body["savedMs"] == 0
    assert body["endToEndMs"] == body["cfEndToEndMs"] == 21.0


def test_the_zero_comes_from_the_frame_loop_not_from_this_file():
    for mode in ("off", "reflex"):
        t = frame_timing(mode, 8.0, 4.0)
        assert (t.queue, t.back_pressure) == (0.0, 0.0)
    assert frame_timing("reflex", 8.0, 4.0).sleep == 0.0
    assert all(s.pacer_sleep_ms == 0 for s in simulate_cpu_bound())
    # And the pacer, which has nothing to do, is never lit.
    assert not any("frame-pacer" in s.active_regions for s in simulate_cpu_bound())
    assert not any("render-queue" in s.active_regions for s in simulate_cpu_bound())


def test_the_ledger_sums_exactly():
    trace = simulate_cpu_bound()
    row = ledger("reflex", **CPU_BOUND)
    assert [s.phase for s in trace[1:]] == list(STAGES)
    age = 0.0
    for s in trace:
        age += s.stage_ms
        assert s.click_age_ms == age, f"step {s.step}"
    assert trace[-1].click_age_ms == sum(row[stage] for stage in STAGES) == 21.0


def test_the_trace_agrees_with_the_mode_table_the_happy_page_shows():
    rows = {r.id: r for r in mode_rows()}
    last = simulate_cpu_bound()[-1]
    assert last.click_age_ms == rows["cpu-reflex"].end_to_end_ms
    assert last.cf_click_age_ms == rows["cpu-off"].end_to_end_ms
    assert rows["cpu-reflex"].saved_ms == 0


def test_the_frame_rate_does_not_change():
    for s in simulate_cpu_bound():
        assert s.frames_per_second == s.cf_frames_per_second == 125.0
