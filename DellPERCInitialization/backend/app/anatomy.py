"""A wall of rows across eight disks, the door in front of it, the worker behind it, and the first week as a calendar."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import DISKS, FACTS, ROWS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("users", "people", "People and programs", (2, 2, 15, 14), dict(
        novice="Everybody who wants to store something on the new disks or read something from them. They come in by the door.",
        standard="Whatever uses the array: the operating system, programs, people with files.",
        expert="Host I/O.")),
    _r("door", "door", "The door", (23, 2, 13, 14), dict(
        novice="Drawn here, and not a part. It says whether the server is allowed to use the disks at all. In the careful way it is shut until every row is done. In the fast way it opens after a minute.",
        standard="Drawn here, not a part: whether the server can use the array. Shut during a full initialization, open within a minute after a fast one.",
        expert="Host access to the VD: blocked in full init, allowed during BGI.")),
    _r("one-row", "row", "One row, drawn large", (2, 21, 34, 15), dict(
        novice="One row of the wall. Seven cells hold what people store, and the blue one holds a sum of the seven. If one cell is lost, the other seven together know what it was, but only if the sum is right.",
        standard="One row across all eight disks: seven cells of data and one, in blue, with their parity. The blue cell is drawn at the right end for clarity.",
        expert="One stripe, 7+1. Parity position simplified."), grid=[DISKS, 1]),
    _r("array", "rows", "The array: eight disks side by side", (42, 2, 33, 34), dict(
        novice="The eight disks, one beside the other, seen after two days. A green row is in order. A grey one hasn't been looked at yet. The row in yellow or orange is where the worker is now.",
        standard="Eight disks as columns and the rows that run across them, drawn as they are after 48 hours. Green rows agree, grey ones haven't been reached, and the bright one is being worked on.",
        expert="VD state at t = 48 h: consistent, in progress, untouched."), grid=[DISKS, ROWS]),
    _r("controller", "worker", "PERC controller", (81, 2, 17, 15.5), dict(
        novice="The card that joins the disks. It is also the worker who goes along the rows from top to bottom. If somebody stops it in the fast way, it begins again within five minutes, and it can't be switched off for good.",
        standard="The RAID controller. It makes each row agree, either with the array shut or in the background. The background work can be cancelled, and it is back within five minutes.",
        expert="PERC: full init or BGI. BGI can't be disabled for good.")),
    _r("speed", "count", "What people get of the disks' time", (81, 20.5, 17, 15.5), dict(
        novice="Drawn here, and not a part. Behind a shut door people get nothing. While the worker is among them they get some of the disks' time, and he gets the rest. Dell says that it is slower then and doesn't say by how much.",
        standard="Drawn here, not a part. While the background work runs, the array loses some speed. Dell gives no figure.",
        expert="Host share of drive time. Loss during BGI is stated by Dell and not quantified.")),
    _r("week", "calendar", "The first week: one line for each day, one square for each hour", (2, 41, 96, 16), dict(
        novice="Seven lines for seven days, with 24 squares in each. Orange hours were spent in front of a shut door. In yellow ones the disks were in use and the worker was still busy. Green means finished.",
        standard="The 168 hours of the first week, one line for each day. Orange: shut. Yellow: open, with the work still going on. Green: open and finished.",
        expert="168 h: offline, online with BGI, online and consistent."), grid=[24, 7]),
]

ANATOMY = IdeaAnatomy(
    id="perc-initialization", name="PERC initialization", tagline="What a server's disk controller does with a new array before it is really ready",
    height=59, left_caption="Who wants in", right_caption="Who does the work",
    kind_labels={"people": "users", "door": "access, not a part", "row": "one row", "rows": "the disks", "worker": "the controller", "count": "a comparison, not a part", "calendar": "the week, hour by hour"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="In a server several disks work as a team, so that one of them may die. For that a sum has to stand in every row that fits everything else in it. On new disks nothing fits yet, and somebody has to go once over every place. With "
               "large disks that takes days. The careful way keeps the door shut until it is done. The fast way opens after a minute and does the work afterwards, while people are already using the disks. Dell's servers arrive with the fast way. "
               "That is sensible, and it is good to know, because the disks are slower in the first days than they will ever be again.",
        plain="New disks that work as a team need one long pass over every row. Either nobody may use them until it is done, or they open after a minute and the pass goes on for days while they are in use, and slower.",
        standard="A new array on a PERC controller needs one pass over every row so that the parity agrees with the data. A full initialization does it with the array shut, for 100 hours in this story. A fast one opens the array within a minute "
                 "and leaves the pass to a background job that here takes 150 hours. Until then the array works and is slower. Whoever measures it in the first week measures the wrong thing.",
        technical="Full initialization overwrites all blocks with host access blocked and needs no BGI. Fast initialization overwrites the first and last 8 MB and is followed by BGI, which costs some performance, can't be disabled for good and takes "
                  "a new rate only on its next run. A reboot aborts a full initialization and starts BGI.",
        expert="Full init: offline, then clean. Fast init: online in seconds, BGI for days. Don't benchmark before BGI ends."),
    stats=[Stat(label="Fast way", value="2 to 3 seconds, up to a minute in an older guide"), Stat(label="Full way", value="1 to 2 minutes for each GB, by an older guide"), Stat(label="Background work begins", value="5 minutes after the fast way"),
           Stat(label="If it is cancelled", value="back within 5 minutes"), Stat(label="As Dell delivers it", value="the fast way"), Stat(label="In this story", value="8 disks, 6,000 GB, one week")],
)
