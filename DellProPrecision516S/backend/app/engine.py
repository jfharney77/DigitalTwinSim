"""Two 16-inch workstations on battery: 70 Wh against 96 Wh, and the smaller one lasts.

The ledger is the 16S's own 70 Wh, used and left. The bigger sister's battery is
drawn beside it with its own total.
"""

from __future__ import annotations

import math

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import AMD_MIN, AMD_SPEED, BIG_MIN, BIG_SPEED, BIG_WH, SCENE_MIN, SMALL_MIN, SMALL_SPEED, SMALL_WH
from .leveling import L

ACT_PHASE = "day"
ACT_TITLE = "Pull both chargers, and do the same office work"
INTRO = L(
    novice="Two work laptops of the same size are unplugged at the same second. One has the larger battery. The other has fewer hungry parts. Watch which one is still "
           "running at the end, and then watch what happens when somebody asks for a picture that takes a lot of computing.",
    standard="The Pro Precision 5 16S has 70 Wh and no graphics card. Its sister, the Pro Precision 7 16, has 96 Wh and an RTX PRO 3000. In the same office test the "
             "smaller battery lasted 13 hours longer. The evening's scene then takes it 2.7 times as long.",
    expert="70 Wh and iGPU against 96 Wh and an RTX PRO 3000: 24:43 against 11:43 in PCMark 10 Modern Office, and 0.37× the GPU render speed.")

HOURS = 25


def watts(wh: float, minutes: float) -> float:
    """The average draw that empties ``wh`` in ``minutes``."""
    return wh / (minutes / 60)


def used(wh: float, lasts: float, t: float) -> float:
    """Watt-hours gone after ``t`` minutes, to a tenth, for a battery that lasts ``lasts`` minutes."""
    return round(wh * min(t / lasts, 1), 1)


def left(wh: float, lasts: float, t: float) -> float:
    return round(wh - used(wh, lasts, t), 1)


def scene_minutes(big_minutes: float, speed: float) -> int:
    """How long a scene takes a laptop of this speed, if the 7 16 needs ``big_minutes``."""
    return round(big_minutes * BIG_SPEED / speed)


def clock(minutes: int) -> str:
    h, m = divmod(minutes, 60)
    return f"{h} h {m} min" if m else f"{h} h"


def book(gone: float, wh: float = SMALL_WH, title: str = "The 16S's battery"):
    return ledger(title, "Wh", [("Used", gone), ("Left", round(wh - gone, 1))], "What the battery held", "arithmetic")


#: What the 16S does not have, dashed on every step.
_ABSENT = [look("small-card", tone="off"), look("small-second", tone="off")]
_BIG_PARTS = ("big-screen", "big-cpu", "big-card", "big-first", "big-second")


def _step(label: str, when: str, t: int, prose: dict[str, str], said: bool = False, hold: int = 3) -> dict:
    small, big = left(SMALL_WH, SMALL_MIN, t), left(BIG_WH, BIG_MIN, t)
    a, b = (math.ceil(min(t, lasts) / 60) for lasts in (SMALL_MIN, BIG_MIN))
    running = t < BIG_MIN
    looks = [
        look("clock", clock(t), cells=[("on", a), ("off", HOURS - a), ("second", b), ("off", HOURS - b)]),
        look("small-battery", f"{small:g} Wh left" if small else "empty", tone="on" if small else "off", fill=small / SMALL_WH),
        look("big-battery", f"{big:g} Wh left" if big else "empty", tone="second" if big else "off", fill=big / BIG_WH),
        *_ABSENT, *(look(r, tone="second" if running else "off") for r in _BIG_PARTS),
        *([] if small else [look(r, tone="off") for r in ("small-screen", "small-cpu", "small-first")]),
    ]
    w, v = watts(SMALL_WH, SMALL_MIN), watts(BIG_WH, BIG_MIN)
    lines = [line("small-battery", "small-laptop", f"{w:.1f} W" if said else "", tone="on", weight=w / v)] if small else []
    if running:
        lines.append(line("big-battery", "big-laptop", tone="second", weight=1))
    lit = ["clock", "small-battery", "big-battery", *(["small-screen", "small-cpu", "small-first"] if small else []), *(_BIG_PARTS if running else [])]
    marks = [readout("16S has left", f"{small:g} of {SMALL_WH} Wh"), readout("7 16 has left", f"{big:g} of {BIG_WH} Wh")]
    if said:
        marks += [readout("16S draws", f"{w:.2f} W on average"), readout("7 16 drew", f"{v:.2f} W on average")]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(used(SMALL_WH, SMALL_MIN, t)), readouts=marks)


