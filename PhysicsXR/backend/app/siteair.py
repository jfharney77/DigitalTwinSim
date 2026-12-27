"""Site air: what the humidity and the gases at a site do to a board's life
(DCI-288).

The engine knows nothing about humidity. This module reads a finished trace
and adds to it: per tick, the inlet air's humidity at mid-box temperature,
its dew point and whether a part is still colder than that dew point; and
one ``SiteAir`` read-out on the ``Summary``: the ISA-71.04 class of the two coupons, each metal's corrosion
rate at the board against the coupon's, and the life that follows. It is
called from ``main.py`` after the engine, like ``lesson.annotate``; a
scenario with no humidity passes through untouched, so every earlier answer
is byte-identical.

The physics is ``twinkit.corrosion``. What is PhysicsXR's:

* **the board's temperature**: the inlet plus half the box's air rise while
  powered (the air half-way along the board; the board itself is warmer, so
  this overstates its humidity), the inlet when switched off;
* **the duty cycle**: ``powered_fraction`` of the time the board runs at the
  trace's mean powered rate, the rest of the time it sits at the coupon's
  conditions;
* **the filter**: a gas-phase filter of efficiency eta scales the rate by
  (1 - eta), taking the rate as proportional to concentration.

Every lifetime in years hangs on one calibration point that is a modelling
choice (0.1 % of boards lost in five years at each metal's G1 limit). The
ratios, between switched on and off or between two sites, do not.

Pure: no I/O, no clock, no randomness.
"""

from __future__ import annotations

import math

from twinkit import corrosion as co

from .models import MetalLife, Scenario, SimState, SiteAir, Summary

METALS = ("copper", "silver")
LOSS_YEARS = 5.0
ONE_PCT = 0.01

NOTE = (
    "Illustrative. The coupon rates are the site's measurement and the model "
    "only moves them: the humidity law, the wet-dust step at 60 % relative "
    "humidity, the activation energy and the point that turns a rate into "
    "years (0.1 % of boards lost in five years at each metal's G1 limit) are "
    "this twin's estimates. Quote the ratios, not the years."
)


def humidity_steps(scenario: Scenario) -> list[tuple[int, float]]:
    """(from tick, inlet relative humidity) through the run."""
    steps = [(0, float(scenario.environment.rh_pct))]
    for e in sorted(scenario.events, key=lambda e: e.at_s):
        if e.action == "set-humidity" and e.value is not None:
            steps.append((e.at_s, max(1.0, min(100.0, e.value))))
    return steps


def _rh_at(steps: list[tuple[int, float]], t: int) -> float:
    rh = steps[0][1]
    for at, value in steps:
        if at <= t:
            rh = value
    return rh


def with_humidity(scenario: Scenario, trace: list[SimState]) -> list[SimState]:
    """The trace with each tick's humidity read-outs filled in."""
    steps = humidity_steps(scenario)
    cards = scenario.config.platform == "xr7620" and scenario.config.accels_double_wide > 0
    out = []
    for s in trace:
        rh = _rh_at(steps, s.t)
        inlet = s.inlet_effective_c
        dew = co.dew_point_c(inlet, rh)
        board_c = inlet + s.delta_t_c / 2.0 if s.powered_on else inlet
        # The engine's thermal masses: processor, card zone, drive group.
        coldest = min(s.cpu_temp_c, s.accel_temp_c, s.drive_temp_c)
        if cards:
            coldest = min(coldest, s.gpu_temp_c)
        out.append(s.model_copy(update={
            "board_rh_pct": round(min(100.0, co.board_rh_pct(inlet, rh, board_c)), 1),
            "dew_point_c": None if dew is None else round(dew, 2),
            "condensing": dew is not None and coldest < dew,
        }))
    return out


def powered_samples(scenario: Scenario, trace: list[SimState]
                    ) -> list[tuple[float, float, float]]:
    """(inlet °C, inlet RH %, board °C) for each powered tick."""
    steps = humidity_steps(scenario)
    return [
        (s.inlet_effective_c, _rh_at(steps, s.t), s.inlet_effective_c + s.delta_t_c / 2.0)
        for s in trace if s.powered_on
    ]


def on_ratio(samples: list[tuple[float, float, float]], law: co.Law) -> float:
    """Mean board-over-coupon rate while powered; 1 if it never ran."""
    if not samples:
        return 1.0
    # A settled run repeats one sample; work each distinct one out once.
    counts: dict[tuple[float, float, float], int] = {}
    for sample in samples:
        counts[sample] = counts.get(sample, 0) + 1
    return sum(n * co.rate_ratio(t, rh, board, law)
               for (t, rh, board), n in counts.items()) / len(samples)


