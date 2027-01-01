"""Eight disks as shelves of cells, the controller that walks along them, and a spare disk."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import DISKS, FACTS, ROWS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_DISK = dict(novice="One hard disk, drawn as a shelf with sixteen places. Yellow is read every day, dark is dusty and never read. Blue is a bad place that nobody knows about, green one that was mended, and orange one that is lost "
                    "for good.",
             standard="One hard disk as a shelf of sixteen cells. Yellow: in daily use. Dark: never read. Blue: bad, and nobody knows. Green: mended. Orange: lost for good.",
             expert="One HDD: hot, cold, latent error, repaired, lost.")

REGIONS = [
    _r("array", "array", "Eight disks. Cells at the same height belong together", (2, 2, 74.3, 44), dict(
        novice="The eight disks of one array, which is a team of disks that covers for a dead one. The eight cells at the same height form a row, and any seven of them can work out the eighth.",
        standard="One array of eight hard disks. Each row of cells across all eight belongs together, so that a missing part can be worked out from the others.",
        expert="8-drive virtual disk, one stripe per row.")),
    *[_r(f"disk-{i + 1}", "shelf", f"Disk {i + 1}", (3.4 + 9.05 * i, 5.8, 8.2, 38.8), _DISK, parent="array", grid=[1, ROWS]) for i in range(DISKS)],
    _r("controller", "walker", "PERC controller", (2, 51, 74.3, 9), dict(
        novice="A card in the server that looks after the disks. It spreads what is written over all eight, works out what is missing, and goes on the weekly walk. When the server has much to do, it walks more slowly.",
        standard="The RAID controller. It joins the disks into an array, rebuilds a dead one, and runs Patrol Read in the background with whatever time the real work leaves.",
        expert="PERC: RAID engine, rebuild, Patrol Read with I/O-dependent rate.")),
    _r("walk", "calendar", "The walk", (81, 2, 17, 13), dict(
        novice="The rule that says how often the controller reads all the disks through. As delivered it is every seven days for hard disks. It can also be started by hand or switched off.",
        standard="Patrol Read's timetable: by itself every seven days on hard disks as delivered, or by hand, or off.",
        expert="Patrol Read mode: auto (7 days), manual, disabled.")),
    _r("oldest", "count", "Oldest spot that nobody knows", (81, 18, 17, 13), dict(
        novice="A count, not a part. It says how long the oldest unknown bad place has been there. The longer, the more of them can pile up.",
        standard="Drawn here, not a part: how long the oldest undiscovered spot has been bad.",
        expert="Age of the oldest undetected latent error.")),
    _r("lost", "count", "Spots lost for good", (81, 34, 17, 13), dict(
        novice="A count, not a part. It fills up with the places that nobody can work out any more. What stood there is gone, unless there is a backup.",
        standard="Drawn here, not a part: spots that can't be worked out any more. Only a backup still has them.",
        expert="Unrecoverable stripes after the rebuild."), gauge="up"),
    _r("spare-disk", "shelf", "Spare disk", (81, 51, 17, 9), dict(
        novice="A ninth disk that has nothing to do until one of the eight dies. Then it is filled with what the dead one held. The walk reads it too, so that it is well on that day.",
        standard="A hot spare. It takes the place of a dead disk and is filled from the others. Patrol Read reads it too.",
        expert="Global hot spare, included in the patrol.")),
]

ANATOMY = IdeaAnatomy(
    id="perc-patrol-read", name="PERC Patrol Read", tagline="A weekly reading of every hard disk in a server, from end to end",
    height=62, left_caption="The array", right_caption="What is counted",
    kind_labels={"array": "the team of disks", "shelf": "disks", "walker": "the controller", "calendar": "the timetable", "count": "a count, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="In a server several disks work as a team, so that one of them may die. The others can then work out what was on it. But they need every single corner for that, and in some corners nobody has looked for years. If one "
               "of them has gone bad in the meantime, it is found out on the worst day of all. So the controller reads all the disks through once a week, while everybody is well, and mends what it finds. It is dull work, and what "
               "one gets from it is something that doesn't happen.",
        plain="Disks that work as a team can mend each other's bad spots, but only while none of them is dead. So the controller reads every disk through once a week and looks for bad spots in good time.",
        standard="Patrol Read is a background job of Dell's PERC controllers. By default it reads every hard disk of an array through every seven days, finds spots that have gone bad unnoticed and mends them from the other disks. In "
                 "this story of twelve spots in three years, a dead disk costs one of them and not all twelve. It can't save what goes bad between the last walk and the dead disk. For that it takes RAID 6.",
        technical="A media scan over all configured SAS and SATA hard drives and hot spares, automatic every seven days, throttled by foreground I/O. It repairs latent sector errors while redundancy is intact, so a later RAID 5 "
                  "rebuild doesn't meet them. Exposure is reduced to one interval, and RAID 6 covers the rest.",
        expert="Background media scan on PERC, auto every 7 days, HDD only by default. Cuts punctures on RAID 5 rebuilds to errors younger than one interval."),
    stats=[Stat(label="Runs", value="every 7 days by itself, as delivered"), Stat(label="Reads", value="hard disks in an array, and their spares"), Stat(label="On SSDs", value="off as delivered"),
           Stat(label="When the server is busy", value="takes less for itself"), Stat(label="In this story", value="8 disks, 12 bad spots in 3 years")],
)
