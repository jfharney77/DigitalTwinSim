"""Use-case sheets for the KM555 keyboard and mouse twin: backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). The three desks are representative, not reported
deployments, and every outcome is either Dell's stated figure or a number
from ``load.py``, which rests on the twin's estimates."""

from __future__ import annotations

from . import cells, load
from .engine import KB_MONTHS, MOUSE_MONTHS, figures
from .leveling import L
from .models import Stat, UseCase, UseCaseItem

_FIG = figures()
#: Desks in the fleet sheet.
FLEET_DESKS = 1000
#: Mouse movement a working day on the fleet's heavy desks, hours.
FLEET_MOVE_H = 2.0

_KB_M = f"{KB_MONTHS:.1f}"
_MOUSE_M = f"{MOUSE_MONTHS:.1f}"
_SHARE = f"{100 * _FIG.keystroke_share_of_battery:.1f}"
_AAA_YEAR = load.cells_per_year(cells.KEYBOARD_CELL_COUNT, KB_MONTHS, FLEET_DESKS)
_AAA_YEAR_CLAIM = load.cells_per_year(cells.KEYBOARD_CELL_COUNT, load.CLAIM_MONTHS, FLEET_DESKS)
_AA_YEAR_HEAVY = load.cells_per_year(cells.MOUSE_CELL_COUNT, load.mouse_months(FLEET_MOVE_H), FLEET_DESKS)
_AA_YEAR_LIGHT = load.cells_per_year(cells.MOUSE_CELL_COUNT, MOUSE_MONTHS, FLEET_DESKS)
_AA_YEAR_CLAIM = load.cells_per_year(cells.MOUSE_CELL_COUNT, load.CLAIM_MONTHS, FLEET_DESKS)
_HEAVY_M = f"{load.mouse_months(FLEET_MOVE_H):.1f}"
_SEVEN_KB = f"{load.keyboard_months(active_days=7):.1f}"
_SEVEN_MOUSE = f"{load.mouse_months(load.MOVE_H, load.AWAKE_H, 7):.1f}"
_SIXTEEN_KB = f"{load.keyboard_months(awake_h=16.0, active_days=7):.1f}"
_CLAIM_H = f"{load.keyboard_awake_h_for():.1f}"
_CLAIM_MIN = f"{load.mouse_move_h_for() * 60:.0f}"

