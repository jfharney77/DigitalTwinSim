"""Fan-loop control shared by the physics engines (DCI-098).

Pure: imports nothing but ``math`` and ``dataclasses``, so an engine that
calls it still passes its AST purity test.

The suite's fan law ``u = clamp(u + kp · err)`` adds the error to the last
speed every tick. That is an integral controller, not a proportional one.
Around a first-order thermal mass ``T += (T_ss(u) − T) · DT/τ`` it makes a
second-order loop whose state matrix has determinant ``1 − DT/τ`` whatever
the gain, so its ringing decays by ``√(1 − DT/τ)`` per tick and no ``kp``
can make it settle faster (``loop_poles``; derivation in
``docs/spec_fan_loop.md``).

The alternative is a PI controller in velocity form,

    u_k = clamp(u_{k−1} + Kc (e_k − e_{k−1}) + Kc (DT / Ti) e_k, floor, ceil)

which cannot wind up, because the clamp acts on the output each tick. With
``Ti = τ`` the integral term cancels the thermal pole and the closed loop
is first order with time constant ``τ / (Kc g)``, where ``g = −∂T_ss/∂u``
in K per % rpm. ``g`` varies about fifty-fold across the speed range, so
the gain is scheduled: ``Kc = clamp(λ / ĝ, kc_min, kc_max)``, with ``ĝ``
taken by central difference of the engine's own steady-state function at
the speed where that function meets the target (``settling_speed``): at an
equilibrium that is the current speed, and during a large load step it is
where the loop is going, which is what keeps the move from being timid. ``"pi-fixed"`` is the same law with one fixed ``Kc``,
the setting a real controller without a plant model could have.

None of this is a claim about any vendor's firmware: real fan control uses
tables, per-sensor offsets and slew limits that are not published.
"""

from __future__ import annotations

import cmath
import math
from dataclasses import dataclass

MODES = ("integral", "pi", "pi-fixed")


@dataclass(frozen=True)
class FanLoop:
    """One fan controller's settings.

    ``kp`` is the integral law's gain (% rpm per K per tick). ``lam`` is the
    scheduled PI's target loop gain ``Kc · g`` (dimensionless; 2 gives a
    closed-loop time constant of τ/2). ``kc_fixed`` is ``Kc`` for
    ``"pi-fixed"``. ``ti_s`` is the integral time, normally the thermal
    time constant of the part being cooled.
    """

    mode: str = "integral"
    kp: float = 3.0
    lam: float = 2.0
    kc_fixed: float = 1.5
    kc_min: float = 0.2
    kc_max: float = 40.0
    ti_s: float = 20.0
    dt_s: float = 1.0

    def __post_init__(self) -> None:
        if self.mode not in MODES:
            raise ValueError(f"unknown fan controller mode {self.mode!r}")
        if self.ti_s <= 0 or self.dt_s <= 0:
            raise ValueError("ti_s and dt_s must be positive")
        if not 0 < self.kc_min <= self.kc_max:
            raise ValueError("need 0 < kc_min <= kc_max")


def scheduled_gain(loop: FanLoop, g_hat: float) -> float:
    """The PI's proportional gain Kc (% rpm per K) for plant gain ``g_hat``
    (K per % rpm). Fixed in ``"pi-fixed"``; ``λ / ĝ`` clamped otherwise. A
    plant that has stopped responding (``ĝ ≤ 0``, e.g. a heatsink past its
    reference airflow) gets the largest gain."""
    if loop.mode == "pi-fixed":
        return loop.kc_fixed
    if g_hat <= 0:
        return loop.kc_max
    return max(loop.kc_min, min(loop.kc_max, loop.lam / g_hat))


def step(loop: FanLoop, u_prev: float, err: float, e_prev: float,
         g_hat: float, floor: float, ceil: float,
         ti_s: float | None = None) -> float:
    """One tick of the controller: the new commanded speed (% rpm).

    ``err`` is measured temperature minus target (K); ``e_prev`` the error
    the controller saw last tick (pass ``err`` on the first tick, so there
    is no proportional kick). ``g_hat`` is ignored by the integral law and
    by ``"pi-fixed"``. ``ti_s`` overrides the loop's integral time, for an
    engine whose parts have different time constants.
    """
    if loop.mode == "integral":
        return max(floor, min(ceil, u_prev + loop.kp * err))
    kc = scheduled_gain(loop, g_hat)
    ti = loop.ti_s if ti_s is None else ti_s
    u = u_prev + kc * (err - e_prev) + kc * (loop.dt_s / ti) * err
    return max(floor, min(ceil, u))


