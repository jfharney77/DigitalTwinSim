"""Two Chromebooks over two strips of ten years, drawn to one scale under one calendar."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


#: 132 months across 96 units: the older strip starts at the left edge, the newer one a year further on.
_YEAR = 96 * 12 / 132
_LONG = 96 - _YEAR

REGIONS = [
    _r("older", "laptop", "Chromebook 11 CC11260", (2, 2, 22, 15), dict(
        novice="The model from a year before. It looks nearly the same and stands in the same shop, for ten dollars more. Inside is a processor from Intel.",
        standard="The older of the two, with an Intel N150 processor. $500 with 4 GB in Dell's American shop in December 2026.", expert="CC11260, N150, $500 with 4 GB. AUE Jun 2035.")),
    _r("google", "google", "Google and its list", (31, 2, 18, 15), dict(
        novice="Google sends the updates. It also keeps a public list with the last month of updates for every Chromebook there is. It takes a minute to look at, and it is the first thing to read before buying one.",
        standard="Google sends the updates, and a public page of its names the last month of them for each model. Google has changed dates before, so read it again on the day you buy.", expert="Auto Update Expiration list, per model.")),
    _r("newer", "laptop", "Chromebook 11 C1126M", (55, 2, 22, 15), dict(
        novice="The laptop this page is about: 11.6 inches, no fan, made to be carried around by children. Its owner can change the battery and can't change the memory.",
        standard="The newer model, with a MediaTek Kompanio 540, an 11.6-inch screen and no fan. $490 with 4 GB in Dell's American shop in December 2026.", expert="C1126M, Kompanio 540, $490 with 4 GB. AUE Jun 2036.")),
    _r("dealer", "room", "A dealer's store room", (83, 2, 15, 15), dict(
        novice="A place where new laptops wait in their boxes until somebody buys them. The clock does not wait with them.",
        standard="Unsold stock. A sealed box keeps the laptop new and does nothing for its date.", expert="Shelf stock. AUE runs regardless.")),
    _r("calendar", "time", "The calendar, from June 2025 to June 2036", (2, 22, 96, 7), dict(
        novice="A bar that grows with time, on the same scale as the two strips below. Where it ends is now. Everything in the strips to the left of that point is past.",
        standard="The date of this step, on the scale of the two strips below it.", expert="Current date, shared time axis.")
       , gauge="right"),
    _r("older-years", "years", "CC11260: 120 months, a cell for each", (2, 33, _LONG, 10), dict(
        novice="The ten years of the older model. Dark months were over before anybody bought it. Yellow months were used in class. Green months are still to come.",
        standard="June 2025 to June 2035. Dark: gone before the purchase. Yellow: used in class. Green: still to come.", expert="Jun 2025 to Jun 2035. Dark lost, yellow used, green left."), grid=[120, 1]),
    _r("newer-years", "years", "C1126M: 120 months, a cell for each", (2 + _YEAR, 47, _LONG, 10), dict(
        novice="The ten years of the newer model, in the same colours. The strip is as long as the other one, but it starts and ends a year later.",
        standard="June 2026 to June 2036, in the same colours: the same length, a year later.", expert="Jun 2026 to Jun 2036, same key."), grid=[120, 1]),
]

ANATOMY = IdeaAnatomy(
    id="cb11", name="Chromebook 11 C1126M", tagline="A school laptop whose last day is fixed before the first one is sold",
    height=59, left_caption="June 2025", right_caption="June 2036",
    kind_labels={"laptop": "the two laptops", "google": "Google", "room": "a store room", "time": "the calendar", "years": "ten years of updates"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="The Chromebook 11 is a small, sturdy laptop for schools. It runs Google's software, and Google sends it a new version every few weeks for ten years. Then it stops. The ten years start when the model comes "
               "out, and not when you buy one. So a laptop that lies in a store room for three years has lost three years, although it is new and nobody has touched it. Before the price there are two questions: which "
               "model is it, and what month is it now?",
        plain="A small school laptop. Google sends it updates until June 2036, whenever you buy it. The older model beside it looks the same and ends a year sooner. Buying late means getting less.",
        standard="The Chromebook 11 C1126M is an 11.6-inch laptop for schools. Google's updates for it end in June 2036, ten years after the release, whenever it is bought. In January 2027 that leaves 113 months. The "
                 "CC11260 beside it in the shop has 101, for ten dollars more. A C1126M sold from old stock in 2030 has 77.",
        technical="Auto Update Expiration is set per platform, ten years from release: June 2036 for the C1126M, June 2035 for the CC11260. At December 2026 list prices a purchase in January 2027 costs $4.34 and $4.95 "
                  "per supported month. New old stock in January 2030 has 77 of 120 months left.",
        expert="AUE Jun 2036 vs Jun 2035 at $490 vs $500. Count months to AUE on the day of purchase, not hardware age."),
    stats=[Stat(label="Updates until", value="June 2036"), Stat(label="Price", value="$490 with 4 GB, $590 with 8 GB"), Stat(label="Processor", value="MediaTek Kompanio 540"), Stat(label="Screen", value="11.6 inches"),
           Stat(label="Battery", value="45 Wh, the owner can change it"), Stat(label="Memory", value="Soldered in, 4 or 8 GB")],
)
