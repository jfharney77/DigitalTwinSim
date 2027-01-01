"""One folder in two towns, and 400 files deleted by mistake: where the files are after each run.

The ledger splits the 10,000 files into those that exist in both towns, in one
of them, and nowhere. The total never moves.
"""

from __future__ import annotations

from math import ceil

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CHECK_S, EVERY_MIN, FILES, FILES_PER_SQUARE, SLIP_AT, SLIP_FILES
from .leveling import L

ACT_PHASE = "mirror"
ACT_TITLE = "Delete the wrong folder, and wait for the clock"
INTRO = L(
    novice="A company keeps its files in one town and has a second copy in another, in case the first building burns down. Then somebody deletes 400 files by mistake. Watch what the "
           "second copy does about it.",
    standard="SyncIQ keeps a folder in another town equal to the one at home. It carries over what is new and what has changed, and it carries over deletions as well. After a fire "
             "that is what one wants. After a mistake it isn't.",
    expert="SyncIQ synchronize policy: deletions replicate. It gives DR, and no history unless target snapshots are kept.")

EQUAL, COPY = "equal", "copy"
SLIP_SQUARES = SLIP_FILES // FILES_PER_SQUARE
SQUARES = FILES // FILES_PER_SQUARE
#: Where the deleted folder sits among the squares.
FIRST = 43


def wait_for_run(every: float, slip: float = SLIP_AT) -> float:
    """Minutes from the slip to the first run after it, with runs at every multiple of ``every``."""
    n = ceil(slip / every)
    return (n if n * every > slip else n + 1) * every - slip


def places(after: float, every: float = EVERY_MIN, rule: str = EQUAL, pictures: bool = False) -> tuple[int, int, int]:
    """Files in both towns, in one, and nowhere, ``after`` minutes after the slip."""
    removed_there = rule == EQUAL and after >= wait_for_run(every)
    nowhere = SLIP_FILES if removed_there and not pictures else 0
    return FILES - SLIP_FILES, SLIP_FILES - nowhere, nowhere


def book(both: int, one: int, nowhere: int):
    return ledger("Where the files are", "files", [("In both towns", both), ("In one town only", one), ("Nowhere", nowhere)], "All files of the company", "arithmetic")


def _cells(tone: str, hole: str | None):
    """All drawers in one colour, with the 400 files drawn apart when they differ."""
    if hole is None:
        return [(tone, SQUARES)]
    return [(tone, FIRST), (hole, SLIP_SQUARES), (tone, SQUARES - FIRST - SLIP_SQUARES)]


def _step(label: str, when: str, where: tuple[int, int, int], prose: dict[str, str], *, home: tuple[str, str, list], far: tuple[str, str, list], people: tuple[str, str],
          clock: str, syncs: str = "waits", new: int = 0, gone: int = 0, write: str = "only the rule", old: tuple[str, str] = ("none kept", "off"), undo: str, lines=(),
          extra: tuple[str, ...] = (), hold: int = 3) -> dict:
    both, one, nowhere = where
    running = bool(new or gone)
    looks = [
        look("home", home[0], tone=home[1], cells=home[2]),
        look("far", far[0], tone=far[1], cells=far[2]),
        look("rule", "make it equal", tone="on"),
        look("clock", clock, tone="off" if clock == "stopped" else "on"),
        look("synciq", syncs, tone="on" if running else "off"),
        look("slip-new", f"{new:,}" if new else "none", tone="on" if new else "off"),
        look("slip-changed", "none", tone="off"),
        look("slip-gone", f"{gone:,}" if gone else "none", tone="warn" if gone else "off"),
        look("people", people[0], tone=people[1]),
        look("nowhere", f"{nowhere:,} files" if nowhere else "no files", tone="warn" if nowhere else "off", fill=nowhere / FILES),
        look("who-writes", write, tone="on" if write == "everybody" else "off"),
        look("pictures", old[0], tone=old[1]),
    ]
    if running:
        lines = [line("home", "synciq", tone="on", weight=0.4), line("synciq", "far", tone="warn" if gone else "on", weight=0.4), *lines]
    lit = ["home", "far", *(["synciq", "clock"] if running else []), *(["slip-new"] if new else []), *(["slip-gone"] if gone else []), *(["nowhere"] if nowhere else []), *extra]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(both, one, nowhere),
                readouts=[readout("can the mistake be undone?", undo), readout("next run", clock)])


