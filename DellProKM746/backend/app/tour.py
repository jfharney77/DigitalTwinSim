"""The narrated tour of the Dell Pro 7 Rechargeable Compact Keyboard (KM746):
pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that follow one supercapacitor cell across the map, from a full charge down
to the cut-off, through the five seconds that buy a day, a year in a drawer
and the five seconds that buy nothing, and back to full. The frontend player
owns the clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``five-seconds-from-the-cutoff``: the keyboard has
just stopped at its cut-off voltage, and five seconds on USB-C put more than
a day's energy above it. Every claim the scripts make is one the engine, the
anatomy or ``tests/test_engine.py`` already makes; each beat's
``trace_cursor`` is the step whose description says the same thing, and the
numbers in the scripts are read from that step.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model. There are two:

    0  what sits on the desk beside the keyboard: the mouse and the computer
    1  the energy path: USB power, port, charge circuit, cell, leak, boost
       converter and the electronics it feeds
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourPhoto,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from . import cell
from .engine import CHARGE_PATH, CHARGER_W, cell_figures, simulate
from .leveling import L
from .models import KmAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "five-seconds-from-the-cutoff"

_DESK = 0
_PATH = 1


def layer_map(anatomy: KmAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    return {
        region.id: _DESK if region.kind in {"client", "peripheral"} else _PATH
        for region in anatomy.regions
    }


#: No photographs: none of the product is licensed for this repo.
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {}


def _photos() -> list[TourPhoto]:
    return []


def _n(x: float, digits: int = 0) -> str:
    return f"{x:,.{digits}f}"


def build_tour(anatomy: KmAnatomy) -> Tour:
    """The keyboard tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    trace = simulate()
    fig = cell_figures()
    m1, m2, cut, turbo, drawer, nothing, refill = (
        trace[1], trace[2], trace[3], trace[4], trace[6], trace[7], trace[8],
    )
    cap = _n(fig.capacitance_f)
    usable = _n(fig.usable_full_j)
    below = _n(fig.below_cutoff_full_j)
    no_leak = _n(cell.runtime_days(fig.capacitance_f, fig.load_uw / 1e6, cell.BOOST_ETA, None))
    port_w = _n(cell.USB_V * cell.KEYBOARD_CHARGE_A_MAX, 1)
    cell_w = _n(CHARGER_W, 1)
    turbo_j = _n(turbo.step_usable_added_j, 1)
    turbo_days = _n(turbo.days_left, 1)
    drawer_v = _n(drawer.cell_v, 2)
    wait_s = _n(drawer.seconds_to_cutoff)
    nothing_j = _n(nothing.step_added_j)
    more_s = _n(nothing.seconds_to_cutoff)
    refill_min = _n(refill.step_charge_s / 60.0, 1)

    steps = [
        TourStep(
            id="no-battery-inside",
            title="No battery inside",
            script=L(
                novice=(
                    "This is a map of where the energy goes inside a "
                    "wireless keyboard. Read it from left to right: the "
                    "USB-C cable, a charge circuit, the energy store, a "
                    "converter, and then the keys and the radio. The energy "
                    "store is not a battery. Dell says this keyboard and its "
                    "mouse run on supercapacitors, and that the keyboard "
                    "lasts up to 3 months on a charge. Dell does not say how "
                    "big the supercapacitor is, so this twin has worked out "
                    f"a size that fits: about {cap} farads, holding about "
                    f"{usable} joules the keyboard can use. Those are the "
                    "twin's estimates. Right now the cell is full, at 2.7 "
                    "volts."
                ),
                standard=(
                    "The Dell Pro 7 Rechargeable Compact Keyboard, drawn as "
                    "the path its energy takes: USB power, port, charge "
                    "circuit, cell, boost converter, electronics. Dell "
                    "states a rechargeable supercapacitor and up to 3 months "
                    "per charge, and publishes no figures for the cell. The "
                    f"twin fits one to the claim: about {cap} F, full at "
                    f"2.7 V, with {usable} J above a 1.0 V cut-off. Those "
                    "figures are estimates."
                ),
                expert=(
                    f"KM746 energy path. Cell fitted to Dell's 3 months: "
                    f"{cap} F, 2.7 V, {usable} J usable. Estimates."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_DESK,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-voltage-falls-all-the-way",
            title="The voltage falls all the way down",
            script=L(
                novice=(
                    "A month of typing has gone by. Look at the level in the "
                    "cell. A battery holds nearly the same voltage until it "
                    "is almost empty. A capacitor cannot do that. Its "
                    "voltage drops steadily as the energy leaves, and it has "
                    f"already gone from 2.7 volts to {_n(m1.cell_v, 2)}. "
                    "The chips in a keyboard need a steady voltage, so the "
                    "block to the right of the cell, the boost converter, "
                    "takes whatever voltage the cell has and lifts it to "
                    "what the keys, the controller and the radio need. The "
                    "converter is the reason a falling voltage is no problem "
                    "for the person typing."
                ),
                standard=(
                    f"Thirty days in, the cell reads {_n(m1.cell_v, 2)} V. "
                    "A capacitor's energy is half C V squared, so its "
                    "voltage falls the whole way as it empties. The boost "
                    "converter lifts that falling voltage to a steady supply "
                    "for the key matrix, the controller and the radio. "
                    f"Usable energy is {_n(m1.usable_j)} J of {usable} J, on "
                    "the twin's estimates."
                ),
                expert=(
                    f"Day 30: {_n(m1.cell_v, 2)} V, {_n(m1.usable_j)} J "
                    "usable. Boost holds the rail."
                ),
            ),
            camera=frame("cell", "cell-floor", "boost", "keys", "controller", "radio"),
            region_ids=["cell", "boost", "keys", "controller", "radio"],
            layer_reveal=_PATH,
            trace_cursor=1,
            duration_ms=30_000,
        ),
        TourStep(
            id="the-leak-takes-a-share",
            title="The leak takes a share",
            script=L(
                novice=(
                    "Two months in. Below the cell is a block that no "
                    "battery diagram would give this much room: the leak. A "
                    "supercapacitor slowly loses charge through itself, "
                    "whether or not anything is switched on. It leaks "
                    "fastest when it is fullest. In this twin's model the "
                    f"leak has taken about {_n(m2.leaked_j)} joules so far. "
                    "Over the whole three months it will take about "
                    f"{_n(cut.leaked_j)}. Without it the same cell would "
                    f"last about {no_leak} days and not 90, so the leak "
                    "costs about a sixth of the run. The size of the leak is "
                    "the twin's estimate. Dell gives no figure."
                ),
                standard=(
                    f"Sixty days in: {_n(m2.cell_v, 2)} V. The cell's own "
                    "leakage, one resistor in this model, has taken "
                    f"{_n(m2.leaked_j)} J and will take {_n(cut.leaked_j)} J "
                    "by day 90. With no leakage the same cell would run "
                    f"about {no_leak} days, so leakage costs about a sixth "
                    "of that. The leakage current is the twin's estimate."
                ),
                expert=(
                    f"Day 60: leaked {_n(m2.leaked_j)} J. Run 90 of "
                    f"{no_leak} no-leak days."
                ),
            ),
            camera=frame("cell", "cell-floor", "leak", "boost"),
            region_ids=["cell", "cell-floor", "leak"],
            layer_reveal=_PATH,
            trace_cursor=2,
            duration_ms=28_000,
        ),
        TourStep(
            id="stopped-at-the-cutoff",
            title="Stopped at the cut-off",
            script=L(
                novice=(
                    "Day 90, and the keyboard has stopped. The cell is not "
                    "empty. It is at 1.0 volt, and the boost converter "
                    "cannot work from less, so it has shut off. The lower "
                    "band of the cell is everything under that line. About "
                    f"{below} joules are still in there, out of reach. It "
                    "looks like over a third of the cell, as it is over a third "
                    "of the voltage. It is only about a seventh of the "
                    "energy, because the top volts hold far more than the "
                    "bottom ones. The 1.0 volt line is the twin's estimate."
                ),
                standard=(
                    "Day 90: the cell reaches the twin's 1.0 V cut-off and "
                    f"the boost converter stops. {below} J remain in the "
                    "lower band, unreachable. That band is 37% of the "
                    "cell's voltage and 14% of its energy, so the cut-off "
                    "wastes little."
                ),
                expert=f"Cut-off at 1.0 V. {below} J stranded: 37% of V, 14% of E.",
            ),
            camera=frame("charge-circuit", "cell", "cell-floor", "leak", "boost"),
            region_ids=["cell-floor", "leak"],
            layer_reveal=_PATH,
            trace_cursor=3,
            duration_ms=30_000,
            # Spec 29: asked after this beat is narrated; the signature beat
            # that follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The keyboard has just stopped, with its cell "
                        "sitting at the cut-off. You plug in the USB-C cable "
                        "for five seconds and pull it out. What do you get?"
                    ),
                    standard=(
                        "The cell is at its cut-off. Five seconds on USB-C: "
                        "what does the keyboard get?"
                    ),
                    expert="Cell at the cut-off. 5 s on USB-C buys?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Nothing useful: five seconds is far too short "
                            "to charge anything"
                        ),
                        standard="Nothing: five seconds is too short",
                        expert="Nothing",
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "More than a day of typing: every joule lands "
                            "above the cut-off, where the keyboard can use it"
                        ),
                        standard=(
                            "More than a day of typing: every joule lands "
                            "above the cut-off"
                        ),
                        expert="Over a day; all of it above the cut-off",
                    )),
                    TourChoice(text=L(
                        novice=(
                            "A full charge: a capacitor fills up almost "
                            "instantly, so three more months"
                        ),
                        standard="A full charge: three more months",
                        expert="A full charge",
                    )),
                ],
                explanation=L(
                    novice=(
                        "A capacitor takes charge as fast as the charger "
                        "can supply it, and the cell was already at the "
                        "cut-off, so all the energy from those five seconds "
                        "is energy the keyboard can use. On the twin's "
                        "estimates that is more than a day of typing, which "
                        "is what Dell claims. It is nowhere near a full "
                        "charge, which takes minutes."
                    ),
                    standard=(
                        "The cell starts at the cut-off, so every joule "
                        "added is usable. On the twin's estimates five "
                        "seconds add more than a day's energy, as Dell "
                        "claims; a full charge takes minutes."
                    ),
                    expert=(
                        "From the cut-off every joule is usable: over a "
                        "day on the twin's estimates. Full takes minutes."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Five seconds from the cut-off",
            script=L(
                novice=(
                    "The cable goes in for five seconds. Follow the lit path "
                    "from the left: USB power, the port, the charge circuit, "
                    "and into the cell from the bottom. Dell says five "
                    "seconds give a full day. Dell's table lists a charging "
                    "current of up to 820 milliamps. The twin reads that as "
                    f"current from a 5 volt port, about {port_w} watts, and "
                    "assumes 85% of it reaches the cell. In five seconds "
                    f"that is {turbo_j} joules. The cell was already at the "
                    "cut-off, so none of it is spent climbing. All of it "
                    "lands in the upper band, where the keyboard can use it, "
                    f"and it is enough for about {turbo_days} days. The "
                    "claim holds on these estimates. It holds because of "
                    "where the cell started."
                ),
                standard=(
                    "Five seconds on USB-C from the cut-off. Dell's table "
                    "gives a charging current of up to 820 mA; read as "
                    f"current at a 5 V port that is {port_w} W, and at the "
                    f"twin's 85% the cell receives {cell_w} W. Five seconds "
                    f"add {turbo_j} J. The cell began at the cut-off, so "
                    "every joule is in the usable band: about "
                    f"{turbo_days} days of typing against the one Dell "
                    "claims. The result depends on where the cell started."
                ),
                expert=(
                    f"5 s at {cell_w} W from the cut-off: +{turbo_j} J, all "
                    f"usable, {turbo_days} days. Port-current reading of "
                    "Dell's 820 mA."
                ),
            ),
            camera=frame("usb-source", "usb-c", "charge-circuit", "cell", "cell-floor"),
            region_ids=[*CHARGE_PATH, "cell-floor", "cell"],
            layer_reveal=_PATH,
            trace_cursor=4,
            duration_ms=42_000,
        ),
        TourStep(
            id="a-year-in-a-drawer",
            title="A year in a drawer",
            script=L(
                novice=(
                    "Now the keyboard is put away for a year. Nothing is "
                    "switched on, and the cell still goes down, because of "
                    "the leak. It passes the cut-off within days and keeps "
                    "falling. After a year this twin's simple model puts it "
                    f"at {drawer_v} volts. The level is now inside the lower "
                    "band, with a gap above it up to the cut-off line. A "
                    "real cell would probably be lower, because real cells "
                    "lose charge faster at the start than this model does. "
                    "Treat this step as an illustration."
                ),
                standard=(
                    "A year unused. The cell passes the cut-off within days "
                    "and then only leaks. With leakage as one resistor it "
                    f"reads {drawer_v} V a year later, inside the lower "
                    "band. Real cells self-discharge faster at first, so "
                    "this step is illustrative and the true figure is "
                    "probably lower."
                ),
                expert=(
                    f"365 days stored: {drawer_v} V, below the cut-off. "
                    "Illustrative."
                ),
            ),
            camera=frame("charge-circuit", "cell", "cell-floor", "leak", "boost"),
            region_ids=["cell-floor", "leak"],
            layer_reveal=_PATH,
            trace_cursor=6,
            duration_ms=28_000,
        ),
        TourStep(
            id="five-seconds-buy-nothing",
            title="The same five seconds buy nothing",
            script=L(
                novice=(
                    "The same cable, the same five seconds. The charger does "
                    f"its job and puts about {nothing_j} joules into the "
                    "cell. Look where they go. The level rises inside the "
                    "lower band and stops short of the cut-off line. The "
                    "upper band stays empty and the boost converter stays "
                    "off. Usable energy added: zero. The cable has to stay "
                    f"in for about {more_s} more seconds before the "
                    "keyboard wakes up. Dell's five seconds for a day is "
                    "true of a keyboard that stopped yesterday. It is not "
                    "true of one that sat unused for a year."
                ),
                standard=(
                    f"Five seconds from {drawer_v} V. The charger delivers "
                    f"{nothing_j} J, all of it below the cut-off: zero "
                    "usable joules, and the boost converter stays off. The "
                    f"first usable joule is {more_s} s further on. Five "
                    "seconds buy a day only from the cut-off."
                ),
                expert=(
                    f"5 s from {drawer_v} V: +{nothing_j} J, 0 usable. "
                    f"{more_s} s short of the cut-off."
                ),
            ),
            camera=frame("usb-source", "usb-c", "charge-circuit", "cell", "cell-floor"),
            region_ids=[*CHARGE_PATH, "cell-floor"],
            layer_reveal=_PATH,
            trace_cursor=7,
            duration_ms=32_000,
        ),
        TourStep(
            id="full-again",
            title="Full again in minutes",
            script=L(
                novice=(
                    "Left on the cable, the cell climbs past the cut-off, "
                    "the keyboard comes back, and the cell is full again "
                    f"after about {refill_min} minutes on this twin's "
                    "estimates. Dell publishes no time for a full charge. "
                    "So the two claims are about two different things. Three "
                    "months is about how much energy the cell holds. Five "
                    "seconds is about how fast it takes energy in. A "
                    "capacitor is modest at the first and very good at the "
                    "second, as long as it has not been left to leak below "
                    "its cut-off."
                ),
                standard=(
                    f"Left connected, the cell is full in {refill_min} "
                    "minutes on the twin's estimates; Dell publishes no "
                    "full-charge time. The two claims measure different "
                    "things: three months is stored energy, five seconds is "
                    "charge acceptance. The second holds from the cut-off "
                    "and not from below it."
                ),
                expert=(
                    f"Full in {refill_min} min (estimate). Months: stored "
                    "energy. Seconds: charge acceptance, from the cut-off."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_DESK,
            trace_cursor=8,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="km746-tour",
        title="One cell: three months down, five seconds up",
        intro=L(
            novice=(
                "A guided walk through the energy store of a keyboard that "
                "has no battery, narrated beat by beat. Sit back and watch, "
                "or pause and click anything to look closer; the tour waits "
                "for you."
            ),
            standard=(
                "A narrated walk through one supercapacitor cell's charge, "
                "run and recharge. Watch it play, or pause and explore; "
                "Resume tour brings the camera back."
            ),
            expert="Narrated cell trace. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=_photos(),
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: KmAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
