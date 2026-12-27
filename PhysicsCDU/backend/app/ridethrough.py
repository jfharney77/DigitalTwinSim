"""Ride-through when the chillers stop: the closed forms (DCI-108).

Pure functions, no constants of their own, in the manner of ``hx.py``: the
engine passes every number in from ``constants.py``. The derivation, the
proof behind the flat cap and the tables these functions reproduce are in
``PhysicsCDU/spec_ride_through.md``; ``tools/cdu_ridethrough_tables.py``
checks each function here against an independent 50 ms simulation.

Two heat capacities, joined by the exchanger:

* ``c_loop``  kJ/K  the coolant inventory and the plate pack. Its
  temperature is the coolant supply ``ts`` (the engine's one node).
* ``c_fac``   kJ/K  the facility water that keeps circulating after the
  chillers stop, well mixed, at ``tf``. Zero means nothing circulates.

With the IT heat ``q`` (kW) constant, the coolant capacity rate ``c_s``
(kW/K) and the exchanger's wide-open transfer rate ``g`` = ε·C_min (kW/K):

    c_loop · dts/dt = q − q_hx
    c_fac  · dtf/dt = q_hx
    q_hx = 0                        valve shut  (supply below its setpoint,
                                    or facility water warmer than the return)
         = q                        valve holding the setpoint
         = g · (ts + q/c_s − tf)    valve wide open

Wide open the system is linear. With D = ts + q/c_s − tf (the gap between
the two inlets), λ = g·(1/c_loop + 1/c_fac) and D∞ = q·c_fac/(g·(c_loop +
c_fac)):

    D(t)  = D∞ + (D₀ − D∞)·e^(−λt)
    ts(t) = ts₀ + q·t/(c_loop + c_fac) + c_fac·(D(t) − D₀)/(c_loop + c_fac)
    tf(t) = tf₀ + q·t/(c_loop + c_fac) − c_loop·(D(t) − D₀)/(c_loop + c_fac)

Every time below is found on that piecewise path: exact for the model,
with a bisection only where an exponential has to be inverted.
"""

from __future__ import annotations

from math import exp, log

BISECTIONS = 80
EPS = 1e-9
NEVER = float("inf")


def supply_limit(q: float, c_s: float, r_bank: float, banks: int,
                 chip_limit_c: float) -> float:
    """Warmest coolant supply that keeps settled silicon at ``chip_limit_c``.

    Silicon = supply + half the loop rise + R·(heat per bank), so the supply
    may reach ``chip_limit_c − q/(2·c_s) − r_bank·q/banks``. It rises as the
    heat falls: a capped rack has more coolant headroom, not only less heat.
    """
    if banks <= 0 or c_s <= 0.0:
        return chip_limit_c
    return chip_limit_c - q / (2.0 * c_s) - r_bank * q / banks


def hold_limit(q: float, c_s: float, g: float, t_set: float) -> float:
    """Facility-water temperature at which the valve is wide open while the
    supply is still on its setpoint: ``t_set + q/c_s − q/g``."""
    if g <= 0.0 or c_s <= 0.0:
        return -NEVER
    return t_set + q / c_s - q / g


def naive_time_to_target(q: float, c_loop: float, c_fac: float, ts0: float,
                         tf0: float, t_set: float, ts_max: float, c_s: float,
                         g: float) -> float:
    """The closed form that assumes the approach keeps its full-load value
    after the valve opens. Kept only to show what it misses."""
    if q <= 0.0:
        return NEVER
    if c_fac <= 0.0 or g <= 0.0:
        return c_loop * (ts_max - ts0) / q
    t_a = c_fac * (hold_limit(q, c_s, g, t_set) - tf0) / q
    return t_a + (c_fac + c_loop) * (ts_max - t_set) / q


def quasi_steady_time_to_target(q: float, c_loop: float, c_fac: float,
                                ts0: float, tf0: float, ts_max: float,
                                c_s: float, g: float) -> float:
    """The corrected closed form: total stored heat ÷ heat rate, with the
    facility water finishing ``φ·q/g − q/c_s`` below the supply limit,
    φ = c_fac/(c_fac + c_loop). The exact path differs from it only by a
    term that decays like e^(−λt)."""
    if q <= 0.0:
        return NEVER
    if c_fac <= 0.0 or g <= 0.0:
        return c_loop * (ts_max - ts0) / q
    phi = c_fac / (c_fac + c_loop)
    tf_end = ts_max - (phi * q / g - q / c_s)
    return (c_fac * (tf_end - tf0) + c_loop * (ts_max - ts0)) / q


