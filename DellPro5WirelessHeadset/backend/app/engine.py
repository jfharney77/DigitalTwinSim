"""Pure engine for the Dell Pro 5 Wireless ANC Headset (WL527) twin.

``simulate()`` returns the deterministic trace of one battery pack's life in
a headset whose pack can be changed: new, one week of use, a charge, a year,
the end of the warranty, the day the pack holds 80 %, the swap, and the same
headset on a new pack. Same purity rule as every twin in this repo: no
FastAPI, no IO, no timers, no randomness. The frontend owns the playback
clock.

The life is a list of events run through the ledger in ``pack.py``, so the
numbers are computed, not typed in. On every step

    rated_mah == capacity_mah + cycle_fade_mah + calendar_fade_mah

and ``tests/test_engine.py`` recomputes each term from the assumptions.

Whose numbers. The 750 mAh, the four run times, the fast charge, the 105
minutes, "Battery Replaceable: Yes", the HB727 part and the 3-year warranty
are Dell's (``sources.json``). The currents are Dell's capacity over Dell's
hours. The week, the fade rule, the 80 % line and the scaling of run time
with capacity are the twin's assumptions, and every surface that shows a
result says so. The trace runs the default week only; the planner
(``pack.plan``) answers for other weeks and headsets.
"""

from __future__ import annotations

from . import pack
from .leveling import L
from .models import Figure, PackState

HEADSET = pack.BY_ID[pack.DEFAULT_HEADSET]

#: The blocks that draw from the pack, by what the headset is doing. The
#: grouping is the twin's block diagram, not Dell's power budget.
LOADS_LISTENING = ["controller", "speakers"]
LOADS_ALL = ["controller", "speakers", "anc", "mics"]


def default_plan():
    return pack.plan()


