"""The synchronous-training pace model (DCI-012, MODEL.md): the helpers
against closed forms and hand calculations, then the engine against the
model's invariants on every tick."""

from __future__ import annotations

import math

import pytest

from app import pace
from app.constants import value as C
from app.engine import fan_wall_pmax_w, simulate
from app.models import Environment, Scenario, Workload
from app.presets import GUIDED_SCENARIOS, TRAINING, XE7745_8GPU, XE9680_B200, XE9712_FULL
from twinkit.testing import assert_engine_is_pure

SYNC = TRAINING.model_copy(update={"parallelism": "sync_training"})


def hot_7745(workload: Workload, inlet: float = 30.0) -> Scenario:
    return Scenario(config=XE7745_8GPU, workload=workload,
                    environment=Environment(inlet_c=inlet), duration_s=900)


# --- Helpers against closed forms -------------------------------------------

def test_pace_module_is_pure():
    assert_engine_is_pure(pace)


def test_a_twenty_percent_power_clamp_costs_about_nine_percent_of_clock():
    assert pace.clock_fraction(0.8, 2.5) == pytest.approx(0.8 ** 0.4)
    assert pace.clock_fraction(0.8, 2.5) == pytest.approx(0.9146, abs=1e-4)
    assert pace.clock_fraction(1.0, 2.5) == 1.0


def test_step_time_limits():
    assert pace.step_time(1.0, 0.3) == 1.0            # full clock: t0
    assert pace.step_time(0.5, 0.0) == 2.0            # nothing memory-bound: 1/phi
    assert pace.step_time(0.5, 1.0) == 1.0            # all memory-bound: clock does nothing
    assert pace.step_time(0.5, 0.3) == pytest.approx(0.7 / 0.5 + 0.3)


def test_the_original_ledger_is_the_model_at_alpha_one_and_no_memory_share():
    clamps = [1.0, 0.9, 0.55, 0.2]
    _, times, _ = pace.sync_step(clamps, [1] * 4, 1.0, 0.0, 0.0)
    assert pace.pace_independent(times, [1] * 4) == pytest.approx(sum(clamps) / 4, abs=1e-15)


# Expected maximum of N independent standard normals, from the order-statistic
# integrals (N = 2 and 3 have closed forms: 1/sqrt(pi) and 3/(2 sqrt(pi))).
E_MAX_STD = {1: 0.0, 2: 1 / math.sqrt(math.pi), 3: 1.5 / math.sqrt(math.pi),
             4: 1.029375, 5: 1.162964, 8: 1.423600}


@pytest.mark.parametrize("n", sorted(E_MAX_STD))
@pytest.mark.parametrize("sigma", [0.005, 0.03, 0.1])
def test_expected_max_of_identical_gpus_matches_the_order_statistic(n, sigma):
    got = pace.expected_max([1.7], [n], sigma)
    assert got == pytest.approx(1.7 * (1 + sigma * E_MAX_STD[n]), abs=1e-4 * 1.7 * sigma + 1e-9)


def test_two_identical_gpus_closed_form_to_1e_4():
    t, sigma = 1.0, 0.1
    assert abs(pace.expected_max([t, t], [1, 1], sigma) - t * (1 + sigma / math.sqrt(math.pi))) < 1e-4


def test_expected_max_without_jitter_is_the_slowest():
    assert pace.expected_max([1.0, 1.31, 1.2], [4, 1, 3], 0.0) == 1.31


def _brute_force_max(times, counts, sigma, n=40_001):
    """An independent calculation: E[max] = integral x dF(x), by summing x
    over increments of F on a wide, fine grid."""
    lo = min(times) * (1 - 12 * sigma)
    hi = max(times) * (1 + 12 * sigma)
    prev, total = 0.0, 0.0
    for k in range(n):
        x = lo + (hi - lo) * k / (n - 1)
        f = 1.0
        for t, g in zip(times, counts):
            f *= (0.5 * math.erfc(-(x - t) / (sigma * t) / math.sqrt(2))) ** g
        total += (x - (hi - lo) / (n - 1) / 2) * (f - prev)
        prev = f
    return total


@pytest.mark.parametrize("times,counts,sigma", [
    ([1.0, 1.02, 1.05], [6, 1, 1], 0.03),
    ([1.0, 1.6], [7, 1], 0.001),       # far apart, sharp: the case a wide window gets wrong
    ([1.0, 1.01], [36, 36], 0.15),
])
def test_expected_max_matches_a_brute_force_integral(times, counts, sigma):
    assert pace.expected_max(times, counts, sigma) == pytest.approx(
        _brute_force_max(times, counts, sigma), abs=1e-5)


