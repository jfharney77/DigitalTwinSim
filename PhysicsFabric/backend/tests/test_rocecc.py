"""DCI-038: the congestion episode's closed forms against independent
simulations, the spec's table, scaling, monotonicity and the PFC rule."""

from __future__ import annotations

import pytest

from app import rocecc
from app.engine import simulate
from app.models import DcqcnParams, EcnProfile, PfcParams, Scenario
from app.presets import (
    ALLREDUCE,
    ELEPHANTS,
    INCAST,
    SN6000_ADAPTIVE,
    SN6000_STATIC,
    X800_FABRIC,
)
from tests.check_dcqcn import integrate_fluid, simulate_discrete

ECN = EcnProfile()
DQ = DcqcnParams()
C400 = 400.0
SWEEP = (2, 4, 8, 16, 32, 64)

# DCI-038's table, discrete column, in MB at 400 Gb/s, tau 50 us, tau* 4 us.
SPEC_DISCRETE_MB = {2: 0.40, 4: 3.3, 8: 11.6, 16: 30.7, 32: 71.4, 64: 155.3}
SPEC_FLUID_MB = {2: 1.9, 4: 8.9, 8: 26.2, 16: 64.3, 32: 144.0, 64: 307.0}


def test_published_defaults_are_the_models_defaults():
    """The values read in Zhu et al., SIGCOMM 2015, section 5 and Table 1."""
    assert (ECN.kmin_kb, ECN.kmax_kb, ECN.pmax) == (5, 200, 0.01)
    assert DQ.cnp_interval_us == 50 and DQ.alpha_timer_us == 55
    assert DQ.g == 1 / 256 and DQ.rate_timer_us == 55
    assert DQ.byte_counter_mb == 10 and DQ.fast_recovery_stages == 5 and DQ.rai_mbps == 40


@pytest.mark.parametrize("n", SWEEP)
def test_closed_form_reproduces_the_spec_table(n):
    assert rocecc.incast_peak_kb(n, C400, ECN, DQ) / 1000 == pytest.approx(
        SPEC_DISCRETE_MB[n], abs=0.05)
    assert rocecc.incast_peak_fluid_kb(n, C400, ECN, DQ) / 1000 == pytest.approx(
        SPEC_FLUID_MB[n], rel=0.02)


@pytest.mark.parametrize("n", SWEEP)
def test_discrete_closed_form_matches_a_per_cnp_simulation(n):
    """Within 0.1%: a time-stepped simulation where every flow keeps its own
    rate and its own CNP clock. The step is fine enough that its own
    discretisation error (about one step of queue growth) is under 0.05%."""
    dt = 0.001 if n <= 4 else 0.01
    sim = simulate_discrete(n, C400, ECN, DQ, dt_us=dt)
    closed = rocecc.incast_peak_kb(n, C400, ECN, DQ)
    assert sim == pytest.approx(closed, rel=1e-3)


@pytest.mark.parametrize("n", (4, 8, 16, 32))
def test_fluid_closed_form_matches_euler_integration(n):
    """Within 10% for N >= 4. At N = 2 the integration lands 10.5% below
    the closed form, because the queue there spends most of the burst under
    Kmax where marking is probabilistic and the closed form assumes every
    packet marked; the spec's 10% is not met at N = 2 and that is recorded
    in MODEL.md rather than hidden by a looser bound."""
    euler = integrate_fluid(n, C400, ECN, DQ, t_end_us=1500.0)["peak_kb"]
    assert euler == pytest.approx(rocecc.incast_peak_fluid_kb(n, C400, ECN, DQ), rel=0.10)


def test_fluid_at_two_senders_is_the_known_exception():
    euler = integrate_fluid(2, C400, ECN, DQ, t_end_us=1500.0)["peak_kb"]
    closed = rocecc.incast_peak_fluid_kb(2, C400, ECN, DQ)
    assert 0.85 * closed < euler < 0.95 * closed


def test_peak_and_share_never_fall_as_senders_rise():
    peaks = [rocecc.incast_peak_kb(n, C400, ECN, DQ) for n in range(2, 65)]
    shares = [p / n for n, p in zip(range(2, 65), peaks)]
    assert peaks == sorted(peaks)
    assert shares == sorted(shares)


