"""300 GB on an old PC: what is on the new one, what is only on the old one, and what is gone.

The mover takes files and never programs. Installing brings a program to the new
PC and moves no gigabyte. Erasing loses whatever was only on the old PC.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import FAILED_FIRST_GB, FILES_GB, GB_PER_PROGRAM, KEYS_ONLY_THERE, PROGRAMS, PROGRAMS_GB
from .leveling import L

ACT_PHASE = "move"
ACT_TITLE = "Move house from the old PC to the new one"
INTRO = L(
    novice="You have a new PC, and ten years of photos and letters are on the old one. Dell Migrate carries them across. Your programs stay behind, because a program can't "
           "simply be copied. That is easy to put right as long as the old PC is still there, and the same tool offers to wipe it.",
    standard="Dell Migrate moves files and settings from an old PC to a new Dell over the home network. It moves no programs and no licences. The moment that counts is the "
             "one when the old PC is erased, because whatever was only there is then gone.",
    expert="Files and settings only; apps and licences stay. Erase is the point of no return for anything not inventoried.")


def where(files_moved: int, programs_gb: int, erased: bool) -> tuple[int, int, int]:
    """Gigabytes on the new PC, only on the old PC, and gone."""
    left = FILES_GB - files_moved + programs_gb
    return files_moved, 0 if erased else left, left if erased else 0


def running(programs: int, keys_only_there: int, installed: bool, keys_read: bool) -> int:
    """Programs that run on the new PC. Moving files doesn't come into it."""
    if not installed:
        return 0
    return programs if keys_read else programs - keys_only_there


def book(moved: int, only_there: int, gone: int):
    return ledger("Where the old PC's contents are", "GB",
                  [("On the new PC", moved), ("Only on the old PC", only_there), ("Gone", gone)], "Everything the old PC held", "arithmetic")


def _step(label: str, when: str, moved: int, erased: bool, runs: int, prose: dict[str, str], *, lit: list[str], looks: list, lines: list, hold: int = 3) -> dict:
    rows = where(moved, PROGRAMS_GB, erased)
    lost = PROGRAMS - runs if erased else 0
    normal = PROGRAMS - KEYS_ONLY_THERE
    base = [
        look("old-files", "erased" if erased else f"{FILES_GB} GB", tone="off" if erased else "on", fill=0 if erased else 1),
        look("old-programs", "erased" if erased else "20 built in", tone="off" if erased else "second",
             cells=[("off", PROGRAMS)] if erased else [("second", normal), ("warn", KEYS_ONLY_THERE)]),
        look("new-files", f"{moved} GB" if moved else "empty", tone="on" if moved else "off", fill=moved / FILES_GB),
        look("new-programs", f"{runs} run, {lost} lost" if lost else f"{runs} of {PROGRAMS} run" if runs else "none runs", tone="warn" if lost else "good" if runs else "off",
             cells=[("good", runs), ("warn" if lost else "off", PROGRAMS - runs)]),
    ]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=[*base, *looks], lines=lines, hold=hold, book=book(*rows),
                readouts=[readout("programs that run on the new PC", f"{runs} of {PROGRAMS}"), readout("files across", f"{moved} of {FILES_GB} GB")])


