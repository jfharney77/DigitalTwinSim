"""The pack ledger: Dell's run times as currents, and the twin's fade estimate.

Pure (no FastAPI, IO, clock or randomness). Three kinds of number live here
and are kept apart by a ``basis``:

``dell``     Read on a Dell page on 2026-12-18 (``sources.json``): pack
             capacity, the four run times, the fast charge, the full-charge
             time, "Battery Replaceable: Yes", the warranty.
``derived``  Dell's figures divided or multiplied and nothing else: the
             average current behind a run time is capacity / hours.
``assumed``  The twin's own: the week, the fade rule, and that run time
             scales with the capacity left. None of it is Dell's.

The fade rule (assumed, generic lithium-ion figures):

    capacity(years) = 1 - (CYCLE_FADE_PER_CYCLE * cycles_per_year
                           + CALENDAR_FADE_PER_YEAR) * years

A second estimate comes from the repo's shared ageing model,
``twinkit.battery_aging`` (a power-law fit whose constants were written down
from memory and are not checked against its paper). It is reported beside the
linear rule and never replaces it.
"""

from __future__ import annotations

import math
from typing import NamedTuple

from twinkit import battery_aging as BA

from .leveling import L
from .models import (
    LineRow,
    PlanHeadset,
    PlanPreset,
    PlanResponse,
    PlanResult,
    RunTime,
    SecondEstimate,
    SecondEstimateRest,
)

READ_ON = "2026-12-18"

WL527_PAGE = "https://www.dell.com/en-us/shop/clientaudiovideo/apd/dell-pro-5-wireless-anc-headset-wl527/5dkng/-"
WL327_PAGE = "https://www.dell.com/en-us/shop/clientaudiovideo/apd/dell-pro-3-wireless-anc-headset-wl327/jgvr2/-"
BUYING_GUIDE = "https://www.dell.com/en-us/learn/products/lp/audio-headset-buying-guide"
WL5024_DATASHEET = "https://www.delltechnologies.com/asset/en-us/products/electronics-and-accessories/technical-support/dell-pro-wireless-anc-headset-wl5024-datasheet.pdf"


class Headset(NamedTuple):
    id: str
    model: str
    name: str
    status: str
    capacity_mah: float
    # Dell's "up to" hours; None where Dell publishes none.
    listen_anc_off_h: float | None
    listen_anc_on_h: float | None
    talk_anc_off_h: float | None
    talk_anc_on_h: float | None
    replaceable: bool
    replaceable_note: str
    fast_charge: str
    full_charge_min: float | None
    price: str
    source: str
    source_url: str
    #: What "ANC off" means on this headset's page, where it is not plain.
    hours_note: str = ""


