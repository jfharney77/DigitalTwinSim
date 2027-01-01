"""100 TB with 30 TB of doubles in them: when the space comes back, and why it may not.

The first round takes as many days as the nodes need to read everything. What it
frees is counted when it ends. After that, ordinary work undoes some of it, and a
snapshot from before keeps all of it.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import COPIED_TB, DOUBLE_TB, EDITED_TB, NODES, SMALL_TB, TB_A_DAY_PER_NODE, WORK_DAYS, WRITTEN_TB
from .leveling import L

ACT_PHASE = "night-round"
ACT_TITLE = "One round through 100 TB"
#: The job starts the day after everything was written; the trial run takes that first day.
START_DAY = 1
INTRO = L(
    novice="A thousand people keep files on one large storage system, and many of the files are there more than once. A job can go through them at night, keep one of each, and free the rest. It is patient and slow. See how long it "
           "takes until the space is back, and two things that stop it from ever coming.",
    standard="SmartDedupe looks for doubles after they have been written. On four nodes with 100 TB the first round takes about 25 days. What it frees comes at the end, stays away if an old snapshot holds the blocks, and shrinks again as "
             "people go on working.",
    expert="Post-process dedupe on OneFS: about 1 TB a day for each node, savings deferred, pinned by older snapshots, eroded by overwrites.")


def round_days(nodes: int) -> float:
    return WRITTEN_TB / (nodes * TB_A_DAY_PER_NODE)


def after(days: float, nodes: int = NODES, snapshot: bool = False) -> tuple[float, float, float]:
    """TB kept once, still double and given back, ``days`` after the job was started. No second round runs in between."""
    once, worked = WRITTEN_TB - DOUBLE_TB, days - round_days(nodes)
    if worked < 0 or snapshot:
        return once, DOUBLE_TB, 0
    edited, copied = round(EDITED_TB * worked / WORK_DAYS, 1), round(COPIED_TB * worked / WORK_DAYS, 1)
    once, double = round(once + edited, 1), round(SMALL_TB + copied, 1)
    return once, double, round(WRITTEN_TB - once - double, 1)


def book(parts: tuple[float, float, float]):
    return ledger("What people have written", "TB", [("Kept once", parts[0]), ("Still lying double", parts[1]), ("Given back", parts[2])], "All of it", "arithmetic")


def tb(v: float) -> str:
    return f"{v:g} TB"


def _step(label: str, when: str, day: int, prose: dict[str, str], parts: tuple[float, float, float], *, job: str, trial: str = "25 TB to gain", snapshot: bool = False, site: bool = False, hold: int = 3) -> dict:
    once, double, back = parts
    done = job in ("round finished", "waiting")
    looks = [
        look("shelves", f"{tb(back)} given back" if back else "nothing given back", tone="good" if back else "warn", cells=[("on", round(once)), ("warn", round(double)), ("good", round(back))]),
        look("calendar", f"day {day}", tone="on", fill=day / 40),
        look("job", job, tone="on" if job not in ("not started", "waiting") else "off"),
        look("store", "one of each" if done else "empty", tone="on" if done else "off"),
        look("small-files", f"{tb(SMALL_TB)} double", tone="warn"),
        look("trial", trial, tone="good" if trial != "not yet" else "off"),
        look("snapshot", "holds 25 TB" if snapshot else "none", tone="second" if snapshot else "off"),
        *([look("other-site", "100 TB again", tone="second"), look("people", "edit and copy")] if site else []),
    ]
    lit = ["shelves", "calendar", "job", "store", "small-files", "trial", *(["snapshot"] if snapshot else []), *(["other-site", "people"] if site else [])]
    lines = []
    if job == "round finished":
        lines = [line("job", "shelves", weight=0.5), line("shelves", "store", weight=0.5)]
    if snapshot:
        lines.append(line("shelves", "snapshot", tone="second", moving=False, weight=0.6))
    if site:
        lines += [line("shelves", "other-site", tone="second", weight=0.8), line("people", "shelves", weight=0.4)]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(parts),
                readouts=[readout("days since it was written", str(day)), readout("space to use again", tb(back))])


def simulate() -> list[IdeaState]:
    full = after(0)
    first = round(round_days(NODES))
    return number([
        step(L, SETUP, "Everything is written as it comes", dict(
            novice="A thousand people save their files here, and nobody checks at the door whether the same file is already inside. That keeps saving quick. So the same presentation lies in a thousand folders. Newer systems of this family "
                   "can check at the door, and new ones do. This one was filled without that.",
            standard="People write, and the cluster stores everything as it comes, so that nobody waits. The same file may lie in many folders. Many of today's nodes can find doubles as they come in, and new clusters do. This one was "
                     "filled without it.",
            expert="Written without inline dedupe, as on clusters that predate the 9.4 default. Duplicates land in full."),
             when="over the years", lit=["people", "shelves"], looks=[look("people", "save files"), look("shelves", "100 TB, unchecked")], lines=[line("people", "shelves", weight=0.7)]),
        step(L, SETUP, "How two pieces are found to be alike", dict(
            novice="Each file is made of small pieces of 8 kilobytes. The night job gives a piece a sort of fingerprint and looks for another with the same one. Then it compares the two completely, to be sure. If they are alike, one copy goes "
                   "into a store, and in both files there is only a slip that says where it lies. Very small files aren't worth the trouble and are left alone.",
            standard="The job takes one 8 KB block in sixteen, makes a fingerprint and looks for its like. Two matches are compared byte by byte. One copy goes to a shadow store, and the files point to it. Files under 32 KB are skipped.",
            expert="SHA-1 on 1 in 16 blocks of 8 KB, byte comparison, then sharing through shadow stores. Under 32 KB skipped."),
             when="how it works", lit=["job", "store", "small-files"], looks=[look("job", "compares 8 KB"), look("store", "one of each"), look("small-files", "left alone", tone="off")]),
        _step("All 100 TB are there", "day 0", 0, dict(
            novice="The system holds 100 terabytes. 70 of them, in yellow, are there once. The other 30, in orange, are second copies of something. Nobody sees that. The system is simply full.",
            standard="100 TB have been written: 70 TB that are needed once, and 30 TB of doubles. Nothing tells the user which is which.",
            expert="100 TB logical and physical, 30 TB redundant."), full, job="not started", trial="not yet"),
        _step("A trial run says what could be had", "day 1", START_DAY, dict(
            novice="Before paying for anything, one can have it estimated. The trial run goes through the files, changes nothing, and says: 25 terabytes could come back. The other 5 terabytes of doubles are in very small files, and those are "
                   "left alone. The trial is free. The real job needs a license.",
            standard="The trial run needs no license and changes nothing. It estimates 25 TB. The remaining 5 TB of doubles lie in files under 32 KB, which the job never touches.",
            expert="Assessment job, unlicensed and read-only: 25 TB reclaimable, 5 TB in sub-32 KB files."), full, job="not started"),
        _step("The first round is finished", f"day {START_DAY + first}", START_DAY + first, dict(
            novice="The job has gone through everything once. Each of the four machines manages about 1 terabyte a day, so it took 25 days. Now 25 terabytes are free again, in green. That is one terabyte for each night. It came late, and it "
                   "cost the people who work here no waiting.",
            standard="Four nodes at about 1 TB a day each need 25 days for 100 TB. Now a quarter of the space is back. People could write at full speed all the while, and for 25 days there was nothing to show for it.",
            expert="100 TB at 4 × 1 TB a day: 25 days, 25 TB reclaimed."), after(first), job="round finished", hold=5),
        _step("The same, but an old snapshot is kept", "another building, day 26", START_DAY + first, dict(
            novice="In another building the same job did the same work. But there, a snapshot had been taken on day 0. A snapshot is a picture of everything as it was, and it keeps the old pieces, doubles and all. So the files share their "
                   "pieces now, and no space is free, until the snapshot is deleted. Dell advises running the job first and taking snapshots after that.",
            standard="Here a snapshot from day 0 is still being kept. It owns the old blocks, and the job can't touch them. 25 days of work have freed nothing so far. The space comes when the snapshot goes. Dell advises the first round before "
                     "the first snapshot.",
            expert="Pre-dedupe snapshot pins the original blocks: zero reclaimed until it expires."), after(first, snapshot=True), job="round finished", snapshot=True, hold=4),
        _step("Two weeks of ordinary work", "day 40", START_DAY + first + WORK_DAYS, dict(
            novice="Back in the first building, people have gone on working. Whoever edits a file that was only a slip gets a full copy of that piece again. Others have saved new copies of old files. Of the 25 terabytes 18 are left. So the job has "
                   "to go round again, every two weeks or so. And the copy at the other site was never any smaller: everything arrives there in full.",
            standard="In this example, people have edited 4 TB of shared blocks and saved 3 TB again as new copies. 18 of the 25 TB are left. Dell recommends another round every two weeks. The copy at the other site takes 100 TB all the same.",
            expert="4 TB un-shared by overwrites, 3 TB new duplicates: 18 TB net. Rerun fortnightly. SyncIQ targets are rehydrated."), after(first + WORK_DAYS), job="waiting", site=True, hold=4),
    ])


def _answer(days: int, nodes: int, snapshot: bool):
    parts = after(days, nodes, snapshot)
    need = round_days(nodes)
    if days < need:
        left = need - days
        said, tone = f"Nothing is free yet: the first round needs {need:g} days, and {left:g} {'is' if left == 1 else 'are'} still to go.", "off"
    elif snapshot:
        said, tone = "The round is done and nothing is free: the old pieces belong to the snapshot until it is deleted.", "second"
    elif days == need:
        said, tone = f"The round has just ended, and {tb(parts[2])} are free.", "good"
    elif parts[2] >= 15:
        said, tone = f"{tb(parts[2])} are free, {tb(round(WRITTEN_TB * 0.25 - parts[2], 1))} less than on the day the round ended.", "good"
    else:
        said, tone = f"Only {tb(parts[2])} {'is' if parts[2] == 1 else 'are'} still free, because no second round has run.", "warn"
    return book(parts), said, tone


WHAT_IF = what_if(
    "Start the job and wait",
    L(novice="Choose how many machines the system has, how long ago the job was started, and whether an old snapshot is being kept. Look for the day on which the most space is free, and for what happens afterwards if the job isn't run again.",
      standard="Choose the nodes, the days since the start and whether an older snapshot exists. The gain is largest on the day the round ends and shrinks from there if no second round runs.",
      expert="Node count, elapsed days, pre-dedupe snapshot. Single pass only."),
    [("days", "Days since the job started", [(str(d), d) for d in (1, 5, 10, 25, 39, 53)], 3),
     ("nodes", "Nodes in the cluster", [(str(n), n) for n in (NODES, 10, 20)], 0),
     ("snapshot", "A snapshot from before the job", [("none", False), ("still kept", True)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Kept once, or the job at work",
    second="Full copies elsewhere: snapshot, other site",
    good="Space given back, or to be gained",
    warn="Lying there a second time",
    ledger={"Kept once": "on", "Still lying double": "warn", "Given back": "good"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
