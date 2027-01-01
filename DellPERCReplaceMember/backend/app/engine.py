"""48 hours after a disk's warning: how many with protection, how many copying, how many without.

A copy reads one disk and needs it alive. A rebuild reads all the others and begins
only when the disk is dead. Everything on the page follows from that.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import COPY_HOURS, DIES_EARLY_HOURS, DISK_TB, DISKS, LIVES_HOURS, NEW_DISK_HOURS, REBUILD_HOURS, WINDOW_HOURS
from .leveling import L

ACT_PHASE = "last-hours"
ACT_TITLE = "The two days after the warning, lived five times"
#: Cells drawn on each disk.
CELLS = 10
#: How an hour is drawn on the strip.
TONE = {"safe": "good", "copy": "on", "bare": "warn"}

INTRO = L(
    novice="Most hard disks don't die without a sign. They give a warning first and run on for a while. One can wait until the disk is dead and then work out from all the others what was on it. Or one can copy it while it "
           "still runs. Live through the same two days five times and see how long the data stands without protection each time.",
    standard="A disk in an array reports that it will soon fail. Waiting means a rebuild later: every other disk is read, and nothing else may go wrong meanwhile. Copying now means reading one disk, and the array keeps its "
             "protection. It works for as long as the sick disk does.",
    expert="Automatic Replace Member on predictive failure versus waiting for the rebuild: exposure and reads over 48 hours.")


def course(card: str, lives: int | None, spare: bool) -> tuple[list[tuple[str, int]], float]:
    """The hours in order, as ``(kind, hours)``, and the TB read to replace the disk.

    ``card`` is "waits", "copies" or "back" (copies, and later fills a new disk from the
    spare). ``lives`` is the sick disk's hours after the warning, None for more than the window.
    """
    left = WINDOW_HOURS
    out: list[tuple[str, int]] = []
    read = 0.0

    def spend(kind: str, hours: int, tb: float = 0.0) -> None:
        nonlocal left, read
        done = min(hours, left)
        if done > 0:
            out.append((kind, done))
            read += tb * done / hours
            left -= done

    alive = WINDOW_HOURS if lives is None else lives
    others = DISK_TB * (DISKS - 1)
    if card != "waits" and spare:
        whole = alive >= COPY_HOURS
        copied = COPY_HOURS if whole else alive
        spend("copy", copied, DISK_TB * copied / COPY_HOURS)
        if not whole:
            spend("bare", REBUILD_HOURS, others)
        if card == "back":
            spend("safe", NEW_DISK_HOURS)
            spend("copy", COPY_HOURS, DISK_TB)
    else:
        spend("safe", alive)
        if not spare:
            spend("bare", NEW_DISK_HOURS)
        spend("bare", REBUILD_HOURS, others)
    spend("safe", left)
    return out, round(read, 1)


def hours(parts: list[tuple[str, int]]) -> tuple[int, int, int]:
    return tuple(sum(h for kind, h in parts if kind == k) for k in ("safe", "copy", "bare"))  # type: ignore[return-value]


def book(parts: list[tuple[str, int]]):
    safe, copy, bare = hours(parts)
    return ledger("The 48 hours after the warning", "hours", [("Protected", safe), ("Protected, and copying", copy), ("Without protection", bare)], "Two days", "arithmetic")


def _tb(value: float) -> str:
    return f"{value:g} TB"


def _others(tone: str, text: str) -> list:
    return [look(f"disk-{i + 1}", text, tone=tone, cells=[(tone, CELLS)]) for i in range(DISKS - 1)]


def _step(label: str, when: str, card: str, lives: int | None, spare: bool, prose: dict[str, str], *, sick, receiver, fresh, others=("good", "well"), does: str, card_tone: str = "on", lines, lit: list[str], hold: int = 3) -> dict:
    parts, read = course(card, lives, spare)
    bare = hours(parts)[2]
    return step(L, ACT_PHASE, label, prose, when=when, hold=hold, book=book(parts), lines=lines, lit=["array", "disk-4", "controller", "hours", "read", *lit],
                looks=[*_others(*others), sick, receiver, fresh, look("controller", does, tone=card_tone),
                       look("setting", "wait" if card == "waits" else "copy", tone="off" if card == "waits" else "on"),
                       look("hours", f"{bare} hours without protection" if bare else "never without protection", tone="warn" if bare else "good", cells=[(TONE[k], h) for k, h in parts]),
                       look("read", _tb(read), tone="second" if bare else "on", fill=read / 16)],
                readouts=[readout("hours without protection", str(bare)), readout("read for it", _tb(read))])


def simulate() -> list[IdeaState]:
    three = [f"disk-{i + 1}" for i in range(DISKS - 1)]
    silent = line("disk-4", "controller", tone="off", weight=0.3, moving=False)
    reading = [*[line(d, "controller", tone="second", weight=0.5) for d in three], silent]
    rebuild = [*reading, line("controller", "spare", tone="second", weight=0.5)]
    dead = look("disk-4", "dead", tone="warn", cells=[("off", CELLS)])
    waiting = look("spare", "waiting", tone="off", cells=[("off", CELLS)])
    worked = look("spare", "worked out", tone="second", cells=[("second", CELLS)])
    not_here = look("new-disk", "not here", tone="off", cells=[("off", CELLS)])
    return number([
        step(L, SETUP, "Four disks that cover for each other", dict(
            novice="These are four hard disks in a server. They work as a team called an array. Together they hold a little more than they need, so that if one dies, the other three can work out what was on it. One may die, "
                   "and no more than one. Beside them a fifth disk stands ready and empty.",
            standard="Four disks of 4 TB in RAID 5. If one dies, the other three are enough to work out what it held. A fifth, the hot spare, stands ready and empty.",
            expert="RAID 5, 4 × 4 TB, one global hot spare."),
             when="on an ordinary day", lit=["array", *three, "disk-4", "spare", "controller"],
             looks=[*_others("good", "well"), look("disk-4", "well", tone="good", cells=[("good", CELLS)]), waiting, look("controller", "RAID 5", tone="good")]),
        step(L, SETUP, "Disk 4 says that it will fail", dict(
            novice="Disk 4 has begun to make mistakes. It notices this by itself and reports it, and a yellow light comes on. Everything still works, and every file is still there. Nobody knows how long it will last. In this "
                   "story we know: ten hours.",
            standard="Disk 4 reports a predicted failure through SMART, the disk's own watch on itself. It still runs, and all the data is still readable. In this story it has ten hours to live.",
            expert="SMART predictive failure on drive 4, still online. Time to live in the story: 10 h."),
             when="Monday, 08:00", lit=["disk-4", "controller", "setting"],
             looks=[*_others("good", "well"), look("disk-4", "warning", cells=[("on", CELLS)]), waiting, look("controller", "has the warning")]),
        _step("Wait, and work it out later", "first way, two days later", "waits", LIVES_HOURS, True, dict(
            novice="First we do nothing, as most people would. At six in the evening disk 4 dies. Now the card fills the spare disk. It has to read all three other disks from end to end and work out every piece, and that takes "
                   "twelve hours. If a second disk dies in those hours, everything is gone. The strip below shows them in orange.",
            standard="Nobody acts. After ten hours disk 4 dies, and the card fills the spare by reading the three others in full, 12 TB in twelve hours. During these hours, in orange below, a second dead disk would mean that all is "
                     "lost.",
            expert="No action: failure at +10 h, rebuild from 3 survivors, 12 TB, 12 h degraded."),
              sick=dead, receiver=worked, fresh=not_here, others=("second", "read in full"), does="works out what is missing", card_tone="second", lines=rebuild, lit=[*three, "spare"]),
        _step("The same, with no spare in the server", "second way, two days later", "waits", LIVES_HOURS, False, dict(
            novice="Now there is no fifth disk in the server. When disk 4 dies, somebody has to order a new one, and it comes a day later. Only then can the card begin. That makes 36 hours in which nothing else may go wrong. The "
                   "disk had told us ten hours before.",
            standard="Without a spare the card can't start until a new disk has come, here a day later. The array stands without protection for 36 hours, though the warning came ten hours before the failure.",
            expert="No hot spare: 24 h logistics + 12 h rebuild = 36 h degraded."),
              sick=dead, receiver=look("spare", "no disk", tone="off"), fresh=look("new-disk", "worked out", tone="second", cells=[("second", CELLS)]), others=("second", "read in full"), does="works out what is missing",
              card_tone="second", lines=[*reading, line("controller", "spare", tone="off", weight=0.3, moving=False), line("controller", "new-disk", tone="second", weight=0.5)], lit=[*three, "new-disk"]),
        _step("Copy it while it still runs", "third way, two days later", "copies", LIVES_HOURS, True, dict(
            novice="This time the card acts on the warning. It reads disk 4, which still knows everything, and writes it to the spare. That takes five hours. Only when the copy is complete does it call disk 4 dead. Look at the strip: "
                   "there isn't one orange hour in it, because there was never a moment with a disk missing. And one disk was read, not three.",
            standard="With Replace Member switched on, the card copies disk 4 to the spare as soon as the warning comes. Five hours, 4 TB, one disk read. Disk 4 is marked as failed only when the copy is complete, so the array never "
                     "had a disk too few.",
            expert="Replace Member at the first SMART error: 4 TB, 5 h, source failed only after completion. 0 h degraded."),
              sick=look("disk-4", "retired", tone="off", cells=[("off", CELLS)]), receiver=look("spare", "copied", cells=[("on", CELLS)]), fresh=not_here, does="copies one disk",
              lines=[line("disk-4", "spare", weight=0.8)], lit=["spare", "setting"], hold=5),
        _step("It dies before the copy is done", "fourth way, two days later", "copies", DIES_EARLY_HOURS, True, dict(
            novice="It goes well only as long as the old disk holds out. Here it dies after three of the five hours. What was copied so far is no use, and the card has to work out everything from the other three after all. That makes "
                   "the same twelve orange hours as if nobody had done anything. Nothing was lost by trying, except some reading.",
            standard="Disk 4 dies after three of the five hours. The card falls back to the rebuild: twelve hours without protection, as if it had waited. The 2.4 TB read before were for nothing.",
            expert="Source lost at 60%: full rebuild, 12 h degraded, 14.4 TB read in all."),
              sick=look("disk-4", "dead at 60%", tone="warn", cells=[("on", 6), ("off", 4)]), receiver=worked, fresh=not_here, others=("second", "read in full"), does="works out what is missing", card_tone="second",
              lines=rebuild, lit=[*three, "spare", "setting"], hold=4),
        _step("A new disk, and the spare is free again", "fifth way, two days later", "back", LIVES_HOURS, True, dict(
            novice="The copy went well once more. But now the spare is in use and can't help the next time. So somebody pulls out disk 4 and puts a new one in its place. The card copies everything back from the spare, another five "
                   "hours, and the spare is free again. It costs a second round of work for the disks, and programs may feel it a little.",
            standard="After a good copy the spare is taken. When a new disk goes into the old one's slot, the card copies back from the spare, another 4 TB in five hours, and the spare is a spare again. Dell writes that such "
                     "a copy slows the disks for a while.",
            expert="Revertible hot spare: copy-back to the new drive in the same slot, 2 × 4 TB, 10 h copying, 0 h degraded."),
              sick=look("disk-4", "pulled out", tone="off", cells=[("off", CELLS)]), receiver=look("spare", "free again", tone="off", cells=[("off", CELLS)]), fresh=look("new-disk", "copied back", cells=[("on", CELLS)]),
              does="copies one disk, twice", lines=[line("disk-4", "spare", weight=0.4), line("spare", "new-disk", weight=0.8)], lit=["spare", "new-disk", "setting"]),
    ])


def _answer(card: str, lives: int, spare: bool):
    parts, read = course(card, lives or None, spare)
    _, copy, bare = hours(parts)
    if card != "waits" and not spare:
        why = "Without a spare there is nowhere to copy to, so the card has to wait."
    elif card != "waits" and lives and lives < COPY_HOURS:
        why = f"The disk dies before the {COPY_HOURS} hours of copying are over, and a rebuild has to do it."
    elif card != "waits":
        why = "The copy is complete before the disk dies."
    elif not lives:
        why = "The disk outlives the two days, and the question is only put off."
    else:
        why = f"The disk dies after {lives} {'hour' if lives == 1 else 'hours'}, and only then does the work begin."
    said = f"{why} The array stands without protection for {bare} hours, and {_tb(read)} are read." if bare else f"{why} No hour goes by without protection{f', and {_tb(read)} are read' if read else ''}."
    return book(parts), said, "warn" if bare else "on" if copy else "good"


WHAT_IF = what_if(
    "How long does the sick disk live?",
    L(novice="Choose what the card does, how long the disk runs on after its warning, and whether a spare is in the server. Look for the number of hours at which copying begins to pay.",
      standard="Choose the card's way, the disk's remaining life and the spare. The turning point is the time a copy takes: five hours in this story.",
      expert="Exposure over 48 h by policy, time to failure and spare. Break-even is the copy time."),
    [("card", "The card", [("waits", "waits"), ("copies at the warning", "copies"), ("copies, and later back to a new disk", "back")], 1),
     ("lives", "The disk runs on for", [("1 hour", 1), ("3 hours", 3), ("4 hours", 4), ("5 hours", 5), ("10 hours", 10), ("24 hours", 24), ("more than two days", 0)], 1),
     ("spare", "A spare in the server", [("yes", True), ("no, a new disk takes a day", False)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The sick disk, and copying it",
    second="Worked out from the other three",
    good="Protected, and well",
    warn="Dead, and no protection left",
    off="Empty, retired or switched off",
    ledger={"Protected": "good", "Protected, and copying": "on", "Without protection": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
