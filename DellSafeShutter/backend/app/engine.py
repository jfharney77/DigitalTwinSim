"""One working day in cells of five minutes: when the lens is covered, and when it is bare for nothing.

Each way of covering the lens is a rule that is applied to every cell of the day.
The ledger only counts the cells.
"""

from __future__ import annotations

from itertools import groupby

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CALL_MINUTES, CELL_MINUTES, DAY_MINUTES, DAY_STARTS, PROGRAM_MINUTES
from .leveling import L

ACT_PHASE = "shutter"
ACT_TITLE = "One day in front of a lens, five times"
CELLS = DAY_MINUTES // CELL_MINUTES
#: When the half hours of calls begin, in the order in which a longer day fills up; and when the other program wakes.
CALL_STARTS = (600, 780, 900, 660, 720, 630, 810, 930)
PROGRAM_STARTS = 14 * 60

INTRO = L(
    novice="Many people stick tape over the camera of their laptop, because nobody can see whether a bare lens is watching. Tape comes off for a call and is often forgotten. This laptop has a tiny shutter "
           "that moves by itself: open when a call begins, shut when it ends. Follow one working day and count the minutes in which the lens is bare for nothing.",
    standard="SafeShutter covers a laptop's camera by itself when no call is running. Nobody has to remember it. The same day is counted for a bare lens, for a slider moved by hand and for this shutter, "
             "and then for the two cases in which it doesn't do what one would like.",
    expert="Automated camera shutter driven by conferencing apps, with a hardware override on F9.")


