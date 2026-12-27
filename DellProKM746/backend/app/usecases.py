"""Use-case sheets for the KM746 keyboard and mouse twin: backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). The three desks are representative, not reported
deployments, and every outcome is either Dell's stated figure or a number
from the twin's trace, which rests on the twin's estimates."""

from __future__ import annotations

from .engine import cell_figures, simulate
from .leveling import L
from .models import Stat, UseCase, UseCaseItem

_T = simulate()
_FIG = cell_figures()
_TURBO_J = f"{_T[4].step_usable_added_j:.1f}"
_TURBO_DAYS = f"{_T[4].days_left:.1f}"
_DRAWER_V = f"{_T[6].cell_v:.2f}"
_WAIT_S = f"{_T[6].seconds_to_cutoff:.0f}"
_FILL_MIN = f"{_T[8].step_charge_s / 60.0:.1f}"

USE_CASES: list[UseCase] = [
    UseCase(
        id="daily-desk",
        title="A desk that is used every day",
        summary=(
            "Someone who types at the same desk most days and plugs the "
            "keyboard in when its low indicator comes on."
        ),
        narrative=[
            L(
                novice=(
                    "For a keyboard used every working day, the three months "
                    "is the number that matters. On this twin's estimates "
                    "the cell starts with about "
                    f"{_FIG.usable_full_j:.0f} joules it can use and spends "
                    "them over 90 days, part on the keys and radio, part in "
                    "the converter and part through its own leak. The "
                    "person typing sees none of this. The voltage in the "
                    "cell falls the whole time and the keyboard behaves the "
                    "same until the day it stops."
                ),
                standard=(
                    "In daily use the run time is the figure that matters: "
                    "Dell's up to 3 months, which the twin reads as 90 days "
                    f"on a cell with {_FIG.usable_full_j:.0f} J usable. The "
                    "voltage falls throughout and the boost converter hides "
                    "it until the cut-off."
                ),
                expert=(
                    f"Daily use: 90 days on {_FIG.usable_full_j:.0f} J "
                    "(estimate); boost hides the falling voltage."
                ),
            ),
            L(
                novice=(
                    "When it does stop, this is the case Dell's five seconds "
                    "were written for. The cell is sitting right at its "
                    "cut-off, so five seconds on the cable put about "
                    f"{_TURBO_J} joules straight into the part the keyboard "
                    f"can use, about {_TURBO_DAYS} days of typing on the "
                    "twin's estimates. Leaving the cable in for a few "
                    "minutes fills it."
                ),
                standard=(
                    "When it stops, the cell is at the cut-off, the one "
                    "state from which five seconds work: "
                    f"{_TURBO_J} J, about {_TURBO_DAYS} days on the twin's "
                    "estimates. A few minutes fill it."
                ),
                expert=(
                    f"At the cut-off: 5 s adds {_TURBO_J} J, "
                    f"{_TURBO_DAYS} days (estimate)."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="run-time", option_id="keyboard-three-months", qty=1,
                        rationale="The figure that decides how often the cable comes out."),
            UseCaseItem(category_id="charging", option_id="turbo-charge", qty=1,
                        rationale="A keyboard that stops in use is at its cut-off, where five seconds work."),
            UseCaseItem(category_id="wireless", option_id="secure-link", qty=1,
                        rationale="One receiver for the keyboard and the mouse at a fixed desk."),
        ],
        outcomes=[
            Stat(label="Keyboard run time (Dell)", value="Up to 3 months"),
            Stat(label="Five seconds from the cut-off (the twin's estimate)",
                 value=f"{_TURBO_J} J, about {_TURBO_DAYS} days"),
        ],
    ),
    UseCase(
        id="spare-in-a-cupboard",
        title="The spare that sat in a cupboard",
        summary=(
            "An IT desk hands out a keyboard that was charged once and then "
            "stored for a year."
        ),
        narrative=[
            L(
                novice=(
                    "A spare keyboard is charged, boxed and left in a "
                    "cupboard. Nobody uses it, and its cell still runs down, "
                    "because a supercapacitor leaks through itself. It "
                    "passes its cut-off and keeps going. After a year on a "
                    "shelf this twin's simple model puts a cell that started "
                    f"near the cut-off at {_DRAWER_V} volts. A real cell "
                    "could be lower. The figure is an illustration."
                ),
                standard=(
                    "A stored keyboard leaks below its cut-off. In the "
                    "trace's drawer step a cell that began near the cut-off "
                    f"reads {_DRAWER_V} V a year later, with leakage as one "
                    "resistor. The step is illustrative; real cells fall "
                    "faster at first."
                ),
                expert=f"Stored a year: {_DRAWER_V} V, below the cut-off. Illustrative.",
            ),
            L(
                novice=(
                    "Someone plugs it in for five seconds, as Dell's "
                    "claim suggests, and nothing happens. The energy went into "
                    "the cell and all of it is below the cut-off. The "
                    f"keyboard needs about {_WAIT_S} seconds on the cable "
                    "before it wakes, and about "
                    f"{_FILL_MIN} minutes to fill. The advice for a stored "
                    "keyboard is to leave it on the cable for a few minutes "
                    "before handing it over. That advice follows from the "
                    "twin's estimates and is not Dell's."
                ),
                standard=(
                    "Five seconds then add no usable energy. The charger "
                    f"needs about {_WAIT_S} s to reach the cut-off and "
                    f"{_FILL_MIN} minutes to fill the cell, on the twin's "
                    "estimates. A stored unit wants minutes on the cable, "
                    "not seconds."
                ),
                expert=(
                    f"5 s: 0 J usable. {_WAIT_S} s to the cut-off, "
                    f"{_FILL_MIN} min to full (estimates)."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="cell", option_id="leakage", qty=1,
                        rationale="Leakage is what empties a keyboard nobody is using."),
            UseCaseItem(category_id="cell", option_id="cut-off", qty=1,
                        rationale="The band below the cut-off has to be refilled before anything works."),
            UseCaseItem(category_id="charging", option_id="full-charge", qty=1,
                        rationale="Minutes on the cable, not five seconds, for a unit out of storage."),
        ],
        outcomes=[
            Stat(label="Cell after a year stored (illustrative)", value=f"{_DRAWER_V} V"),
            Stat(label="Usable energy from five seconds", value="0 J"),
            Stat(label="Charge time before the keyboard wakes (the twin's estimate)",
                 value=f"About {_WAIT_S} s"),
        ],
    ),
    UseCase(
        id="no-batteries-to-stock",
        title="An office that stops stocking batteries",
        summary=(
            "A facilities team replacing keyboards and mice that run on "
            "disposable cells."
        ),
        narrative=[
            L(
                novice=(
                    "Keyboards and mice that take disposable batteries need "
                    "a drawer of spares and someone to swap them. Dell's "
                    "pitch for this pair is that there is nothing to swap: "
                    "the energy store is built in and recharges over the "
                    "USB-C cable in the box. Dell describes that as "
                    "removing disposable batteries and the waste they "
                    "become."
                ),
                standard=(
                    "Dell's case for the pair is no disposable cells: a "
                    "built-in supercapacitor recharged over the bundled "
                    "USB-C to USB-C cable, which Dell presents as a "
                    "reduction in battery waste."
                ),
                expert="No disposable cells; USB-C recharge (Dell).",
            ),
            L(
                novice=(
                    "What the office takes on in exchange is a habit. A "
                    "keyboard used daily asks for the cable about four "
                    "times a year, and the mouse more often, since Dell "
                    "gives it 1.5 or 2 months depending on which part of "
                    "the page you read. Dell also states 71% recycled "
                    "plastic and a 3-year warranty with Advanced Exchange."
                ),
                standard=(
                    "The exchange is a charging habit: about four times a "
                    "year for the keyboard on Dell's 3 months, more for the "
                    "mouse at Dell's 1.5 or 2 months. Dell also states 71% "
                    "post-consumer recycled plastic and a 3-year warranty "
                    "with Advanced Exchange."
                ),
                expert=(
                    "Recharge quarterly (keyboard), every 1.5 to 2 months "
                    "(mouse). 71% PCR, 3-year warranty (Dell)."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="cell", option_id="supercapacitor", qty=1,
                        rationale="The built-in store is what removes the battery drawer."),
            UseCaseItem(category_id="run-time", option_id="mouse-two-figures", qty=1,
                        rationale="The mouse sets how often someone reaches for the cable."),
            UseCaseItem(category_id="the-pair", option_id="materials-and-warranty", qty=1,
                        rationale="Recycled content and the warranty term are what a fleet buyer compares."),
        ],
        outcomes=[
            Stat(label="Disposable batteries (Dell)", value="None"),
            Stat(label="Mouse run time (Dell)", value="1.5 months in the copy, 2 months in the table"),
            Stat(label="Recycled plastic (Dell)", value="71% post-consumer"),
        ],
    ),
]
