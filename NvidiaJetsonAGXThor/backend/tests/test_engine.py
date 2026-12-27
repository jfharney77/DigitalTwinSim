"""Full-trace invariants for the Jetson AGX Thor loop engine: assert over
the whole simulate() trace, no HTTP layer. The test names state the claims."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    ACTIONS_PER_CHUNK,
    DECODE_US,
    ENCODE_US,
    ENVELOPE_MAX_W,
    ENVELOPE_MIN_W,
    INFERENCE_PHASES,
    PERIOD_US,
    ROUND_TRIP_US,
    arithmetic,
    break_even_round_trip_us,
    missed,
    network_hops,
    offloaded_total_us,
    onboard_inference_us,
    power_modes,
    remote_inference_us,
    simulate,
    work_us,
    work_us_at_cap,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = ["tick", "sense", "ingest", "reason", "act", "check", "actuate", "slack"]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
BY_ID = {r.id: r for r in ANATOMY.regions}
OFF_ROBOT = {r.id for r in ANATOMY.regions if r.tile in ("radio", "offboard")}
NETWORK = {r.id for r in ANATOMY.regions if r.kind == "network"}


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)
    assert_deterministic(arithmetic)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


def test_every_phase_is_exactly_one_stage():
    assert [s.phase for s in simulate()] == PHASE_ORDER


# --- the time ledger --------------------------------------------------------

def test_the_stages_sum_exactly_to_the_period():
    """The identity, in integer microseconds, with no tolerance."""
    trace = simulate()
    assert all(isinstance(s.duration_us, int) for s in trace)
    assert sum(s.duration_us for s in trace) == PERIOD_US
    assert trace[-1].cumulative_us == PERIOD_US


def test_the_ledger_is_a_running_sum():
    trace = simulate()
    assert trace[0].elapsed_us == 0
    for s in trace:
        assert s.cumulative_us == s.elapsed_us + s.duration_us, s.step
        assert s.slack_us == PERIOD_US - s.cumulative_us, s.step
    for a, b in zip(trace, trace[1:]):
        assert b.elapsed_us == a.cumulative_us


def test_the_slack_is_derived_not_chosen():
    """Slack is the period minus the work, and there is some."""
    trace = simulate()
    slack = trace[-1]
    assert slack.phase == "slack"
    assert slack.duration_us == PERIOD_US - work_us()
    assert slack.duration_us > 0
    assert work_us() == sum(s.duration_us for s in trace[:-1])


# --- the hero counters, both halves -----------------------------------------

def test_no_deadline_is_missed_on_the_robot():
    """deadlinesMissed is 0 on every step, and it is the computed value:
    the running total never passes the period."""
    for s in simulate():
        assert s.deadlines_missed == 0, s.step
        assert s.deadlines_missed == missed(s.cumulative_us), s.step
        assert s.cumulative_us <= PERIOD_US, s.step


def test_no_stage_leaves_the_robot():
    """networkHopsInLoop is 0 on every step, and the map agrees: no stage
    lights the radio, the round trip or the remote GPU."""
    for s in simulate():
        assert s.network_hops_in_loop == 0, s.step
        assert not OFF_ROBOT & set(s.active_regions), s.step
        assert network_hops(s.active_regions) == 0, s.step


def test_the_hop_counter_can_count():
    """The counter is not a constant: handed a stage that lights the round
    trip, it counts it. (Otherwise the zero above proves nothing.)"""
    assert NETWORK, "the map must draw the network so there is something to cross"
    assert network_hops(["wifi", "round-trip", "remote-gpu"]) == 1
    assert network_hops(["gpu", "lpddr5x"]) == 0
    assert missed(PERIOD_US) == 0 and missed(PERIOD_US + 1) == 1


def test_the_offloaded_loop_takes_two_hops_and_misses():
    """The counterfactual, run through the same ledger: out and back across
    the link, and past the period."""
    trace = simulate()
    final = trace[-1]
    assert final.cf_network_hops == 2
    assert final.cf_deadlines_missed == 1
    assert final.cf_cumulative_us == offloaded_total_us() > PERIOD_US
    assert final.cf_overrun_us == offloaded_total_us() - PERIOD_US
    running = 0
    for s in trace:
        running += s.cf_duration_us
        assert s.cf_cumulative_us == running, s.step
        assert s.cf_deadlines_missed == missed(running), s.step
    hops = [s.cf_network_hops for s in trace]
    assert hops == sorted(hops)


def test_only_inference_differs_in_the_counterfactual():
    """Offloading moves the model and nothing else: every other stage costs
    the same in both ledgers, and the hops are taken in the inference
    stages."""
    trace = simulate()
    for a, b in zip([None, *trace], trace):
        took_hop = b.cf_network_hops - (a.cf_network_hops if a else 0)
        if b.phase in INFERENCE_PHASES:
            assert took_hop == 1, b.step
        else:
            assert took_hop == 0, b.step
            if b.phase != "slack":
                assert b.cf_duration_us == b.duration_us, b.step
    assert trace[-1].cf_duration_us == 0  # nothing left to be slack


def test_the_remote_gpu_is_faster_and_still_loses():
    """Honesty check: the counterfactual is not rigged with a slow server.
    The remote GPU's time is NVIDIA's published figure for the same model
    on a server GPU, it beats the module, and the round trip is what loses."""
    from app.engine import NVIDIA_REMOTE_US

    assert remote_inference_us() == NVIDIA_REMOTE_US == 24_700
    assert remote_inference_us() < onboard_inference_us()
    saved = onboard_inference_us() - remote_inference_us()
    spent = ROUND_TRIP_US + ENCODE_US + DECODE_US
    assert spent > saved
    assert offloaded_total_us() - work_us() == spent - saved


def test_offloading_fits_exactly_when_the_round_trip_is_short_enough():
    """The boundary, both sides: at the break-even round trip the offloaded
    cycle fits, one microsecond more and it misses."""
    edge = break_even_round_trip_us()
    assert 0 < edge < ROUND_TRIP_US
    assert missed(offloaded_total_us(edge)) == 0
    assert missed(offloaded_total_us(edge + 1)) == 1
    assert offloaded_total_us(edge) == PERIOD_US
    # A wired tether would win outright.
    assert offloaded_total_us(2_000) < work_us()


# --- the honest cost --------------------------------------------------------

def test_on_board_inference_is_the_longest_stage():
    """The action-head stage holds the unique longest dwell and the longest
    duration, and inference is most of the cycle. The total is NVIDIA's
    published end-to-end figure (DCI-020, 5 December 2026)."""
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == max_cost]
    assert len(longest) == 1 and longest[0].phase == "act"
    assert longest[0].duration_us == max(s.duration_us for s in trace)
    assert onboard_inference_us() == 39_900
    assert onboard_inference_us() > PERIOD_US // 2


def test_the_inference_split_is_the_published_breakdown():
    """NVIDIA's Jetson AI Lab recipe for GR00T N1.7 on Thor, TensorRT
    optimized + mixed NVFP4 in MAXN: backbone 13.6 ms, action head 17.2 ms,
    39.9 ms end to end. The backbone stage is the backbone figure; the
    action stage carries the action head and the unattributed rest of the
    call, so nothing NVIDIA measured is dropped. The remote split has no
    published breakdown and keeps the on-board proportion."""
    from app.engine import (
        NVIDIA_ACTION_HEAD_US,
        NVIDIA_BACKBONE_US,
        NVIDIA_E2E_US,
        REMOTE_ACT_US,
        REMOTE_REASON_US,
    )

    by_phase = {s.phase: s for s in simulate()}
    assert (NVIDIA_BACKBONE_US, NVIDIA_ACTION_HEAD_US, NVIDIA_E2E_US) == (
        13_600, 17_200, 39_900)
    assert by_phase["reason"].duration_us == NVIDIA_BACKBONE_US
    assert by_phase["act"].duration_us == NVIDIA_E2E_US - NVIDIA_BACKBONE_US == 26_300
    assert by_phase["act"].duration_us >= NVIDIA_ACTION_HEAD_US
    assert by_phase["reason"].duration_us + by_phase["act"].duration_us == NVIDIA_E2E_US
    assert REMOTE_REASON_US + REMOTE_ACT_US == remote_inference_us() == 24_700
    assert abs(REMOTE_REASON_US * 26_300 - REMOTE_ACT_US * 13_600) <= 26_300 * 100


def test_nvidias_slower_published_configurations_would_miss():
    """No constant was tuned to rescue the loop: with the twin's other
    stages unchanged, only NVIDIA's mixed NVFP4 figures fit the period.
    Its FP8, unquantized TensorRT and N1.6 figures do not."""
    other = work_us() - onboard_inference_us()
    assert other == 7_000
    for fits_ms in (39.9, 35.6):
        assert other + int(fits_ms * 1000) <= PERIOD_US
    for misses_ms in (44.0, 76.8, 81.0, 92.0, 100.5, 106.8):
        assert other + int(misses_ms * 1000) > PERIOD_US


def test_the_power_table_names_nvidias_stock_modes():
    """Jetson Linux 39.2 lists MAXN, 120W (default), 90W and 70W for the
    T5000. The rows carry those names; 40 W is no stock mode."""
    rows = {r.cap_watts: r.source for r in power_modes()}
    assert rows[130].startswith("MAXN") and "no power budget" in rows[130]
    assert rows[120].startswith("120W") and "default" in rows[120]
    assert rows[90].startswith("90W") and rows[70].startswith("70W")
    assert "no stock mode" in rows[40]


def test_inference_runs_on_the_gpu_and_the_check_does_not():
    for s in simulate():
        assert ("gpu" in s.active_regions) == (s.phase in INFERENCE_PHASES), s.step
    by_phase = {s.phase: s for s in simulate()}
    assert "cpu" in by_phase["check"].active_regions
    assert "cpu" in by_phase["tick"].active_regions


def test_the_loop_begins_at_the_sensors_and_ends_at_the_actuators():
    by_phase = {s.phase: s for s in simulate()}
    sensors = {r.id for r in ANATOMY.regions if r.kind == "sensor"}
    actuators = {r.id for r in ANATOMY.regions if r.kind == "actuator"}
    assert sensors <= set(by_phase["sense"].active_regions)
    assert actuators <= set(by_phase["actuate"].active_regions)
    for s in simulate():
        if s.phase != "actuate":
            assert not actuators & set(s.active_regions), s.step
    # The CAN bus carries traffic both ways.
    assert "can" in by_phase["sense"].active_regions
    assert "can" in by_phase["actuate"].active_regions


def test_storage_is_never_in_the_loop():
    for s in simulate():
        assert "nvme" not in s.active_regions, s.step


# --- power ------------------------------------------------------------------

def test_the_energy_ledger_closes():
    """Energy is watts times microseconds, an integer number of microjoules,
    summed stage by stage with no tolerance."""
    running = 0
    for s in simulate():
        running += s.module_watts * s.duration_us
        assert s.energy_uj == running, s.step
    assert arithmetic().energy_per_cycle_uj == running == 5_077_100


def test_the_module_stays_inside_nvidias_envelope():
    trace = simulate()
    for s in trace:
        assert s.module_watts <= ENVELOPE_MAX_W, s.step
        assert s.module_watts >= ENVELOPE_MIN_W, s.step
    a = arithmetic()
    assert (ENVELOPE_MIN_W, ENVELOPE_MAX_W) == (40, 130)
    assert a.average_watts == round(a.energy_per_cycle_uj / PERIOD_US, 2)
    assert ENVELOPE_MIN_W < a.average_watts < ENVELOPE_MAX_W


def test_power_peaks_in_inference_and_the_fan_runs_with_it():
    trace = simulate()
    peak = max(trace, key=lambda s: s.module_watts)
    assert peak.phase == "reason"
    for s in trace:
        assert ("fan" in s.active_regions) == (s.module_watts >= 100), s.step
        assert (s.module_watts >= 100) == (s.phase in INFERENCE_PHASES), s.step


def test_a_lower_power_cap_lowers_the_loop_rate():
    """The secondary lesson, as arithmetic: work per cycle never shrinks as
    the cap falls, the full envelope leaves the ledger unchanged, and the
    bottom of the range no longer fits the period."""
    assert work_us_at_cap(ENVELOPE_MAX_W) == work_us()
    caps = sorted({40, 55, 70, 90, 110, 120, 130})
    works = [work_us_at_cap(c) for c in caps]
    assert works == sorted(works, reverse=True)
    assert work_us_at_cap(ENVELOPE_MIN_W) > PERIOD_US
    rows = {r.cap_watts: r for r in power_modes()}
    assert rows[130].fits_period and rows[120].fits_period
    assert not rows[70].fits_period and not rows[40].fits_period
    for r in rows.values():
        assert r.fits_period == (r.work_us <= PERIOD_US)
        assert r.max_rate_hz == round(1_000_000 / r.work_us, 2)
    assert rows[40].max_rate_hz < rows[70].max_rate_hz < rows[130].max_rate_hz


def test_the_arithmetic_block_is_the_trace():
    a = arithmetic()
    trace = simulate()
    assert a.period_us == PERIOD_US and a.rate_hz == 20.0
    assert a.work_us == trace[-2].cumulative_us == 46_900
    assert a.slack_us == trace[-1].duration_us == 3_100
    assert a.offloaded_total_us == trace[-1].cf_cumulative_us == 65_700
    assert a.offloaded_overrun_us == trace[-1].cf_overrun_us == 15_700
    assert a.break_even_round_trip_us == 14_300
    assert a.actions_per_chunk == ACTIONS_PER_CHUNK == 40
