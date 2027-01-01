"""200 TB, seven snapshots, and 40 TB that are deleted and stay.

The ledger splits the cluster into what is in the folders, what only snapshots
still hold, and what is free. Day 0 is the Monday of the clear-out; a snapshot is
made at midnight and kept for a week.
"""

from __future__ import annotations

from typing import Iterable

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BY_HAND, CLUSTER_TB, DELETED_TB, FETCHED_TB, IN_USE_TB, KEEP_DAYS
from .leveling import L

ACT_PHASE = "hold"
ACT_TITLE = "Delete 40 TB, and look at the free space"
INTRO = L(
    novice="A snapshot is a promise about a shared disk: everything in this folder can be fetched back for a week, even if somebody deletes it. Watch what happens when the disk is nearly full and somebody clears out a lot of old files to make "
           "room. The files are gone from the folder, and the free space doesn't change.",
    standard="SnapshotIQ makes a snapshot of a folder every night and keeps it for a week. It holds on to whatever was there. So 40 TB that are deleted leave the folder and stay on the disks until the last snapshot that holds them is gone.",
    expert="Deleted blocks pass from HEAD to the snapshots. Capacity returns only when the last referencing snapshot is deleted and SnapshotDelete has run.")

DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
WHOLE = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def alive(day: int, removed: Iterable[int] = ()) -> list[int]:
    """The snapshots there are on a day, oldest first, named by the day they were made on."""
    gone = set(removed)
    return [s for s in range(day - KEEP_DAYS + 1, day + 1) if s not in gone]


def holds(snapshot: int) -> bool:
    """A snapshot holds the deleted files if it was made before the clear-out on the afternoon of day 0."""
    return snapshot <= 0


def held(day: int, removed: Iterable[int] = (), healthy: bool = True) -> int:
    """Terabytes that are deleted and still on the disks. The job that clears up needs every disk to work."""
    return DELETED_TB if any(map(holds, alive(day, removed))) or not healthy else 0


def free_from(removed: Iterable[int] = ()) -> int:
    """The first day on which nothing holds the deleted files any more."""
    return next(d for d in range(0, 2 * KEEP_DAYS) if not any(map(holds, alive(d, removed))))


def book(folders: int, only_snapshots: int):
    return ledger("What the cluster is filled with", "TB", [("In the folders", folders), ("Held only by snapshots", only_snapshots), ("Free", CLUSTER_TB - folders - only_snapshots)], "The cluster", "illustrative")


def _step(label: str, when: str, day: int, folders: int, prose: dict[str, str], *, removed: tuple[int, ...] = (), cleared: bool = True, act: str = "", hold: int = 3) -> dict:
    here = alive(day)
    keep = alive(day, removed)
    stuck = held(day, removed) if cleared else 0
    free = CLUSTER_TB - folders - stuck
    looks, lines = [], []
    for i, s in enumerate(here):
        rid = f"snapshot-{i + 1}"
        if s not in keep:
            looks.append(look(rid, "deleted", tone="off"))
            lines.append(line(rid, "shelf", tone="off", weight=0.15, moving=False))
            continue
        gripping = cleared and holds(s)
        looks.append(look(rid, DAYS[s % 7], tone="on" if gripping else "second"))
        lines.append(line(rid, "shelf", tone="on" if gripping else "second", weight=0.15))
    looks += [
        look("shelf", f"{stuck} TB held, {free} TB free" if stuck else f"{free} TB free", tone="on" if stuck else "good", cells=[("second", folders), ("on", stuck), ("good", free)]),
        look("people", f"{folders} TB", tone="second"),
        look("free", f"{free} TB", tone="warn" if free <= 20 else "good", fill=free / CLUSTER_TB),
        look("schedule", "every night", tone="second"),
        look("disks", "all of them", tone="good"),
        look("job", "cleared up" if act == "clear" else "0 TB freed" if removed else "nothing to do", tone="good" if act == "clear" else "off"),
    ]
    if act == "fetch":
        lines.append(line("shelf", "people", tone="second", weight=0.4))
    if act == "clear":
        lines.append(line("job", "shelf", tone="good", weight=0.4))
    lit = ["shelf", "people", "free", *[f"snapshot-{i + 1}" for i, s in enumerate(here) if s in keep], *(["job", "disks"] if act == "clear" else [])]
    grips = sum(holds(s) for s in keep) if cleared else 0
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(folders, stuck),
                readouts=[readout("snapshots", str(len(keep))), readout("of them, holding the deleted files", str(grips))])


