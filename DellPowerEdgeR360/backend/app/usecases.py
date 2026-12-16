"""Five closets an R360 is bought for, as data: DCI-102's four lessons and
TI-096's fifth, on letting the heat out.

Each is a representative scenario, not a Dell customer. Every verdict and
outcome is read from the engine for the build the use case names
(``tests/test_catalog.py`` re-derives them), so a use case cannot promise a
room the rules do not give.
"""

from __future__ import annotations

from .engine import build_model, simulate, to_rules
from .leveling import L
from .models import BuildRequest, Stat, UseCase, UseCaseItem
from .room import levers

#: use case id -> the build, as the page's option values.
BUILDS: dict[str, dict[str, str]] = {
    "the-closet-in-july": {},
    "the-120-volt-outlet": {"cpu": "6357P", "slot": "riser", "psuType": "700-titanium"},
    "the-ac-trips-at-noon": {"cpu": "6357P", "slot": "riser"},
    "mile-high": {"cpu": "6357P", "slot": "riser", "altitudeM": "1609"},
    "keep-the-door-open": {},
}


def request(case_id: str) -> BuildRequest:
    return BuildRequest.model_validate({**BuildRequest().model_dump(by_alias=True), **BUILDS[case_id]})


def _wire(case_id: str) -> dict[str, str]:
    return {k: str(v) for k, v in request(case_id).model_dump(by_alias=True).items()}


def _outcomes(case_id: str) -> list[Stat]:
    b = to_rules(request(case_id))
    m = build_model(b)
    trace = simulate(b)
    out = [Stat(label="Highest class", value=m.highest_class or "none (refused)")]
    if m.refused:
        out.append(Stat(label="Why", value=m.reason))
        return out
    rows = {r.id: r for r in m.classes}
    out += [
        Stat(label="Ceiling at the site", value=f"{m.ceiling_c:.1f} °C"),
        Stat(label="Time inside its rating once cooling stops", value=f"{rows[m.highest_class].crossing_hours:.2f} h (illustrative closet)"),
        Stat(label="An A2-only build in the same closet", value=f"{rows['A2'].crossing_hours:.2f} h"),
        Stat(label="Closet after eight hours", value=f"{trace[-1].closet_c:.1f} °C"),
    ]
    return out


def _door_outcomes() -> list[Stat]:
    lv = levers(to_rules(request("keep-the-door-open")))
    rows = {r.id: r for r in lv.rows}
    built, swap = rows["as-built"], rows["swap"]
    hold, hold_swap = lv.holds
    return [
        Stat(label="As built (illustrative closet)", value=f"{built.hours:.2f} h to {built.limit_c:g} °C"),
        Stat(label="With the parts swapped", value=f"{swap.hours:.2f} h to {swap.limit_c:g} °C"),
        Stat(label=f"Never past {hold.limit_c:g} °C",
             value=f"{hold.ua_w_per_k:.1f} W/K, about {hold.airflow_l_per_s:.0f} L/s of building air"),
        Stat(label=f"Never past {hold_swap.limit_c:g} °C, parts swapped",
             value=f"{hold_swap.ua_w_per_k:.1f} W/K, about {hold_swap.airflow_l_per_s:.0f} L/s"),
        Stat(label="Ventilation alone matches the swap at", value=f"{lv.match_ua_w_per_k:.0f} W/K"),
    ]


def _item(cat: str, opt: str, why: str) -> UseCaseItem:
    return UseCaseItem(category_id=cat, option_id=opt, qty=1, rationale=why)


