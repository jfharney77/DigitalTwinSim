"""Ten full disks and one order: what can still be read, second by second.

A disk with a key becomes unreadable when it drops the key, after the same few
seconds whatever its size. A disk without one has to be written over, and that
takes its size divided by its speed. Nothing ever becomes readable again.
"""

from __future__ import annotations

from math import ceil

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DISK_TB, DISKS, KEY_SECONDS, KEYED, WRITE_MB_S
from .leveling import L

ACT_PHASE = "forget"
ACT_TITLE = "Erase ten disks, and see what is left to read"
INTRO = L(
    novice="A server is going to be sold, and its disks are full of customers' data. Writing over a large disk takes most of a day. Newer disks can do it in seconds, and they do it "
           "without touching the data at all. Watch how that works, and what happens to somebody who changes their mind.",
    standard="Nine of these ten disks scramble everything with a key that never leaves them. Told to erase, they throw the key away, and 90 TB are unreadable within seconds. The tenth has no key and is "
             "written over for 13.9 hours.",
    expert="Cryptographic erase against overwrite: 9 × 10 TB in seconds, 1 × 10 TB in 13.9 h at 200 MB/s. No abort window on the nine.")

HOUR = 3600
CELLS = 30


def write_seconds(size_tb: float) -> float:
    """How long it takes to write over a whole disk."""
    return size_tb * 1_000_000 / WRITE_MB_S


def key_seconds(size_tb: float) -> float:
    """How long it takes to change a key: the size plays no part."""
    return KEY_SECONDS


def overwritten(size_tb: float, seconds: float) -> float:
    return min(size_tb, round(seconds * WRITE_MB_S / 1_000_000, 2))


def state(keyed: int, size_tb: float, seconds: float, disks: int = DISKS) -> tuple[float, float, float]:
    """Terabytes readable, there without a key, and overwritten, this long after the order."""
    gone = keyed * size_tb if seconds >= key_seconds(size_tb) else 0
    over = round((disks - keyed) * overwritten(size_tb, seconds), 2)
    return round(disks * size_tb - gone - over, 2), gone, over


def book(readable: float, gone: float, over: float):
    return ledger("What is on the ten disks", "TB", [("Can be read", readable), ("Still there, key gone", gone), ("Written over", over)], "Stored on the disks", "arithmetic")


def _tb(v: float) -> str:
    return f"{v:g} TB"


def _span(seconds: float) -> str:
    if seconds < HOUR:
        return f"{seconds / 60:.0f} minutes"
    if seconds < 48 * HOUR:
        return f"{seconds / HOUR:.1f} hours"
    return f"{seconds / 24 / HOUR:.1f} days"


FULL = write_seconds(DISK_TB)


def _step(label: str, when: str, seconds: float, prose: dict[str, str], *, menu: str, menu_tone: str, clock: str, reader: str, lit: list[str], hold: int = 3) -> dict:
    readable, gone, over = state(KEYED, DISK_TB, seconds)
    dropped = gone > 0
    done = overwritten(DISK_TB, seconds)
    busy = 0 < done < DISK_TB
    cells = ceil(CELLS * done / DISK_TB)
    looks = [look("menu", menu, tone=menu_tone), look("clock", clock, tone="off" if seconds <= 0 else "on", fill=min(1.0, max(0.0, seconds / FULL))),
             look("reader", reader, tone="on" if readable > DISK_TB else "warn" if readable else "off")]
    lines = []
    for i in range(1, KEYED + 1):
        looks += [look(f"key-{i}", "new" if dropped else "own", tone="second" if dropped else "on"),
                  look(f"disk-{i}", "noise" if dropped else "data", tone="second" if dropped else "on", cells=[("second" if dropped else "on", CELLS)])]
        if not dropped:
            lines += [line(f"disk-{i}", f"key-{i}", weight=0.2), line(f"key-{i}", "reader", weight=0.2)]
    looks.append(look("disk-10", "data" if not done else "going" if busy else "empty", tone="on" if not done else "warn" if busy else "off",
                      cells=[("warn", cells), ("on", CELLS - cells)] if busy else [("off" if done else "on", CELLS)]))
    if readable:
        lines.append(line("disk-10", "reader", tone="warn" if busy else "on", weight=0.2))
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(readable, gone, over),
                readouts=[readout("can still be read", _tb(readable)), readout("disks with a key", f"{KEYED} of {DISKS}")])


