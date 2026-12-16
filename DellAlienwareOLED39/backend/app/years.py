"""The ``years-of-hud`` scenario (DCI-143): the session's HUD picture held
four hours a day for years, with the aging model of ``aging.py`` run zone by
zone. Pure, like the engine.

The picture is the engine's own ``_hud_scene()`` run through ``drive()``, so
the HUD zone sits at 250 nits and the other eleven at 60. One step per year,
plus one at the moment the HUD zone's compensation runs out of headroom and
one at the moment its deficit becomes visible; those two moments come from
the closed forms, and the integrator's state at them is what the tests hold
to the closed forms.

The ``power-strip`` scenario (TI-008) holds the same picture with the power
cut after each session, so the cycle never runs: one step per month, the two
moments the outline shows, and a last step with mains restored.
"""

from __future__ import annotations

import math

from . import aging
from .engine import (
    AGING_HOURS_PER_DAY,
    HUD_ZONE,
    PHASE_PANEL_C,
    WEAR_BUDGET_NIT_HOURS,
    ZONES,
    _hud_scene,
    drive,
)
from .leveling import L
from .models import (
    AgingCurvePoint,
    AgingLifeRow,
    AgingParamRow,
    AgingPowerStrip,
    AgingPowerStripStep,
    AgingResponse,
    AgingSweepRow,
    AgingZoneStep,
)

PANEL_C = PHASE_PANEL_C["hud"]
DAYS_PER_YEAR = 365
HOURS_PER_YEAR = AGING_HOURS_PER_DAY * DAYS_PER_YEAR
LIFE_TABLE_NITS = [60.0, 250.0, 300.0, 550.0, 1300.0]


def _zone_nits() -> dict[str, float]:
    return dict(drive(_hud_scene())["zone_nits"])


def _years(hours: float) -> float:
    return hours / HOURS_PER_YEAR


def hud_dates(p: aging.AgingParams = aging.DEFAULT) -> dict[str, float]:
    nits = _zone_nits()
    hud = nits[HUD_ZONE]
    scene = min(nits.values())
    return dict(
        hud=hud,
        scene=scene,
        limit_h=aging.life_hours(hud, PANEL_C, p),
        visible_h=aging.hours_to_visible(hud, PANEL_C, p),
        visible_shift_h=aging.hours_to_visible(hud, PANEL_C, p, shift=True),
        scene_limit_h=aging.life_hours(scene, PANEL_C, p),
    )