def _life() -> list[dict]:
    """The pack's life as events with their prose.

    ``at`` is the age of the pack in the bay, in years, or a marker:
    ``"end"`` (the day it reaches the end-of-life line), ``"swap"`` (the old
    pack measured as it comes out) and ``"renewed"`` (the new pack, age 0).
    """
    return [
        dict(
            phase="new", at=0.0, show="listening",
            label="A new pack: 750 mAh and Dell's four run times",
            description=L(
                novice=(
                    "This is the headset on its first day. Inside one ear "
                    "cup is a rechargeable battery pack. Dell gives its size "
                    "as 750 mAh, which is a measure of how much electric "
                    "charge it holds. Dell also gives four run times on a "
                    "full charge: up to 95 hours of listening and 55 hours "
                    "of calls with noise cancelling off, and 60 hours of "
                    "listening and 35 hours of calls with it on. All four "
                    "come out of the same pack, so each one tells you how "
                    "fast that kind of use drains it. Dividing the 750 by "
                    "the hours gives about 7.9, 13.6, 12.5 and 21.4 "
                    "milliamps. A call with noise cancelling on drains the "
                    "pack nearly three times as fast as plain listening."
                ),
                plain=(
                    "A new headset with a full 750 mAh pack. Dell gives "
                    "four run times: listening up to 95 h and talk 55 h "
                    "with ANC off, listening 60 h and talk 35 h with ANC "
                    "on. One pack, four rates of drain: 750 divided by the "
                    "hours is about 7.9, 13.6, 12.5 and 21.4 mA. The hours "
                    "are Dell's; the division is the twin's."
                ),
                standard=(
                    "Day one, and the pack holds its rated 750 mAh. Dell "
                    "publishes four run times for it: listening up to 95 "
                    "hours and talk 55 hours with ANC off, listening 60 "
                    "hours and talk 35 hours with ANC on. They are one pack "
                    "at four average currents, capacity over hours: about "
                    "7.9, 13.6, 12.5 and 21.4 mA. The hours and the "
                    "capacity are Dell's; the currents are those figures "
                    "divided, and since the hours are \"up to\", each "
                    "current is a floor."
                ),
                technical=(
                    "New pack, 750 mAh (Dell). Dell's run times: listening "
                    "95 h / 60 h and talk 55 h / 35 h, ANC off / on. Mean "
                    "currents, derived: 7.9 / 12.5 mA and 13.6 / 21.4 mA."
                ),
                expert="750 mAh. 95/60 h listen, 55/35 h talk: 7.9/12.5, 13.6/21.4 mA.",
            ),
            cost=2,
        ),
        dict(
            phase="week", at=7 / 365, show="all",
            label="One week: 20 hours of calls and 20 of listening, ANC on",
            description=L(
                novice=(
                    "Now a week of work. This twin assumes 20 hours of "
                    "calls and 20 hours of listening, with noise cancelling "
                    "on the whole time. That week is the twin's invention, "
                    "not a Dell figure. Calls draw about 21.4 milliamps and "
                    "listening about 12.5, so the week takes roughly 430 "
                    "plus 250, about 679 mAh, out of the pack. That is nine "
                    "tenths of one full charge. People who count battery "
                    "wear call a full charge's worth of use one cycle, "
                    "however many top-ups it was spread over. So this week "
                    "is about 0.9 of a cycle, and a year of such weeks is "
                    "about 47 cycles."
                ),
                plain=(
                    "One week as the twin assumes it: 20 h of calls and "
                    "20 h of listening, ANC on. At 21.4 mA and 12.5 mA that "
                    "is about 679 mAh, or 0.9 of a full charge. A full "
                    "charge's worth of use is one cycle, so a year of these "
                    "weeks is about 47 cycles. The week is the twin's, the "
                    "currents come from Dell's hours."
                ),
                standard=(
                    "One week of the twin's assumed use: 20 hours of calls "
                    "and 20 hours of listening, ANC on throughout. At the "
                    "two ANC-on currents that is 20 x 21.4 plus 20 x 12.5, "
                    "about 679 mAh, which is 0.90 of the pack: 0.90 "
                    "equivalent full cycles a week and about 47 a year. The "
                    "currents come from Dell's hours. The week is an "
                    "assumption, and the planner on this page takes any "
                    "other."
                ),
                technical=(
                    "Assumed week: 20 h talk + 20 h listening, ANC on. "
                    "20 x 21.43 + 20 x 12.5 = 679 mAh = 0.905 equivalent "
                    "full cycles; 47.0 a year at 52 weeks."
                ),
                expert="Week (assumed): 679 mAh, 0.905 EFC; 47.0 EFC a year.",
            ),
            cost=2,
        ),
        dict(
            phase="week", at=8 / 365, show="charge",
            label="Charging over USB-C: 15 minutes for up to 25 hours",
            description=L(
                novice=(
                    "The headset is plugged in to charge through its USB-C "
                    "socket. Dell says 15 minutes of fast charging gives up "
                    "to 25 hours of use, that a full recharge takes at most "
                    "105 minutes, and that the headset charges at 2.5 "
                    "watts. Dell also sells a charging stand for it. "
                    "Charging puts back what the week took out, and it is "
                    "this going out and coming back that wears a battery a "
                    "little each time. The twin counts wear by how much "
                    "charge passes through, so it does not matter whether "
                    "the week was one long charge or five short ones."
                ),
                plain=(
                    "Charging over USB-C. Dell: 15 minutes gives up to 25 "
                    "hours, a full recharge takes at most 105 minutes, and "
                    "charging power is 2.5 W. A charging stand is sold "
                    "separately. The twin counts wear by charge put "
                    "through the pack, so several top-ups count the same as "
                    "one full charge."
                ),
                standard=(
                    "The pack is charged through the headset's USB-C port. "
                    "Dell states 15 minutes for up to 25 hours, a maximum "
                    "recharge time of 105 minutes and a charging power of "
                    "2.5 W; a charging stand, the HC527, is a separate "
                    "purchase. The twin counts cycles as charge throughput, "
                    "so how the week's 679 mAh is put back, in one charge "
                    "or in several, does not change the count. Effects of "
                    "charge rate and of resting at full charge are outside "
                    "the linear rule."
                ),
                technical=(
                    "USB-C charge. Dell: 15 min for up to 25 h, 105 min "
                    "maximum to full, 2.5 W. Stand HC527 sold separately. "
                    "Cycles counted as throughput; rate and resting level "
                    "not in the linear rule."
                ),
                expert="USB-C, 2.5 W, 105 min to full (Dell). Wear counted by throughput.",
            ),
            cost=1,
        ),
        dict(
            phase="first-year", at=1.0, show="all",
            label="One year: about 47 cycles, about 95.6 % left",
            description=L(
                novice=(
                    "A year has gone by. The pack has been through about "
                    "47 cycles. Here the twin applies its two wear "
                    "estimates. The first is that each cycle costs 0.04 % "
                    "of the pack's capacity, which over 47 cycles is about "
                    "1.9 %. The second is that a lithium battery loses "
                    "about 2.5 % a year just from getting older, used or "
                    "not. Add them and the pack has lost about 4.4 % and "
                    "holds about 95.6 % of what it did, roughly 717 of its "
                    "750 mAh. Notice which is bigger: age took more than "
                    "use did. Both rates are typical figures for this kind "
                    "of battery, not Dell's."
                ),
                plain=(
                    "After one year: about 47 cycles. The twin's fade "
                    "rule takes 0.04 % per cycle, about 1.9 %, plus 2.5 % "
                    "for a year of age. The pack holds about 95.6 %, "
                    "roughly 717 mAh. Age cost more than use. Both rates "
                    "are the twin's estimates, not Dell's."
                ),
                standard=(
                    "One year in, the pack has delivered about 47 "
                    "equivalent full cycles. The twin's fade rule charges "
                    "0.04 % of rated capacity per cycle, about 1.9 %, and "
                    "2.5 % for the year of calendar age: about 4.4 % in "
                    "all, leaving about 95.6 %, or 717 mAh. The larger "
                    "share is age. Both rates are generic lithium-ion "
                    "estimates; Dell publishes no fade figure for this "
                    "pack."
                ),
                technical=(
                    "Year 1: 47.0 EFC. Fade (assumed rule): 1.88 % cycle + "
                    "2.5 % calendar = 4.38 %. Capacity 95.6 %, 717 mAh."
                ),
                expert="Y1: 47 EFC, 1.88 % + 2.5 % lost, 95.6 % left (estimate).",
            ),
            cost=2,
        ),
        dict(
            phase="warranty", at=pack.WARRANTY_YEARS, show="all",
            label="Three years: Dell's warranty ends, about 86.9 % left",
            description=L(
                novice=(
                    "Three years. Dell's warranty on the headset, three "
                    "years with a replacement sent out if something fails, "
                    "ends here. On the twin's estimate the pack has done "
                    "about 141 cycles and holds about 86.9 % of its "
                    "capacity. Of the 13.1 % it has lost, about 5.6 points "
                    "came from use and 7.5 from age. A full charge now "
                    "gives roughly 83 of the original 95 hours of plain "
                    "listening, if run time shrinks in step with capacity, "
                    "which is another of the twin's assumptions. So on this "
                    "week the pack is still in good shape when the warranty "
                    "runs out. The interesting part comes after."
                ),
                plain=(
                    "At three years Dell's warranty ends. The twin's "
                    "estimate: about 141 cycles and 86.9 % of capacity "
                    "left; 5.6 points lost to use and 7.5 to age. A charge "
                    "gives about 83 of the original 95 listening hours, "
                    "assuming run time scales with capacity. The pack "
                    "outlasts the warranty."
                ),
                standard=(
                    "At three years Dell's Limited Hardware warranty with "
                    "Advanced Exchange ends. By the twin's estimate the "
                    "pack has seen about 141 cycles and holds about 86.9 % "
                    "of 750 mAh: 5.6 points lost to cycling, 7.5 to age. If "
                    "run time scales with capacity, which the twin assumes, "
                    "a charge gives about 83 of the 95 listening hours. On "
                    "this week the pack outlives the warranty, and what "
                    "happens when it does fade is no longer a warranty "
                    "question."
                ),
                technical=(
                    "Year 3, warranty end (Dell: 3 years, Advanced "
                    "Exchange). 141 EFC; 5.65 % cycle + 7.5 % calendar "
                    "lost; 86.9 % left; about 83 h listening with ANC off."
                ),
                expert="Y3, warranty ends: 141 EFC, 86.9 % left (estimate).",
            ),
            cost=2,
        ),
        dict(
            phase="faded", at="end", show="all",
            label="About four and a half years: the pack holds 80 %",
            description=L(
                novice=(
                    "About four and a half years after the first day, the "
                    "twin's estimate reaches 80 %. That is a common point "
                    "at which a battery is called worn, and the twin uses "
                    "it; Dell does not name one. The pack has done about "
                    "215 cycles. Of the 20 % that is gone, about 8.6 "
                    "points went to use and 11.4 to age, so more than half "
                    "of the wear would have happened with the headset in a "
                    "drawer. A full charge now gives about 76 hours of "
                    "plain listening, down from 95, or about 28 hours of "
                    "calls with noise cancelling on, down from 35. The "
                    "headset itself is as good as it was. Only the pack "
                    "has aged."
                ),
                plain=(
                    "At about 4.6 years the estimate reaches 80 %, the "
                    "line the twin uses for a worn pack. About 215 cycles; "
                    "8.6 points lost to use, 11.4 to age. A charge gives "
                    "about 76 listening hours, or 28 hours of calls with "
                    "ANC on. More than half the fade is age."
                ),
                standard=(
                    "At about 4.6 years the twin's estimate crosses 80 % "
                    "of rated capacity, the end-of-life line it assumes. "
                    "The pack has delivered about 215 cycles and lost 8.6 "
                    "points to cycling and 11.4 to age: 57 % of the fade "
                    "is calendar age. A full charge gives about 76 hours "
                    "of listening with ANC off and about 28 hours of talk "
                    "with ANC on. Every figure in this step rests on the "
                    "assumed week and the assumed fade rule."
                ),
                technical=(
                    "4.56 years: 80 % (assumed end of life). 215 EFC; "
                    "8.6 % cycle, 11.4 % calendar (57 % of the fade). "
                    "Run times x 0.8: 76 / 48 h listening, 44 / 28 h talk."
                ),
                expert="4.56 y: 80 %, 215 EFC, 57 % of fade calendar (estimate).",
            ),
            cost=3,
        ),
        dict(
            phase="swap", at="swap", show="swap",
            label="The pack comes out and the headset stays",
            description=L(
                novice=(
                    "This is the step the twin exists to show. On Dell's "
                    "page for this headset, the line \"Battery "
                    "Replaceable\" says Yes, and Dell lists a spare part "
                    "for it, a 750 mAh replacement battery with the model "
                    "number HB727. So the worn pack comes out of the "
                    "headset and a new one goes in. Everything else stays: "
                    "the speakers, the microphones, the radio, the "
                    "headband. Count the headsets bought to get a fresh "
                    "battery, and the answer is none. On a headset with no "
                    "replacement pack, the same worn battery means buying "
                    "the whole thing again or living with shorter days. "
                    "Dell's pages read for this twin give no price for the "
                    "HB727 and no steps for changing it, so the twin "
                    "states neither."
                ),
                plain=(
                    "Dell's page says Battery Replaceable: Yes, and names "
                    "the part: a 750 mAh replacement battery, HB727. The "
                    "worn pack comes out and a new one goes in. The "
                    "headset is not replaced. No price for the HB727 and "
                    "no swap procedure were on the pages read, so neither "
                    "is stated."
                ),
                standard=(
                    "The pack is the part that wore, and it is the part "
                    "that is changed. Dell's product page states \"Battery "
                    "Replaceable: Yes\" and lists the Dell 750 mAh Lithium "
                    "Ion Replacement Battery, HB727, among the headset's "
                    "compatible parts. The old pack leaves at 80 %, the "
                    "twin's line for a worn pack; the drivers, microphones, radio and frame stay in service. "
                    "Headsets replaced for a battery: none. The pages read "
                    "for this twin give no price for the HB727 and no swap "
                    "procedure, and the twin states neither."
                ),
                technical=(
                    "Swap. Dell: Battery Replaceable Yes; part HB727, "
                    "750 mAh. Pack out at 80 % (assumed line), headset "
                    "retained. HB727 "
                    "price and procedure not on the pages read."
                ),
                expert="Pack out at the assumed 80 %, HB727 in (Dell part). Headsets replaced: 0.",
            ),
            cost=4,
        ),
        dict(
            phase="renewed", at="renewed", show="all",
            label="A new pack in the same headset: 750 mAh again",
            description=L(
                novice=(
                    "The new pack is in. The headset is four and a half "
                    "years old and its battery is new: 750 mAh, and Dell's "
                    "full run times again, up to 95 hours of listening. "
                    "The count of packs fitted is now two and the count of "
                    "headsets replaced is still zero. From here the same "
                    "estimate starts over for the second pack. How many "
                    "packs a headset can outlast depends on things this "
                    "twin does not model, such as the ear cushions, which "
                    "Dell also sells as a replaceable part, and the hinge "
                    "and headband."
                ),
                plain=(
                    "A new pack in a headset four and a half years old: "
                    "750 mAh and Dell's full run times again. Packs fitted "
                    "2, headsets replaced 0. The estimate restarts for the "
                    "second pack. What else wears on a headset, such as "
                    "cushions and hinges, is not modelled."
                ),
                standard=(
                    "With the new pack fitted the headset is back to its "
                    "rated 750 mAh and Dell's four run times, in a frame "
                    "that is four and a half years old. Packs fitted: two. "
                    "Headsets replaced: none. The fade estimate starts "
                    "again from zero for the second pack. Wear on the rest "
                    "of the headset is outside the model; Dell sells the "
                    "ear cushions as a replaceable part too."
                ),
                technical=(
                    "Pack 2 at age 0: 750 mAh, rated run times. Packs "
                    "fitted 2, headsets replaced 0. Mechanical wear not "
                    "modelled."
                ),
                expert="Pack 2, 750 mAh, 0 EFC. Headsets replaced 0.",
            ),
            cost=2,
        ),
    ]


