"""What the supplies lose below 20% load (DCI-369). Pure.

Dell's efficiency table for the T160's two supplies has no figure below 20%
load, and the year's trace holds the 20% target there. This module puts the
other answer beside it: a fixed + proportional + I²R loss curve
(``twinkit/psuloss.py``) fitted to the three targets Dell does publish, used
below 20% only. The curve is this twin's fit. It is not a Dell figure and not
a measurement, and the gaps between it and each published target are served
with it.

Nothing here changes ``/api/office``: the trace and its tables keep the held
figure, and ``engine.efficiency(..., loss_model="fitted")`` is the switch
this module turns.
"""

from __future__ import annotations

from twinkit.psuloss import peak_efficiency_watts, residuals

from .engine import (
    FIRST_PUBLISHED_LOAD,
    HOURS_PER_YEAR,
    IDLE_HOURS_PER_YEAR,
    LOAD_IDLE,
    LOAD_STANDBY,
    LOAD_WORK,
    LOSS_FITS,
    PSU_SPECS,
    TARGET_LOADS,
    TECH_GUIDE,
    WORK_HOURS_PER_YEAR,
    efficiency,
    load_percent,
    year_kwh,
)
from .leveling import L
from .models import Constant, LossCurveResponse, LossCurveRow, LossLoad, LossResidual

EIGHTY_PLUS = "https://www.clearesult.com/80plus/80plus-psu-ratings-explained"

#: The loads the table shows, in the engine's own watts.
LOADS = (
    ("standby", "Standby", sum(LOAD_STANDBY)),
    ("idle", "Idle", sum(LOAD_IDLE)),
    ("work", "Office hours", sum(LOAD_WORK)),
)


def wall_watts_exact(psu: str, dc_watts: int, loss_model: str) -> float:
    """Wall watts with no rounding to a whole watt."""
    eff, _ = efficiency(psu, dc_watts, loss_model)
    return dc_watts * 100.0 / eff


def year_kwh_exact(psu: str, loss_model: str) -> float:
    """The engine's duty-weighted year from unrounded watts."""
    work = wall_watts_exact(psu, sum(LOAD_WORK), loss_model)
    idle = wall_watts_exact(psu, sum(LOAD_IDLE), loss_model)
    return (WORK_HOURS_PER_YEAR * work + IDLE_HOURS_PER_YEAR * idle) / 1000.0


def loss_rows() -> list[LossCurveRow]:
    rows = []
    for psu, spec in PSU_SPECS.items():
        fit = LOSS_FITS[psu]
        points = list(zip(TARGET_LOADS, spec.targets))
        loads = []
        for load_id, name, dc in LOADS:
            hold_eff, published = efficiency(psu, dc, "hold")
            fit_eff, _ = efficiency(psu, dc, "fitted")
            loads.append(LossLoad(
                id=load_id, name=name, dc_watts=dc,
                load_percent=round(load_percent(psu, dc), 1),
                published=published,
                hold_efficiency_percent=round(hold_eff, 1),
                hold_wall_watts=round(wall_watts_exact(psu, dc, "hold"), 1),
                fitted_efficiency_percent=round(fit_eff, 1),
                fitted_wall_watts=round(wall_watts_exact(psu, dc, "fitted"), 1),
            ))
        rows.append(LossCurveRow(
            id=psu,
            name=spec.name,
            efficiency_class=spec.efficiency_class,
            rated_watts=spec.rated_watts,
            fixed_watts=round(fit.a, 2),
            proportional_percent=round(100.0 * fit.b, 2),
            square_per_kilowatt=round(1000.0 * fit.c, 3),
            exact=fit.exact,
            held_at_zero=list(fit.held_at_zero),
            peak_efficiency_watts=round(peak_efficiency_watts(fit) or 0.0, 0),
            residuals=[
                LossResidual(
                    load_percent=r.load_percent, dc_watts=r.dc_watts,
                    published_percent=r.published_percent,
                    fitted_percent=round(r.fitted_percent, 2),
                    gap_points=round(r.gap_points, 2) + 0.0,
                )
                for r in residuals(spec.rated_watts, points, fit)
            ],
            loads=loads,
            year_kwh_hold=year_kwh(psu, loss_model="hold"),
            year_kwh_fitted=year_kwh(psu, loss_model="fitted"),
            year_kwh_hold_unrounded=round(year_kwh_exact(psu, "hold"), 1),
            year_kwh_fitted_unrounded=round(year_kwh_exact(psu, "fitted"), 1),
        ))
    return rows


_EST = "estimate"

LOSS_CONSTANTS: list[Constant] = [
    Constant(name="Dell's efficiency targets, 300 W and 500 W", value=82.0,
             unit="% at 20% load (85, 82; and 90, 92, 89)", estimated=False,
             source=TECH_GUIDE + " (Table 27, class at 115 V AC; the 10% column reads '-' for both. Re-read 2026-12-18)"),
    Constant(name="80 PLUS Bronze and Platinum, 115 V internal non-redundant", value=82.0,
             unit="% at 20% load (85, 82; and 90, 92, 89)", estimated=False,
             source=EIGHTY_PLUS + " (read 2026-12-18: the same six figures as Dell's table, and no requirement at 10% load below Titanium)"),
    Constant(name="Shape of the loss curve", value=3, unit="terms: fixed, proportional, I²R",
             estimated=True,
             source=_EST + ": the standard loss model of a switching supply, fitted to the three targets. Below 20% it is an extrapolation, not a measurement"),
    Constant(name="Fitted curve used below", value=FIRST_PUBLISHED_LOAD, unit="% load",
             estimated=True,
             source=_EST + ": from 20% up the engine keeps straight lines between Dell's targets"),
]

