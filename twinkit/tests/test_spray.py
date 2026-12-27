"""DCI-293: ``twinkit.spray``, the reorder wait that per-packet spraying costs.

Two implementations are compared. ``twinkit/spray.py`` uses closed-form
exponential tails. ``tools/spray_check.py`` imports nothing from twinkit:
Crommelin's exact M/D/1 series in decimal arithmetic, a numeric convolution
for the skew, and seeded simulations of the two queues and of both senders.
The randomness lives in the tool (seed 293), never in the module.

The catalog spec's own figures are pinned beside the real ones. Two of its
tables do not survive the check and both are recorded in
``DellPowerSwitchSN6000/spec_spray_reorder.md``: the heavy-traffic tail is
30 % long at 41 % load, and its selective-repeat goodput charges every loss
a stall that overlapping losses share.
"""

from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import pytest

import twinkit.spray as sp
from twinkit import linkphy
from twinkit.testing import assert_engine_is_pure

SCRIPT = Path(__file__).resolve().parents[2] / "tools" / "spray_check.py"
_spec = importlib.util.spec_from_file_location("spray_check", SCRIPT)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

TAU = 4158 * 8 / 800e9
RTT = 122 * TAU
P = 5.6e-3
US = 1e-6

PAIRS = {
    "congestion": (0.98, 0.44),
    "reroute": (0.71, 0.71),
    "steady": (0.68, 0.64),
    "gray blind": (0.41, 0.41),
}

# The catalog spec's skew table (µs), heavy-traffic tails.
SPEC_SKEW_US = {
    "congestion": (7.14, 9.54, 11.93, 14.32),
    "reroute": (0.44, 0.60, 0.77, 0.93),
    "steady": (0.40, 0.55, 0.70, 0.85),
    "gray blind": (0.20, 0.29, 0.37, 0.45),
}
TARGETS = (1e-3, 1e-4, 1e-5, 1e-6)


def q(pair: str, p: float, model: str) -> float:
    s, f = PAIRS[pair]
    return sp.skew_quantile(p, sp.PathLoad(s), sp.PathLoad(f), TAU, model)


def test_the_module_is_pure():
    assert_engine_is_pure(sp)


def test_the_tool_shares_no_code_with_the_module():
    text = SCRIPT.read_text()
    assert "import twinkit" not in text and "from twinkit" not in text
    assert "from app" not in text


def test_frame_time_round_trip_and_longest_pause():
    assert TAU == pytest.approx(41.58e-9)
    assert RTT == pytest.approx(5.07e-6, rel=2e-3)
    assert sp.max_pause_s(800e9) == pytest.approx(41.94e-6, rel=1e-3)
    assert tool.TAU_S == pytest.approx(TAU) and tool.RTT_S == pytest.approx(RTT)


# --- The queue tail ------------------------------------------------------------

@pytest.mark.parametrize("rho", [0.2, 0.41, 0.64, 0.71, 0.98])
def test_the_decay_root_solves_its_equation(rho):
    x = sp.decay_root(rho)
    assert x > 0
    assert rho * math.expm1(x) == pytest.approx(x, rel=1e-12)


def test_heavy_traffic_means_are_the_specs():
    for rho, mean_ns in ((0.98, 1039.5), (0.71, 71.7), (0.41, 35.2)):
        assert sp.tail_params(rho, TAU, "heavy")[1] * 1e9 == pytest.approx(mean_ns, rel=2e-3)


@pytest.mark.parametrize("rho", [0.41, 0.64, 0.71, 0.98])
def test_the_exact_tail_is_crommelins_series(rho):
    """Past a few frame times the closed-form asymptote and the exact series
    are the same curve: within 2 % at two frame times, 0.2 % from five."""
    for frames in (2.0, 5.0, 12.0, 30.0):
        mine = sp.wait_tail(frames * TAU, sp.PathLoad(rho), TAU, "exact")
        theirs = tool.crommelin_sf(rho, frames)
        assert mine == pytest.approx(theirs, rel=0.02 if frames < 5 else 0.002), (rho, frames)


def test_mean_wait_is_the_integral_of_the_exact_tail():
    for rho in (0.41, 0.71):
        table = tool.table(rho)
        area = sum(table.sf((i + 0.5) / 100) for i in range(4000)) / 100
        assert area * TAU == pytest.approx(sp.mean_wait(rho, TAU), rel=5e-3)