_SLOW = scene_minutes(SCENE_MIN, SMALL_SPEED)


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Two laptops of the same size", dict(
            novice="Both are workstations: laptops for engineers and designers, with 16-inch screens. The top one is the subject here, the Pro Precision 5 16S. The lower "
                   "one is its bigger sister, the Pro Precision 7 16. The two blocks at the left are their batteries, drawn to scale.",
            standard="Two 16-inch workstations, drawn as blocks. On top the Pro Precision 5 16S with 70 Wh, below it the Pro Precision 7 16 with 96 Wh. The batteries at "
                     "the left are drawn to scale.",
            expert="Pro Precision 5 16S, 70 Wh, over Pro Precision 7 16, 96 Wh."),
             when="Monday, 07:30", lit=["small-laptop", "big-laptop", "small-battery", "big-battery"],
             looks=[look("small-battery", "70 Wh", fill=1), look("big-battery", "96 Wh", tone="second", fill=1), *_ABSENT]),
        step(L, SETUP, "What only one of them has", dict(
            novice="The lower laptop has a separate chip for drawing, called a graphics card, a very fine and fast screen, and two drives. In the top laptop two of those "
                   "places are drawn with a dotted edge, because there is nothing in them. Its processor does the drawing as a side job, and its screen is simpler.",
            standard="The 7 16 carries an RTX PRO 3000 graphics card, a 4K OLED screen that can show 120 pictures a second, and two drives. The 16S was tested with one "
                     "drive and a plainer screen, and its graphics are inside the processor. Dotted blocks are parts it doesn't have.",
            expert="7 16: RTX PRO 3000, 4K 120 Hz tandem OLED, 2 × Gen5 SSD. 16S: Arc Pro B390 iGPU, QHD+ IPS, one SSD."),
             when="Monday, 07:45", lit=["small-screen", "small-cpu", "small-first", *_BIG_PARTS],
             looks=[*(look(r, tone="second") for r in _BIG_PARTS), *(look(r) for r in ("small-screen", "small-cpu", "small-first")), *_ABSENT]),
        _step("Both chargers are pulled", "Monday, 08:00", 0, dict(
            novice="A test program starts on both. It writes, scrolls and calculates like somebody in an office, over and over, until the battery gives up. The squares at the "
                   "top will count the hours: yellow for the 16S, blue for the 7 16.",
            standard="The same office test starts on both: PCMark 10 Modern Office, Balanced mode, screens at 50%. Each square at the top is an hour begun, yellow for "
                     "the 16S and blue for the 7 16.",
            expert="PCMark 10 Modern Office, Balanced, 50% brightness. t = 0.")),
        _step("After four hours", "Monday, noon", 240, dict(
            novice="The larger battery has already given away a third of what it held. The smaller one has lost about a sixth.",
            standard="The 7 16 has used 32.8 of its 96 Wh. The 16S has used 11.3 of its 70. The twin assumes that both draw evenly, since only the totals were published.",
            expert="32.8 of 96 Wh against 11.3 of 70, assuming constant draw.")),
        _step("After eight hours", "Monday, 16:00", 480, dict(
            novice="Now the larger battery holds less than the smaller one. The head start of 26 watt-hours is used up, and the working day is just ending.",
            standard="The 7 16 has 30.5 Wh left and the 16S 47.3. The bigger battery is now the emptier one.",
            expert="30.5 Wh against 47.3: the lead has reversed.")),
        _step("The bigger battery is empty first", "Monday, 19:43", BIG_MIN, dict(
            novice="After 11 hours and 43 minutes the lower laptop goes dark. The top one still has more than half of its battery. On average it has been using less than three "
                   "watts, about as much as a small night light. The other one was using more than eight.",
            standard="The 7 16 stops after 11 hours 43 minutes. The 16S still holds 36.8 of its 70 Wh. It draws 2.83 W on average, and the 7 16 drew 8.19 W, 2.9 times as "
                     "much. A part that isn't there draws nothing, even while it would only be waiting.",
            expert="7 16 out at 11:43. 16S at 53%. 2.83 W against 8.19 W mean, 2.9×."), said=True, hold=5),
        _step("The small one stops too", "Tuesday, 08:43", SMALL_MIN, dict(
            novice="The 16S runs through the night and stops the next morning, 13 hours after the other. Be careful with the reason, though. The same 16S is also sold with a "
                   "processor from AMD. It has no graphics card either, and it stopped after 15 hours. So a good part of the saving comes from this particular processor.",
            standard="The 16S stops after 24 hours 43 minutes. The missing parts are only a share of the reason: the same laptop with an AMD processor, also without a "
                     "graphics card, stopped after 15 hours 5 minutes. Nobody has measured how the rest divides between card, screen and second drive.",
            expert="16S out at 24:43. The AMD 16S, also iGPU only, managed 15:05, so the SoC matters as much as the missing dGPU. No published split."), said=True, hold=4),
        step(L, ACT_PHASE, "Next day, a scene has to be drawn", dict(
            novice="Both are plugged in again. A customer wants a finished picture of a building, and that takes a lot of computing. The lower laptop's graphics card is done in "
                   "ten minutes. The top one is then about a third of the way and needs 17 minutes more. This is what the missing card was for.",
            standard="On the mains, a 3D scene that the 7 16 draws in 10 minutes takes the tested 16S 27. After ten minutes it is 37% of the way. The 16S in Dell's United "
                     "States shop has smaller graphics than the tested one, so expect it to wait longer still.",
            expert="Blender GPU: 572.84 against 1,555.53 samples/min, 2.7×. SKUs without the B390 will be slower again."),
             when="Tuesday, on the mains", lit=["small-cpu", "big-card", "small-scene", "big-scene"], hold=4, book=book(used(SMALL_WH, SMALL_MIN, SMALL_MIN)),
             looks=[look("small-scene", f"{_SLOW - SCENE_MIN} min to go", tone="warn", fill=SCENE_MIN / _SLOW), look("big-scene", "done", tone="good", fill=1),
                    look("small-battery", "plugged in", tone="off"), look("big-battery", "plugged in", tone="off"),
                    look("small-cpu"), look("big-card", tone="second"), *_ABSENT],
             lines=[line("small-laptop", "small-scene", tone="on", weight=SCENE_MIN / _SLOW), line("big-laptop", "big-scene", tone="second", weight=1)],
             readouts=[readout("The 7 16 needs", f"{SCENE_MIN} min"), readout("The 16S needs", f"{_SLOW} min")]),
    ])


