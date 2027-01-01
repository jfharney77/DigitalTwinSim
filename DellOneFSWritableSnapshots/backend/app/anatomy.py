"""The original, the frozen state beneath ten folders, and a stack of what is on the disks."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("original", "folder", "The real folder", (2, 2, 21, 15), dict(
        novice="The folder in which people do their daily work. It changes all the time, and the testers don't touch it.",
        standard="The folder in daily use, 10 TB in this story. Nothing that a tester writes ever gets here.",
        expert="Head of the source directory.")),
    _r("frozen", "frozen", "The frozen state", (2, 23, 21, 15), dict(
        novice="The folder as it was at one moment. Nobody can change it. The testers read from it whatever they haven't changed themselves.",
        standard="An ordinary snapshot, which can only be read. It is the floor under all ten folders. It takes room only for what has been overwritten in the original since.",
        expert="Backing read-only snapshot, locked by its writable children.")),
    _r("keys", "keys", "Keys in its lock", (2, 44, 21, 12), dict(
        novice="One key for each tester who still has a folder. As long as one key is in, the frozen state can't be thrown away. This is a picture, not a real lock.",
        standard="Drawn here: one key for each writable snapshot that still exists. The frozen state can't be deleted until all of them have gone.",
        expert="Lock held per writable snapshot."), grid=[10, 1]),
    _r("seen", "view", "What ten testers see, 1 TB in each square", (30, 2, 38, 38), dict(
        novice="One square for each terabyte that the ten testers can see in their folders. Blue is borrowed from the frozen state, green they have written themselves, and orange is a real copy.",
        standard="100 TB, ten for each tester. Blue is read from the frozen state, green is in the testers' own folders, orange is copied in full.",
        expert="100 TB logical: borrowed, own, copied."), grid=[10, 10]),
    _r("own", "view", "Their own pages", (30, 46, 38, 10), dict(
        novice="Everything that the ten have changed or added. Only this takes room for them, and each sees only their own.",
        standard="The blocks that the testers have written. Each tester's are in their own folder, and no other tester sees them.",
        expert="Redirected writes in the writable snapshot domains.")),
    _r("disks", "stack", "On the disks", (75, 2, 23, 54), dict(
        novice="What really takes up room, one on top of the other: the original at the bottom, then an old state if there is one, then what belongs to the testers.",
        standard="Drawn here, not a part: what is stored, in TB. The original is at the bottom, then the part of the frozen state that the original no longer shares, then the testers' data. Names, properties and protection aren't counted.",
        expert="Physical data, without metadata and protection overhead.")),
]

ANATOMY = IdeaAnatomy(
    id="writable-snapshots", name="OneFS writable snapshots", tagline="Folders that look like full copies and hold only what you change",
    height=58, left_caption="The cluster", right_caption="What takes up room",
    kind_labels={"folder": "the original", "frozen": "a snapshot", "keys": "what holds the snapshot", "view": "the testers' folders", "stack": "what is stored"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Ten people want to test something with real data, and the data are ten terabytes. Copying them ten times takes more than a day and a hundred terabytes. OneFS, the system of Dell's PowerScale storage, can do something else. Each gets a "
               "folder that looks like a full copy and is empty. What they read comes from a frozen state of the original, and only what they change is stored for them. It works well. What is easily forgotten is the frozen state. It has to stay "
               "until the last of the ten folders is gone, and while the real data move on, it grows into a second full copy.",
        plain="Ten testers each get a folder that looks like a full copy. They read from one frozen state and store only what they change. The frozen state can't be deleted until the last folder is gone, and it takes more and more room "
              "meanwhile.",
        standard="A writable snapshot in OneFS gives each user a folder that reads everything from an ordinary snapshot and keeps only changed blocks. Ten testers see 100 TB, and 3 TB of them exist. The snapshot beneath is locked as long "
                 "as one of the folders is there. As the original moves on, it turns into a second copy. A folder can't be brought up to date, only thrown away and made anew.",
        technical="OneFS 9.3 and later. Copy-on-write at block level, metadata written in full on access, backing snapshot locked for the lifetime. No refresh, no snapshots of it, no SyncIQ or NDMP, no deduplication. Managed by CLI and API.",
        expert="Near-free directory clones. Budget for the locked backing snapshot, metadata, and manual deletion."),
    stats=[Stat(label="Copied when it is made", value="nothing"), Stat(label="Stored afterwards", value="changed blocks, all names and properties"), Stat(label="The snapshot beneath", value="locked until the last one is gone"),
           Stat(label="Bringing it up to date", value="not possible, make a new one"), Stat(label="At a time", value="30, or 1,024 in another place of the paper"), Stat(label="Since", value="OneFS 9.3")],
)