def _cells(starts: int, minutes: int) -> range:
    first = (starts - DAY_STARTS) // CELL_MINUTES
    return range(first, first + minutes // CELL_MINUTES)


def call_cells(minutes: int) -> set[int]:
    """The cells of the day in which a call runs, half an hour at a time."""
    return {c for start in CALL_STARTS[:minutes // 30] for c in _cells(start, 30)}


def day(cover: str, calls: int = CALL_MINUTES, program: int = 0) -> list[str]:
    """What the lens is in each cell: ``covered``, ``call`` (bare in a call), ``nothing`` (bare for nothing) or ``black`` (covered in a call).

    ``program`` minutes are taken by a permitted program that runs no call.
    """
    busy, other = call_cells(calls), set(_cells(PROGRAM_STARTS, program))
    first = min(busy, default=CELLS)
    out = []
    for c in range(CELLS):
        if cover == "f9":
            out.append("black" if c in busy else "covered")
        elif c in busy:
            out.append("call")
        elif cover == "none" or (cover == "slider" and c >= first) or (cover == "safeshutter" and c in other):
            out.append("nothing")
        else:
            out.append("covered")
    return out


def minutes(cells: list[str]) -> tuple[int, int, int]:
    """Minutes covered, bare in a call and bare for nothing."""
    return tuple(CELL_MINUTES * sum(c in kinds for c in cells) for kinds in (("covered", "black"), ("call",), ("nothing",)))


def book(covered: int, in_call: int, nothing: int):
    return ledger("What the lens does all day", "minutes", [("Covered", covered), ("Bare in a call", in_call), ("Bare for nothing", nothing)], "The working day", "arithmetic")


_TONES = {"covered": "good", "call": "on", "nothing": "warn", "black": "second"}


def _strip(cells: list[str]) -> list:
    return [(_TONES[kind], len(list(run))) for kind, run in groupby(cells)]


def _step(label: str, when: str, cover: str, prose: dict[str, str], *, at: int, decided: str, shutter: str, lit: list[str], program: int = 0, looks=(), lines=(), hold: int = 3) -> dict:
    cells = day(cover, program=program)
    covered, in_call, nothing = minutes(cells)
    now = cells[(at - DAY_STARTS) // CELL_MINUTES]
    bare = now in ("call", "nothing")
    camera_on = now == "call" or (program > 0 and bare)
    black = CELL_MINUTES * cells.count("black")
    says = f"{black} minutes of black calls" if black else f"{covered} covered, {in_call} in calls, {nothing} for nothing"
    return step(L, ACT_PHASE, label, prose, when=when, lit=["lens", "shutter", "day", *lit], hold=hold, book=book(covered, in_call, nothing), lines=lines,
                looks=[look("lens", "bare" if bare else "covered", tone="warn" if now == "nothing" else "on" if bare else "good"),
                       look("shutter", shutter, tone="off" if cover == "none" else "warn" if now == "nothing" else "good"),
                       look("light", "on" if camera_on else "off", tone="on" if camera_on else "off"),
                       look("wasted", f"{nothing} minutes", tone="warn" if nothing else "good", fill=nothing / DAY_MINUTES),
                       look("day", says, tone="warn" if nothing else "second" if black else "good", cells=_strip(cells)), *looks],
                readouts=[readout("who decided", decided), readout("lens bare for nothing", f"{nothing} minutes")])


def simulate() -> list[IdeaState]:
    plain = day("none")
    return number([
        step(L, SETUP, "A lens, and a day with three calls", dict(
            novice="At the top is the upper edge of a laptop's screen, drawn very large. In it sits the camera's lens. Below is a working day, and each small cell is five minutes. The yellow parts are three "
                   "video calls of half an hour. For the rest of the day nobody needs the camera.",
            standard="The upper edge of a laptop's screen, very large, with the lens in it. The strip below is a day of eight hours in cells of five minutes. Three video calls, in yellow, take 90 of its 480 "
                     "minutes.",
            expert="Webcam bezel above, a 480 min day below in 5 min slots; 90 min of calls."),
             when="a Monday, 08:00", lit=["lens", "day"],
             looks=[look("lens", "a camera"), look("day", "three calls, 90 minutes", cells=[("on" if k == "on" else "off", n) for k, n in _strip(plain)])]),
        step(L, SETUP, "Who may move the shutter", dict(
            novice="In front of the lens sits a tiny shutter with a motor of its own. Two things can move it. A program that you have allowed to do so can open it and close it. And the key F9 in the top row "
                   "of the keyboard shuts it, whatever a program wants.",
            standard="The shutter in front of the lens moves by itself. Programs for video calls may move it once you have given permission. The key F9 has its own circuit and is above every program.",
            expert="Shutter actuated by permitted conferencing apps; F9 is a hardware override."),
             when="once, when the laptop is new", lit=["shutter", "permit", "call-program", "other-program", "f9", "lens"],
             looks=[look("shutter", "moves by itself", tone="good"), look("permit", "given once"), look("call-program", "may ask"), look("f9", "outranks all", tone="second"),
                    look("other-program", "may ask too"), look("stranger", "may not", tone="off")],
             lines=[line("call-program", "permit"), line("other-program", "permit"), line("permit", "shutter"), line("shutter", "lens", tone="good"), line("f9", "shutter", tone="second", weight=0.8)]),
        _step("A laptop with nothing over the lens", "14:30, no call is running", "none", dict(
            novice="First an ordinary laptop with no cover. The lens is bare from morning to evening. For the 90 minutes of calls that is what it is for. For the other 390 minutes it looks into the room for "
                   "nothing. The camera is probably off, but one has to take somebody's word for it.",
            standard="Without a cover the lens is bare for all 480 minutes, and for 390 of them nobody needs it. The small light is off, so the camera should be off as well. That is a promise, and not a thing "
                     "one can see.",
            expert="No cover: 390 of 480 min exposed without need. Trust rests on the LED and software."),
              at=870, decided="nobody", shutter="none", lit=["light", "wasted"]),
        _step("A slider, opened at ten and forgotten", "14:30, the same day", "slider", dict(
            novice="Now a small slider that is moved by hand. In the morning it is shut, and that is the green part. At ten a hand opens it for the first call. After the call nobody thinks of it again, and the lens "
                   "is bare until the evening: 270 minutes for nothing.",
            standard="A slider moved by hand. It is shut until the first call at ten, opened, and then forgotten. The lens is bare for the last six hours, and 270 minutes of those are for nothing.",
            expert="Manual slider, opened at first use and left: 120 min covered, 270 exposed idle."),
              at=870, decided="a hand, once", shutter="slid open", lit=["hand", "wasted"], looks=[look("hand", "forgot it", tone="warn")], lines=[line("hand", "shutter", tone="warn", moving=False)]),
        _step("SafeShutter, and the call is over", "15:30, the last call ends", "safeshutter", dict(
            novice="Now the laptop with the shutter that moves by itself. The last call ends. The program lets go of the camera, there is a small click, and the lens is covered. It was the same after the other "
                   "two calls. Bare for nothing: zero minutes. And nobody did anything for it.",
            standard="SafeShutter on the same day. When the program for calls lets go of the camera, the shutter closes with a click. The lens is bare for the 90 minutes of calls and for no other minute, and "
                     "nobody had to think of it.",
            expert="Automated: exposed only during the 90 min in session. Zero idle exposure, zero user action."),
              at=930, decided="the program for calls", shutter="shut", lit=["call-program", "permit", "click", "wasted"], hold=5, looks=[look("click", "heard", tone="good"), look("call-program", "call is over"), look("permit", "yes")],
              lines=[line("call-program", "permit"), line("permit", "shutter"), line("shutter", "lens", tone="good")]),
        _step("Another program wants the camera", "14:00, no call is running", "safeshutter", dict(
            novice="At two o'clock another program that has permission turns the camera on for five minutes, without any call. The shutter opens for it at once. The light goes on, so you can see it if you look. But "
                   "the shutter doesn't ask you. It does what a permitted program wants.",
            standard="A second program with permission takes the camera for five minutes, with no call. The shutter opens for it, because it can't tell a good reason from a bad one. The light is on, and that is "
                     "all the warning there is.",
            expert="Any permitted app opens it. The shutter enforces app state, not user intent; the LED is the only cue."),
              at=840, decided="another program", shutter="open", lit=["other-program", "permit", "light"], program=PROGRAM_MINUTES, hold=4, looks=[look("other-program", "wants it", tone="warn"), look("permit", "yes", tone="warn")],
              lines=[line("other-program", "permit", tone="warn"), line("permit", "shutter", tone="warn"), line("shutter", "lens", tone="warn")]),
        _step("F9 is pressed in the morning and forgotten", "10:05, the first call is running", "f9", dict(
            novice="The key F9 shuts the shutter, and no program can open it then. That is what to press if you want to be sure. But a key can be forgotten too. Here it was pressed at eight, and in all three calls, "
                   "in blue, the others see a black picture until somebody thinks of the key.",
            standard="With F9 pressed the lens stays covered for all 480 minutes, whatever a program wants. The price is that the 90 minutes of calls, in blue, show a black picture until somebody remembers the key.",
            expert="F9 latched: 480 min covered, 90 min of calls black. The override is absolute and just as forgettable."),
              at=605, decided="a hand, once", shutter="held shut", lit=["f9", "hand", "call-program"], hold=4,
              looks=[look("f9", "pressed", tone="second"), look("hand", "at eight", tone="second"), look("call-program", "gets black", tone="off"), look("permit", "doesn't count", tone="off")],
              lines=[line("hand", "f9", tone="second"), line("f9", "shutter", tone="second", weight=0.8), line("call-program", "permit", tone="off", moving=False)]),
    ])


def _answer(cover: str, calls: int, program: int):
    cells = day(cover, calls, program)
    covered, in_call, nothing = minutes(cells)
    black = CELL_MINUTES * cells.count("black")
    if black:
        said, tone = f"The lens is covered all day, and {black} minutes of calls are black for everybody else.", "second"
    elif cover == "f9":
        said, tone = "The lens is covered all day, and no call is running that would miss it.", "good"
    elif nothing:
        said, tone = f"The lens is bare for nothing during {nothing} of {DAY_MINUTES} minutes.", "warn"
    elif cover == "careful":
        said = "The lens is never bare for nothing, as long as a hand closes the slider after every call and never forgets." if calls else "Nobody opened the slider, so the lens is covered all day."
        tone = "good"
    else:
        said, tone = "The lens is bare in calls and at no other time, and nobody had to think of it." if calls else "No call, and the lens is covered all day.", "good"
    return book(covered, in_call, nothing), said, tone


WHAT_IF = what_if(
    "Your own day",
    L(novice="Choose how the lens is covered, how long you are in calls, and whether another permitted program uses the camera. Look for the way that brings the last number to zero without anybody thinking of it.",
      standard="Choose the cover, the minutes of calls and the minutes in which another permitted program uses the camera. A careful hand does as well as the shutter. It has to be careful every time.",
      expert="Cover type against call load and non-call camera use."),
    [("cover", "What covers the lens", [("Nothing", "none"), ("A slider, opened once and forgotten", "slider"), ("A slider, closed after every call", "careful"), ("SafeShutter", "safeshutter"),
                                        ("SafeShutter with F9 pressed", "f9")], 3),
     ("calls", "Minutes of calls", [(str(m), m) for m in (0, 30, 90, 180, 240)], 2),
     ("program", "Another permitted program uses the camera", [("Not at all", 0), ("5 minutes", 5), ("60 minutes", 60)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="In a call, or allowed to use the camera",
    second="The key F9, and calls that it turns black",
    good="Lens covered",
    warn="Lens bare for nothing, and what causes it",
    off="None, switched off or not allowed",
    ledger={"Covered": "good", "Bare in a call": "on", "Bare for nothing": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