def test_expected_max_grows_with_gpu_count_and_stays_under_the_union_bound():
    sigma, prev = 0.05, 0.0
    for n in range(1, 73):
        got = pace.expected_max([1.0], [n], sigma)
        assert got >= prev, f"E[max] fell from {n - 1} to {n} GPUs"
        assert got <= 1 + sigma * math.sqrt(2 * math.log(n)) + 1e-12
        prev = got


def test_ring_all_reduce_time_by_hand():
    # 8 GPUs, 1 GB of gradients, 10 GB/s, 10 us a hop:
    # 2 * 7/8 * 0.1 s + 2 * 7 * 1e-5 s = 0.175 + 0.00014
    assert pace.t_comm(8, 1e9, 1e10, 1e-5) == pytest.approx(0.17514)
    assert pace.t_comm(1, 1e9, 1e10, 1e-5) == 0.0


def test_barrier_power_by_hand():
    # Two positions of two GPUs. Steps 1.0 and 1.25, so the fast pair waits a
    # fifth of every step: average 0.8 * 600 + 0.2 * 400 = 560 W, and
    # 2 GPUs * 400 W * 0.2 = 160 W is spent waiting.
    per_gpu, waiting = pace.barrier_power([1.0, 1.25], [2, 2], [600, 500], [400, 350], 1.25)
    assert per_gpu == pytest.approx([560.0, 500.0])
    assert waiting == pytest.approx(160.0)


@pytest.mark.parametrize("alpha", [2.0, 2.5, 3.0])
@pytest.mark.parametrize("mem", [0.0, 0.3, 0.6])
def test_steering_without_jitter_keeps_the_step_and_never_costs_energy(alpha, mem):
    clamps, counts, demand, wait = [1.0, 1.0, 0.95, 0.8], [2] * 4, 600.0, 400.0
    _, t_a, step_a = pace.sync_step(clamps, counts, alpha, mem, 0.0)
    _, t_b, step_b = pace.sync_step(pace.steer(clamps), counts, alpha, mem, 0.0)
    assert abs(step_a - step_b) < 1e-9
    energy = []
    for cl, times, step in ((clamps, t_a, step_a), (pace.steer(clamps), t_b, step_b)):
        per_gpu, _ = pace.barrier_power(
            times, counts, [c * demand for c in cl], [c * wait for c in cl], step)
        energy.append(sum(g * p for g, p in zip(counts, per_gpu)) * step)
    assert energy[1] <= energy[0]
    # And the ordering the lesson rests on, at every alpha and memory share.
    assert 1 / step_a <= min(1 / t for t in t_a) <= pace.pace_independent(t_a, counts)


def test_steering_with_jitter_can_lengthen_the_step():
    """A correction to the spec: equal clocks put all eight GPUs in the race
    to be last, where before only the slow one was. The cost is bounded by
    sigma times the gap between the order statistics."""
    clamps, counts, sigma = [1.0] * 7 + [0.8], [1] * 8, 0.03
    _, t_a, step_a = pace.sync_step(clamps, counts, 2.5, 0.3, sigma)
    _, t_b, step_b = pace.sync_step(pace.steer(clamps), counts, 2.5, 0.3, sigma)
    assert step_b > step_a
    assert step_b == pytest.approx(max(t_b) * (1 + sigma * E_MAX_STD[8]), abs=1e-5)


def test_maximize_finds_the_global_peak_of_a_two_peaked_function():
    def f(x):  # peaks near 40 (height 1) and 80 (height 1.2)
        return math.exp(-((x - 40) / 3) ** 2) + 1.2 * math.exp(-((x - 80.3) / 3) ** 2)
    x, y = pace.maximize(f, 30.0, 100.0)
    assert x == pytest.approx(80.3, abs=1e-4) and y == pytest.approx(1.2, abs=1e-9)
    grid = [30 + 70 * i / 80 for i in range(81)]
    assert all(y >= f(g) for g in grid)
    assert pace.maximize(lambda r: -r, 30.0, 100.0)[0] == 30.0   # monotone: the boundary