def simulate() -> list[PackState]:
    """The deterministic trace of the default headset on the default week."""
    h = HEADSET
    p = default_plan()
    cpy = p.cycles_per_year
    end_years = pack.years_to(pack.END_OF_LIFE, cpy)

    states: list[PackState] = []
    packs_fitted = 1
    for i, s in enumerate(_life()):
        at = s["at"]
        if at == "end":
            pack_years = headset_years = end_years
            days = end_years * 365
        elif at == "swap":
            # The old pack, measured as it comes out. The extra day is
            # spacing for the clock, not a claim about the swap.
            pack_years, headset_years = end_years, end_years + 1 / 365
            days = end_years * 365 + 1
        elif at == "renewed":
            packs_fitted = 2
            pack_years, headset_years = 0.0, end_years + 2 / 365
            days = end_years * 365 + 2
        else:
            pack_years = headset_years = float(at)
            days = at * 365

        cyc_rate, cal_rate = pack.fade_per_year(cpy)
        # Rounded first, so the ledger closes on the figures the page shows.
        cycle_fade = round(h.capacity_mah * cyc_rate * pack_years, 3)
        calendar_fade = round(h.capacity_mah * cal_rate * pack_years, 3)
        capacity = round(h.capacity_mah - cycle_fade - calendar_fade, 3)
        share = capacity / h.capacity_mah

        show = s["show"]
        if show == "listening":
            active = ["pack", *LOADS_LISTENING]
            flow = list(active)
        elif show == "all":
            active = ["pack", *LOADS_ALL, "receiver", "hosts"]
            flow = ["pack", *LOADS_ALL]
        elif show == "charge":
            active = ["usb-c", "stand", "pack"]
            flow = ["usb-c", "pack"]
        elif show == "swap":
            active = ["spare-pack", "pack"]
            flow = list(active)
        else:
            raise ValueError(f"unknown view {show!r}")

        states.append(
            PackState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=active,
                flow_regions=flow,
                headset_years=round(headset_years, 4),
                pack_years=round(pack_years, 4),
                rated_mah=h.capacity_mah,
                capacity_mah=capacity,
                cycle_fade_mah=cycle_fade,
                calendar_fade_mah=calendar_fade,
                capacity_pct=round(100 * share, 3),
                cycles_used=round(cpy * pack_years, 2),
                listen_anc_off_h=round(share * h.listen_anc_off_h, 2),
                listen_anc_on_h=round(share * h.listen_anc_on_h, 2),
                talk_anc_off_h=round(share * h.talk_anc_off_h, 2),
                talk_anc_on_h=round(share * h.talk_anc_on_h, 2),
                packs_fitted=packs_fitted,
                headsets_replaced=0,
                charging=show == "charge",
                in_warranty=headset_years <= pack.WARRANTY_YEARS,
                elapsed_days=round(days, 2),
                cycle_cost=s["cost"],
            )
        )
    return states


