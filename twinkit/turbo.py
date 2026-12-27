"""One processor, three limiters: Intel's turbo budget, a heatsink and a rail.

DCI-173. The same desktop processor ships in several boxes the twins model,
and each box typed one number for its watts. This module says how long turbo
lasts, what ends it and what the processor settles to. The derivations, the
parameter table and what is sourced are in ``twinkit/spec_turbo.md``;
``tools/turbo_tables.py`` recomputes the headline tables without importing
this module.

State: the budget's running average ``Pbar`` (an exponentially weighted moving
average of package power with time constant tau) and the heatsink temperature
``T_h``. At every instant the package draws the smallest of

* the demand,
* PL2 (``turbo``),
* PL1 once ``Pbar`` has reached PL1, else PL2 (``budget``),
* ``(Tj_max - T_h) / R_jc`` (``thermal``: the junction held at its limit; the
  die's own time constant is milliseconds against the heatsink's minutes),
* rail amps x volts x regulator efficiency (``rail``),
* what the power supply's total leaves the package, when a box passes it
  (``supply``; off by default),

and the sample names which one binds. Both states are advanced with their
exact exponential solution for a power held over the step.

Pure: ``math`` and pydantic only. No IO, no clock, no randomness.
"""

from __future__ import annotations

import math
from typing import Literal, Sequence

from pydantic import Field

from .models import CamelModel

__all__ = [
    "Binding",
    "TurboParams",
    "BoxThermal",
    "Rail",
    "TurboSample",
    "TurboParameter",
    "TurboProfile",
    "TurboResponse",
    "simulate_turbo",
    "run_profile",
    "turbo_seconds",
    "average_after_gap",
    "idle_heatsink_c",
    "heatsink_after",
    "thermal_seconds",
    "cooler_resistance",
    "cooler_watts",
    "sustained_watts",
    "clock_ratio",
    "leakage_sensitivity",
]

#: Which limiter set the watts. ``demand`` means none did: the work asked for
#: less than every limit.
Binding = Literal["demand", "turbo", "budget", "thermal", "rail", "supply"]

#: When two limits are equal the earlier name wins, so a box with PL1 = PL2
#: reads "turbo" and never "budget".
_PRIORITY: tuple[Binding, ...] = ("demand", "turbo", "rail", "supply", "budget", "thermal")


class TurboParams(CamelModel):
    """Intel's running-average power limit, as inputs."""

    pl1_w: float = Field(gt=0)
    pl2_w: float = Field(gt=0)
    tau_s: float = Field(default=56.0, gt=0)
    idle_w: float = Field(default=10.0, ge=0)


class BoxThermal(CamelModel):
    """A lumped heatsink under a fast junction-to-heatsink resistance."""

    r_jc_k_per_w: float = Field(default=0.15, gt=0)
    r_ha_k_per_w: float = Field(gt=0)
    c_h_j_per_k: float = Field(gt=0)
    inlet_c: float = 35.0
    tj_max_c: float = 105.0


class Rail(CamelModel):
    """The 12 V rail that feeds the processor's regulator."""

    amps: float = Field(gt=0)
    volts: float = Field(default=12.0, gt=0)
    efficiency: float = Field(default=0.90, gt=0, le=1)

    @property
    def cap_w(self) -> float:
        return self.amps * self.volts * self.efficiency


class TurboSample(CamelModel):
    seconds: float
    power_w: float
    average_w: float
    heatsink_c: float
    junction_c: float
    binding: Binding


Demand = float | None | Sequence[tuple[float, float | None]]


def _demand_at(demand: Demand, t: float) -> float:
    """Watts asked for at time ``t``. ``None`` means all-core: unbounded.
    A sequence is ``(until_seconds, watts)`` pieces; the last one persists."""
    if demand is None:
        return math.inf
    if isinstance(demand, (int, float)):
        return float(demand)
    for until, watts in demand:
        if t < until - 1e-9:
            return math.inf if watts is None else float(watts)
    last = demand[-1][1]
    return math.inf if last is None else float(last)


def idle_heatsink_c(params: TurboParams, box: BoxThermal) -> float:
    """Where the heatsink sits after a long idle."""
    return box.inlet_c + params.idle_w * box.r_ha_k_per_w