def simulate() -> list[IdeaState]:
    newest = tuple(alive(1)[-BY_HAND:])
    after = IN_USE_TB - DELETED_TB
    names = [f"snapshot-{i + 1}" for i in range(KEEP_DAYS)]
    return number([
        step(L, SETUP, "A big disk that many people share", dict(
            novice="PowerScale is one large disk for a whole organization, made of many drives. Here it has room for 200 terabytes, one square for each. Blue squares are files that people see in their folders. Green squares are free, and "
                   "there are only twenty of them.",
            standard="A PowerScale cluster with room for 200 TB, one square a terabyte. 180 TB are in people's folders, in blue. 20 TB are free, in green.",
            expert="200 TB cluster, 180 used, 20 free. One cell is 1 TB."),
             when="Sunday", lit=["shelf", "people", "free"], looks=[look("shelf", "20 TB free", tone="second", cells=[("second", IN_USE_TB), ("good", CLUSTER_TB - IN_USE_TB)]), look("people", "180 TB", tone="second")]),
        step(L, SETUP, "A promise every night", dict(
            novice="Every midnight the cluster makes a snapshot, a note of everything that is there. It copies nothing, so it costs nothing. It only promises that all of this can be fetched back for a week. After a week the oldest promise "
                   "runs out, so there are always seven.",
            standard="Every night at midnight SnapshotIQ makes a snapshot and keeps it for a week, as Dell suggests for daily ones. Nothing is copied. A snapshot holds on to what is there, so on the day it is made it takes up almost "
                     "no space.",
            expert="Daily schedule, one-week expiry, seven retained. Creation is metadata only."),
             when="every night", lit=["schedule", *names],
             looks=[look("schedule", "every night", tone="second"), *[look(n, DAYS[s % 7], tone="second") for n, s in zip(names, alive(0))]]),
        _step("Nearly full", "Monday, 09:00", 0, IN_USE_TB, dict(
            novice="It is Monday. Only 20 of the 200 terabytes are free, and somebody is asked to make room. There are seven snapshots, one for each night of the past week.",
            standard="180 TB are in the folders and 20 are free. Seven snapshots exist, from last Tuesday to this Monday. They hold nothing yet that isn't in the folders as well.",
            expert="180 in HEAD, 0 snapshot-only, 20 free. Seven dailies."), cleared=False),
        _step("40 TB are deleted", "Monday, 15:00", 0, after, dict(
            novice="Old projects of 40 terabytes are deleted. They vanish from the folders. But look at the free space: it is still 20. The deleted files are the yellow squares. All seven snapshots were made while the files were there, and each of them "
                   "promised to keep them.",
            standard="40 TB are deleted and are gone from the folders. The free space still reads 20 TB. The 40 TB are now held by the snapshots alone, in yellow, and all seven hold them.",
            expert="HEAD drops to 140. The 40 TB become snapshot-only, referenced by all seven. Free unchanged."), hold=5),
        _step("Somebody misses a project", "Tuesday, 10:00", 1, after + FETCHED_TB, dict(
            novice="On Tuesday a colleague is missing one of the projects. They open the hidden folder and copy it back, 10 terabytes, without asking anybody. This is what the promise is for. The copy takes up new space, so now only 10 are free. Last night's "
                   "new snapshot, in blue, was made after the clear-out and holds none of the old files.",
            standard="A colleague copies 10 TB back out of the hidden folder .snapshot. A plain copy takes the space a second time, so the free space falls to 10 TB. A clone would have taken none. Tuesday's own snapshot was made after the clear-out and "
                     "doesn't hold the old files.",
            expert="10 TB restored with a copy: 10 TB new allocation. A clone from the snapshot would have shared the blocks."), act="fetch"),
        _step("The three newest are thrown away", "Tuesday, 11:00", 1, after + FETCHED_TB, dict(
            novice="The disk is fuller than before, so somebody deletes the three newest snapshots. Nothing happens. The four older ones hold the same files. The only thing gained is time: the last of these four runs out on Saturday, and otherwise it would "
                   "have been Monday.",
            standard="Three snapshots are deleted by hand, the newest ones. Nothing gets free, because four older ones still hold the same 40 TB. It only brings the day forward: the last of the four runs out on Saturday and not on Monday.",
            expert="Newest three deleted: 0 TB freed, four older references remain. Release moves from Monday to Saturday."), removed=newest),
        _step("The last promise has run out", "next Tuesday", KEEP_DAYS + 1, after + FETCHED_TB, dict(
            novice="A week later every snapshot from before the clear-out is gone. A cleaning job has gone round and given the squares back. Now 50 terabytes are free. The job only works while every disk is in order. With one broken it would have "
                   "waited.",
            standard="All snapshots that held the old files have run out, and the job that clears up has been round: 50 TB are free. It runs only while no disk and no node is missing. The price of the promise was a full cluster for most of a "
                     "week.",
            expert="No references left, SnapshotDelete complete, 40 TB returned, 50 free. The job is blocked on a degraded cluster."), act="clear", hold=4),
    ])


