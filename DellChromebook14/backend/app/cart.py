"""The two tables behind the page, and the findings read off them. Pure.

``cart()`` is the day table (three pack healths) and the charge-mode table
(three modes on 30 units), with every input the page's calculator needs to
redo the arithmetic on the reader's own numbers."""

from __future__ import annotations

from .leveling import L
from .models import CartResponse, DaySegment, Finding, HealthRow, ModeRow
from .narration import ESTIMATE_NOTE
from .power import (
    ADAPTER_EFFICIENCY, BREAKER_A, CART_UNITS, CHARGE_EFFICIENCY,
    CONTINUOUS_FRACTION, HEALTHS, SCHOOL_DAY, STANDARD_C, TAPER_FLOOR,
    TAPER_FROM, VOLTS, adapter_output_w, boost_w, day_wh, express_w, left_wh,
    limit_w, max_units, mode_w, usable_wh, wall_w,
)
from .profiles import ADAPTER_W, BATTERY_WH, BOOST_POINT, CONFLICTS, EXPRESS_POINT, NOT_PUBLISHED

_MODE_NAMES = {
    "standard": "Standard",
    "express": "ExpressCharge",
    "boost": "ExpressCharge Boost",
}
_MODE_BASIS = {
    "standard": f"the twin's estimate: {STANDARD_C:.0%} of the pack an hour",
    "express": "Dell's figure, quoted and not re-read, on the 45 Wh pack",
    "boost": "Dell's figure, quoted and not re-read, on the 45 Wh pack",
}
_MODE_POINT = {
    "standard": None,
    "express": f"{EXPRESS_POINT[0]:.0%} in about {EXPRESS_POINT[1]:.0f} minutes",
    "boost": f"{BOOST_POINT[0]:.0%} in about {BOOST_POINT[1]:.0f} minutes",
}


def boost_minutes_saved(from_soc: float = 0.0) -> float:
    """Minutes Boost saves one pack over ExpressCharge, from ``from_soc`` up
    to the 35 percent where Boost's figure ends."""
    wh = max(0.0, BOOST_POINT[0] - from_soc) * BATTERY_WH
    return 60.0 * wh * (1.0 / express_w() - 1.0 / boost_w())


def health_rows() -> list[HealthRow]:
    return [
        HealthRow(
            health_pct=h, usable_wh=round(usable_wh(h), 4), left_wh=round(left_wh(h), 4),
            left_pct=round(100.0 * left_wh(h) / usable_wh(h), 2),
        )
        for h in HEALTHS
    ]


def mode_rows() -> list[ModeRow]:
    limit = limit_w()
    rows = []
    for mode in ("standard", "express", "boost"):
        wall = wall_w(mode_w(mode))
        rows.append(ModeRow(
            mode=mode, name=_MODE_NAMES[mode], basis=_MODE_BASIS[mode],
            dell_point=_MODE_POINT[mode],
            pack_w=round(mode_w(mode), 4), wall_w=round(wall, 4),
            adapter_out_w=round(adapter_output_w(mode), 4),
            cart_w=round(CART_UNITS * wall, 4),
            cart_amps=round(CART_UNITS * wall / VOLTS, 3),
            units_under_limit=max_units(mode, limit),
            units_under_breaker=max_units(mode, VOLTS * BREAKER_A),
            fits=CART_UNITS * wall <= limit,
        ))
    return rows


