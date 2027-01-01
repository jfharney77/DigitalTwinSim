"""Twelve bad spots on eight disks: mended, still unknown, or lost for good.

A spot can be mended for as long as its row has something to spare. Whether anybody
finds it in that time is a matter of how often the disks are read from end to end.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BUSY_ROWS, DAYS, DISKS, ROWS, SPOTS, WALK_EVERY_DAYS
from .leveling import L

ACT_PHASE = "walk"
ACT_TITLE = "Three years, twelve bad spots, one dead disk"
#: The day on which each spot goes bad, evenly spread over the three years.
SPOT_DAYS = tuple(round(DAYS * (i + 1) / SPOTS) - 2 for i in range(SPOTS))
#: Where each lies: (row, disk), in the order in which they come. Every row has one at most, and disk 5 has none.
SPOT_PLACES = ((9, 0), (4, 3), (13, 6), (6, 1), (11, 7), (15, 2), (3, 5), (14, 0), (7, 3), (5, 7), (12, 1), (10, 6))
DEAD = 4
RAID = {"RAID 5": 1, "RAID 6": 2}

INTRO = L(
    novice="A disk can go bad in one small place, and nobody notices, because nobody reads what lies there. As long as all the other disks are well, such a place can be mended. When a whole disk has died, it can't. So "
           "the controller goes through all the disks once a week and looks. See what that is worth on the day a disk dies.",
    standard="In an array of disks a bad spot is harmless while every other disk is there to work out what stood in it. It is found only if somebody reads it. Patrol Read reads every disk through, by default every seven "
             "days, so that spots are mended before a disk dies and not discovered afterwards.",
    expert="Patrol Read: background media scan every 7 days that clears latent sector errors before a rebuild meets them.")


def unknown(every_days: int | None) -> int:
    """Spots that no walk has seen, just before the next walk would begin. Without a walk that is all of them."""
    return SPOTS if every_days is None else sum(d > DAYS - every_days for d in SPOT_DAYS)


def fate(every_days: int | None, spare_parts: int, dead: int) -> tuple[int, int, int]:
    """Spots mended, still unknown and lost. ``spare_parts`` is how many missing parts of a row can be worked out.

    A dead disk uses up one of them in every row. The rebuild reads every row, so nothing stays unknown.
    """
    hidden = unknown(every_days)
    if dead == 0:
        return SPOTS - hidden, hidden, 0
    if dead > spare_parts:
        return 0, 0, SPOTS
    return (SPOTS, 0, 0) if dead < spare_parts else (SPOTS - hidden, 0, hidden)


def oldest(hidden: int) -> int:
    """Age in days of the oldest spot that nobody knows about; the unknown ones are always the latest."""
    return DAYS - SPOT_DAYS[SPOTS - hidden] if hidden else 0


def book(mended: int, hidden: int, lost: int):
    return ledger("The twelve bad spots", "spots", [("Mended", mended), ("Still unknown", hidden), ("Can't be mended any more", lost)], "Spots gone bad in three years", "arithmetic")


def _disks(mended: int, hidden: int, lost: int, dead: bool) -> list:
    """Every disk's cells. The first spots are the ones that were found, the last ones aren't."""
    tones = ["good"] * mended + ["second"] * hidden + ["warn"] * lost
    looks = []
    for d in range(DISKS):
        if dead and d == DEAD:
            looks.append(look(f"disk-{d + 1}", "dead", tone="warn", cells=[("off", ROWS)]))
            continue
        cells = ["on"] * BUSY_ROWS + ["off"] * (ROWS - BUSY_ROWS)
        mine = [(row, tone) for (row, disk), tone in zip(SPOT_PLACES, tones) if disk == d]
        for row, tone in mine:
            cells[row] = tone
        kinds = [tone for _, tone in mine]
        for tone, word in (("warn", "lost"), ("second", "bad"), ("good", "fixed")):
            if tone in kinds:
                looks.append(look(f"disk-{d + 1}", f"{kinds.count(tone)} {word}", tone=tone, cells=[(t, 1) for t in cells]))
                break
        else:
            looks.append(look(f"disk-{d + 1}", "well", tone="on", cells=[(t, 1) for t in cells]))
    return looks


def _step(label: str, when: str, every: int | None, raid: str, dead: int, prose: dict[str, str], controller: str, lit: list[str], lines, hold: int = 3) -> dict:
    mended, hidden, lost = fate(every, RAID[raid], dead)
    age = oldest(hidden)
    says = "none" if not age else f"{age} days" if age < 365 else f"{age / 365:.1f} years"
    return step(L, ACT_PHASE, label, prose, when=when, lit=["array", *[f"disk-{d + 1}" for d in range(DISKS)], *lit], hold=hold, book=book(mended, hidden, lost), lines=lines,
                looks=[*_disks(mended, hidden, lost, dead > 0), look("controller", controller, tone="good" if not dead and every else "on" if dead else "off"),
                       look("walk", "off" if every is None else f"every {every} days", tone="off" if every is None else "good"),
                       look("oldest", says, tone="second" if age else "off"), look("lost", f"{lost} of {SPOTS}", tone="warn" if lost else "good", fill=lost / SPOTS),
                       look("spare-disk", ("filled, " + (f"{lost} gap{'s' if lost != 1 else ''}" if lost else "whole")) if dead else "waiting", tone=("warn" if lost else "good") if dead else "off")],
                readouts=[readout("array", raid), readout("oldest spot that nobody knows", says)])


def simulate() -> list[IdeaState]:
    weekly = WALK_EVERY_DAYS
    rebuild = [line("array", "controller", weight=0.8), line("controller", "spare-disk", weight=0.6)]
    shelves = [f"disk-{d + 1}" for d in range(DISKS)]
    used = [look(s, cells=[("on", BUSY_ROWS), ("off", ROWS - BUSY_ROWS)]) for s in shelves]
    return number([
        step(L, SETUP, "Eight disks, and most of it is never read", dict(
            novice="These are eight hard disks in a server, drawn as tall shelves. At the top, in yellow, lies what people use every day. Everything below is old and dusty. It was put away years ago, and nobody has "
                   "looked at it since.",
            standard="Eight hard disks, drawn as shelves of sixteen cells. The yellow cells at the top are read every day. The dark ones below hold things that nobody has asked for in years.",
            expert="8 HDDs, hot data on top, cold data below."),
             when="on an ordinary day", lit=["array", *shelves], looks=used),
        step(L, SETUP, "Cells at the same height belong together", dict(
            novice="The eight cells at the same height are a team. If one of them is lost, the other seven together know what stood in it. That is why a disk may die. But they need all seven for it. If two in a row "
                   "are missing, nobody can say any more what was there. This way of storing is called RAID 5.",
            standard="The eight cells of one row belong together: any seven are enough to work out the eighth. That is RAID 5. If a disk dies, a spare disk takes its place and is filled from the other seven, and for "
                     "that every row has to be readable on all of them.",
            expert="RAID 5 across 8 drives, one stripe per row, a hot spare standing by."),
             when="when it was set up", lit=["array", *shelves, "controller", "spare-disk"],
             looks=[*used, look("controller", "RAID 5"), look("spare-disk", "waiting", tone="off")], lines=[line("array", "controller"), line("controller", "spare-disk", moving=False)]),
        _step("Three years in which nobody looks", "three years later", None, "RAID 5", 0, dict(
            novice="Over three years twelve small places have gone bad. They are blue here, but nobody in the story knows about them. They lie in the dust, nobody asked for them, and so nobody got an error. Every light on the server is "
                   "green.",
            standard="Twelve spots have gone bad in three years, in blue. All of them lie where nobody reads, so there was no error and no light. Each could still be mended, if somebody knew of it.",
            expert="12 latent sector errors on cold stripes, all recoverable, none detected."),
              "reads only what it is asked for", ["oldest"], []),
        _step("One disk dies, and every row is needed", "the same night", None, "RAID 5", 1, dict(
            novice="Then disk 5 dies. To fill the spare disk, the controller has to read the other seven to the last corner, for the first time in years. Now it meets the twelve bad places. In each of those rows two cells are "
                   "missing, the bad one and the dead one, and it can't be worked out any more. Twelve places are lost, in orange.",
            standard="Disk 5 dies. The rebuild has to read every row on the other seven, and now it meets the twelve spots. In each of these rows two parts are missing and one can be worked out. All twelve are lost.",
            expert="Drive failure: the rebuild hits 12 latent errors with no redundancy left. 12 punctured stripes."),
              "reads all seven, corner by corner", ["controller", "spare-disk", "lost"], rebuild, hold=4),
        _step("The same three years, with a walk every week", "three years later, with Patrol Read", weekly, "RAID 5", 0, dict(
            novice="Now the same three years once more, with the walk switched on. Every seven days, when little is going on, the controller reads all eight disks from top to bottom. When it finds a bad place, it asks the other "
                   "seven what stood there and writes it again. Eleven are mended, in green. The twelfth came two days ago, after the last walk, so nobody knows it yet.",
            standard="The same three years with Patrol Read. Every seven days the controller reads all the disks through. It finds each bad spot while the other seven are well, works out what stood there and writes it "
                     "again. Eleven are mended. One is two days old and came after the last walk.",
            expert="Weekly patrol: 11 of 12 repaired from parity with full redundancy. One LSE is newer than the last pass."),
              "walks through all eight", ["controller", "walk", "oldest"], [line("controller", "array", tone="good", weight=0.6)], hold=5),
        _step("The same dead disk, and one spot lost", "the same night, with Patrol Read", weekly, "RAID 5", 1, dict(
            novice="Again disk 5 dies, on the same night. The controller reads the other seven, and this time all but one row can be worked out. One place is lost and not twelve. It isn't none, because a walk once a week can't "
                   "know what happened since the last one.",
            standard="Disk 5 dies again. This time one row can't be worked out and not twelve. It isn't none: what goes bad between the last walk and the dead disk is still there.",
            expert="Same failure, 1 puncture instead of 12. Residual exposure is one patrol interval."),
              "reads all seven, corner by corner", ["controller", "spare-disk", "lost"], rebuild, hold=4),
        _step("The last one takes another disk", "the same night, with RAID 6", weekly, "RAID 6", 1, dict(
            novice="Can the last one be saved as well? Not with a better walk. It takes a second helper in each row, so that two missing cells can be worked out. That is RAID 6. All twelve are mended now, and the price is the room of "
                   "one more disk: eight disks hold what six could, and not seven.",
            standard="With RAID 6 every row can lose two parts, so a dead disk and a bad spot together do no harm. All twelve are mended. The price is one more disk's room: six disks' worth to use out of eight, and not seven.",
            expert="RAID 6: one parity left during the rebuild, 0 punctures. 6 of 8 drives usable instead of 7."),
              "reads all seven, corner by corner", ["controller", "spare-disk"], rebuild),
    ])


def _answer(every: int, raid: str, dead: int):
    interval = every or None
    mended, hidden, lost = fate(interval, RAID[raid], dead)
    if dead > RAID[raid]:
        said, tone = f"With {raid} the whole array is gone when {'a second disk' if dead == 2 else 'a disk'} dies, and everything in it, mended or not. That is what backups are for.", "off"
    elif lost:
        said, tone = f"{lost} spot{' is' if lost == 1 else 's are'} lost, because nobody had found {'it' if lost == 1 else 'them'} before the disk died.", "warn"
    elif hidden:
        said, tone = f"{hidden} spot{' is' if hidden == 1 else 's are'} bad and unknown, {'and has been' if hidden == 1 else 'the oldest'} for {oldest(hidden)} days. Nothing is lost yet.", "second"
    elif unknown(interval):
        said, tone = "Nothing is lost. The rebuild met the spots that nobody knew of, and RAID 6 could still work them out.", "good"
    else:
        said, tone = "Nothing is lost.", "good"
    return book(mended, hidden, lost), said, tone


WHAT_IF = what_if(
    "Walk more often, or less",
    L(novice="Choose how often the controller walks, how the disks are joined, and how many of them die on the day before the next walk. Look for what the walk can't save, however often it goes.",
      standard="Choose how often the disks are read through, the kind of array and how many disks die. The day counted is the one before the next walk, the worst one. Weekly and monthly come out alike here, because the spots are "
               "three months apart.",
      expert="Patrol interval, RAID level and failures, evaluated at the end of an interval."),
    [("every", "The walk", [("Never", 0), ("Once a year, by hand", 365), ("Twice a year, by hand", 182), ("Every month, by hand", 30), ("Every 7 days, as delivered", WALK_EVERY_DAYS)], 1),
     ("raid", "The array", [(name, name) for name in RAID], 0),
     ("dead", "Disks that die", [("None", 0), ("One", 1), ("Two", 2)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Read every day, or a disk at work",
    second="Gone bad, and nobody knows",
    good="Mended, or safe",
    warn="Lost for good, or a dead disk",
    off="Never read, or not in use",
    ledger={"Mended": "good", "Still unknown": "second", "Can't be mended any more": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
