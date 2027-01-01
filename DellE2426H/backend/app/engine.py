"""One line of a picture on two kinds of cable: which of its 1,920 points are cut cleanly.

A VGA cable carries a voltage and no numbers, so the monitor cuts each line with a
clock of its own. The ledger splits the 1,920 points into clean and blurred ones.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BEATS, EDGE, PARTS, POINTS, WRONG_BEATS
from .leveling import L

ACT_PHASE = "comb"
ACT_TITLE = "Cut a wave into 1,920 pieces, and count the clean ones"
INTRO = L(
    novice="A modern cable brings a picture to the monitor as numbers, one for every point. The old blue cable brings only a wave that rises and falls. Nobody says where one point "
           "ends and the next begins, so the monitor has to guess. Watch what a very small mistake in that guess does to the picture.",
    standard="Over DisplayPort each point arrives as a number. Over VGA a line arrives as a voltage, and the monitor must cut it into 1,920 points with a clock of its own. Two beats "
             "too many in 2,200 leave upright bands of blur.",
    expert="VGA sampling: pixel clock error gives vertical beat bands, phase error gives uniform softness.")

#: The columns and rows of the drawn screen: one cell is 40 points wide.
COLUMNS, ROWS = 48, 8
CELL = POINTS // COLUMNS
#: The points shown enlarged under the screen, and the four parts each is drawn with.
PICKED = [CELL * 2 + i * CELL * 4 for i in range(12)]
QUARTERS = 4


def cut_at(i: int, beats: int, late: int, edge: int = EDGE) -> float:
    """Where in its point the ``i``-th cut of a line falls, in 32nds from the point's
    beginning. The best moment is the middle of the part that has settled."""
    best = edge + (PARTS - edge) // 2
    return ((best + late) * beats + i * (BEATS - beats) * PARTS) % (PARTS * beats) / beats


def blurred(beats: int, late: int, edge: int = EDGE, digital: bool = False) -> list[bool]:
    """For each of the 1,920 points of a line: does its cut fall in the change from the point before?"""
    if digital:
        return [False] * POINTS
    return [cut_at(i, beats, late, edge) < edge for i in range(POINTS)]


def bands(marks: list[bool]) -> int:
    """How many separate stretches of blur a line has."""
    return sum(1 for a, b in zip([False, *marks], marks) if b and not a)


def book(woolly: int):
    return ledger("The points of one line", "points", [("Clean", POINTS - woolly), ("Blurred", woolly)], "One line of the picture", "arithmetic")


def _runs(tones: list[str]) -> list[tuple[str, int]]:
    out: list[tuple[str, int]] = []
    for t in tones:
        if out and out[-1][0] == t:
            out[-1] = (t, out[-1][1] + 1)
        else:
            out.append((t, 1))
    return out


def _screen(marks: list[bool]) -> list[tuple[str, int]]:
    row = ["warn" if sum(marks[c * CELL:(c + 1) * CELL]) * 2 > CELL else "good" for c in range(COLUMNS)]
    return _runs(row * ROWS)


def _glass(beats: int, late: int) -> tuple[list[tuple[str, int]], int]:
    """Twelve points enlarged: above, what the cable brings; below, where the cut falls."""
    wave = (["off"] * (EDGE * QUARTERS // PARTS) + ["second"] * (QUARTERS - EDGE * QUARTERS // PARTS)) * len(PICKED)
    comb: list[str] = []
    hits = 0
    for i in PICKED:
        at = cut_at(i, beats, late)
        hit = at < EDGE
        hits += hit
        quarter = int(at * QUARTERS // PARTS)
        comb += [("warn" if hit else "on") if q == quarter else "off" for q in range(QUARTERS)]
    return _runs(wave + comb), hits


def _digital(label: str, when: str, prose: dict[str, str]) -> dict:
    return step(L, ACT_PHASE, label, prose, when=when, lit=["pc", "displayport", "screen"], book=book(0), hold=3,
                looks=[look("pc", "a page of text", tone="on"), look("displayport", "numbers", tone="good"), look("screen", "all clean", tone="good", cells=_screen([False] * POINTS)),
                       look("clock", "not used", tone="off"), look("moment", "not used", tone="off"), look("glass", "nothing to cut", tone="off")],
                lines=[line("pc", "displayport", tone="good"), line("displayport", "screen", "1,920 numbers a line", tone="good")],
                readouts=[readout("blurred points", "0"), readout("pictures a second", "up to 120")])


def _analog(label: str, when: str, beats: int, late: int, shows: str, late_text: str, prose: dict[str, str], *, auto: str = "", found: bool = False, hold: int = 3) -> dict:
    marks = blurred(beats, late)
    woolly = sum(marks)
    cells, hits = _glass(beats, late)
    looks = [
        look("pc", shows, tone="on"),
        look("vga", "a wave", tone="second"),
        look("clock", f"{beats:,}", tone="good" if beats == BEATS else "warn"),
        look("moment", late_text, tone="warn" if late else "good"),
        look("screen", f"{woolly:,} blurred" if woolly else "all clean", tone="warn" if woolly else "good", cells=_screen(marks)),
        look("glass", f"{hits} of {len(PICKED)} cuts fall in a change" if hits else "every cut falls where the wave is flat", tone="warn" if hits else "good", cells=cells),
    ]
    lines = [line("pc", "vga", tone="second"), line("vga", "moment", tone="second"), line("clock", "moment", tone="warn" if beats != BEATS else "on", weight=0.2),
             line("moment", "screen", tone="warn" if woolly else "good")]
    lit = ["pc", "vga", "clock", "moment", "screen", "glass"]
    if auto:
        looks.append(look("auto", auto, tone="good" if found else "warn"))
        lit.append("auto")
        lines.append(line("auto", "moment", tone="good" if found else "warn", weight=0.2, moving=found))
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(woolly),
                readouts=[readout("blurred points", f"{woolly:,}"), readout("upright bands", str(bands(marks)) if 0 < woolly < POINTS else ("everywhere" if woolly else "none"))])


def simulate() -> list[IdeaState]:
    found = sum(blurred(WRONG_BEATS, 0))
    return number([
        step(L, SETUP, "Three sockets on the back", dict(
            novice="This is an ordinary office monitor, 24 inches across. On its back are three sockets for a picture. Two are modern, DisplayPort and HDMI. The third is blue, has fifteen "
                   "small holes and is called VGA. It is older than most people's first computer, and plenty of machines still have nothing else.",
            standard="A 23.8-inch office monitor with 1,920 x 1,080 points and three sockets: DisplayPort, HDMI and VGA, the old blue one. The first two run up to 120 pictures a second, "
                     "VGA up to 60.",
            expert="E2426H, 23.8-inch FHD: DP 1.4 and HDMI 1.4 at 120 Hz, VGA at 60 Hz."),
             when="out of the box", lit=["displayport", "hdmi", "vga"],
             looks=[look("displayport", "120 a second", tone="good"), look("hdmi", "120 a second", tone="good"), look("vga", "60 a second", tone="second")]),
        step(L, SETUP, "A picture is sent line by line", dict(
            novice="A picture is sent as lines, one below the other, like the lines of a book. On this screen each line has 1,920 points. The strip at the bottom shows twelve of them under a "
                   "magnifying glass. In blue is the part where the signal holds still, and dark is the short moment in which it changes from one point to the next.",
            standard="Each line has 1,920 points and lasts 2,200 beats of a clock; the rest is a pause. The strip at the bottom enlarges twelve points from across the line. Blue is where "
                     "the signal has settled, dark is where it is still changing.",
            expert="1,920 active of 2,200 total per line at 148.5 MHz. Strip: twelve pixels, settled in blue, transition dark."),
             when="a moment later", lit=["glass", "screen"],
             looks=[look("screen", "1,920 across", tone="second"), look("glass", "twelve points, enlarged", tone="second", cells=_runs((["off"] + ["second"] * 3) * len(PICKED)))]),
        _digital("DisplayPort: every point has a number", "Monday, 09:00", dict(
            novice="With a modern cable the computer sends a number for each point: this one is black, the next is white. The monitor puts them in their places. There is nothing to guess, and "
                   "the picture is as sharp as it can be.",
            standard="Over DisplayPort the points arrive as numbers and in order. All 1,920 are clean, and the settings for clock and phase have nothing to act on.",
            expert="Digital: pixels are framed. No sampling clock, no phase.")),
        _analog("The blue cable, and a guess two too long", "Monday, 09:20", WRONG_BEATS, 0, "a page of text", "in the middle", dict(
            novice=f"Now the blue cable. It brings a wave, and the monitor cuts it into points with a clock of its own. It believes that a line lasts 2,202 beats, and it is 2,200. So each cut "
                   f"comes a hair too early compared with the one before. Slowly the cuts drift into the moments of change, and out again. That gives two upright bands of blur, {found} points in all.",
            standard=f"Over VGA the monitor must cut the wave itself. It counts 2,202 beats where there are 2,200, so the cut drifts through a whole point every 1,101 points. Twice across the "
                     f"screen it passes through the change between two points: two upright bands, {found} blurred points.",
            expert=f"Clock +2 on 2,200: about 1.7 beat periods over the active line, two bands, {found} soft pixels."), hold=5),
        _analog("The count is right, the moment is wrong", "Monday, 09:25", BEATS, PARTS // 2, "a page of text", "half late", dict(
            novice="Somebody has set the count by hand, and now it is right. The cuts don't drift any more. They all come half a point too late, though, and every one lands in a change. The bands "
                   "are gone, and the whole picture is woolly.",
            standard="The count is now 2,200, so nothing drifts. But every cut comes half a point late and falls into the change between two points. No band is left, and no point is clean.",
            expert="Clock correct, phase off by half a pixel: uniform softness, 1,920 of 1,920.")),
        _analog("Auto Adjust over a dark photograph", "Monday, 09:30", BEATS, PARTS // 2, "a dark photo", "half late", dict(
            novice="There is a button for this, called Auto Adjust. The monitor tries different cuts and keeps the sharpest. A dark photograph is on the screen, and it has no sharp edge "
                   "anywhere. Every cut looks alike, so the monitor leaves things as they are.",
            standard="In this twin Auto Adjust searches for the cut that gives the sharpest edges. A dark photograph has none, so it finds nothing better and changes nothing.",
            expert="Auto Adjust with no edge content: no gradient to climb, no change."), auto="no edges", found=False),
        _analog("Auto Adjust over black text", "Monday, 09:32", BEATS, 0, "black on white", "in the middle", dict(
            novice="The same button again, with a page of black letters on white. Now there are thousands of edges to go by, and the monitor finds the right cut in a few seconds. Every point is "
                   "clean. It holds until the next computer is plugged in, or until someone changes the resolution. Then the guessing starts again.",
            standard="Over black text on white the same button finds the right cut, and all 1,920 points are clean. The work is never finished, though: another computer or another resolution, "
                     "and the monitor guesses again.",
            expert="High-contrast text: clock and phase lock, 0 soft pixels. Per source and per mode."), auto="found it", found=True, hold=4),
    ])


_LATE = {0: "in the middle", PARTS // 4: "a quarter late", PARTS // 2: "half a point late"}


def _answer(beats: int, late: int, edge: int):
    marks = blurred(beats, late, edge)
    woolly, n = sum(marks), bands(marks)
    if woolly == POINTS:
        said, tone = "Every point is blurred, and all of them alike. The count is right and the moment is wrong.", "warn"
    elif woolly:
        said = f"{woolly:,} of {POINTS:,} points are blurred, in {n} upright {'band' if n == 1 else 'bands'}."
        tone = "warn"
    elif late:
        said, tone = "All 1,920 points are clean. The cut comes a little late and still falls where the wave is flat.", "good"
    else:
        said, tone = "All 1,920 points are clean.", "good"
    return book(woolly), said, tone


WHAT_IF = what_if(
    "Set the clock by hand",
    L(novice="Turn the two settings yourself. The first is how many beats the monitor thinks a line has. The second is when in each point it cuts. Then try a worse cable and see how much less "
             "room there is for mistakes.",
      standard="Choose the count and the moment, and how much of each point is change. The count decides how many bands there are. The moment alone never makes a band.",
      expert="Pixel clock, phase and edge width. Bands scale with clock error, phase shifts them."),
    [("beats", "Beats the monitor counts", [(f"{n:,}", n) for n in (2190, 2196, 2198, 2199, 2200, 2201, 2202, 2204, 2210)], 6),
     ("late", "The cut comes", [(text, late) for late, text in _LATE.items()], 0),
     ("edge", "Change takes up", [("an eighth of a point", 4), ("a quarter of a point", 8), ("half a point, a poor cable", 16)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The computer, and a cut that falls well",
    second="The blue cable, and its wave where it is flat",
    good="Clean points, digital sockets, right settings",
    warn="Blurred points, and what causes them",
    off="Not in use, or the wave while it changes",
    ledger={"Clean": "good", "Blurred": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
