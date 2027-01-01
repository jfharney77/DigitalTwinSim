"""The ME5's tiering drawn as two shelves with two small lifts between them.

The upper shelf is short because fast disks are dear. A square is 20 GB on both.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("clock", "clock", "Time", (2, 2, 16.5, 15), dict(
        novice="A clock, drawn here because the whole story is about how long the carrying takes. It isn't a part of the box.",
        standard="Drawn here, not a part. It shows the time of day in the story.",
        expert="Story clock.")),
    _r("controller", "controller", "Counts what is read", (20.5, 2, 13.5, 15), dict(
        novice="The small computer inside the box. It counts how often every piece is read, and picks the busiest ones to go up next.",
        standard="The controller. It ranks every 4 MB piece by its use and chooses, every five seconds, which go up.",
        expert="Controller: page ranking, 5 s cycle.")),
    _r("mark", "level", "How full the fast disks are", (2, 21.5, 32, 7), dict(
        novice="A bar for how full the fast disks are. At 95 percent the box starts to carry quiet pieces down, and not before.",
        standard="The fill of the fast disks. Nothing goes down until it reaches 95%, and then only as much as is needed for busier pieces.",
        expert="Flash fill; demotion threshold 95%."), gauge="right"),
    _r("fast", "disks", "Fast disks (SSDs)", (38, 2, 36, 15), dict(
        novice="Disks without moving parts. They answer at once and cost a lot, so there are few of them. Yellow squares are the new project, and blue ones are older data.",
        standard="The Performance tier: 2,000 GB of SSDs in this story. Yellow is the new project, blue is older data, and the rest is free.",
        expert="Performance tier, 2 TB. Yellow: working set. Blue: older pages."), grid=[20, 5]),
    _r("lift-up", "lift", "Lift up", (40, 21.5, 15, 7), dict(
        novice="Not a lift you could touch, but the box behaves as if it had one. Every five seconds it takes up to twenty pieces, 80 megabytes, and never more.",
        standard="A picture for the promotion of data: at most 80 MB every five seconds, which is 16 MB a second. The limit is there so that the carrying doesn't slow down the work.",
        expert="Promotion, 80 MB per cycle, 16 MB/s.")),
    _r("lift-down", "lift", "Lift down", (57, 21.5, 15, 7), dict(
        novice="The way down for pieces that nobody has read for a while. It moves only when the fast disks are nearly full and something busier needs the room.",
        standard="A picture for demotion: quiet pieces go down when the fast disks are 95% full and a busier piece needs the room.",
        expert="Demotion, on demand at 95%.")),
    _r("slow", "disks", "Slow disks (hard disks)", (2, 33, 72, 21), dict(
        novice="Many large disks with spinning plates. They hold a lot for little money, and they take their time. Grey squares are data that nobody is using, and yellow ones are the project that everybody wants.",
        standard="The slower tier: 8,000 GB of hard disks in this story. Yellow is the part of the project still waiting here. Blue has just come down. Grey is at rest.",
        expert="Standard or Archive tier, 8 TB. Yellow: working set not yet promoted."), grid=[40, 10]),
    _r("people", "users", "The people working on the project", (80, 2, 18, 52), dict(
        novice="The people who opened the project, and their computers. The box fills up as more of their project comes from the fast disks. They see only that things get quicker.",
        standard="Whoever reads the project, through a server. The gauge shows how much of it lies on the fast disks. Files keep their names and places throughout.",
        expert="Hosts. Gauge: share of the working set on flash."), gauge="up"),
]

ANATOMY = IdeaAnatomy(
    id="me5-tiering", name="PowerVault ME5 automated tiering", tagline="Storage that carries busy data to its fast disks by itself",
    height=56, left_caption="Each square is 20 GB. Yellow: the project. Blue: older data", right_caption="Green line: fast. Orange line: slow",
    kind_labels={"clock": "the time, not a part", "controller": "the controller", "level": "a level", "disks": "disks", "lift": "carrying, drawn as lifts", "users": "the people, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Fast disks cost a lot and slow ones cost little, so people buy a few of the first and many of the second. Then somebody has to decide what goes where. The PowerVault ME5 does that by "
               "itself: it watches what is used and carries it up to the fast disks. It does this gently, 80 megabytes every five seconds, so that nobody is disturbed. For work that stays the same this is "
               "excellent. For a large project that begins on Monday morning, the fast disks are ready on Tuesday.",
        plain="A storage box with a few fast disks and many slow ones. It carries whatever is being used up to the fast ones by itself, but only 16 megabytes a second. A project of 1,000 gigabytes "
              "takes more than seventeen hours.",
        standard="The ME5 cuts all data into 4 MB pieces, ranks them by use, and carries the busy ones to its SSDs. It looks every five seconds and moves at most 80 MB each time, 57.6 GB an hour. "
                 "Work that stays the same settles once and stays fast. A new project of 1,000 GB takes 17.4 hours, so its first day is mostly slow.",
        technical="Virtual pool with up to three tiers, 4 MB pages, 5 s ranking cycle, 80 MB promotion cap, demotion from 95% full. A shift of 1 TB in the working set takes 17.4 h at best.",
        expert="ME5 tiering: 16 MB/s promotion. Good for stable working sets, a day late for new ones."),
    stats=[Stat(label="Piece", value="4 MB"), Stat(label="Looks", value="every 5 seconds"), Stat(label="Carries", value="80 MB each time, 57.6 GB an hour"),
           Stat(label="Starts to clear at", value="95% full"), Stat(label="Kinds of disk", value="up to 3, and Dell advises 2"), Stat(label="Copies", value="one, up or down")],
)