#: The line. Every figure is Dell's, read on READ_ON from ``source_url``.
LINE: tuple[Headset, ...] = (
    Headset(
        id="wl327",
        model="WL327",
        name="Dell Pro 3 Wireless ANC Headset",
        status="On sale (Dell US)",
        capacity_mah=500.0,
        listen_anc_off_h=75.0,
        listen_anc_on_h=45.0,
        talk_anc_off_h=35.0,
        talk_anc_on_h=20.0,
        replaceable=True,
        replaceable_note="Dell: Battery Replaceable, Yes",
        fast_charge="15 minutes for up to 25 hours",
        full_charge_min=90.0,
        price="$139.99",
        source="Dell US product page, tech specs",
        source_url=WL327_PAGE,
    ),
    Headset(
        id="wl527",
        model="WL527",
        name="Dell Pro 5 Wireless ANC Headset",
        status="On sale (Dell US)",
        capacity_mah=750.0,
        listen_anc_off_h=95.0,
        listen_anc_on_h=60.0,
        talk_anc_off_h=55.0,
        talk_anc_on_h=35.0,
        replaceable=True,
        replaceable_note="Dell: Battery Replaceable, Yes; replacement pack HB727",
        fast_charge="15 minutes for up to 25 hours",
        full_charge_min=105.0,
        price="$209.99",
        source="Dell US product page, tech specs",
        source_url=WL527_PAGE,
    ),
    Headset(
        id="wl727",
        model="WL727",
        name="Dell Pro 7 Wireless ANC Headset",
        status="Announced: Dell's guide says coming February 2027",
        capacity_mah=750.0,
        listen_anc_off_h=115.0,
        listen_anc_on_h=None,
        talk_anc_off_h=None,
        talk_anc_on_h=None,
        replaceable=True,
        replaceable_note="Dell's buying guide: replaceable",
        fast_charge="Not published",
        full_charge_min=None,
        price="",
        source="Dell US audio headset buying guide",
        source_url=BUYING_GUIDE,
        hours_note=(
            "Dell's guide gives one figure, up to 115 hours of listening time, "
            "and does not say whether ANC is on; the twin files it with the "
            "ANC-off figures of the other two."
        ),
    ),
    Headset(
        id="wl5024",
        model="WL5024",
        name="Dell Pro Plus Wireless ANC Headset (the earlier model)",
        status="Earlier model: no product page in Dell's US shop on the read date",
        capacity_mah=750.0,
        listen_anc_off_h=78.0,
        listen_anc_on_h=50.0,
        talk_anc_off_h=34.0,
        talk_anc_on_h=20.0,
        replaceable=False,
        replaceable_note=(
            "Dell's datasheet lists a stand, ear cushions and a receiver as "
            "replacement parts and no battery"
        ),
        fast_charge="15 minutes for about 12 hours",
        full_charge_min=150.0,
        price="",
        source="Dell datasheet, v.4 02/2025",
        source_url=WL5024_DATASHEET,
        hours_note=(
            "The datasheet's talk figure with ANC on is also with the busy "
            "light on; the other three are with the busy light off."
        ),
    ),
)

BY_ID = {h.id: h for h in LINE}
DEFAULT_HEADSET = "wl527"

#: Dell: "3 Year Limited Hardware with Advanced Exchange Service".
WARRANTY_YEARS = 3.0

# --- the twin's assumptions ---------------------------------------------------

#: Assumed: 20 % capacity loss over 500 full cycles. A generic lithium-ion
#: figure, not Dell's and not this pack's.
CYCLE_FADE_PER_CYCLE = 0.20 / 500
#: Assumed: 2.5 % of capacity a year from age at room temperature.
CALENDAR_FADE_PER_YEAR = 0.025
#: Assumed: the week repeats 52 times a year.
WEEKS_PER_YEAR = 52.0
#: Assumed: a pack is changed when it holds 80 % of its rated capacity.
END_OF_LIFE = 0.80

#: The default week (assumed): 20 h of calls and 20 h of listening, ANC on.
DEFAULT_CALL_H = 20.0
DEFAULT_LISTEN_H = 20.0
DEFAULT_ANC = "on"

MAX_WEEK_H = 80.0


def current_ma(capacity_mah: float, hours: float) -> float:
    """The average current behind a run time: capacity / hours (derived)."""
    if hours <= 0:
        raise ValueError("a run time must be more than 0 hours")
    return capacity_mah / hours


def plannable(h: Headset) -> bool:
    """Whether Dell publishes all four run times for this headset."""
    return None not in (h.listen_anc_off_h, h.listen_anc_on_h, h.talk_anc_off_h, h.talk_anc_on_h)


def hours_for(h: Headset, anc: str) -> tuple[float, float]:
    """(talk hours, listening hours) Dell gives for ``anc`` on or off."""
    if anc not in ("on", "off"):
        raise ValueError(f"anc must be 'on' or 'off', got {anc!r}")
    if not plannable(h):
        raise ValueError(f"Dell does not publish all four run times for the {h.model}")
    if anc == "on":
        return h.talk_anc_on_h, h.listen_anc_on_h  # type: ignore[return-value]
    return h.talk_anc_off_h, h.listen_anc_off_h  # type: ignore[return-value]


