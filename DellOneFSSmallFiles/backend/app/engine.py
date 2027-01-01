"""Ten million small files on 720 GB of disk: three copies of each, or packed into containers.

The ledger splits the disk space into files, protection, holes and free room.
Packing never changes the first row.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import COPIES, DATA_SLICES, FILE_KB, FILES_MILLION, GONE, SPARE_SLICES, WAIT_HOURS
from .leveling import L

ACT_PHASE = "pack"
ACT_TITLE = "Pack the small files, then delete some"
INTRO = L(
    novice="A file server keeps files for many people and must not lose one when a disk breaks. For a large file it has a thrifty trick. For a tiny one the trick doesn't work, so it keeps the tiny file three times. Watch what happens when a "
           "nightly job puts millions of tiny files into large boxes.",
    standard="PowerScale keeps a small file as three whole copies, because it is too small to be cut and spread. Small File Storage Efficiency packs such files into containers that can be cut. The files stay as large as they were, and more than half "
             "of the space comes free. Deleting is where it costs something.",
    expert="SFSE: 3× mirrored small files into FEC-protected shadow stores. 33% to 80% efficient, fragmentation on delete.")

#: All the disk space: exactly what the files take before they are packed.
DATA_GB = FILES_MILLION * FILE_KB
SPACE_GB = DATA_GB * COPIES


def boxed(data: float) -> float:
    """Disk space that ``data`` takes in full containers."""
    return data * (DATA_SLICES + SPARE_SLICES) / DATA_SLICES


def shelf(gone: float, state: str) -> tuple[float, float, float, float]:
    """GB of files, protection, holes and free room, when a share ``gone`` has been deleted.

    ``state`` is ``copies`` (never packed), ``packed`` (deleted out of the boxes) or
    ``tidied`` (packed, and the holes closed)."""
    data = DATA_GB * (1 - gone)
    if state == "copies":
        guard, holes = data * (COPIES - 1), 0.0
    elif state == "packed":
        guard, holes = boxed(DATA_GB) - DATA_GB, DATA_GB * gone
    else:
        guard, holes = boxed(data) - data, 0.0
    return data, guard, holes, SPACE_GB - data - guard - holes


def book(data: float, guard: float, holes: float, free: float):
    return ledger("Where 720 GB of disk space go", "GB", [("The files themselves", data), ("Copies and protection", guard), ("Holes", holes), ("Free", free)], "All the disk space", "arithmetic")


#: Gigabytes to one square of the large map and of the small one.
CELL, CELL_2 = 5, 10


def _cells(row: tuple[float, float, float, float], gb: int):
    return [(t, round(v / gb)) for t, v in zip(("on", "second", "warn", "off"), row)]


def _box(slices_gone: int = 0):
    return [("on", DATA_SLICES - slices_gone), ("warn", slices_gone), ("second", SPARE_SLICES)]


def _names(gone: float) -> str:
    return f"{FILES_MILLION * (1 - gone):g} million files"


def _step(label: str, when: str, gone: float, state: str, prose: dict[str, str], hold: int = 3, second: bool = False) -> dict:
    row = shelf(gone, state)
    data, guard, holes, free = row
    three = state == "copies" and not second
    main = shelf(gone, "tidied") if second else row
    looks = [
        look("copy-1", "24 KB" if three else "boxed", tone="on" if three else "off"),
        *[look(f"copy-{i}", "24 KB" if three else "gone", tone="second" if three else "off") for i in (2, 3)],
        look("job", "waits" if three else "tidies up" if state == "tidied" else "packs" if not gone else "has run", tone="off" if three or second or (gone and state == "packed") else "good", fill=0 if three else 1),
        look("box", "none yet" if three else "2 slices of holes" if holes else "full", tone="off" if three else "warn" if holes else "on", cells=[] if three else _box(round(DATA_SLICES * gone) if holes else 0)),
        look("names", _names(gone), tone="good"),
        look("disks", f"{main[3]:g} GB free", tone="on" if not second else "off", cells=_cells(main, CELL)),
        look("second-site", f"{free:g} GB free" if second else "no copy yet", tone="second" if second else "off", cells=_cells(row, CELL_2) if second else []),
    ]
    lines = [line("disks", "second-site", weight=0.6)] if second else [] if three or (gone and state == "packed") else [line("job", "box", tone="good", weight=0.5)] if state == "tidied" else [
        line("files", "job", weight=0.5), line("job", "box", weight=0.5)]
    lit = ["disks", "names", *(["second-site"] if second else ["files", "copy-1", "copy-2", "copy-3"] if three else ["job", "box"])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(*row),
                readouts=[readout("disk space for each GB of files", f"{(SPACE_GB - free) / data:.3g} GB"), readout("files in the folders", _names(gone).replace(" files", ""))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "One small file, kept three times", dict(
            novice="Look at one single file, a small picture of 24 kilobytes. If its disk breaks, it must still be somewhere. A large file is cut into pieces for that, and a few extra pieces are calculated from which a lost one can be worked out. "
                   "This file is too small to be cut. So the system simply keeps it three times.",
            standard="A file under 128 KB is too small to be spread over several machines in stripes. PowerScale keeps it as whole copies: 24 KB become 72 KB with two more.",
            expert="< 128 KB: no full stripe unit, so 3× mirror. 24 KB file, 72 KB on disk."),
             when="day 1, morning", lit=["files", "copy-1", "copy-2", "copy-3"], looks=[look("copy-1", "24 KB"), look("copy-2", "24 KB", tone="second"), look("copy-3", "24 KB", tone="second")]),
        step(L, SETUP, "A box that can be cut", dict(
            novice="Here is the trick for large files. The box on the right is cut into ten slices, and each lies on a different disk. Eight hold files, in yellow. Two, in blue, are calculated from the others. Any two slices may be lost, and nothing is gone. "
                   "It costs a quarter more. Three copies cost three times as much.",
            standard="A container is cut into slices like any large file: eight with data and two that are calculated from them, in this drawing. Any two may be lost. Of the space, 80 percent is data.",
            expert="Shadow store under FEC, drawn as 8+2: 80% efficient, same two-failure cover as 3×."),
             when="day 1, noon", lit=["box"], looks=[look("box", "8 and 2 slices", cells=_box())]),
        _step("Ten million small files have arrived", "day 1, evening", 0, "copies", dict(
            novice="A hospital has stored ten million small pictures. Together they are 240 gigabytes, the yellow squares. The blue squares are the two extra copies of each, another 480. The shelf is full.",
            standard="Ten million files of 24 KB are 240 GB. With two more copies of each they take all 720 GB. A third of the disk space holds files, and nothing is free.",
            expert="10 M × 24 KB = 240 GB, 720 GB on disk. 33% efficient, full."), hold=4),
        _step("A night later they are packed", "day 3, 10 pm", 0, "packed", dict(
            novice="The files have now lain untouched for a day, and the nightly job packs them into boxes. The extra copies aren't needed any more, because a box protects itself. Count the yellow squares: there are as many as before. No file has become smaller. "
                   "And yet 420 gigabytes are free. In the folders everything looks the same.",
            standard="Files that nobody has touched for 24 hours are packed. The 240 GB of files are still 240 GB. The 480 GB of copies give way to 60 GB of protection, and 420 GB are free. Names and folders don't change.",
            expert="SmartPools job containerizes files older than 24 h. 720 to 300 GB, logical size unchanged."), hold=5),
        _step("A quarter of them is deleted", "a year later", GONE, "packed", dict(
            novice="After a year a quarter of the pictures may go. They vanish from the folders at once. But the boxes stay as large as they were, with holes in them, in orange. The free space hasn't moved by a single square.",
            standard="A quarter of the files is deleted. The folders show 7.5 million, and the free space is still 420 GB. What was deleted has left 60 GB of holes inside the containers.",
            expert="25% deleted: 60 GB unreferenced in shadow stores. Free space unchanged at 420 GB."), hold=4),
        _step("The holes are closed", "the weekend after", GONE, "tidied", dict(
            novice="There is a second job that takes the files out of boxes with holes and puts them into full ones. Dell delivers it switched off, so somebody has to know about it and turn it on. After it has run, 495 gigabytes are free.",
            standard="The job that closes the holes is off as delivered. Switched on, it packs the rest into fewer containers: 180 GB of files, 45 of protection and 495 free.",
            expert="Shadow store defrag, off by default: 300 to 225 GB on disk, 495 GB free.")),
        _step("The copy in another town isn't packed", "the Monday after", GONE, "copies", dict(
            novice="The hospital keeps a second store in another town. The files travel there one by one, outside their boxes. So everything lies there three times again, until somebody sets up the packing there as well.",
            standard="Files are unpacked on their way to a second cluster. There the same 180 GB take 540, and only 180 are free, until packing is set up on that side too. The figures now show the second cluster.",
            expert="SyncIQ rehydrates: 3× on the target until SFSE is configured there. 540 of 720 GB used."), second=True, hold=4),
    ])


def _answer(kind: str, gone: float, state: str):
    if kind == "film":
        # A large file is cut into slices from the start, and packing never touches it.
        row = shelf(gone, "tidied")
        said, tone = f"{row[3]:.0f} GB are free. Films are cut into slices from the start, so packing changes nothing.", "off"
        return book(*row), said, tone
    row, plain = shelf(gone, state), shelf(gone, "copies")
    gain = round(row[3] - plain[3])
    if state == "copies":
        said, tone = f"{row[3]:.0f} GB are free. Every small file is kept three times.", "off"
    elif gain > 0:
        said, tone = f"{row[3]:.0f} GB are free, {gain} more than with three copies of everything.", "good"
    else:
        said, tone = f"{row[3]:.0f} GB are free, {-gain} fewer than with three copies. The boxes are mostly holes.", "warn"
    return book(*row), said, tone


WHAT_IF = what_if(
    "Pack, delete, tidy up",
    L(novice="Choose what is stored, how much of it is deleted later, and which jobs have run. Look for the point from which packing without tidying up is worse than not packing at all.",
      standard="Choose the files, the share that is deleted and the jobs that have run. Without tidying up, packing stops paying between 50 and 60 percent deleted.",
      expert="Break-even for undefragmented containers: 1 − 300/720 = 58% deleted."),
    [("kind", "Stored are", [("10 million small files", "small"), ("a few films, also 240 GB", "film")], 0),
     ("gone", "Deleted since", [(f"{round(g * 100)}%", g) for g in (0, 0.1, 0.25, 0.5, 0.6, 0.75, 0.9)], 0),
     ("state", "Jobs that have run", [("none", "copies"), ("packing", "packed"), ("packing and tidying", "tidied")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The files themselves",
    second="Copies and protection",
    good="The folders, or a job at work",
    warn="Holes",
    off="Free, or not there",
    ledger={"The files themselves": "on", "Copies and protection": "second", "Holes": "warn", "Free": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert SPACE_GB == 720 and WAIT_HOURS == 24
