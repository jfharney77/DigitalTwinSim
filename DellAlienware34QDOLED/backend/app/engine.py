"""Walk round a letter and count the edges that show a coloured line.

Nothing here names a coloured edge. A letter is a pattern of black pixels, a
panel is three lamps at three places in a pixel, and both counts follow.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import LAMPS, LETTERS, PER_INCH, PITCH_MM
from .leveling import L

ACT_PHASE = "letter"
ACT_TITLE = "Walk round a capital E and look at its edges"
INTRO = L(
    novice="Every dot of a screen is made of three tiny lamps: red, green and blue. On most earlier monitors of this kind they sat in a triangle, and small black letters had a thin "
           "pink line on top and a green one below. This monitor puts the three lamps in a row. Watch what happens to the 80 little edges of one letter E.",
    standard="A pixel is three lamps. In a triangle, one colour ends before the others at the top and bottom of every letter and leaves a coloured line. In a row they all end together. "
             "The twin counts the 80 pixel edges of a capital E on both.",
    expert="Triad against RGB stripe: fringed pixel edges round one glyph, greyscale and ClearType.")

TRIANGLE, ROW = "triangle", "row"


def edges(letter: str) -> tuple[int, int]:
    """Level and upright pixel edges between black and white, counted from the drawn letter."""
    shape = LETTERS[letter]
    h, w = len(shape), len(shape[0])

    def black(r: int, c: int) -> bool:
        return 0 <= r < h and 0 <= c < w and shape[r][c] == "#"

    level = sum(black(r, c) != black(r + 1, c) for r in range(-1, h) for c in range(w))
    upright = sum(black(r, c) != black(r, c + 1) for r in range(h) for c in range(-1, w))
    return level, upright


def nearest(layout: str, side: str) -> list[str]:
    """The lamps of a white pixel that lie nearest to a black one on its ``side``."""
    axis = 0 if side in ("left", "right") else 1
    far = {name: (1 - at[axis] if side in ("right", "below") else at[axis]) for name, at in LAMPS[layout].items()}
    least = min(far.values())
    return [name for name, d in far.items() if abs(d - least) < 1e-9]


def coloured(layout: str, sharpened: bool) -> tuple[bool, bool]:
    """Whether level and upright edges show a coloured line on this panel.

    Sharpening moves the edge of each colour sideways and expects red, green, blue
    from left to right. It never moves anything up or down.
    """
    lamps = LAMPS[layout]
    level = len(nearest(layout, "below")) < 3
    in_order = lamps["red"][0] < lamps["green"][0] < lamps["blue"][0]
    upright = len(nearest(layout, "right")) < 3 and not (sharpened and in_order)
    return level, upright


def count(letter: str, layout: str, sharpened: bool) -> tuple[int, int, int]:
    """Level edges with a coloured line, upright ones with one, and clean edges."""
    level, upright = edges(letter)
    a, b = coloured(layout, sharpened)
    lines = level * a, upright * b
    return *lines, level + upright - sum(lines)


def book(letter: str, layout: str, sharpened: bool):
    level, upright, clean = count(letter, layout, sharpened)
    return ledger(f"The edges of one capital {letter}", "",
                  [("Coloured line above or below", level), ("Coloured line at the side", upright), ("Clean", clean)],
                  f"Pixel edges round the {letter}", "arithmetic")


MARGIN = 1
GRID = [len(LETTERS["E"][0]) + 2 * MARGIN, len(LETTERS["E"]) + 2 * MARGIN]


def picture(layout: str, sharpened: bool) -> list[tuple[str, int]]:
    """The E as grid cells: its own pixels, and beside them the ones that show a coloured line."""
    shape = LETTERS["E"]
    level, upright = coloured(layout, sharpened)
    cols, rows = GRID

    def black(r: int, c: int) -> bool:
        return 0 <= r < len(shape) and 0 <= c < len(shape[0]) and shape[r][c] == "#"

    cells = []
    for r in range(-MARGIN, rows - MARGIN):
        for c in range(-MARGIN, cols - MARGIN):
            if black(r, c):
                cells.append(("second", 1))
            elif level and (black(r - 1, c) or black(r + 1, c)):
                cells.append(("warn", 1))
            elif upright and (black(r, c - 1) or black(r, c + 1)):
                cells.append(("on", 1))
            else:
                cells.append(("off", 1))
    return cells


def _letter(region: str, layout: str, sharpened: bool, dim: bool = False):
    level, upright, _ = count("E", layout, sharpened)
    bad = level + upright
    return look(region, f"{bad} coloured edges" if bad else "all edges clean", tone="warn" if bad else "good", cells=picture(layout, sharpened))


def _step(label: str, when: str, layout: str, sharpened: bool, prose: dict[str, str], *, extra=(), lit=(), hold: int = 4) -> dict:
    level, upright, clean = count("E", layout, sharpened)
    total = level + upright + clean
    new = layout == ROW
    looks = [_letter("old-e", TRIANGLE, sharpened), look("sharpening", "on" if sharpened else "off", tone="on" if sharpened else "off"),
             look("edge-count", f"{clean} of {total} clean", tone="good" if clean == total else "warn",
                  cells=[("warn", level), ("on", upright), ("off", clean)]),
             *([_letter("new-e", ROW, sharpened)] if new else []), *extra]
    lines = [line("old-pixel", "old-e", tone="second", weight=0.2)]
    if new:
        lines = [line("new-pixel", "new-e", tone="second", weight=0.2)]
    if sharpened:
        lines.append(line("sharpening", "new-e" if new else "old-e", tone="on", weight=0.2))
    return step(L, ACT_PHASE, label, prose, when=when, hold=hold, looks=looks, lines=lines, book=book("E", layout, sharpened),
                lit=["edge-count", *(["new-e", "new-pixel", "old-e"] if new else ["old-e", "old-pixel"]), *(["sharpening"] if sharpened else []), *lit],
                readouts=[readout("edges with a coloured line", str(level + upright)), readout("pixels to the inch", f"{PER_INCH:.0f}")])


def simulate() -> list[IdeaState]:
    blank = [("second", 1) if cell == "second" else ("off", 1) for cell, _ in picture(ROW, True)]
    return number([
        step(L, SETUP, "One letter, a few pixels tall", dict(
            novice="This is a capital E as a computer draws it: 14 small squares tall and 10 wide. The squares are called pixels. On a white page the E is black; it is blue here so that "
                   "you can see it on a dark map. On the desk the whole letter is little more than 2 mm wide.",
            standard="A capital E in a text of ordinary size is about 10 by 14 pixels, 2.3 mm wide on this monitor. It is black on white in life and drawn in blue here, because the map "
                     "is dark.",
            expert=f"10 × 14 px glyph, 2 px strokes, {PITCH_MM} mm pitch."),
             when="on the page", lit=["new-e", "old-e", "real-size"],
             looks=[look("old-e", "one letter", tone="second", cells=blank), look("new-e", "the same letter", tone="second", cells=blank),
                    look("real-size", f"{10 * PITCH_MM:.1f} mm wide", tone="second")]),
        step(L, SETUP, "Three lamps in every pixel", dict(
            novice="Look closer. Each square is made of a red, a green and a blue lamp, and all three together look white. On the older panel green sits on top and the other two below, like "
                   "a small triangle. On this panel the three stand side by side like books.",
            standard="Each pixel has a red, a green and a blue lamp that look white together. Earlier QD-OLED panels set green above red and blue. The AW3426DW has all three side by side.",
            expert="Triad with G on top, against an RGB stripe."),
             when="through a magnifying glass", lit=["old-pixel", "old-red", "old-green", "old-blue", "new-pixel", "new-red", "new-green", "new-blue"]),
        _step("The older panel, sharpening off", "last year's monitor", TRIANGLE, False, dict(
            novice="Orange squares show where a thin coloured line runs above or below the letter, yellow ones where it runs at the side. Every one of the 80 edges has one. On the desk "
                   "the lines are pink on top and green at the bottom, and thinner than a pixel. Many people never notice them. Those who read all day often do.",
            standard="On the triangle every edge of the E shows a coloured line: 52 above and below (orange), 28 at the sides (yellow). In life they are magenta on top and green at the "
                     "bottom, less than a pixel wide.",
            expert="Triad, greyscale AA: 52 level and 28 upright edges fringed.")),
        _step("Sharpening switched on", "one setting later", TRIANGLE, True, dict(
            novice="Windows can sharpen text by lighting the lamps of a pixel one at a time. It was made for lamps in a row, so it only shifts colours to the left or right. At best the "
                   "yellow squares at the sides go away. The 52 orange ones above and below stay, whatever is chosen in the settings.",
            standard="ClearType, the sharpening in Windows, shifts each colour sideways, because it was made for lamps in a row. At best it cleans the 28 upright edges of the triangle. The 52 "
                     "lines above and below stay in all of its modes.",
            expert="ClearType: horizontal only, assumes a stripe. Upright edges at best; the 52 level ones remain.")),
        _step("The new panel, sharpening off", "this monitor", ROW, False, dict(
            novice="Now the letter on the right, on this monitor. The three lamps end at the same height, so nothing sticks out above or below, and the orange squares are gone. The yellow "
                   "ones are back: at the sides of the letter one lamp is still nearer than the other two.",
            standard="In a row all three lamps end at the same height, so the 52 level edges are clean with no help from Windows. At the 28 upright edges red or blue is nearest and still "
                     "shows.",
            expert="RGB stripe, greyscale AA: level edges clean, 28 upright fringed.")),
        _step("Lamps in a row, sharpening on", "the same setting", ROW, True, dict(
            novice="Switch the sharpening on. It expects red, green and blue from left to right, and that is what this monitor has. The last coloured lines go, and all 80 edges are clean. "
                   "On the left is the older panel with the same setting, still with its 52.",
            standard="With sharpening on, the upright edges go clean as well: 80 of 80. The software and the lamps finally agree about the order. The older panel beside it, with the same "
                     "setting, keeps 52 coloured lines.",
            expert="Stripe plus ClearType RGB: 0 fringed edges, against 52 on the triad."), hold=6),
        _step("A film, and nothing changes", "that evening", ROW, True, dict(
            novice="In the evening the same screen shows a film. Films have soft edges and hardly any thin black lines on white, so the order of the lamps does nothing for them. And the "
                   "letters are clean, but no finer than before: 110 pixels to an inch, as on last year's model.",
            standard="A film or a game has few hard black edges on white, so it gains nothing from the new order. The number of pixels has not changed either: 110 to the inch, as before. "
                     "Letters are clean and no finer.",
            expert="No gain for video or games. Still 110 ppi."), extra=[look("real-size", f"{PER_INCH:.0f} pixels to the inch, as before", tone="second")], lit=["real-size"]),
    ])


_ORDERS = {TRIANGLE: "the triangle", ROW: "the row", "row-reversed": "the reversed row"}


def _answer(letter: str, layout: str, sharpened: bool):
    level, upright, clean = count(letter, layout, sharpened)
    total = level + upright + clean
    where = _ORDERS[layout]
    if clean == total:
        return book(letter, layout, sharpened), f"All {total} edges of the {letter} are clean on {where}.", "good"
    parts = ([f"{level} above and below"] if level else []) + ([f"{upright} at the sides"] if upright else [])
    said = f"{level + upright} of the {total} edges of the {letter} show a coloured line on {where}: {' and '.join(parts)}."
    if layout == "row-reversed" and sharpened:
        said += " The sharpening expects red on the left and shifts the wrong way."
    return book(letter, layout, sharpened), said, "warn"


WHAT_IF = what_if(
    "Another letter, another panel",
    L(novice="Choose a letter, the order of the lamps and the setting in Windows. There is one combination of lamps and setting that cleans every letter. Try to find it.",
      standard="Choose a letter, the order of the lamps, and whether Windows sharpens text. Letters with long level bars, like E, lose most on the triangle; an I hardly has any.",
      expert="Glyph × layout × ClearType. Reversed stripe included."),
    [("letter", "The letter", [(k, k) for k in LETTERS], 0),
     ("lamps", "The lamps of a pixel", [("In a triangle", TRIANGLE), ("In a row: red, green, blue", ROW), ("In a row: blue, green, red", "row-reversed")], 0),
     ("sharpening", "Sharpening in Windows", [("Off", False), ("On", True)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="A coloured line at the side",
    second="The letter itself",
    good="Every edge clean",
    warn="A coloured line above or below",
    off="A clean edge, or not in use",
    ledger={"Coloured line above or below": "warn", "Coloured line at the side": "on", "Clean": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
