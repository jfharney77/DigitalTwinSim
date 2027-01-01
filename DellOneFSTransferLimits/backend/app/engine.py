"""An archive of 500 TB with a mark at 90%: what the nightly job carries in, and what it leaves lying.

The ledger divides the archive into what is filled, what the job may still fill
and what is kept back from it. The total never moves.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ARCHIVE, DEFAULT_MARK, DELETED, DIRECT, FILLED, NEW, OLD, SQUARE
from .leveling import L

ACT_PHASE = "mark"
ACT_TITLE = "Clear old files into the archive, and see where the job stops"
INTRO = L(
    novice="A large storage system has fast, dear disks and slow, cheap ones. Every night a job carries old files from the fast disks to the slow ones, which are the archive. An archive can get full. Watch where the job stops, and "
           "what becomes of the files that it doesn't carry.",
    standard="A PowerScale cluster moves old files from fast disks to an archive every night. Since version 9.5 the job stops when the archive is 90% full. Every file is then where the rule wants it or where it was before. What stays "
             "behind takes up room on the fast disks.",
    expert="OneFS 9.5 SmartPools transfer limits: 90% default, no spillover from policy jobs, stranded data on the fast tier.")


class Store(NamedTuple):
    filled: int      #: TB in the archive
    old: int         #: TB of old files still on the fast disks
    direct: int = 0  #: TB of the archive that somebody wrote past the mark
    spilled: int = 0  #: TB that went to another group


def mark_tb(mark: int | None) -> int:
    """The mark in TB; without one the whole archive is open."""
    return ARCHIVE if mark is None else ARCHIVE * mark // 100


def run_job(s: Store, mark: int | None = DEFAULT_MARK) -> Store:
    """One night: old files go in up to the mark. With no mark the job goes on, and what finds no room spills over."""
    moved = min(s.old, max(0, mark_tb(mark) - s.filled))
    left = s.old - moved
    if mark is None:
        return Store(s.filled + moved, 0, s.direct, s.spilled + left)
    return s._replace(filled=s.filled + moved, old=left)


def write_directly(s: Store, tb: int, mark: int | None = DEFAULT_MARK) -> Store:
    """Somebody copies straight into the archive. The mark has no say in it."""
    fits = min(tb, ARCHIVE - s.filled)
    filled = s.filled + fits
    return s._replace(filled=filled, direct=max(0, filled - mark_tb(mark)), spilled=s.spilled + tb - fits)


def delete(s: Store, tb: int, mark: int | None = DEFAULT_MARK) -> Store:
    filled = s.filled - tb
    return s._replace(filled=filled, direct=max(0, filled - mark_tb(mark)))


def rooms(s: Store, mark: int | None = DEFAULT_MARK) -> tuple[int, int, int]:
    """Filled, open to the job, kept back from it."""
    free = max(0, mark_tb(mark) - s.filled)
    return s.filled, free, ARCHIVE - s.filled - free


def book(filled: int, free: int, kept: int):
    return ledger(f"The archive's {ARCHIVE} TB", "TB", [("Filled", filled), ("Still open to the job", free), ("Kept back from the job", kept)], "The whole archive", "arithmetic")


def _squares(s: Store, moved: int) -> list[tuple[str, int]]:
    """The archive from the top square down: kept back, open, past the mark, brought tonight, there before."""
    filled, free, kept = rooms(s)
    return [("off", kept // SQUARE), ("good", free // SQUARE), ("warn", s.direct // SQUARE), ("on", moved // SQUARE), ("second", (filled - s.direct - moved) // SQUARE)]


def _step(label: str, when: str, s: Store, prose: dict[str, str], *, moved: int = 0, ran: bool = False, direct: bool = False, hold: int = 3) -> dict:
    filled, free, _ = rooms(s)
    over = s.direct > 0
    share = filled * 100 // ARCHIVE
    looks = [
        look("rule", "to the archive", "on"),
        look("mark", f"{DEFAULT_MARK}%, or {mark_tb(DEFAULT_MARK)} TB", "warn" if ran and s.old else "on"),
        look("fast", f"{s.old} TB old" if s.old else "none old", "warn" if s.old and ran else ("on" if s.old else "good"), cells=[("second", NEW // SQUARE), ("on", s.old // SQUARE), ("off", (OLD - s.old) // SQUARE)]),
        look("job", (f"carries {moved} TB" if moved else "carries nothing") if ran else "asleep", ("on" if moved else "warn") if ran else "off"),
        look("archive", f"{share}% full", "warn" if over else "second", cells=_squares(s, moved)),
        look("hatch", f"copies {DIRECT} TB" if direct else "nobody", "warn" if direct else "off"),
        look("other", "gets nothing", "off"),
        look("left", f"{s.old} TB" if s.old else "nothing", "warn" if s.old and ran else ("on" if s.old else "good"), fill=s.old / OLD),
    ]
    lines = []
    if ran:
        lines.append(line("mark", "job", tone="on" if moved else "warn", weight=0.2))
    if moved:
        lines += [line("fast", "job", weight=moved / OLD), line("job", "archive", weight=moved / OLD)]
    if direct:
        lines.append(line("hatch", "archive", tone="warn", weight=0.5))
    lit = ["archive", "fast", "left", *(["job", "mark"] if ran else []), *(["hatch"] if direct else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(*rooms(s)),
                readouts=[readout("old files still on the fast disks", f"{s.old} TB" if s.old else "none"), readout("carried tonight", f"{moved} TB")])


def simulate() -> list[IdeaState]:
    evening = Store(FILLED, OLD)
    first = run_job(evening)
    second = run_job(first)
    pushed = write_directly(second, DIRECT)
    emptied = delete(pushed, DELETED)
    last = run_job(emptied)
    top = mark_tb(DEFAULT_MARK)
    return number([
        step(L, SETUP, "Fast disks, an archive and a rule", dict(
            novice="On the left are fast disks. Everything new is written there. On the right is the archive, large and slow. One square is 10 terabytes. A rule says that files nobody has touched for 90 days belong in the archive. They "
                   "are yellow. A job carries them over at night.",
            standard="Fast disks are on the left and the archive is on the right, 10 TB to a square. A rule sends files that have not been touched for 90 days to the archive, and a job carries it out once a day.",
            expert="Fast tier, archive tier, one file pool policy, daily SmartPools job. 10 TB a cell."),
             when="Monday", lit=["rule", "fast", "job", "archive"],
             looks=[look("rule", "to the archive", "on"), look("fast", "200 TB", "second", cells=[("second", NEW // SQUARE), ("on", OLD // SQUARE)]), look("job", "every night", "on"),
                    look("archive", f"{ARCHIVE} TB", "second", cells=_squares(evening, 0))],
             lines=[line("fast", "job", weight=0.4), line("job", "archive", weight=0.4)]),
        step(L, SETUP, "What a full archive used to mean", dict(
            novice="In older versions the job didn't look how full the archive was. When the archive had no room left, the files went to some other group of disks, wherever there was space. The rule said archive, and the files weren't there. "
                   "Nobody would have looked for them in that place.",
            standard="Before version 9.5 a full archive didn't stop the job. What no longer fitted spilled over into another group of disks. The rule said one thing and the disks another.",
            expert="Pre-9.5: policy jobs overfill the target and spill into other pools."),
             when="before version 9.5", lit=["job", "archive", "other"],
             looks=[look("archive", "100% full", "warn", cells=[("second", ARCHIVE // SQUARE)]), look("other", "strays", "warn"), look("job", "goes on", "warn")],
             lines=[line("job", "other", tone="warn", weight=0.5)]),
        _step("A mark near the top", "Monday, 22:00", evening, dict(
            novice=f"Now there is a mark. When the archive is {DEFAULT_MARK}% full, the job stops. The archive holds {FILLED} terabytes, the mark is at {top}, and the last {ARCHIVE - top}, the dark squares at the top, are kept back from the job. "
                   f"{OLD} terabytes of old files are waiting on the left.",
            standard=f"The mark stands at {DEFAULT_MARK}%, which is {top} of {ARCHIVE} TB. {FILLED} are filled and {top - FILLED} are open to the job, in green. The top {ARCHIVE - top} are kept back. {OLD} TB of old files wait on the fast disks.",
            expert=f"{FILLED}/{ARCHIVE} TB used, limit {top}, {OLD} TB eligible.")),
        _step("The job stops in the middle of its work", "Tuesday, 02:00", first, dict(
            novice=f"The job carries old files over until the archive reaches the mark. That is {first.filled - FILLED} terabytes. Then it leaves the rest alone. {first.old} terabytes stay on the fast disks, where they were yesterday. "
                   "Every file is either where the rule wants it or where it was before. None is anywhere else.",
            standard=f"The job carries {first.filled - FILLED} TB, reaches {top} and moves nothing more. {first.old} TB stay where they were. Every file is in one of two places that anybody can explain.",
            expert=f"{first.filled - FILLED} TB moved, limit reached, {first.old} TB left in place. No spillover."), moved=first.filled - FILLED, ran=True, hold=5),
        _step("The next night nothing moves", "Wednesday, 02:00", second, dict(
            novice=f"The job runs again. The archive is still at the mark, so it carries nothing. Nothing has gone wrong. But {second.old} terabytes of old files go on lying on the dear disks, and somebody has to look to know it. Without the mark all "
                   f"{OLD} would have fitted this time, with {ARCHIVE - FILLED - OLD} to spare.",
            standard=f"The job runs and moves nothing. {second.old} TB of old files keep their place on the fast disks. Dell's article names no alarm for this. Without the mark all {OLD} TB would have fitted, and the archive would be at 96%.",
            expert=f"No-op pass. {second.old} TB stranded on the fast tier; no event described. Unlimited, it would have fitted at 96%."), ran=True, hold=4),
        _step("Somebody copies straight into the archive", "Wednesday, 15:00", pushed, dict(
            novice=f"In the afternoon somebody copies {DIRECT} terabytes straight into the archive. The mark doesn't stop them. It counts only for the job. The orange squares are past the mark, and only {ARCHIVE - pushed.filled} terabytes are free now.",
            standard=f"A person writes {DIRECT} TB directly into the archive, and the mark has no say in that. It holds only for the jobs that carry out rules. The archive is at 98%.",
            expert=f"Direct ingress ignores the limit: {pushed.filled}/{ARCHIVE} TB. Spillover is still possible at 100%."), direct=True, hold=3),
        _step("Room is made, and the rest follows", "Friday, 02:00", last, dict(
            novice=f"On Thursday somebody deletes {DELETED} terabytes from the archive that nobody needs. The first {pushed.direct} only bring it back to the mark. The other {top - emptied.filled} make room, and in the night the job carries the last "
                   f"{emptied.old} terabytes over. Now the fast disks are rid of them. It took a person to notice.",
            standard=f"{DELETED} TB are deleted. {pushed.direct} of them only undo what went past the mark, and {top - emptied.filled} open room for the job. The following night it carries the remaining {emptied.old} TB, and the archive is at the mark again.",
            expert=f"{DELETED} TB freed: {pushed.direct} to get back to the limit, {top - emptied.filled} usable. Backlog cleared at {last.filled} TB."), moved=emptied.old, ran=True, hold=4),
    ])


def _answer(filled: int, old: int, mark: int | None):
    s = run_job(Store(filled, old), mark)
    moved = old - s.old - s.spilled
    if s.spilled:
        said, tone = f"{moved} TB go in and the archive is full to the last place. {s.spilled} TB land in some other group of disks, where the rule doesn't say they are.", "warn"
    elif s.old:
        said, tone = (f"{moved} TB go in" if moved else "Nothing goes in") + f", and {s.old} TB of old files stay on the fast disks.", "on"
    else:
        said, tone = f"All {old} TB go in. The archive is {s.filled * 100 // ARCHIVE}% full.", "good"
    return book(*rooms(s, mark)), said, tone


WHAT_IF = what_if(
    "Set the mark yourself",
    L(novice="Choose how full the archive is, how much old data is waiting, and where the mark stands. Look for the point where files begin to stay behind. Then turn the mark off and look for the point where they go astray.",
      standard="Choose how full the archive is, how much is waiting, and the mark. With a mark, whatever doesn't fit stays behind. With none, it lands somewhere else, but only once the archive is quite full.",
      expert="Usage × backlog × limit. Stranded with a limit, spilled without."),
    [("filled", "Already in the archive", [(f"{n} TB", n) for n in (300, 400, 440, 460, 490)], 1),
     ("old", "Old files waiting", [(f"{n} TB", n) for n in (20, 50, 80, 120)], 2),
     ("mark", "The mark", [("80%", 80), ("90%", 90), ("95%", 95), ("Turned off", None)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Old files, and the job that carries them",
    second="New files, or already in the archive",
    good="Open to the job, or nothing left to carry",
    warn="Past the mark, or left behind",
    off="Kept back from the job, or nothing there",
    ledger={"Filled": "second", "Still open to the job": "good", "Kept back from the job": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