def simulate() -> list[IdeaState]:
    normal = PROGRAMS - KEYS_ONLY_THERE
    first_run = FILES_GB - FAILED_FIRST_GB
    return number([
        step(L, SETUP, "Files lie loose, programs are built in", dict(
            novice="The old PC holds two sorts of things. Photos, letters and music lie in it like books in a room, and anyone can carry them out. A program is more like "
                   "a kitchen: when it was installed, it was connected to Windows in many places. If you carry off the cupboards, you don't have a kitchen.",
            standard="Files can be copied and work anywhere. A program was entered in Windows in many places when it was installed, and its licence belongs to it, so a copy of "
                     "its folder won't run on another PC.",
            expert="Files are portable. Apps are registry entries, services and licence bindings."),
             when="ten years in", lit=["old-files", "old-programs"],
             looks=[look("old-files", f"{FILES_GB} GB", fill=1), look("old-programs", "20 built in", tone="second", cells=[("second", PROGRAMS)])]),
        step(L, SETUP, "Two keys that are nowhere else", dict(
            novice="Many programs asked for a key when they were installed, a long row of letters and digits that proves you paid. For eighteen of the twenty programs here you can "
                   "sign in with the maker or find the mail. For two, drawn in orange, the key is only on this PC. You don't know that yet.",
            standard="Eighteen of the twenty programs can be fetched again with an account or a mail. For two, drawn in orange, the licence key survives only on the old PC, and "
                     "the owner doesn't know it.",
            expert="18 recoverable licences, 2 whose keys exist only on the source PC. Unknown to the owner."),
             when="nobody has looked", lit=["old-programs", "your-list"],
             looks=[look("old-files", f"{FILES_GB} GB", fill=1), look("old-programs", "2 keys only here", tone="warn", cells=[("second", normal), ("warn", KEYS_ONLY_THERE)]),
                    look("your-list", "never written", tone="off")]),
        _step("The two PCs find each other", "Saturday, 10:00", 0, False, 0, dict(
            novice="The new PC stands beside the old one. Both are plugged in and on the same home network, and a small Dell program runs on each. They have found each other. "
                   "Nothing has moved yet.",
            standard="Dell Data Assistant runs on the old PC and Dell SupportAssist on the new one. Both are on the same network and on mains power, and they have paired. All 300 GB "
                     "are still on the old PC.",
            expert="Data Assistant on source, SupportAssist on target, same LAN, paired. 0 of 300 GB moved."),
              lit=["home-network", "mover"], looks=[look("home-network", "both on it", tone="good"), look("mover", "ready"), look("erase", "not yet", tone="off")],
              lines=[line("home-network", "mover", tone="good", weight=0.2)]),
        _step("The files go across", "Saturday, 13:00", first_run, False, 0, dict(
            novice="The files go over the network, and you don't have to do anything. At the end there is a list of what didn't make it. Here it names 10 GB, perhaps because a film "
                   "was still open. Everything else is on the new PC. The old PC keeps its copy.",
            standard="210 of the 220 GB of files arrive. The summary at the end names the 10 GB that failed, and they can be tried again. The old PC keeps its copy of everything.",
            expert="First pass: 210 GB copied, 10 GB listed as failed. Source untouched."),
              lit=["old-files", "mover", "new-files", "failed-list"],
              looks=[look("home-network", "in use", tone="good"), look("mover", "copying"), look("failed-list", "10 GB", tone="warn"), look("erase", "not yet", tone="off")],
              lines=[line("old-files", "mover", weight=0.8), line("mover", "new-files", weight=0.8), line("mover", "failed-list", tone="warn", weight=0.2)]),
        _step("Everything is across, and nothing runs", "Saturday, 13:30", FILES_GB, False, 0, dict(
            novice="After a second try the list is empty. The tool has moved everything that it moves, and it says so. Now you double-click a drawing you made last year, and Windows "
                   "asks what it should open it with. All your files are here, and not one of your twenty programs.",
            standard="The second run brings the missing 10 GB, and the list is empty. All 220 GB of files are on the new PC. None of the twenty programs is, and the summary doesn't "
                     "name them, because they were never part of the move.",
            expert="220 of 220 GB, no failures. 0 of 20 apps; out of scope, so not in the summary."),
              lit=["new-files", "new-programs", "failed-list", "old-programs"], hold=5,
              looks=[look("home-network", "in use", tone="good"), look("mover", "all done", tone="good"), look("failed-list", "empty", tone="good"), look("erase", "not yet", tone="off")],
              lines=[line("old-files", "mover", weight=0.8), line("mover", "new-files", weight=0.8)]),
        _step("An afternoon of installing", "Saturday, 18:00", FILES_GB, False, normal, dict(
            novice="You fetch the programs again from the people who make them, one after the other, with passwords and old mails. By evening eighteen run. Two ask for a key that you "
                   "can't find. The old PC is still on the table and still has both.",
            standard="Eighteen programs are fetched again from their makers' sites. Two ask for a key that can't be found in any mail. Both keys could still be looked up on the old PC.",
            expert="18 of 20 reinstalled. Two licence keys outstanding, still recoverable from the source."),
              lit=["makers", "new-programs", "old-programs"],
              looks=[look("home-network", "idle", tone="off"), look("mover", "all done", tone="off"), look("failed-list", "empty", tone="off"),
                     look("makers", "18 sign-ins", tone="good"), look("erase", "not yet", tone="off")],
              lines=[line("makers", "new-programs", tone="good", weight=0.6)]),
        _step("The old PC is wiped", "Sunday, 11:00", FILES_GB, True, normal, dict(
            novice="A nephew wants the old PC. The tool offers to erase it, and Dell warns to do that only when all your files are across. They are. So the old PC is emptied and "
                   "Windows is as on the first day. The two keys were on it, and now they are nowhere.",
            standard="The files are all across, so the erase looks safe, and the old PC is set back to its first day. With it go 80 GB of installed programs. Eighteen are on the new PC again. "
                     "For the other two the key is gone, and they have to be bought a second time.",
            expert="Erase after a clean file migration: 80 GB of apps gone, 18 replaced, 2 licences lost."),
              lit=["erase", "old-files", "old-programs", "new-programs"], hold=4,
              looks=[look("home-network", "idle", tone="off"), look("mover", "all done", tone="off"), look("failed-list", "empty", tone="off"), look("erase", "pressed", tone="warn")],
              lines=[line("erase", "old-pc", tone="warn", weight=0.5)]),
    ])