def central_difference(f, u: float, delta: float) -> float:
    """``ĝ = −(f(u + δ) − f(u − δ)) / 2δ``: the plant gain in K per % rpm,
    positive when more fan cools the part. ``f`` maps a fan speed to a
    steady-state temperature."""
    return -(f(u + delta) - f(u - delta)) / (2.0 * delta)


def settling_speed(f, target: float, floor: float, ceil: float,
                   iters: int = 30) -> float:
    """The speed at which the steady temperature ``f(u)`` meets ``target``,
    by bisection on [floor, ceil]; the floor or the ceiling when the target
    lies outside the range. ``f`` falls as speed rises. A scheduled PI reads
    its plant gain here, where the loop will settle, because the plant is
    convex in speed: the slope at a low current speed overstates what the
    next few percent buy and makes a large move timid."""
    if f(floor) <= target:
        return floor
    if f(ceil) >= target:
        return ceil
    lo, hi = floor, ceil
    for _ in range(iters):
        mid = (lo + hi) / 2.0
        if f(mid) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def lag_factor(lag_s: float, dt_s: float = 1.0) -> float:
    """Exact per-tick blend of a first-order lag, ``1 − e^(−DT/lag)``; 1 (no
    lag) when ``lag_s`` is 0."""
    if lag_s <= 0:
        return 1.0
    return 1.0 - math.exp(-dt_s / lag_s)


# --- Analysis helpers (tests and Explain entries) --------------------------


def loop_poles(k: float, g: float, tau: float, dt: float = 1.0) -> tuple[complex, complex]:
    """Eigenvalues of the integral loop's state matrix, in the engines'
    order of operations (temperature moves, then the fan integrates the new
    error):

        A = [[1 − a, −a g], [K (1 − a), 1 − a K g]],  a = DT/τ.

    ``det A = 1 − a`` for every K and g."""
    a = dt / tau
    tr = 2.0 - a - a * k * g
    det = 1.0 - a
    disc = cmath.sqrt(tr * tr - 4.0 * det)
    return (tr + disc) / 2.0, (tr - disc) / 2.0


def loop_matrix(k: float, g: float, tau: float, dt: float = 1.0) -> tuple[tuple[float, float], tuple[float, float]]:
    """The state matrix ``loop_poles`` diagonalises, for tests."""
    a = dt / tau
    return ((1.0 - a, -a * g), (k * (1.0 - a), 1.0 - a * k * g))


def ring(k: float, g: float, tau: float, dt: float = 1.0) -> dict:
    """What the integral loop's poles predict: pole modulus per tick,
    ringing period (s; None when the poles are real), damping ratio, and
    the 2 % settling time of the envelope (s)."""
    p1, p2 = loop_poles(k, g, tau, dt)
    mod = max(abs(p1), abs(p2))
    ang = abs(cmath.phase(p1))
    period = (2.0 * math.pi / ang) * dt if ang > 1e-12 else None
    # z = exp(s dt): s = ln|z|/dt + j arg z/dt; zeta = −Re s / |s|.
    s = complex(math.log(mod), ang) / dt
    zeta = -s.real / abs(s) if abs(s) > 0 else 1.0
    settle = math.log(0.02) / math.log(mod) * dt if 0 < mod < 1 else math.inf
    return {"modulus": mod, "period_s": period, "zeta": zeta, "settle_2pct_s": settle}


def real_pole_gain_bound(tau: float, dt: float = 1.0) -> float:
    """The largest K·g for which the integral loop's poles are real
    (``tr² ≥ 4 det``): ``(2 − a − 2√(1 − a)) / a``."""
    a = dt / tau
    return (2.0 - a - 2.0 * math.sqrt(1.0 - a)) / a