@pytest.mark.parametrize("n", SWEEP)
def test_scaling_on_the_formulas_parts(n):
    f1, k1, r1 = rocecc.incast_peak_parts(n, C400, ECN, DQ)
    f2, k2, r2 = rocecc.incast_peak_parts(n, 2 * C400, ECN, DQ)
    assert (f2, r2) == pytest.approx((2 * f1, 2 * r1))     # doubling C doubles the rate terms
    assert k2 == k1                                        # Kmax is a size, not a rate
    half = DQ.model_copy(update={"cnp_interval_us": DQ.cnp_interval_us / 2})
    _, _, r_half = rocecc.incast_peak_parts(n, C400, ECN, half)
    assert r_half == pytest.approx(r1 / 2)
    # Each extra sender costs about one interval of line rate: tau C = 2.5 MB.
    assert DQ.cnp_interval_us * rocecc.kb_per_us(C400) == pytest.approx(2500.0)


def test_headroom_is_small_next_to_the_burst():
    """Spec's worked figure: 30 m, 4 KB MTU, 1 us response at 400 Gb/s."""
    pfc = PfcParams(shared_buffer_mb=64, mtu_bytes=4096)
    assert rocecc.headroom_kb(C400, pfc) == pytest.approx(15 + 8.192 + 50, abs=0.01)


def test_pfc_fires_iff_the_share_passes_xoff():
    ports = 20
    huge = PfcParams(shared_buffer_mb=1e6)
    tiny = PfcParams(shared_buffer_mb=ports * rocecc.headroom_kb(C400, PfcParams(shared_buffer_mb=1)) / 1000 + 0.001)
    for n in SWEEP:
        assert not rocecc.episode(n, C400, ports, ECN, DQ, huge).pfc_fired
        e = rocecc.episode(n, C400, ports, ECN, DQ, tiny)
        assert e.pfc_fired and e.pause_us > 0 and e.ports_paused == n
        mid = rocecc.episode(n, C400, ports, ECN, DQ, PfcParams(shared_buffer_mb=64))
        assert mid.pfc_fired == (mid.per_port_kb > mid.xoff_kb)
    with pytest.raises(ValueError):
        rocecc.xoff_kb(C400, ports, PfcParams(shared_buffer_mb=0.1))


def test_trajectory_is_continuous_and_ends_empty():
    for n in SWEEP:
        pts = rocecc.trajectory(n, C400, ECN, DQ)
        assert pts[0] == (0.0, 0.0) and pts[-1][1] == 0.0
        assert all(t1 >= t0 for (t0, _), (t1, _) in zip(pts, pts[1:]))
        assert max(q for _, q in pts) == pytest.approx(rocecc.incast_peak_kb(n, C400, ECN, DQ))


def test_lossless_ethernet_never_drops_under_stress():
    for senders in (2, 8, 16, 64):
        wl = INCAST.model_copy(update={"demand_gbps": 200000, "senders": senders})
        trace, _, summary = simulate(Scenario(config=SN6000_STATIC, workload=wl, duration_s=20))
        assert summary.total_drops == 0
        assert all(s.lost_gbps == 0 and s.dropped_pps == 0 for s in trace)


def test_more_senders_pause_and_fewer_do_not():
    base = SN6000_ADAPTIVE
    readout = simulate(Scenario(config=base, workload=INCAST, duration_s=10))[0][0].pfc
    k = readout.senders_until_pause
    assert k is not None and 2 < k <= 64
    for n, fired in ((k - 1, False), (k, True)):
        wl = INCAST.model_copy(update={"demand_gbps": 40000, "senders": n})
        s = simulate(Scenario(config=base, workload=wl, duration_s=10))[0][0]
        assert s.episode is not None and s.episode.pfc_fired is fired
        assert (s.pause_events_s > 0) is fired


def test_a_faster_cnp_cadence_takes_more_senders_before_pausing():
    slow = SN6000_ADAPTIVE.model_copy(update={"cnp_interval_us": 100})
    fast = SN6000_ADAPTIVE.model_copy(update={"cnp_interval_us": 25})
    k = lambda cfg: simulate(Scenario(config=cfg, workload=INCAST, duration_s=10))[0][0].pfc.senders_until_pause
    assert k(fast) > k(SN6000_ADAPTIVE) > k(slow)


def test_other_personalities_carry_no_episode():
    for cfg, wl in (
        (X800_FABRIC, ALLREDUCE.model_copy(update={"demand_gbps": 60000})),
        (SN6000_STATIC.model_copy(update={"lossless_roce": False}), ELEPHANTS.model_copy(update={"demand_gbps": 40000})),
    ):
        trace, _, _ = simulate(Scenario(config=cfg, workload=wl, duration_s=10))
        assert all(s.episode is None and s.pfc is None for s in trace)