def _rising_root(fn, limit: float, lo: float, step: float) -> float:
    """First t ≥ lo with fn(t) ≥ limit, for fn non-decreasing from lo and
    unbounded above."""
    if fn(lo) >= limit:
        return lo
    hi = lo + max(step, 1.0)
    for _ in range(200):
        if fn(hi) >= limit:
            break
        hi = lo + 2.0 * (hi - lo)
    else:
        return NEVER
    for _ in range(BISECTIONS):
        mid = 0.5 * (lo + hi)
        if fn(mid) >= limit:
            hi = mid
        else:
            lo = mid
    return hi


def _segments(q: float, c_loop: float, c_fac: float, ts: float, tf: float,
              t_set: float, c_s: float, g: float):
    """The path from (ts, tf) as a list of segments.

    Each is ``(kind, duration, ts_fn, tf_fn, t_turn)``: the two temperatures
    as functions of time since the segment began, and for a wide-open
    segment the time at which a falling supply turns to rise (0 otherwise).
    The last segment has infinite duration. ``q`` must be positive.
    """
    out = []
    if c_fac <= 0.0 or g <= 0.0 or c_s <= 0.0:
        out.append(("alone", NEVER,
                    lambda t, a=ts: a + q * t / c_loop,
                    lambda t, b=tf: b, 0.0))
        return out

    total = c_loop + c_fac
    lam = g * (1.0 / c_loop + 1.0 / c_fac)
    d_inf = q * c_fac / (g * total)
    tf_hold = hold_limit(q, c_s, g, t_set)

    for _ in range(8):
        d0 = ts + q / c_s - tf
        if ts < t_set - EPS or d0 <= 0.0:
            # Valve shut: the coolant warms alone until it is on its setpoint
            # and warmer, at the return, than the facility water.
            rise = max(t_set - ts, -d0, 0.0) + EPS
            dur = c_loop * rise / q
            out.append(("shut", dur,
                        lambda t, a=ts: a + q * t / c_loop,
                        lambda t, b=tf: b, 0.0))
            ts = ts + rise
            continue
        if ts <= t_set + EPS and tf < tf_hold:
            # Valve holding: all the heat goes to the facility water.
            dur = c_fac * (tf_hold - tf) / q
            out.append(("hold", dur,
                        lambda t, a=t_set: a,
                        lambda t, b=tf: b + q * t / c_fac, 0.0))
            ts, tf = t_set, tf_hold
            continue

        # Valve wide open.
        def d_of(t: float, _d0: float = d0) -> float:
            return d_inf + (_d0 - d_inf) * exp(-lam * t)

        def ts_of(t: float, _ts: float = ts, _d0: float = d0) -> float:
            return _ts + (q * t + c_fac * (d_of(t, _d0) - _d0)) / total

        def tf_of(t: float, _tf: float = tf, _d0: float = d0) -> float:
            return _tf + (q * t - c_loop * (d_of(t, _d0) - _d0)) / total

        # dts/dt = (q − g·D)/c_loop: falling while g·D > q.
        t_turn = 0.0
        if g * d0 > q * (1.0 + 1e-12) and d0 > d_inf:
            t_turn = log((d0 - d_inf) / (q / g - d_inf)) / lam
        if t_turn > 0.0 and ts > t_set + EPS and ts_of(t_turn) < t_set:
            # The exchanger pulls the supply back down to its setpoint; the
            # valve then throttles and holds it.
            lo, hi = 0.0, t_turn
            for _ in range(BISECTIONS):
                mid = 0.5 * (lo + hi)
                if ts_of(mid) > t_set:
                    lo = mid
                else:
                    hi = mid
            out.append(("open", hi, ts_of, tf_of, hi))
            ts, tf = t_set, tf_of(hi)
            continue
        out.append(("open", NEVER, ts_of, tf_of, t_turn))
        return out
    out.append(("alone", NEVER, lambda t, a=ts: a + q * t / c_loop,
                lambda t, b=tf: b, 0.0))
    return out