def simulate() -> list[IdeaState]:
    slip = places(1)
    ten = places(wait_for_run(EVERY_MIN))
    kept = places(wait_for_run(EVERY_MIN), pictures=True)
    return number([
        step(L, SETUP, "A folder full of files", dict(
            novice=f"On the left are the files of a company: letters, drawings, invoices. There are {FILES:,} of them, and each small square stands for a hundred. They live on a PowerScale, "
                   "which is a storage machine that a whole company shares.",
            standard=f"The company's {FILES:,} files lie on a PowerScale at home, a storage cluster that everybody shares. One square is {FILES_PER_SQUARE} files.",
            expert=f"Source directory on the home cluster: {FILES:,} files, {FILES_PER_SQUARE} to a cell."),
             when="last week", lit=["home", "people"], looks=[look("home", f"{FILES:,} files", tone="second", cells=[("second", SQUARES)]), look("people", "work here")],
             lines=[line("people", "home", weight=0.3)]),
        step(L, SETUP, "A second machine in another town", dict(
            novice="If that building burns down, everything is gone. So the company puts a second machine in another town, on the right. A program named SyncIQ is to keep it up to date. "
                   "It looks at the left side at set times, writes down what is new, what has changed and what has gone, and does the same on the right.",
            standard="A second PowerScale stands in another town. SyncIQ is the program that keeps a folder there equal to the one at home. At set times it compares home with how home "
                     "looked at the last run, and carries the differences over: new, changed, gone.",
            expert="Target cluster at the DR site. SyncIQ diffs two source snapshots and ships creates, changes and deletes."),
             when="last week", lit=["far", "synciq", "slip-new", "slip-changed", "slip-gone", "who-writes"],
             looks=[look("far", "still empty", tone="off"), look("synciq", "looks and copies"), look("who-writes", "only the rule")]),
        _step("The rule is written", "Monday, 8:10", (0, FILES, 0), dict(
            novice="Somebody writes the rule: make the right side equal to the left, at every full hour. It hasn't run yet. All files are in one town only.",
            standard="The rule is set to \"synchronize\", which means equal, and runs at every full hour. Nothing has been copied yet, so all 10,000 files are in one town.",
            expert="Synchronize policy, hourly schedule, no run yet."),
              home=(f"{FILES:,} files", "second", _cells("second", None)), far=("still empty", "off", []), people=("at work", "on"), clock="at 9:00", undo="nothing has happened yet",
              extra=("rule", "clock")),
        _step("The first run", "Monday, 9:00", (FILES, 0, 0), dict(
            novice="The clock strikes nine and SyncIQ carries everything over. Each file now exists twice, in two towns. The building may burn down.",
            standard="The first run carries all 10,000 files over. Each one is in both towns now. From here on, only differences travel.",
            expert="Initial full sync done: 10,000 in both."),
              home=(f"{FILES:,} files", "on", _cells("on", None)), far=("equal to home", "on", _cells("on", None)), people=("at work", "on"), clock="at 10:00", syncs="copies",
              new=FILES, undo="nothing has happened yet"),
        _step("Somebody deletes the wrong folder", "Monday, 9:10", slip, dict(
            novice="Ten minutes later somebody tidies up and deletes a folder with 400 files that were still needed. At home there is a hole. On the right they are all still there, drawn in "
                   "blue. Whoever notices now can fetch them back.",
            standard="At 9:10 a folder with 400 files is deleted by mistake. The far copy still has them, in blue, because nothing has run since nine. There are 50 minutes left to notice.",
            expert="400 files deleted at source, still on target. Window: 50 min."),
              home=("400 deleted", "warn", _cells("on", "off")), far=("400 still here", "second", _cells("on", "second")), people=("one slip", "warn"), clock="at 10:00",
              undo="yes, until 10:00", lines=[line("people", "home", tone="warn", weight=0.3)], extra=("people", "clock")),
        _step("The next run makes both sides equal", "Monday, 10:00", ten, dict(
            novice="At ten SyncIQ looks at the left side and writes on its list: 400 gone. Then it does its job and removes the same 400 on the right. Now they are nowhere. Nothing is "
                   "broken and no light is red. SyncIQ can't tell a mistake from a clear-out, so it copied the mistake.",
            standard="The run at 10:00 finds 400 files gone at home and removes them in the other town. That is what the rule says. Nothing has failed. The one snapshot that SyncIQ itself "
                     "keeps over there has been replaced by this run as well, so the 400 files exist nowhere.",
            expert="Deletes replicated on schedule; the single failover snapshot rolls forward. 400 files in neither place."),
              home=("400 missing", "on", _cells("on", "off")), far=("400 missing", "on", _cells("on", "off")), people=("nobody noticed", "off"), clock="at 11:00",
              syncs="removes 400", gone=SLIP_FILES, undo="no", hold=5),
        _step("The first building loses its power", "Monday night", (0, FILES - SLIP_FILES, SLIP_FILES), dict(
            novice="In the night the first building goes dark. This is the day SyncIQ was bought for. The right side is opened for everybody, and 9,600 files are there. The 400 are still "
                   "missing. The power cut didn't take them. They were lost at ten in the morning.",
            standard="The home cluster is down, and the far folder is opened for work. 9,600 files are at hand while a whole building is dark, which is what the program is for. The 400 are "
                     "missing here too, and the power cut has nothing to do with it.",
            expert="Failover: target set to allow writes, 9,600 files served. The 400 went with the 10:00 run."),
              home=("no power", "off", [("off", SQUARES)]), far=("400 missing", "second", _cells("second", "off")), people=("use the far copy", "on"), clock="stopped", syncs="stopped", write="everybody",
              undo="no", extra=("nowhere", "who-writes", "people"), hold=4),
        _step("The same morning, with old snapshots kept", "Monday, 10:00, again", kept, dict(
            novice="Now the same morning once more, with one difference. The far side keeps a picture of the folder from each hour and holds on to it for a week. SyncIQ removes the 400 files "
                   "as before, but the picture from nine o'clock still has them. That costs a second license and room for everything that was deleted during the week.",
            standard="Once more, with older snapshots kept at the far side. The run removes the 400 files from the folder, and the snapshot of 9:00 still holds them. The price is a SnapshotIQ "
                     "license over there and the room that deleted and changed files go on taking.",
            expert="Same run with SnapshotIQ archiving on target: 400 files recoverable from the 9:00 snapshot. Costs a license and churn capacity."),
              home=("400 missing", "on", _cells("on", "off")), far=("400 missing", "on", _cells("on", "off")), people=("can ask for it", "on"), clock="at 11:00", syncs="removes 400",
              gone=SLIP_FILES, old=("400 inside", "second"), undo="yes, for a week", lines=[line("far", "pictures", tone="second", weight=0.3)], extra=("pictures",), hold=4),
    ])


