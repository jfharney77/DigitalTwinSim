"""Independent checks of ``app.rocecc``'s closed forms (DCI-038). Not a test
module by name: ``tests/test_rocecc.py`` runs these on a small set of N, and
``python -m tests.check_dcqcn`` prints the whole table.

1. ``simulate_discrete``: a fixed-time-step simulation of per-CNP halving. It
   shares no code with ``rocecc.trajectory``: every flow keeps its own rate
   and its own CNP clock, and the queue is integrated step by step.
2. ``integrate_fluid``: forward-Euler integration of the DCQCN fluid model of
   Zhu et al. (CoNEXT 2016, equations 3 to 7) with the feedback delay, for N
   identical flows.
"""

from __future__ import annotations

import math

from app.models import DcqcnParams, EcnProfile
from app.rocecc import incast_peak_fluid_kb, incast_peak_kb


def simulate_discrete(
    n: int, c_gbps: float, ecn: EcnProfile, dcqcn: DcqcnParams,
    dt_us: float = 0.01, t_end_us: float | None = None,
) -> float:
    """Peak queue in kB. Each flow: a marked packet seen now produces a rate
    cut tau* later, and after a cut the flow cannot be cut again for tau
    (the receiver sends at most one CNP per flow per interval). alpha starts
    at 1 and every interval carries a mark, so each cut halves the rate."""
    c = c_gbps * 0.125                     # kB per µs
    rates = [c] * n
    next_cut = [math.inf] * n              # when the pending CNP takes effect
    q = 0.0
    peak = 0.0
    t = 0.0
    t_end = t_end_us if t_end_us is not None else 40 * dcqcn.cnp_interval_us
    while t < t_end:
        marking = q > ecn.kmax_kb
        for i in range(n):
            if t >= next_cut[i]:
                rates[i] *= 0.5
                # The next CNP for this flow leaves one interval after this one.
                next_cut[i] = next_cut[i] + dcqcn.cnp_interval_us if marking else math.inf
            if marking and next_cut[i] == math.inf:
                next_cut[i] = t + dcqcn.feedback_delay_us
        q = max(0.0, q + (sum(rates) - c) * dt_us)
        peak = max(peak, q)
        t += dt_us
        if sum(rates) < c and q < peak * 0.5:
            break
    return peak


def _counter_rate(p: float, n_pkts: float) -> float:
    """p / ((1 - p)^-n - 1): events per packet of a counter that fires after
    n unmarked packets. Tends to 1/n as p -> 0 and to 0 as p -> 1."""
    if p <= 1e-12:
        return 1.0 / n_pkts
    if p >= 1.0:
        return 0.0
    x = -n_pkts * math.log1p(-p)
    if x > 700:
        return 0.0
    return p / math.expm1(x)


def integrate_fluid(
    n: int, c_gbps: float, ecn: EcnProfile, dcqcn: DcqcnParams,
    packet_kb: float = 1.0, dt_us: float = 0.05, t_end_us: float = 3000.0,
) -> dict[str, float]:
    """Peak queue (kB) and the per-flow rate at the end (Gb/s). Rates are in
    packets per µs inside; alpha starts at 1, R_T and R_C at line rate."""
    c = c_gbps * 0.125 / packet_kb         # packets per µs
    tau = dcqcn.cnp_interval_us
    tau_p = dcqcn.alpha_timer_us
    T = dcqcn.rate_timer_us
    B = dcqcn.byte_counter_mb * 1000.0 / packet_kb
    F = dcqcn.fast_recovery_stages
    rai = dcqcn.rai_mbps / 1000.0 * 0.125 / packet_kb
    kmin, kmax = ecn.kmin_kb / packet_kb, ecn.kmax_kb / packet_kb
    delay = max(1, round(dcqcn.feedback_delay_us / dt_us))

    q, alpha, rc, rt = 0.0, 1.0, c, c
    hist_p: list[float] = [0.0] * delay
    hist_rc: list[float] = [c] * delay
    peak = 0.0
    steps = int(t_end_us / dt_us)
    for step in range(steps):
        if q <= kmin:
            p_now = 0.0
        elif q <= kmax:
            p_now = (q - kmin) / (kmax - kmin) * ecn.pmax
        else:
            p_now = 1.0
        i = step % delay
        p, rcd = hist_p[i], hist_rc[i]     # values tau* ago
        hist_p[i], hist_rc[i] = p_now, rc

        def some(pkts: float) -> float:
            """1 - (1 - p)^pkts: at least one mark among pkts packets."""
            if p >= 1.0:
                return 1.0
            return -math.expm1(pkts * math.log1p(-p)) if p > 0 else 0.0

        def none(pkts: float) -> float:
            if p >= 1.0:
                return 0.0
            return math.exp(pkts * math.log1p(-p)) if p > 0 else 1.0

        d_alpha = g_over = dcqcn.g / tau_p * (some(tau_p * rcd) - alpha)
        d_rt = (
            -(rt - rc) / tau * some(tau * rcd)
            + rai * rcd * none(F * B) * _counter_rate(p, B)
            + rai * rcd * none(F * T * rcd) * _counter_rate(p, max(T * rcd, 1e-9))
        )
        d_rc = (
            -rc * alpha / (2.0 * tau) * some(tau * rcd)
            + (rt - rc) / 2.0 * rcd * _counter_rate(p, B)
            + (rt - rc) / 2.0 * rcd * _counter_rate(p, max(T * rcd, 1e-9))
        )
        q = max(0.0, q + (n * rc - c) * dt_us)
        alpha = min(1.0, max(0.0, alpha + d_alpha * dt_us))
        rt = max(0.0, rt + d_rt * dt_us)
        rc = max(0.0, min(c, rc + d_rc * dt_us))
        peak = max(peak, q)
        del g_over
    return {"peak_kb": peak * packet_kb, "rate_gbps": rc * packet_kb / 0.125}


def table(c_gbps: float = 400.0) -> list[dict[str, float]]:
    ecn, dcqcn = EcnProfile(), DcqcnParams()
    rows = []
    for n in (2, 4, 8, 16, 32, 64):
        rows.append({
            "n": n,
            "closed_mb": incast_peak_kb(n, c_gbps, ecn, dcqcn) / 1000,
            "discrete_sim_mb": simulate_discrete(n, c_gbps, ecn, dcqcn) / 1000,
            "fluid_closed_mb": incast_peak_fluid_kb(n, c_gbps, ecn, dcqcn) / 1000,
            "fluid_euler_mb": integrate_fluid(n, c_gbps, ecn, dcqcn, t_end_us=1500.0)["peak_kb"] / 1000,
        })
    return rows


if __name__ == "__main__":
    for row in table():
        print("  ".join(f"{k}={v:.3f}" if k != "n" else f"N={v}" for k, v in row.items()))