LOSS_INTRO_TITLE = L(
    novice="What the power supply wastes when the server is barely working",
    standard="Below 20% load: a loss curve fitted to Dell's three targets",
    expert="PSU loss fit below 20% load (the twin's, not Dell's)",
)

LOSS_INTRO = L(
    novice=(
        "A power supply wastes some electricity as heat, and it wastes a "
        "bigger share when the server asks for very little. Dell says how "
        "good each supply is at three levels of work and says nothing about "
        "the lowest levels, which is where this server spends most of its "
        "year. The table above simply assumes the supply stays as good as "
        "its lowest published figure. That is the kindest possible guess. "
        "Here is a more careful one. A supply always burns a few watts just "
        "to be switched on, plus more as it works harder. Fit that pattern "
        "to Dell's three figures and the big supply's saving shrinks from "
        "59 to 39 kilowatt-hours a year. The curve is this page's "
        "estimate. Nobody measured it."
    ),
    plain=(
        "Dell gives each supply's efficiency at 20%, 50% and 100% load and "
        "leaves 10% blank. The 500 W supply runs this server's idle load at "
        "12%, so the table above holds its 20% figure there, a best case. "
        "A supply's losses have a fixed part, a part that follows output "
        "and a part that follows the square of the current. Fitting those "
        "to Dell's three targets gives 86.3% at idle on the 500 W unit, not "
        "90%, and its saving over the 300 W unit falls from 59 to 39 kWh a "
        "year. The fit is this twin's estimate, not a Dell figure."
    ),
    standard=(
        "Dell's table gives efficiency targets at 20%, 50% and 100% load, "
        "and they are the 80 PLUS Bronze and Platinum minimums, with "
        "nothing at 10%. The 500 W supply carries this server's 60 W idle "
        "at 12% of its rating, so the year above holds the 20% figure "
        "there. A switching supply's loss has a known shape: L(P) = a + bP "
        "+ cP², fixed, proportional and I²R. Fitted to the three targets, "
        "the 300 W curve passes through all three; the 500 W curve needs "
        "b held at zero and passes within 0.18 point. Used below 20% load "
        "only, it puts the 500 W supply at 86.3% at idle, 70 W at the wall "
        "instead of 67, and the larger supply saves 39 kWh a year, not 59. "
        "The 300 W figures do not move, because its idle load sits on the "
        "first published point. Standby comes out near 15 W at the wall, "
        "which is likely too high: real supplies switch to burst modes at "
        "very light load. The curve is the twin's fit to minimums, not a "
        "measurement."
    ),
    technical=(
        "L(P) = a + bP + cP², a, b, c ≥ 0, fitted to Dell's three targets "
        "(the 80 PLUS 115 V minimums). 300 W Bronze: exact, a = 8.61 W, b = "
        "4.73%, c = 0.478 W per W·kW. 500 W Platinum: the exact solve gives "
        "b < 0, so non-negative least squares on the losses holds b at "
        "zero: a = 8.78 W, c = 0.212 W per W·kW, gaps +0.18, −0.09 and "
        "+0.01 point. The engine uses the curve below 20% load and the "
        "published lines from 20% up. 500 W at 60 W: 86.3%, 69.5 W. Year "
        "on whole watts: 737 and 698 kWh, a 39 kWh saving against 59 with "
        "the 20% figure held."
    ),
    expert=(
        "Fixed + proportional + I²R fit to the three targets, used below "
        "20% only. 500 W at 12% load: 86.3% (held: 90%). Saving of the "
        "500 W unit: 39 kWh/yr (held: 59). Standby ~15 W wall, likely "
        "pessimistic. A fit to certification minimums."
    ),
)

NOTES = [
    "The curve is fitted to targets, and the targets are certification "
    "minimums: a real unit may beat them at every load.",
    "At 20% load and above the engine keeps straight lines between Dell's "
    "targets, so only loads below 20% change. Idle on the 300 W supply is "
    "exactly 20%, and office hours on the 500 W supply is exactly 20%.",
    "Standby (6 W) is 2% and 1.2% of the ratings. The fixed loss dominates "
    "there, and supplies cut it with burst modes the curve does not have, so "
    "the standby figure is likely too high.",
    "The year's trace and the tables above it still hold the 20% figure. "
    "Nothing in them was changed.",
]


def loss_response() -> LossCurveResponse:
    rows = loss_rows()
    by = {r.id: r for r in rows}
    small, large = by["300W"], by["500W"]
    return LossCurveResponse(
        intro_title=LOSS_INTRO_TITLE,
        intro=LOSS_INTRO,
        supplies=rows,
        saving_kwh_hold=small.year_kwh_hold - large.year_kwh_hold,
        saving_kwh_fitted=small.year_kwh_fitted - large.year_kwh_fitted,
        saving_kwh_hold_unrounded=round(
            year_kwh_exact("300W", "hold") - year_kwh_exact("500W", "hold"), 1),
        saving_kwh_fitted_unrounded=round(
            year_kwh_exact("300W", "fitted") - year_kwh_exact("500W", "fitted"), 1),
        worst_gap_points=max(abs(x.gap_points) for r in rows for x in r.residuals),
        notes=NOTES,
        constants=LOSS_CONSTANTS,
    )
