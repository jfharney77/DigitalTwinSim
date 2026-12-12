"""The 99th percentile of response time, from the queue (DCI-070). Pure.

The engine's mean is ``service / (1 - rho)``: an M/M/1 response time. This
module gives the same queue a tail, so p99 is read off a distribution
instead of being a fixed multiple of the mean.

The queue
---------
One server, Poisson arrivals at utilisation ``rho``, service time ``S`` with
mean ``s`` and squared coefficient of variation ``scv`` (c²).

* Mean wait, Pollaczek-Khinchine, exact for M/G/1:
  ``E[W] = s * rho * (1 + scv) / (2 * (1 - rho))``. At ``scv = 1`` the mean
  response ``s + E[W]`` is ``s / (1 - rho)``, the engine's formula.
* The wait's distribution is approximated: a request waits at all with
  probability ``rho`` (exact for M/G/1), and a wait that happens is
  exponential with the rate that makes ``E[W]`` right,
  ``theta = rho / E[W] = 2 * (1 - rho) / (s * (1 + scv))``. So
  ``P(W > t) = rho * exp(-theta * t)``. This is the exact M/M/1 wait.
* ``S`` is Gamma with shape ``k = 1 / scv`` and scale ``s * scv`` (a constant
  ``s`` at ``scv = 0``, exponential at ``scv = 1``), independent of ``W``.

Response ``T = S + W``. Its survival function in closed form, for ``t >= 0``:

    P(T > t) = P(S > t) + rho * exp(-theta * t) * (1 - b * theta)^(-k) * P(k, t * (1/b - theta))

with ``b = s * scv`` and ``P(k, x)`` the regularised lower incomplete gamma
function. The second term is the convolution integral
``rho * Int_0^t f_S(x) exp(-theta (t - x)) dx``: multiplying a Gamma density
by ``exp(theta x)`` gives another Gamma density with the rate lowered by
``theta`` (the exponential tilt). It needs ``1/b > theta``, which holds for
every ``rho`` in (0, 1) when ``scv <= 1``; this module accepts ``scv`` in
[0, 1] only, and treats ``scv`` below ``SCV_FLOOR`` as 0. Two cases have simpler forms and are used directly:

* ``scv = 1``: the terms collapse to ``exp(-t * (1 - rho) / s)``, the exact
  M/M/1 response, so p99 is ``ln(100)`` times the mean at every load.
* ``scv = 0``: ``P(T > t)`` is 1 below ``s`` and ``rho * exp(-theta (t - s))``
  from ``s`` on, so ``p99 = s + ln(100 * rho) / theta`` when ``rho > 0.01``
  and ``s`` otherwise.

What the engine adds to the queue
---------------------------------
The engine's latency is ``service * rebuild_factor / (1 - rho) + added``.
The tail follows the same three parts (``p_response``):

* the rebuild factor scales the service time, so it scales every quantile;
* synchronous replication holds a write for the round trip ``D`` and a read
  for nothing. The engine adds the mean of that, ``w * D`` for write fraction
  ``w``. The distribution is a mixture, not a shift:
  ``P(T > t) = (1 - w) * G(t) + w * G(t - D)``, with ``G`` the queue's
  survival function. When more than 1% of requests are writes the 99th
  percentile lies beyond ``D`` itself;
* the failover blip is added to every request in the hour, so it shifts the
  whole distribution.

How good the approximation is
-----------------------------
Exact at ``scv = 1``. Against the exact M/D/1 queue (``tests/test_tail.py``,
Erlang's series) at ``scv = 0`` it reads high by 2.6% at 90% busy, 5.3% at
80%, 13.3% at 50% and 18.0% at 20%, never by more than 19%; below about 5%
busy it reads low (10% low at 2% busy), where the tail is within half a
service time of the mean. "Errs high" is therefore true from about 5% busy
upward, not everywhere. A seeded Lindley simulation checks the same rows and
three Gamma cases between the two exact ends.
"""

from __future__ import annotations

from math import exp, lgamma, log

#: The percentile this twin reports.
P99 = 0.99

#: Below this c² the service time is treated as constant: its standard
#: deviation is under 1% of its mean, and the Gamma shape 1/c² would be past
#: what the incomplete-gamma routine below is checked for.
SCV_FLOOR = 1e-4

#: Bisection stops when the bracket is this small relative to its upper end.
_REL_TOL = 1e-13
_MAX_BISECTIONS = 200


def check(rho: float, scv: float) -> None:
    if not 0.0 <= rho < 1.0:
        raise ValueError(f"rho must be in [0, 1), got {rho}")
    if not 0.0 <= scv <= 1.0:
        raise ValueError(f"scv must be in [0, 1], got {scv}")


def queue_factor(rho: float, scv: float) -> float:
    """Mean response over mean service: ``1 + rho (1 + scv) / (2 (1 - rho))``.
    Equal to ``1 / (1 - rho)`` at ``scv = 1``."""
    check(rho, scv)
    return 1.0 + rho * (1.0 + scv) / (2.0 * (1.0 - rho))


def mean_wait(service: float, rho: float, scv: float) -> float:
    """Pollaczek-Khinchine mean wait in queue, in the units of ``service``."""
    check(rho, scv)
    return service * rho * (1.0 + scv) / (2.0 * (1.0 - rho))


