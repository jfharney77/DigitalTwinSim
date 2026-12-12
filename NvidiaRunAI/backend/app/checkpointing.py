"""How often a workload should checkpoint (DCI-104). Pure arithmetic.

A workload saves its state every ``tau`` minutes of work. A save takes
``delta`` minutes, during which no work is done. It is interrupted at a mean
interval of ``m`` minutes, and an interruption throws away whatever was done
since the last completed save. Two costs pull against each other:

    w(tau) = delta / tau  +  tau / (2 m)

The first term is the share of time spent writing. The second is the expected
loss: an interruption lands on average half-way through an interval, so it
costs ``tau / 2``, once per ``m``. Setting ``dw/dtau = 0`` gives **Young's
interval** (J. W. Young, 1974):

    tau* = sqrt(2 delta m)

at which the two terms are equal, each ``sqrt(delta / 2m)``.

``w`` is a first-order approximation. It ignores an interruption that lands
during a write and it ignores two interruptions in one interval, so it holds
when ``delta`` is much smaller than ``m``. The reference it is checked
against here is the renewal model with exponentially distributed
interruptions and a free restart: finishing one segment of ``tau`` work and
its ``delta`` write takes ``m (exp((tau + delta) / m) - 1)`` minutes on
average, so the waste is ``1 - tau / that`` (``exact_waste``). **Daly's
interval** (J. T. Daly, 2006) is the higher-order estimate of that model's
optimum:

    tau = sqrt(2 delta m) (1 + (1/3) sqrt(delta / 2m) + (1/9)(delta / 2m)) - delta
    tau = m                                             when delta >= 2 m

What the numerical check finds (``tests/test_checkpointing.py`` repeats it):
at ``delta = 2``, ``m = 250`` Young gives 31.6 minutes, Daly 30.3, and the
renewal model's optimum is 30.3. Young's interval is 1.3 minutes long there,
and by the renewal model it costs 0.01 of a percentage point of waste more
than the optimum. At ``m`` of months the three agree to a minute. The
first-order ``w`` itself reads 12.6 % at the optimum where the renewal model
reads 12.1 %. So Young's interval is used while ``delta / m`` is at most
``DALY_ABOVE`` and Daly's above it (``optimal_interval``), and every waste
rate the twin shows is the first-order ``w``, named as such.

Neither formula is sourced from a document opened for this twin: both are
textbook results, stated here from their derivations and checked numerically.
"""

from __future__ import annotations

import math

#: Above this ratio of write time to interruption interval the first-order
#: optimum is replaced by Daly's. At the ratio itself Young's interval is
#: about 15 % longer than the renewal model's optimum.
DALY_ABOVE = 0.1


def young_interval(delta: float, m: float) -> float:
    """Young's first-order optimum, in the units of its arguments."""
    return math.sqrt(2.0 * delta * m)


def daly_interval(delta: float, m: float) -> float:
    """Daly's higher-order optimum for the renewal model."""
    if delta >= 2.0 * m:
        return m
    x = delta / (2.0 * m)
    return math.sqrt(2.0 * delta * m) * (1.0 + math.sqrt(x) / 3.0 + x / 9.0) - delta


def approximation_for(delta: float, m: float) -> str:
    """Which of the two ``optimal_interval`` uses for these inputs."""
    return "daly" if delta / m > DALY_ABOVE else "young"


def optimal_interval(delta: float, m: float) -> float:
    """Young's interval while ``delta`` is small beside ``m``, Daly's above
    ``DALY_ABOVE``."""
    if approximation_for(delta, m) == "daly":
        return daly_interval(delta, m)
    return young_interval(delta, m)


def waste_rate(tau: float, delta: float, m: float) -> float:
    """First-order waste: the share of time written plus the expected share
    lost. ``delta = 0`` gives the expected loss alone."""
    return delta / tau + tau / (2.0 * m)


def exact_waste(tau: float, delta: float, m: float) -> float:
    """Waste under the renewal model: exponential interruptions at mean
    ``m``, a failed segment restarted from its last save at no extra cost."""
    return 1.0 - tau / (m * math.expm1((tau + delta) / m))


def whole_minutes(tau: float) -> int:
    """An interval as the engine uses it: whole minutes, at least one. Halves
    round up, so the result does not depend on the float's last bit being
    even or odd."""
    return max(1, math.floor(tau + 0.5))
