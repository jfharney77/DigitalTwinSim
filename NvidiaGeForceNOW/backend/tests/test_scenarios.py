"""The path-collapses failure scenario (app/scenarios.py).

The happy path proves the stream can give up resolution to keep its frames
on time. This trace is the case that guarantee does not cover: a path under
the lowest rung. The invariants below are the ones that must hold *because*
the failure happened: the seven stages still sum, and every frame is counted.
"""

from __future__ import annotations

import hashlib
import json

from fastapi.testclient import TestClient

import app.scenarios as scenarios_module
from app.anatomy import ANATOMY
from app.engine import (
    FPS_FLOOR,
    MODE_720P,
    SLACK_US,
    STAGES,
    frame_bits,
    run_queue_dropping,
    simulate,
    transit_us,
)
from app.main import app
from app.scenarios import (
    BITRATE_FLOOR,
    CAPACITY_COLLAPSED,
    HEALTHY,
    HEALTHY_PHASES,
    NVIDIA_MINIMUM_MBPS,
    PATH_COLLAPSES,
    PATH_COLLAPSES_PHASES,
    SCENARIOS,
    SHARED_STEPS,
    frames_produced,
    simulate_path_collapses,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=PATH_COLLAPSES_PHASES, anatomy=ANATOMY)

# sha256 of the happy-path trace over the fields StreamState had before the
# scenario existed, taken before engine.py was edited for it.
HEALTHY_SHA256 = "fa78e815af30b61c4134a43dd0be023e66ee4ae21ef6d14966834ec73af4f128"
SCENARIO_FIELDS = {"framesDropped": 0}


def _at(phase: str):
    return next(s for s in simulate_path_collapses() if s.phase == phase)


# --- the shared invariants ---------------------------------------------------


def test_trace_invariants():
    assert_trace_invariants(simulate_path_collapses(), PROFILE)
    assert_deterministic(simulate_path_collapses)
    assert [s.phase for s in simulate_path_collapses()] == PATH_COLLAPSES_PHASES


def test_the_scenario_module_is_as_pure_as_the_engine():
    assert_engine_is_pure(scenarios_module)


# --- the happy path is untouched ----------------------------------------------


def test_the_happy_path_is_byte_identical_to_before():
    dumped = [s.model_dump(by_alias=True) for s in simulate()]
    for d in dumped:
        for field, default in SCENARIO_FIELDS.items():
            assert d.pop(field) == default
    blob = json.dumps(dumped, sort_keys=True, ensure_ascii=False)
    assert hashlib.sha256(blob.encode()).hexdigest() == HEALTHY_SHA256
    assert [s.phase for s in simulate()] == HEALTHY_PHASES


def test_the_failure_shares_the_happy_path_up_to_the_steady_second():
    healthy = simulate()
    failing = simulate_path_collapses()
    assert failing[:SHARED_STEPS] == healthy[:SHARED_STEPS]
    assert failing[SHARED_STEPS - 1].phase == "steady"
    assert failing[SHARED_STEPS].description != healthy[SHARED_STEPS].description


# --- what must hold because the failure happened -------------------------------


def test_the_path_really_is_below_the_lowest_rung():
    """The failure's precondition: capacity under the floor's bitrate, and
    the floor's bitrate under the connection NVIDIA asks for at that mode."""
    floor = _at("adapt")
    assert (floor.stream_width, floor.stream_height) == MODE_720P
    assert floor.stream_fps == FPS_FLOOR
    assert floor.link_capacity_mbps < floor.bitrate_mbps < NVIDIA_MINIMUM_MBPS
    assert floor.link_capacity_mbps == CAPACITY_COLLAPSED / 1_000_000
    assert floor.bitrate_mbps == BITRATE_FLOOR / 1_000_000


def test_the_seven_stages_still_sum_to_the_round_trip_on_every_step():
    for s in simulate_path_collapses():
        stages = [getattr(s, f"{stage}_us") for stage in STAGES]
        assert s.round_trip_us == sum(stages), f"step {s.step} ({s.phase})"
        assert s.network_us == s.uplink_us + s.downlink_us


def test_the_collapse_costs_half_a_second_and_it_is_all_downlink():
    collapse = _at("degrade")
    steady = _at("steady")
    assert collapse.round_trip_us == 507_751
    assert collapse.queue_delay_us == 425_001
    assert collapse.frames_past_deadline == 11
    grown = collapse.round_trip_us - steady.round_trip_us
    assert grown == collapse.downlink_us - steady.downlink_us
    for stage in STAGES:
        if stage != "downlink":
            assert getattr(collapse, f"{stage}_us") == getattr(steady, f"{stage}_us")