_KEYS = [f"key-{i}" for i in range(1, KEYED + 1)]
_NINE = [f"disk-{i}" for i in range(1, KEYED + 1)]


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A server that is going to be sold", dict(
            novice="This is a server with ten disks. They hold orders, addresses and wages. The company has sold the server, and before it leaves the building nobody may be able to read any of that "
                   "again.",
            standard="A server at the end of its lease, with ten full disks of 10 TB. It may not leave the building while anyone can read them.",
            expert="End-of-lease server, 10 × 10 TB, data must be purged."),
             when="Monday", lit=[*_NINE, "disk-10", "reader"], looks=[look(d, "full", cells=[("on", CELLS)]) for d in [*_NINE, "disk-10"]]),
        step(L, SETUP, "Nine disks have a key inside", dict(
            novice="Nine of the disks have a secret. Everything that is written to them gets scrambled on the way in and put in order again on the way out. Each does it with a key of its own, "
                   "which was made inside the disk and has never left it. The tenth disk is older and has no key.",
            standard="Nine disks encrypt everything that is written to them and decrypt it when it is read, each with a key that never leaves the disk. It is always on, and nobody notices. "
                     "The tenth is an older disk without a key.",
            expert="Nine ISE drives with an internal media key, always encrypting. One legacy drive in the clear."),
             when="Monday", lit=[*_KEYS, *_NINE], looks=[*(look(k, "own") for k in _KEYS), *(look(d, "data", cells=[("on", CELLS)]) for d in _NINE)],
             lines=[line(d, k, weight=0.2) for d, k in zip(_NINE, _KEYS)]),
        _step("An ordinary afternoon", "Monday, 15:00", -2, dict(
            novice="The server is still working. Whoever may read a file gets it. What comes from the nine disks passes through their keys, and what comes from the tenth goes straight out. Nobody can tell the difference.",
            standard="All 100 TB can be read. Reads from the nine disks pass through their keys, and the tenth is read as it is.",
            expert="100 TB readable. Decryption is transparent."),
              menu="not touched", menu_tone="off", clock="no order", reader="all 100 TB", lit=["reader", *_KEYS, *_NINE, "disk-10"]),
        _step("Somebody chooses \"retire\"", "Monday, 16:00", -1, dict(
            novice="An administrator starts the server's own menu and picks \"Repurpose or Retire\". The menu warns several times that this can't be undone. They confirm each warning, and the "
                   "server restarts. Up to now nothing has been lost.",
            standard="In the Lifecycle Controller, under Repurpose or Retire, the administrator picks the disks and confirms several warnings that there is no way back. The server restarts to do the work. "
                     "Everything can still be read.",
            expert="LC: Hardware Configuration, Repurpose or Retire, confirm, reboot. Nothing erased yet."),
              menu="yes, erase", menu_tone="warn", clock="restarting", reader="all 100 TB", lit=["menu", *_NINE, "disk-10"]),
        _step("Nine disks forget their keys", "a few seconds after the restart", KEY_SECONDS, dict(
            novice="Each of the nine throws its key away and makes a new one. The old data is still lying there, every bit of it, but only the old key could put it in order, and that is gone. What comes out now is noise. "
                   "Ninety terabytes took a few seconds, and a disk ten times as large would take no longer.",
            standard="Nine disks replace their keys. Not one block of data has moved, and 90 TB can no longer be read by anybody. It takes seconds, whatever the size of the disk. "
                     "The tenth disk has hardly begun.",
            expert="Media keys regenerated on nine drives: 90 TB purged in seconds, O(1) in capacity. Drive ten starts overwriting."),
              menu="running", menu_tone="warn", clock="seconds", reader="one disk", lit=[*_KEYS, *_NINE], hold=5),
        _step("Five minutes later, somebody shouts stop", "five minutes after the order", 300, dict(
            novice="Suppose it was the wrong server, and somebody pulls the plug after five minutes. The old disk has lost less than a hundredth of what was on it. The nine new ones "
                   "have lost everything. What makes them quick when you mean it makes them just as quick when you don't.",
            standard="Pull the plug now and the old disk still has 9.94 of its 10 TB. The nine have nothing left to save. Being quick helps the owner and the mistake alike.",
            expert="Abort at 5 min: 9.94 TB recoverable from the overwrite drive, 0 from the nine."),
              menu="running", menu_tone="warn", clock="5 minutes", reader="most of one disk", lit=["disk-10", "reader", "clock"], hold=4),
        _step("The old disk is done at last", "13.9 hours after the order", FULL, dict(
            novice="This time nobody pulled the plug. The old disk has been written over from the first block to the last, which took thirteen hours and fifty-three minutes. Now the server can leave.",
            standard="Written at 200 MB/s, the 10 TB of the old disk take 13.9 hours. The one disk without a key decides when the server can leave the building.",
            expert="10 TB / 200 MB/s = 13.9 h. The legacy drive is the critical path."),
              menu="finished", menu_tone="good", clock="13.9 hours", reader="nothing", lit=["disk-10", "clock"]),
        _step("A file from last week", "Tuesday, 09:00", FULL + 3 * HOUR, dict(
            novice="A colleague asks for a file from last week. The data is lying on the shelf, all ninety terabytes of it, and no laboratory in the world can put it in order. If there is no copy somewhere else, "
                   "the file is gone.",
            standard="A colleague needs a file that was only on this server. The nine disks still hold it, and without the key nobody can read it, Dell included. Only a backup helps.",
            expert="No recovery path after cryptographic erase. Verify the backup before the order."),
              menu="finished", menu_tone="good", clock="done", reader="no file from last week", lit=["reader", *_NINE], hold=4),
    ])


