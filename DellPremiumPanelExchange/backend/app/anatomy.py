"""Two pictures on one kind of screen, Dell's two limits, and the 100 monitors they sort."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("dark-picture", "screen", "A monitor showing a night sky", (2, 2, 28, 21), dict(
        novice="A piece of a screen that shows black. A lamp that is always lit is a bright yellow speck here, and once you have seen it you see it every evening.",
        standard="Part of a screen on black. A lamp that is always lit is easy to see here. The speck is drawn far too large.",
        expert="Black test picture: bright subpixels show. Not to scale."), grid=[14, 9]),
    _r("white-picture", "screen", "A monitor showing a white page", (2, 27, 28, 21), dict(
        novice="A piece of a screen that shows a white page, drawn in light blue because this map has no white. A lamp that is always dark is a black speck here. It looks like a grain of dust.",
        standard="Part of a screen on white, drawn in light blue. A lamp that is always dark shows as a small black speck, much like dust.",
        expert="White test picture, drawn light blue: dark subpixels show."), grid=[14, 9]),
    _r("lit-allowed", "limit", "Always lit, places allowed", (36, 2, 24, 12), dict(
        novice="A row of five places. A green place means that Dell expects you to live with one such speck. On the better monitors there is no green place at all.",
        standard="Five places for lamps that are always lit. The green ones are allowed. The better list has none and the cheaper one five.",
        expert="Bright-subpixel limit: 0 with PPE, 5 on the standard list."), grid=[5, 1]),
    _r("which-list", "limit", "Which list applies", (36, 17, 24, 7.5), dict(
        novice="Which monitor you bought decides which list is used. The list comes with the series, and you can't pay to change it later.",
        standard="The series decides the list. It isn't an extra that can be bought.",
        expert="Policy is set by model series; not sold as an option.")),
    _r("one-pixel", "pixel", "One point, very close", (36, 27, 24, 8.5), dict(
        novice="One single point of the screen under a magnifying glass. It is three lamps side by side: red, green and blue. The map has no red, so the red one is drawn in orange.",
        standard="One pixel, magnified: three lamps, called subpixels. Each can fail alone, and each counts alone. Red is drawn in orange.",
        expert="One pixel, three subpixels. Defects are counted per subpixel."), grid=[3, 1]),
    _r("dark-allowed", "limit", "Always dark, places allowed", (36, 38, 24, 10), dict(
        novice="Another row of five places, for specks that are always dark. On both lists all five are green, so up to five of them are no reason for another monitor.",
        standard="Five places for lamps that are always dark. Both lists in the story allow five. Two large Alienware models allow twelve.",
        expert="Dark-subpixel limit: 5 on both lists; 12 on AW5520QF and AW3926QW."), grid=[5, 1]),
    _r("exchange", "service", "Another monitor is sent", (66, 2, 11, 46), dict(
        novice="Where a monitor goes that has more faults than its list allows. Dell sends another one, often within one or two business days, and takes the faulty one back. Dell's pages don't "
               "say whether the other one is new.",
        standard="Dell sends a replacement, often within one to two business days, and collects the faulty one. Its pages don't say whether the replacement is new or repaired.",
        expert="Advanced Exchange, typically 1 to 2 business days. New or refurbished: not stated.")),
    _r("hundred", "batch", "The 100 monitors", (80, 2, 18, 46), dict(
        novice="One square for each monitor in the office. Green has no fault. Orange has one and stays on its desk. Yellow has been exchanged.",
        standard="Drawn here, not a part: one square for each monitor. Green is without a fault, orange has one and is kept, yellow was exchanged.",
        expert="The batch: clean green, kept with defects orange, exchanged yellow."), grid=[5, 20]),
    _r("warranty", "calendar", "Three years of warranty", (2, 51, 96, 7), dict(
        novice="The time in which the promise holds. It begins on the day of purchase and runs as long as the warranty, also if a longer one was bought.",
        standard="Drawn here, not a part. The promise runs for the whole warranty, an extended one included.",
        expert="PPE term equals warranty term, extensions included."), gauge="right"),
]

ANATOMY = IdeaAnatomy(
    id="premium-panel-exchange", name="Dell Premium Panel Exchange", tagline="A promise to change a monitor for a single lamp that is always lit",
    height=60, left_caption="What the eye sees", right_caption="What Dell does",
    kind_labels={"screen": "screens", "limit": "Dell's limits", "pixel": "one pixel", "service": "the exchange", "batch": "100 monitors, not a part", "calendar": "time, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A screen has millions of tiny lamps. Sometimes one of them is stuck. If it is always lit, you see a bright speck in every dark film. If it is always dark, you see something "
               "like a grain of dust on a white page. For its better monitors Dell promises to send another one if a single lamp is always lit, and that for the whole warranty. Up to five that are "
               "always dark are allowed, and you keep the monitor. The list goes by what a fault does to the eye.",
        plain="Dell's better monitors are exchanged for one lamp that is stuck on, during the whole warranty. Up to five that are stuck off have to be accepted. On cheaper series five that are "
              "stuck on are allowed too.",
        standard="Premium Panel Exchange is part of the warranty on UltraSharp, Pro P, the S series from 2020 and most Alienware monitors. One subpixel that is always lit is enough for an "
                 "exchange, from the first day to the last. Up to five that are always dark are accepted as normal. On the SE, IN and Pro E series up to five may be lit as well.",
        technical="PPE: 0 bright subpixels, up to 5 dark, 5 total, for the warranty term including extensions. Standard list: 5 bright, 5 dark, 5 total. AW5520QF and AW3926QW: 0 bright, 12 dark. "
                  "Partial defects under half a subpixel are not counted.",
        expert="0 bright, 5 dark, for the full warranty. Standard series: 5 and 5, 5 total."),
    stats=[Stat(label="Always lit, better series", value="none allowed"), Stat(label="Always dark, better series", value="up to 5"), Stat(label="Cheaper series", value="up to 5 of either, 5 in all"),
           Stat(label="How long", value="the whole warranty"), Stat(label="Price", value="part of the warranty, not sold separately"), Stat(label="Lamps in a 4K screen", value="24,883,200")],
)