def years_of_hud(p: aging.AgingParams = aging.DEFAULT) -> list[AgingZoneStep]:
    nits = _zone_nits()
    dates = hud_dates(p)
    tau = aging.tau_ref(p)
    events = [(0.0, "start")]
    last_year = int(dates["visible_h"] // HOURS_PER_YEAR) + 1
    events += [(y * HOURS_PER_YEAR, "year") for y in range(1, last_year + 1)]
    events += [(dates["limit_h"], "limit"), (dates["visible_h"], "visible")]
    events.sort(key=lambda e: e[0])
    ages = {z: aging.zone_age(0.0, p) for z in ZONES}
    t = 0.0
    out: list[AgingZoneStep] = []
    first_limit: str | None = None
    for i, (at, kind) in enumerate(events):
        dt = at - t
        for z in ZONES:
            ages[z] = aging.step(ages[z], nits[z], dt, PANEL_C, p, tau=tau)
        t = at
        if first_limit is None:
            spent = [z for z in ZONES if ages[z].headroom_left <= 1e-6]
            if spent:
                first_limit = max(spent, key=lambda z: ages[z].damage)
        yrs = _years(at)
        label = {
            "start": "A new panel: every zone has all its headroom",
            "year": f"Year {round(yrs)}, four hours a day",
            "limit": f"Year {yrs:.1f}: the HUD zone's compensation runs out",
            "visible": f"Year {yrs:.1f}: the HUD's outline becomes visible",
        }[kind]
        out.append(
            AgingZoneStep(
                step=i,
                years=round(yrs, 3),
                label=label,
                event=kind,
                zone_nits={z: round(nits[z], 2) for z in ZONES},
                zone_damage={z: round(ages[z].damage, 9) for z in ZONES},
                zone_headroom_left={z: round(ages[z].headroom_left, 4) for z in ZONES},
                zone_deficit={z: round(ages[z].deficit, 5) for z in ZONES},
                zone_drive={z: round(ages[z].drive, 5) for z in ZONES},
                zone_ledger_fraction={
                    z: round(nits[z] * at / WEAR_BUDGET_NIT_HOURS, 4) for z in ZONES
                },
                visible_burn_in=any(ages[z].deficit >= p.visible_deficit - 1e-6 for z in ZONES),
                first_limit_zone=first_limit,
                cycle_cost=3 if kind in ("limit", "visible") else 1,
            )
        )
    return out


def life_table() -> list[AgingLifeRow]:
    ps = {n: aging.with_params(n=n) for n in (1.5, 1.7, 1.9)}
    return [
        AgingLifeRow(
            nits=L_,
            linear_hours=round(aging.linear_life_hours(L_, WEAR_BUDGET_NIT_HOURS)),
            hours_n15=round(aging.life_hours(L_, None, ps[1.5])),
            hours_n17=round(aging.life_hours(L_, None, ps[1.7])),
            hours_n19=round(aging.life_hours(L_, None, ps[1.9])),
        )
        for L_ in LIFE_TABLE_NITS
    ]


def sweep() -> list[AgingSweepRow]:
    """Each estimate across its range, the others at default. Because the
    calibration pins the life at 300 nits and the reference temperature, the
    limit date moves only with n; beta and the headroom move only the
    visible date, and the activation energy only a warmer zone's life."""
    rows: list[AgingSweepRow] = []
    for name in ("n", "beta", "headroom", "ea_ev"):
        prm = aging.PARAMS[name]
        for v in (prm.low, prm.value, prm.high):
            p = aging.with_params(**{name: v})
            d = hud_dates(p)
            rows.append(
                AgingSweepRow(
                    param=name,
                    value=v,
                    hud_scene_ratio=round(d["scene_limit_h"] / d["limit_h"], 2),
                    hud_years_to_limit=round(_years(d["limit_h"]), 2),
                    hud_years_to_visible=round(_years(d["visible_h"]), 2),
                    warm_life_factor=round(1 / aging.arrhenius(p.t_ref_c + 5, p), 3),
                )
            )
    return rows


MONTHS_PER_YEAR = 12
HOURS_PER_MONTH = HOURS_PER_YEAR / MONTHS_PER_YEAR
CURVE_YEARS = 13


def uncompensated_dates(p: aging.AgingParams = aging.DEFAULT) -> dict[str, float]:
    hud = _zone_nits()[HUD_ZONE]
    return dict(
        visible_h=aging.uncompensated_hours_to_visible(hud, PANEL_C, p),
        visible_shift_h=aging.uncompensated_hours_to_visible(hud, PANEL_C, p, shift=True),
    )


def sooner_ratios(p: aging.AgingParams = aging.DEFAULT) -> tuple[float, float]:
    """How many times sooner the outline shows without the cycle: (no pixel
    shift, with the shift threshold)."""
    on, off = hud_dates(p), uncompensated_dates(p)
    return (
        on["visible_h"] / off["visible_h"],
        on["visible_shift_h"] / off["visible_shift_h"],
    )


def sooner_ratio_min() -> float:
    """The smallest ratio with each estimate taken across its range, one at a
    time, the others at default."""
    ratios: list[float] = []
    for name in ("n", "beta", "headroom", "ea_ev", "visible_deficit", "shift_threshold_factor"):
        prm = aging.PARAMS[name]
        for v in (prm.low, prm.high):
            ratios.extend(sooner_ratios(aging.with_params(**{name: v})))
    return min(ratios)


def power_strip(p: aging.AgingParams = aging.DEFAULT) -> list[AgingPowerStripStep]:
    nits = _zone_nits()
    dates = uncompensated_dates(p)
    tau = aging.tau_ref(p)
    last_month = max(MONTHS_PER_YEAR, math.ceil(dates["visible_shift_h"] / HOURS_PER_MONTH) + 1)
    events = [(0.0, "start")]
    events += [(m * HOURS_PER_MONTH, "month") for m in range(1, last_month + 1)]
    events += [(dates["visible_h"], "visible"), (dates["visible_shift_h"], "visible-shift")]
    events.sort(key=lambda e: e[0])
    # Mains restored: the cycle runs in the dark, so no time passes under light.
    events.append((last_month * HOURS_PER_MONTH, "restored"))
    ages = {z: aging.zone_age(0.0, p, compensated=False) for z in ZONES}
    t = 0.0
    first_limit: str | None = None
    out: list[AgingPowerStripStep] = []
    for i, (at, kind) in enumerate(events):
        compensated = kind == "restored"
        for z in ZONES:
            ages[z] = aging.step(
                ages[z], nits[z], at - t, PANEL_C, p, tau=tau, compensated=compensated
            )
        t = at
        if first_limit is None:
            spent = [z for z in ZONES if ages[z].headroom_left <= 1e-6]
            if spent:
                first_limit = max(spent, key=lambda z: ages[z].damage)
        months = at / HOURS_PER_MONTH
        label = {
            "start": "A new panel, and the strip goes off after every session",
            "month": f"Month {round(months)}, the strip off after each four-hour session",
            "visible": f"Month {months:.1f}: the HUD's outline becomes visible",
            "visible-shift": f"Month {months:.1f}: the outline shows even with pixel shift",
            "restored": "Mains restored: the cycle runs, the outline goes, the wear stays",
        }[kind]
        out.append(
            AgingPowerStripStep(
                step=i,
                years=round(_years(at), 3),
                months=round(months, 2),
                compensated=compensated,
                label=label,
                event=kind,
                zone_nits={z: round(nits[z], 2) for z in ZONES},
                zone_damage={z: round(ages[z].damage, 9) for z in ZONES},
                zone_headroom_left={z: round(ages[z].headroom_left, 4) for z in ZONES},
                zone_deficit={z: round(ages[z].deficit, 5) for z in ZONES},
                zone_drive={z: round(ages[z].drive, 5) for z in ZONES},
                zone_ledger_fraction={
                    z: round(nits[z] * at / WEAR_BUDGET_NIT_HOURS, 4) for z in ZONES
                },
                visible_burn_in=any(ages[z].deficit >= p.visible_deficit - 1e-6 for z in ZONES),
                first_limit_zone=first_limit,
                cycle_cost=3 if kind in ("visible", "visible-shift", "restored") else 1,
            )
        )
    return out


def power_curve(p: aging.AgingParams = aging.DEFAULT) -> list[AgingCurvePoint]:
    """The HUD zone's deficit on one time axis, with the cycle and without."""
    hud = _zone_nits()[HUD_ZONE]
    tau = aging.tau_ref(p)
    on, off = hud_dates(p), uncompensated_dates(p)
    # Monthly through the first year, where the uncompensated curve is steep,
    # then quarterly; plus every date the two cases turn on.
    hours = {m * HOURS_PER_MONTH for m in range(0, MONTHS_PER_YEAR)}
    hours |= {q * HOURS_PER_YEAR / 4 for q in range(4, CURVE_YEARS * 4 + 1)}
    hours |= {on["limit_h"], on["visible_h"], on["visible_shift_h"]}
    hours |= {off["visible_h"], off["visible_shift_h"]}
    zone = aging.zone_age(0.0, p)
    bare = aging.zone_age(0.0, p, compensated=False)
    t = 0.0
    out: list[AgingCurvePoint] = []
    for at in sorted(hours):
        zone = aging.step(zone, hud, at - t, PANEL_C, p, tau=tau)
        bare = aging.step(bare, hud, at - t, PANEL_C, p, tau=tau, compensated=False)
        t = at
        out.append(
            AgingCurvePoint(
                years=round(_years(at), 3),
                deficit_compensated=round(zone.deficit, 5),
                deficit_uncompensated=round(bare.deficit, 5),
            )
        )
    return out


def power_strip_response() -> AgingPowerStrip:
    p = aging.DEFAULT
    off = uncompensated_dates(p)
    plain, shifted = sooner_ratios(p)
    return AgingPowerStrip(
        id="power-strip",
        title="If the compensation cycle never runs",
        months_to_visible=round(off["visible_h"] / HOURS_PER_MONTH, 1),
        months_to_visible_with_shift=round(off["visible_shift_h"] / HOURS_PER_MONTH, 1),
        sooner_ratio=round(plain, 1),
        sooner_ratio_with_shift=round(shifted, 1),
        sooner_ratio_min=round(sooner_ratio_min(), 1),
        visible_deficit=p.visible_deficit,
        steps=power_strip(p),
        curve=power_curve(p),
        summary=L(
            novice=(
                "The monitor can only do its tidy-up while the screen is dark "
                "and the power is still on. Switch off the power strip the "
                "moment you finish playing, every time, and in this model the "
                "tidy-up never happens. Then nothing hides the tired pixels, "
                "and a faint outline of the health bar shows over ten times "
                "sooner: after about five months instead of about eleven and a "
                "half years. Give the monitor power and time again and the "
                "outline goes, but the pixels stay as worn as they were. The "
                "months are estimates, not a promise about this monitor, and a "
                "real monitor may catch up later, so read this as the worst "
                "case."
            ),
            standard=(
                "Compensation needs the panel dark and still powered. Cut the "
                "power after every session and, on this model, it never runs: "
                "the drive stays at 1, the HUD zone's loss shows from the "
                "first hour, and the outline becomes visible over ten times "
                "sooner. At four hours a day that is about 5 months instead of "
                "11.5 years, or about 10 months instead of 12.7 years if pixel "
                "shift raises the visibility threshold. Restoring mains lets "
                "the cycle run: the outline goes and the damage does not move. "
                "This is an upper bound, since a real monitor may catch up at "
                "a later standby. Every aging constant is an estimate, so the "
                "months are too; across the swept ranges the gap narrows to "
                "about 8.5 times at worst. The 2% threshold is applied to the "
                "zone's own loss, not to its contrast with the surround."
            ),
            expert=(
                "Compensation off: drive 1, deficit 1 − η, D_v = "
                "(−ln(1 − c))^(1/β), t = D_v/k. HUD at 4 h/day: 0.43 y "
                "against 11.5 y (26.8×); shift threshold 0.85 y against 12.7 y "
                "(14.9×). Upper bound; all constants estimates."
            ),
        ),
        dell_behaviour=L(
            novice=(
                "Dell's user guide says the monitor cleans up its pixels after "
                "4 hours of use, when it goes to sleep or when you switch it "
                "off with its own button, and that this takes 7 to 9 minutes. "
                "So press that button and leave the power strip on for ten "
                "minutes. The guide does not say what happens if the power is "
                "cut first."
            ),
            standard=(
                "Dell's AW3926QW user's guide: pixel refresh starts "
                "automatically once accumulated use exceeds 4 hours, when the "
                "monitor enters standby or is turned off with the power "
                "button, and takes about 7 to 9 minutes. It does not say what "
                "happens if power is cut before or during it, or whether it "
                "runs at the next power-on. Treating that refresh as the "
                "model's compensation is this twin's reading."
            ),
            expert=(
                "User's guide: auto pixel refresh after >4 h accumulated, on "
                "standby or power-button off, 7 to 9 min. Power-cut and "
                "catch-up behaviour undocumented; refresh = compensation is "
                "the twin's reading."
            ),
        ),
    )


LEFT_OUT = [
    "Logo and static-region detection that dims a HUD on its own.",
    "Longer or more frequent refresh cycles than the session's one.",
    "Per-primary aging: blue usually ages fastest, so a white HUD would show as a colour shift.",
    "Any thermal field: one panel temperature per phase, all estimates.",
]


def aging_response() -> AgingResponse:
    p = aging.DEFAULT
    d = hud_dates(p)
    return AgingResponse(
        id="years-of-hud",
        title="Years of a static HUD",
        hours_per_day=AGING_HOURS_PER_DAY,
        hud_zone=HUD_ZONE,
        hud_nits=round(d["hud"], 1),
        scene_nits=round(d["scene"], 1),
        panel_c=PANEL_C,
        hud_scene_ratio=round(d["scene_limit_h"] / d["limit_h"], 2),
        linear_hud_scene_ratio=round(d["hud"] / d["scene"], 2),
        hud_years_to_limit=round(_years(d["limit_h"]), 2),
        hud_years_to_visible=round(_years(d["visible_h"]), 2),
        hud_years_to_visible_with_shift=round(_years(d["visible_shift_h"]), 2),
        scene_years_to_limit=round(_years(d["scene_limit_h"]), 1),
        linear_hud_years=round(_years(WEAR_BUDGET_NIT_HOURS / d["hud"]), 2),
        post_limit_hours=round(d["visible_h"] - d["limit_h"]),
        compensation_cost=round(aging.compensation_cost(p), 3),
        warm_life_factor=round(1 / aging.arrhenius(p.t_ref_c + 5, p), 2),
        tandem_factor=round(aging.tandem_factor(2, p), 2),
        steps=years_of_hud(p),
        life_table=life_table(),
        sweep=sweep(),
        params=[
            AgingParamRow(name=k, value=v.value, low=v.low, high=v.high, unit=v.unit, source=v.source)
            for k, v in aging.PARAMS.items()
        ],
        left_out=LEFT_OUT,
        power_strip=power_strip_response(),
        summary=L(
            novice=(
                "Every pixel on this screen is a tiny lamp, and a lamp that "
                "has made a lot of light gets a little dimmer. The monitor "
                "hides that: it checks its pixels and quietly pushes the "
                "tired ones a bit harder so they still match. But pushing "
                "harder tires them faster, and there is only so much extra "
                "push available. A game's health bar that never moves and "
                "glows at 250 nits, four times brighter than the scenery "
                "around it, uses up that extra push about eleven times "
                "faster than the scenery does, not four: brightness wears "
                "pixels more than in proportion. On our estimates, four "
                "hours of play a day uses up the health bar's spare push in "
                "about nine years, and a faint outline of it could be seen "
                "about two years after that. The scenery would take about a "
                "hundred years. These numbers are a model built from "
                "estimates, not a promise about this monitor: no maker "
                "publishes them. The ratios are the lesson, not the dates."
            ),
            standard=(
                "An emitter ages with the light it has made, but not in "
                "proportion. On this model (every constant an estimate) "
                "aging speeds up with brightness to the 1.7 power, so the "
                "250-nit HUD uses up its compensation headroom about 11.3 "
                "times faster than the 60-nit scene around it, where the "
                "nit-hour ledger says 4.2. Compensation keeps the HUD zone "
                "matching its neighbours by driving it harder, which is "
                "extra stress: it reaches its limit after 0.86 of the time "
                "it would take to lose the same efficiency undriven. At four "
                "hours a day that limit comes in about 9.3 years; the "
                "outline becomes visible (a 2% deficit) about 3,100 hours "
                "later, near 11.5 years; the scene would take about 106 "
                "years. A zone 5 °C warmer has 0.79 of the life, and a "
                "two-stack tandem emitter about 3.2 times as much. The dates "
                "scale with the twin's own 10,000-hour calibration at 300 "
                "nits; the ratios do not, and they are the point. Because that "
                "calibration is pinned, only the exponent moves the limit "
                "date (9.0 to 9.7 years for n from 1.5 to 1.9); the shape "
                "and the headroom move only the visible date. This is a "
                "mechanism with ranges, not a burn-in date for the product."
            ),
            expert=(
                "η = exp(−D^β), dD/dt ∝ A(T)(L·drive)^n, drive = min(1/η, "
                "1+h). β 0.6, n 1.7, h 0.15, Ea 0.4 eV, c 2% (estimates); "
                "T(300 nits, 40 °C) = 10,000 h. HUD/scene 11.3× (linear "
                "4.2×); limit 9.3 y, visible 11.5 y at 4 h/day; cost 0.864."
            ),
        ),
    )
