"""One second in the life of one point of the screen: how much of it is spent turning.

A picture lasts 1,000 ms divided by the rate. If the point needs longer than
that to turn, the next picture arrives first, and the point never rests.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import EXTREME_BEST_MS, EXTREME_MS, FAST_MS, HZ, OFFICE_HZ, SECOND_MS, SUPER_FAST_MS
from .leveling import L

ACT_PHASE = "turn"
ACT_TITLE = "Give a point less time than it needs, then push it harder"
INTRO = L(
    novice="This monitor shows 240 new pictures every second. Each point of the screen is a tiny drop of liquid crystal that has to turn before the picture is right. Turning takes a few "
           "thousandths of a second, and so does a picture. Watch what happens when the drop is slower than the pictures.",
    standard="At 240 Hz the SE2726HGS has 4.17 ms for each picture. In its Fast setting a point needs 5 ms to turn, so the next picture always comes too soon. The quicker settings "
             "push harder and overshoot.",
    expert="FHD IPS, 240 Hz: 4.17 ms frame against 5 / 3 / 1 ms GtG. Fast can't settle; Extreme overshoots.")


def picture_ms(hz: float) -> float:
    return SECOND_MS / hz


def turning_ms(hz: float, needs_ms: float, changing: float = 1.0) -> float:
    """Milliseconds of one second a point spends turning, if this share of the pictures changes it."""
    return min(picture_ms(hz), needs_ms) * hz * changing


def reached(hz: float, needs_ms: float) -> float:
    """How far a point gets before the next picture, at an even speed."""
    return min(1.0, picture_ms(hz) / needs_ms)


def book(turning: float):
    turning = round(turning)
    return ledger("One second of one point", "ms", [("Still turning", turning), ("Settled", SECOND_MS - turning)], "One second", "arithmetic")


MENU = {"fast": FAST_MS, "super-fast": SUPER_FAST_MS, "extreme": EXTREME_MS}


def _step(label: str, when: str, hz: int, setting: str, needs: float, shadow: tuple[str, str], seam: tuple[str, str], prose: dict[str, str], hold: int = 3) -> dict:
    late = needs >= picture_ms(hz)
    got = reached(hz, needs)
    past = seam[1] == "warn"
    looks = [
        look("computer", f"{hz} a second", tone="second"),
        *[look(k, f"{needs:g} ms" if k == setting else f"{ms:g} ms", tone="on" if k == setting else "off") for k, ms in MENU.items()],
        look("point", f"{got:.0%} of the way" if got < 1 else "past its mark" if past else "all the way", tone="warn" if late or past else "good", fill=got),
        look("picture-time", f"needs {needs:g} of {picture_ms(hz):.3g} ms", tone="on", fill=min(1.0, needs / picture_ms(hz))),
        look("pictures", "none is ever finished" if late else f"all {hz} are finished", tone="warn" if late else "good", cells=[("warn" if late else "good", hz), ("off", HZ - hz)]),
        look("shadow", shadow[0], tone=shadow[1]), look("ball", tone="off" if hz == OFFICE_HZ else "on"), look("seam", seam[0], tone=seam[1]),
    ]
    lines = [line("computer", "point", tone="second", weight=hz / HZ * 0.6), line(setting, "point", tone="on", weight=0.2 + 0.3 * (1 - needs / FAST_MS)),
             line("point", "pictures", tone="warn" if late else "good", weight=0.5)]
    lit = ["computer", setting, "point", "picture-time", "pictures", *(["ball"] if hz != OFFICE_HZ else []), *(["shadow"] if shadow[1] == "warn" else []), *(["seam"] if past else [])]
    turning = turning_ms(hz, needs)
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(turning),
                readouts=[readout("a picture lasts", f"{picture_ms(hz):.3g} ms"), readout("a point needs", f"{needs:g} ms"),
                          readout("finished pictures", "0" if late else str(hz))])


def simulate() -> list[IdeaState]:
    none = ("none", "off")
    return number([
        step(L, SETUP, "One point, made enormous", dict(
            novice="A monitor's picture is made of about two million points. The tall box in the middle is one of them. Inside it is a drop of liquid crystal in front of a lamp. When the drop "
                   "turns, it lets more or less light through. To go from dark to light it has to turn all the way.",
            standard="The tall box is one of the screen's two million points: liquid crystal in front of a light that is always on. The crystal turns to let more or less of it through, "
                     "and turning takes time.",
            expert="One IPS subpixel over an always-on edge-lit backlight. Optical transition isn't instant."),
             when="looking closely", lit=["point", "backlight"], looks=[look("point", "turning", fill=0.5), look("backlight", "always on", tone="on")],
             lines=[line("backlight", "point", tone="on", weight=0.6)]),
        step(L, SETUP, "Pictures come on a clock", dict(
            novice="The computer sends a new picture 240 times a second. That leaves about four thousandths of a second for each one. The clock doesn't wait to see whether the points are "
                   "ready. When the time is up, the next picture begins.",
            standard="At 240 Hz a new picture comes every 4.17 ms, whether or not the points have finished the last one. The field on the right has a small square for each picture of one second.",
            expert="240 Hz, 4.17 ms a frame, no handshake with the panel's settling."),
             when="one second", lit=["computer", "picture-time", "pictures"],
             looks=[look("computer", "240 a second", tone="second"), look("picture-time", "4.17 ms each", tone="second"), look("pictures", "240 pictures", tone="second", cells=[("second", HZ)])]),
        _step("An office picture, 60 a second", "Monday morning", OFFICE_HZ, "fast", FAST_MS, none, none, dict(
            novice="First the monitor shows an office at 60 pictures a second, in its gentlest setting, called Fast. The point needs five thousandths of a second to turn and has almost "
                   "seventeen. It is finished early and then stands still. Every picture is complete.",
            standard="At 60 Hz a picture lasts 16.7 ms and a point turns in 5. Even if every picture changed it, the point would be settled for 700 ms of each second.",
            expert="60 Hz, Fast: 5 of 16.7 ms, 70% settled.")),
        _step("240 a second, and never finished", "Monday evening, a game", HZ, "fast", FAST_MS, ("long", "warn"), none, dict(
            novice="Now a game, at 240 pictures a second, with the same setting. The point still needs five thousandths, and it gets a little over four. It is five sixths of the way "
                   "there when the next picture sends it somewhere else. This happens 240 times a second. Not one picture is ever finished, and moving things pull a shadow behind them.",
            standard="The same setting at 240 Hz: a point needs 5 ms and gets 4.17. It comes about 83% of the way before the next picture sends it elsewhere. All 240 pictures are "
                     "shown and none of them is ever complete. The eye sees a shadow behind whatever moves.",
            expert="240 Hz, Fast: 5 ms GtG in a 4.17 ms frame, ~83% reached, 0 ms settled. Trailing."), hold=5),
        _step("Super Fast", "a turn of the knob", HZ, "super-fast", SUPER_FAST_MS, ("short", "warn"), none, dict(
            novice="In the menu there is a setting called Super Fast. It pushes the drop harder, and the turn takes three thousandths of a second. Now every picture is finished, just "
                   "before the next one comes. The shadow gets short.",
            standard="Super Fast pushes the crystal harder and turns it in 3 ms. Every picture is complete for the last 1.17 ms of its time, 280 ms in a second. The shadow is shorter.",
            expert="Super Fast: 3 ms, 28% settled. Mild overdrive.")),
        _step("Extreme", "the last setting", HZ, "extreme", EXTREME_MS, none, ("faint", "warn"), dict(
            novice="Extreme pushes harder still. The turn takes one thousandth of a second, and the pictures stand still for most of their time. But the drop is thrown so hard that it "
                   "swings past its mark and has to come back. Moving things may get a thin bright edge.",
            standard="Extreme turns a point in 1 ms and leaves it settled for 760 ms of a second. Dell's guide warns that it may cause minor visual artifacts. The crystal swings past its "
                     "mark, and a bright seam can appear on moving edges.",
            expert="Extreme: 1 ms, 76% settled. Overdrive overshoot, inverse ghosting possible.")),
        _step("The smallest number on Dell's page", "Extreme at its best", HZ, "extreme", EXTREME_BEST_MS, none, ("bright", "warn"), dict(
            novice="Dell's page also names half a thousandth of a second. That is the quickest change that Extreme ever makes, between two shades that suit it. Other changes take longer. It is also "
                   "the hardest push, so this is where the bright edge is worst. The shadow has been traded for a seam, and only your eye can say which one bothers you less.",
            standard="0.5 ms is the shortest time that Extreme reaches, and not what it usually needs. On paper the point rests for 880 ms of the second. It is also the hardest push, and the "
                     "seam may cost more than the last half millisecond gains.",
            expert="0.5 ms is Extreme's minimum GtG, not typical. 88% settled on paper, worst overshoot."), hold=4),
    ])


def _answer(hz: int, needs: float, changing: float):
    turning = turning_ms(hz, needs, changing)
    rest = SECOND_MS - round(turning)
    if not changing:
        return book(turning), "Nothing changes, so the point rests all the time, at every setting. This choice doesn't matter for a page of text.", "good"
    if needs >= picture_ms(hz):
        if changing == 1:
            return book(turning), f"The point needs {needs:g} ms and gets {picture_ms(hz):.3g}. It never rests, and no picture is finished.", "warn"
        return book(turning), f"The point needs {needs:g} ms and gets {picture_ms(hz):.3g}, so it isn't ready when a changed picture ends. It rests only where the next one is the same.", "warn"
    seam = " The push may leave a bright seam." if needs <= EXTREME_MS else ""
    return book(turning), f"The point is ready {picture_ms(hz) - needs:.3g} ms before the next picture, and rests for {rest} ms of the second.{seam}", "on" if seam else "good"


WHAT_IF = what_if(
    "Turn the knob yourself",
    L(novice="Choose how many pictures come in a second, the setting in the menu, and how much of what is shown is moving. Look for the rate at which Fast stops being fast enough.",
      standard="Choose the rate, the setting and how often a point changes. Look for the rate at which the 5 ms of Fast no longer fit into a picture.",
      expert="Frame time against GtG by overdrive setting. Fast breaks at 200 Hz."),
    [("rate", "Pictures a second", [(str(n), n) for n in (60, 100, 120, 144, 200, 240)], 5),
     ("setting", "Setting in the menu", [("Fast, 5 ms", FAST_MS), ("Super Fast, 3 ms", SUPER_FAST_MS), ("Extreme, 1 ms", EXTREME_MS), ("Extreme at its best, 0.5 ms", EXTREME_BEST_MS)], 0),
     ("change", "The point changes", [("never, a still page", 0.0), ("in every second picture", 0.5), ("in every picture", 1.0)], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Turning, and the setting that pushes it",
    second="Pictures as the computer sends them",
    good="Finished in time, and at rest",
    warn="Not finished in time, or past its mark",
    ledger={"Still turning": "on", "Settled": "good"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
