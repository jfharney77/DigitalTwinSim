"""Ten testers who see 100 TB, and how much of it exists.

The ledger splits what the testers see into full copies, blocks they have written
themselves and blocks they borrow from a frozen state. Beside it runs what is on
the disks, where the frozen state weighs more the further the original moves on.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, bar, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import FOLDER_TB, OWN_SHARE, TESTERS
from .leveling import L

ACT_PHASE = "ten-readers"
ACT_TITLE = "Ten people, ten terabytes each, and what is on the disks"
INTRO = L(
    novice="Ten people want to try out a program, each with the real data, and each wants to be allowed to spoil them. The honest way is to copy the data ten times. There is another: everybody gets a folder that looks full and is "
           "empty. Watch what is on the disks, and what nobody thinks of in the weeks after.",
    standard="A writable snapshot is a folder that borrows everything from a frozen state of the original and keeps only what its user changes. Ten testers work on 100 TB, and 3 of them exist. The frozen state can't go until the last "
             "tester has finished.",
    expert="Redirect-on-write clones of a directory in OneFS: consumption against full copies, and the locked backing snapshot as the original diverges.")


def seen(testers: int, own: float, copies: bool = False) -> tuple[float, float, float]:
    """TB that the testers see: copied in full, written by themselves, borrowed."""
    total = testers * FOLDER_TB
    if copies:
        return total, 0, 0
    mine = round(total * own, 2)
    return 0, mine, round(total - mine, 2)


def on_disks(testers: int, own: float, rewritten: float, copies: bool = False) -> tuple[float, float, float]:
    """TB on the disks: the original, what belongs to the testers, and the part of the frozen state that the original no longer shares."""
    copied, mine, _ = seen(testers, own, copies)
    return FOLDER_TB, copied + mine, 0 if copies or not testers else round(FOLDER_TB * rewritten, 2)


def book(parts: tuple[float, float, float]):
    return ledger("What the testers see", "TB", [("Copied in full", parts[0]), ("Written by themselves", parts[1]), ("Borrowed", parts[2])], "All that they see", "arithmetic")


AXIS = on_disks(TESTERS, 0, 0, copies=True)[0] + on_disks(TESTERS, 0, 0, copies=True)[1]


def _step(label: str, when: str, own: float, rewritten: float, prose: dict[str, str], *, copies: bool = False, original: str, frozen: str, hold: int = 3, fresh: bool = False) -> dict:
    parts = seen(TESTERS, own, copies)
    copied, mine, borrowed = parts
    base, theirs, old = on_disks(TESTERS, own, rewritten, copies)
    total = base + theirs + old
    lit = ["original", "seen", "disks"]
    looks = [look("original", original, tone="on"), look("seen", "100 TB copied" if copied else f"{mine:g} TB are theirs" if mine else "100 TB borrowed", tone="warn" if copied else "good" if mine else "second",
                                                        cells=[("warn", round(copied)), ("good", round(mine)), ("second", round(borrowed))])]
    lines = []
    if copies:
        lines.append(line("original", "seen", tone="warn", weight=1))
        looks += [look("frozen", "not needed", tone="off"), look("keys", "none", tone="off")]
    else:
        lit += ["frozen", "keys"]
        looks += [look("frozen", frozen, tone="warn" if old else "second"), look("keys", f"{TESTERS} in the lock", tone="second", cells=[("second", TESTERS)])]
        lines.append(line("frozen", "seen", tone="second", weight=0.7))
        if fresh or not mine:
            lines.append(line("original", "frozen", tone="on", weight=0.4))
    if mine:
        lit.append("own")
        looks.append(look("own", f"{mine:g} TB", tone="good"))
        lines.append(line("seen", "own", tone="good", weight=0.4))
    elif fresh:
        looks.append(look("own", "thrown away", tone="off"))
    stack = bar("disks", AXIS, [("on", base, f"the original, {base} TB"), ("warn", old, f"the old state, {old:g} TB"), ("good" if mine else "warn", theirs, f"ten full copies, {theirs:g} TB" if copies else "")],
                marks=[(total, f"{total:g} TB")])
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(parts), bars=[stack],
                readouts=[readout("on the disks", f"{total:g} TB"), readout("the original since then", "the same" if not rewritten else "all rewritten")])


_ONLY_ORIGINAL = bar("disks", AXIS, [("on", FOLDER_TB, f"the original, {FOLDER_TB} TB")], marks=[(FOLDER_TB, f"{FOLDER_TB} TB")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "One folder, ten testers", dict(
            novice=f"A folder on a storage cluster holds {FOLDER_TB} terabytes, as much as twenty laptops with half a terabyte each. People work in it all day. Ten others want to test a new program with the same data, and each needs a copy that they may "
                   "spoil.",
            standard=f"A folder with {FOLDER_TB} TB is in daily use. Ten testers each need the same data, and each has to be able to write in them.",
            expert=f"{FOLDER_TB} TB directory in production, ten writable test environments wanted."),
             when="Monday morning", lit=["original", "disks"], bars=[_ONLY_ORIGINAL], looks=[look("original", f"{FOLDER_TB} TB, in use")]),
        step(L, SETUP, "A frozen state", dict(
            novice="The cluster can hold on to the folder as it is at this moment. That is called a snapshot. It takes no room at first, because it is the same as the real one. Nobody can change anything in it. Only when something "
                   "in the real folder is overwritten does the old version have to be kept.",
            standard="A snapshot keeps the folder as it is now. It can only be read. At first it takes no room, because it shares everything with the original. Each block that is overwritten in the original is then kept for the snapshot.",
            expert="Read-only SnapshotIQ snapshot; space grows with divergence from the head."),
             when="Monday, a minute later", lit=["original", "frozen", "disks"], bars=[_ONLY_ORIGINAL], looks=[look("original", "10 TB, in use"), look("frozen", "takes no room", tone="second")], lines=[line("original", "frozen", tone="on")]),
        _step("Ten real copies", "the honest way", 0, 0, dict(
            novice="The honest way first: copy it ten times. Each square in the middle is one terabyte that a tester can see. All 100 are real copies, in orange. With the original that makes 110 terabytes on the disks, and most of them "
                   "will never be looked at.",
            standard="Ten full copies: the testers see 100 TB, and all of it is stored again. With the original there are 110 TB on the disks, most of which nobody will open.",
            expert="Ten full copies: 110 TB."), copies=True, original="10 TB, in use", frozen=""),
        _step("Ten folders that are empty", "the other way, Monday", 0, 0, dict(
            novice="Now the other way. Each tester gets a folder that looks full. In truth nothing is in it. Whoever opens a file reads it from the frozen state, in blue. Making ten of them takes a moment, and the disks hold what they "
                   "held before. In return, the frozen state is locked, and each of the ten has a key in the lock.",
            standard="Ten writable snapshots on the same frozen state. Nothing is copied, and every file is read from there. The testers see 100 TB, and there are still 10 TB on the disks. The frozen state is locked as long as one of the "
                     "ten exists.",
            expert="Ten writable snapshots: 0 TB data consumed, backing snapshot locked."), original="10 TB, in use", frozen="read by all ten"),
        _step("Each has changed 3%", "Friday", OWN_SHARE, 0, dict(
            novice="The testers have worked for a week. Whenever somebody changed something, only the changed piece was put down in their own folder, in green. Each sees their own notes and around them the old rest. Together they have "
                   "written three terabytes. Ten people work on 100 terabytes, and 13 are on the disks.",
            standard="Each has changed 3% of what they see. Only the changed blocks are written, into the tester's own folder. Ten people work on 100 TB, 3 TB of them are really theirs, and there are 13 TB on the disks and not 110. Names and "
                     "properties of the files come on top and aren't counted here.",
            expert="3% divergence each: 3 TB of copy-on-write data, 13 TB in all against 110. Metadata extra."), original="10 TB, in use", frozen="read by all ten", hold=5),
        _step("Weeks later, and nobody has tidied up", "five weeks later", OWN_SHARE, 1, dict(
            novice="The tests are long over, but the ten folders are still there. Meanwhile people have gone on working, and everything in the real folder is new. So the frozen state no longer shares anything with it. It is a second full "
                   "copy now, in orange, ten terabytes that nobody ordered. Nobody can delete it, because there are still keys in the lock.",
            standard="Nobody has written more, and the disks are 10 TB fuller. All of the original has been rewritten since, so the frozen state shares nothing with it any more. It is held for the ten folders, and it can't be deleted until the "
                     "last of them has gone.",
            expert="Original fully diverged: the locked backing snapshot now holds 10 TB exclusively. 23 TB."), original="all new since", frozen="10 TB of old", hold=4),
        _step("All thrown away and made anew", "the same afternoon", 0, 0, dict(
            novice="There is no button that brings such a folder up to date. One throws it away, each of the ten by hand, and makes a new one from today's state. What the testers wrote is gone with it. Then the lock is free, the old state can "
                   "go too, and the disks are back to ten terabytes.",
            standard="A writable snapshot can't be brought up to date. The ten are deleted, by hand and one at a time, and what the testers wrote goes with them. Then the old state can be deleted, and ten new ones are made from a snapshot "
                     "of today. There are 10 TB on the disks again.",
            expert="No refresh: delete each, drop the backing snapshot, recreate from a current one. Back to 10 TB."), original="10 TB, in use", frozen="today's state", fresh=True),
    ])


def _tb(value: float) -> str:
    return f"{value:g} TB"


def _answer(testers: int, own: float, rewritten: float):
    parts = seen(testers, own)
    here, real = sum(on_disks(testers, own, rewritten)), sum(on_disks(testers, 0, 0, copies=True))
    here = round(here, 2)
    who = "One tester sees" if testers == 1 else f"{testers} testers see"
    what = f"{who} {_tb(testers * FOLDER_TB)}, and there are {_tb(here)} on the disks."
    if here > real:
        return book(parts), f"{what} {'A real copy' if testers == 1 else 'Real copies'} would have made it {_tb(real)}, which is less.", "warn"
    if here == real:
        return book(parts), f"{what} {'A real copy' if testers == 1 else 'Real copies'} would have taken just as much.", "warn"
    return book(parts), f"{what} With {'a real copy' if testers == 1 else 'real copies'} it would be {_tb(real)}.", "good"


WHAT_IF = what_if(
    "Find the case where a real copy is smaller",
    L(novice="Choose how many people test, how much each of them changes, and how much of the real folder has been rewritten since. Look for the case in which an ordinary copy would have taken less room.",
      standard="Choose the number of testers, the share that each changes, and how far the original has moved on. With one tester and an old state that has become a full copy, the saving is gone.",
      expert="Consumption against full copies, by clone count, divergence of clones and divergence of the head."),
    [("testers", "Testers", [(str(n), n) for n in (1, 2, 5, TESTERS, 30)], 3),
     ("own", "Each has changed", [("nothing", 0), ("1%", 0.01), ("3%", OWN_SHARE), ("10%", 0.1), ("50%", 0.5), ("everything", 1)], 2),
     ("rewritten", "The original since then", [("is the same", 0), ("is half rewritten", 0.5), ("is all rewritten", 1)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The original that people work in",
    second="Borrowed from the frozen state",
    good="Written by the testers",
    warn="Stored a second time",
    off="Not needed, or thrown away",
    ledger={"Copied in full": "warn", "Written by themselves": "good", "Borrowed": "second"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
