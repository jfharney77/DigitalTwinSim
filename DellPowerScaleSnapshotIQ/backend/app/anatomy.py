"""A shelf of 200 terabytes, the seven snapshots above it, and what people see beside it."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_NAMES = ("Oldest", "2nd", "3rd", "4th", "5th", "6th", "Newest")
_SNAPSHOT = dict(novice="One night's promise: all that was on the disk at that midnight can be fetched back for a week. The letters say which night. In yellow it still holds the files that were deleted. In blue it holds nothing that is not in the folders as "
                        "well. The thread below it is its grip on the files.",
                 standard="One nightly snapshot, with the day it was made. Yellow: it holds the deleted files. Blue: it holds nothing that isn't in the folders too. The thread below it is its grip on the files, and a deleted snapshot's thread is cut.",
                 expert="One daily snapshot. Yellow: references the deleted blocks. Blue: does not.")

REGIONS = [
    _r("schedule", "rule", "A snapshot at midnight, kept a week", (2, 2, 20, 9), dict(
        novice="The rule that somebody set up once: make a snapshot every night, and forget it after a week.",
        standard="The schedule: one snapshot a night, each kept for a week. That makes seven at any time.",
        expert="Daily schedule, seven-day expiry.")),
    *[_r(f"snapshot-{i + 1}", "sheet", name, (26 + 10.4 * i, 2, 9.6, 9), _SNAPSHOT) for i, name in enumerate(_NAMES)],
    _r("disks", "health", "Disks that work", (2, 13, 20, 8), dict(
        novice="Whether all drives in the cluster are in order. If one is broken, the cleaning job doesn't start.",
        standard="The state of the cluster. The job that clears up runs only when no disk and no node is missing.",
        expert="Cluster health; gates SnapshotDelete.")),
    _r("people", "folder", "What people see in their folders", (2, 23, 20, 8.5), dict(
        novice="The files as people see them. What is deleted is gone from here at once.",
        standard="The files in the folders. A deleted file is gone from here at once, whatever happens on the disks.",
        expert="HEAD, logical view.")),
    _r("free", "count", "Free space on the cluster", (2, 33.5, 20, 8.5), dict(
        novice="The number that everybody looks at when the disk is nearly full.",
        standard="What the cluster reports as free. It also has a figure for the space held by snapshots, and that one explains the riddle.",
        expert="Available capacity. Compare with the snapshot usage counter."), gauge="right"),
    _r("job", "job", "The job that clears up", (2, 44, 20, 8), dict(
        novice="A cleaner who gives back the space once a snapshot is gone. It works at its own pace, and only while every drive is in order.",
        standard="A deleted snapshot is first only marked. This job then gives the space back.",
        expert="SnapshotDelete job.")),
    _r("shelf", "cabinet", "The disks: one square, one terabyte", (26, 17, 72, 35), dict(
        novice="The real disks. Blue squares are files in the folders. Yellow ones have been deleted and are still kept for the snapshots. Green ones are free.",
        standard="The cluster's 200 TB. Blue: in the folders. Yellow: deleted, and held by snapshots alone. Green: free.",
        expert="Physical capacity. Blue HEAD, yellow snapshot-only, green free."), grid=[20, 10]),
]

ANATOMY = IdeaAnatomy(
    id="snapshotiq", name="PowerScale SnapshotIQ", tagline="Nightly snapshots of a shared storage cluster",
    height=54, left_caption="What people see", right_caption="What is on the disks, and who holds on to it",
    kind_labels={"rule": "the schedule", "sheet": "snapshots", "health": "state of the disks", "folder": "the folders", "count": "free space", "job": "the cleaning job", "cabinet": "the disks"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="PowerScale is a large disk that a whole organization shares. SnapshotIQ is the part of it that makes a promise every night: whatever is here now, you can have back for a week. It doesn't copy anything. It just refuses to let go. That is "
               "a rescue for someone who deletes the wrong folder. It is a puzzle for someone who deletes old files to make room, because the files disappear and the disk stays just as full. The space comes back when the last promise that "
               "covers those files has run out.",
        plain="SnapshotIQ keeps deleted files for as long as a snapshot from before the deletion exists. That saves people from their own mistakes. It also means that clearing out a full disk frees nothing on the same day.",
        standard="SnapshotIQ makes snapshots of folders on a PowerScale cluster. A snapshot copies nothing and holds on to what is there. When 40 TB are deleted, they leave the folders and stay on the disks until the last snapshot that holds them is gone "
                 "and a job has cleared up. Deleting the newest snapshots does not help, because the older ones hold the same files.",
        technical="Snapshots reference blocks. Deletion moves ownership from HEAD to the newest snapshot, and space returns when no snapshot references the blocks and SnapshotDelete has completed, which needs a healthy cluster. Copying a file back allocates "
                  "again; cloning doesn't.",
        expert="Deleted is not freed: capacity returns after the last referencing snapshot expires and SnapshotDelete runs. Delete oldest first."),
    stats=[Stat(label="The cluster in the story", value="200 TB, 180 in use"), Stat(label="Snapshots", value="one a night, kept a week"), Stat(label="Most in a cluster", value="20,000"), Stat(label="Advised for a folder", value="1,024 at most"),
           Stat(label="Space when made", value="almost none"), Stat(label="Order of deletion", value="oldest first")],
)
