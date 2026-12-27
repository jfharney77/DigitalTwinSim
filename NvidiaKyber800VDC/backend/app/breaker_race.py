"""The breaker's race on a shorted 800 V bus (DCI-258): closed forms, no IO.

``app/fault.py`` (TI-044) gives each device a fixed time to open and asks
which racks survive. This module asks a different question of the same
circuit: a solid-state breaker does not open at a fixed time, it trips when
the current crosses a threshold and interrupts a short delay later. How much
current is it then carrying, and how much energy is in the loop?

The circuit is the series RLC of ``fault.py``: the bus capacitance ``C``,
charged to ``V``, discharges into a bolted short through the loop's ``L`` and
``R``::

    L di/dt + R i + q/C = 0,   q(0) = C V,   i(0) = 0

With ``alpha = R/2L`` and ``w0 = 1/sqrt(LC)`` there are three regimes, all
written out in real arithmetic here (``fault.py`` covers them with one complex
expression, and a test holds the two together):

- under-damped (``alpha < w0``), ``wd = sqrt(w0^2 - alpha^2)``::

      i = V/(wd L) exp(-alpha t) sin(wd t)

- critically damped: ``i = (V/L) t exp(-alpha t)``
- over-damped, ``beta = sqrt(alpha^2 - w0^2)``::

      i = V/(beta L) exp(-alpha t) sinh(beta t)

In every regime ``di/dt`` at ``t = 0`` is ``V/L``. While the current is far
below its peak it is close to ``(V/L) t``, so a breaker that trips at
``I_trip`` and opens ``tau`` later is carrying about

    I_open = I_trip + (V/L) tau

and the loop's inductance holds ``L I_open^2 / 2``. Neither contains ``C``.
The capacitance sets how high the current would go, and the breaker never
lets it get there. ``open_at`` uses the closed form, not this approximation.

As in ``fault.py``, when the capacitor voltage reaches zero it stays there
(the converters' diodes carry the loop current), and the current decays as
``exp(-tR/L)``. A breaker that takes milliseconds opens after all of that:
every joule that was in the capacitors has gone into the loop's resistance,
which is ``C V^2 / 2R`` of I squared t whatever the waveform.

Every circuit value is an estimate. NVIDIA has published no bus capacitance,
loop inductance, trip threshold or breaker timing for Kyber. A bolted short is
the worst case: a real fault has an arc, whose voltage lowers the current. A
real solid-state breaker limits current and clamps the voltage as it opens,
so trip-plus-delay is a floor on what the device must handle, not a design.
Derivation and deviations: ``spec_fault_race.md``. Pure.
"""

from __future__ import annotations

import math
from typing import NamedTuple

from .anatomy import BUS_VOLTS, CF_BUS_VOLTS  # noqa: F401  (re-exported for the tool)
from .engine import RATED_BUSBAR_WATTS, busbar_amps, busbar_loss_watts
from .fault import BUS_CAPACITANCE_MF, LOOP_INDUCTANCE_UH, LOOP_RESISTANCE_MOHM

#: Rated current of the rack busbar at each voltage (the engine's own).
RATED_AMPS = busbar_amps(RATED_BUSBAR_WATTS, BUS_VOLTS)
CF_RATED_AMPS = busbar_amps(RATED_BUSBAR_WATTS, CF_BUS_VOLTS)

#: The rack busbar's own resistance, from the engine's loss at rated current.
BUSBAR_OHMS = busbar_loss_watts(RATED_BUSBAR_WATTS, BUS_VOLTS) / RATED_AMPS**2

# --- estimates -----------------------------------------------------------------
#: Bus capacitance behind the fault, mF. 4 mF holds 1,280 J at 800 V, near the
#: 1,200 J per supply this twin's catalog gives for NVIDIA's first power rack.
CAP_CHOICES_MF = (2.0, 4.0, 8.0)
DEFAULT_CAP_MF = 4.0
#: Fault-loop inductance, uH: a few metres of busway out and back.
LOOP_CHOICES_UH = (0.5, 1.0, 2.0)
DEFAULT_LOOP_UH = 1.0
#: Loop resistance, ohms: busbar, joints, capacitor ESR and the fault itself.
LOOP_OHMS = 5e-3
#: The breaker trips at this multiple of rated current.
TRIP_MULTIPLE = 2.0
#: From crossing the threshold to the current being interrupted, us.
DELAY_CHOICES_US = (1.0, 2.0, 5.0, 10.0)
DEFAULT_DELAY_US = 2.0
#: A mechanical breaker's time to open, s. NVIDIA's 2026 white paper gives up
#: to approximately 20 ms for a moulded-case breaker on a 125 A branch; no
#: figure is published for a 1,250 A rack feed, so using it here is an estimate.
MCCB_OPEN_S = 20e-3
#: What DCI-258 assumed for the same breaker.
SPEC_MCCB_OPEN_S = 10e-3
#: The rectifier's current limit while it feeds the fault, times rated.
RECTIFIER_LIMIT_MULTIPLE = 1.5