def _years(value: float) -> float | None:
    return None if math.isinf(value) else round(value, 2)


def metal_life(metal: str, coupon_rate: float, samples, powered_fraction: float,
               chem_filter_eff: float, law: co.Law | None = None) -> tuple[MetalLife, float]:
    """One metal's read-out and its unrounded median life in years."""
    law = co.LAWS[metal] if law is None else law
    cal = co.CALIBRATIONS[metal]
    limits = co.COPPER_CLASS_LIMITS if metal == "copper" else co.SILVER_CLASS_LIMITS
    on = on_ratio(samples, law)
    duty = co.duty_ratio(on, powered_fraction)
    rate = coupon_rate * (1.0 - chem_filter_eff) * duty
    median = co.median_years(rate, cal)
    return MetalLife(
        metal=metal,
        coupon_rate_a_month=coupon_rate,
        severity=co.metal_class(coupon_rate, limits),
        on_ratio=round(on, 4),
        board_rate_a_month=round(rate, 1),
        off_over_on=None if on <= 0 else round(1.0 / on, 1),
        median_years=_years(median),
        loss_five_years_pct=round(100.0 * co.loss_fraction(LOSS_YEARS, median, cal.sigma), 2),
        years_to_one_pct=_years(co.years_to_loss(ONE_PCT, median, cal.sigma)),
    ), median


def site_air(scenario: Scenario, trace: list[SimState]) -> SiteAir | None:
    """The read-out for a run whose trace carries humidity, or None when the
    scenario has no humidity."""
    env = scenario.environment
    if env.rh_pct is None:
        return None
    if trace and trace[0].board_rh_pct is None:
        trace = with_humidity(scenario, trace)
    samples = powered_samples(scenario, trace)
    rates = {"copper": env.copper_rate_a_month, "silver": env.silver_rate_a_month}
    lives, medians = [], {}
    for metal in METALS:
        life, median = metal_life(metal, rates[metal], samples,
                                  env.powered_fraction, env.chem_filter_eff)
        lives.append(life)
        medians[metal] = median
    binding = min(METALS, key=lambda m: medians[m])
    survive = 1.0
    for life in lives:
        survive *= 1.0 - life.loss_five_years_pct / 100.0
    cal = co.CALIBRATIONS[binding]

    def life_with(law: co.Law) -> float:
        duty = co.duty_ratio(on_ratio(samples, law), env.powered_fraction)
        return 1.0 / duty if duty > 0 else 0.0

    sens = {k: round(v, 2) for k, v in
            co.sensitivities(life_with, co.LAWS[binding]).items()}

    def loss_with(sigma: float) -> float:
        c = cal._replace(sigma=sigma)
        rate = rates[binding] * (1.0 - env.chem_filter_eff) * co.duty_ratio(
            on_ratio(samples, co.LAWS[binding]), env.powered_fraction)
        return co.loss_fraction(LOSS_YEARS, co.median_years(rate, c), sigma)

    up, down = loss_with(cal.sigma * 1.02), loss_with(cal.sigma * 0.98)
    sigma_sens = 0.0
    if up > 0 and down > 0:
        sigma_sens = (math.log(up) - math.log(down)) / (math.log(1.02) - math.log(0.98))

    powered = [s for s in trace if s.powered_on and s.board_rh_pct is not None]
    board_rh = (sum(s.board_rh_pct for s in powered) / len(powered)
                if powered else env.rh_pct)
    dew = co.dew_point_c(env.inlet_c, env.rh_pct)
    step = co.SPEC_LAW.h_d
    return SiteAir(
        isa_class=co.isa_class(env.copper_rate_a_month, env.silver_rate_a_month),
        inlet_rh_pct=env.rh_pct,
        board_rh_pct=round(board_rh, 1),
        dew_point_c=None if dew is None else round(dew, 1),
        condensing_seconds=sum(1 for s in trace if s.condensing),
        wet_dust_off=env.rh_pct >= step,
        wet_dust_on=board_rh >= step,
        powered_fraction=env.powered_fraction,
        chem_filter_eff=env.chem_filter_eff,
        metals=lives,
        binding_metal=binding,
        loss_five_years_pct=round(100.0 * (1.0 - survive), 2),
        life_sensitivity=sens,
        loss_sigma_sensitivity=round(sigma_sens, 2),
        note=NOTE,
    )


def annotate(scenario: Scenario, trace: list[SimState], summary: Summary
             ) -> tuple[list[SimState], Summary]:
    """The trace and summary with the site-air read-outs, when the scenario
    asks; both untouched when it does not."""
    if scenario.environment.rh_pct is None:
        return trace, summary
    trace = with_humidity(scenario, trace)
    return trace, summary.model_copy(update={"site_air": site_air(scenario, trace)})