USE_CASES: list[UseCase] = [
    UseCase(
        id="the-closet-in-july",
        title="The closet in July",
        summary="A 95 W Xeon 6377P and a BOSS-N1 for headroom and mirrored boot, in a closet that reaches 38 °C.",
        narrative=[
            L(
                novice=(
                    "A shop wants its one server to last, so it orders the fastest processor on "
                    "the list and the boot card with two mirrored drives. In July the cupboard it "
                    "lives in reaches 38 °C in the afternoon. Dell's rules allow either of those "
                    "two parts only in a room that stays at or below 35 °C, so the server is out "
                    "of its rating every hot afternoon."
                ),
                standard=(
                    "The buyer picks the 95 W 6377P for headroom and the BOSS-N1 for mirrored boot. "
                    "The closet reaches 38 °C on summer afternoons. Dell's A3/A4 list refuses both "
                    "parts, so the build keeps A2 (35 °C) and the closet is outside it."
                ),
                expert="6377P (95 W) + BOSS-N1 in a 38 °C closet: both refused above A2.",
            ),
            L(
                novice=(
                    "The configurator names both parts. Change the processor to an 80 watt one and "
                    "use the riser instead of the boot card, and the same box may live at 40 or "
                    "45 °C."
                ),
                standard=(
                    "The configurator names both, not just the first. An 80 W part and the riser "
                    "instead of the BOSS-N1 restore A3 and A4 with the same two supplies."
                ),
                expert="80 W + riser restores A3/A4.",
            ),
        ],
        config=[
            _item("processor", "cpu-6377p", "Picked for headroom; 95 W is A2 only."),
            _item("slot", "slot-boss", "Mirrored boot; the BOSS-N1 is A2 only."),
            _item("psu", "psu-600-platinum", "Two, on the closet's 120 V outlet."),
        ],
        outcomes=_outcomes("the-closet-in-july"),
        build=_wire("the-closet-in-july"),
    ),
    UseCase(
        id="the-120-volt-outlet",
        title="The 120 volt outlet",
        summary="The 700 W Titanium supply is the efficient one, and the closet's ordinary outlet refuses it.",
        narrative=[
            L(
                novice=(
                    "The buyer picks the most efficient power supplies on the list. Dell's shop "
                    "says they need 200 to 240 volts and are not for a 100 to 120 volt outlet. The "
                    "closet has an ordinary 120 volt socket, so the order is refused."
                ),
                standard=(
                    "The 700 W Titanium supply is listed as \"200-240V ONLY, not for 100-120V "
                    "outlet\". The closet's outlet is 120 V, so the build is refused at the outlet "
                    "step whatever class its parts would keep."
                ),
                expert="700 W HLAC on 120 V: refused.",
            ),
            L(
                novice="The 600 watt Platinum supply takes any socket from 100 to 240 volts, and is the one that fits.",
                standard="The 600 W Platinum (100-240 Vac) is the supply this outlet takes; on 230 V the 700 W is accepted.",
                expert="600 W MM fits 120 V; 700 W fits 230 V.",
            ),
        ],
        config=[
            _item("processor", "cpu-6357p", "80 W: inside the A3/A4 limit."),
            _item("slot", "slot-riser", "No BOSS-N1."),
            _item("psu", "psu-700-titanium", "The efficient supply; 200-240 V only."),
        ],
        outcomes=_outcomes("the-120-volt-outlet"),
        build=_wire("the-120-volt-outlet"),
    ),
    UseCase(
        id="the-ac-trips-at-noon",
        title="The air conditioner trips at noon",
        summary="An 80 W build that keeps A4, and the closet's afternoon: three ceilings, three crossing times.",
        narrative=[
            L(
                novice=(
                    "This build has nothing on Dell's list: an 80 watt processor, the riser, two "
                    "supplies. So it may live in a room up to 45 °C. At noon the cupboard's air "
                    "conditioner stops. The room passes 35, then 40, then 45 °C. A build held to "
                    "35 °C would have been out of its rating hours before this one."
                ),
                standard=(
                    "An 80 W 6357P with the riser and two 600 W supplies keeps A4. When the closet's "
                    "cooling stops, the illustrative closet crosses 35, 40 and 45 °C in turn; the "
                    "class this build kept is the ceiling it runs to."
                ),
                expert="6357P + riser + 2 PSU: A4. Crossings 35/40/45 °C in the illustrative closet.",
            ),
            L(
                novice="The closet's numbers are made up and marked so. The order of the crossings is not.",
                standard="The room's constants are illustrative; the ordering of the crossings holds for any load.",
                expert="Ordering is load-independent.",
            ),
        ],
        config=[
            _item("processor", "cpu-6357p", "80 W."),
            _item("slot", "slot-riser", "No BOSS-N1."),
            _item("psu", "psu-600-platinum", "Two in redundant mode, as A3/A4 require."),
        ],
        outcomes=_outcomes("the-ac-trips-at-noon"),
        build=_wire("the-ac-trips-at-noon"),
    ),
    UseCase(
        id="mile-high",
        title="Mile high",
        summary="The same closet at 1,609 m: every ceiling lower, every crossing sooner.",
        narrative=[
            L(
                novice=(
                    "The same build and the same cupboard, but in Denver, a mile up. Thin air cools "
                    "worse, so Dell lowers every limit by one degree for every 300 metres above "
                    "900. The limits are lower and the room reaches them sooner."
                ),
                standard=(
                    "At 1,609 m the manual's tables take 1 °C per 300 m off every class above "
                    "900 m. The technical guide, as DCI-102 quotes it, gives A3 and A4 steeper "
                    "slopes; switch the slope reading to compare. Under the guide's slopes the "
                    "three classes nearly meet at 3,048 m; under the manual's they never do."
                ),
                expert="1,609 m: manual -2.36 °C on every class; guide (unverified) A3 -4.05, A4 -5.67 °C.",
            ),
            L(
                novice="The twin uses the manual's slope unless you pick the other one, because the manual is what was read.",
                standard="The manual is the document read for this twin; the guide's slopes are offered, labelled, not used by default.",
                expert="Default: manual slopes.",
            ),
        ],
        config=[
            _item("processor", "cpu-6357p", "80 W."),
            _item("room", "room-a4", "Kept, but derated."),
        ],
        outcomes=_outcomes("mile-high"),
        build=_wire("mile-high"),
    ),
    UseCase(
        id="keep-the-door-open",
        title="Keep the door open",
        summary="The July build again, with the lever the order form does not have: letting the heat out.",
        narrative=[
            L(
                novice=(
                    "Same shop, same cupboard, same server. Changing two parts would give the server "
                    "more hours after the air conditioner stops, but the room would still get too warm "
                    "in the end. If enough building air can move through the cupboard, the room never "
                    "gets past the server's limit at all. A small push of air is not enough: it buys "
                    "less time than changing the parts."
                ),
                standard=(
                    "Swapping parts raises the ceiling and buys hours; the closet still ends far above "
                    "it. Ventilation changes where the closet ends up. Above a conductance the closed "
                    "form gives, the ceiling is never crossed. Below the break-even figure, though, the "
                    "part swap buys more time than the fan does."
                ),
                expert="UA >= P/(T_lim - T_b) never crosses; below break-even UA the swap wins.",
            ),
            L(
                novice=(
                    "This only works while the rest of the building is cool. And a closet door is "
                    "locked for a reason: fit a fan to do this rather than leaving the door open. Use "
                    "the sliders under the closet curve on the first page."
                ),
                standard=(
                    "It assumes the building stays at 24 °C. The door is a security control, so a "
                    "fitted exhaust fan is the durable form. The sliders are under the closet curve."
                ),
                expert="Needs T_b = 24 °C. Exhaust fan, not a propped door.",
            ),
        ],
        config=[
            _item("processor", "cpu-6377p", "Unchanged: the July build."),
            _item("slot", "slot-boss", "Unchanged: mirrored boot."),
            _item("psu", "psu-600-platinum", "Two, on the closet's 120 V outlet."),
        ],
        outcomes=_door_outcomes(),
        build=_wire("keep-the-door-open"),
    ),
]
