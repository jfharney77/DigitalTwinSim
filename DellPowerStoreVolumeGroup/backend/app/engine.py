"""1,000 bookings, and how many of them are whole in a copy of five volumes.

A booking is written in the journal first and in the data right after. What was
made between the picture of the journal and the last picture of the data is in the
copy only by half. With one shutter there is no time in between.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BOOKING_SECONDS, BOOKINGS, PER_SECOND, SPREAD_SECONDS, VOLUMES
from .leveling import L

ACT_PHASE = "one-shutter"
ACT_TITLE = "Copy five volumes, and count the bookings that are whole"
INTRO = L(
    novice="A storage array can take a snapshot, a picture of a disk as it is at one moment. A database keeps its things on several disks, and they have to fit together. See what happens when five disks are photographed one after "
           "the other, each picture sharp, and what changes with one shutter for all five.",
    standard="A database writes each change in a journal first and then in the data, and the two are on different volumes. Snapshots of the volumes taken one after the other don't fit together. In a PowerStore volume group they "
             "are all taken in the same instant, and they all go back together.",
    expert="Write-order consistent volume group snapshots against per-volume ones: torn transactions, restore granularity and membership.")

NAMES = ("journal", "data-1", "data-2", "data-3", "data-4")


def under_way(per_second: int) -> int:
    """Bookings that have begun and aren't finished, at any moment."""
    return round(per_second * BOOKING_SECONDS)


def copy(spread: float, per_second: int = PER_SECOND) -> tuple[int, int, int]:
    """Bookings whole in the copy, in it by half, and not in it.

    ``spread`` is the time between the first picture, of the journal, and the last
    one. What was made in between is in the data and not in the journal."""
    missing = under_way(per_second)
    half = min(BOOKINGS - missing, round(per_second * spread))
    return BOOKINGS - missing - half, half, missing


def taken_at(spread: float) -> list[float]:
    """The second at which each of the five pictures is taken; the last one always at second 5."""
    end = BOOKINGS / PER_SECOND
    return [end - spread + spread * i / (VOLUMES - 1) for i in range(VOLUMES)]


def goes_back(one_shutter: bool, same_members: bool) -> str:
    """What can be put back in place from the snapshot."""
    return "nothing" if one_shutter and not same_members else "all five" if one_shutter else "one by one"


def book(parts: tuple[int, int, int]):
    return ledger("The 1,000 bookings", "bookings", [("Whole in the copy", parts[0]), ("Half in the copy", parts[1]), ("Not in the copy", parts[2])], "All bookings made", "arithmetic")


NO_COPY = (0, 0, BOOKINGS)