_RULES = [("Make it equal", (EQUAL, False)), ("Make it equal, and keep a week of snapshots", (EQUAL, True)), ("Copy, and never delete", (COPY, False))]
_EVERY = [("on every change", CHECK_S / 60), ("every 15 minutes", 15), ("every hour", 60), ("every 4 hours", 240), ("every night", 1440)]
_NOTICED = [("3 minutes later", 3), ("half an hour later", 30), ("two hours later", 120), ("the next day", 1500)]


def _span(minutes: float) -> str:
    if minutes < 1:
        return f"{round(minutes * 60)} seconds"
    if minutes < 60 or minutes % 60:
        h, m = divmod(round(minutes), 60)
        return " and ".join(filter(None, [f"{h} hour{'s' if h > 1 else ''}" if h else "", f"{m} minutes" if m else ""]))
    return f"{round(minutes / 60)} hour{'s' if minutes > 60 else ''}"


def _answer(rule: tuple[str, bool], every: float, noticed: float):
    kind, pictures = rule
    where = places(noticed, every, kind, pictures)
    wait = _span(wait_for_run(every))
    fire = f"A fire could cost up to {_span(every)} of work."
    if where[2]:
        return book(*where), f"Too late: the 400 files left the far copy after {wait}, with the next run. {fire}", "warn"
    if kind == COPY:
        return book(*where), f"The 400 files are in the far copy, and so is everything else that was ever deleted. It only grows. {fire}", "good"
    if noticed < wait_for_run(every):
        return book(*where), f"In time: the next run comes {wait} after the slip, and until then the far copy has the 400 files. {fire}", "good"
    return book(*where), f"The run has removed the 400 files, and an older snapshot still has them. {fire}", "good"


WHAT_IF = what_if(
    "Set the clock yourself",
    L(novice="Choose the rule, how often it runs, and how soon somebody notices the mistake. Try to make a fire and a mistake harmless at the same time. With the first rule that can't be done.",
      standard="Choose the rule, how often it runs and when the mistake is noticed. The more often it runs, the less a fire costs, and the less time there is to notice a mistake.",
      expert="Rule × RPO × detection time. Without snapshots, a tighter RPO shortens the undo window."),
    [("rule", "The rule", _RULES, 0), ("every", "It runs", _EVERY, 2), ("noticed", "Somebody notices", _NOTICED, 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="In both towns, or at work on it",
    second="In one town only",
    warn="Deleted, or gone from both towns",
    off="Not there, or waiting",
    ledger={"In both towns": "on", "In one town only": "second", "Nowhere": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