FINDINGS = [
    Finding(
        id="lasts-the-day",
        title="The pack lasts the estimated day at every health shown",
        text=L(
            standard=(
                "The day uses 27.9 Wh. A new pack ends it at 38 percent, a "
                "pack at 90 percent health at 31.1 percent and a pack at 80 "
                "percent health at 22.5 percent. On these estimates the day "
                "stops fitting when the pack holds less than 27.9 Wh, which "
                "is 62 percent health."
            ),
            novice=(
                "The school day uses 27.9 watt-hours. A new battery has 38 "
                "percent left afterwards. A battery worn to four fifths of "
                "its size has 22.5 percent left. The day would stop fitting "
                "only when the battery has lost well over a third of its "
                "size."
            ),
            plain=(
                "The day uses 27.9 Wh. A new pack has 38 percent left, a "
                "pack at 80 percent health has 22.5 percent. The day no "
                "longer fits below 62 percent health."
            ),
            technical=(
                "27.9 Wh/day: 38.0% left at SOH 100, 31.1% at SOH 90, 22.5% "
                "at SOH 80. Break-even SOH = 27.9 / 45 = 62%."
            ),
            expert="27.9 Wh: 38 / 31.1 / 22.5% left; break-even SOH 62%.",
        ),
    ),
    Finding(
        id="express-fits",
        title="ExpressCharge on all 30 fits one 15 A circuit",
        text=L(
            standard=(
                "30 laptops at 42.1 W draw 1,263 W, 10.5 A. The 80 percent "
                "figure on a 120 V, 15 A circuit is 1,440 W, 12 A. Up to 34 "
                "laptops fit."
            ),
            novice=(
                "Thirty laptops on Dell's ordinary fast charging take 1,263 "
                "watts. One wall circuit can carry 1,440 watts steadily, so "
                "the whole class can charge at once, with room for four "
                "more."
            ),
            plain=(
                "30 laptops draw 1,263 W. The limit is 1,440 W. As many as "
                "34 would fit."
            ),
            technical="30 x 42.1 W = 1,263 W (10.5 A) < 1,440 W (12 A); floor(1,440 / 42.1) = 34.",
            expert="1,263 W of 1,440 W; 34 max.",
        ),
    ),
    Finding(
        id="boost-is-brief",
        title="Boost on all 30 is over the 80 percent figure, briefly, and under the breaker's rating",
        text=L(
            standard=(
                "30 laptops on Boost draw 1,658 W, 13.8 A: above 1,440 W "
                "and below the 1,800 W a 15 A breaker is rated for. Boost's "
                "figure covers only the first 35 percent of a pack, so the "
                "excess lasts 20 minutes at most. After the ordinary school "
                "day the packs come back at 38 percent and Boost has "
                "nothing to do. 26 laptops fit on Boost inside 1,440 W; 33 "
                "would pass 1,800 W."
            ),
            novice=(
                "Thirty laptops on the fastest mode take 1,658 watts. That "
                "is over the 1,440 watts a circuit should carry steadily "
                "and under the 1,800 watts its breaker is rated for. The "
                "fastest mode only works on a nearly empty battery, so this "
                "lasts twenty minutes at most. After a normal school day "
                "the batteries are not empty enough for it to run at all."
            ),
            plain=(
                "Boost on 30 laptops draws 1,658 W. That is over 1,440 W "
                "and under 1,800 W. It lasts 20 minutes at most. After a "
                "normal day the packs are at 38 percent, above Boost's 35 "
                "percent range, so it does not run."
            ),
            technical=(
                "30 x 55.3 W = 1,658 W (13.8 A): above 0.8 x 15 A, below 15 "
                "A. Boost applies below 35% SOC only, so <= 20 min. Arrival "
                "after the default day is 38%: no Boost. 26 units under "
                "1,440 W; 33 exceed 1,800 W."
            ),
            expert="1,658 W (13.8 A) for <= 20 min; no Boost above 35%; 26 under 1,440 W.",
        ),
    ),
    Finding(
        id="boost-buys-minutes",
        title="Boost saves about six minutes a pack",
        text=L(
            standard=(
                "From empty to 35 percent takes 20 minutes on Boost and "
                "26.25 minutes at the ExpressCharge power, so Boost saves "
                "6.25 minutes at most, on the twin's model. Charging in two "
                "banks to stay under the limit costs 105 minutes. On a "
                "cart, ExpressCharge on all 30 at once is the faster plan."
            ),
            novice=(
                "The fastest mode gets an empty battery to a third full in "
                "20 minutes. The ordinary fast mode takes about 26. So the "
                "fastest mode saves about six minutes. Splitting the class "
                "into two halves to use it safely adds more than an hour "
                "and a half. For a whole cart, the ordinary fast mode on "
                "everything is quicker."
            ),
            plain=(
                "Boost saves at most 6.25 minutes on a pack. Charging in "
                "two banks adds 105 minutes. ExpressCharge on all 30 at "
                "once is faster."
            ),
            technical=(
                "0 to 35%: 15.75 Wh / 47.25 W = 20 min; / 36 W = 26.25 min. "
                "Saving <= 6.25 min a pack; two sequential banks cost +105 "
                "min to all full."
            ),
            expert="Boost saves <= 6.25 min/pack; banking costs +105 min.",
        ),
    ),
    Finding(
        id="adapter-has-room",
        title="The 65 W adapter is not the limit",
        text=L(
            standard=(
                "At Boost the adapter delivers an estimated 49.7 W, and at "
                "ExpressCharge 37.9 W, both under Dell's 65 W rating. The "
                "wall circuit binds before any one adapter does."
            ),
            novice=(
                "Each laptop's charger can supply 65 watts. Even the "
                "fastest mode asks it for about 50. So no single charger is "
                "working at its limit. The shared wall socket is what runs "
                "out first."
            ),
            plain=(
                "Each adapter delivers at most about 49.7 W of its 65 W. "
                "The shared circuit is the limit, not the adapter."
            ),
            technical="Adapter output 47.25 / 0.95 = 49.7 W (Boost), 37.9 W (Express) < 65 W.",
            expert="Adapter out 49.7 W max of 65 W.",
        ),
    ),
]


def cart() -> CartResponse:
    return CartResponse(
        battery_wh=BATTERY_WH, adapter_w=ADAPTER_W,
        charge_efficiency=CHARGE_EFFICIENCY, adapter_efficiency=ADAPTER_EFFICIENCY,
        taper_from=TAPER_FROM, taper_floor=TAPER_FLOOR, boost_until=BOOST_POINT[0],
        units=CART_UNITS, volts=VOLTS, breaker_a=BREAKER_A,
        continuous_fraction=CONTINUOUS_FRACTION, limit_w=limit_w(),
        breaker_w=VOLTS * BREAKER_A,
        day=[DaySegment(id=i, label=label, hours=h, watts=w) for i, label, h, w in SCHOOL_DAY],
        day_wh=round(day_wh(), 4),
        health=health_rows(), modes=mode_rows(), findings=FINDINGS,
        estimate_note=ESTIMATE_NOTE, not_published=NOT_PUBLISHED, conflicts=CONFLICTS,
    )
