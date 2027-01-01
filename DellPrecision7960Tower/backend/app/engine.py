"""A project on two drives: in the machine by day, in a safe by night, and what the day leaves on the third drive.

The ledger counts the project's 5,000 GB. The copies that programs leave on the
system drive join it in the evening, when somebody counts them.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BAYS, CACHE_GB, PROJECT_BAYS, PROJECT_GB, SCRAPS_GB, SYSTEM_BAY
from .leveling import L

ACT_PHASE = "day"
ACT_TITLE = "One working day, from the safe and back to it"
INTRO = L(
    novice="Some work must not stay in the office at night, such as a film that nobody has seen yet. You could keep it on a computer somewhere else and only look at it from your desk. Here it is the other way "
           "round. The film is inside a very fast computer all day, on drives that slide out at the front, and in the evening they are carried to a safe.",
    standard="The Precision 7960 Tower can be ordered with four drives behind its front. A project that may not stay in the room overnight lives on two of them. By day the work runs at full speed, and at night "
             "the drives lie in a safe. The question is what is still on the desk then.",
    expert="Precision 7960 Tower: project on front NVMe carriers, removed nightly. What remains on the boot drive?")

STATES = ("running", "off", "safe")

MOVING_TOTAL = "the copies are counted only when the project is in the safe, because nobody asks for them before"


def left_behind(cache_gb: int = CACHE_GB, cache_with_project: bool = False, system_in_safe: bool = False) -> int:
    """GB of copies on the workstation at night: the cache if it is written to the system drive, and always some scraps."""
    if system_in_safe:
        return 0
    return SCRAPS_GB + (0 if cache_with_project else cache_gb)


def book(state: str, left: int = 0, taken: int = 0):
    """``left`` and ``taken`` are GB of copies on the workstation and in the safe, once somebody has counted them."""
    return ledger("Where the project is, and its copies", "GB",
                  [("In the workstation, running", PROJECT_GB if state == "running" else 0), ("In the workstation, shut down", PROJECT_GB if state == "off" else 0),
                   ("In the safe", PROJECT_GB + taken if state == "safe" else 0), ("Left on the workstation", left)], "Counted so far", "illustrative")


HALF = f"{PROJECT_GB // len(PROJECT_BAYS):,} GB"
_PROJECT = [f"bay-{n}" for n in PROJECT_BAYS]
_STORED = [f"place-{n}" for n in PROJECT_BAYS]
_SYSTEM = f"bay-{SYSTEM_BAY}"


def _places(project: bool, system: bool = False) -> list:
    """The four places in the safe, level with the bays."""
    held = {SYSTEM_BAY: "Windows" if system else "", **{n: HALF if project else "" for n in PROJECT_BAYS}}
    return [look(f"place-{n}", held.get(n) or "empty", tone="good" if held.get(n) else "off") for n in range(1, BAYS + 1)]


def _scene(state: str, *, copies: int | None = None, system_in_safe: bool = False, lock: tuple[str, str] = ("no need now", "off")) -> list:
    """What every block reads. ``copies`` is None while nobody has asked what stays behind."""
    here, on = state != "safe", state == "running"
    system = ("empty", "off") if system_in_safe else (f"{copies} GB of copies", "warn") if copies else ("Windows", "second")
    return [
        *_places(not here, system_in_safe),
        look(_SYSTEM, *system),
        *(look(b, HALF if here else "empty", tone="on" if here else "off") for b in _PROJECT),
        look("bay-4", "empty", tone="off"),
        look("lock", *lock),
        look("left", "not counted yet" if copies is None else f"{copies} GB of copies" if copies else "nothing", tone="off" if copies is None else "warn" if copies else "good"),
        *(look(p, "at work" if on else "off", tone="on" if on else "off") for p in ("processor", "memory")),
        look("graphics", "2 of 4 fitted" if on else "off", tone="on" if on else "off", cells=[("on", 2), ("off", 2)] if on else [("off", 4)]),
        look("screens", "the project" if on else "dark", tone="on" if on else "off"),
    ]


def _step(label: str, when: str, state: str, prose: dict[str, str], *, lit: list[str], lines=(), hold: int = 3, readouts=(), **kw) -> dict:
    here = PROJECT_GB if state != "safe" else 0
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=_scene(state, **kw), lines=lines, hold=hold, book=book(state, kw.get("copies") or 0, left_behind() if kw.get("system_in_safe") else 0),
                readouts=[readout("of the project in the workstation", f"{here:,} GB"), *readouts])


_IN = [line(f"place-{n}", f"bay-{n}", tone="on", weight=0.5) for n in PROJECT_BAYS]
_OUT = [line(f"bay-{n}", f"place-{n}", tone="good", weight=0.5) for n in PROJECT_BAYS]


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A computer with its drives at the front", dict(
            novice="This is a workstation, a desk computer for heavy work such as film or design. A drive is the part that keeps files when the power is off. Here the drives sit behind the front, in four small "
                   "bays. Each is on a tray with a handle, and it slides out like a letter from a letterbox.",
            standard="A desk computer with one processor of up to 60 cores and room for four graphics cards. Behind its front are bays for four drives, each on a tray with a handle that slides out.",
            expert="Single-socket Xeon tower, up to 60 cores and 4 GPUs. Four front M.2 NVMe carriers."),
             when="07:45", lit=["front", "bay-1", "bay-2", "bay-3", "bay-4", "processor", "memory", "graphics"]),
        step(L, SETUP, "One drive for the system, two for the project", dict(
            novice="The drives have different jobs. The top one holds Windows and the programs, and the computer can't start without it. The next two are for the project, and they are empty places right now, because "
                   "the project spent the night in the safe on the left. The safe doesn't come with the computer.",
            standard="Bay 1 holds the system drive with Windows and the programs. Bays 2 and 3 are for the project, which has spent the night in the safe on the left. The safe is the firm's own.",
            expert="Bay 1: boot. Bays 2 and 3: project volumes, currently in the safe."),
             when="07:50", lit=["safe", *_STORED, "bay-1", "bay-2", "bay-3"],
             looks=[*_places(True), look(_SYSTEM, "Windows", tone="second"), *(look(b, "empty", tone="off") for b in _PROJECT),
                    look("bay-4", "empty", tone="off")]),
        _step("The drives go in, then the power", "08:00", "off", dict(
            novice="Two drives come out of the safe and slide into the front. Together they hold the whole project, 5,000 gigabytes. Only then is the computer switched on. Yellow is the project.",
            standard="Two drives with 5,000 GB go from the safe into bays 2 and 3 while the workstation is still off. Nothing has to be copied.",
            expert="Project drives seated with the system down. No copy."), lit=["safe", *_STORED, "bay-2", "bay-3"], lines=_IN),
        _step("A day at full speed", "09:00 to 18:00", "running", dict(
            novice="All day the project is as close to the processor as it can be. Nothing has to come over a network. The front has a lock, so nobody walks off with a drive during lunch. The system drive is busy too, "
                   "since the programs run from it.",
            standard="The project is read straight from the drives in the machine, with no network in between. The front is locked, so the drives are still there after lunch. The system drive is busy as well.",
            expert="Local NVMe all day. Bezel locked. Boot drive active too."),
              lit=["bay-1", "bay-2", "bay-3", "processor", "memory", "graphics", "screens", "lock"], lock=("locked", "good"),
              lines=[line("bay-2", "processor", tone="on", weight=0.5), line("bay-3", "memory", tone="on", weight=0.5), line("processor", "graphics", tone="on", weight=0.5), line("graphics", "screens", tone="on", weight=0.4)]),
        _step("Shut down before anything is pulled", "18:00", "off", dict(
            novice="At six the project is saved and closed, and the computer is shut down. Dell's manual asks for that before a drive is taken out. A drive that is pulled in the middle of writing may be left with half a file. "
                   "The front is unlocked.",
            standard="The project is closed and the workstation is shut down, as Dell's manual asks before a drive is taken out. Then the front is unlocked. The project is still in the machine, and nobody is using it.",
            expert="Files closed, clean shutdown per the service manual, bezel unlocked. Hot-swap isn't relied on."), lit=["bay-2", "bay-3", "lock", "processor"], lock=("unlocked", "on")),
        _step("The project goes in the safe", "18:05", "safe", dict(
            novice="Both drives slide out and go in the safe. All 5,000 gigabytes are behind a steel door, and what stands on the desk is a fast computer without its project. Is it empty, then? Look at the top "
                   "bay. It has turned orange. All day the programs wrote copies of parts of the film on the drive that stays.",
            standard="The two drives go in the safe, and with them all 5,000 GB. Not a byte of the project itself is in the workstation. But the system drive is still in bay 1, and it holds 210 GB of copies that the "
                     "programs made during the day.",
            expert="Project volumes in the safe: 5,000 of 5,000 GB. Boot drive retains 210 GB of derived data."),
              lit=["safe", *_STORED, "bay-1", "bay-2", "bay-3", "left"], lines=_OUT, copies=left_behind(), hold=5, readouts=[readout("copies left on the system drive", f"{left_behind()} GB")]),
        _step("What stayed behind", "18:10", "safe", dict(
            novice="Here is the list. 200 gigabytes are previews and cache: smaller or ready-made pictures that the program keeps so that it can show the film quickly. Ten more are temporary files, and scraps that "
                   "Windows moved out of memory. None of it is the film. Whoever takes this drive home can still see parts of the film.",
            standard="Previews and cache make up 200 GB, because the program writes them to the system drive unless it is told otherwise. Another 10 GB are temporary files and Windows' page file. They are only copies, and "
                     "whoever has this drive can still see parts of the film.",
            expert="200 GB media cache at its default path, 10 GB temp and pagefile. Derived, and still disclosing."),
              lit=["bay-1", "left"], copies=left_behind(), hold=4, readouts=[readout("previews and cache", f"{CACHE_GB} GB"), readout("temporary files and page file", f"{SCRAPS_GB} GB")]),
        _step("The next evening, the system drive goes too", "18:05, a day later", "safe", dict(
            novice="The next evening the top drive goes in the safe as well. It slides out just like the others. Now nothing at all is left on the desk. The price comes in the morning: without that drive the computer "
                   "won't even start, so whoever comes first has to be able to open the safe.",
            standard="The system drive slides out of the same front, so it goes in the safe too, and nothing is left. The price: the workstation can't start without it. Nobody can use the machine, and no "
                     "updates run at night, until somebody opens the safe.",
            expert="Boot carrier removed as well: zero residue. Cost: no boot, no overnight patching or renders."),
              lit=["safe", "place-1", *_STORED, "bay-1", "left"], lines=[line(_SYSTEM, f"place-{SYSTEM_BAY}", tone="good", weight=0.5), *_OUT], copies=0, system_in_safe=True, hold=4, readouts=[readout("copies left", "0 GB")]),
    ])


def _answer(cache: int, with_project: bool, system_too: bool):
    left = left_behind(cache, with_project, system_too)
    total = PROJECT_GB + cache + SCRAPS_GB
    made = ledger("The project and its copies, at night", "GB", [("In the safe", total - left), ("Left on the workstation", left)], "The project and all copies", "illustrative")
    if not left:
        return made, "Nothing is left on the desk, and the workstation can't start until the system drive is back.", "good"
    if with_project:
        return made, f"{left} GB are left. The previews went in the safe with the project, and the temporary files and the page file stayed behind.", "on"
    return made, f"{left} GB of copies are left on the system drive, for anybody who takes it.", "warn"


WHAT_IF = what_if(
    "Lock up for the night",
    L(novice="Choose how much the programs write for themselves in a day, on which drive they put it, and what goes in the safe. Try to get what is left on the desk down to nothing.",
      standard="Choose how large the previews and the cache get, where they are written, and which drives go in the safe. All sizes are made up. Only one of these choices brings the rest down to nothing.",
      expert="Cache size, cache path, boot drive removal: residue in GB."),
    [("cache", "Previews and cache of the day", [(f"{n} GB", n) for n in (50, CACHE_GB, 500)], 1),
     ("where", "They are written to", [("the system drive", False), ("the project drives", True)], 0),
     ("taken", "What goes in the safe", [("the project drives", False), ("the system drive as well", True)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The project in the machine, or parts at work",
    second="The system drive, with Windows",
    good="In the safe, locked, or nothing left",
    warn="Copies left on the workstation",
    off="Empty, switched off or not counted yet",
    ledger={"In the workstation, running": "on", "In the workstation, shut down": "on", "In the safe": "good", "Left on the workstation": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
