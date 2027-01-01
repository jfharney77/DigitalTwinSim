"""Two monitors and a sheet of paper, drawn to one scale from top to bottom.

A stripe is 20 lines and 0.8 of a map unit on both screens and on the sheet, so
heights can be compared by eye. Widths are squeezed.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, LINES, ROW_LINES, SISTER_LINES
from .leveling import L

STRIPE = 0.8
_BOTTOM = 56.3
_CELLS_END = _BOTTOM - 3.4


def _glass_height(lines: int) -> float:
    return round(lines / ROW_LINES * STRIPE + 6.3, 2)


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_TALL, _FLAT, _SHEET = _glass_height(LINES), _glass_height(SISTER_LINES), 55 * STRIPE

REGIONS = [
    _r("missing", "gap", "120 lines this one lacks", (2, 2, 27, 4), dict(
        novice="Not a part. It is the height by which the left screen is shorter than the right one, drawn so that it can be seen.",
        standard="Drawn here, not a part: the 120 lines the P2425H doesn't have.",
        expert="The 120-line difference, 1,080 against 1,200.")),
    _r("flat-glass", "glass", "P2425H, the flatter sister", (2, _BOTTOM - _FLAT, 27, _FLAT), dict(
        novice="The glass of the other monitor, which has the shape of a television. Each stripe is 20 thin lines of dots, about as much as one row of a table.",
        standard="The P2425H: 1,920 x 1,080 dots on 527 x 296 mm of glass. A stripe is 20 lines, one row of a table.",
        expert="P2425H, 23.8 inches, 16:9, 0.2745 mm pitch. One stripe is 20 lines."), grid=[1, SISTER_LINES // ROW_LINES]),
    _r("sheet", "paper", "A sheet of A4", (33, round(_CELLS_END - _SHEET, 2), 9, _SHEET), dict(
        novice="An ordinary sheet of paper, as tall as it really is beside the two screens. Its width is squeezed here to save room. It isn't part of the monitor.",
        standard="A4, 297 mm high, drawn to the same scale as the screens from top to bottom. Its width is squeezed.",
        expert="A4 at 1:1, 1,100 lines at 0.270 mm. Height to scale, width not.")),
    _r("tall-glass", "glass", "P2425E, this monitor", (46, _BOTTOM - _TALL, 26.5, _TALL), dict(
        novice="The glass of the monitor this page is about. It is 9 mm narrower than the other one and 28 mm taller. It has 1,200 lines, drawn as 60 stripes.",
        standard="The P2425E: 1,920 x 1,200 dots on 518 x 324 mm of glass, 9 mm narrower and 28 mm taller than its sister. 60 stripes of 20 lines.",
        expert="P2425E, 24.07 inches, 16:10, 0.270 mm pitch, 100 Hz."), grid=[1, LINES // ROW_LINES]),
    _r("laptop", "computer", "Laptop on one USB-C cable", (78, 2, 20, 11.5), dict(
        novice="The computer whose picture is shown. One cable carries the picture to the monitor, and power for the laptop comes back through it.",
        standard="The laptop. One USB-C cable carries its picture and gives it up to 90 W in return.",
        expert="USB-C host: DisplayPort out, up to 90 W back.")),
    _r("rows-flat", "count", "Rows on the flatter one", (78, 17, 20, 9), dict(
        novice="A count, not a part: how many rows of the table can be seen on the left screen without scrolling.",
        standard="A count, not a part: whole rows of the table visible on the P2425H.",
        expert="Visible rows at 1,080 lines."), gauge="right"),
    _r("rows-tall", "count", "Rows on this one", (78, 28.5, 20, 9), dict(
        novice="The same count for the right screen. Compare it with the one above.",
        standard="The same count for the P2425E.",
        expert="Visible rows at 1,200 lines."), gauge="right"),
    _r("letters", "setting", "Size of the letters", (78, 40, 20, 7), dict(
        novice="A setting in the laptop. It makes letters, menus and rows larger or smaller, all at once.",
        standard="The computer's scaling setting. It enlarges menus and rows together.",
        expert="Display scaling in the operating system.")),
    _r("stand", "stand", "Stand and USB hub", (78, 49.5, 20, 6.8), dict(
        novice="The foot, which can be raised and lowered, and the extra sockets for a mouse, a keyboard and the network.",
        standard="A stand that moves up and down, and a hub behind the one cable for the mouse, the keyboard and the network.",
        expert="Height-adjustable stand, USB hub with Ethernet behind the single upstream.")),
]

ANATOMY = IdeaAnatomy(
    id="p2425e", name="Dell Pro 24 Plus 16:10 P2425E", tagline="A 24-inch office monitor with 1,200 lines where most have 1,080",
    height=58.3, left_caption="The flatter sister", right_caption="This monitor and its laptop",
    kind_labels={"gap": "a difference, not a part", "glass": "screens", "paper": "paper, for comparison", "computer": "computer", "count": "counts, not parts",
                 "setting": "a setting", "stand": "stand and hub"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is an ordinary office monitor with one difference: it is a little taller than most. It shows 1,200 lines of dots where the usual shape shows 1,080. That is only a ninth more. But "
               "menus and the bar with the clock take the same number of lines on both screens, so everything extra goes to the table or the page you are working on. With a film it is the other way "
               "round. A film has the usual shape, so here it gets a black bar above and below.",
        plain="An office monitor that is 120 lines taller than its sister. Menus take the same room on both, so all 120 lines go to your work, and you see 48 rows of a table and not 42. A film "
              "gets no larger and has two black bars.",
        standard="The P2425E is a 24-inch monitor with 1,920 x 1,200 dots. Its sister P2425H has the same width and 1,080 lines. Menus and bars take the same number of lines on both, 240 in this "
                 "example, so a table gets all 120 extra lines: 48 rows against 42. A film stays the same size and leaves 120 lines black. Larger letters use up the gain at about 110%.",
        technical="16:10, 1,920 x 1,200 at 0.270 mm, against 16:9 at 0.2745 mm. With 240 lines of fixed chrome, 11.1% more lines give 14.3% more content. Video letterboxes 60 + 60. Scaling to "
                  "125% leaves 36 rows.",
        expert="16:10 at 1,920 wide. Fixed chrome, so +11.1% height is +14.3% rows; no gain for 16:9 video."),
    stats=[Stat(label="Screen", value="1,920 x 1,200 dots, 24.07 inches"), Stat(label="Glass", value="518.4 x 324 mm"), Stat(label="Size of a dot", value="0.270 mm"),
           Stat(label="Refresh", value="100 Hz"), Stat(label="USB-C", value="picture in, up to 90 W back"), Stat(label="Power in ordinary use", value="15 W")],
)