def time_to_supply(limit_c: float, q: float, c_loop: float, c_fac: float,
                   ts: float, tf: float, t_set: float, c_s: float,
                   g: float) -> float:
    """Seconds until the coolant supply reaches ``limit_c`` with the heat
    ``q`` constant and no chiller. 0 if it is there already, ``inf`` if the
    heat is zero."""
    if ts >= limit_c:
        return 0.0
    if q <= 0.0:
        return NEVER
    elapsed = 0.0
    for kind, dur, ts_fn, _tf_fn, t_turn in _segments(
            q, c_loop, c_fac, ts, tf, t_set, c_s, g):
        if kind == "hold":
            if limit_c <= t_set + EPS:
                return elapsed
        elif kind in ("shut", "alone"):
            t = c_loop * (limit_c - ts_fn(0.0)) / q
            if t <= dur:
                return elapsed + max(t, 0.0)
        elif dur == NEVER:
            scale = (c_loop + c_fac) * max(limit_c - ts_fn(t_turn), 1.0) / q
            return elapsed + _rising_root(ts_fn, limit_c, t_turn, scale)
        elapsed += dur
    return NEVER


def time_to_facility(limit_c: float, q: float, c_loop: float, c_fac: float,
                     ts: float, tf: float, t_set: float, c_s: float,
                     g: float) -> float:
    """Seconds until the circulating facility water reaches ``limit_c``.
    ``inf`` when nothing circulates or the heat is zero."""
    if c_fac <= 0.0 or g <= 0.0 or q <= 0.0:
        return NEVER
    if tf >= limit_c:
        return 0.0
    elapsed = 0.0
    for kind, dur, _ts_fn, tf_fn, _t_turn in _segments(
            q, c_loop, c_fac, ts, tf, t_set, c_s, g):
        if kind == "hold":
            t = c_fac * (limit_c - tf_fn(0.0)) / q
            if t <= dur:
                return elapsed + max(t, 0.0)
        elif kind == "open":
            if dur == NEVER:
                scale = (c_loop + c_fac) * max(limit_c - tf_fn(0.0), 1.0) / q
                return elapsed + _rising_root(tf_fn, limit_c, 0.0, scale)
            if tf_fn(dur) >= limit_c:
                return elapsed + _rising_root(tf_fn, limit_c, 0.0, dur)
        elif kind == "alone":
            return NEVER
        elapsed += dur
    return NEVER


def state_at(t: float, q: float, c_loop: float, c_fac: float, ts: float,
             tf: float, t_set: float, c_s: float, g: float
             ) -> tuple[float, float]:
    """(supply, facility water) ``t`` seconds along the same path."""
    if q <= 0.0:
        return ts, tf
    left = t
    last = (ts, tf)
    for _kind, dur, ts_fn, tf_fn, _t_turn in _segments(
            q, c_loop, c_fac, ts, tf, t_set, c_s, g):
        if left <= dur:
            return ts_fn(left), tf_fn(left)
        left -= dur
        last = (ts_fn(dur), tf_fn(dur))
    return last


# --- Spending the budget: the flat cap -------------------------------------

def clock_fraction(p: float, p_idle: float, p_full: float) -> float:
    """Clock speed, as a fraction of full, at heat ``p``.

    Estimate (DVFS): the part of the heat above idle goes as f·V² with V
    following f, so as the cube of the clock; the clock is the cube root of
    that share. 1 at ``p_full``, 0 at or below ``p_idle``.
    """
    if p_full <= p_idle:
        return 0.0
    share = (p - p_idle) / (p_full - p_idle)
    if share <= 0.0:
        return 0.0
    return min(share, 1.0) ** (1.0 / 3.0)


def flat_cap_heat(horizon_s: float, p_min: float, p_max: float, time_at):
    """The largest constant heat in [p_min, p_max] whose ride-through time
    ``time_at(p)`` is at least ``horizon_s``.

    ``time_at`` falls as the heat rises (tested), so bisection finds the
    crossing. Returns ``(p, feasible)``; not feasible means even ``p_min``
    runs out before the horizon, and ``p_min`` is returned.
    """
    if time_at(p_max) >= horizon_s:
        return p_max, True
    if time_at(p_min) < horizon_s:
        return p_min, False
    lo, hi = p_min, p_max
    for _ in range(BISECTIONS):
        mid = 0.5 * (lo + hi)
        if time_at(mid) >= horizon_s:
            lo = mid
        else:
            hi = mid
    return lo, True
