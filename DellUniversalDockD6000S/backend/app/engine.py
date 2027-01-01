"""One 4K screen for one second: which of its points a USB dock has to be sent.

A driver on the laptop looks for what has changed since the last picture and sends
only that. The ledger splits 497.7 million points into sent and not sent.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BITS, CABLE_GBPS, FILM_PER_SECOND, FILM_POINTS, PER_SECOND, POINTS, STROKE_POINTS, STROKES_PER_SECOND, THIRD_PER_SECOND
from .leveling import L

ACT_PHASE = "patches"
ACT_TITLE = "Send only what moved, and see when that is everything"
INTRO = L(
    novice="This box puts up to three screens on a laptop through an ordinary USB plug, the kind a memory stick goes into. Such a plug was never meant for pictures. The trick is that a small "
           "program on the laptop sends only the parts of the picture that have changed. Watch how little that is when you type, and how much when everything moves.",
    standard="The D6000S gets no picture from the graphics chip. A driver on the laptop compares each picture with the last, squeezes what has changed and sends it over USB as data. "
             "Typing costs nearly nothing. Scrolling a whole 4K page costs more than the cable can carry unsqueezed.",
    expert="DisplayLink dock: dirty-region updates over 5 Gb/s USB, CPU-encoded, framebuffer in the dock.")

#: The drawn picture: 24 by 8 cells.
COLUMNS, ROWS = 24, 8
CELLS = COLUMNS * ROWS

#: What is happening on a screen: points that change in a second, at so many pictures a second.
STILL, TYPING, FILM, BIG_FILM, SCROLL = "still", "typing", "film", "big-film", "scroll"


def changed(doing: str, per_second: int = PER_SECOND) -> int:
    """Points of one 4K screen that change in one second."""
    return {STILL: 0, TYPING: STROKES_PER_SECOND * STROKE_POINTS, FILM: FILM_PER_SECOND * FILM_POINTS, BIG_FILM: FILM_PER_SECOND * POINTS,
            SCROLL: per_second * POINTS}[doing]


def gbps(points: int) -> float:
    """What these points would need in a second if nothing squeezed them."""
    return points * BITS / 1e9


def on_the_cable(points: int) -> float:
    """What can go over the cable at most: the squeezing has to make the rest fit."""
    return min(gbps(points), CABLE_GBPS)


def millions(points: int) -> float:
    return round(points / 1e6, 1)


def book(sent: int, total: int):
    whole, part = millions(total), millions(sent)
    return ledger("The points of one second", "million points", [("Sent to the dock", part), ("Not sent", round(whole - part, 1))],
                  "Every point the screens show", "arithmetic")


def _picture(doing: str, rest: str = "second") -> list[tuple[str, int]]:
    """The cells in which something changed, in yellow."""
    if doing == SCROLL or doing == BIG_FILM:
        return [("on", CELLS)]
    if doing == TYPING:
        return [(rest, COLUMNS * 4 + 9), ("on", 1), (rest, CELLS - COLUMNS * 4 - 10)]
    if doing == FILM:
        half = COLUMNS // 2
        return [(rest, half), ("on", half)] * (ROWS // 2) + [(rest, CELLS // 2)]
    return [(rest, CELLS)]


def _step(label: str, when: str, doing: str, prose: dict[str, str], *, shows: str, work: str, screen: str, driver: bool = True, hold: int = 3) -> dict:
    sent = changed(doing) if driver else 0
    need = gbps(sent)
    share = need / CABLE_GBPS
    over = need > CABLE_GBPS
    looks = [
        look("picture", shows, tone="on" if sent else "second", cells=_picture(doing)),
        look("driver", "running" if driver else "not there", tone="good" if driver else "warn"),
        look("cpu", work, tone="warn" if over else ("on" if sent else "off")),
        look("need", "none" if not sent else f"{need:.1f} Gb/s" if need >= 0.1 else f"{need:.2f} Gb/s", tone="warn" if over else ("on" if sent else "off"), fill=min(share, 1)),
        look("copy", "patched" if sent else ("kept" if driver else "empty"), tone=("on" if sent else "second") if driver else "warn", cells=_picture(doing) if driver else [("off", CELLS)]),
        look("chip", "sets them in" if sent else ("repeats it" if driver else "waits"), tone="on" if sent else ("second" if driver else "off")),
        look("screen-1", screen, tone=("warn" if over else "good") if driver else "warn"),
        look("screen-2", "still" if driver else "black", tone="good" if driver else "warn"),
        look("screen-3", "still" if driver else "black", tone="good" if driver else "warn"),
    ]
    lines = []
    tone = "warn" if over else "on"
    weight = max(0.06, min(share, 1))
    if sent:
        lines += [line("picture", "driver", tone=tone, weight=weight), line("driver", "cpu", tone=tone, weight=weight), line("cpu", "usb", tone=tone, weight=weight),
                  line("usb", "chip", "squeezed to fit" if over else "patches", tone=tone, weight=weight), line("chip", "copy", tone=tone, weight=weight)]
    if driver:
        lines += [line("copy", f"screen-{i}", tone="second", weight=0.25) for i in (1, 2, 3)]
    lit = ["picture", "driver", "need", "copy", "screen-1", *(["cpu", "usb", "chip"] if sent else []), "screen-2", "screen-3"]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(sent, changed(SCROLL)),
                readouts=[readout("points that changed", f"{millions(sent):,} million a second"), readout("before squeezing", f"{need:.2f} Gb/s, and the cable carries {CABLE_GBPS}")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A screen without the graphics chip", dict(
            novice="Every laptop has a graphics chip that makes the picture. Usually a dock needs a special socket that lets this chip out. This dock doesn't. It is plugged into any USB socket, "
                   "even the old wide one, and the graphics chip never learns that there are more screens.",
            standard="Most docks pass on the picture that the graphics chip makes, and need a socket that lets it out. This one takes any USB socket, USB-C or the old USB-A, so the graphics chip has "
                     "no line to the outside here.",
            expert="No DP Alt Mode: plain USB data, so the GPU has no display output in play."),
             when="plugged in", lit=["gpu", "usb", "chip"], looks=[look("gpu", "no way out", tone="off"), look("usb", "any USB", tone="on"), look("chip", "found", tone="on")],
             lines=[line("usb", "chip", "a USB cable", weight=0.3)]),
        step(L, SETUP, "The dock is given one whole picture", dict(
            novice="A small program, the driver, now pretends to be a second graphics card. It sends one whole picture, once. The dock puts it into a memory of its own, in blue, and shows it on "
                   "the screens sixty times a second, all by itself.",
            standard="The driver on the laptop plays the part of a graphics card. It sends each screen's picture whole, once. The dock keeps a copy and repeats it to the screens by itself, "
                     "whether anything new comes or not.",
            expert="Virtual GPU sends a full frame; the dock scans out from its own framebuffer."),
             when="two seconds later", lit=["driver", "copy", "chip", "screen-1", "screen-2", "screen-3"],
             looks=[look("picture", "a page", tone="second", cells=[("second", CELLS)]), look("driver", "running", tone="good"), look("copy", "kept", tone="second", cells=[("second", CELLS)]),
                    look("screen-1", "shown", tone="good"), look("screen-2", "shown", tone="good"), look("screen-3", "shown", tone="good")],
             lines=[line("copy", f"screen-{i}", tone="second", weight=0.25) for i in (1, 2, 3)]),
        _step("A finished page, and nothing moves", "09:00", STILL, dict(
            novice="You are reading. Nothing on the screen moves, so nothing is sent. The cable is quiet and the processor has no work with it. The dock goes on showing the picture it has.",
            standard="Nothing changes, so nothing is sent, however many screens are plugged in. The dock repeats its copy.",
            expert="Static desktop: zero updates, scan-out from the dock."), shows="you read", work="idle", screen="still"),
        _step("Somebody types", "09:05", TYPING, dict(
            novice="Now you type. Each letter repaints a small patch, five of them in a second. The driver finds the patch, squeezes it and sends it, and the dock sets it into its copy. Half a "
                   "million points out of nearly five hundred million. The rest is there already.",
            standard="Each stroke repaints a small patch. The driver sends those, and the dock sets them into its copy: 0.5 of 497.7 million points, one in a thousand. Office work is mostly this.",
            expert="Dirty regions only: 0.5 of 497.7 Mpx/s, 0.012 Gb/s raw."), shows="you type", work="a little", screen="a new letter", hold=5),
        _step("A film in a quarter of the screen", "12:30", FILM, dict(
            novice="At lunch a film runs in one corner. That corner changes 24 times a second, and everything in it has to be squeezed and sent. It is a hundred times as much as typing, and "
                   "still only a tenth of the screen's points.",
            standard="A film in a quarter of the screen changes 49.8 million points a second: 1.2 Gb/s before squeezing. The cable has room, and the processor has steady work.",
            expert="FHD at 24 fps: 49.8 Mpx/s, 1.2 Gb/s raw."), shows="a film", work="steady work", screen="plays"),
        _step("A long page is scrolled fast", "14:00", SCROLL, dict(
            novice="Now somebody scrolls fast through a long page. Every point is new in every picture. Unsqueezed that would be more than twice what the cable can carry. The processor has to "
                   "squeeze all of it, beside its own work. If it can't keep up, the picture stutters.",
            standard="Every point is new, 60 times a second: 11.9 Gb/s, and the cable carries 5. The processor has to squeeze it all to less than half, beside its own work. If it can't, the "
                     "picture stutters. This is the price.",
            expert="Full-frame motion: 11.9 Gb/s raw into 5. At least 2.4:1, on the CPU, or it stutters."), shows="all new", work="hard at it", screen="may stutter", hold=4),
        _step("The laptop starts again", "17:45", STILL, dict(
            novice="The laptop starts again, and you want to reach its settings before Windows comes up. The driver isn't running yet. Without it nobody sends anything, and all the screens are "
                   "black. You open the laptop and use its own.",
            standard="Before the operating system is up there is no driver, so nothing is sent and every screen on the dock is black. The start-up menu shows on the laptop's own screen only.",
            expert="Pre-boot: no driver, no video on the dock."), shows="start-up menu", work="not asked", screen="black", driver=False),
    ])


_DOING = [("still page", STILL), ("typing", TYPING), ("film in a quarter", FILM), ("film over the whole screen", BIG_FILM), ("fast scrolling", SCROLL)]


def _answer(doing: str, screens: int, driver: bool):
    rates = [PER_SECOND, PER_SECOND, THIRD_PER_SECOND][:screens]
    total = sum(changed(SCROLL, r) for r in rates)
    every = "Every screen" if screens > 1 else "The screen"
    if not driver:
        return book(0, total), f"{every} is black, because nobody sends anything.", "off"
    sent = sum(changed(doing, r) for r in rates)
    need = gbps(sent)
    if not sent:
        said, tone = "Nothing changes, so nothing is sent.", "good"
    elif need <= CABLE_GBPS:
        said, tone = f"That is {need:.2f} Gb/s before squeezing. It would fit the cable's {CABLE_GBPS} even as it is.", "good"
    else:
        said, tone = f"That is {need:.1f} Gb/s before squeezing, so the processor must squeeze it to 1 part in {need / CABLE_GBPS:.1f} or better.", "warn"
    return book(sent, total), said, tone


WHAT_IF = what_if(
    "Your own desk",
    L(novice="Choose what happens on the screens and how many there are. The same goes on in each. Look for the point at which the changes no longer fit through the cable as they are.",
      standard="Choose the work, the number of 4K screens and whether the driver runs. The same happens on every screen. A film over one whole screen just fits unsqueezed; over two it does not.",
      expert="Activity, 4K heads (third at 30 Hz), driver. Raw rate crosses 5 Gb/s between one and two full-screen films."),
    [("doing", "On every screen", _DOING, 1),
     ("screens", "4K screens", [("1", 1), ("2", 2), ("3, the third at 30 a second", 3)], 1),
     ("driver", "The driver", [("running", True), ("not installed", False)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="New points, and what carries them",
    second="Points that stay, and nobody has to send",
    good="Running, or shown on a screen",
    warn="At the limit, or nothing to show",
    ledger={"Sent to the dock": "on", "Not sent": "second"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
