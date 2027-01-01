"""Four disks, a spare, a new one, the card under them, and a strip of 48 hours."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import COPY_HOURS, DISKS, FACTS, REBUILD_HOURS, WINDOW_HOURS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_DISK = dict(novice="One of the four hard disks of the team. Green is well. When it turns blue, it is being read from end to end to work out what the dead disk held.",
             standard="A healthy disk of the array, 4 TB. Blue means that it is read in full for a rebuild.",
             expert="Surviving member. Blue: rebuild source.")

REGIONS = [
    _r("array", "team", "An array of four disks", (2, 2, 50, 27), dict(
        novice="Four disks that work as a team. What they hold is spread over all of them, with a little extra, so that any three can work out the fourth. If two are missing at the same time, everything is gone.",
        standard="RAID 5 over four disks of 4 TB. Any three hold enough to work out the fourth. Two missing at once means that all is lost.",
        expert="RAID 5 virtual disk, 3+1.")),
    *[_r(f"disk-{i + 1}", "disk", f"Disk {i + 1}", (3.4 + 12 * i, 6, 11.2, 21.6), _DISK, parent="array", grid=[2, 5]) for i in range(DISKS - 1)],
    _r("disk-4", "disk", "Disk 4", (39.4, 6, 11.2, 21.6), dict(
        novice="The disk that has given a warning. It still runs and still holds everything. Each cell stands for a tenth of what is on it.",
        standard="The disk with the predicted failure. It is readable until it dies, and the card can copy it for as long as that.",
        expert="Drive in predictive failure: source of the Replace Member."), parent="array", grid=[2, 5]),
    _r("spare", "disk", "Spare disk", (62, 6, 14, 21.6), dict(
        novice="A fifth disk that is in the server and has nothing to do until it is needed. Without it the card can't copy anything, because there is no place to copy to.",
        standard="A hot spare. Replace Member needs one that would also do for a rebuild. Yellow cells were copied, blue ones worked out.",
        expert="Hot spare, the only valid automatic target."), grid=[2, 5]),
    _r("new-disk", "disk", "New disk", (84, 6, 14, 21.6), dict(
        novice="A disk that is bought and put into the place of the dead one. Once it has been filled, the spare can go back to waiting.",
        standard="The replacement, put into the old disk's slot. The card fills it from the spare, and the spare is free again.",
        expert="Replacement drive in the original slot; triggers the copy-back."), grid=[2, 5]),
    _r("controller", "walker", "PERC, the card that looks after the disks", (2, 35, 74, 8), dict(
        novice="A card in the server that all the disks hang on. It spreads the data, hears their warnings, and either copies a disk or works it out from the others.",
        standard="The RAID controller. It gets the disk's warning and does both jobs: the copy, which reads one disk, and the rebuild, which reads all the others.",
        expert="PERC: Replace Member and rebuild engine.")),
    _r("setting", "option", "At a warning", (84, 35, 14, 8), dict(
        novice="A setting that somebody has to switch on in Dell's storage program. It says what the card does at a warning: wait, or copy.",
        standard="The setting \"Auto replace member on predictive failure\". Dell describes how to switch it on in its storage management program.",
        expert="Auto Replace Member on Predictive Failure: enabled per controller in OMSA.")),
    _r("hours", "strip", "The 48 hours after the warning, one cell for each", (2, 47, 74, 10), dict(
        novice="Two days drawn as 48 cells, from left to right. Green: all is covered. Yellow: all is covered, and the sick disk is being copied. Orange: a disk is missing, and if another one dies now, everything is gone.",
        standard="Drawn here, not a part: the two days hour by hour. Green is protected, yellow protected and copying, orange without protection.",
        expert="Timeline: optimal, optimal with copy running, degraded."), grid=[WINDOW_HOURS, 1]),
    _r("read", "count", "Read for it", (84, 47, 14, 10), dict(
        novice="A count, not a part. It says how much had to be read from the disks to fill the new one. A copy reads one disk, and working it out reads three.",
        standard="Drawn here, not a part: the TB read from all disks for the replacement. The full bar stands for 16 TB.",
        expert="Total read volume, full scale 16 TB."), gauge="right"),
]

ANATOMY = IdeaAnatomy(
    id="perc-replace-member", name="PERC Replace Member", tagline="A RAID card that copies a failing disk while it still runs",
    height=59, left_caption="The array", right_caption="Where the data goes",
    kind_labels={"team": "the team of disks", "disk": "disks", "walker": "the RAID card", "option": "a setting", "strip": "time, not a part", "count": "a count, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="In a server several disks work as a team, so that one of them may die. But once it is dead, the others have to work hard for hours to fill a new disk, and until that is done no second one may fail. Many disks give a "
               "warning before they die. Dell's card can use this time. It copies the sick disk to a spare one while it still runs, and only then calls it dead. The team is never one short. If the sick disk dies before the copy "
               "is done, the old way is still there.",
        plain="When a disk in a server warns that it will fail, the card can copy it to a spare disk at once, while it still runs. So the data is never without protection, unless the disk dies before the copy is done.",
        standard="Replace Member is a function of Dell's PERC cards. At a disk's first warning it copies that disk to a hot spare and marks it as failed only when the copy is complete. The array never loses its protection, and one disk "
                 "is read where a rebuild reads all the others. It has to be switched on, it needs a spare, and it works only if the sick disk lives as long as the copy takes.",
        technical="On a SMART predictive failure the controller runs a disk-to-disk copy to a qualifying hot spare and fails the source on completion, so the virtual disk stays optimal. If the source dies first, a normal rebuild follows. "
                  "A new drive in the slot triggers the copy-back.",
        expert="Predictive-failure copy to a hot spare: 1 source read instead of n−1, no degraded window, bounded by the source's remaining life."),
    stats=[Stat(label="Starts", value="at the first SMART error, if switched on"), Stat(label="Needs", value="a hot spare"), Stat(label="Old disk marked failed", value="only after the copy"),
           Stat(label="A copy here", value=f"4 TB, {COPY_HOURS} hours"), Stat(label="A rebuild here", value=f"12 TB, {REBUILD_HOURS} hours")],
)