def _check_hours(value: float) -> None:
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"hours must be a finite number of at least 0, got {value!r}")


def weekly_mah(call_h: float, listen_h: float, talk_ma: float, listen_ma: float) -> float:
    """Charge one week takes from the pack."""
    _check_hours(call_h)
    _check_hours(listen_h)
    return call_h * talk_ma + listen_h * listen_ma


def cycles_per_year(week_mah: float, capacity_mah: float) -> float:
    """Full-charge equivalents a year: weekly charge over rated capacity."""
    return week_mah / capacity_mah * WEEKS_PER_YEAR


def fade_per_year(cycles_a_year: float) -> tuple[float, float]:
    """(cycle, calendar) share of rated capacity lost in a year (assumed rule)."""
    return CYCLE_FADE_PER_CYCLE * cycles_a_year, CALENDAR_FADE_PER_YEAR


def capacity_after(years: float, cycles_a_year: float) -> float:
    """Share of rated capacity left after ``years`` (assumed rule), floor 0."""
    cyc, cal = fade_per_year(cycles_a_year)
    return max(0.0, 1.0 - (cyc + cal) * years)


def years_to(fraction: float, cycles_a_year: float) -> float:
    """Years until the pack holds ``fraction`` of its rated capacity."""
    if not 0 < fraction < 1:
        raise ValueError("fraction must be between 0 and 1")
    cyc, cal = fade_per_year(cycles_a_year)
    return (1.0 - fraction) / (cyc + cal)


def _r(x: float, places: int = 6) -> float:
    return round(x, places)


def plan(headset: str = DEFAULT_HEADSET, call_h: float = DEFAULT_CALL_H,
         listen_h: float = DEFAULT_LISTEN_H, anc: str = DEFAULT_ANC) -> PlanResult:
    """The linear estimate for one headset and one week."""
    if headset not in BY_ID:
        raise KeyError(headset)
    h = BY_ID[headset]
    talk_h, listen_rated_h = hours_for(h, anc)
    talk_ma = current_ma(h.capacity_mah, talk_h)
    listen_ma = current_ma(h.capacity_mah, listen_rated_h)
    week = weekly_mah(call_h, listen_h, talk_ma, listen_ma)
    cpy = cycles_per_year(week, h.capacity_mah)
    cyc, cal = fade_per_year(cpy)
    years = years_to(END_OF_LIFE, cpy)
    return PlanResult(
        headset=headset,
        call_h=call_h,
        listen_h=listen_h,
        anc=anc,  # type: ignore[arg-type]
        talk_ma=_r(talk_ma),
        listen_ma=_r(listen_ma),
        week_mah=_r(week),
        cycles_per_week=_r(week / h.capacity_mah),
        cycles_per_year=_r(cpy),
        cycle_fade_pct_per_year=_r(100 * cyc),
        calendar_fade_pct_per_year=_r(100 * cal),
        fade_pct_per_year=_r(100 * (cyc + cal)),
        years_to_end=_r(years),
        cycles_at_end=_r(cpy * years),
        calendar_share=_r(cal / (cyc + cal)),
        capacity_at_warranty_pct=_r(100 * capacity_after(WARRANTY_YEARS, cpy)),
        outlives_warranty=years > WARRANTY_YEARS,
        packs_per_100_per_year=_r(100 / years),
        listen_anc_off_h_at_end=_r(END_OF_LIFE * h.listen_anc_off_h),  # type: ignore[operator]
    )


# --- the second estimate: the repo's shared ageing model ---------------------

#: Assumed for the second estimate: room temperature, full-depth cycles
#: around half charge, and two places a headset rests between uses.
SECOND_TEMP_C = 25.0
SECOND_DOD = 1.0
SECOND_MEAN_SOC = 50.0
SECOND_RESTS = (
    ("mid", "Charged when low, resting near 60 %", 60.0),
    ("full", "Kept on a charger at 100 %", 100.0),
)
SECOND_HORIZON_YEARS = 20.0


