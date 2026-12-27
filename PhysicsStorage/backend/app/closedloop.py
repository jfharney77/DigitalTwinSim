"""Closed-loop demand (TI-142): an application that keeps a fixed number of
requests outstanding and sends the next one only when one comes back.

Little's law, ``N = X * R``: N requests outstanding, X completed per unit
time, R the mean response time. R itself depends on X through the queue, so
the throughput is the solution of ``X = N / R(X)``. R never falls as X rises,
so ``X * R(X) - N`` is strictly increasing and there is one root; it is found
by bisection, deterministically.

The units are the engine's: X in thousand IOPS, which is requests per
millisecond, and R in ms.

The latency curve here is **not** clamped at ``rho_clamp``. The clamp exists
so that an open-loop demand above the ceiling still has a finite latency. A
closed loop never offers more than the ceiling: R grows without bound as X
approaches capacity, so the root is always below it, and clamping R would
break Little's law and let delivered pass capacity.

With nothing added to the queue the root has a closed form
(``closed_form_k``), which the tests hold the bisection to.

The SRDF/S round trip in R is one per write. That is an assumption: a plain
Fibre Channel SCSI write takes two, and Dell's SiRT removes the first
(https://www.dell.com/community/en/conversations/vplex/single-roundtrip-for-remote-transfers/647f2991f4ccf8a8dee4f37d,
Enginuity-era; not confirmed for a current PowerMax).

Pure module: no IO, no clock, no randomness.
"""

from __future__ import annotations

from typing import Callable

#: The search stops short of rho = 1, where 1/(1 - rho) has no value.
RHO_MAX = 1.0 - 1e-12
_MAX_BISECTIONS = 200
_REL_TOL = 1e-12


def closed_form_k(outstanding: int, capacity_k: float, service_ms: float) -> float:
    """``X = N*C / (C*s + N)``: the root when ``R = s / (1 - X/C)``."""
    return outstanding * capacity_k / (capacity_k * service_ms + outstanding)


def solve_k(
    outstanding: int,
    capacity_k: float,
    latency_ms_at: Callable[[float], float],
) -> float:
    """Throughput (thousand IOPS) at which ``X * R(X/C) = N``.

    ``latency_ms_at(rho)`` is the engine's mean response time at utilization
    ``rho`` in [0, 1); it must be positive and non-decreasing."""
    if outstanding <= 0 or capacity_k <= 0:
        return 0.0
    # R is never below its idle value, so X is never above N / R(0).
    lo = 0.0 * capacity_k
    hi = min(outstanding / latency_ms_at(0.0), capacity_k * RHO_MAX)
    for _ in range(_MAX_BISECTIONS):
        mid = 0.5 * (lo + hi)
        if mid * latency_ms_at(mid / capacity_k) > outstanding:
            hi = mid
        else:
            lo = mid
        if hi - lo <= _REL_TOL * hi:
            break
    return 0.5 * (lo + hi)