FIGURES_NOTE = (
    "Dell: read on a Dell page on 2026-12-18. Derived: Dell's figures divided "
    "or multiplied, nothing assumed. Assumed: the twin's estimate. Dell "
    "publishes no cycle life, fade curve or end-of-life capacity for this "
    "pack, so every year count on this page is the twin's."
)


def figures() -> list[Figure]:
    """Every figure of the default trace, with whose it is."""
    h = HEADSET
    p = default_plan()
    ma = lambda hours: f"{pack.current_ma(h.capacity_mah, hours):.1f} mA"  # noqa: E731
    return [
        Figure(id="capacity", label="Pack capacity", value=f"{h.capacity_mah:g} mAh", basis="dell"),
        Figure(id="chemistry", label="Battery chemistry", value="Lithium polymer", basis="dell"),
        Figure(id="replaceable", label="Battery replaceable", value="Yes; part HB727", basis="dell"),
        Figure(id="listen-off", label="Listening, ANC off", value=f"up to {h.listen_anc_off_h:g} h", basis="dell",
               note="Dell's footnote: Dell analysis (ANC off mode), August 2026"),
        Figure(id="listen-on", label="Listening, ANC on", value=f"{h.listen_anc_on_h:g} h", basis="dell"),
        Figure(id="talk-off", label="Talk, ANC off", value=f"{h.talk_anc_off_h:g} h", basis="dell"),
        Figure(id="talk-on", label="Talk, ANC on", value=f"{h.talk_anc_on_h:g} h", basis="dell"),
        Figure(id="fast-charge", label="Fast charge", value="15 minutes for up to 25 h", basis="dell"),
        Figure(id="full-charge", label="Full recharge, maximum", value=f"{h.full_charge_min:g} minutes", basis="dell"),
        Figure(id="warranty", label="Warranty", value="3 years, Advanced Exchange", basis="dell"),
        Figure(id="ma-listen-off", label="Current, listening, ANC off", value=ma(h.listen_anc_off_h), basis="derived",
               note="750 mAh / 95 h"),
        Figure(id="ma-listen-on", label="Current, listening, ANC on", value=ma(h.listen_anc_on_h), basis="derived",
               note="750 mAh / 60 h"),
        Figure(id="ma-talk-off", label="Current, talk, ANC off", value=ma(h.talk_anc_off_h), basis="derived",
               note="750 mAh / 55 h"),
        Figure(id="ma-talk-on", label="Current, talk, ANC on", value=ma(h.talk_anc_on_h), basis="derived",
               note="750 mAh / 35 h"),
        Figure(id="week", label="The week", value=f"{p.call_h:g} h calls, {p.listen_h:g} h listening, ANC on",
               basis="assumed"),
        Figure(id="week-mah", label="Charge used in the week", value=f"{p.week_mah:.0f} mAh",
               basis="assumed", note="Dell's currents on the assumed week"),
        Figure(id="cycles", label="Full cycles a year", value=f"{p.cycles_per_year:.0f}",
               basis="assumed", note="52 such weeks"),
        Figure(id="cycle-fade", label="Fade per full cycle", value="0.04 %", basis="assumed",
               note="20 % at 500 cycles, a generic lithium-ion figure"),
        Figure(id="calendar-fade", label="Fade per year of age", value="2.5 %", basis="assumed",
               note="room temperature, a generic lithium-ion figure"),
        Figure(id="end-of-life", label="Pack changed at", value="80 % of rated capacity", basis="assumed"),
        Figure(id="years", label="Years to 80 %", value=f"about {p.years_to_end:.1f}", basis="assumed"),
        Figure(id="hours-at-end", label="Listening at 80 %, ANC off", value=f"about {p.listen_anc_off_h_at_end:.0f} h",
               basis="assumed", note="run time assumed to scale with capacity"),
    ]