def test_frames_are_dropped_and_every_frame_is_counted():
    """THE point. Sent plus dropped equals produced, with nothing missing."""
    trace = simulate_path_collapses()
    assert [s.frames_dropped for s in trace][SHARED_STEPS:] == [0, 35, 55, 55]
    assert all(s.frames_dropped == 0 for s in trace[:SHARED_STEPS])
    end = trace[-1]
    assert end.frames_sent == 192
    assert end.frames_dropped == 55
    assert end.frames_sent + end.frames_dropped == frames_produced() == 247


def test_the_dropped_count_is_recomputed_from_the_queue():
    bits = frame_bits(BITRATE_FLOOR, FPS_FLOOR)
    backlog = _at("degrade").queue_delay_us * CAPACITY_COLLAPSED // 1_000_000
    first = run_queue_dropping(
        [bits] * 54, CAPACITY_COLLAPSED, fps=FPS_FLOOR, backlog_bits=backlog
    )
    assert (first["sent"], first["dropped"]) == (19, 35)
    steady = run_queue_dropping([bits] * 60, CAPACITY_COLLAPSED, fps=FPS_FLOOR)
    assert (steady["sent"], steady["dropped"]) == (40, 20)
    assert steady["sent"] + steady["dropped"] == 60


def test_no_frame_is_late_once_the_sender_drops():
    """A frame that is sent at the floor waits no longer than the slack."""
    late = [s.frames_past_deadline for s in simulate_path_collapses()]
    assert late[SHARED_STEPS:] == [11, 11, 11, 11]
    for phase in ("adapt", "starve"):
        assert _at(phase).queue_delay_us <= SLACK_US


def test_dropping_never_stops_while_the_path_stays_collapsed():
    """Unlike the happy path's step down, the floor does not cure it."""
    assert _at("starve").frames_dropped - _at("adapt").frames_dropped == 20
    bits = frame_bits(BITRATE_FLOOR, FPS_FLOOR)
    assert transit_us(bits, CAPACITY_COLLAPSED) > 1_000_000 // FPS_FLOOR


def test_the_delivered_round_trip_at_the_floor():
    for phase in ("adapt", "starve"):
        s = _at(phase)
        assert 61_000 <= s.round_trip_us < 61_010
        assert s.downlink_us == 10_000 + 25_000 + s.queue_delay_us


def test_the_device_counters_do_not_move():
    for s in simulate_path_collapses():
        assert s.game_data_on_device_gb == 0
        assert s.render_watts_at_device == 0
    assert _at("end").game_data_in_cloud_gb == 148.02


def test_the_prose_quotes_the_numbers_the_queue_computed():
    for phase, quoted in {
        "degrade": ["11", "425", "507.75"],
        "adapt": ["54", "19", "35", "61 ms"],
        "starve": ["40", "20", "192", "55", "247"],
        "end": ["247", "192", "55", "11"],
    }.items():
        text = _at(phase).description
        for number in quoted:
            assert number in text, (phase, number)


def test_the_scenario_says_what_is_documented_and_what_is_its_reading():
    failing = next(s for s in SCENARIOS if s.id == PATH_COLLAPSES)
    assert "Documented" in failing.basis and "reading" in failing.basis
    assert failing.sources and all(s.url.startswith("https://") for s in failing.sources)
    assert "reading" in _at("adapt").description


# --- the HTTP layer -------------------------------------------------------------


def test_the_endpoints():
    client = TestClient(app)
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == [HEALTHY, PATH_COLLAPSES]

    plain = client.get("/api/stream").json()
    assert plain["scenario"] == HEALTHY
    assert plain == client.get(f"/api/stream?scenario={HEALTHY}").json()
    assert len(plain["trace"]) == 13

    failing = client.get(f"/api/stream?scenario={PATH_COLLAPSES}").json()
    assert failing["scenario"] == PATH_COLLAPSES
    assert [s["phase"] for s in failing["trace"]] == PATH_COLLAPSES_PHASES
    assert failing["trace"][-1]["framesDropped"] == 55
    assert failing["intro"] != plain["intro"]

    assert client.get("/api/stream?scenario=nope").status_code == 404
    for level in (1, 3, 5):
        r = client.get(f"/api/stream?scenario={PATH_COLLAPSES}&level={level}")
        assert r.status_code == 200