def heatsink_after(box: BoxThermal, power_w: float, start_c: float, seconds: float) -> float:
    steady = box.inlet_c + power_w * box.r_ha_k_per_w
    return steady - (steady - start_c) * math.exp(-seconds / (box.r_ha_k_per_w * box.c_h_j_per_k))


def turbo_seconds(params: TurboParams, burst_w: float, start_average_w: float | None = None) -> float:
    """How long a constant ``burst_w`` lasts before the average reaches PL1:
    ``tau * ln((Pb - P0) / (Pb - PL1))``. Infinite if the burst is at or below
    PL1, zero if the average already is at PL1."""
    start = params.idle_w if start_average_w is None else start_average_w
    if burst_w <= params.pl1_w:
        return math.inf
    if start >= params.pl1_w:
        return 0.0
    return params.tau_s * math.log((burst_w - start) / (burst_w - params.pl1_w))


def average_after_gap(params: TurboParams, gap_s: float, end_average_w: float | None = None) -> float:
    """The running average after ``gap_s`` of idle, starting from the value a
    finished burst leaves (PL1 unless given)."""
    end = params.pl1_w if end_average_w is None else end_average_w
    return params.idle_w + (end - params.idle_w) * math.exp(-gap_s / params.tau_s)


def thermal_seconds(box: BoxThermal, power_w: float, heatsink_start_c: float) -> float:
    """How long a constant ``power_w`` runs before the junction reaches its
    limit. Infinite if the steady state stays under it."""
    target = box.tj_max_c - power_w * box.r_jc_k_per_w
    if heatsink_start_c >= target:
        return 0.0
    steady = box.inlet_c + power_w * box.r_ha_k_per_w
    if steady <= target:
        return math.inf
    return box.r_ha_k_per_w * box.c_h_j_per_k * math.log((steady - heatsink_start_c) / (steady - target))


def cooler_resistance(rating_w: float, r_jc: float = 0.15, rated_inlet_c: float = 35.0,
                      tj_max_c: float = 105.0) -> float:
    """R_ha for a cooler sold as ``rating_w``, read as "keeps the junction at
    its limit with 35 degree air at that many watts". A modelling choice, and
    circular by construction: it fixes the steady state at the rating."""
    return (tj_max_c - rated_inlet_c - rating_w * r_jc) / rating_w


def cooler_watts(box: BoxThermal) -> float:
    """The most the heatsink can carry forever at this inlet temperature."""
    return max(0.0, (box.tj_max_c - box.inlet_c) / (box.r_jc_k_per_w + box.r_ha_k_per_w))


def sustained_watts(params: TurboParams, box: BoxThermal, rail: Rail | None = None,
                    supply_w: float | None = None) -> float:
    limits = [params.pl1_w, params.pl2_w, cooler_watts(box)]
    if supply_w is not None:
        limits.append(supply_w)
    if rail is not None:
        limits.append(rail.cap_w)
    return min(limits)


def clock_ratio(power_w: float, turbo_w: float) -> float:
    """f / f_turbo by the cube law, leakage off. An estimate only."""
    return max(0.0, power_w / turbo_w) ** (1.0 / 3.0)


def leakage_sensitivity(box: BoxThermal, leak_w_at_ref: float = 15.0, theta_k: float = 40.0,
                        ref_c: float = 60.0) -> dict[str, float]:
    """How much of the answer would be leakage if static power were modelled.

    ``P_leak = P_l0 * exp((T - ref) / theta)`` at the junction limit, and the
    loop gain ``(R_jc + R_ha) * dP_leak/dT``. At a gain of 1 or more only the
    junction clamp keeps the temperature bounded. Both constants are guesses,
    so this is shown as a sensitivity and never fed into the trace."""
    leak = leak_w_at_ref * math.exp((box.tj_max_c - ref_c) / theta_k)
    slope = leak / theta_k
    held = cooler_watts(box)
    return {
        "leakWatts": leak,
        "slopeWattsPerKelvin": slope,
        "loopGain": (box.r_jc_k_per_w + box.r_ha_k_per_w) * slope,
        "switchingWatts": max(0.0, held - leak),
    }