def test_the_transform_is_one_at_zero_and_matches_a_numeric_average():
    assert sp.wait_transform(0.0, 0.5, TAU) == 1.0
    rho, s_frames = 0.64, 0.3
    table = tool.table(rho)
    grid = 200
    numeric = (1 - rho) + sum(
        (table.sf(i / grid) - table.sf((i + 1) / grid)) * math.exp(-s_frames * (i + 0.5) / grid)
        for i in range(40 * grid)
    )
    assert sp.wait_transform(s_frames / TAU, rho, TAU) == pytest.approx(numeric, rel=1e-3)


# --- The skew ------------------------------------------------------------------

@pytest.mark.parametrize("pair", list(PAIRS))
def test_heavy_model_reproduces_the_specs_skew_table(pair):
    for target, spec_us in zip(TARGETS, SPEC_SKEW_US[pair]):
        assert q(pair, target, "heavy") / US == pytest.approx(spec_us, rel=0.05)


@pytest.mark.parametrize("pair", list(PAIRS))
def test_exact_model_agrees_with_the_independent_convolution(pair):
    s, f = PAIRS[pair]
    for target in TARGETS:
        theirs = tool.skew_quantile_s(s, f, target)
        assert q(pair, target, "exact") == pytest.approx(theirs, rel=0.02), (pair, target)


def test_where_the_heavy_traffic_tail_fails_the_specs_own_twenty_percent_rule():
    """At 98 % the two models agree; at 41 % the heavy-traffic timeout is
    30 % long, past the 20 % at which the spec says to replace it."""
    ratio = {pair: q(pair, 1e-5, "heavy") / q(pair, 1e-5, "exact") for pair in PAIRS}
    print({k: round(v, 3) for k, v in ratio.items()})
    assert ratio["congestion"] == pytest.approx(1.006, abs=0.005)
    assert ratio["reroute"] == pytest.approx(1.11, abs=0.02)
    assert ratio["steady"] == pytest.approx(1.13, abs=0.02)
    assert ratio["gray blind"] == pytest.approx(1.30, abs=0.02)
    assert ratio["gray blind"] > 1.2


def test_acceptance_quantiles_spec_and_real():
    # The spec's acceptance figures, heavy model.
    assert q("congestion", 1e-5, "heavy") / US == pytest.approx(11.9, abs=0.6)
    assert q("reroute", 1e-5, "heavy") / US == pytest.approx(0.77, abs=0.05)
    # The real ones: 11.86 survives, 0.77 is 0.69.
    assert q("congestion", 1e-5, "exact") / US == pytest.approx(11.86, abs=0.05)
    assert q("reroute", 1e-5, "exact") / US == pytest.approx(0.691, abs=0.005)
    assert q("steady", 1e-5, "exact") / US == pytest.approx(0.621, abs=0.005)
    assert q("gray blind", 1e-5, "exact") / US == pytest.approx(0.282, abs=0.005)


def test_seeded_event_simulation_agrees_within_twenty_percent():
    """Two FIFO queues with Poisson arrivals, a sprayed probe (seed 293)."""
    xs = tool.simulate_skew(0.71, 0.71, 1_200_000, 293)
    for target in (1e-2, 1e-3):
        sim = tool.empirical_quantile(xs, target) * TAU
        assert sim == pytest.approx(q("reroute", target, "exact"), rel=0.20), target
    xs = tool.simulate_skew(0.41, 0.41, 800_000, 293)
    sim = tool.empirical_quantile(xs, 1e-3) * TAU
    assert sim == pytest.approx(q("gray blind", 1e-3, "exact"), rel=0.20)
    # and it does not agree with the heavy-traffic figure there
    assert abs(sim / q("gray blind", 1e-3, "heavy") - 1) > 0.15


def test_queues_fed_from_one_stream_in_turn_skew_less_than_independent_ones():
    """The independence assumption errs long: dealing one stream to the two
    queues in turn ties them together and shrinks the skew."""
    xs = tool.simulate_skew(0.71, 0.71, 600_000, 293, split="alternate")
    dealt = tool.empirical_quantile(xs, 1e-3) * TAU
    assert dealt < 0.5 * q("reroute", 1e-3, "exact")


def test_skew_tail_is_monotone_and_quantile_inverts_it():
    slow, fast = sp.PathLoad(0.98, 40.0, 20e-6), sp.PathLoad(0.44)
    last = 1.0
    for i in range(60):
        cur = sp.skew_tail(i * 1e-6, slow, fast, TAU)
        assert cur <= last
        last = cur
    for target in (1e-3, 1e-5):
        t = sp.skew_quantile(target, slow, fast, TAU)
        assert sp.skew_tail(t, slow, fast, TAU) == pytest.approx(target, rel=1e-6)


