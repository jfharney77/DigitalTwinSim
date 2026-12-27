"""Lossless Ethernet under overload (DCI-038): RED/ECN marking, DCQCN rate
cuts and PFC, as one closed-form congestion episode. Pure module.

The episode: N senders start together at line rate C into one port of rate C
(DCQCN has no slow start). The egress queue grows at (N - 1) C. Once it
passes Kmax every packet is marked, every flow receives a CNP in every CNP
interval tau, and with alpha at its initial value of 1 each CNP halves the
flow's rate. The first cut lands tau* after marking starts. Between cuts the
rates are constant, so q(t) is piecewise linear and its breakpoints are
exact: there is no time step here.

Derivation, sources, the fluid counterpart and what is left out: MODEL.md,
section 2. The time-stepped simulation and the Euler integration of the fluid
equations that check these closed forms are in ``tests/check_dcqcn.py``.

Units: sizes in kB (1,000 bytes), times in µs, rates in Gb/s.
"""

from __future__ import annotations

import math

from . import buffer
from .models import CongestionEpisode, DcqcnParams, EcnProfile, PfcParams

MAX_SENDERS = 64


def kb_per_us(c_gbps: float) -> float:
    """Link rate in kB per µs: 1 Gb/s is 125 bytes per µs."""
    return c_gbps * 0.125


def red_p(q_kb: float, ecn: EcnProfile) -> float:
    """RED/ECN marking probability at queue depth q."""
    if q_kb <= ecn.kmin_kb:
        return 0.0
    if q_kb <= ecn.kmax_kb:
        return (q_kb - ecn.kmin_kb) / (ecn.kmax_kb - ecn.kmin_kb) * ecn.pmax
    return 1.0


def headroom_kb(c_gbps: float, pfc: PfcParams) -> float:
    """Bytes that still arrive after a port sends XOFF: what is on the wire
    both ways, one maximum frame already started at each end, and what the
    peer sends while it reacts. H = 2 C L / v + 2 MTU + C t_resp."""
    c = kb_per_us(c_gbps)
    wire_us = pfc.cable_m / pfc.signal_m_per_s * 1e6
    return 2.0 * c * wire_us + 2.0 * pfc.mtu_bytes / 1000.0 + c * pfc.response_us


def xoff_kb(c_gbps: float, ports: int, pfc: PfcParams) -> float:
    """The largest static per-port XOFF threshold that is still lossless: if
    all P ports sit at XOFF and each then takes its headroom, the shared
    buffer is exactly full. X_off = (B_sh - P H) / P."""
    return port_xoff_kb(c_gbps, ports, pfc)


def pool_kb(c_gbps: float, ports: int, pfc: PfcParams) -> float:
    """The shared pool B_s = B - P H the thresholds are cut from."""
    return buffer.shared_pool(
        pfc.shared_buffer_mb * 1000.0, ports, headroom_kb(c_gbps, pfc))


def port_xoff_kb(
    c_gbps: float, ports: int, pfc: PfcParams,
    policy: str = "static", alpha: float = 1.0, hot: int = 1,
) -> float:
    """Per-port XOFF under the buffer policy (DCI-139). Static: the slice
    above. Dynamic: alpha times the free pool with ``hot`` ingress ports
    filling together, alpha B_s / (1 + alpha S)."""
    return buffer.port_xoff(
        policy, pfc.shared_buffer_mb * 1000.0, ports, headroom_kb(c_gbps, pfc),
        alpha, hot,
    )


def reaction_cuts(n: int) -> int:
    """Cuts until N halved rates fit the link: ceil(log2 N)."""
    return max(0, math.ceil(math.log2(n)))


def overflow_intervals(n: int) -> float:
    """Sum over k >= 1 of (N 2^-k - 1) while it is positive: the queue growth
    after the first cut, in units of tau C. N - 1 - log2 N for a power of 2."""
    total = 0.0
    k = 1
    while n * 2.0 ** -k > 1.0:
        total += n * 2.0 ** -k - 1.0
        k += 1
    return total


def incast_peak_parts(
    n: int, c_gbps: float, ecn: EcnProfile, dcqcn: DcqcnParams
) -> tuple[float, float, float]:
    """(feedback term, marking term, reaction term) of the discrete peak:
    (N - 1) C tau*, Kmax, tau C sum(N 2^-k - 1)."""
    c = kb_per_us(c_gbps)
    return (
        (n - 1) * c * dcqcn.feedback_delay_us,
        ecn.kmax_kb,
        dcqcn.cnp_interval_us * c * overflow_intervals(n),
    )


def incast_peak_kb(n: int, c_gbps: float, ecn: EcnProfile, dcqcn: DcqcnParams) -> float:
    """Peak egress queue, per-CNP halving (what a NIC does)."""
    if n < 2:
        return 0.0
    return math.fsum(incast_peak_parts(n, c_gbps, ecn, dcqcn))


def incast_peak_fluid_kb(
    n: int, c_gbps: float, ecn: EcnProfile, dcqcn: DcqcnParams
) -> float:
    """Peak egress queue when the halving is averaged into the fluid model's
    continuous decay R(s) = C exp(-s / 2 tau): the aggregate crosses C at
    s = 2 tau ln N and the overflow integrates to 2 tau C (N - 1 - ln N)."""
    if n < 2:
        return 0.0
    c = kb_per_us(c_gbps)
    return (
        (n - 1) * c * dcqcn.feedback_delay_us
        + ecn.kmax_kb
        + 2.0 * dcqcn.cnp_interval_us * c * ((n - 1) - math.log(n))
    )


