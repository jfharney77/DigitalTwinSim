"""A rack from the front with its eight places, its weight stacked against two limits beside it, and one server opened to show its disks."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, FIT
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_SERVER = dict(novice="One server with a hundred disks. It slides into the rack from the front and weighs about as much as two grown people. Yellow means that its disks are in, blue that they have been taken out.",
               standard="One XE7100, five units high and up to 142.81 kg. Yellow stands for a server with all its disks, blue for one whose disks are out.",
               expert="XE7100, 5U, 142.81 kg; 75.8 kg without disks.")

REGIONS = [
    _r("scale", "limit", "Weight, stacked", (1.5, 1.5, 17, 51), dict(
        novice="Not a part. The weight of everything, one piece on top of the other: the rack at the bottom, then its small equipment, then the servers. The lower white line is where rolling ends, "
               "the upper one is the most the rack may carry standing.",
        standard="Drawn here, not a part: the rack, its equipment and each server, stacked by weight. The upper line is the limit on its feet, 1,360 kg with the rack counted. The lower one is the limit "
                 "on its wheels: 1,020 kg of equipment, drawn above the rack's own 124.",
        expert="Gross mass, stacked. Lines at 1,360 static and 1,144, which is 1,020 dynamic plus the 124 kg rack.")),
    _r("rolling", "limit", "Limit on its wheels: 1,020 kg", (20, 28, 11.5, 24.5), dict(
        novice="Not a part. This is how much equipment is in the rack, against what it may carry while it is pushed on its wheels. Once it is over, the rack must stay where it is.",
        standard="Drawn here, not a part: the equipment in the rack against the limit for moving it, 1,020 kg. The rack's own weight is not counted, as its maker says.",
        expert="Equipment mass against the dynamic rating.")),
    _r("standing", "limit", "Limit on its feet: 1,360 kg", (20, 1.5, 11.5, 24.5), dict(
        novice="Not a part. This is the weight of the rack and everything in it, against what it may carry when it stands on its feet.",
        standard="Drawn here, not a part: the rack and all that is in it against the limit for standing on its feet, 1,360 kg.",
        expert="Gross mass against the static rating.")),
    _r("rack", "rack", "The rack, seen from the front", (33, 1.5, 31, 44.8), dict(
        novice="A tall metal cabinet that holds servers one above the other. This one is about two meters high and weighs 124 kilograms before anything is in it.",
        standard="Dell's 42-unit rack, 124 kg empty and 1,070 mm deep. Eight servers of five units use 40 of the 42.",
        expert="NetShelter SX 42U, 1,070 mm, 124 kg.")),
    _r("gear", "gear", "Switches and power strips", (34.2, 4.8, 28.6, 4), dict(
        novice="Small things that every rack needs: two boxes for the network and two strips of sockets. Together they weigh 30 kilograms, and that is enough to matter.",
        standard="Two network switches and two power strips, 30 kg together. In a real rack the strips hang at the back.",
        expert="2 × switch, 2 × PDU, 30 kg assumed."), parent="rack"),
    *[_r(f"server-{i}", "server", f"Server {i}", (34.2, round(9.4 + 4.6 * (FIT - i), 2), 28.6, 4), _SERVER, parent="rack") for i in range(FIT, 0, -1)],
    _r("wheels", "rack", "Wheels", (33, 47.6, 31, 4.9), dict(
        novice="Four small wheels for moving the rack inside a building. When it is in its place, feet are screwed down and take the weight.",
        standard="The wheels the rack is moved on. In its place it stands on feet, and then the higher limit holds.",
        expert="Casters: dynamic rating. Leveling feet: static.")),
    _r("place", "place", "The room where it should stand", (72, 1.5, 26.5, 13), dict(
        novice="The room next door. The rack was meant to stand there from the start.",
        standard="The rack's final place, in the next room. The way there is level and smooth, as the rolling limit demands.",
        expert="Final position, level route.")),
    _r("opened", "disks", "One server, opened", (72, 18.5, 26.5, 21), dict(
        novice="One of the servers with its lid off, so that the hundred disks can be seen. Each field is a disk. They are put in and taken out from above.",
        standard="One XE7100 drawn from above: 100 disks of 3.5 inches, loaded from the top. Drawn as ten rows of ten; in the machine the rows are longer.",
        expert="Top-loading, 100 × 3.5-inch. Rows schematic."), grid=[10, 10]),
    _r("crates", "disks", "Crates for the disks", (72, 44, 26.5, 8.5), dict(
        novice="Boxes with foam in them, for disks that have been taken out. Each disk gets a label with its place.",
        standard="Padded crates. Dell asks for each disk's slot to be noted before it comes out.",
        expert="Transport crates; label by slot.")),
]

ANATOMY = IdeaAnatomy(
    id="xe7100", name="PowerEdge XE7100", tagline="A server with a hundred disks, as heavy as two people",
    height=54, left_caption="The weight, against two limits", right_caption="The room next door, and one server opened",
    kind_labels={"limit": "a limit, not a part", "rack": "the rack", "gear": "small equipment", "server": "servers", "place": "a room", "disks": "disks"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This server is a drawer full of disks, a hundred of them. Full, it weighs as much as two grown people. Eight fit in one rack. The rack can carry them all, as long as it stands still. While it is rolled "
               "it may carry much less. With six servers it can still be pushed to another room. With the seventh it can't, although there is room for one more. So a rack like this has to be filled in the place "
               "where it will stay.",
        plain="A server with 100 disks that weighs 143 kg. A rack holds eight. With six the rack may still be rolled, and from the seventh on it must stay where it is.",
        standard="The PowerEdge XE7100 holds 100 disks in five rack units and weighs up to 143 kg. Eight fit in a rack that carries 1,360 kg standing and 1,020 kg while it is moved. The seventh server crosses the lower limit, and "
                 "nothing on the rack shows it.",
        technical="5U, 100 × 3.5-inch, 142.81 kg. Eight in 42U make 1,142 kg. Static rating 1,360 kg including the rack, dynamic 1,020 kg of equipment. With 30 kg of switches and strips, unit seven exceeds the dynamic rating "
                  "by 10 kg.",
        expert="8 × 143 kg fits statically and not dynamically. Populate in place."),
    stats=[Stat(label="Disks", value="100 in five units"), Stat(label="Weight, full", value="142.81 kg"), Stat(label="In one rack", value="8 servers, 800 disks"),
           Stat(label="The rack, standing", value="1,360 kg"), Stat(label="The rack, rolling", value="1,020 kg"), Stat(label="Came out", value="2020")],
)
