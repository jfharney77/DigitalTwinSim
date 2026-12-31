"""A library of pretend tapes: what is in use, what was thrown away and is still there, and what is free.

Marking a tape as scratch moves TB from the first row to the second and leaves
the third alone. The library erases only when it is 85% full, or when a tape's
time is up.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import (DRIVES_PER_ENGINE, ENGINES, EXPIRED_TB, FIRST_TAPES_TB, GIVE_BACK_PCT, LIBRARY_TB, REAL_DRIVES, SECOND_WAVE_TB, START_ERASING_PCT,
                    THIRD_WAVE_TB, TTL_DAYS)
from .leveling import L

ACT_PHASE = "scratch"
ACT_TITLE = "120 TB of tapes are thrown away, and the free space does not move"
INTRO = L(
    novice="Banks and airlines still run some of their oldest programs on a big computer called a mainframe, and those programs write to tape. The DLm8700 tells the mainframe that it is a room full of "
           "tape machines. In truth it has none, and every tape is a file on disk. Watch what happens when old tapes are thrown away: the paperwork says they are gone, and the disk is just as full.",
    standard="The DLm8700 answers a mainframe as up to 3,072 tape drives and contains none. Each tape is one file on disk. A tape that is no longer needed is marked \"scratch\", as it would be on a "
             "shelf, and its data stays on the disk until the library is 85% full or the tape's time is up.",
    expert="Virtual tape: 6 VTEs × 512 devices, one file per VOLSER. Scratch frees nothing until the 85% space policy or TTL erases.")

START_TB = LIBRARY_TB * START_ERASING_PCT // 100
ROUND_TB = LIBRARY_TB * GIVE_BACK_PCT // 100
CELL_TB = 5


def scratch(current: int, scratched: int, tb: int) -> tuple[int, int]:
    """Throw ``tb`` of tapes away: they change rows and keep their room."""
    return current - tb, scratched + tb


def write(current: int, scratched: int, tb: int, start: int = START_TB) -> tuple[int, int, int]:
    """Write ``tb`` of new tapes, erasing the oldest scratched ones a round at a time whenever the
    library reaches ``start``. Returns current, scratched and what did not fit."""
    refused = 0
    for _ in range(tb):
        if current + scratched >= LIBRARY_TB:
            refused += 1
            continue
        current += 1
        if current + scratched >= start:
            scratched -= min(scratched, ROUND_TB)
    return current, scratched, refused


def drives_seen(engines: int = ENGINES) -> int:
    return engines * DRIVES_PER_ENGINE


def book(current: int, scratched: int):
    return ledger("What the disks hold", "TB",
                  [("Tapes in use", current), ("Tapes thrown away and still there", scratched), ("Free", LIBRARY_TB - current - scratched)], "Room in the library", "arithmetic")


def _step(label: str, when: str, current: int, scratched: int, thrown: int, prose: dict[str, str], lit: list[str], lines=(), hold: int = 3) -> dict:
    free = LIBRARY_TB - current - scratched
    used = (current + scratched) / LIBRARY_TB
    looks = [
        look("mainframe", f"sees {drives_seen():,} drives", tone="second"),
        look("tape-list", f"{thrown} TB", tone="on" if thrown else "off"),
        look("folder", f"{free} TB free", tone="on" if scratched else "second",
             cells=[("second", current // CELL_TB), ("on", scratched // CELL_TB), ("off", free // CELL_TB)]),
        look("fullness", f"{used:.0%}", tone="second", fill=used),
        look("real-drives", str(REAL_DRIVES), tone="off"), look("robot", "none", tone="off"),
    ]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=list(lines), hold=hold, book=book(current, scratched),
                readouts=[readout("the tape manager has thrown away", f"{thrown} TB"), readout("free on the disks", f"{free} TB")])


_WRITING = [line("mainframe", "engines", "tapes", tone="second", weight=0.6), line("engines", "switch-1", tone="second", weight=0.35), line("engines", "switch-2", tone="second", weight=0.35),
            line("switch-1", "folder", tone="second", weight=0.35), line("switch-2", "folder", tone="second", weight=0.35)]


def simulate() -> list[IdeaState]:
    a = (FIRST_TAPES_TB, 0)
    b = scratch(*a, EXPIRED_TB)
    c = write(*b, SECOND_WAVE_TB)[:2]
    d = write(*c, THIRD_WAVE_TB)[:2]
    e = (d[0], 0)
    lost = c[1] - d[1]
    return number([
        step(L, SETUP, "Programs that write to tape", dict(
            novice="On the left is a mainframe, a very large computer of the kind banks use. Its night programs were written decades ago and they say: put this on a tape. Nobody wants "
                   "to rewrite them. So something has to answer as a tape machine would.",
            standard="A mainframe runs nightly jobs that write to tape. Thousands of them name tape in their code, and rewriting them costs more than anything else here. Whatever stands behind the "
                     "mainframe has to behave like tape.",
            expert="z/OS batch, tape in the JCL. The target has to look like 3490 or 3590 drives."),
             when="the first night", lit=["mainframe"]),
        step(L, SETUP, "3,072 tape drives, none of them real", dict(
            novice="Six computers called tape engines answer. Each says that it is 512 tape machines, so the mainframe sees 3,072. The robot, the shelves and the real tape machines at the bottom "
                   "are drawn as empty outlines, because they do not exist.",
            standard="Six tape engines each answer as 512 tape drives, 3,072 in all. The robot, the shelves and the drives that a real library would have are drawn in outline. There are none.",
            expert="6 VTEs × 512 = 3,072 emulated devices. Physical drives: 0."),
             when="the first night", lit=["engines", *[f"engine-{i + 1}" for i in range(ENGINES)], "robot", "real-drives"],
             looks=[look("mainframe", f"sees {drives_seen():,} drives", tone="second"), *[look(f"engine-{i + 1}", str(DRIVES_PER_ENGINE), tone="second") for i in range(ENGINES)],
                    look("robot", "none", tone="off"), look("real-drives", str(REAL_DRIVES), tone="off")],
             lines=[line("mainframe", "engines", "FICON", tone="second", weight=0.4)]),
        step(L, SETUP, "Every tape is a file", dict(
            novice="What the mainframe takes for a tape is one file on ordinary disks, on the right. Each small square stands for 5 TB of such files. The disks have room for 500.",
            standard="Each tape is one file on the storage behind the switches. The grid shows the library, 5 TB to a square and 500 TB in all.",
            expert="One file per VOLSER. Grid cell = 5 TB, library = 500 TB."),
             when="the first night", lit=["switch-1", "switch-2", "storage", "folder"]),
        _step("A month of tapes", "day 30", *a, 0, dict(
            novice="A month has passed and 300 TB of tapes have been written. They are the blue squares. The dark squares, 200 TB, are free.",
            standard="300 TB of tapes in use, in blue, and 200 TB free. The library is 60% full.",
            expert="300 TB active, 200 free, 60% used."), ["folder", "fullness"], _WRITING),
        _step("Thrown away, and still there", "day 31", *b, EXPIRED_TB, dict(
            novice="The oldest tapes are no longer needed. The mainframe's tape manager, which keeps the list of all tapes, marks 120 TB of them \"scratch\". That is tape language for thrown away. On "
                   "the disks the squares turn yellow and nothing else happens. There were 200 TB free before, and there are 200 TB free now.",
            standard="The tape manager marks 120 TB as scratch. On a shelf that would cost nothing. Here the files keep their data, in yellow, and the free space stays at 200 TB. The list on the left and "
                     "the disk on the right now tell two stories.",
            expert="120 TB scratched: status change only, data retained. Free stays 200 TB."), ["tape-list", "folder"], [line("mainframe", "engines", "the list", tone="on", weight=0.15)], hold=5),
        _step("One of them was a mistake", "day 40", *c, EXPIRED_TB, dict(
            novice="Another 100 TB of new tapes come in, and somebody notices that a tape was thrown away by mistake. It is among the yellow ones, so its data is still there. Had it been a real tape, somebody might have written over it by now. The disks are 80% full.",
            standard="100 TB of new tapes bring the library to 80%. A tape that was scratched by mistake still has its data and can be put back to use. That is what the yellow squares buy.",
            expert="80% used, below the trigger. An erroneously scratched VOLSER still holds its data."), ["folder", "fullness"], _WRITING),
        _step("Room is needed, and the oldest go", "day 50", *d, EXPIRED_TB, dict(
            novice=f"With 80 TB more, the disks reach 85% again and again. Each time, the library erases 25 TB, starting with the tapes that were thrown away first. By the end {lost} TB "
                   "are gone for good. If the mistake had been found today, it might have been too late.",
            standard=f"80 TB more. Whenever the library reaches 85% it erases the oldest scratched tapes until it is back at 80%. That happens three times here, {lost} TB in all. For those "
                     "tapes, thrown away now means gone.",
            expert=f"Default space policy: trip at 85%, reclaim 5%, oldest first. Three passes, {lost} TB erased."), ["fullness", "folder"], _WRITING, hold=4),
        _step("Their time is up", "day 61", *e, EXPIRED_TB, dict(
            novice=f"This library is also set to keep thrown away tapes for {TTL_DAYS} days and no longer. The last ones have reached that age and are erased. Only now, a month after "
                   "the list said so, is all of that room free.",
            standard=f"The owner has set a time to live of {TTL_DAYS} days, counted from the day of scratching. The last {d[1]} TB reach it and are erased. The room comes back a month later than the "
                     "list said, and nothing thrown away can be brought back any more.",
            expert=f"TTL {TTL_DAYS} d reached: remaining {d[1]} TB erased. Free 140 TB."), ["folder", "tape-list"]),
    ])


def _answer(thrown: int, new: int, rule: str):
    current, scratched = scratch(FIRST_TAPES_TB, 0, thrown)
    current, scratched, refused = write(current, scratched, new, LIBRARY_TB * 2 if rule == "never" else START_TB)
    if rule == "ttl":
        scratched = 0
    gone = thrown - scratched
    b = book(current, scratched)
    if refused:
        return b, f"The disks are full and {refused} TB of new tapes can't be written, while {scratched} TB of thrown away tapes sit there untouched.", "warn"
    if gone == 0:
        return b, f"All {thrown} TB of thrown away tapes are still on the disks. Any of them can come back, and none of them has freed any room.", "on"
    if scratched == 0:
        return b, f"All {thrown} TB have been erased. The room is free, and a tape thrown away by mistake is lost.", "good"
    return b, f"The oldest {gone} TB have been erased to make room. The other {scratched} TB can still come back.", "second"


WHAT_IF = what_if(
    "How long does a thrown away tape live?",
    L(novice="Start with 300 TB of tapes. Choose how much is thrown away, how much new data comes in, and what the library may do by itself. Look for the amount of new data at which the first old "
             "tape is lost.",
      standard="From 300 TB in use, choose how much is scratched, how much is written after that, and the rule for erasing. The first tape is erased when the new data reaches 125 TB.",
      expert="Scratch, then write, then policy. The 85% trigger bites at 125 TB of new data."),
    [("thrown", "Marked as scratch", [(f"{n} TB", n) for n in (60, 120, 180, 240)], 1),
     ("new", "Written after that", [("nothing", 0), *((f"{n} TB", n) for n in (50, 100, 150, 200, 250))], 0),
     ("rule", "When the library may erase", [("when 85% full", "space"), ("and after 30 days", "ttl"), ("never by itself", "never")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Thrown away by the tape list",
    second="In use, and what the mainframe sees",
    ledger={"Tapes in use": "second", "Tapes thrown away and still there": "on", "Free": "rest"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