BREAKERS = ("sscb", "mccb")

#: The DC fault page's own circuit (``fault.py``), for comparison.
PAGE_CIRCUIT_MF = BUS_CAPACITANCE_MF.value
PAGE_CIRCUIT_UH = LOOP_INDUCTANCE_UH.value
PAGE_CIRCUIT_OHMS = LOOP_RESISTANCE_MOHM.value * 1e-3

#: Relative width of the band treated as critically damped.
_CRITICAL_BAND = 1e-9


class Circuit(NamedTuple):
    volts: float
    farads: float
    henries: float
    ohms: float


def circuit(cap_mf: float, loop_uh: float, volts: float = BUS_VOLTS, ohms: float = LOOP_OHMS) -> Circuit:
    return Circuit(float(volts), cap_mf * 1e-3, loop_uh * 1e-6, float(ohms))


def alpha(c: Circuit) -> float:
    return c.ohms / (2.0 * c.henries)


def omega0(c: Circuit) -> float:
    return 1.0 / math.sqrt(c.henries * c.farads)


def zeta(c: Circuit) -> float:
    """Damping ratio, (R/2) sqrt(C/L)."""
    return alpha(c) / omega0(c)


def z0_ohms(c: Circuit) -> float:
    """Characteristic impedance sqrt(L/C); V/Z0 is the undamped peak."""
    return math.sqrt(c.henries / c.farads)


def regime(c: Circuit) -> str:
    z = zeta(c)
    if abs(z - 1.0) <= _CRITICAL_BAND:
        return "critical"
    return "underdamped" if z < 1.0 else "overdamped"


def slope_amps_per_s(c: Circuit) -> float:
    return c.volts / c.henries


def ringing(t: float, c: Circuit) -> tuple[float, float]:
    """(current, capacitor voltage) of the bare series RLC, with no diodes."""
    a, w0 = alpha(c), omega0(c)
    decay = math.exp(-a * t)
    kind = regime(c)
    if kind == "critical":
        return c.volts / c.henries * t * decay, c.volts * decay * (1.0 + a * t)
    if kind == "underdamped":
        wd = math.sqrt(w0 * w0 - a * a)
        s, co = math.sin(wd * t), math.cos(wd * t)
        return c.volts / (wd * c.henries) * decay * s, c.volts * decay * (co + a / wd * s)
    beta = math.sqrt(a * a - w0 * w0)
    # exp(-a t) sinh(b t) written so that neither factor overflows.
    e_minus = math.exp(-(a - beta) * t)
    e_plus = math.exp(-(a + beta) * t)
    sinh_d, cosh_d = 0.5 * (e_minus - e_plus), 0.5 * (e_minus + e_plus)
    return c.volts / (beta * c.henries) * sinh_d, c.volts * (cosh_d + a / beta * sinh_d)


def peak_seconds(c: Circuit) -> float:
    """When di/dt = 0, which is when the capacitor voltage equals R i."""
    a, w0 = alpha(c), omega0(c)
    kind = regime(c)
    if kind == "critical":
        return 1.0 / a
    if kind == "underdamped":
        wd = math.sqrt(w0 * w0 - a * a)
        return math.atan2(wd, a) / wd
    beta = math.sqrt(a * a - w0 * w0)
    return math.atanh(beta / a) / beta


def bus_empty_seconds(c: Circuit) -> float:
    """When the capacitor voltage reaches zero: only an under-damped loop
    gets there."""
    if regime(c) != "underdamped":
        return math.inf
    a, w0 = alpha(c), omega0(c)
    wd = math.sqrt(w0 * w0 - a * a)
    return (math.pi - math.atan2(wd, a)) / wd


def current_amps(t: float, c: Circuit) -> float:
    """Fault current with the diode clamp of ``fault.py``."""
    t0 = bus_empty_seconds(c)
    if t <= t0:
        return ringing(t, c)[0]
    return ringing(t0, c)[0] * math.exp(-(t - t0) * c.ohms / c.henries)


def cap_volts(t: float, c: Circuit) -> float:
    return 0.0 if t >= bus_empty_seconds(c) else ringing(t, c)[1]


