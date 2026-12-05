"""The input-starved scenario: the render rate falls and the panel hides it.

What stays here is what must hold because the failure happened, and that
adding the scenario left the happy path exactly as it was.
"""

from __future__ import annotations

import hashlib
import json

from fastapi.testclient import TestClient

import app.scenarios as scenarios_module
from app.anatomy import ANATOMY
from app.engine import (
    MULTIPLIERS,
    OUTPUT_FRAME_PIXELS,
    PANEL_HZ,
    PANEL_PIXELS_PER_SECOND,
    SECOND_US,
    simulate,
)
from app.leveling import leveled
from app.main import app as api
from app.scenarios import (
    DEFAULT_SCENARIO_ID,
    PHASE_ORDER,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    simulate_input_starved,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
TRACE = simulate_input_starved()
BY_PHASE = {s.phase: s for s in TRACE}

# sha256 of the happy-path trace at each reading level, taken before the
# scenario was added (2026-12-04). Nothing about the failure may move these.
HAPPY_DIGESTS = {
    1: "6c4c3332e4dd22207a4dc7e9ce71f0fdff5c32ae3722965a03905fb8d0fa02d5",
    2: "2fa00c95ffa12ca735ac9baa52a93c7f972a1460f1ab32290ea5617b45850998",
    3: "8af60891af834d97a743bea695034c719ddf4dd71fbf0968c25219764aa79509",
    4: "765b1fb702f8f0b176208ad0b6ea948885d141ba731f316426c2462c15e076c4",
    5: "769cfcb1375feec2f79ee91ea26157f7dd9df6c9c1d104c604b71d963fcdedd3",
}


def _digest(trace, level: int) -> str:
    body = json.dumps(
        [leveled(s, level).model_dump(by_alias=True) for s in trace],
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(body.encode()).hexdigest()


# --- the happy path is untouched ---------------------------------------------


def test_the_happy_path_is_byte_identical():
    for level, digest in HAPPY_DIGESTS.items():
        assert _digest(simulate(), level) == digest, f"level {level}"


def test_the_default_request_is_the_happy_path():
    client = TestClient(api)
    plain = client.get("/api/pixels").json()
    named = client.get(f"/api/pixels?scenario={DEFAULT_SCENARIO_ID}").json()
    assert plain == named
    assert [s["phase"] for s in plain["trace"]] == [s.phase for s in simulate()]


# --- shared invariants -------------------------------------------------------


def test_trace_invariants():
    assert_trace_invariants(TRACE, PROFILE)
    assert_deterministic(simulate_input_starved)
    assert [s.phase for s in TRACE] == PHASE_ORDER


def test_the_scenario_module_is_pure():
    assert_engine_is_pure(scenarios_module, also_ban=("random",))


def test_it_starts_where_the_happy_path_stands_on_the_panel():
    start = TRACE[0]
    display = next(s for s in simulate() if s.phase == "display")
    for field in (
        "rendered_pixels", "upscaled_pixels", "generated_pixels",
        "displayed_pixels", "input_sample_hz", "displayed_hz",
        "frame_multiplier", "hold_back_ms",
    ):
        assert getattr(start, field) == getattr(display, field), field


# --- what must hold because the render rate fell -----------------------------


def test_input_is_read_once_per_rendered_frame_on_every_step():
    """The scenario's invariant: no input read is ever generated."""
    for s in TRACE:
        assert s.input_sample_hz == s.rendered_frames, f"step {s.step}"
        assert s.input_interval_ms == round(1000 / s.rendered_frames, 3)


def test_the_pixel_ledger_sums_on_every_step():
    for s in TRACE:
        assert s.rendered_pixels + s.upscaled_pixels + s.generated_pixels == s.displayed_pixels
        assert s.pixels_unaccounted == 0
        assert s.displayed_pixels + s.pixels_short_of_panel == PANEL_PIXELS_PER_SECOND
        assert s.displayed_pixels == s.frames_out * OUTPUT_FRAME_PIXELS


def test_the_panel_holds_240_while_the_input_rate_falls():
    """The failure itself: three steps on which the displayed rate does not
    move and the input rate does."""
    held = [BY_PHASE[p] for p in ("steady", "heavier", "ceiling")]
    assert [s.displayed_hz for s in held] == [PANEL_HZ] * 3
    assert [s.pixels_short_of_panel for s in held] == [0, 0, 0]
    assert [s.input_sample_hz for s in held] == [60, 48, 40]
    assert [s.frame_multiplier for s in held] == [4, 5, 6]
    assert [s.rendered_share_den for s in held] == [16, 20, 24]
    holds = [s.hold_back_ms for s in held]
    assert holds == sorted(holds) and holds[0] < holds[-1]


def test_the_input_rate_only_ever_falls():
    rates = [s.input_sample_hz for s in TRACE]
    assert rates == sorted(rates, reverse=True)
    assert len(set(rates)) == len(rates)


def test_when_the_multiplier_runs_out_the_shortfall_is_a_counted_row():
    last = BY_PHASE["starved"]
    assert last.frame_multiplier == max(MULTIPLIERS)
    assert last.frames_out == 180 < PANEL_HZ
    assert last.pixels_short_of_panel == (PANEL_HZ - last.frames_out) * OUTPUT_FRAME_PIXELS
    assert last.pixels_short_of_panel == 497_664_000
    assert last.input_sample_hz == 30


def test_no_step_spends_more_than_the_gpu_second():
    for s in TRACE:
        assert s.render_us + s.upscale_us + s.generate_us + s.unspent_us == SECOND_US
        assert s.unspent_us >= 0


def test_the_multiplier_is_the_smallest_that_fills_the_panel():
    """Dynamic mode, as this twin reads it: never more generated frames
    than the panel needs."""
    for s in TRACE:
        fills = [m for m in MULTIPLIERS if s.rendered_frames * m >= PANEL_HZ]
        assert s.frame_multiplier == (fills[0] if fills else max(MULTIPLIERS))


# --- the API -----------------------------------------------------------------


def test_the_scenario_is_listed_and_served():
    client = TestClient(api)
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == [DEFAULT_SCENARIO_ID, SCENARIO_ID]
    assert listed == [s.model_dump(by_alias=True) for s in SCENARIOS]
    body = client.get(f"/api/pixels?scenario={SCENARIO_ID}").json()
    assert [s["phase"] for s in body["trace"]] == PHASE_ORDER
    assert body["trace"][-1]["pixelsShortOfPanel"] == 497_664_000


def test_an_unknown_scenario_is_a_404():
    client = TestClient(api)
    assert client.get("/api/pixels?scenario=no-such-thing").status_code == 404


def test_the_scenario_says_what_is_sourced_and_cites_only_read_sources():
    assert "twin's reading" in SCENARIO.basis
    assert "NVIDIA" in SCENARIO.basis
    known = {s.url for s in ANATOMY.sources}
    assert SCENARIO.sources and {s.url for s in SCENARIO.sources} <= known


def test_the_prose_is_leveled_and_the_levels_differ():
    for s in TRACE:
        novice = leveled(s, 1).description
        expert = leveled(s, 5).description
        assert novice != s.description != expert
        assert len(novice) > len(expert), f"step {s.step}"
