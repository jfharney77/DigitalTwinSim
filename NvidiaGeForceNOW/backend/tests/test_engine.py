"""Full-trace invariants for the GeForce NOW stream engine: assert over the
whole simulate() trace, no HTTP layer. The test names state the claims."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    BITRATE_4K,
    BITRATE_ADAPTED,
    BITS_PER_PIXEL,
    CAPACITY_DEGRADED,
    CAPACITY_GOOD,
    DEFAULT_ROUTE,
    FPS,
    MODE_1080P,
    MODE_4K,
    NETWORK_LIMIT_US,
    NETWORK_STAGES,
    PROPAGATION_US,
    REACTION_FRAMES,
    ROUTES,
    SLACK_US,
    STAGES,
    STREAMING_STAGES,
    _steps,
    arithmetic,
    data_ledger,
    frame_bits,
    local_ledger,
    power_ledger,
    raw_bps,
    round_trip_us,
    run_queue,
    simulate,
    stage_ledger,
    transit_us,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "idle", "connect", "launch", "input", "render", "encode", "downlink",
    "decode", "photon", "steady", "degrade", "adapt", "end",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
DEVICE = {r.id for r in ANATOMY.regions if r.zone == "device"}
CLOUD = {r.id for r in ANATOMY.regions if r.zone == "cloud"}
BY_KIND = {r.kind: r.id for r in ANATOMY.regions}
CLICK_PHASES = ["input", "render", "encode", "downlink", "decode", "photon"]


def _at(phase: str):
    return next(s for s in simulate() if s.phase == phase)


def _stages(s) -> dict[str, int]:
    return {stage: getattr(s, f"{stage}_us") for stage in STAGES}


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_every_phase_appears_once_in_order():
    assert [s.phase for s in simulate()] == PHASE_ORDER


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


# ---- The one idea: the round trip is a budget that sums exactly -------------


def test_the_round_trip_is_the_sum_of_its_seven_stages_on_every_step():
    """Integer microseconds, no tolerance."""
    for s in simulate():
        assert s.round_trip_us == sum(_stages(s).values()), s.step
        assert s.network_us == s.uplink_us + s.downlink_us, s.step


def test_the_ledger_fills_one_stage_at_a_time_and_never_shrinks_mid_click():
    """Following the click, each phase adds its own stage and changes none
    of the earlier ones."""
    reached = {"input": 2, "render": 3, "encode": 4, "downlink": 5, "decode": 6, "photon": 7}
    full = stage_ledger()
    for phase in CLICK_PHASES:
        got = _stages(_at(phase))
        for i, stage in enumerate(STAGES):
            want = full[stage] if i < reached[phase] else 0
            assert got[stage] == want, (phase, stage)
    totals = [_at(p).round_trip_us for p in CLICK_PHASES]
    assert totals == sorted(totals) and len(set(totals)) == len(totals)


def test_the_closed_round_trip_is_42_500_microseconds():
    s = _at("photon")
    assert _stages(s) == {
        "input": 1_000, "uplink": 10_000, "render": 7_000, "encode": 3_000,
        "downlink": 13_500, "decode": 3_000, "display": 5_000,
    }
    assert s.round_trip_us == 42_500
    assert all(v > 0 for v in _stages(s).values()), "every stage was paid for"


def test_no_click_is_in_flight_before_the_game_or_after_the_session():
    for s in simulate():
        if s.phase in ("idle", "connect", "launch", "end"):
            assert s.round_trip_us == 0, s.step


def test_the_network_spends_most_of_the_budget():
    """More than half, and more than any other stage or all the rig's
    stages together."""
    s = _at("photon")
    assert 2 * s.network_us > s.round_trip_us
    assert s.network_us > s.render_us + s.encode_us + s.decode_us
    stages = _stages(s)
    assert max(stages, key=stages.get) == "downlink"


def test_the_downlink_is_distance_plus_serialization_plus_queue():
    """Recomputed from its parts, not copied."""
    s = _at("photon")
    bits = frame_bits(BITRATE_4K, FPS)
    assert bits == 350_000
    assert s.downlink_us == PROPAGATION_US + transit_us(bits, CAPACITY_GOOD)
    assert transit_us(bits, CAPACITY_GOOD) == 3_500
    assert s.queue_delay_us == 0
    assert s.uplink_us == PROPAGATION_US


def test_a_local_gaming_pc_would_pay_only_three_of_the_stages():
    """The counterfactual comes from the same ledger with the streaming
    stages removed, and the difference is what streaming costs."""
    local = local_ledger()
    assert {k for k, v in local.items() if v == 0} == set(STREAMING_STAGES)
    assert round_trip_us(local) == 13_000 == arithmetic().local_round_trip_us
    cost = _at("photon").round_trip_us - round_trip_us(local)
    assert cost == 29_500
    streamed = stage_ledger()
    assert cost == sum(streamed[k] for k in STREAMING_STAGES)
    assert set(NETWORK_STAGES) < set(STREAMING_STAGES)


def test_more_network_latency_moves_only_the_network_stages():
    """At NVIDIA's 80 ms limit the same function gives 102.5 ms, and every
    stage the rig or the device owns is unchanged."""
    near, far = stage_ledger(), stage_ledger(propagation_us=NETWORK_LIMIT_US // 2)
    assert NETWORK_LIMIT_US == 80_000
    assert round_trip_us(far) == 102_500 == arithmetic().round_trip_at_limit_us
    for stage in STAGES:
        if stage in NETWORK_STAGES:
            assert far[stage] - near[stage] == 30_000
        else:
            assert far[stage] == near[stage]


def test_the_downlink_is_the_longest_stage():
    trace = simulate()
    top = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == top]
    assert len(longest) == 1 and longest[0].phase == "downlink"


# ---- The bit ledger -----------------------------------------------------------


def test_raw_pixels_per_second_are_computed_from_the_mode():
    assert raw_bps(MODE_4K, FPS) == 3840 * 2160 * 120 * 24 == 23_887_872_000
    assert raw_bps(MODE_1080P, FPS) == 5_971_968_000
    assert BITS_PER_PIXEL == 24
    for s in simulate():
        want = s.stream_width * s.stream_height * s.stream_fps * BITS_PER_PIXEL
        assert s.raw_mbps == round(want / 1e6, 1), s.step


def test_the_compression_ratio_is_raw_over_sent():
    for s in simulate():
        if s.bitrate_mbps:
            raw = s.stream_width * s.stream_height * s.stream_fps * BITS_PER_PIXEL
            assert s.compression_ratio == round(raw / (s.bitrate_mbps * 1e6), 1), s.step
            assert s.compression_ratio > 100
        else:
            assert s.compression_ratio == 0 and s.raw_mbps == 0, s.step
    assert _at("encode").compression_ratio == 568.8
    assert _at("adapt").compression_ratio == 331.8


def test_a_static_screen_costs_fewer_bits_than_gameplay():
    assert _at("launch").bitrate_mbps < _at("encode").bitrate_mbps
    assert _at("launch").compression_ratio > _at("encode").compression_ratio


def test_the_stream_fits_the_connection_nvidia_asks_for():
    """NVIDIA asks for 45 Mbit/s for 4K at 120 fps; the twin's stream is
    under it. Input is a thousandth of the video."""
    assert BITRATE_4K < 45_000_000
    for s in simulate():
        if s.phase in CLICK_PHASES + ["steady"]:
            assert s.bitrate_mbps == 42 and s.link_capacity_mbps == 100
            assert s.input_up_kbps * 1000 <= s.bitrate_mbps * 1e6 / 1000


# ---- Frames against the deadline -------------------------------------------------


def test_no_frame_is_late_on_a_path_that_outruns_the_stream():
    steady = _at("steady")
    assert steady.frames_past_deadline == 0
    assert steady.frames_sent == 1 + FPS
    assert run_queue([frame_bits(BITRATE_4K, FPS)] * FPS, CAPACITY_GOOD) == {
        "late": 0, "backlog": 0, "peak": 0,
    }


def test_the_capacity_drop_is_real():
    """Lateness proves nothing unless the stream really exceeded the path."""
    d = _at("degrade")
    assert d.link_capacity_mbps == 24 < d.bitrate_mbps == 42
    assert d.link_capacity_mbps < _at("steady").link_capacity_mbps


def test_frames_past_deadline_is_recomputed_from_the_queue():
    """Run the queue model again, step by step, from the raw steps."""
    late = backlog = 0
    for raw, s in zip(_steps(), simulate()):
        if raw["frames"]:
            q = run_queue(
                [frame_bits(raw["bitrate"], FPS)] * raw["frames"],
                raw["capacity"], backlog_bits=backlog,
            )
            late += q["late"]
            backlog = q["backlog"]
        assert s.frames_past_deadline == late, s.step
    assert backlog == 0, "the queue is empty at the end"


def test_nine_frames_are_late_before_the_stream_reacts():
    d = _at("degrade")
    assert d.frames_past_deadline == 9
    assert d.frames_sent - _at("steady").frames_sent == REACTION_FRAMES == 12
    # By hand: the backlog grows 150,000 bit a frame; a frame is late once
    # the bits ahead of it exceed slack x capacity = 384,000 bit.
    growth = frame_bits(BITRATE_4K, FPS) - CAPACITY_DEGRADED // FPS
    assert growth == 150_000
    threshold = SLACK_US * CAPACITY_DEGRADED // 1_000_000
    assert threshold == 384_000
    assert sum(1 for n in range(REACTION_FRAMES) if n * growth > threshold) == 9
    assert d.queue_delay_us == 75_000
    assert d.round_trip_us == 128_583 and d.downlink_us == 10_000 + 14_583 + 75_000


def test_the_delay_is_all_in_the_downlink():
    """Nothing in the data center or on the device got slower."""
    before, during = _stages(_at("steady")), _stages(_at("degrade"))
    for stage in STAGES:
        if stage == "downlink":
            assert during[stage] > before[stage]
        else:
            assert during[stage] == before[stage], stage


def test_the_stream_adapts_resolution_and_bitrate_and_keeps_its_frame_rate():
    a, d = _at("adapt"), _at("degrade")
    assert (a.stream_width, a.stream_height) == MODE_1080P
    assert (d.stream_width, d.stream_height) == MODE_4K
    assert a.stream_fps == d.stream_fps == FPS
    assert a.bitrate_mbps * 1e6 == BITRATE_ADAPTED < CAPACITY_DEGRADED
    assert a.bitrate_mbps < a.link_capacity_mbps == d.link_capacity_mbps


def test_adapting_drains_the_queue_and_stops_the_lateness():
    a = _at("adapt")
    assert a.frames_past_deadline == 38
    assert a.queue_delay_us == 0
    assert a.round_trip_us == 43_250
    # Once drained, another second at the adapted rate loses nothing.
    again = run_queue([frame_bits(BITRATE_ADAPTED, FPS)] * FPS, CAPACITY_DEGRADED)
    assert again["late"] == 0 and again["backlog"] == 0
    assert _at("end").frames_past_deadline == 38
    assert _at("end").frames_sent == 241


def test_not_adapting_would_stall():
    """The counterfactual from the same queue: hold 42 Mbit/s into a
    24 Mbit/s path and the backlog never drains."""
    bits = frame_bits(BITRATE_4K, FPS)
    one = run_queue([bits] * FPS, CAPACITY_DEGRADED)
    two = run_queue([bits] * (2 * FPS), CAPACITY_DEGRADED)
    assert one["late"] == 117 == arithmetic().late_frames_without_adapting
    assert arithmetic().stall_without_adapting_us == 750_000
    assert two["backlog"] == 2 * one["backlog"] > 0
    assert two["late"] > 2 * 100
    assert one["late"] > 3 * _at("adapt").frames_past_deadline


def test_lateness_only_ever_comes_from_the_capacity_drop():
    trace = simulate()
    for a, b in zip(trace, trace[1:]):
        assert b.frames_past_deadline >= a.frames_past_deadline
        assert b.frames_sent >= a.frames_sent
        if b.frames_past_deadline > a.frames_past_deadline:
            assert b.phase in ("degrade", "adapt"), b.step
    assert trace[-1].frames_past_deadline > 0, "the cost must be shown"


# ---- What never reaches the device ----------------------------------------------


def test_no_game_data_is_ever_on_the_device():
    for s in simulate():
        assert s.game_data_on_device_gb == 0, f"step {s.step} ({s.phase})"


def test_no_rendering_watt_is_ever_drawn_at_the_device():
    for s in simulate():
        assert s.render_watts_at_device == 0, f"step {s.step} ({s.phase})"


def test_the_session_demonstrably_does_work():
    """Zero at the device proves nothing unless work happened."""
    trace = simulate()
    assert trace[-1].game_data_in_cloud_gb > 100
    assert max(s.cloud_watts for s in trace) > 400
    assert trace[-1].frames_sent > 200


def test_the_data_ledger_is_recomputed_from_the_placements():
    total = 0.0
    for raw, s in zip(_steps(), simulate()):
        for kind, gb in raw["placements"]:
            if ROUTES.get(kind, DEFAULT_ROUTE) == "cloud":
                total += gb
        assert abs(s.game_data_in_cloud_gb - total) < 1e-9, s.step


def test_an_unrouted_placement_would_land_on_the_device():
    """The zero is not a copy. A kind of data the ledger has no route for
    lands on the device, as with a local install, and the counter moves."""
    assert DEFAULT_ROUTE == "device"
    assert data_ledger([("install", 148.0)]) == {"cloud": 148.0, "device": 0.0}
    assert data_ledger([("local-install", 148.0)])["device"] == 148.0
    kinds = {kind for raw in _steps() for kind, _ in raw["placements"]}
    assert kinds and kinds <= set(ROUTES)
    assert "device" not in ROUTES.values()


def test_the_power_ledger_is_recomputed_from_the_map():
    for raw, s in zip(_steps(), simulate()):
        assert set(raw["loads"]) <= CLOUD, s.step
        assert abs(s.cloud_watts - sum(raw["loads"].values())) < 1e-9, s.step


def test_a_load_on_the_device_would_move_the_device_counter():
    assert power_ledger({"gpu": 300.0}) == {"cloud": 300.0, "device": 0.0}
    assert power_ledger({"gpu-space": 300.0}) == {"cloud": 0.0, "device": 300.0}
    assert power_ledger({"a-gpu-in-the-laptop": 300.0})["device"] == 300.0


def test_the_empty_gpu_space_is_never_lit():
    ghost = BY_KIND["ghost"]
    for s in simulate():
        assert ghost not in s.active_regions, s.step


def test_the_device_holds_one_volatile_frame_while_streaming():
    for s in simulate():
        if s.session_status == "streaming":
            assert s.device_frame_mb == round(s.stream_width * s.stream_height * 4 / 1e6, 1)
        else:
            assert s.device_frame_mb == 0, s.step
    assert _at("decode").device_frame_mb == 33.2


def test_the_game_launches_inside_the_data_center():
    launch = _at("launch")
    assert launch.game_data_in_cloud_gb == 148
    assert {BY_KIND["storage"], BY_KIND["game"], BY_KIND["gpu"]} <= set(launch.active_regions)


# ---- The map follows the click ---------------------------------------------------


def test_each_stage_lights_the_region_that_does_it():
    lit = {p: set(_at(p).active_regions) for p in CLICK_PHASES}
    assert {BY_KIND["input"], BY_KIND["uplink"]} <= lit["input"]
    assert {BY_KIND["game"], BY_KIND["gpu"]} <= lit["render"]
    assert BY_KIND["encoder"] in lit["encode"]
    assert BY_KIND["downlink"] in lit["downlink"]
    assert lit["decode"] == {BY_KIND["decoder"]}
    assert BY_KIND["display"] in lit["photon"]
    # Nothing on the device works while the rig renders and encodes.
    assert not DEVICE & (lit["render"] | lit["encode"])
    # Nothing in the data center works while the device decodes.
    assert not CLOUD & lit["decode"]


def test_the_closed_loop_lights_every_region_on_the_path_and_no_other():
    loop = {
        BY_KIND[k] for k in (
            "input", "uplink", "edge", "game", "gpu", "encoder", "downlink",
            "decoder", "display",
        )
    }
    assert set(_at("photon").active_regions) == loop


def test_the_rig_draws_power_exactly_while_it_is_assigned():
    for s in simulate():
        assigned = s.session_status in ("starting", "streaming")
        assert (s.cloud_watts > 0) == assigned, s.step
    start, end = simulate()[0], simulate()[-1]
    assert not CLOUD & set(start.active_regions)
    assert not CLOUD & set(end.active_regions)
    assert end.session_status == "ended" and end.device_frame_mb == 0
