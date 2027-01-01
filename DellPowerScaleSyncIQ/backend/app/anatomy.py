"""Two folders in two towns with SyncIQ between them, drawn as blocks.

The squares are files, a hundred to each, and not disks. The list of changes and
the count of files that exist nowhere are drawn here to be seen; they are not parts.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import CHECK_S, FACTS, FILES, FILES_PER_SQUARE, SLIP_FILES
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("home", "folder", "The folder at home", (2, 2, 25, 34), dict(
        novice="The company's files, on a storage machine in its own building. Each square is a hundred files. A dark square is a hundred files that are not there.",
        standard=f"The source: a folder with {FILES:,} files on the PowerScale at home. One square is {FILES_PER_SQUARE} files.",
        expert=f"Source directory, {FILES_PER_SQUARE} files to a cell."), grid=[10, 10]),
    _r("people", "people", "The people who work with it", (2, 41, 25, 11), dict(
        novice="Everybody in the company. They make, change and delete files all day, and now and then somebody deletes the wrong ones.",
        standard="Users at home. A deletion by them looks the same to every program, whether it was meant or not.",
        expert="Clients of the source cluster.")),
    _r("rule", "program", "The rule", (33, 2, 16, 9), dict(
        novice="What SyncIQ has been told to do. There are two kinds: make the far side equal, or copy and never delete.",
        standard="The policy. \"Synchronize\" makes the far folder equal, deletions included. \"Copy\" carries over what is new and changed and deletes nothing.",
        expert="Policy action: synchronize or copy.")),
    _r("clock", "program", "Next run", (51, 2, 16, 9), dict(
        novice="When SyncIQ looks the next time. Between two runs nothing is compared and nothing is copied.",
        standard=f"The timetable. A run can start by the clock, or on every change, for which SyncIQ looks every {CHECK_S} seconds.",
        expert="Schedule, or change-triggered with a 10 s check.")),
    _r("synciq", "program", "SyncIQ", (33, 13.5, 34, 11), dict(
        novice="The program that this page is about. It compares, writes a list and carries it out on the other side. It doesn't ask why a file has gone.",
        standard="It compares the folder at home with how it looked at the last run and applies the differences to the far folder. It runs in the background, and nobody at home waits for it.",
        expert="Asynchronous, snapshot-based, policy-driven. Runs as jobs on both clusters.")),
    _r("slip-new", "list", "New", (33, 27, 10, 9), dict(
        novice="Files that were not there at the last run. They are made on the far side.",
        standard="Files made since the last run. They are created at the target.",
        expert="Creates.")),
    _r("slip-changed", "list", "Changed", (45, 27, 10, 9), dict(
        novice="Files somebody has worked on. The far side gets the new version. In this story there are none.",
        standard="Files changed since the last run. Only the changed parts travel. None in this story.",
        expert="Changed blocks. None here.")),
    _r("slip-gone", "list", "Gone", (57, 27, 10, 9), dict(
        novice="Files that were there at the last run and are not there now. They are removed on the far side as well.",
        standard="Files that have disappeared since the last run. Under \"synchronize\" they are deleted at the target. By default nothing there notes which ones they were.",
        expert="Deletes. Applied under synchronize; not recorded on the target by default.")),
    _r("nowhere", "ledger", "Files that exist nowhere", (33, 41, 34, 11), dict(
        novice="Not a part. It counts the files that can't be found in either town. The colored part shows how many of all files that is.",
        standard="Drawn here, not a part: the files that are in neither folder and in no snapshot. The filled part is their share of all files.",
        expert="Unrecoverable files as a share of the total. A count.") , gauge="right"),
    _r("far", "folder", "The copy in the other town", (73, 2, 25, 34), dict(
        novice="The second machine, far away. People can look at the files but not change them. Yellow squares are files that both towns have, blue ones are files that exist only here.",
        standard="The target: a folder on a second PowerScale. It is read-only while the rule stands. Yellow is what both towns have, blue is what home no longer has.",
        expert="Target directory, read-only under the policy association."), grid=[10, 10]),
    _r("who-writes", "far-side", "Who may write there", (73, 41, 11.5, 11), dict(
        novice="While all is well, only SyncIQ may change something on the far side. In an emergency that is lifted, and everybody can work there.",
        standard="Only the rule's own runs write to the far folder. After a disaster the target is set to allow writes and people work there.",
        expert="Target write protection; failover sets allow-writes.")),
    _r("pictures", "far-side", "Older snapshots", (86.5, 41, 11.5, 11), dict(
        novice="Pictures of how the folder looked an hour, a day or a week ago. They are not kept unless somebody buys and sets it up.",
        standard="Earlier states of the far folder. SyncIQ keeps one of its own and replaces it with each run. Keeping more needs a SnapshotIQ license.",
        expert="Archival target snapshots. SnapshotIQ license required; one failover snapshot is always kept.")),
]

ANATOMY = IdeaAnatomy(
    id="synciq", name="PowerScale SyncIQ", tagline="A program that keeps a folder in another town equal to the one at home",
    height=54, left_caption="At home", right_caption="In another town",
    kind_labels={"folder": "files, a hundred to a square", "people": "users", "program": "SyncIQ and its settings", "list": "what a run carries over", "ledger": "a count, not a part",
                 "far-side": "settings at the far side"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A company keeps its files in one town and a second copy in another. A program called SyncIQ keeps the two equal. At set times it looks at what is new, what has changed "
               "and what has gone, and does the same on the other side. If a building burns down, the other copy is there. If somebody deletes a file by mistake, that is copied too, "
               "and after the next run the file is gone in both towns.",
        plain="SyncIQ keeps a folder in another town equal to the one at home. It protects against a fire. It doesn't protect against a mistake, because it copies the mistake at the next "
              "run.",
        standard="SyncIQ is the replication program of Dell's PowerScale storage. It makes a folder on a second cluster equal to the one at home, by the clock or on every change. New files are "
                 "made there, changed ones are changed, and deleted ones are deleted. It is a mirror for the day a building is lost. It keeps no memory of what was there before, unless "
                 "snapshots are kept over there as well.",
        technical="Policy-based asynchronous replication between PowerScale clusters. A synchronize policy propagates deletes on the next job, and the target keeps one failover snapshot. "
                  "Point-in-time recovery needs archival target snapshots with SnapshotIQ, or a copy policy.",
        expert="Async, snapshot-diff, synchronize or copy. Synchronize replicates deletes; no history without target SnapshotIQ."),
    stats=[Stat(label="Kinds of rule", value="synchronize, or copy"), Stat(label="Starts", value=f"by the clock, or on every change (a look every {CHECK_S} s)"),
           Stat(label="Snapshots kept at the far side", value="1, replaced on each run"), Stat(label="To keep more", value="SnapshotIQ license at the far side"),
           Stat(label="Files in this story", value=f"{FILES:,}, of which {SLIP_FILES} are deleted by mistake")],
)