def second_estimate() -> SecondEstimate:
    """The shared model's two coefficients under constant conditions.

    With every day alike, ``twinkit.battery_aging.age`` is exactly
    ``alpha * days ** z_cal + beta * (Ah through the reference cell) ** z_cyc``.
    A full cycle of any pack is one reference-cell capacity of throughput, so
    the cycle term per full cycle is ``beta * cell_ah ** z_cyc``.
    """
    m = BA.DEFAULT_MODEL
    beta = BA.beta(BA.ocv(SECOND_MEAN_SOC, m), SECOND_DOD, m)
    return SecondEstimate(
        rests=[
            SecondEstimateRest(
                id=rid, label=label, rest_soc_pct=soc,
                cal_coef=BA.alpha(BA.ocv(soc, m), SECOND_TEMP_C, m),
            )
            for rid, label, soc in SECOND_RESTS
        ],
        cyc_coef=beta * (SECOND_DOD * m.cell_ah) ** m.z_cyc,
        z_cal=m.z_cal,
        z_cyc=m.z_cyc,
        temp_c=SECOND_TEMP_C,
        horizon_years=SECOND_HORIZON_YEARS,
        note=m.source,
    )


def second_loss(years: float, cycles_a_year: float, cal_coef: float, s: SecondEstimate) -> float:
    """Capacity share lost after ``years`` on the shared model."""
    return (
        cal_coef * (BA.DAYS_PER_YEAR * years) ** s.z_cal
        + s.cyc_coef * (cycles_a_year * years) ** s.z_cyc
    )


def second_years_to_end(cycles_a_year: float, rest_id: str) -> float | None:
    """Years to END_OF_LIFE on the shared model, by bisection; None past the
    horizon. ``frontend/src/packPlan.ts`` repeats this from the coefficients."""
    s = second_estimate()
    rest = next(r for r in s.rests if r.id == rest_id)
    target = 1.0 - END_OF_LIFE
    lo, hi = 0.0, s.horizon_years
    if second_loss(hi, cycles_a_year, rest.cal_coef, s) < target:
        return None
    for _ in range(60):
        mid = (lo + hi) / 2
        if second_loss(mid, cycles_a_year, rest.cal_coef, s) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# --- the planner's payload ----------------------------------------------------

PRESETS = (
    ("office", "Office week: 20 h calls, 20 h listening", DEFAULT_HEADSET, 20.0, 20.0, "on"),
    ("contact-centre", "Contact-centre seat: 40 h calls", DEFAULT_HEADSET, 40.0, 0.0, "on"),
    ("listening", "Listening only: 40 h, ANC off", DEFAULT_HEADSET, 0.0, 40.0, "off"),
    ("light", "Light week: 5 h calls, 10 h listening", DEFAULT_HEADSET, 5.0, 10.0, "on"),
)

TITLE = "When does the pack need changing?"

INTRO = L(
    novice=(
        "A rechargeable battery slowly holds less. This panel estimates how "
        "long a headset's battery pack takes to drop to 80 % of what it held "
        "when new, for the week you choose. Pick a headset, say how many "
        "hours a week are calls and how many are listening, and whether "
        "noise cancelling is on. The hours each headset runs on a charge are "
        "Dell's. How fast the pack wears is the twin's estimate, built from "
        "typical figures for this kind of battery, and Dell publishes "
        "nothing to check it against."
    ),
    plain=(
        "Choose a headset and a week. The panel turns Dell's run times into "
        "the charge the week uses, then into full charges a year, then into "
        "an estimate of how many years the pack takes to fall to 80 %. The "
        "run times are Dell's. The wear rate is the twin's estimate."
    ),
    standard=(
        "Pick a headset and a week. Dell's run times give the current for "
        "calls and for listening; the week gives full-charge cycles a year; "
        "the twin's fade rule gives the years to 80 % of rated capacity. "
        "Everything after the currents is an estimate, and Dell publishes no "
        "cycle life or fade curve for these packs."
    ),
    technical=(
        "Headset and week in; mAh a week, equivalent full cycles a year and "
        "years to 80 % out. Currents are Dell's capacity over Dell's hours. "
        "The fade rule is the twin's; Dell publishes none."
    ),
    expert="Week in, cycles a year and years to 80 % out. Fade rule assumed.",
)