USE_CASES: list[UseCase] = [
    UseCase(
        id="one-office-desk",
        title="One desk, five days a week",
        summary=(
            "Someone at the same desk on working days, typing through the "
            "day and using the mouse in short bursts."
        ),
        narrative=[
            L(
                novice=(
                    "This is the desk the twin's trace follows. The "
                    "keyboard is awake about eight hours on each working "
                    "day and asleep for the evenings and weekends. On this "
                    "twin's estimates its two batteries last "
                    f"{_KB_M} months, a little over Dell's 36. Almost all "
                    "of that charge goes on the hours awake. Every "
                    "keystroke typed in three years comes to about "
                    f"{_SHARE}% of it."
                ),
                standard=(
                    "The trace's desk: eight hours awake on five days, "
                    "10,000 keystrokes a day. The AAA pair lasts "
                    f"{_KB_M} months on the twin's estimates, against "
                    f"Dell's up to 36, and keystrokes are {_SHARE}% of the "
                    "draw."
                ),
                expert=f"Default desk: keyboard {_KB_M} months, keystrokes {_SHARE}%.",
            ),
            L(
                novice=(
                    "The mouse on the same desk moves for about half an "
                    "hour a day in total, and its one battery lasts "
                    f"{_MOUSE_M} months. So the first battery to change is "
                    "the mouse's, a couple of months before the "
                    "keyboard's. Both devices have a low-battery light. "
                    "Dell's 36 months is close for this desk, and that is "
                    "all this twin can say: Dell does not publish the "
                    "desk it had in mind."
                ),
                standard=(
                    "With 30 minutes of movement a day the AA lasts "
                    f"{_MOUSE_M} months, so the mouse's cell is changed "
                    "first. Dell's figure is near both results on this "
                    "desk; its own usage model is unpublished."
                ),
                expert=f"Mouse {_MOUSE_M} months at 30 min/day; changed first.",
            ),
        ],
        config=[
            UseCaseItem(category_id="awake-and-asleep", option_id="battery-life-claim", qty=1,
                        rationale="Dell's one figure is what this desk is compared against."),
            UseCaseItem(category_id="cells", option_id="aaa-pair", qty=1,
                        rationale="Two AAA cells, changed about every three years on this desk."),
            UseCaseItem(category_id="cells", option_id="aa-cell", qty=1,
                        rationale="One AA, changed a little sooner than the keyboard's pair."),
        ],
        outcomes=[
            Stat(label="Battery life (Dell)", value="Up to 36 months"),
            Stat(label="Keyboard on this desk (the twin's estimate)", value=f"{_KB_M} months"),
            Stat(label="Mouse on this desk (the twin's estimate)", value=f"{_MOUSE_M} months"),
            Stat(label="Keystrokes' share of the keyboard's draw (the twin's estimate)", value=f"{_SHARE}%"),
        ],
    ),
    UseCase(
        id="fleet-of-1000-desks",
        title="A fleet of 1,000 desks",
        summary=(
            "A facilities team deciding how many AAA and AA cells to stock "
            "each year for a thousand of these pairs."
        ),
        narrative=[
            L(
                novice=(
                    "Someone has to buy the replacement batteries. If "
                    "every keyboard and mouse really lasted 36 months, a "
                    "thousand desks would need about "
                    f"{_AAA_YEAR_CLAIM:,.0f} AAA and {_AA_YEAR_CLAIM:,.0f} AA "
                    "batteries a year. The keyboards on this twin's "
                    "default desk come close to that: about "
                    f"{_AAA_YEAR:,.0f} AAA a year, two for each keyboard "
                    f"every {_KB_M} months."
                ),
                standard=(
                    "At 36 months for both devices, 1,000 desks use about "
                    f"{_AAA_YEAR_CLAIM:,.0f} AAA and {_AA_YEAR_CLAIM:,.0f} AA a "
                    "year. The keyboards on the default desk come close: "
                    f"two AAA every {_KB_M} months is about "
                    f"{_AAA_YEAR:,.0f} a year, on the twin's estimates."
                ),
                expert=f"Keyboards: about {_AAA_YEAR:,.0f} AAA a year per 1,000 desks.",
            ),
            L(
                novice=(
                    "The mice are where the order goes wrong. In an "
                    "office where people work with the mouse most of the "
                    "day, each mouse might be moving for two hours a day "
                    f"in total. Its battery then lasts {_HEAVY_M} months, "
                    f"and the thousand desks need about {_AA_YEAR_HEAVY:,.0f} "
                    "AA batteries a year, about three times the number "
                    "the 36-month figure suggests. With half an hour of "
                    f"movement a day it is about {_AA_YEAR_LIGHT:,.0f}. "
                    "The single figure on Dell's page cannot tell these "
                    "offices apart."
                ),
                standard=(
                    f"At two hours of movement a day the AA lasts {_HEAVY_M} "
                    f"months: about {_AA_YEAR_HEAVY:,.0f} AA a year for "
                    f"1,000 desks, against {_AA_YEAR_LIGHT:,.0f} at 30 "
                    f"minutes a day and {_AA_YEAR_CLAIM:,.0f} at Dell's 36 "
                    "months. The stock order follows the mouse, and the "
                    "mouse follows what people do. Estimates."
                ),
                expert=(
                    f"AA a year per 1,000 desks: {_AA_YEAR_HEAVY:,.0f} at 2 "
                    f"h/day, {_AA_YEAR_LIGHT:,.0f} at 30 min."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="cells", option_id="aaa-pair", qty=FLEET_DESKS,
                        rationale="Two AAA a keyboard; the steady part of the order."),
            UseCaseItem(category_id="cells", option_id="aa-cell", qty=FLEET_DESKS,
                        rationale="One AA a mouse; the part of the order that depends on the work."),
            UseCaseItem(category_id="mouse-movement", option_id="movement-time", qty=1,
                        rationale="Minutes of movement a day decide how many AA cells a year."),
            UseCaseItem(category_id="cells", option_id="low-battery-led", qty=1,
                        rationale="The indicator is what tells each desk to ask for cells."),
        ],
        outcomes=[
            Stat(label="AAA cells a year, default desk (the twin's estimate)", value=f"About {_AAA_YEAR:,.0f}"),
            Stat(label="AA cells a year at 2 hours of movement (the twin's estimate)", value=f"About {_AA_YEAR_HEAVY:,.0f}"),
            Stat(label="AA cells a year at 30 minutes of movement (the twin's estimate)", value=f"About {_AA_YEAR_LIGHT:,.0f}"),
            Stat(label="AA cells a year if every mouse met 36 months", value=f"About {_AA_YEAR_CLAIM:,.0f}"),
        ],
    ),
    UseCase(
        id="seven-day-desk",
        title="A shared desk that never gets a weekend",
        summary=(
            "A reception or shift desk in use every day of the week, or a "
            "keyboard that something keeps awake."
        ),
        narrative=[
            L(
                novice=(
                    "Some desks are used on Saturdays and Sundays as well. "
                    "The keyboard then spends seven days a week awake for "
                    "eight hours, not five. On this twin's estimates its "
                    f"batteries last {_SEVEN_KB} months, about a quarter "
                    f"less than the {_KB_M} of a five-day desk. It makes "
                    "almost no difference whether anyone types at the "
                    "weekend. What costs is that the keyboard is awake."
                ),
                standard=(
                    "Seven awake days of eight hours: the AAA pair lasts "
                    f"{_SEVEN_KB} months against {_KB_M}, on the twin's "
                    "estimates. Typed on or merely awake, the result is "
                    "within a fraction of a month."
                ),
                expert=f"7 awake days: keyboard {_SEVEN_KB} months vs {_KB_M}.",
            ),
            L(
                novice=(
                    "The same goes for anything that stops the keyboard "
                    "from sleeping, such as an object resting on a key. "
                    "A keyboard awake sixteen hours a day, every day, "
                    f"would last about {_SIXTEEN_KB} months. To meet "
                    "Dell's 36 months on these estimates the keyboard "
                    f"can be awake up to about {_CLAIM_H} hours on five "
                    "days a week. The mouse on a seven-day desk, moving "
                    f"half an hour a day, lasts {_SEVEN_MOUSE} months."
                ),
                standard=(
                    "Anything that holds the keyboard awake costs the "
                    f"same: 16 hours on 7 days gives {_SIXTEEN_KB} months. "
                    f"36 months holds up to {_CLAIM_H} hours on 5 days. "
                    "The mouse at 30 minutes on 7 days lasts "
                    f"{_SEVEN_MOUSE} months. Estimates."
                ),
                expert=(
                    f"16 h x 7 d: {_SIXTEEN_KB} months. Mouse 7 d: "
                    f"{_SEVEN_MOUSE} months."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="awake-and-asleep", option_id="awake-current", qty=1,
                        rationale="Hours awake are what a seven-day desk adds."),
            UseCaseItem(category_id="awake-and-asleep", option_id="keystroke-charge", qty=1,
                        rationale="The extra typing is not what shortens the life."),
            UseCaseItem(category_id="wireless", option_id="bluetooth-and-two-hosts", qty=1,
                        rationale="A shared desk is where the second host gets used."),
        ],
        outcomes=[
            Stat(label="Keyboard, 7 awake days (the twin's estimate)", value=f"{_SEVEN_KB} months"),
            Stat(label="Keyboard, awake 16 hours every day (the twin's estimate)", value=f"{_SIXTEEN_KB} months"),
            Stat(label="Mouse, 30 minutes on 7 days (the twin's estimate)", value=f"{_SEVEN_MOUSE} months"),
            Stat(label="Hours awake on 5 days that still meet 36 months (the twin's estimate)", value=f"About {_CLAIM_H}"),
        ],
    ),
]
