"""A fourth disk for a full array of three, and every stripe laid down again to use it.

The ledger splits 16 TB of disk into files, their protection, free room and room out
of reach. The total never moves. The map draws the same numbers as stripes.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ADDED, BEFORE, DISK_TB, FORUM_DISKS, FORUM_GB, FORUM_HOURS, NEVER
from .leveling import L

ACT_PHASE = "carry-everything"
ACT_TITLE = "Add a disk while people work, and carry everything over"
INTRO = L(
    novice="A server is full, and it has an empty slot for one more disk. Dell's disk card can add it without turning anything off. That sounds like putting another shelf beside the old ones. It is more like moving a whole "
           "library so that every book is spread over four shelves in place of three, while people go on reading.",
    standard="The PERC, Dell's RAID card, can add a disk to an array that is in use. Every stripe is read and laid down again over four disks. Until that is done all writing is slow, and nobody has a byte more.",
    expert="Online capacity expansion: full restripe, write-through for the duration, no automatic rebuild until it completes, then extend the volume.")

#: TB of files that one hour moves, at the pace of the user in the forum.
TB_AN_HOUR = (FORUM_DISKS - 1) * FORUM_GB / 1000 / FORUM_HOURS
RAW_TB = (BEFORE + ADDED) * DISK_TB
FILES_TB = (BEFORE - 1) * DISK_TB


def can_begin(kind: str, arrays_on_the_disks: int = 1) -> bool:
    """Whether the card offers to add a disk at all."""
    return kind not in NEVER and arrays_on_the_disks == 1


def under_way(done: float) -> tuple[float, float, float, float]:
    """Files, their protection, free, out of reach, when ``done`` of the files (0 to 1) have been carried."""
    files = FILES_TB
    protection = round(files * done / (BEFORE + ADDED - 1) + files * (1 - done) / (BEFORE - 1), 2)
    return files, protection, 0.0, round(RAW_TB - files - protection, 2)


def finished(extended: bool) -> tuple[float, float, float, float]:
    """The same after the last stripe: the whole array has its protection, and the new room waits for the volume."""
    protection = float(DISK_TB)
    room = RAW_TB - FILES_TB - protection
    return FILES_TB, protection, room if extended else 0.0, 0.0 if extended else room


def hours(tb: float) -> float:
    return round(tb / TB_AN_HOUR, 1)


def book(files: float, protection: float, free: float, unreachable: float):
    return ledger("What the disks are used for", "TB", [("Files", files), ("Protection", protection), ("Free room", free), ("Out of reach", unreachable)], "All the disks", "arithmetic")


STRIPES = 12
#: One square of a drawn disk, in TB.
SQUARE = DISK_TB / STRIPES
DISKS = ("disk-1", "disk-2", "disk-3", "disk-4")


def drawn(done: float, free: bool | None = None) -> list[list[str]]:
    """The four disks as columns of twelve squares, top first.

    New stripes run over four disks from the top, old ones over three at the bottom.
    ``free`` is None while the work goes on, then says whether the new room can be used.
    """
    disks = [["off"] * STRIPES for _ in range(BEFORE + ADDED)]
    new_rows = round(done * FILES_TB / SQUARE / (BEFORE + ADDED - 1))
    old_rows = round((1 - done) * FILES_TB / SQUARE / (BEFORE - 1))
    for row in range(new_rows):
        for d in range(4):
            disks[d][row] = "second" if d == 3 - row % 4 else "on"
    for row in range(STRIPES - old_rows, STRIPES):
        for d in range(3):
            disks[d][row] = "second" if d == 2 - row % 3 else "on"
    if free is not None:
        for row in range(new_rows, STRIPES):
            for d in range(4):
                disks[d][row] = "second" if d == 3 - row % 4 else "good" if free else "off"
    return disks


def _runs(column: list[str]):
    return [(t, 1) for t in column]


def _step(label: str, when: str, parts: tuple[float, float, float, float], prose: dict[str, str], *, done: float, free: bool | None, busy: bool, windows: str, repair: tuple[str, str], hold: int = 3) -> dict:
    files, protection, room, out = parts
    carried = files * done
    disks = drawn(done, free)
    new = "empty" if not done else "in use"
    looks = [
        look("people", "waiting" if busy else "at work", tone="warn" if busy else "good"),
        look("fast-memory", "off for writing" if busy else "in use", tone="off" if busy else "good"),
        look("carrier", f"{100 * done:.0f}% carried" if busy else "finished" if done else "idle", tone="on" if busy else "good" if done else "off"),
        *[look(d, new if i == 3 else "in use", tone="off" if i == 3 and not done else "on", cells=_runs(disks[i])) for i, d in enumerate(DISKS)],
        look("windows", windows, tone="good" if room else "on", fill=(files + room) / (FILES_TB + DISK_TB)),
        look("clock", f"{hours(carried):.0f} hours" if carried or busy else "not begun", tone="warn" if busy else "on" if carried else "off", fill=done),
        look("repair", repair[0], tone=repair[1]),
    ]
    lines = [line("people", "card", tone="warn" if busy else "good", weight=0.25 if busy else 0.7)]
    lines += [line("card", d, tone="on" if busy else "good", weight=0.5 if busy else 0.3) for i, d in enumerate(DISKS) if busy or done or i < 3]
    lit = ["people", "carrier" if busy else "fast-memory", *(DISKS if done or busy else DISKS[:3]), "windows", *(["clock", "repair"] if busy else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(*parts),
                readouts=[readout("carried so far", f"{carried:g} of {files:g} TB"), readout("fast memory for writing", "off" if busy else "in use")])


def simulate() -> list[IdeaState]:
    rest = drawn(0)
    return number([
        step(L, SETUP, "One file, spread over three disks", dict(
            novice="The three disks belong together. Every file is cut into pieces, and each row of pieces runs across all three. Two squares of a row are the file, in yellow. The third, in blue, is a sum of the other two. If one disk "
                   "dies, the card can work out what was on it.",
            standard="Three disks of 4 TB form an array of the kind RAID 5. Each stripe has two parts of data and one of parity, the sum that can replace either of them. That leaves 8 TB for files, and they are full.",
            expert="3 × 4 TB, RAID 5, 2+1 stripes, 8 TB usable, full."),
             when="Friday, 16:00", lit=["card", "disk-1", "disk-2", "disk-3"],
             looks=[look(d, "full", tone="on", cells=_runs(rest[i])) for i, d in enumerate(DISKS[:3])], lines=[line("card", d) for d in DISKS[:3]]),
        step(L, SETUP, "The card and its fast memory", dict(
            novice="People save their files through a card in the server. It has a small, very fast memory. The card puts new work there first, says that it is done, and brings it to the slow disks later. That is why saving feels "
                   "quick.",
            standard="The PERC takes a write into its own protected memory and confirms it at once. The disks get it afterwards. This is what makes writing to an array fast.",
            expert="PERC write-back cache in normal operation."),
             when="Friday, 16:05", lit=["people", "fast-memory", "disk-1", "disk-2", "disk-3"],
             looks=[look("people", "at work", tone="good"), look("fast-memory", "in use", tone="good"), *[look(d, "full", tone="on", cells=_runs(rest[i])) for i, d in enumerate(DISKS[:3])]],
             lines=[line("people", "card", tone="good", weight=0.7), *[line("card", d, tone="good", weight=0.3) for d in DISKS[:3]]]),
        _step("A fourth disk goes in", "Friday, 17:00", under_way(0), dict(
            novice="Somebody pushes a fourth disk into the empty slot. It is empty, and nothing gets bigger. The rows of the other three don't reach it.",
            standard="The new disk adds 4 TB of disk and no room. It belongs to no stripe yet, so all of it is out of reach.",
            expert="Disk 4 present, unassigned: 4 TB raw, none usable."), done=0, free=None, busy=False, windows="8 TB", repair=("ready", "good")),
        _step("The order is given", "Friday, 18:00", under_way(0), dict(
            novice="The order is given, and at once something is lost. The card stops using its fast memory for writing, so as not to lose its place. Everybody's saving gets slower from this minute. Nothing has been carried yet.",
            standard="With the expansion the card switches its write memory off, for all its arrays. Every write now waits for the disks, and the disks are busy. So far not one stripe has been carried.",
            expert="OCE started: all virtual disks go write-through. 0% done."), done=0, free=None, busy=True, windows="8 TB", repair=("has to wait", "warn")),
        _step("Half of it is carried", "Sunday, 10:00", under_way(0.5), dict(
            novice="The card has been carrying for 40 hours. At the top the rows already run across four disks, three yellow squares to one blue. At the bottom they still run across three. Every single row has to be picked up and laid down "
                   "again. Should a disk die now, its repair wouldn't begin until everything is carried. And nobody has more room yet.",
            standard="4 of the 8 TB lie over four disks, and the rest still over three. The gap between them is room already won and not yet usable. An automatic repair wouldn't start before the end. At the forum user's pace this took "
                     "40 hours.",
            expert="50%: 3+1 stripes above the watermark, 2+1 below. Still write-through, no auto-rebuild, zero capacity gained."), done=0.5, free=None, busy=True, windows="8 TB", repair=("has to wait", "warn"), hold=5),
        _step("All of it is carried", "Tuesday, 02:00", finished(False), dict(
            novice="After 80 hours the last row is down. The fast memory is on again, and saving is quick. All 8 TB of files were moved to win the room for 4. Windows still says 8 TB. It hasn't been told.",
            standard="Three days and eight hours later every stripe runs over four disks and the write memory is back. The array has 12 TB for files, and Windows shows 8. The volume on it hasn't grown by itself.",
            expert="100% at 80 h: write-back restored, virtual disk 12 TB, volume still 8."), done=1, free=False, busy=False, windows="8 TB", repair=("ready", "good")),
        _step("Windows is told", "Tuesday, 08:00", finished(True), dict(
            novice="In the morning somebody opens the disk settings in Windows and lets the volume grow. That takes a moment. Now there are 4 TB free, in green. And look at the blue squares: there are as many as with three disks. The whole "
                   "new disk went to files.",
            standard="Extending the volume brings the 4 TB into use. The protection still takes one disk's worth, so all of the new disk's 4 TB are for files. That is the gain, after three slow days.",
            expert="Volume extended: +4 TB net, parity overhead unchanged at one disk."), done=1, free=True, busy=False, windows="12 TB", repair=("ready", "good"), hold=4),
    ])


def _answer(before: int, added: int, six: bool):
    files = (before - 1) * DISK_TB
    guard = (2 if six else 1) * DISK_TB
    raw = (before + added) * DISK_TB
    room = raw - files - guard
    took = hours(files)
    said = f"{files} TB have to be carried, about {took:.0f} hours at the pace from the forum, "
    if room:
        return book(files, guard, room, 0), said + f"and {room} TB of room are won" + (" with a second protection." if six else "."), "good" if room >= files / 2 else "on"
    return book(files, guard, 0, 0), said + "and no room is won, but any two disks may die.", "warn"


WHAT_IF = what_if(
    "Choose your own array",
    L(novice="Choose how many disks of 4 TB there are, how many you add, and whether the array gets a second protection on the way. See how much must be carried for each terabyte you win.",
      standard="The array is RAID 5 with disks of 4 TB, full. The larger it is, the more has to be carried for the same new disk. One disk that turns RAID 5 into RAID 6 wins no room at all.",
      expert="RAID 5 OCE, optionally with migration to RAID 6. Restriped data scales with n − 1, gain with the disks added."),
    [("before", "Disks in the array", [(str(n), n) for n in (3, 4, 5, 6, 8)], 0),
     ("added", "Disks added", [(str(n), n) for n in (1, 2, 3)], 0),
     ("six", "Afterwards it is", [("RAID 5, one may die", False), ("RAID 6, two may die", True)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Files, and the work of carrying them",
    second="Protection",
    good="Free room, or working as usual",
    warn="Slow, or less safe, while it carries",
    off="Room that can't be used, or switched off",
    ledger={"Files": "on", "Protection": "second", "Free room": "good", "Out of reach": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