# --- Pauses ---------------------------------------------------------------------

def test_a_pause_longer_than_the_queue_tail_sets_the_timeout():
    fast = sp.PathLoad(0.44)
    base = sp.skew_quantile(1e-5, sp.PathLoad(0.98), fast, TAU)
    # The spec's acceptance line: with a 5 µs pause the 1e-5 timeout is at
    # least 5 µs. True, but the queue alone already asks for 11.86.
    five = sp.skew_quantile(1e-5, sp.PathLoad(0.98, 40.0, 5e-6), fast, TAU)
    assert five >= 5e-6 and five == pytest.approx(base, rel=1e-3)
    # A pause longer than the queue's own tail takes over: T >= D - p/rate.
    longest = sp.max_pause_s(800e9)
    t = sp.skew_quantile(1e-5, sp.PathLoad(0.98, 40.0, longest), fast, TAU)
    assert t == pytest.approx(longest - 1e-5 / 40.0, rel=1e-3)
    assert t == pytest.approx(
        tool.skew_with_pause_quantile_s(0.98, 0.44, 1e-5, 40.0, longest), rel=0.01
    )
    # On a quiet path the pause is the whole timeout.
    quiet = sp.skew_quantile(1e-5, sp.PathLoad(0.41, 40.0, 5e-6), sp.PathLoad(0.41), TAU)
    assert quiet == pytest.approx(5e-6 - 1e-5 / 40.0, rel=1e-3)


def test_paused_share_of_time_is_rate_times_duration():
    for d_us, share in ((2, 8e-5), (5, 2e-4), (41.94, 1.68e-3)):
        path = sp.PathLoad(0.0, 40.0, d_us * US)
        assert sp.wait_tail(0.0, path, TAU) == pytest.approx(share, rel=1e-2)


# --- The best timeout -----------------------------------------------------------

@pytest.mark.parametrize("model", sp.MODELS)
@pytest.mark.parametrize("cost_frames", [1.0, 122.0])
def test_best_timeout_is_the_numeric_minimum(model, cost_frames):
    slow, fast = sp.PathLoad(0.41), sp.PathLoad(0.41)
    n = 0.41 / TAU
    loss = P * n / 2
    closed = sp.best_timeout(n, loss, slow, fast, TAU, cost_frames * TAU, model)
    cost = lambda t: sp.timeout_cost(t, n, loss, slow, fast, TAU, cost_frames * TAU, RTT, model)
    numeric = tool.numeric_best_timeout(cost, 0.0, 5e-6)
    assert closed > 0
    assert numeric == pytest.approx(closed, abs=2e-10)


def test_best_timeout_limits():
    slow, fast = sp.PathLoad(0.71), sp.PathLoad(0.71)
    n = 0.71 / TAU
    assert sp.best_timeout(n, 0.0, slow, fast, TAU, TAU) == math.inf
    assert sp.best_timeout(n, n, slow, fast, TAU, TAU) == 0.0   # every frame lost
    short = sp.best_timeout(n, 1e3, slow, fast, TAU, TAU)
    assert sp.best_timeout(n, 1e1, slow, fast, TAU, TAU) > short
    assert sp.best_timeout(n, 1e3, sp.PathLoad(0.98), fast, TAU, TAU) > short


# --- What a loss costs ----------------------------------------------------------

SPEC_GOODPUT = {  # T µs: (GBN, SR 244, SR 512, SR 1024), the catalog spec's table
    0.25: (0.579, 0.962, 0.994, 0.994),
    1.0: (0.547, 0.876, 0.994, 0.994),
    7.2: (0.375, 0.505, 0.994, 0.994),
    12.0: (0.301, 0.380, 0.892, 0.994),
    42.0: (0.135, 0.149, 0.193, 0.435),
}
REAL_SR = {  # the renewal form, losses overlapping
    0.25: (0.981, 0.994, 0.994),
    1.0: (0.941, 0.994, 0.994),
    7.2: (0.707, 0.994, 0.994),
    12.0: (0.592, 0.966, 0.994),
    42.0: (0.294, 0.481, 0.835),
}


