"""The narrated tour of the Dell Pro 5 Silent Compact Keyboard and Mouse
(KM555): pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that follow a keyboard and a mouse across the map, from the three cells in
the box, through one working day read twice (once for each device), an
evening and a weekend asleep, to the month the mouse's cell is spent and the
month the keyboard's are. The frontend player owns the clock; nothing here
knows about time, IO or the web (AST-checked in ``tests/test_tour.py``, the
same rule as ``engine.py``).

The signature beat is ``awake-hours-not-keystrokes``: after eight hours
awake and 10,000 keystrokes, the hours have taken about 97% of what the
keyboard drew and the keystrokes under 3%. Every claim the scripts make is
one the engine, the anatomy or ``tests/test_engine.py`` already makes; each
beat's ``trace_cursor`` is the step whose description says the same thing,
and the numbers in the scripts are read from that step or from ``load.py``.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model. There are two:

    0  what the pair talks to: the receiver and the two computers
    1  the two devices: cells, converter, controllers, keys, sensor, radios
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

from . import load
from .engine import (
    KB_MONTHS,
    KB_PATH,
    KB_SLEEP_PATH,
    KB_WEEK,
    MOUSE_MONTHS,
    MOUSE_PATH,
    MOUSE_SLEEP_PATH,
    MOUSE_WEEK,
    figures,
    simulate,
)
from .leveling import L
from .models import KmAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "awake-hours-not-keystrokes"

_DESK = 0
_DEVICES = 1


def layer_map(anatomy: KmAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    return {
        region.id: _DESK if region.kind in {"client", "peripheral"} else _DEVICES
        for region in anatomy.regions
    }


#: No photographs: none of the product is licensed for this repo.
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {}


def _photos() -> list[TourPhoto]:
    return []


def _n(x: float, digits: int = 0) -> str:
    return f"{x:,.{digits}f}"


def build_tour(anatomy: KmAnatomy) -> Tour:
    """The desk tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    trace = simulate()
    fig = figures()
    work, week, mouse_low, kb_low = trace[2], trace[4], trace[7], trace[8]
    kb_ua = _n(fig.kb_implied_ua, 1)
    mouse_ua = _n(fig.mouse_implied_ua, 1)
    per_hour = _n(fig.keystrokes_per_awake_hour)
    keys = _n(load.KEYSTROKES)
    work_kb = _n(work.kb_awake_mah + work.kb_keystroke_mah, 2)
    work_awake = _n(work.kb_awake_mah, 2)
    work_keys = _n(work.kb_keystroke_mah, 3)
    work_share = _n(100 * work.kb_keystroke_share, 1)
    awake_share = _n(100 - 100 * work.kb_keystroke_share, 1)
    double = _n(load.keyboard_months(keystrokes=2 * load.KEYSTROKES), 1)
    work_mouse = _n(work.mouse_capacity_mah - work.mouse_remaining_mah, 2)
    work_moving = _n(work.mouse_moving_mah / load.BOOST_ETA, 2)
    move_min = _n(load.MOVE_H * 60)
    k = _n(load.boost_factor(), 2)
    week_kb = _n(KB_WEEK.total, 2)
    week_mouse = _n(MOUSE_WEEK.total, 2)
    weekend_kb = _n(2 * load.keyboard_day(0.0, 0.0).total, 2)
    weekends_awake = _n(load.keyboard_months(active_days=7, typing_days=5), 1)
    kb_m = _n(KB_MONTHS, 1)
    mouse_m = _n(MOUSE_MONTHS, 1)
    kb_at_mouse = _n(mouse_low.kb_remaining_pct)
    two_hours = _n(load.mouse_months(2.0), 1)
    claim_min = _n(load.mouse_move_h_for() * 60)
    claim_h = _n(load.keyboard_awake_h_for(), 1)
    kb_keys_total = _n(kb_low.kb_keystroke_mah)

    keyboard_row = frame(*KB_PATH)
    asleep = [*KB_SLEEP_PATH, *MOUSE_SLEEP_PATH]

    steps = [
        TourStep(
            id="three-cells-one-claim",
            title="Three cells, one claim",
            script=L(
                novice=(
                    "This is a map of a wireless keyboard and mouse and the "
                    "batteries that run them. The keyboard is the top row "
                    "and the mouse is the bottom row. Each row starts on "
                    "the left with its batteries: two AAA cells in the "
                    "keyboard and one AA in the mouse. Those are Dell's, "
                    "and so is the one battery figure on its page: up to 36 "
                    "months, for both devices. Dell does not say how much "
                    "charge the batteries hold. This twin estimates about "
                    "1,100 milliamp-hours for the keyboard and 2,500 for "
                    "the mouse. If that is right, 36 months allows the "
                    f"keyboard an average of only {kb_ua} millionths of an "
                    f"amp, and the mouse {mouse_ua}."
                ),
                standard=(
                    "The Dell Pro 5 Silent Compact Keyboard and Mouse, "
                    "drawn as two rows: the keyboard from its two AAA cells "
                    "to its radio, the mouse from its one AA. Dell states "
                    "the cells and one figure for both devices, up to 36 "
                    "months, and no capacity. On the twin's estimates of "
                    "1,100 and 2,500 mAh, that figure is an average of "
                    f"{kb_ua} µA for the keyboard and {mouse_ua} µA for the "
                    "mouse."
                ),
                expert=(
                    f"KM555: 2 x AAA, 1 x AA, up to 36 months (Dell). "
                    f"Implied {kb_ua} / {mouse_ua} µA on estimated "
                    "capacities."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["kb-cells", "mouse-cell"],
            layer_reveal=_DESK,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="awake-or-asleep",
            title="Awake or asleep",
            script=L(
                novice=(
                    "Next to each device's batteries is a controller, the "
                    "small chip in charge. It keeps the device in one of "
                    "two states. Awake, the device watches for keys or "
                    "movement and keeps its radio link ready. Asleep, it "
                    "shuts nearly everything down and waits to be touched. "
                    "This twin estimates that the keyboard draws 150 "
                    "millionths of an amp awake and 5 asleep, thirty times "
                    "less. Dell publishes neither number. Keep the two "
                    "states in mind, because the rest of the tour is about "
                    "how many hours go to each."
                ),
                standard=(
                    "Each device's controller holds it awake or asleep. "
                    "The twin's estimates: the keyboard draws 150 µA awake "
                    "and 5 µA asleep; the mouse 50 µA at its rail awake "
                    "and still, 5 µA asleep. Dell publishes no currents "
                    "and no sleep timeout. Both devices have just been "
                    "switched on and connected."
                ),
                expert="Two states. Keyboard 150 / 5 µA, mouse 50 / 5 µA (estimates).",
            ),
            camera=frame(*asleep),
            region_ids=["kb-controller", "mouse-controller"],
            layer_reveal=_DEVICES,
            trace_cursor=1,
            duration_ms=26_000,
        ),
        TourStep(
            id="what-a-keystroke-costs",
            title="What a keystroke costs",
            script=L(
                novice=(
                    "Now the keys and the radio. Pressing a key closes a "
                    "contact, which costs nothing worth counting. What "
                    "costs is telling the computer. The radio sends one "
                    "very short message when the key goes down and one "
                    "when it comes up. This twin estimates each message at "
                    "a thousandth of a second at 6 thousandths of an amp. "
                    "Added together that is 12 millionths of a coulomb for "
                    "a keystroke, a very small amount of charge. Dell "
                    "publishes no radio figures, so this is an estimate."
                ),
                standard=(
                    "The key matrix and the radio. A keystroke is reported "
                    "as two packets, key down and key up. The twin's "
                    "estimate is 1 ms at 6 mA for each: 12 µC a keystroke. "
                    "Dell publishes no radio figures."
                ),
                expert="Keystroke: 2 packets, 12 µC (estimate).",
            ),
            camera=keyboard_row,
            region_ids=["kb-keys", "kb-radio"],
            layer_reveal=_DEVICES,
            trace_cursor=1,
            duration_ms=26_000,
            # Spec 29: asked after this beat is narrated; the signature beat
            # that follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "A working day goes by: the keyboard is awake for "
                        f"eight hours and {keys} keys are pressed. What "
                        "takes most of the charge the keyboard uses that "
                        "day?"
                    ),
                    standard=(
                        f"Eight hours awake, {keys} keystrokes. Where does "
                        "most of the keyboard's charge go?"
                    ),
                    expert=f"8 h awake, {keys} keystrokes. Dominant draw?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "The typing: every key press sends radio "
                            "messages, and there are thousands of them"
                        ),
                        standard="The keystrokes: thousands of radio packets",
                        expert="Keystrokes",
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "The hours awake: staying ready between "
                            "keystrokes costs far more than the keystrokes"
                        ),
                        standard=(
                            "The hours awake: staying ready between "
                            "keystrokes"
                        ),
                        expert="Hours awake",
                    )),
                    TourChoice(text=L(
                        novice=(
                            "It is about even: half on typing and half on "
                            "being awake"
                        ),
                        standard="About even between the two",
                        expert="Even split",
                    )),
                ],
                explanation=L(
                    novice=(
                        "The hours awake. On this twin's estimates one "
                        "hour awake costs as much charge as about "
                        f"{per_hour} keystrokes, and nobody types that "
                        "many in an hour. Dell publishes none of these "
                        "currents, so the exact share is an estimate. The "
                        "next beat shows the day's figures."
                    ),
                    standard=(
                        "The hours awake. On the twin's estimates an hour "
                        f"awake equals {per_hour} keystrokes. Dell "
                        "publishes no currents; the next beat has the "
                        "day's figures."
                    ),
                    expert=f"Awake: 1 h = {per_hour} keystrokes (estimate).",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Awake hours, not keystrokes",
            script=L(
                novice=(
                    "Eight hours later, here is the keyboard's bill for "
                    f"the working day. It drew {work_kb} milliamp-hours. "
                    f"Of that, {work_awake} went on being awake and "
                    f"{work_keys} on all {keys} keystrokes. So the hours "
                    f"took about {awake_share}% and the typing about "
                    f"{work_share}%. One hour awake costs as much as "
                    f"{per_hour} keystrokes. This is the one idea of this "
                    "twin: a keyboard's battery life is set by how long it "
                    "stays awake, not by how much work is done on it. If "
                    "twice as many keys were pressed every day, the "
                    f"batteries would last {double} months and not {kb_m}. "
                    "All of this rests on the twin's estimates of the "
                    "currents; the 36 months is Dell's."
                ),
                standard=(
                    f"The working day's bill: {work_kb} mAh from the "
                    f"keyboard's cells, {work_awake} mAh for eight hours "
                    f"awake and {work_keys} mAh for {keys} keystrokes, "
                    f"{work_share}% of it. An hour awake equals {per_hour} "
                    "keystrokes. Battery life is set by time awake, not by "
                    f"work done: doubling the typing gives {double} months "
                    f"against {kb_m}. The currents are the twin's "
                    "estimates."
                ),
                expert=(
                    f"Day: {work_kb} mAh, keystrokes {work_share}%. 1 h "
                    f"awake = {per_hour} keystrokes. 2x typing: {double} vs "
                    f"{kb_m} months. Estimates."
                ),
            ),
            camera=keyboard_row,
            region_ids=list(KB_PATH),
            layer_reveal=_DEVICES,
            trace_cursor=2,
            duration_ms=38_000,
        ),
        TourStep(
            id="the-mouse-pays-for-movement",
            title="The mouse pays for movement",
            script=L(
                novice=(
                    "The same eight hours, read for the mouse. Its row has "
                    "two blocks the keyboard does not. The first is a "
                    "boost converter, because one AA battery gives only "
                    "1.5 volts and the electronics need more. This twin "
                    "assumes it raises the voltage to 3 volts, which means "
                    f"the battery gives up {k} milliamp-hours for each one "
                    "the electronics use. The second is the optical "
                    "sensor, which lights the desk and photographs it "
                    "while the mouse moves. That takes real current. The "
                    f"mouse moved for {move_min} minutes in the eight "
                    f"hours and its battery gave up {work_mouse} "
                    f"milliamp-hours, {work_moving} of them for those "
                    f"{move_min} minutes. That is more than twice what the "
                    "keyboard drew. The mouse's life follows the time it "
                    "spends moving. These are the twin's estimates."
                ),
                standard=(
                    "The same day for the mouse. One AA at 1.5 V feeds an "
                    "assumed boost converter to a 3 V rail, so the cell "
                    f"gives up {k} mAh per mAh delivered. The sensor "
                    "draws an estimated 1.8 mA while tracking. For "
                    f"{move_min} minutes of movement in eight hours the "
                    f"cell gave up {work_mouse} mAh, {work_moving} of it "
                    "for the movement: more than twice the keyboard's "
                    "day. Movement time sets the mouse's life."
                ),
                expert=(
                    f"Mouse day: {work_mouse} mAh at the cell, "
                    f"{work_moving} for {move_min} min of movement. Boost "
                    f"k = {k}. Estimates."
                ),
            ),
            camera=frame(*MOUSE_PATH),
            region_ids=list(MOUSE_PATH),
            layer_reveal=_DEVICES,
            trace_cursor=2,
            duration_ms=36_000,
        ),
        TourStep(
            id="asleep-is-cheap",
            title="Asleep is cheap",
            script=L(
                novice=(
                    "The first week is over, ending with a weekend in "
                    "which nobody touched the desk. Only the batteries and "
                    "the controllers are lit, because asleep that is all "
                    "that draws. Two whole days asleep cost the keyboard "
                    f"{weekend_kb} milliamp-hours, out of {week_kb} for "
                    f"the week. The mouse's week came to {week_mouse}. "
                    "Now think about a keyboard that does not get its "
                    "weekend, because something keeps it awake eight "
                    "hours on Saturday and Sunday too. On this twin's "
                    f"estimates its batteries would last {weekends_awake} "
                    f"months, not {kb_m}. Nobody typed a single extra key."
                ),
                standard=(
                    "Week one closes on two days asleep. Only the cells, "
                    "the converter and the controllers draw: the keyboard "
                    f"spent {weekend_kb} mAh on the weekend and {week_kb} "
                    f"mAh on the week, the mouse {week_mouse} mAh. Held "
                    "awake eight hours on the two weekend days as well, "
                    "with no extra typing, the keyboard would last "
                    f"{weekends_awake} months against {kb_m}, on the "
                    "twin's estimates."
                ),
                expert=(
                    f"Week {week_kb} / {week_mouse} mAh; weekend "
                    f"{weekend_kb}. Awake at weekends: {weekends_awake} vs "
                    f"{kb_m} months."
                ),
            ),
            camera=frame(*asleep),
            region_ids=asleep,
            layer_reveal=_DEVICES,
            trace_cursor=4,
            duration_ms=32_000,
        ),
        TourStep(
            id="the-mouse-runs-out-first",
            title="The mouse runs out first",
            script=L(
                novice=(
                    f"Month {mouse_m}. The mouse's battery is spent, and "
                    f"the keyboard's pair still has about {kb_at_mouse}% "
                    "left. On this desk the mouse moves only "
                    f"{move_min} minutes a day and it still falls just "
                    "short of Dell's 36 months. To reach 36 it would have "
                    f"to move no more than about {claim_min} minutes a "
                    "day. At two hours a day its battery would last about "
                    f"{two_hours} months. So the one figure on Dell's "
                    "page covers two devices that run down at different "
                    "speeds for different reasons. These months are the "
                    "twin's estimates."
                ),
                standard=(
                    f"Month {mouse_m}: the AA is spent with {kb_at_mouse}% "
                    "left in the keyboard's pair. On the twin's estimates "
                    "the mouse meets 36 months only below "
                    f"{claim_min} minutes of movement a day, and lasts "
                    f"{two_hours} months at two hours a day. One figure "
                    "from Dell, two devices with different bills."
                ),
                expert=(
                    f"AA spent at {mouse_m} months; keyboard at "
                    f"{kb_at_mouse}%. 36 needs < {claim_min} min/day. "
                    "Estimates."
                ),
            ),
            camera=frame("kb-cells", "mouse-cell", "mouse-boost"),
            region_ids=["kb-cells", "mouse-cell"],
            layer_reveal=_DEVICES,
            trace_cursor=7,
            duration_ms=30_000,
        ),
        TourStep(
            id="one-figure-two-devices",
            title="One figure, two devices",
            script=L(
                novice=(
                    f"Month {kb_m}, and the keyboard's batteries are spent "
                    "as well. Every keystroke typed in those three years "
                    f"took about {kb_keys_total} of the 1,100 "
                    "milliamp-hours. The hours awake took nearly all the "
                    "rest. On these estimates the keyboard meets Dell's 36 "
                    f"months as long as it is awake under about {claim_h} "
                    "hours on a working day, and the mouse as long as it "
                    f"moves under about {claim_min} minutes. Dell's 36 "
                    "months and the three batteries are Dell's. The "
                    "capacities, the currents and the desk are this "
                    "twin's estimates, and Dell does not publish the "
                    "usage its own figure assumes."
                ),
                standard=(
                    f"Month {kb_m}: the AAA pair is spent. Keystrokes took "
                    f"{kb_keys_total} of its 1,100 mAh. On the twin's "
                    f"estimates 36 months holds up to {claim_h} hours "
                    f"awake a working day for the keyboard and "
                    f"{claim_min} minutes of movement for the mouse. The "
                    "36 months and the cells are Dell's; Dell publishes "
                    "no usage model, capacity or current."
                ),
                expert=(
                    f"AAA pair spent at {kb_m} months. 36 holds to "
                    f"{claim_h} h awake, {claim_min} min moving. "
                    "Estimates; claim is Dell's."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_DESK,
            trace_cursor=8,
            duration_ms=28_000,
        ),
    ]

    return Tour(
        id="km555-tour",
        title="One desk: three cells and 36 months",
        intro=L(
            novice=(
                "A guided walk through a keyboard and mouse that run on "
                "throwaway batteries, narrated beat by beat. Sit back and "
                "watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk through one desk's cells, from the box to "
                "the month each runs out. Watch it play, or pause and "
                "explore; Resume tour brings the camera back."
            ),
            expert="Narrated charge trace. Pause to explore; resume restores framing.",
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