def open_loop(mode: str, gain: float, g: float, tau: float, w: float, *,
              ti_s: float | None = None, sensor_lag_s: float = 0.0,
              fan_lag_s: float = 0.0, dt: float = 1.0) -> complex:
    """Continuous open-loop response L(jω) of the fan loop.

    ``"integral"``: ``(K/DT) g / (s (τ s + 1))``. PI (either mode):
    ``Kc (1 + 1/(Ti s)) g / (τ s + 1)``. Each lag multiplies by
    ``1 / (lag s + 1)``."""
    s = complex(0.0, w)
    plant = g / (tau * s + 1.0)
    if mode == "integral":
        ctrl = (gain / dt) / s
    else:
        ti = tau if ti_s is None else ti_s
        ctrl = gain * (1.0 + 1.0 / (ti * s))
    lags = 1.0
    for lag in (sensor_lag_s, fan_lag_s):
        if lag > 0:
            lags /= (lag * s + 1.0)
    return ctrl * plant * lags


def _bisect_log(fn, lo: float, hi: float, iters: int = 200) -> float:
    """Root of a function that changes sign once on [lo, hi], bisected in
    log ω."""
    a, b = math.log(lo), math.log(hi)
    fa = fn(math.exp(a))
    for _ in range(iters):
        m = (a + b) / 2.0
        fm = fn(math.exp(m))
        if (fm > 0) == (fa > 0):
            a, fa = m, fm
        else:
            b = m
    return math.exp((a + b) / 2.0)


def margins(mode: str, gain: float, g: float, tau: float, *,
            ti_s: float | None = None, sensor_lag_s: float = 0.0,
            fan_lag_s: float = 0.0, dt: float = 1.0) -> dict:
    """Gain crossover (rad/s), phase margin (degrees) and gain margin (dB)
    of the continuous loop. The gain margin is None when the phase never
    reaches −180°. Negative margins mean the closed loop is unstable."""
    kw = dict(ti_s=ti_s, sensor_lag_s=sensor_lag_s, fan_lag_s=fan_lag_s, dt=dt)

    def mag(w: float) -> float:
        return abs(open_loop(mode, gain, g, tau, w, **kw)) - 1.0

    def phase(w: float) -> float:
        # Unwrapped: the sum of each factor's phase.
        ph = -math.pi / 2.0 if mode == "integral" else math.atan2(-1.0, (ti_s or tau) * w)
        ph -= math.atan(tau * w)
        for lag in (sensor_lag_s, fan_lag_s):
            if lag > 0:
                ph -= math.atan(lag * w)
        return ph

    lo, hi = 1e-6, 1e3
    wc = _bisect_log(mag, lo, hi)
    pm = 180.0 + math.degrees(phase(wc))
    gm = None
    w180 = None
    if phase(hi) < -math.pi:
        w180 = _bisect_log(lambda w: phase(w) + math.pi, lo, hi)
        gm = -20.0 * math.log10(abs(open_loop(mode, gain, g, tau, w180, **kw)))
    return {"crossover_rad_s": wc, "phase_margin_deg": pm,
            "gain_margin_db": gm, "phase_crossover_rad_s": w180}


def count_reversals(series, threshold: float = 0.05) -> int:
    """Changes of direction in a fan-speed series: a move larger than
    ``threshold`` against the direction of the last such move."""
    direction = 0
    flips = 0
    for prev, cur in zip(series, series[1:]):
        d = cur - prev
        if abs(d) <= threshold:
            continue
        sign = 1 if d > 0 else -1
        if direction and sign != direction:
            flips += 1
        direction = sign
    return flips


def ring_period(times, series, settled: float) -> float | None:
    """Mean period (s) of the ringing about ``settled``: twice the mean
    spacing of the crossings of ``series − settled``. None with fewer than
    three crossings."""
    crossings = []
    for (t0, a), (t1, b) in zip(zip(times, series), zip(times[1:], series[1:])):
        x0, x1 = a - settled, b - settled
        if x0 == 0:
            continue
        if (x0 < 0) != (x1 < 0) or x1 == 0:
            crossings.append(t0 + (t1 - t0) * x0 / (x0 - x1))
    if len(crossings) < 3:
        return None
    gaps = [b - a for a, b in zip(crossings, crossings[1:])]
    return 2.0 * sum(gaps) / len(gaps)