ASSUMPTION = L(
    novice=(
        "What the twin assumes: every full charge used costs the pack 0.04 % "
        "of its capacity (20 % over 500 charges), and simply getting older "
        "costs 2.5 % a year at room temperature whether the headset is used "
        "or not. The week repeats 52 times a year. The pack is changed at "
        "80 %. These are ordinary figures for lithium batteries in general. "
        "They are not Dell's and were not measured on this pack, so read the "
        "result as a rough guide."
    ),
    plain=(
        "Assumed by the twin: 0.04 % of capacity lost per full cycle (20 % "
        "over 500 cycles), 2.5 % a year from age at room temperature, 52 "
        "such weeks a year, and a pack changed at 80 %. Generic lithium-ion "
        "figures, not Dell's."
    ),
    standard=(
        "The twin's assumptions: 0.04 % of rated capacity per equivalent "
        "full cycle (20 % at 500 cycles), 2.5 % a year from calendar age at "
        "room temperature, 52 weeks a year, and end of life at 80 %. These "
        "are generic lithium-ion figures, not Dell's. Dell publishes no "
        "cycle life for this pack, so the years are an estimate."
    ),
    technical=(
        "Assumed: 0.04 %/cycle (20 % at 500 EFC), 2.5 %/year calendar at "
        "room temperature, 52 weeks, end of life 80 %. Linear in both. Not "
        "Dell's figures."
    ),
    expert="Assumed: 0.04 %/EFC + 2.5 %/y, linear, EOL 80 %. Not Dell's.",
)

SECOND_NOTE = L(
    novice=(
        "A second opinion. This repository has another battery wear model, "
        "written for laptop batteries, in which wear slows down as it goes "
        "and a battery kept full ages faster. Its constants were written "
        "down from memory of a research paper and have not been checked "
        "against it, and it describes a different kind of cell from the one "
        "in a headset. It is shown to see whether the simple rule above is "
        "in the right range, and to show how much the answer depends on "
        "whether the headset is left on a charger."
    ),
    plain=(
        "A second estimate from the repo's shared ageing model, built for "
        "laptop cells. Its constants are unchecked and the cell type "
        "differs. It is here as a cross-check and to show that a pack kept "
        "at 100 % ages faster than one resting near 60 %."
    ),
    standard=(
        "A second estimate, from the repository's shared ageing model "
        "(twinkit.battery_aging: a power-law fit to 18650 NMC cells whose "
        "constants are not checked against the paper). The headset's pack "
        "is lithium polymer, so this is a cross-check on the linear rule, "
        "not a better answer. It adds one thing the rule lacks: where the "
        "pack rests between uses."
    ),
    technical=(
        "Cross-check: twinkit.battery_aging (Schmalstieg-form power laws, "
        "18650 NMC, constants unverified), 25 °C, full-depth cycles about "
        "50 %, resting at 60 % or 100 %. Different chemistry from the pack."
    ),
    expert="Cross-check on the shared NMC power-law model, constants unverified.",
)

