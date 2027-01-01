"""Three racks from the side with a ruler under them, the place where a server is opened,
and the ranges of the rails to scale.

Green is a server that slides out, blue one that lies fixed, orange one that
finds no place or has to stop.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import COMBO, DEEP_MM, FACTS, SHALLOW_MM, SLIDING, STATIC
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


#: The ruler: 620 mm is at x = 13, under the shallow rack, and one unit of the map is 5 mm.
def _mm(value: float) -> float:
    return 13 + (value - 620) / 5


def _bar(id: str, name: str, span: tuple[int, int], y: float, desc: dict[str, str]) -> IdeaRegion:
    return _r(id, "mounting", f"{name}: {span[0]} to {span[1]} mm", (_mm(span[0]), y, _mm(span[1]) - _mm(span[0]), 4.5), desc)


REGIONS = [
    _r("pulled-out", "place", "In front, on its rails", (59, 2, 18, 14), dict(
        novice="The space in front of the rack. A server on sliding rails is drawn out to here, and its lid can be opened while the rails hold it.",
        standard="A server on sliding rails comes out to here and stays on them. With a cable arm behind it, all its cables stay on.", expert="Service position on extended rails.")),
    _r("table", "place", "On a table", (59, 20, 18, 14), dict(
        novice="A table somewhere in the room. A server on static rails has to be carried here before anybody can open it, without power and without cables.",
        standard="Where a server on static rails is opened: off, freed of its cables, and lifted out of the rack.", expert="Bench. Host down and uncabled.")),
    _r("rack-deep", "rack", "Deep rack, four posts", (28, 2, 25, 32), dict(
        novice="A rack with posts at the front and at the back, 740 millimetres apart. Each row is a place for a server, and all eight are taken.",
        standard="A rack with four posts and 740 mm between front and rear, with eight servers. Each row is one server.", expert="4-post, 740 mm, 8 hosts."), grid=[1, 8]),
    _r("rack-shallow", "rack", "Shallow, four posts", (2, 2, 21, 32), dict(
        novice="A rack whose back posts stand closer to the front, 620 millimetres apart. Two servers belong here.", standard="A shallow rack with four posts and 620 mm between front and rear, for two servers.", expert="4-post, 620 mm, 2 hosts."), grid=[1, 8]),
    _r("rack-two-post", "rack", "Two posts", (84, 2, 14, 32), dict(
        novice="A frame of only two posts, one on the left and one on the right. There is nothing at the back to hold on to. Such frames are common in rooms for telephone equipment.",
        standard="A rack with only two posts and nothing behind them, for two servers. Common in telephone rooms.", expert="2-post, 2 hosts."), grid=[1, 8]),
    _r("mark-shallow", "mark", f"{SHALLOW_MM} mm", (_mm(SHALLOW_MM) - 4, 38, 8, 4), dict(
        novice="The distance between the posts of the shallow rack. Look straight down from the middle of this mark to see which rails can bridge it.",
        standard="The shallow rack on the ruler. The middle of the mark is at 620 mm.", expert="620 mm on the scale.")),
    _r("mark-deep", "mark", f"{DEEP_MM} mm", (_mm(DEEP_MM) - 4, 38, 8, 4), dict(
        novice="The distance between the posts of the deep rack. All three kinds of rail can bridge it.", standard="The deep rack on the ruler. The middle of the mark is at 740 mm.", expert="740 mm on the scale.")),
    _bar("rail-sliding", "Sliding rails", SLIDING, 44.2, dict(
        novice="Rails that work like a drawer. The bar shows how far apart the posts may stand. It is the shortest of the three.",
        standard="Sliding rails for an R760, 766 mm deep. The server comes all the way out, and a cable arm can be fitted.", expert="B21, ReadyRails II sliding, 766 mm, CMA-capable.")),
    _bar("rail-combo", "Combo rails", COMBO, 49.3, dict(
        novice="A third kind. The server slides out on it as well, and it fits in more racks, but not on two posts.",
        standard="Combo rails for an R760, 766 mm deep. They slide out fully and take the widest range, with four posts only.", expert="B22, drop-in or stab-in, 766 mm, 4-post only.")),
    _bar("rail-static", "Static rails", STATIC, 54.4, dict(
        novice="The product. Two pieces of bent steel that the server lies on, like a shelf. They fit in most racks and are the only ones that hold on two posts.",
        standard="Static rails for an R760, 622 mm deep, for two or four posts. The server is pushed in and stays.", expert="B20, stab-in static, 622 mm, 2- and 4-post, no CMA.")),
    _r("running", "ledger", "Servers running", (80, 38, 18, 9.5), dict(
        novice="How many of the twelve servers are doing their work at this moment.", standard="Drawn here, not a part. Servers that are mounted and on.", expert="Hosts up.")),
    _r("cables", "ledger", "Cables pulled", (80, 49.4, 18, 9.5), dict(
        novice="How many cables had to come off for the repair. They all have to go back into the right holes afterward.", standard="Drawn here, not a part. Cables that come off for the repair in hand, of ten on each server.", expert="Cable touches for the FRU in hand.")),
]

ANATOMY = IdeaAnatomy(
    id="static-rails", name="PowerEdge Static Rails", tagline="Rails that hold a server in its rack like a shelf and not like a drawer",
    height=60, left_caption="Three racks from the side, over a ruler for the distance between their posts", right_caption="Rails for an R760",
    kind_labels={"place": "where a server is opened", "rack": "rack", "mark": "distance between the posts", "mounting": "rail, to scale", "ledger": "a count, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Whoever orders a server is asked which rails it should lie on. Sliding rails are like a drawer: one pulls the server out and opens the lid. Static rails are like a shelf: the server lies on them and stays. The shelf has one great "
               "advantage. It fits in more racks, and on a rack with only two posts it is the only thing that holds. But each time something under the lid breaks, the server has to be switched off, freed of its cables and carried to a "
               "table. So one should measure the rack first and then choose.",
        plain="Rails that hold a server like a shelf. They fit in racks where a drawer doesn't, above all on two posts. For a repair under the lid the server has to be switched off and taken out.",
        standard="Static rails hold a server in the rack without letting it slide out. They cost $99.00 against $119.00 for sliding ones, need less depth and also fit racks with two posts. In exchange nothing under the lid can be reached while the "
                 "server is in the rack. For shallow racks with four posts there is a third kind, the combo rail, that slides as well.",
        technical="For an R760: static 608 to 879 mm, 622 mm deep, two or four posts, no cable arm. Sliding 685 to 868 mm, 766 mm deep, four posts. Combo 609 to 931 mm, 766 mm deep, four posts, full extension.",
        expert="Static: 2-post and shallow depth, no in-rack service, no CMA. Check combo rails before settling for static on four posts."),
    stats=[Stat(label="Price for 2U", value="$99.00"), Stat(label="Between the posts", value="608 to 879 mm"), Stat(label="Depth of the rail", value="622 mm"), Stat(label="Racks", value="Two or four posts"),
           Stat(label="Slides out", value="No"), Stat(label="Cable arm", value="Doesn't fit")],
)