#: What the panel offers: battery, measured minutes, graphics speed.
LAPTOPS = {
    "16S, Intel": (SMALL_WH, SMALL_MIN, SMALL_SPEED),
    "16S, AMD": (SMALL_WH, AMD_MIN, AMD_SPEED),
    "7 16 with a graphics card": (BIG_WH, BIG_MIN, BIG_SPEED),
}


def _answer(name: str, hours: int, scene: int):
    wh, lasts, speed = LAPTOPS[name]
    t = hours * 60
    gone = used(wh, lasts, t)
    if t < lasts:
        said, tone = f"The battery lasts, with {round(wh - gone, 1):g} of {wh} Wh to spare", "good"
    else:
        said, tone = f"The laptop goes dark after {clock(lasts)}, {clock(t - lasts)} too early", "warn"
    if scene:
        said += f". Back on the mains, the scene takes {scene_minutes(scene, speed)} minutes."
    else:
        said += "."
    return book(gone, wh, "The chosen laptop's battery"), said, tone


WHAT_IF = what_if(
    "Your day, and your scene",
    L(novice="Choose a laptop, how long you work away from a socket, and how large the picture is that you have to draw afterwards. Look for the longest day on which the "
             "laptop with the graphics card is still the better one.",
      standard="Choose the laptop, the hours of office work without a socket, and the scene afterwards. Up to 11 hours the 7 16 gets through the day and draws faster. "
               "From 12 hours on it doesn't get through.",
      expert="Runtime against render time. The 7 16 wins on both counts up to 11 h; past that it is dark."),
    [("laptop", "Laptop", [(n, n) for n in LAPTOPS], 0),
     ("hours", "Office work without a socket", [(f"{h} hours", h) for h in (4, 8, 11, 12, 15, 16, 20, 24, 25)], 3),
     ("scene", "A scene the 7 16 draws in", [("no scene", 0), ("10 minutes", 10), ("60 minutes", 60)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The 16S, and what its battery still holds",
    second="The 7 16, and what its battery still holds",
    good="The scene is done",
    warn="The scene isn't done yet",
    off="Empty, plugged in, or not there",
    ledger={"Used": "rest", "Left": "on"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