def test_sustainable_clamp_and_fan_are_inverse():
    args = dict(limit_c=90, margin_c=1, inlet_c=22, preheat_c=7.7, r_th=0.09, demand_w=600)
    c = pace.sustainable_clamp(rpm_pct=60, clamp_floor=0.2, **args)
    # (90 - 1 - 22 - 7.7) * (0.35 + 0.65 * 0.6) / (0.09 * 600) = 59.3 * 0.74 / 54
    assert c == pytest.approx(59.3 * 0.74 / 54)
    assert pace.fan_for_clamp(c, fan_floor_pct=30, **args) == pytest.approx(60.0)


# --- The engine ---------------------------------------------------------------

def all_scenarios():
    for g in GUIDED_SCENARIOS:
        for mode in ("independent", "sync_training"):
            for jitter in (0.0, 4.0):
                wl = g.scenario.workload.model_copy(
                    update={"parallelism": mode, "jitter_pct": jitter})
                events = [
                    e.model_copy(update={"workload": e.workload.model_copy(
                        update={"parallelism": mode, "jitter_pct": jitter})})
                    if e.workload is not None else e for e in g.scenario.events
                ]
                yield f"{g.id}/{mode}/{jitter}", g.scenario.model_copy(
                    update={"workload": wl, "events": events})


def test_sync_never_beats_the_slowest_gpu_and_the_slowest_never_beats_the_mean():
    for name, sc in all_scenarios():
        mem = sc.workload.mem_bound_fraction
        for s in simulate(sc)[0]:
            if not s.clock_by_position:
                assert s.pace_sync == s.pace_independent == 0.0
                continue
            slowest = min(1 / pace.step_time(phi, mem) for phi in s.clock_by_position)
            assert s.pace_sync <= slowest + 2e-6, f"{name} t={s.t}"
            assert slowest <= s.pace_independent + 2e-6, f"{name} t={s.t}"
            assert 0 < s.pace_sync <= 1.0


def test_xe9680_shares_one_fate_so_sync_and_independent_paces_agree():
    wl = SYNC
    trace, _, summary = simulate(Scenario(
        config=XE9680_B200, workload=wl, environment=Environment(inlet_c=40), duration_s=900))
    assert any(s.gpus_throttled for s in trace)
    for s in trace:
        assert abs(s.pace_sync - s.pace_independent) < 1e-9, f"t={s.t}"
        assert s.pace_setter_position is None and s.barrier_wait_w == 0.0
    assert summary.straggler_loss_pct == 0.0


def test_the_hot_slot_slows_all_eight_while_the_mean_clamp_barely_moves():
    trace, _, summary = simulate(hot_7745(SYNC))
    settled = trace[-1]
    assert summary.straggler_loss_pct > 1.0
    assert settled.pace_setter_position == 7          # the rearmost seat
    # The mean-based figure the original ledger reports stays near 100%.
    legacy, _, _ = simulate(hot_7745(TRAINING))
    assert legacy[-1].effective_gpu_util_pct > 97.0
    # Six of the eight run a full clock and wait for the seventh and eighth.
    assert settled.clock_by_position[:6] == [1.0] * 6
    assert settled.pace_sync < settled.pace_independent
    assert settled.barrier_wait_w > 0


def test_sync_ledger_identities():
    for sc in (hot_7745(SYNC), hot_7745(SYNC.model_copy(update={"jitter_pct": 3.0}))):
        trace, _, summary = simulate(sc)
        n = 8
        for s in trace:
            assert s.tokens_per_s == pytest.approx(n * C("tokens_per_gpu") * s.pace_sync, abs=0.06)
            assert s.barrier_wait_w <= s.gpu_power_w
            if s.tokens_per_s:
                assert s.joules_per_token == pytest.approx(s.dc_power_w / s.tokens_per_s, abs=2e-3)
        assert summary.tokens_total == pytest.approx(sum(s.tokens_per_s for s in trace), rel=1e-4)
        assert summary.joules_per_token == pytest.approx(
            sum(s.dc_power_w for s in trace) / sum(s.tokens_per_s for s in trace), rel=1e-4)


def test_time_average_of_the_minimum_is_at_most_the_minimum_of_the_averages():
    for name, sc in all_scenarios():
        assert simulate(sc)[2].limit_cycle_loss_pct >= 0.0, name


@pytest.mark.parametrize("inlet", [30.0, 32.0, 35.0])
def test_steering_in_the_running_engine_saves_energy_and_keeps_the_tokens(inlet):
    """Measured, not proved: with the throttle's feedback in the loop the two
    runs are different trajectories. On these three the steered run delivers
    at least as many tokens for fewer joules each."""
    plain = simulate(hot_7745(SYNC, inlet))[2]
    steered = simulate(hot_7745(SYNC.model_copy(update={"pace_steering": True}), inlet))[2]
    assert steered.tokens_total >= plain.tokens_total
    assert steered.joules_per_token < plain.joules_per_token
    assert steered.barrier_wait_wh == 0.0 < plain.barrier_wait_wh


