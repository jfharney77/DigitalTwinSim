"""Twenty terabytes in two books, and how long the second book takes to hear what the first one knows.

The ledger is the shelf as the array sees it: in use, deleted but still held, and free.
The shelf never grows or shrinks.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DELETED_TB, QUICK_MB_S, SHELF_TB, SLOW_MB_S, WINDOWS_TB, WRITTEN_TB
from .leveling import L

ACT_PHASE = "return"
ACT_TITLE = "Delete four terabytes, and see who has heard of it"
INTRO = L(
    novice="A company keeps its virtual computers on a big storage machine. When old ones are deleted, their space should be free again. It is, in one book. The storage machine keeps a book of its own, and nobody has told it yet. "
           "This is about a small add-on that tells it at once, and about the one thing the add-on can't know.",
    standard="VMware hands out the space and a storage array holds it, and each keeps its own record of what is in use. Deleting changes the first record. The Virtual Storage Integrator is a plug-in with which the person at VMware "
             "can update the second one at once, instead of waiting a day or two.",
    expert="Dead space between VMFS and a thin array: automatic unmap at 25 MB/s against a VSI reclaim task, and in-guest deletes on thick VMDKs that neither sees.")


def returned(deleted: float, hours: float, mb_s: float | None) -> float:
    """Terabytes the array has heard of after ``hours``. ``None`` is the plug-in: all of it, the same evening."""
    return deleted if mb_s is None else min(deleted, mb_s * 3600 * hours / 1_000_000)


def hours_for(deleted: float, mb_s: float) -> float:
    return deleted * 1_000_000 / mb_s / 3600


def shelf(deleted: float, back: float, windows: float = 0) -> tuple[float, float, float]:
    """What the array holds that is in use, what it holds for nothing, and what it can give away."""
    held = deleted - back + windows
    in_use = WRITTEN_TB - deleted - windows
    return in_use, held, SHELF_TB - in_use - held


def vmware_free(deleted: float) -> float:
    return SHELF_TB - WRITTEN_TB + deleted


def book(in_use: float, held: float, free: float):
    return ledger("The array's 20 TB", "TB", [("In use", round(in_use, 2)), ("Deleted, still held", round(held, 2)), ("Free to give away", round(free, 2))], "The whole shelf", "arithmetic")


def _tb(v: float) -> str:
    return f"{round(v, 2):g} TB"


def _step(label: str, when: str, prose: dict[str, str], *, deleted: float, back: float, windows: float = 0, slow: str = "idle", plug: str = "idle", sched: str = "", machines: str, others: str, hold: int = 3) -> dict:
    in_use, held, free = shelf(deleted, back, windows)
    seen_free = vmware_free(deleted)
    held_cells = round(held)
    used_cells = round(in_use)
    agree = abs(seen_free - free) < 1e-9
    looks = [
        look("vmware-book", f"{_tb(seen_free)} free", tone="good", cells=[("on", round(SHELF_TB - seen_free)), ("good", round(seen_free))]),
        look("array-book", f"{_tb(free)} free", tone="good" if agree and not windows else "warn", cells=[("on", used_cells), ("warn", held_cells), ("good", SHELF_TB - used_cells - held_cells)]),
        look("slow-reader", slow, tone="second" if slow != "idle" else "off"),
        look("plug-in", plug, tone="on" if plug != "idle" else "off"),
        look("schedule", sched or "not set", tone="on" if sched else "off"),
        look("old-machines", machines, tone="on" if deleted == 0 else "off"),
        look("windows-book", f"{_tb(windows)} deleted" if windows else "no news", tone="warn" if windows else "off"),
        look("vmware-person", f"{_tb(seen_free)} free", tone="good"),
        look("array-person", f"{_tb(free)} free", tone="good" if agree and not windows else "warn"),
        look("other-servers", others, tone="good" if others != "8 TB for them" else "second"),
    ]
    lines = []
    lit = ["vmware-book", "array-book", "vmware-person", "array-person"]
    if slow != "idle":
        lines += [line("vmware-book", "slow-reader", tone="second", weight=0.2), line("slow-reader", "array-book", tone="second", weight=0.2)]
        lit.append("slow-reader")
    if plug == "all read out":
        lines += [line("vmware-book", "plug-in", tone="on", weight=0.9), line("plug-in", "array-book", tone="on", weight=0.9), line("schedule", "plug-in", tone="on", weight=0.3)]
        lit += ["plug-in", "schedule"]
    if windows:
        lines.append(line("windows-book", "vmware-book", tone="off", moving=False))
        lit += ["windows-book", "plug-in"]
    if deleted and not back:
        lit.append("old-machines")
    if back:
        lines.append(line("array-book", "other-servers", tone="good", weight=0.4))
        lit.append("other-servers")
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(in_use, held, free),
                readouts=[readout("VMware shows free", _tb(seen_free)), readout("the array shows free", _tb(free)), readout("held for nothing", _tb(held))])


def simulate() -> list[IdeaState]:
    day = returned(DELETED_TB, 24, SLOW_MB_S)
    return number([
        step(L, SETUP, "One shelf of twenty places", dict(
            novice="The company has one big storage machine, called an array. In this example it holds 20 terabytes, drawn as a shelf with twenty places. On the shelf lie virtual computers, which are computers that exist only as files. A program "
                   "called VMware runs them and decides which place each one gets.",
            standard="A storage array with 20 TB, drawn as twenty places of 1 TB. VMware runs the company's virtual machines and keeps their files there. Twelve places are written on and eight are free.",
            expert="20 TB thin LUN set, one VMFS datastore on it, 12 TB written."),
             when="Friday, 09:00", lit=["array-book", "vmware-book", "old-machines"],
             looks=[look("array-book", "8 TB free", tone="good", cells=[("on", WRITTEN_TB), ("good", SHELF_TB - WRITTEN_TB)]), look("vmware-book", "8 TB free", tone="good", cells=[("on", WRITTEN_TB), ("good", SHELF_TB - WRITTEN_TB)]),
                    look("old-machines", "4 TB")]),
        step(L, SETUP, "Two people, two screens", dict(
            novice="Two people look after this. One sits at VMware's screen and makes and deletes virtual computers. The other sits at the storage machine's screen and gives space to everybody who needs it. The plug-in in the middle is an extra "
                   "button on VMware's screen, so that the first person can do some of the storage work without calling the second.",
            standard="One person works in VMware, another on the array. Dell's Virtual Storage Integrator is a plug-in inside VMware's screen. With it the first person can make, watch and tidy storage without opening the array's own screen.",
            expert="vSphere admin, storage admin, and VSI as a remote plug-in in the vSphere Client between them."),
             when="Friday, 10:00", lit=["vmware-person", "array-person", "plug-in"], looks=[look("vmware-person", "runs machines"), look("array-person", "gives out space", tone="second"), look("plug-in", "in VMware's screen"),
                                                                                           look("vmware-book", "8 TB free", tone="good", cells=[("on", WRITTEN_TB), ("good", SHELF_TB - WRITTEN_TB)]),
                                                                                           look("array-book", "8 TB free", tone="good", cells=[("on", WRITTEN_TB), ("good", SHELF_TB - WRITTEN_TB)])]),
        _step("An ordinary Friday", "Friday, 16:00", dict(
            novice="Before anything is deleted, the two screens agree. Yellow places are in use and green ones are free. Both people would say the same thing: eight terabytes are left.",
            standard="Both records say the same: 12 TB in use, in yellow, and 8 TB free, in green.", expert="In sync: 12 used, 8 free on both sides."),
              deleted=0, back=0, machines="4 TB, running", others="8 TB for them"),
        _step("Four terabytes are deleted", "Friday, 17:00", dict(
            novice="The person at VMware deletes some old virtual computers, four terabytes in all. VMware crosses them out in its book and shows twelve free. The storage machine shows eight, as before. Neither is broken. Deleting was a note in VMware's book, "
                   "and to the storage machine those four places, now orange, still have something written on them.",
            standard="Old machines with 4 TB are deleted. VMware shows 12 TB free and the array shows 8, and both are right. VMware has only struck out an entry. For the array a place is in use from the day it was written on, until somebody says otherwise. The "
                     "orange places are held for nothing.",
            expert="4 TB of VMDKs deleted: VMFS says 12 free, the thin pool says 8. 4 TB dead space until unmap."),
              deleted=DELETED_TB, back=0, machines="deleted", others="8 TB for them", hold=5),
        _step("A day later, left alone", "Saturday, 17:00", dict(
            novice=f"VMware does tell the storage machine by itself. It reads its crossed-out places aloud, slowly, so as not to disturb anybody. After a whole day it has got through {_tb(day)} of the four terabytes. The rest will take until Sunday afternoon.",
            standard=f"Left alone, VMware reads the deletions out in the background, at 25 MB a second in its standard setting. After 24 hours {_tb(day)} are back and {_tb(DELETED_TB - day)} are not. All four take {hours_for(DELETED_TB, SLOW_MB_S):.0f} hours.",
            expert=f"Automatic unmap at low priority: {_tb(day)} in 24 h, {hours_for(DELETED_TB, SLOW_MB_S):.0f} h for all of it."),
              deleted=DELETED_TB, back=day, slow="25 MB a second", machines="deleted", others="2 TB more"),
        _step("The same Friday, with the plug-in", "Friday, 19:00", dict(
            novice="Go back to Friday. This time the person at VMware opens the plug-in and presses Run now. The whole list is read out in one go, and the same evening both screens say twelve. It is hard work for the storage machine, so it is best done one volume "
                   "at a time and when few people are working.",
            standard="The same Friday again. The person at VMware picks the volume in the plug-in and chooses Run now, and in the example both records agree that evening. It could also run every Sunday. Dell's older guide advises against several at once, because the "
                     "array gets busy.",
            expert="VSI reclaim task, Run Now: 4 TB back the same evening. One task per datastore; avoid running them in parallel."),
              deleted=DELETED_TB, back=DELETED_TB, plug="all read out", sched="run now", machines="deleted", others="4 TB more", hold=4),
        _step("Monday: Windows deletes something", "Monday, 11:00", dict(
            novice="On Monday somebody empties a folder of one terabyte inside a virtual computer that runs Windows. Its disk was made as a thick one, which means that all its space was set aside on the first day. Windows notes the deletion in a third book. VMware is not "
                   "told, so it has nothing to pass on, and the plug-in can only pass on what VMware knows. The place stays orange.",
            standard="Someone deletes 1 TB inside a Windows machine whose virtual disk is a thick one, with all its space reserved from the start. That deletion stays in Windows's own record. VMware still counts the place as used, so neither its background reader nor the "
                     "plug-in has anything to report. With a thin disk Windows would pass the news on by itself.",
            expert="1 TB freed in-guest on a thick VMDK: no guest unmap, VMFS unaware, VSI blind. Thin VMDKs avoid it."),
              deleted=DELETED_TB, back=DELETED_TB, windows=WINDOWS_TB, plug="nothing to read", sched="Sundays", machines="deleted", others="4 TB more", hold=4),
    ])


def _answer(deleted: float, mb_s: float | None, hours: int):
    back = returned(deleted, hours, mb_s)
    left = deleted - back
    if mb_s is None:
        said, tone = f"The whole {_tb(deleted)} is back the first evening, and nobody had to wait for it.", "on"
    elif left < 0.005:
        said, tone = f"The whole {_tb(deleted)} is back without anybody doing a thing. It took {hours_for(deleted, mb_s):.0f} hours.", "good"
    else:
        said, tone = f"After {hours} hours {_tb(back)} is back and the array still holds {_tb(left)} for nothing. It needs {hours_for(deleted, mb_s):.0f} hours in all.", "warn"
    return book(*shelf(deleted, back)), said, tone


WHAT_IF = what_if(
    "Delete something of your own",
    L(novice="Choose how much is deleted, who tells the storage machine, and when you look again. Find out how small a deletion has to be before nobody would need the plug-in.",
      standard="Choose the size of the deletion, who passes it on and when you look. For a terabyte or two VMware's own reader is done in a day. The plug-in matters when much is deleted and the space is wanted soon.",
      expert="Dead space, unmap rate, elapsed time. VSI matters above about 2 TB a day at the low setting."),
    [("deleted", "Deleted in VMware", [("1 TB", 1), ("2 TB", 2), ("4 TB", 4), ("8 TB", 8)], 2),
     ("reader", "Who tells the array", [("VMware, at 25 MB a second", SLOW_MB_S), ("VMware, at 50 MB a second", QUICK_MB_S), ("the plug-in, that evening", None)], 0),
     ("hours", "You look again after", [("12 hours", 12), ("24 hours", 24), ("48 hours", 48), ("96 hours", 96)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="In use, or the plug-in at work",
    second="VMware's slow reading, and the array's side",
    good="Free",
    warn="Deleted, and the array still holds it",
    off="Idle, or not told",
    ledger={"In use": "on", "Deleted, still held": "warn", "Free to give away": "good"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
