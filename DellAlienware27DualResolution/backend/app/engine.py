"""One panel of 8.3 million dots, and how many of them carry something of their own.

Three things follow from the mode and the game: how many dots repeat a neighbour,
how many new pictures arrive in a second, and how many dots are drawn for that.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import PANEL, PICTURE, PROCESSOR_MS, TOP_HZ
from .leveling import L

ACT_PHASE = "switch"
ACT_TITLE = "Hold the joystick, and count the dots"
INTRO = L(
    novice="A screen is made of tiny dots. This one has over eight million of them and shows up to 180 pictures a second. Hold a small stick under it for two seconds and it becomes another screen: a quarter of the "
           "dots, twice the pictures. Watch where the other dots go, and which part of the computer has less to do.",
    standard="The AW2725QF is a 4K monitor at up to 180 Hz and a 1080p monitor at up to 360 Hz. In the fast mode each dot of the picture covers four of the panel's. The graphics card draws half as much a second. "
             "The processor gets half the time for each picture.",
    expert="Dual-mode panel: 2160p180 or 1080p360 by pixel doubling. Half the pixel rate, half the CPU frame budget.")

FOUR_K, FAST = "4k", "1080p"
DOTS = PANEL[0] * PANEL[1]
#: The magnified patch of the panel, dots each way, and the fields of the time strip.
PATCH = 8
FIELDS = 36
FIELD_HZ = FIELDS * 10


def dots(mode: str) -> tuple[int, int]:
    """Dots of the panel that carry something of their own, and those that repeat a neighbour."""
    own = PICTURE[mode][0] * PICTURE[mode][1]
    return own, DOTS - own


def pictures(top_hz: int, processor_ms: float = 0) -> int:
    """New pictures a second: what the screen can show, or what the processor can prepare."""
    return min(top_hz, int(1000 / processor_ms)) if processor_ms else top_hz


def drawn(mode: str, rate: int) -> int:
    """Dots the graphics card draws in a second."""
    return dots(mode)[0] * rate


def second_picture(mode: str) -> bool:
    """A second computer's picture beside the first works in 4K only."""
    return mode == FOUR_K


def book(mode: str):
    own, repeated = dots(mode)
    return ledger("The dots of the panel", "dots", [("Carry something of their own", own), ("Repeat a neighbour", repeated)], "Dots on the panel", "arithmetic")


def patch(mode: str) -> list[tuple[str, int]]:
    """The magnified corner: yellow for a dot of the picture, blue for one that repeats it."""
    each = PANEL[0] // PICTURE[mode][0]
    return [("on" if r % each == 0 and c % each == 0 else "second", 1) for r in range(PATCH) for c in range(PATCH)]


