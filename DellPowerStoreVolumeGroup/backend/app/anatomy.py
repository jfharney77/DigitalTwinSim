"""Five volumes in a group, a picture of each below it, and the bookings that are whole."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_X = [4 + 12 * i for i in range(6)]


def _volume(i: int) -> IdeaRegion:
    if i == 0:
        return _r("journal", "volume", "Journal", (_X[0], 6, 10.5, 12.5), dict(
            novice="The diary of the database. Before it changes anything, it writes here what it is about to do.",
            standard="The volume with the journal. Every change is written here before the data are touched.",
            expert="Log volume, write-ahead."), parent="group")
    return _r(f"data-{i}", "volume", f"Data {i}", (_X[i], 6, 10.5, 12.5), dict(
        novice=f"One of four volumes with the data themselves. This is number {i}. A change arrives here a moment after it was written in the journal.",
        standard=f"Data volume {i} of four. It follows the journal by a fraction of a second.",
        expert=f"Data volume {i} of 4."), parent="group")


def _picture(i: int) -> IdeaRegion:
    name = "journal" if i == 0 else f"data-{i}"
    what = "the journal" if i == 0 else f"data volume {i}"
    return _r(f"picture-{name}", "picture", "Journal" if i == 0 else f"Data {i}", (_X[i], 30, 10.5, 12.5), dict(
        novice=f"The picture of {what}. The number says at which second it was taken.",
        standard=f"The snapshot of {what}, with the second at which it was taken. Green means that all five show the same second.",
        expert=f"Snapshot of {what}, with its timestamp."), parent="copy")


REGIONS = [
    _r("group", "group", "The volumes of the database", (2, 2, 74, 18.5), dict(
        novice="All the volumes that belong to this database. On the array one can tie them together as a group, and from then on they are photographed together.",
        standard="The volumes of one database, tied together as a volume group. All of them have to be on the same appliance of a cluster.",
        expert="Volume group, single appliance, write-order consistency on by default.")),
    *[_volume(i) for i in range(5)],
    _r("sixth", "volume", "Data 5", (_X[5], 6, 10.5, 12.5), dict(
        novice="A volume that doesn't exist yet in most of this story. When the database grows, somebody adds it. Older pictures of the group don't show it.",
        standard="A volume added later. Snapshots from before it can't be put back in place as long as it is in the group.",
        expert="Late joiner; breaks the membership match for older snapshots."), parent="group"),
    _r("copy", "album", "The copy", (2, 26, 74, 18.5), dict(
        novice="The five pictures together. Whether they are of any use depends on whether they show the same moment.",
        standard="The five snapshots. Taken in one instant they are one thing, and they can only be put back together. Taken one by one they are five things.",
        expert="Snapshot set of the group.")),
    *[_picture(i) for i in range(5)],
    _r("picture-sixth", "picture", "Data 5", (_X[5], 30, 10.5, 12.5), dict(
        novice="An empty place. The sixth volume joined after the pictures were taken, so there is none of it.",
        standard="There is no snapshot of the sixth volume, because it joined the group later.",
        expert="No member snapshot for the late joiner."), parent="copy"),
    _r("clone", "album", "A separate copy to work on", (2, 50, 74, 8), dict(
        novice="A second database made from the picture. One can open it, look things up in it and even write in it, and the real one doesn't notice.",
        standard="A thin clone: a copy of the group made from a snapshot, which can be read and written beside the original. It always has all the volumes that the snapshot has.",
        expert="Thin clone of the group snapshot, host-mountable.")),
    _r("shutter", "camera", "The shutter", (81, 2, 17, 15), dict(
        novice="Not a real part. It stands for the way the pictures are taken: one after the other, or all of them at the same instant.",
        standard="Drawn here, not a part. It stands for the setting called write-order consistency. It is on unless somebody turns it off.",
        expert="Write-order consistency flag.")),
    _r("bookings", "count", "1,000 bookings", (81, 21, 17, 37), dict(
        novice="One square for ten bookings. Green ones are whole in the copy. Orange ones are there by half: the data know of them, and the journal doesn't. Grey ones aren't in the copy.",
        standard="Drawn here, not a part: one cell for ten bookings. Green is whole in the copy, orange is in the data and not in the journal, grey isn't in the copy.",
        expert="100 cells of 10 transactions: committed, torn, absent."), grid=[10, 10]),
]

ANATOMY = IdeaAnatomy(
    id="volume-group", name="PowerStore volume group", tagline="One snapshot of several volumes, taken in the same instant",
    height=60, left_caption="On the storage array", right_caption="What the copy is worth",
    kind_labels={"group": "volume group", "volume": "volumes", "album": "what is made from the volumes", "picture": "snapshots, with their time", "camera": "a setting, drawn as a shutter", "count": "a count, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A database spreads its things over several volumes, pieces of storage that look like disks. In one it keeps a journal of everything it does, and the others hold the data. They have to fit together. If somebody "
               "takes a picture of each volume, one after the other, each picture is perfect, and still they don't fit: the last ones show bookings that the journal in the first doesn't know of. So on a PowerStore array the "
               "volumes can be put into a group. Then there is one shutter for all. The price comes later: they also go back all together.",
        plain="Five disks of one database are photographed in the same instant, so the pictures fit together. Taken one after the other they don't, even if each is perfect. In return, all five have to go back together.",
        standard="A volume group on a PowerStore takes the snapshots of all its volumes in the same instant. So a copy of a database is like the moment after a power cut, which every database can recover from. Snapshots taken one after the "
                 "other can hold bookings that are in the data and not in the journal. In return, such a copy goes back only as a whole, and only while the group has the same members.",
        technical="Write-order consistency, on by default, gives group snapshots at one point in time. Restore and refresh then act on all members and need matching membership. With it off, members can be restored singly and the set isn't "
                  "crash-consistent. All members sit on one appliance.",
        expert="Crash-consistent group snapshots by default; restore is all-or-nothing and needs identical membership."),
    stats=[Stat(label="Pictures", value="all volumes in the same instant"), Stat(label="Setting", value="on unless it is turned off"), Stat(label="Putting back", value="the whole group"),
           Stat(label="Members", value="the same as when it was taken"), Stat(label="Where", value="all on one appliance"), Stat(label="If only the group is deleted", value="its snapshots go too")],
)