def simulate_turbo(
    params: TurboParams,
    box: BoxThermal,
    demand: Demand = None,
    dt: float = 0.1,
    *,
    duration_s: float = 600.0,
    rail: Rail | None = None,
    start_average_w: float | None = None,
    start_heatsink_c: float | None = None,
    supply_w: float | None = None,
) -> list[TurboSample]:
    """One sample every ``dt`` from 0 to ``duration_s``. Each sample is the
    state at that instant and the power drawn over the step that follows."""
    average = params.idle_w if start_average_w is None else start_average_w
    heatsink = idle_heatsink_c(params, box) if start_heatsink_c is None else start_heatsink_c
    decay_budget = math.exp(-dt / params.tau_s)
    decay_sink = math.exp(-dt / (box.r_ha_k_per_w * box.c_h_j_per_k))
    rail_cap = math.inf if rail is None else rail.cap_w
    out: list[TurboSample] = []
    for i in range(int(round(duration_s / dt)) + 1):
        t = i * dt
        limits: dict[str, float] = {
            "demand": _demand_at(demand, t),
            "turbo": params.pl2_w,
            "rail": rail_cap,
            "supply": math.inf if supply_w is None else supply_w,
            "budget": params.pl1_w if average >= params.pl1_w - 1e-9 else params.pl2_w,
            "thermal": max(0.0, (box.tj_max_c - heatsink) / box.r_jc_k_per_w),
        }
        power = min(limits.values())
        binding = next(name for name in _PRIORITY if limits[name] <= power + 1e-9)
        out.append(TurboSample(
            seconds=round(t, 4),
            power_w=power,
            average_w=average,
            heatsink_c=heatsink,
            junction_c=heatsink + power * box.r_jc_k_per_w,
            binding=binding,
        ))
        average = power + (average - power) * decay_budget
        steady = box.inlet_c + power * box.r_ha_k_per_w
        heatsink = steady + (heatsink - steady) * decay_sink
    return out


# --- what a twin serves ---------------------------------------------------

class TurboParameter(CamelModel):
    """One input, with where it came from. ``source`` says "estimate" when no
    document was read for it."""

    name: str
    value: float
    unit: str
    source: str


class TurboProfile(CamelModel):
    id: str
    label: str
    note: str
    pl1_w: float
    pl2_w: float
    rail_cap_w: float | None = None
    sustained_w: float
    # Time of the first change of binding limiter, and what each stretch was.
    changes: list[TurboSample]
    samples: list[TurboSample]
    parameters: list[TurboParameter]


class TurboResponse(CamelModel):
    mode: str
    modes: list[str]
    title: str
    intro: str
    profiles: list[TurboProfile]
    # Sentences the panel prints under the chart.
    notes: list[str]


def _rounded(s: TurboSample) -> TurboSample:
    return TurboSample(
        seconds=round(s.seconds, 1), power_w=round(s.power_w, 1), average_w=round(s.average_w, 1),
        heatsink_c=round(s.heatsink_c, 1), junction_c=round(s.junction_c, 1), binding=s.binding,
    )


def run_profile(
    *,
    id: str,
    label: str,
    note: str,
    params: TurboParams,
    box: BoxThermal,
    parameters: list[TurboParameter],
    rail: Rail | None = None,
    duration_s: int = 300,
    every_s: int = 2,
    dt: float = 0.05,
    demand: Demand = None,
    supply_w: float | None = None,
) -> TurboProfile:
    """Simulate one run from idle (all-core unless ``demand`` says otherwise)
    and thin it for a chart. ``changes``
    keeps the exact instants at which the binding limiter moved."""
    samples = simulate_turbo(params, box, demand, dt, duration_s=duration_s, rail=rail, supply_w=supply_w)
    changes = [samples[0]] + [b for a, b in zip(samples, samples[1:]) if a.binding != b.binding]
    stride = int(round(every_s / dt))
    keep = {i for i in range(0, len(samples), stride)}
    marks = {c.seconds for c in changes}
    thinned = [s for i, s in enumerate(samples) if i in keep or s.seconds in marks]
    return TurboProfile(
        id=id, label=label, note=note, pl1_w=params.pl1_w, pl2_w=params.pl2_w,
        rail_cap_w=None if rail is None else round(rail.cap_w, 1),
        sustained_w=round(sustained_watts(params, box, rail, supply_w), 1),
        changes=[_rounded(c) for c in changes],
        samples=[_rounded(s) for s in thinned],
        parameters=parameters,
    )