_NOW, _AFTER, _KEEP = "now", "after", "keep"


def _answer(programs: int, keys: int, plan: str):
    gb = programs * GB_PER_PROGRAM
    rows = where(FILES_GB, gb, plan != _KEEP)
    runs = running(programs, keys, True, plan != _NOW)
    lost = programs - runs
    if lost:
        word = "1 program has" if lost == 1 else f"{lost} programs have"
        said, tone = f"{word} to be bought again, because the key was on the old PC when it was wiped. {runs} of {programs} run.", "warn"
    elif plan == _NOW:
        said, tone = f"All {programs} programs can be fetched again, so wiping the old PC at once cost nothing.", "good"
    elif plan == _AFTER:
        asked = "No key was missing" if keys == 0 else "1 missing key turned up in time" if keys == 1 else f"{keys} missing keys turned up in time"
        said, tone = f"All {programs} programs run. {asked}, and the old PC can go.", "good"
    else:
        said, tone = f"All {programs} programs run, and {gb} GB of old ones wait in a cupboard in case something else is missing.", "good"
    return book(*rows), said, tone


WHAT_IF = what_if(
    "When would you wipe the old PC?",
    L(novice="Choose how many programs you have, for how many of them the key is only on the old PC, and when you wipe it. The files always arrive. What changes is what you lose.",
      standard="Choose the programs, how many keys exist only on the old PC, and the moment of wiping. Files arrive in every case. The order of installing and wiping decides the rest.",
      expert="Apps, orphaned licence keys, erase timing. Files are a constant; sequencing decides the loss."),
    [("programs", "Programs on the old PC", [(str(n), n) for n in (5, 10, PROGRAMS, 40)], 2),
     ("keys", "Keys that are only on it", [(str(n), n) for n in (0, 1, KEYS_ONLY_THERE, 4)], 2),
     ("plan", "The old PC is wiped", [("when the files are across", _NOW), ("when every program runs", _AFTER), ("not yet, it goes in a cupboard", _KEEP)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Files, and the program that moves them",
    second="Programs on the old PC",
    good="Runs, or has worked",
    warn="Failed, lost, or a key only on the old PC",
    off="Gone, not there, or not in use",
    ledger={"On the new PC": "on", "Only on the old PC": "second", "Gone": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
