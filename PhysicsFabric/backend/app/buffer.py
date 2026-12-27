"""How lossless ports share one packet buffer (DCI-139). Pure module.

Two policies for the per-port XOFF threshold, out of the same shared pool
``B_s = B - P H`` (the buffer less every lossless port's headroom):

* **static**: every port owns a fixed slice, ``B_s / P``.
* **dynamic threshold** (Choudhury and Hahne, IEEE/ACM ToN 1998): a port may
  queue while it is below alpha times the pool that is free right now,
  ``T(t) = alpha (B_s - Q_total(t))``.

With S ports hot together and the rest empty, each hot port settles where
``Q = alpha (B_s - S Q)``:

    Q* = alpha B_s / (1 + alpha S),     free reserve R = B_s / (1 + alpha S)

The test "a port's share q / S is above Q*" is the same inequality as
"q / S is above alpha (B_s - q)", so comparing a burst's per-port share with
``dt_xoff`` is the dynamic threshold itself at that instant, and not only its
resting point.

Derivation, the numerical check and what is left out: MODEL.md, section 2.5.
``tests/check_buffer.py`` steps the admission rule byte by byte and lands on
these closed forms.

Units: every size in kB (1,000 bytes); alpha is a pure number.
"""

from __future__ import annotations

from typing import Callable

POLICIES = ("static", "dynamic")

# The slider's positions. Vendors set alpha per pool as a power of two.
ALPHA_STEPS = (0.25, 0.5, 1.0, 2.0, 4.0, 8.0)


def shared_pool(buffer_kb: float, ports: int, headroom_kb: float) -> float:
    """B_s = B - P H: what is left to share once every lossless port has the
    headroom it needs after it sends XOFF."""
    if ports < 1:
        raise ValueError("a switch has at least one port")
    return buffer_kb - ports * headroom_kb


def static_xoff(buffer_kb: float, ports: int, headroom_kb: float) -> float:
    """The largest static per-port XOFF that is still lossless: if all P
    ports sit at XOFF and each then takes its headroom, the buffer is exactly
    full. X_off = (B - P H) / P."""
    return shared_pool(buffer_kb, ports, headroom_kb) / ports


def _check(pool_kb: float, alpha: float, hot: int) -> None:
    if pool_kb <= 0:
        raise ValueError("the shared pool is empty")
    if alpha <= 0:
        raise ValueError("alpha must be positive")
    if hot < 0:
        raise ValueError("hot ports cannot be negative")


def dt_steady(pool_kb: float, alpha: float, hot: int) -> tuple[float, float]:
    """(per-port limit Q*, free reserve R) with ``hot`` ports congested at
    once: the fixed point of Q = alpha (B_s - S Q)."""
    _check(pool_kb, alpha, hot)
    reserve = pool_kb / (1.0 + alpha * hot)
    return alpha * reserve, reserve


def dt_xoff(pool_kb: float, alpha: float, hot: int) -> float:
    """Per-port XOFF under the dynamic threshold with ``hot`` ingress ports
    filling together."""
    return dt_steady(pool_kb, alpha, max(1, hot))[0]


def victim_xoff(pool_kb: float, alpha: float, hot: int) -> float:
    """The threshold a quiet port meets when its burst starts while ``hot``
    ports are at their limit: alpha times the reserve. By the fixed point
    this equals the hot ports' own limit."""
    return alpha * dt_steady(pool_kb, alpha, hot)[1]


def victim_fill(pool_kb: float, alpha: float, hot: int) -> float:
    """What that quiet port can queue before the hot ports have given
    anything back. Its own bytes shrink the free pool, so it stops where
    v = alpha (R - v): v = alpha R / (1 + alpha). Once the hot ports have
    drained to the new balance every one of the S + 1 ports holds
    ``dt_xoff(pool, alpha, hot + 1)``."""
    reserve = dt_steady(pool_kb, alpha, hot)[1]
    return alpha * reserve / (1.0 + alpha)


def crossover_ports(ports: int, alpha: float) -> float:
    """Static slices give a port more than the dynamic threshold exactly when
    more than P - 1 / alpha ports are hot at once."""
    if alpha <= 0:
        raise ValueError("alpha must be positive")
    return ports - 1.0 / alpha


def port_xoff(
    policy: str, buffer_kb: float, ports: int, headroom_kb: float,
    alpha: float, hot: int,
) -> float:
    """Per-port XOFF under either policy, refusing a buffer that cannot give
    every port its headroom."""
    if policy not in POLICIES:
        raise ValueError(f"unknown buffer policy {policy!r}")
    if policy == "static":
        x = static_xoff(buffer_kb, ports, headroom_kb)
    else:
        pool = shared_pool(buffer_kb, ports, headroom_kb)
        x = dt_xoff(pool, alpha, hot) if pool > 0 else 0.0
    if x <= 0:
        raise ValueError(
            f"{buffer_kb / 1000.0:g} MB cannot give {ports} ports their headroom"
        )
    return x


def first_pause(
    policy: str,
    buffer_kb: float,
    ports: int,
    headroom_kb: float,
    alpha: float,
    peak_kb: Callable[[int], float],
    ingress_cap: int | None = None,
    max_senders: int = 64,
) -> int | None:
    """Smallest N whose burst peak, shared over the ingress ports it arrives
    through, passes the policy's per-port XOFF; None if none up to
    ``max_senders`` does. ``ingress_cap`` bounds the ingress ports (senders
    arriving over a leaf's uplinks share them); without it every sender has
    its own port."""
    for n in range(2, max_senders + 1):
        ingress = n if ingress_cap is None else max(1, min(n, ingress_cap))
        if peak_kb(n) / ingress > port_xoff(
            policy, buffer_kb, ports, headroom_kb, alpha, ingress
        ):
            return n
    return None