SEALED_NOTE = L(
    novice=(
        "The same wear happens in the older WL5024, but Dell's datasheet for "
        "it lists no replacement battery. When that pack is worn, the "
        "choices are to put up with shorter days or to replace the whole "
        "headset."
    ),
    plain=(
        "The WL5024 wears the same way, and Dell's datasheet lists no "
        "replacement battery for it. At 80 % the part to replace is the "
        "headset."
    ),
    standard=(
        "The fade is the same arithmetic on the WL5024. What differs is "
        "what happens next: Dell's datasheet lists no replacement battery "
        "for it, so the worn part is the headset."
    ),
    technical=(
        "Same rule on the WL5024; its datasheet lists no replacement pack, "
        "so end of life is a headset, not a part."
    ),
    expert="WL5024: same fade, no pack listed as a part.",
)


def plan_headsets() -> list[PlanHeadset]:
    out = []
    for h in LINE:
        if not plannable(h):
            continue
        out.append(
            PlanHeadset(
                id=h.id,
                label=f"{h.model} · {h.capacity_mah:g} mAh",
                capacity_mah=h.capacity_mah,
                listen_anc_off_h=h.listen_anc_off_h,
                listen_anc_on_h=h.listen_anc_on_h,
                talk_anc_off_h=h.talk_anc_off_h,
                talk_anc_on_h=h.talk_anc_on_h,
                replaceable=h.replaceable,
                end_note=(
                    "At 80 % the pack is changed and the headset stays."
                    if h.replaceable
                    else "At 80 % there is no pack to change: Dell's datasheet lists none."
                ),
            )
        )
    return out


def plan_response(headset: str, call_h: float, listen_h: float, anc: str) -> PlanResponse:
    return PlanResponse(
        result=plan(headset, call_h, listen_h, anc),
        headsets=plan_headsets(),
        presets=[
            PlanPreset(id=pid, label=label, headset=hid, call_h=c, listen_h=l, anc=a)  # type: ignore[arg-type]
            for pid, label, hid, c, l, a in PRESETS
        ],
        cycle_fade_per_cycle=CYCLE_FADE_PER_CYCLE,
        calendar_fade_per_year=CALENDAR_FADE_PER_YEAR,
        weeks_per_year=WEEKS_PER_YEAR,
        end_of_life=END_OF_LIFE,
        warranty_years=WARRANTY_YEARS,
        second=second_estimate(),
        title=TITLE,
        intro=INTRO,
        assumption=ASSUMPTION,
        second_note=SECOND_NOTE,
        sealed_note=SEALED_NOTE,
    )


# --- the line table -----------------------------------------------------------

_RUN_LABELS = (
    ("listen-anc-off", "Listening, ANC off", "listen_anc_off_h"),
    ("listen-anc-on", "Listening, ANC on", "listen_anc_on_h"),
    ("talk-anc-off", "Talk, ANC off", "talk_anc_off_h"),
    ("talk-anc-on", "Talk, ANC on", "talk_anc_on_h"),
)


def line_rows() -> list[LineRow]:
    """The line with Dell's hours and the current behind each (derived)."""
    rows = []
    for h in LINE:
        times = []
        for rid, label, attr in _RUN_LABELS:
            hours = getattr(h, attr)
            times.append(
                RunTime(
                    id=rid,
                    label=label,
                    hours=hours,
                    current_ma=None if hours is None else round(current_ma(h.capacity_mah, hours), 2),
                    note="" if hours is not None else "Not published",
                )
            )
        rows.append(
            LineRow(
                id=h.id,
                model=h.model,
                name=h.name,
                status=h.status,
                capacity_mah=h.capacity_mah,
                replaceable=h.replaceable,
                replaceable_note=h.replaceable_note + (". " + h.hours_note if h.hours_note else ""),
                run_times=times,
                fast_charge=h.fast_charge,
                full_charge_min=h.full_charge_min,
                price=h.price,
                source=h.source,
                source_url=h.source_url,
                read_on=READ_ON,
                plannable=plannable(h),
            )
        )
    return rows


LINE_NOTE = (
    "Hours and capacity are Dell's, each read on 2026-12-18 from the page "
    "named in its row. The current is the capacity divided by the hours: an "
    "average over a full charge, and Dell's hours are \"up to\", so it is a "
    "lower bound on the draw."
)