def tenth(rate: int) -> list[tuple[str, int]]:
    """A tenth of a second in 36 fields: green where a new picture starts, dark where the last one stays."""
    return [("good" if i * rate // FIELD_HZ != (i - 1) * rate // FIELD_HZ else "off", 1) for i in range(FIELDS)]


FULL = drawn(FOUR_K, TOP_HZ[FOUR_K][1])


def _ms(rate: int) -> str:
    return f"{1000 / rate:.1f} ms"


def _millions(n: int) -> str:
    return f"{n / 1e6:,.0f} M"


def _step(label: str, when: str, mode: str, top_hz: int, prose: dict[str, str], *, processor_ms: float = 0, held: bool = False, second: bool = False, hold: int = 4) -> dict:
    rate = pictures(top_hz, processor_ms)
    limited = rate < top_hz
    load = drawn(mode, rate)
    looks = [
        look("processor", f"needs {processor_ms:g} ms" if limited else f"has {_ms(rate)}", tone="warn" if limited else "on"),
        look("graphics", f"{_millions(load)} dots a second", tone="on", fill=load / FULL),
        look("panel", "4 dots act as 1" if mode == FAST else "each dot its own", tone="second" if mode == FAST else "on", cells=patch(mode)),
        look("eyes", f"{rate} a second", tone="good"),
        look("joystick", "held 2 seconds" if held else ("4K" if mode == FOUR_K else "1080p"), tone="on" if held else "off"),
        look("overclock", f"up to {TOP_HZ[mode][1]} Hz", tone="on" if top_hz == TOP_HZ[mode][1] and not held else "off"),
        look("second-computer", "beside the first" if second else ("possible" if second_picture(mode) else "refused"), tone="second" if second else "off"),
        look("tenth", f"{rate // 10} new pictures, each stays {_ms(rate)}", tone="warn" if limited else "good", cells=tenth(rate)),
    ]
    lines = [line("processor", "graphics", tone="warn" if limited else "on", weight=0.3), line("graphics", "panel", tone="on", weight=load / FULL), line("panel", "eyes", tone="good", weight=0.3)]
    if held:
        lines.append(line("joystick", "panel", tone="on", weight=0.2))
    if second:
        lines.append(line("second-computer", "panel", tone="second", weight=0.2))
    return step(L, ACT_PHASE, label, prose, when=when, hold=hold, looks=looks, lines=lines, book=book(mode),
                lit=["processor", "graphics", "panel", "eyes", "tenth", *(["joystick"] if held else []), *(["second-computer"] if second else [])],
                readouts=[readout("new pictures a second", str(rate)), readout("each stays", _ms(rate)), readout("dots drawn a second", _millions(load))])


def simulate() -> list[IdeaState]:
    slow, fast = TOP_HZ[FOUR_K][1], TOP_HZ[FAST][1]
    return number([
        step(L, SETUP, "Dots and pictures", dict(
            novice="A screen shows still pictures, one after the other, so fast that they look like movement. Each is made of dots. Two numbers describe a screen: how many dots it has, and how many pictures it shows "
                   "in a second. The second number is called hertz, written Hz.",
            standard="A monitor is described by two numbers: the dots of a picture and the pictures in a second. This panel has 3840 by 2160 dots, called 4K, 0.16 mm apart.",
            expert="27-inch IPS, 3840 × 2160, 163 ppi."),
             when="on the desk", lit=["panel", "eyes", "tenth"], looks=[look("panel", "8 by 8 dots", tone="on", cells=[("on", PATCH * PATCH)])]),
        step(L, SETUP, "Who makes a picture", dict(
            novice="Two parts of the computer work on every picture of a game. The processor works out what happens: who runs where, what was hit. The graphics card then colours in the dots. The first job is the same for a "
                   "small and a large picture. The second grows with every dot.",
            standard="For each picture the processor works out what happens in the game, and the graphics card draws the dots. The drawing grows with the number of dots. The processor's part doesn't.",
            expert="CPU: simulation and draw calls, independent of resolution. GPU: scales with pixels."),
             when="before the game", lit=["processor", "graphics"], looks=[look("processor", "what happens", tone="on"), look("graphics", "how it looks", tone="on")],
             lines=[line("processor", "graphics", tone="on", weight=0.3)]),
        _step("A beautiful game in 4K", "Sunday evening", FOUR_K, slow, dict(
            novice="A slow, beautiful game. Every dot of the panel shows something of its own, drawn in yellow, and 180 pictures arrive in a second. For that the graphics card has to colour almost one and a half thousand "
                   "million dots each second.",
            standard="4K at 180 Hz, with the overclock setting on. All 8,294,400 dots carry something of their own, each picture stays 5.6 ms, and the graphics card draws 1,493 million dots a second.",
            expert="2160p180: 1,493 Mpx/s, 5.6 ms frames.")),
        _step("Four dots become one", "Monday, 20:00", FAST, slow, dict(
            novice="The game is closed and the stick under the screen held for two seconds. No dot goes dark. But the picture now has a quarter as many dots, and each covers a square of four on the panel. Yellow dots are the "
                   "picture's own, blue ones repeat the yellow one beside them. The number of pictures is still the same here, to show one change at a time.",
            standard="Close the game and hold the joystick for two seconds. The picture shrinks to 1920 by 1080 dots, and each covers a square of four on the panel: one carries it, three repeat it. The rate is "
                     "still 180 here, to show one change at a time. A computer may go straight to the higher one.",
            expert="1080p on a 2160p panel by pixel doubling: 2.07 M unique, 6.22 M repeated. Shown at 180 Hz first."), held=True),
        _step("Twice the pictures", "Monday, 20:01", FAST, fast, dict(
            novice="Now the pictures: 360 a second, twice as many. Every field of the strip below has a new one. The graphics card has half as much to colour as on Sunday, because a quarter of the dots, twice as often, is a "
                   "half. A shot is seen a little sooner, and movement looks smoother. Each picture lasts only 2.8 thousandths of a second, about as long as a dot needs to change its colour.",
            standard="The rate goes to 360 Hz and each picture stays 2.8 ms. A quarter of the dots twice as often is half the drawing: 746 million a second in place of 1,493. A review measured 3 ms for a dot to change, so at "
                     "this speed some are not quite finished.",
            expert="1080p360: 746 Mpx/s, half of 2160p180. 2.8 ms frames against about 3 ms measured response."), hold=6),
        _step("The processor can't keep up", "Monday, 21:00", FAST, fast, dict(
            novice="Another game, with a hundred players on one map. Its processor needs 4 thousandths of a second to work out each picture, whatever its size. That makes 250 a second and no more. The dark fields are chances for a "
                   "new picture that nobody used. A faster graphics card would not help, and neither would a faster screen.",
            standard="In this game the processor needs 4 ms for each picture, and fewer dots don't shorten that. It prepares 250 a second, so 11 of 36 chances in the strip go unused. A faster graphics card would change "
                     "nothing.",
            expert="CPU-bound at 4 ms: 250 fps of 360. Resolution doesn't relieve it."), processor_ms=PROCESSOR_MS),
        _step("Back to 4K for work", "Tuesday morning", FOUR_K, slow, dict(
            novice="On Tuesday the screen is for work. The stick is held again, and every dot is its own once more, so letters are sharp. The picture of a second computer can stand beside the first. In the fast mode the monitor "
                   "refuses that.",
            standard="Back to 4K, where text is sharp at 163 dots to the inch. A second computer's picture can stand beside the first, which the monitor allows in 4K only.",
            expert="2160p for desktop work; PbP and PiP are 4K only."), second=True),
    ])


def _answer(mode: str, boosted: bool, processor_ms: float):
    top = TOP_HZ[mode][boosted]
    rate = pictures(top, processor_ms)
    rest = f"{_millions(drawn(mode, rate))} dots drawn a second."
    if rate < top:
        return book(mode), f"{rate} new pictures a second out of {top}. The processor is the limit, and a faster graphics card would not help. {rest}", "warn"
    spare = 1000 / top - processor_ms
    return book(mode), f"{rate} new pictures a second, as many as the screen shows. The processor has {spare:.1f} ms to spare on each. {rest}", "good"


WHAT_IF = what_if(
    "Your game, your setting",
    L(novice="Choose the mode, the setting for a little more speed, and how long the processor needs for one picture. Look for games in which the fast mode brings nothing at all.",
      standard="Choose the mode, the overclock setting and the processor's time for a picture. From 6 ms on, both modes show the same number of pictures.",
      expert="Mode × overclock × CPU frame time. The crossover is at 1000 / 180 = 5.6 ms."),
    [("mode", "The mode", [("4K", FOUR_K), ("1080p, fast", FAST)], 1),
     ("overclock", "Overclock setting", [("Off, as delivered", False), ("At its highest", True)], 1),
     ("processor", "The processor needs", [(f"{ms:g} ms", ms) for ms in (2, 2.5, 3, 4, 5, 6, 8)], 3)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="A dot of its own, or a part at work",
    second="A dot that repeats its neighbour",
    good="A new picture for your eyes",
    warn="Too slow to keep up",
    ledger={"Carry something of their own": "on", "Repeat a neighbour": "second"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
