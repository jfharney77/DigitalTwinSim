"""One letter twice, on the older panel and on this one, with a pixel of each under a magnifying glass between them."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .engine import GRID, edges
from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("old-e", "letter", "E on the older panel", (2, 2, 28, 40), dict(
        novice="One capital E, 14 pixels tall, on a monitor whose lamps sit in a triangle. The letter is blue here and black in life. Orange squares have a coloured line above or below "
               "the letter, yellow ones a line at its side.",
        standard="A capital E of 10 by 14 pixels on a QD-OLED with its lamps in a triangle. Orange marks a coloured line on a level edge, yellow one on an upright edge.",
        expert="Glyph on a triad panel. Orange: level fringe. Yellow: upright fringe."), grid=GRID),
    _r("old-pixel", "pixel", "Older pixel", (34.5, 2, 13, 20), dict(
        novice="One pixel of the older panel, much enlarged. Green sits on top. Red and blue share the bottom.",
        standard="One pixel of the QD-OLED panels before this one: green above, red and blue below.",
        expert="Triad, G on top.")),
    _r("old-green", "lamp", "green", (38, 6, 6, 7), dict(
        novice="The green lamp of the older pixel, higher than the other two. Under a black letter it is the nearest light, so the line there is green.",
        standard="Green sits above the others, so it is the lamp nearest to the letter wherever a letter ends at the bottom.",
        expert="G, upper half: green line under strokes."), parent="old-pixel"),
    _r("old-red", "lamp", "red", (35.6, 14, 5, 7), dict(
        novice="The red lamp of the older pixel, at the bottom beside the blue one. Above a black letter these two are nearest, and red with blue looks pink.",
        standard="Red sits low, next to blue. Together they are the lamps nearest to the top of a letter, and make its magenta line.",
        expert="R, lower half: with B, magenta above strokes."), parent="old-pixel"),
    _r("old-blue", "lamp", "blue", (41.4, 14, 5, 7), dict(
        novice="The blue lamp of the older pixel, at the bottom beside the red one.",
        standard="Blue sits low, level with red.", expert="B, lower half."), parent="old-pixel"),
    _r("new-pixel", "pixel", "New pixel", (48.5, 2, 17, 20), dict(
        novice="One pixel of this monitor, much enlarged. The three lamps stand side by side. In truth red is a little taller than green, and green than blue. Reviewers saw no coloured lines "
               "from that.",
        standard="One pixel of the AW3426DW: red, green and blue upright, side by side. One report says their heights differ a little; the count here treats them as equal.",
        expert="V-Stripe, R slightly taller than G, G than B.")),
    *[_r(f"new-{name}", "lamp", name, (49.2 + 5.3 * i, 6, 5, 15), dict(
        novice=f"The {name} lamp of the new pixel, {place}. It starts and ends at about the same height as the other two.",
        standard=f"The {name} lamp, {place} in the row, level with the others.", expert=f"{name[0].upper()}, {place}."), parent="new-pixel")
      for i, (name, place) in enumerate([("red", "on the left"), ("green", "in the middle"), ("blue", "on the right")])],
    _r("sharpening", "setting", "Sharpening in Windows", (34.5, 25, 31, 9), dict(
        novice="A setting of Windows called ClearType. It lights the lamps of a pixel one at a time to draw finer letters. It was written for lamps that stand red, green, blue from left to "
               "right.",
        standard="ClearType in Windows. It shifts the edge of each colour sideways to fit lamps in a row, red first. It knows no other order and moves nothing up or down.",
        expert="ClearType: horizontal subpixel rendering, RGB stripe assumed.")),
    _r("real-size", "size", "At its real size", (34.5, 36.5, 31, 5.5), dict(
        novice="How large the letter is on the desk. The big drawings on this page are meant to show a flaw that is thinner than a hair in life.",
        standard="The size of this E on the desk: 2.3 mm wide. The coloured lines are thinner than a pixel, and many people never saw them.",
        expert="2.3 × 3.2 mm at 0.2315 mm pitch.")),
    _r("new-e", "letter", "E on this monitor", (70, 2, 28, 40), dict(
        novice="The same capital E on the AW3426DW, whose lamps stand in a row. The letter is blue here and black in life.",
        standard="The same E of 10 by 14 pixels on the AW3426DW. As many pixels, and the lamps in a row.",
        expert="Same glyph, same pitch, RGB stripe."), grid=GRID),
    _r("edge-count", "count", "Each of the letter's 80 pixel edges, laid out in a line", (2, 46, 96, 9), dict(
        novice="Not a part. It is the outline of the letter E unrolled into a line of 80 small pieces. Orange has a coloured line above or below, yellow at the side, dark is clean.",
        standard="Drawn here, not a part: the 80 pixel edges round the E. Orange is a coloured level edge, yellow a coloured upright one, dark is clean.",
        expert="Perimeter in pixel edges: level fringed, upright fringed, clean."), grid=[sum(edges("E")), 1]),
]

ANATOMY = IdeaAnatomy(
    id="aw3426dw", name="Alienware 34 QD-OLED (AW3426DW)", tagline="A curved 34-inch gaming monitor whose pixels light themselves",
    height=57, left_caption="Lamps in a triangle, as on most earlier QD-OLED monitors", right_caption="Lamps in a row, on this monitor",
    kind_labels={"letter": "a letter in pixels", "pixel": "one pixel, enlarged", "lamp": "lamps", "setting": "a Windows setting", "size": "size on the desk",
                 "count": "a count, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a wide, curved monitor made for games. Every dot on it consists of three tiny lamps, a red, a green and a blue one. On earlier monitors of the same kind the lamps sat in "
               "a triangle, and that left a thin pink line above small black letters and a green one below. Here they stand in a row, and the lines are gone. The picture has no more dots "
               "than before. Whoever reads and writes on it all day has the benefit. Films and games look the same either way.",
        plain="A wide gaming monitor whose dots are made of three small lamps. They used to sit in a triangle, which gave black letters thin pink and green edges. Now they stand in a row and the "
              "letters are clean. For films and games it makes no difference.",
        standard="The Alienware 34 QD-OLED sets the red, green and blue lamp of each pixel side by side, where earlier QD-OLED monitors had a triangle. Round a capital E of 80 pixel edges the "
                 "triangle leaves 52 or more with a coloured line. The row, with the sharpening in Windows, leaves none. The number of pixels is the same as before.",
        technical="A 34-inch 3440 x 1440 QD-OLED at 280 Hz with an RGB stripe. Level edges lose their magenta and green fringe, and ClearType's assumption of a stripe holds again. "
                  "110 pixels to the inch, unchanged.",
        expert="V-Stripe QD-OLED, 3440 × 1440, 280 Hz, 110 ppi. Level fringing gone; ClearType RGB valid."),
    stats=[Stat(label="Picture", value="3440 x 1440, 34 inches"), Stat(label="Refresh rate", value="up to 280 Hz"), Stat(label="Pixels to the inch", value="110"),
           Stat(label="Brightness", value="300 cd/m² typical, 1,300 at its peak"), Stat(label="Warranty", value="3 years, burn-in included"), Stat(label="Price", value="$799.99")],
)