def peak_amps(c: Circuit) -> float:
    return current_amps(peak_seconds(c), c)


def stored_joules(c: Circuit) -> float:
    return 0.5 * c.farads * c.volts**2


def i2t_simpson(t_end: float, c: Circuit, intervals: int = 2000) -> float:
    """Integral of i squared from 0 to ``t_end`` by Simpson's rule on the
    closed form. ``intervals`` is even."""
    if t_end <= 0.0:
        return 0.0
    h = t_end / intervals
    total = current_amps(0.0, c) ** 2 + current_amps(t_end, c) ** 2
    for k in range(1, intervals):
        total += (4 if k % 2 else 2) * current_amps(k * h, c) ** 2
    return total * h / 3.0


def i2t_balance(t: float, c: Circuit) -> float:
    """The same integral from the energy balance: what has left the
    capacitors and is not in the inductance was burnt in R."""
    v, i = cap_volts(t, c), current_amps(t, c)
    spent = 0.5 * c.farads * (c.volts**2 - v**2) - 0.5 * c.henries * i**2
    return max(0.0, spent / c.ohms)


def first_loop_i2t_ringing(c: Circuit) -> float:
    """I squared t of the first half-cycle of the bare ring (no diodes), by
    the energy balance. DCI-258 quoted this figure; the served one is
    ``total_cap_i2t``, which does not depend on whether the loop rings."""
    a, w0 = alpha(c), omega0(c)
    wd = math.sqrt(w0 * w0 - a * a)
    v_end = ringing(math.pi / wd, c)[1]
    return 0.5 * c.farads * (c.volts**2 - v_end**2) / c.ohms


def total_cap_i2t(c: Circuit) -> float:
    """I squared t once the capacitors are empty and the current has died:
    all of C V^2 / 2 went into R."""
    return stored_joules(c) / c.ohms


def trip_seconds(c: Circuit, trip_amps: float) -> float | None:
    """When the current first reaches ``trip_amps``; None if its peak never
    does. The current rises monotonically up to its peak, so bisection on
    [0, t_peak] is safe."""
    hi = peak_seconds(c)
    if current_amps(hi, c) < trip_amps:
        return None
    lo = 0.0
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if current_amps(mid, c) < trip_amps:
            lo = mid
        else:
            hi = mid
    return hi


class Opening(NamedTuple):
    """The loop at the instant a trip-and-delay breaker interrupts."""

    trip_s: float
    open_s: float
    open_amps: float
    #: The straight-line estimate I_trip + (V/L) tau, for comparison.
    linear_amps: float
    inductor_j: float
    cap_released_j: float
    resistor_j: float
    cap_volts: float
    i2t: float
    #: The highest current reached before the breaker opened.
    peak_amps: float


def open_at(c: Circuit, trip_amps: float, delay_s: float) -> Opening | None:
    t_trip = trip_seconds(c, trip_amps)
    if t_trip is None:
        return None
    t_open = t_trip + delay_s
    amps = current_amps(t_open, c)
    volts = cap_volts(t_open, c)
    i2t = i2t_simpson(t_open, c)
    return Opening(
        trip_s=t_trip,
        open_s=t_open,
        open_amps=amps,
        linear_amps=trip_amps + slope_amps_per_s(c) * delay_s,
        inductor_j=0.5 * c.henries * amps**2,
        cap_released_j=0.5 * c.farads * (c.volts**2 - volts**2),
        resistor_j=c.ohms * i2t,
        cap_volts=volts,
        i2t=i2t,
        peak_amps=current_amps(min(t_open, peak_seconds(c)), c),
    )


class SlowOpening(NamedTuple):
    """A breaker that opens long after the capacitors have emptied."""

    open_s: float
    peak_amps: float
    cap_i2t: float
    rectifier_i2t: float
    energy_j: float
    #: True when the discharge really is over by ``open_s``.
    discharge_over: bool


def slow_open(c: Circuit, open_s: float, rated_amps: float = RATED_AMPS) -> SlowOpening:
    limit = RECTIFIER_LIMIT_MULTIPLE * rated_amps
    return SlowOpening(
        open_s=open_s,
        peak_amps=current_amps(min(open_s, peak_seconds(c)), c),
        cap_i2t=i2t_balance(open_s, c),
        # An upper bound: the rectifier at its limit for the whole time.
        rectifier_i2t=limit * limit * open_s,
        energy_j=c.ohms * i2t_balance(open_s, c),
        discharge_over=i2t_balance(open_s, c) > 0.999 * total_cap_i2t(c),
    )