def _step(label: str, when: str, parts: tuple[int, int, int], prose: dict[str, str], *, spread: float | None, shutter: tuple[str, str], volumes: dict[str, tuple[str, str]] | None = None,
          act: str = "", sixth: bool = False, back: str, hold: int = 3) -> dict:
    """``act`` is what runs between the blocks: "copy", "restore" or "clone"."""
    whole, half, missing = parts
    lit = ["group", "bookings", "shutter", *NAMES]
    looks = [look("shutter", *shutter)]
    said = volumes or {}
    for name in NAMES:
        looks.append(look(name, *said.get(name, ("live", "on"))))
    lines = []
    if spread is not None:
        fits = spread == 0
        lit += ["copy", *[f"picture-{n}" for n in NAMES]]
        for name, at in zip(NAMES, taken_at(spread)):
            looks.append(look(f"picture-{name}", f"{at:.2f} s", tone="good" if fits else "warn"))
            if act == "copy":
                lines.append(line(name, f"picture-{name}", tone="on", weight=0.4))
            elif act == "restore":
                lines.append(line(f"picture-{name}", name, tone="second", weight=0.4))
    if sixth:
        lit += ["sixth", "picture-sixth"]
        looks += [look("sixth", "new", tone="warn"), look("picture-sixth", "missing", tone="warn")]
    if act == "clone":
        lit.append("clone")
        looks.append(look("clone", "all five, open for work", tone="second"))
        lines.append(line("copy", "clone", tone="second", weight=0.7))
    looks.append(look("bookings", f"{half} half" if half else f"{whole} whole" if whole else "no copy", tone="warn" if half else "good" if whole else "off",
                      cells=[("good", whole // 10), ("warn", half // 10), ("off", missing // 10)]))
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(parts),
                readouts=[readout("can be put back in place", back), readout("time between first and last picture", "no picture yet" if spread is None else f"{spread:g} seconds")])


def simulate() -> list[IdeaState]:
    apart, one = copy(SPREAD_SECONDS), copy(0)
    set_back = {n: ("goes back", "second") for n in NAMES} | {"data-3": ("ruined", "warn")}
    return number([
        step(L, SETUP, "A database on five volumes", dict(
            novice="A volume is a piece of storage that a computer sees as a disk. This database has five. On the first is its journal, a kind of diary, and on the other four are the data: who has booked what, and who owes what.",
            standard="A database keeps its things on five volumes of a storage array: the journal on the first, the data on the other four.",
            expert="Five volumes on one PowerStore appliance: one log LUN, four data LUNs."),
             when="an ordinary day", lit=["group", *NAMES], looks=[look(n, "live") for n in NAMES]),
        step(L, SETUP, "First the journal, then the data", dict(
            novice="Before the database changes anything, it writes in the journal what it is about to do. If the power goes, it reads the journal and knows what was half done. This works because the journal is always ahead of the data, "
                   "never behind. A booking takes a twentieth of a second, so 10 are under way at any moment.",
            standard=f"Every booking goes into the journal first and into the data right after. After a power cut the database reads the journal and finishes or undoes what was under way. So the data must never know of a booking that the "
                     f"journal doesn't. Here there are {PER_SECOND} bookings a second, and {under_way(PER_SECOND)} are under way at any moment.",
            expert=f"Write-ahead logging: log before data, redo on recovery. {PER_SECOND} transactions/s, {under_way(PER_SECOND)} in flight."),
             when="the same day", lit=["group", *NAMES], looks=[look("journal", "written first"), *[look(n, "after it") for n in NAMES[1:]]]),
        _step("Five seconds of work, and no copy yet", "second 5", NO_COPY, dict(
            novice=f"In five seconds {BOOKINGS:,} bookings have been made. Each square on the right stands for ten of them. If a disk broke now, all of them would be gone, because there is no copy yet.",
            standard=f"{BOOKINGS:,} bookings in five seconds. Each cell on the right is ten of them. There is no copy yet, so none of them is in one.",
            expert=f"{BOOKINGS:,} transactions, no snapshot."), spread=None, shutter=("not used", "off"), back="nothing"),
        _step("Five pictures, one after the other", "second 4 to second 5", apart, dict(
            novice="Now each volume is photographed by itself. The journal is first, at second 4, and the last data volume is at second 5. In that second 200 bookings were made. The last pictures show them, and the picture of the journal "
                   "doesn't. So the copy holds money that nobody has transferred, in orange. Each picture is sharp, and together they show something that never was.",
            standard="Five snapshots, each without an error: the journal at second 4, the last data volume at second 5. The 200 bookings made in between are in the data and not in the journal. That can't happen in a running database, and "
                     "it can't be repaired from the journal. A whole second is drawn large here. Dell only says that the times differ slightly.",
            expert="Per-volume snapshots 1 s apart, log first: 200 transactions are in data files with no log record. Not crash-consistent."),
              spread=SPREAD_SECONDS, shutter=("one by one", "warn"), act="copy", back=goes_back(False, True), hold=4),
        _step("One shutter for all five", "second 5", one, dict(
            novice="This time the five volumes are a group, and there is one shutter. The array makes all of them wait for a moment and takes all five pictures at once. Every clock shows the same second. Ten bookings were under way, and "
                   "the journal tells which ones, so they are undone. No booking is there by half, and nobody had to stop the database.",
            standard="The five volumes are in a volume group, and the array takes all five snapshots in the same instant. The copy is like the moment after a power cut. The 10 bookings under way are in the journal and can be undone. "
                     "990 are whole, and none is half.",
            expert="Write-order consistent group snapshot: crash-consistent, 990 committed, 10 rolled back, 0 torn."),
              spread=0, shutter=("all at once", "on"), act="copy", back=goes_back(True, True), hold=5),
        _step("One is damaged, and all five go back", "a day later", one, dict(
            novice="The next day a program ruins the third data volume. The other four are fine. But the picture was taken of all five together, so all five go back to it, in blue. Whatever was booked since then is gone from the four "
                   "good ones as well. That is the price of the one shutter.",
            standard="A program ruins one data volume. A snapshot that was taken in one instant can only be put back for the whole group, so the four good volumes go back a day as well, and with them everything booked since. Before that, "
                     "PowerStore offers to take a snapshot of the present state.",
            expert="Logical corruption on one member; a write-order consistent snapshot restores all members. Keep the backup snapshot option on."),
              spread=0, shutter=("not used", "off"), volumes=set_back, act="restore", back=goes_back(True, True), hold=4),
        _step("A sixth volume has joined since", "the other way, a month later", one, dict(
            novice="Suppose the database had grown and somebody had added a sixth volume to the group. The old picture shows five, so the array refuses to put it back. There are two ways out. One takes the new volume out of the group first. "
                   "The other makes a separate copy of the old picture, which one can open and work with beside the real thing.",
            standard="If a sixth volume was added after the snapshot, it can't be put back in place, because the members no longer match. Either the new volume is taken out of the group first, or a separate copy, a thin clone, is made "
                     "from the snapshot and opened beside the original.",
            expert="Membership mismatch blocks restore and refresh. Remove the new member or mount a thin clone of the group snapshot."),
              spread=0, shutter=("not used", "off"), act="clone", sixth=True, back=goes_back(True, False)),
    ])


def _answer(spread: float, per_second: int, same: bool):
    parts = copy(spread, per_second)
    one = spread == 0
    half = parts[1]
    if one:
        said = "No booking is half in the copy. " + ("To put it back, all five volumes go back together." if same else "The sixth volume has to leave the group before the copy can be put back in place.")
        tone = "good" if same else "warn"
    elif half:
        said = f"{half} booking{'s are' if half != 1 else ' is'} in the data and not in the journal. Each volume can be put back by itself, and the database can't trust the result."
        tone = "warn"
    return book(parts), said, tone


WHAT_IF = what_if(
    "Move the pictures apart",
    L(novice="Choose how much time lies between the first picture and the last, how busy the database is, and whether the group is still the same when the copy is needed. Look for the setting at which the orange row is zero.",
      standard="Choose the time between the first and the last snapshot, the number of bookings a second, and whether a volume was added since. Only one shutter brings the half bookings to zero. Being quick isn't enough.",
      expert="Snapshot skew, transaction rate and membership. Torn transactions = rate times skew."),
    [("spread", "Between the first and last picture", [("Nothing, one shutter", 0), ("A tenth of a second", 0.1), ("A quarter of a second", 0.25), ("1 second", SPREAD_SECONDS), ("10 seconds", 10)], 3),
     ("rate", "Bookings a second", [(str(n), n) for n in (20, 100, PER_SECOND, 1000)], 2),
     ("same", "The group since then", [("Still the same five", True), ("A sixth was added", False)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Live volumes, and the shutter at work",
    second="Going back, or a separate copy",
    good="Whole, and pictures that fit together",
    warn="Half, damaged, or not matching",
    off="Not in use, or not in the copy",
    ledger={"Whole in the copy": "good", "Half in the copy": "warn", "Not in the copy": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