def mean_response(service: float, rho: float, scv: float) -> float:
    return service + mean_wait(service, rho, scv)


def wait_rate(service: float, rho: float, scv: float) -> float:
    """``theta``: the rate of the exponential that a wait follows when there
    is one. ``rho / E[W]``, which stays finite as ``rho`` goes to 0."""
    check(rho, scv)
    return 2.0 * (1.0 - rho) / (service * (1.0 + scv))


def gamma_p(a: float, x: float) -> float:
    """Regularised lower incomplete gamma ``P(a, x)``: the series below
    ``a + 1``, the continued fraction above (Numerical Recipes 6.2)."""
    if a <= 0.0:
        raise ValueError("a must be positive")
    if x <= 0.0:
        return 0.0
    front = exp(a * log(x) - x - lgamma(a))
    if x < a + 1.0:
        term = 1.0 / a
        total = term
        n = a
        for _ in range(10000):
            n += 1.0
            term *= x / n
            total += term
            if abs(term) < abs(total) * 1e-16:
                break
        return min(1.0, total * front)
    tiny = 1e-300
    b = x + 1.0 - a
    c = 1.0 / tiny
    d = 1.0 / b
    h = d
    for i in range(1, 10000):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < tiny:
            d = tiny
        c = b + an / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-16:
            break
    return max(0.0, 1.0 - front * h)


def survival(t: float, service: float, rho: float, scv: float) -> float:
    """``P(S + W > t)`` for the queue in this module's docstring."""
    check(rho, scv)
    if service <= 0.0:
        raise ValueError("service must be positive")
    if t < 0.0:
        return 1.0
    theta = wait_rate(service, rho, scv)
    if scv < SCV_FLOOR:
        return 1.0 if t < service else rho * exp(-theta * (t - service))
    if scv == 1.0:
        return exp(-t * (1.0 - rho) / service)
    k = 1.0 / scv
    b = service * scv
    s_tail = 1.0 - gamma_p(k, t / b)
    if rho == 0.0:
        return s_tail
    tilt = 1.0 - b * theta          # > 0 for scv <= 1 and rho > 0
    conv = rho * exp(-theta * t - k * log(tilt)) * gamma_p(k, t * tilt / b)
    return min(1.0, s_tail + conv)


def _quantile(sf, hi: float, p: float) -> float:
    """Smallest ``t`` with ``sf(t) <= 1 - p``, for a non-increasing ``sf``."""
    target = 1.0 - p
    lo = 0.0
    if sf(lo) <= target:
        return 0.0
    for _ in range(200):
        if sf(hi) <= target:
            break
        lo = hi
        hi *= 2.0
    for _ in range(_MAX_BISECTIONS):
        mid = 0.5 * (lo + hi)
        if sf(mid) <= target:
            hi = mid
        else:
            lo = mid
        if hi - lo <= _REL_TOL * hi:
            break
    return hi


def closed_form_p99(service: float, rho: float, scv: float) -> float | None:
    """p99 of ``S + W`` where it has a closed form (``scv`` 0 or 1)."""
    check(rho, scv)
    if scv == 1.0:
        return log(100.0) * service / (1.0 - rho)
    if scv < SCV_FLOOR:
        if rho <= 0.01:
            return service
        return service + log(100.0 * rho) / wait_rate(service, rho, scv)
    return None


def p99_response(service: float, rho: float, scv: float) -> float:
    """99th percentile of ``S + W``: closed form at ``scv`` 0 and 1,
    bisection on ``survival`` between."""
    closed = closed_form_p99(service, rho, scv)
    if closed is not None:
        return closed
    return _quantile(lambda t: survival(t, service, rho, scv), service, P99)


def p_response(
    service: float,
    rho: float,
    scv: float,
    *,
    scale: float = 1.0,
    hold: float = 0.0,
    hold_fraction: float = 0.0,
    shift: float = 0.0,
    p: float = P99,
) -> float:
    """The ``p`` quantile of ``scale * (S + W) + B * hold + shift``, where
    ``B`` is 1 with probability ``hold_fraction``: the engine's latency with
    its rebuild factor (``scale``), a replication round trip that only writes
    pay (``hold``, ``hold_fraction``) and a failover blip (``shift``)."""
    check(rho, scv)
    if not 0.0 <= hold_fraction <= 1.0:
        raise ValueError("hold_fraction must be in [0, 1]")
    if scale <= 0.0 or hold < 0.0 or shift < 0.0:
        raise ValueError("scale must be positive; hold and shift non-negative")
    s = service * scale
    if hold == 0.0 or hold_fraction == 0.0:
        if p == P99:
            return shift + p99_response(s, rho, scv)
        return shift + _quantile(lambda t: survival(t, s, rho, scv), s, p)

    def sf(t: float) -> float:
        return (
            (1.0 - hold_fraction) * survival(t, s, rho, scv)
            + hold_fraction * survival(t - hold, s, rho, scv)
        )

    return shift + _quantile(sf, s + hold, p)


def p99_over_mean(rho: float, scv: float) -> float:
    """p99 of the queue alone over its mean: the ratio the fixed model holds
    at 3. Independent of the service time."""
    return p99_response(1.0, rho, scv) / mean_response(1.0, rho, scv)