def trajectory(
    n: int, c_gbps: float, ecn: EcnProfile, dcqcn: DcqcnParams,
    t_end_us: float | None = None,
) -> list[tuple[float, float]]:
    """Piecewise-linear q(t) of the discrete model as (t µs, q kB)
    breakpoints, from the burst's start until the queue is empty (or
    ``t_end_us``). Cuts continue, one per interval, while the queue is above
    Kmax; below it marking is no longer certain and the rates are held."""
    if n < 2:
        return [(0.0, 0.0)]
    c = kb_per_us(c_gbps)
    tau = dcqcn.cnp_interval_us
    pts: list[tuple[float, float]] = [(0.0, 0.0)]
    t = ecn.kmax_kb / ((n - 1) * c)
    q = ecn.kmax_kb
    pts.append((t, q))
    t += dcqcn.feedback_delay_us
    q += (n - 1) * c * dcqcn.feedback_delay_us
    pts.append((t, q))
    k = 1
    while q > 0.0:
        slope = (n * 2.0 ** -k - 1.0) * c
        if slope < 0.0 and q > ecn.kmax_kb and q + slope * tau <= ecn.kmax_kb:
            # Marking stops being certain inside this interval: no more cuts.
            dt = (q - ecn.kmax_kb) / -slope
            t, q = t + dt, ecn.kmax_kb
            pts.append((t, q))
            t += q / -slope
            pts.append((t, 0.0))
            break
        if slope < 0.0 and q <= ecn.kmax_kb:
            t += q / -slope
            pts.append((t, 0.0))
            break
        t += tau
        q += slope * tau
        pts.append((t, max(q, 0.0)))
        k += 1
    if t_end_us is not None:
        pts = [p for p in pts if p[0] <= t_end_us]
    return pts


def _time_above(pts: list[tuple[float, float]], rise: float, fall: float) -> float:
    """Time from the first upward crossing of ``rise`` to the next downward
    crossing of ``fall``; zero if ``rise`` is never passed."""
    start = None
    for (t0, q0), (t1, q1) in zip(pts, pts[1:]):
        if start is None:
            if q0 <= rise < q1:
                start = t0 + (rise - q0) / (q1 - q0) * (t1 - t0)
            else:
                continue
        if q1 < q0 and q1 <= fall <= q0:
            return t0 + (q0 - fall) / (q0 - q1) * (t1 - t0) - start
    return 0.0 if start is None else pts[-1][0] - start


def episode(
    n: int,
    c_gbps: float,
    ports: int,
    ecn: EcnProfile,
    dcqcn: DcqcnParams,
    pfc: PfcParams,
    ingress_ports: int | None = None,
    ingress_gbps: float | None = None,
    throttled_share: float = 0.0,
    policy: str = "static",
    alpha: float = 1.0,
) -> CongestionEpisode:
    """One burst of ``n`` senders on a link of ``c_gbps``.

    ``ports`` is the switch's lossless port count (it sets XOFF);
    ``ingress_ports`` is how many of them the burst arrives through (default
    one per sender), each of rate ``ingress_gbps`` (default the link's). PFC
    fires iff the queue's share per ingress port passes XOFF, and those ports
    stay paused until their share falls to XON. ``policy`` and ``alpha``
    choose how XOFF is cut from the shared buffer (DCI-139); under the
    dynamic threshold the hot ports are the ingress ports."""
    ingress = n if ingress_ports is None else max(1, ingress_ports)
    in_gbps = c_gbps if ingress_gbps is None else ingress_gbps
    pts = trajectory(n, c_gbps, ecn, dcqcn)
    peak_t, peak = max(pts, key=lambda p: p[1])
    xoff = port_xoff_kb(in_gbps, ports, pfc, policy, alpha, ingress)
    xon = pfc.xon_fraction * xoff
    share = [(t, q / ingress) for t, q in pts]
    per_port = peak / ingress
    fired = per_port > xoff
    pause = _time_above(share, xoff, xon) if fired else 0.0
    return CongestionEpisode(
        senders=n,
        link_gbps=c_gbps,
        peak_queue_kb=round(peak, 1),
        peak_queue_fluid_kb=round(incast_peak_fluid_kb(n, c_gbps, ecn, dcqcn), 1),
        ingress_ports=ingress,
        per_port_kb=round(per_port, 1),
        xoff_kb=round(xoff, 1),
        xon_kb=round(xon, 1),
        headroom_kb=round(headroom_kb(in_gbps, pfc), 1),
        pfc_fired=fired,
        pause_us=round(pause, 1),
        ports_paused=ingress if fired else 0,
        reaction_cuts=reaction_cuts(n),
        time_to_peak_us=round(peak_t, 1),
        time_to_drain_us=round(pts[-1][0], 1),
        queue_delay_us=round(peak / kb_per_us(c_gbps), 1),
        throttled_share=round(throttled_share, 6),
        paused_capacity_gbps=round(
            (ingress if fired else 0) * pause * 1e-6 * in_gbps, 3
        ),
    )


def senders_until_pause(
    c_gbps: float,
    ports: int,
    ecn: EcnProfile,
    dcqcn: DcqcnParams,
    pfc: PfcParams,
    ingress_cap: int | None = None,
    ingress_gbps: float | None = None,
    max_senders: int = MAX_SENDERS,
    policy: str = "static",
    alpha: float = 1.0,
) -> int | None:
    """Smallest N whose burst fires PFC, or None if none up to the cap does.
    ``ingress_cap`` bounds the ingress ports (senders arriving over a leaf's
    uplinks share them)."""
    in_gbps = c_gbps if ingress_gbps is None else ingress_gbps
    return buffer.first_pause(
        policy, pfc.shared_buffer_mb * 1000.0, ports, headroom_kb(in_gbps, pfc),
        alpha, lambda n: incast_peak_kb(n, c_gbps, ecn, dcqcn),
        ingress_cap=ingress_cap, max_senders=max_senders,
    )