_HAND = {"none": (), "newest": tuple(alive(0)[-BY_HAND:]), "oldest": tuple(alive(0)[:BY_HAND]), "all": tuple(alive(0))}


def _answer(day: int, hand: str, healthy: bool):
    removed = _HAND[hand]
    after = IN_USE_TB - DELETED_TB
    stuck = held(day, removed, healthy)
    left = sum(map(holds, alive(day, removed)))
    last = free_from(removed)
    if left:
        one = left == 1
        said = (f"Still {stuck} TB held by {left} snapshot{'' if one else 's'} from before the clear-out. The last of them runs out in {last - day} day{'' if last - day == 1 else 's'}, on {WHOLE[last % 7]}.")
        tone = "on"
    elif stuck:
        said, tone = "No snapshot holds the files any more, and still nothing is free. The job that clears up waits until the broken disk is replaced.", "warn"
    else:
        said, tone = f"The {DELETED_TB} TB are free again. No snapshot from before the clear-out is left, and so nobody can fetch the files back.", "good"
    return book(after, stuck), said, tone


WHAT_IF = what_if(
    "When does the space come back?",
    L(novice="The 40 terabytes were deleted on Monday. Choose how many days have passed and which snapshots were deleted by hand right after the clear-out. Then break a disk.",
      standard="Days since the clear-out, snapshots deleted by hand on the same day, and the state of the disks. Only when the last snapshot that holds the files is gone, and every disk works, does the space come back.",
      expert="Days since deletion, manual snapshot deletion, cluster health. Release needs zero references and a healthy cluster."),
    [("day", "Days since the clear-out", [(str(d), d) for d in range(9)], 2),
     ("hand", "Deleted by hand on that Monday", [("No snapshot", "none"), ("The three newest", "newest"), ("The three oldest", "oldest"), ("All seven", "all")], 0),
     ("disks", "Disks", [("All working", True), ("One broken", False)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Gone from the folders, and held by snapshots",
    second="In the folders, and the snapshots of it",
    good="Free, or in working order",
    warn="Little room left",
    off="Deleted, or with nothing to do",
    ledger={"In the folders": "second", "Held only by snapshots": "on", "Free": "good"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
