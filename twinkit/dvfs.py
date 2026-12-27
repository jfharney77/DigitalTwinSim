"""A power cap spent through the clock, over several sockets (DCI-253).

One socket at clock fraction ``x = f / f_max`` in ``[x_min, 1]`` draws

    P(x) = P_static + D x^3

(dynamic power goes as frequency times voltage squared, with voltage tracking
frequency). A unit of its work takes

    t(x) = a / x + m

where ``a`` is the part that scales with the clock and ``m`` the part that
does not (waiting on memory). Its rate is ``r(x) = 1 / t(x) = x / (a + m x)``.

Two facts carry every result here:

* ``r`` is increasing and concave in ``x``, and ``x(P) = ((P - P_static) / D)
  ^ (1/3)`` is increasing and concave in ``P``, so ``r(P)`` is increasing and
  concave. For identical sockets the sum of rates under a fixed total is
  therefore largest at the equal split (Jensen).
* When the sockets are paced together (the answer needs every socket, or the
  load arrives in a fixed mix ``L``), the service level is ``min_i r_i / L_i``
  and the watts needed to reach a level ``s`` never fall as ``s`` rises, so
  the best split is found by bisection on ``s`` (:func:`water_fill`).

Every default a caller passes in is an estimate: no vendor publishes a
per-socket power-versus-clock curve. Pure: no IO, no clock, no randomness.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

__all__ = [
    "ClockLaw", "Work", "Split", "even_split", "water_fill", "service_level",
    "total_rate", "hold_watts",
]

#: Halvings of the service-level interval; far below any figure shown.
_BISECTIONS = 80


@dataclass(frozen=True)
class ClockLaw:
    """``P(x) = static_w + dynamic_w * x^3`` for ``x`` in ``[x_min, 1]``."""

    static_w: float
    dynamic_w: float
    x_min: float

    def __post_init__(self) -> None:
        if self.static_w < 0 or self.dynamic_w <= 0:
            raise ValueError("static_w must be >= 0 and dynamic_w > 0")
        if not 0 < self.x_min <= 1:
            raise ValueError("x_min must be in (0, 1]")

    def watts(self, x: float) -> float:
        return self.static_w + self.dynamic_w * x ** 3

    @property
    def full_watts(self) -> float:
        return self.watts(1.0)

    @property
    def floor_watts(self) -> float:
        return self.watts(self.x_min)

    def clock_for_watts(self, watts: float) -> float | None:
        """The fastest clock a socket can hold on ``watts``; ``None`` below
        the floor (the socket cannot run at all inside that budget)."""
        if watts < self.floor_watts - 1e-9:
            return None
        if watts >= self.full_watts:
            return 1.0
        x = ((watts - self.static_w) / self.dynamic_w) ** (1.0 / 3.0)
        return min(1.0, max(self.x_min, x))


@dataclass(frozen=True)
class Work:
    """``t(x) = compute / x + memory``: time for one unit of work."""

    compute: float
    memory: float

    def __post_init__(self) -> None:
        if self.compute <= 0 or self.memory < 0:
            raise ValueError("compute must be > 0 and memory >= 0")

    def time(self, x: float) -> float:
        return self.compute / x + self.memory

    def rate(self, x: float) -> float:
        return x / (self.compute + self.memory * x)

    def clock_for_rate(self, rate: float) -> float | None:
        """The clock that gives ``rate``; ``None`` when no clock up to 1 can
        (the memory term alone already takes longer than ``1 / rate``)."""
        if rate <= 0:
            return 0.0
        spare = 1.0 / rate - self.memory
        if spare <= 0:
            return None
        x = self.compute / spare
        return None if x > 1.0 + 1e-12 else min(1.0, x)


@dataclass(frozen=True)
class Split:
    """One way to spend a cap: a clock per socket and what it buys."""

    clocks: tuple[float, ...]
    watts: tuple[float, ...]
    rates: tuple[float, ...]
    service: float

    @property
    def watts_used(self) -> float:
        return sum(self.watts)


def service_level(rates: Sequence[float], loads: Sequence[float]) -> float:
    """Rate per unit of load on the socket that sets the pace."""
    return min(r / l for r, l in zip(rates, loads))


def total_rate(rates: Sequence[float]) -> float:
    return sum(rates)


def _split(law: ClockLaw, works: Sequence[Work], loads: Sequence[float],
           clocks: Sequence[float]) -> Split:
    rates = tuple(w.rate(x) for w, x in zip(works, clocks))
    return Split(
        clocks=tuple(clocks),
        watts=tuple(law.watts(x) for x in clocks),
        rates=rates,
        service=service_level(rates, loads),
    )


def even_split(law: ClockLaw, works: Sequence[Work], loads: Sequence[float],
               cap_w: float) -> Split | None:
    """Every socket gets ``cap / n`` and runs as fast as that allows.
    ``None`` when a share is below the floor."""
    n = len(works)
    x = law.clock_for_watts(cap_w / n)
    if x is None:
        return None
    return _split(law, works, loads, [x] * n)


def _clocks_for(law: ClockLaw, works: Sequence[Work], loads: Sequence[float],
                s: float) -> list[float] | None:
    out = []
    for w, l in zip(works, loads):
        x = w.clock_for_rate(s * l)
        if x is None:
            return None
        out.append(max(law.x_min, x))
    return out


def water_fill(law: ClockLaw, works: Sequence[Work], loads: Sequence[float],
               cap_w: float) -> Split | None:
    """The split that maximises ``min_i r_i / L_i`` under ``sum P_i <= cap``.

    For a target ``s`` socket ``i`` needs the clock with ``r_i = s L_i``,
    raised to the floor if it is below it. That clock never falls as ``s``
    rises and ``P`` rises with the clock, so the watts needed are
    non-decreasing in ``s`` and bisection finds the largest ``s`` that fits.
    Sockets held at the floor are served faster than they need to be; watts
    the plan does not need are left unspent. ``None`` when the cap is below
    ``n`` floors."""
    n = len(works)
    if cap_w < n * law.floor_watts - 1e-9:
        return None

    def need(s: float) -> float | None:
        xs = _clocks_for(law, works, loads, s)
        return None if xs is None else sum(law.watts(x) for x in xs)

    top = min(w.rate(1.0) / l for w, l in zip(works, loads))
    top_need = need(top)
    if top_need is not None and top_need <= cap_w + 1e-9:
        s = top
    else:
        lo = min(w.rate(law.x_min) / l for w, l in zip(works, loads))
        hi = top
        for _ in range(_BISECTIONS):
            mid = (lo + hi) / 2
            w = need(mid)
            if w is not None and w <= cap_w:
                lo = mid
            else:
                hi = mid
        s = lo
    clocks = _clocks_for(law, works, loads, s)
    assert clocks is not None
    return _split(law, works, loads, clocks)


def hold_watts(law: ClockLaw, works: Sequence[Work], loads: Sequence[float]) -> float:
    """The smallest cap at which :func:`water_fill` still gives the uncapped
    service level."""
    top = min(w.rate(1.0) / l for w, l in zip(works, loads))
    clocks = _clocks_for(law, works, loads, top)
    assert clocks is not None
    return sum(law.watts(x) for x in clocks)