_KINDS = [("ten old ones, no keys", 0), ("nine new, one old", 9), ("ten new", 10), ("ten new, key server on", -1)]
_MOMENTS = [("1 minute", 60), ("5 minutes", 300), ("1 hour", HOUR), ("8 hours", 8 * HOUR), ("1 day", 24 * HOUR)]


def _answer(keyed: int, size: int, seconds: int):
    if keyed < 0:
        return book(DISKS * size, 0, 0), ("This panel stops here: the keys come from a key server that is still on, and Dell warns that the disks could stay locked for good. "
                                          "Switch it off first."), "warn"
    readable, gone, over = state(keyed, size, seconds)
    ready = max(key_seconds(size), write_seconds(size)) if keyed < DISKS else key_seconds(size)
    leaves = f"Left alone, the server is ready to leave after {_span(ready)}." if keyed < DISKS else "The server is ready to leave within seconds."
    if readable:
        return book(readable, gone, over), f"Stopped at this moment, {_tb(readable)} of {_tb(DISKS * size)} can still be saved. {leaves}", "on"
    return book(readable, gone, over), f"Too late to stop: nothing on the ten disks can be read any more. {leaves}", "off"


WHAT_IF = what_if(
    "Give the order, then try to stop it",
    L(novice="Choose the disks, their size, and how long after the order somebody pulls the plug. Look at what can still be saved. Then make the disks larger and see which of the two ways "
             "takes longer and which doesn't care.",
      standard="Choose the disks, their size, and when the plug is pulled. Size changes the time for overwriting and does nothing for a disk with a key.",
      expert="Drive mix × capacity × abort time. Overwrite scales with capacity, key change doesn't."),
    [("disks", "The ten disks", _KINDS, 1),
     ("size", "Size of each disk", [(f"{n} TB", n) for n in (1, 4, 10, 20)], 2),
     ("stop", "The plug is pulled after", _MOMENTS, 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Can still be read",
    second="Still there, but the key is gone",
    good="Finished",
    warn="Being erased, or still open to a reader",
    ledger={"Can be read": "on", "Still there, key gone": "second", "Written over": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