def test_steering_is_ignored_for_independent_replicas():
    a = simulate(hot_7745(TRAINING))[0]
    b = simulate(hot_7745(TRAINING.model_copy(update={"pace_steering": True})))[0]
    assert a == b


def test_jitter_costs_more_on_the_rack_than_on_one_server():
    """More GPUs at the barrier, a worse expected straggler."""
    j = SYNC.model_copy(update={"jitter_pct": 3.0})
    eight = simulate(Scenario(config=XE9680_B200, workload=j, duration_s=60))[0][-1]
    rack = simulate(Scenario(config=XE9712_FULL, workload=j, duration_s=60))[0][-1]
    assert eight.pace_sync == pytest.approx(1 / (1 + 0.03 * E_MAX_STD[8]), abs=1e-5)
    assert rack.pace_sync < eight.pace_sync < 1.0


def _tokens_per_joule(rpm: float, inlet: float) -> float:
    """The optimizer's objective, written out again for the 8x 600 W XE7745
    at full fed training load with no jitter."""
    demand = 600.0
    clamp = max(0.2, min(1.0, (90 - 1 - inlet - 7 * 1.1) * (0.35 + 0.65 * rpm / 100) / (0.09 * demand)))
    phi = clamp ** (1 / 2.5)
    rate = 1 / (0.7 / phi + 0.3)
    cpu = 2 * (0.15 * 350 + 0.85 * 350 * 0.5 ** 1.3)
    dc = 8 * demand * clamp + cpu + 2 * 30 + 100 + 150 + fan_wall_pmax_w("xe7745") * (rpm / 100) ** 3
    return 8 * 120 * rate / dc


@pytest.mark.parametrize("inlet", [18.0, 30.0])
def test_the_optimizer_beats_every_grid_point(inlet):
    s = simulate(hot_7745(SYNC, inlet))[2]
    assert s.best_tokens_per_joule == pytest.approx(_tokens_per_joule(s.best_fan_pct, inlet), abs=2e-6)
    for i in range(81):
        assert s.best_tokens_per_joule >= _tokens_per_joule(30 + 70 * i / 80, inlet) - 2e-6
    # Slowing down always buys tokens per joule here, so the optimum gives up
    # pace; the throughput-free point is the one that does not.
    assert s.best_pace <= 1.0 and s.throughput_free_tokens_per_joule <= s.best_tokens_per_joule
    assert s.throughput_free_fan_pct >= s.best_fan_pct


def test_no_optimum_is_reported_where_there_is_no_fan_dial_or_no_work():
    assert simulate(Scenario(config=XE9712_FULL, workload=SYNC, duration_s=30))[2].best_fan_pct is None
    assert simulate(Scenario(config=XE7745_8GPU, workload=Workload(), duration_s=30))[2].best_fan_pct is None


def test_workload_default_matches_the_constant():
    assert Workload().mem_bound_fraction == C("mem_bound_fraction")
    assert Workload().parallelism == "independent"


# --- The numbers the guided scenarios quote ------------------------------------

def _guided(scenario_id: str):
    return next(g for g in GUIDED_SCENARIOS if g.id == scenario_id).scenario


def test_slowest_sets_the_step_scenario_says_what_its_narration_says():
    trace, _, _ = simulate(_guided("slowest-sets-the-step"))
    before, after = trace[449], trace[450]
    assert round(100 * before.pace_sync, 1) == 97.1
    assert round(100 * before.pace_independent, 1) == 99.5
    assert before.clock_by_position[:6] == [1.0] * 6
    assert round(before.tokens_per_s) == round(after.tokens_per_s) == 932
    assert 340 < before.dc_power_w - after.dc_power_w < 360
    assert before.barrier_wait_w > 0 and after.barrier_wait_w == 0


def test_jitter_scenario_says_what_its_narration_says():
    rack = simulate(_guided("jitter-grows-with-gpus"))[0][-1]
    assert rack.gpus_throttled == 0
    assert round(100 * rack.pace_sync, 1) == 93.3
    eight = simulate(_guided("jitter-grows-with-gpus").model_copy(
        update={"config": XE9680_B200}))[0][-1]
    assert round(100 * eight.pace_sync, 1) == 95.9