def test_timeout_zero_is_linkphys_goodput():
    assert sp.goodput_gbn(P, 122, 0.0, TAU) == linkphy.goodput_go_back_n(P, 122)
    assert sp.goodput_gbn(P, 122, 0.0, TAU) == pytest.approx(0.591, abs=5e-4)
    assert sp.goodput_sr(P, 122, 244, 0.0, RTT, TAU) == pytest.approx(
        linkphy.goodput_selective(P), rel=1e-12
    )


@pytest.mark.parametrize("t_us", list(SPEC_GOODPUT))
def test_the_specs_goodput_table(t_us):
    gbn, *sr = SPEC_GOODPUT[t_us]
    assert sp.goodput_gbn(P, 122, t_us * US, TAU) == pytest.approx(gbn, abs=0.005)
    for cap, spec in zip((244, 512, 1024), sr):
        sparse = sp.goodput_sr_sparse(P, 122, cap, t_us * US, RTT, TAU)
        assert sparse == pytest.approx(spec, abs=0.005), (t_us, cap)
        assert sparse == pytest.approx(tool.sr_sparse(P, t_us * US, cap), rel=1e-9)


@pytest.mark.parametrize("t_us", list(REAL_SR))
def test_selective_repeat_with_overlapping_losses(t_us):
    for cap, real in zip((244, 512, 1024), REAL_SR[t_us]):
        mine = sp.goodput_sr(P, 122, cap, t_us * US, RTT, TAU)
        assert mine == pytest.approx(real, abs=0.005), (t_us, cap)
        assert mine == pytest.approx(tool.sr_renewal(P, t_us * US, cap), rel=1e-9)
        assert mine >= sp.goodput_sr_sparse(P, 122, cap, t_us * US, RTT, TAU) - 1e-12


def test_simulated_senders_side_with_the_renewal_form():
    """A slot-by-slot sender (seed 293). Go-back-N matches its closed form;
    selective repeat at a 244-frame window and a 12 µs wait keeps about 59 %
    of the link, not the spec's 38 %."""
    wait = round(12e-6 / TAU)
    gbn = tool.simulate_gbn(P, 122, wait, 600_000, 293)
    assert gbn == pytest.approx(sp.goodput_gbn(P, 122, 12e-6, TAU), abs=0.01)
    sim = tool.simulate_sr(P, 122, 244, wait, 400_000, 293)
    print("SR 244 at 12 us: simulated", round(sim, 3))
    assert sim == pytest.approx(sp.goodput_sr(P, 122, 244, 12e-6, RTT, TAU), abs=0.02)
    assert abs(sim - sp.goodput_sr_sparse(P, 122, 244, 12e-6, RTT, TAU)) > 0.15
    wide = tool.simulate_sr(P, 122, 1024, wait, 400_000, 293)
    assert wide == pytest.approx(1 - P, abs=0.003)


def test_window_and_bitmap():
    # The spec rounds the need to the nearest frame (250, 268, 417, 533,
    # 1,254); a window is whole frames and must cover it, so round up.
    needs = {0.25: 250.1, 1.0: 268.1, 7.2: 417.2, 12.0: 532.6, 42.0: 1254.1}
    for t_us, need in needs.items():
        assert sp.window_needed(122, t_us * US, RTT, TAU) == pytest.approx(need, abs=0.1)
    assert sp.bitmap_bytes(sp.window_needed(122, 12e-6, RTT, TAU)) == 67
    assert sp.bitmap_bytes(250) == 32 and sp.bitmap_bytes(1255) == 157
    # 1.6 MB if the same wait had to be buffered at 800 Gb/s (T + RTT, 12 µs).
    assert sp.buffer_bytes(12e-6 + RTT, 800e9) == pytest.approx(1.7e6, rel=0.02)
    assert sp.sr_stall_frames(122, 1024, 12e-6, RTT, TAU) == 0.0


def test_loss_in_a_message():
    for k, share in ((64, 0.30), (256, 0.76), (1024, 0.997)):
        assert sp.loss_in_message(P, k) == pytest.approx(share, abs=0.005)
    assert sp.loss_in_message(0.0, 1000) == 0.0


def test_bad_inputs_are_refused():
    with pytest.raises(ValueError):
        sp.tail_params(1.0, TAU)
    with pytest.raises(ValueError):
        sp.tail_params(0.5, TAU, "kingman")
    with pytest.raises(ValueError):
        sp.skew_quantile(0.0, sp.PathLoad(0.5), sp.PathLoad(0.5), TAU)
