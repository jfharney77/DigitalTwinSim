"""Two firms on one storage cluster, and 50 numbers that both have given out.

The ledger splits 1,000 people into those who reach their own files and no
others, those who can't get in, and those who can open somebody else's. A number
is dangerous only where two lists of people meet over the same folders.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import FIRST_FIRM, MOST_ZONES, SECOND_FIRM, SHARED_TB, USED_TWICE
from .leveling import L

ACT_PHASE = "two-doors"
ACT_TITLE = "Put two firms on one cluster, and see whose files they can open"
INTRO = L(
    novice="A firm keeps all its files on one large storage system. Then it buys another firm, and both are to use it. Each has a list of employees with numbers, and nobody ever compared the two "
           "lists. Number 1001 is a bookkeeper in one firm and a truck driver in the other. Watch what the storage makes of that.",
    standard="Two firms share a PowerScale cluster, and each brings its own list of people. 50 numbers appear on both lists. Whether that matters depends on whether the two lists meet over the same "
             "folders, and an access zone keeps them apart.",
    expert="Multi-tenant access zones against colliding UIDs: two UNIX directories, 50 duplicate UIDs, one namespace.")

PEOPLE = FIRST_FIRM + SECOND_FIRM
#: People that one square on the map stands for.
SQUARE = 10


def at_risk(used_twice: int, lists_meet: bool, *, writes: str = "number", same_list: bool = False) -> int:
    """People who can open somebody else's files, at most.

    Two people share a number only if two different lists are asked about the same
    folder and the number is what the disk has written down."""
    return 2 * used_twice if lists_meet and writes == "number" and not same_list else 0


def split(inside: int, risk: int) -> tuple[int, int, int]:
    return inside - risk, PEOPLE - inside, risk


def book(parts: tuple[int, int, int]):
    own, out, others = parts
    return ledger("The 1,000 people of both firms", "people", [("Reach their own files and no others", own), ("Can't get in", out), ("Can open somebody else's", others)],
                  "Everybody", "arithmetic")


def _step(label: str, when: str, prose: dict[str, str], *, second_in: bool, zones: int, shared: str, hold: int = 3) -> dict:
    """``shared`` is "none", "overlap" or "copies"."""
    meet = second_in and (zones == 1 or shared == "overlap")
    risk = at_risk(USED_TWICE, meet)
    parts = split(PEOPLE if second_in else FIRST_FIRM, risk)
    half = risk // 2 // SQUARE
    copies = {"none": 0, "overlap": 1, "copies": 2}[shared]
    twice = SHARED_TB if shared == "copies" else 0
    first, second = FIRST_FIRM // SQUARE, SECOND_FIRM // SQUARE
    looks = [
        look("first-firm", f"{risk // 2} at risk" if risk else "all fine", tone="warn" if risk else "good", cells=[("good", first - half), ("warn", half)]),
        look("second-firm", "no way in" if not second_in else f"{risk // 2} at risk" if risk else "all fine", tone="off" if not second_in else "warn" if risk else "good",
             cells=[("good", second - half), ("warn", half)] if second_in else [("off", second)]),
        look("first-door", "both firms" if zones == 1 and second_in else "1001: bookkeeper", tone="warn" if zones == 1 and second_in else "on"),
        look("second-door", "1001: truck driver" if zones == 2 else "no door yet", tone="second" if zones == 2 else "off"),
        look("first-folders", "owner 1001", tone="warn" if zones == 1 and second_in else "on"),
        look("second-folders", "owner 1001" if second_in else "empty", tone="off" if not second_in else "warn" if zones == 1 else "second"),
        look("zone-wall", tone="off" if zones == 1 else "warn" if shared == "overlap" else "good"),
        look("on-the-disk", "1001", tone="on"),
        look("shared-folder", f"{copies * SHARED_TB} TB" if copies else "not yet", tone="warn" if shared == "overlap" else "good" if copies else "off",
             cells=[("warn" if shared == "overlap" else "good", copies)]),
    ]
    lines = [line("first-firm", "first-door"), line("first-door", "first-folders", tone="warn" if zones == 1 and second_in else "on")]
    lit = ["first-firm", "second-firm", "first-door", "first-folders", "on-the-disk"]
    if second_in and zones == 1:
        lines += [line("second-firm", "first-door", tone="second"), line("first-door", "second-folders", tone="warn")]
        lit += ["second-folders", "zone-wall"]
    elif second_in:
        lines += [line("second-firm", "second-door", tone="second"), line("second-door", "second-folders", tone="second")]
        lit += ["second-door", "second-folders", "zone-wall"]
    if copies:
        tones = ("warn", "warn") if shared == "overlap" else ("on", "second")
        lines += [line("first-folders", "shared-folder", tone=tones[0]), line("second-folders", "shared-folder", tone=tones[1])]
        lit.append("shared-folder")
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(parts),
                readouts=[readout("people who can open strangers' files", f"{'up to ' if shared == 'overlap' else ''}{risk}"), readout("kept twice", f"{twice} TB"),
                          readout("zones for files", f"{zones} of {MOST_ZONES}")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "One tree of folders", dict(
            novice="A PowerScale is a group of storage machines that behave like one. All files lie in one tree of folders, however many machines there are. That is what people buy it for.",
            standard="A PowerScale cluster shows one tree of folders, whatever the number of machines. That single tree is its great advantage, and in this story it is also where the trouble starts.",
            expert="One OneFS namespace across all nodes."),
             when="years ago", lit=["first-folders", "second-folders", "system-zone"],
             looks=[look("first-folders", "one tree"), look("second-folders", "one tree"), look("system-zone", "toolbox", tone="off")]),
        step(L, SETUP, "Two lists of employees", dict(
            novice="The first firm has 600 people and the second 400. Each square on the left stands for ten of them. Each firm has its own list, where every person has a number. The lists were written "
                   "years apart by people who had never heard of each other.",
            standard="600 people in the first firm and 400 in the second, one square for ten. Each firm has a list that gives every person a number, and the two lists were never compared.",
            expert="Two independent UNIX directories, 600 and 400 users. No coordination of UID ranges."),
             when="the day the second firm is bought", lit=["first-firm", "second-firm"],
             looks=[look("first-firm", "600 people", cells=[("on", FIRST_FIRM // SQUARE)]), look("second-firm", "400 people", tone="second", cells=[("second", SECOND_FIRM // SQUARE)])]),
        _step("Only the first firm is in", "Monday", dict(
            novice="The first firm works as always. Its people come in by the first door, and the list there says who they are. The 400 people of the second firm can't get in yet.",
            standard="The first firm uses the cluster as before. Its door asks its own list. The 400 people of the second firm have no way in.",
            expert="One zone, one directory. 600 served, 400 without access."),
              second_in=False, zones=1, shared="none"),
        _step("The second firm comes in by the same door", "Tuesday", dict(
            novice="To save time the second firm is let in by the same door. Everybody can work now. But a truck driver of the second firm opens a folder and sees the first firm's accounts. "
                   "50 numbers are on both lists, so there are 100 people, in orange, who can open the files of a stranger. No alarm goes off, because nothing was broken into.",
            standard="The second firm is let in through the same zone. All 1,000 can work, and 100 of them, in orange, can open a stranger's files: the holders of the 50 numbers that are on both "
                     "lists. Nothing was broken into, so nothing is reported.",
            expert="Second UNIX population in the same zone. 50 duplicate UIDs, 100 people cross-exposed, no audit failure."),
              second_in=True, zones=1, shared="none", hold=4),
        _step("Each firm gets a zone of its own", "Wednesday", dict(
            novice="Now each firm gets a zone: its own door, its own list and its own part of the tree, with a wall between them. The disk still has only 1001 written on a file, on both sides. But "
                   "whoever comes in by the second door is looked up only in the second list and sees only the second part. The number means one person again. Not one number had to be changed.",
            standard="Each firm gets a zone with its own door, list and part of the tree. The disk writes 1001 on both sides as before, but each door asks only its own list and leads only to its own "
                     "folders. The 50 numbers are still used twice, and it no longer matters.",
            expert="Two zones, disjoint base paths, one directory each. The UIDs still collide and are never evaluated against the same tree."),
              second_in=True, zones=2, shared="none", hold=5),
        _step("One folder is laid across the wall", "in spring", dict(
            novice="Both firms want one folder together, 10 terabytes of drawings. Somebody lays it across the wall, so that it belongs to both zones. In this folder the two lists meet again. Up to 100 "
                   "people can once more open what belongs to a stranger, though only in this folder.",
            standard="A shared folder of 10 TB is put in both zones. OneFS allows such an overlap, and in this folder both lists are asked about the same numbers again. Up to 100 people are back at risk, "
                     "those with files in the folder.",
            expert="Overlapping base paths with different directories: up to 100 users exposed within the overlap."),
              second_in=True, zones=2, shared="overlap"),
        _step("Each side gets its own copy", "a week later", dict(
            novice="The folder is taken off the wall, and each side gets a copy. Nobody can open a stranger's files. This is the price of the wall: what both want has to be kept twice, 10 terabytes "
                   "more, and a change in one copy doesn't reach the other by itself.",
            standard="Each zone gets a copy. Nobody is at risk, and 10 TB are kept twice. The two copies also drift apart unless somebody brings them together.",
            expert="Per-zone copies: no exposure, 10 TB duplicated, and synchronization is now a task."),
              second_in=True, zones=2, shared="copies", hold=4),
    ])


def _answer(layout: str, used_twice: int, writes: str):
    meet = layout in ("one", "overlap")
    risk = at_risk(used_twice, meet, writes=writes)
    more = f" {SHARED_TB} TB are kept twice." if layout == "copies" else ""
    if risk:
        where = "in the shared folder" if layout == "overlap" else "anywhere in the tree"
        return book(split(PEOPLE, risk)), f"Up to {risk} people can open a stranger's files {where}.", "warn"
    if meet and used_twice:
        why = "the disk has a Windows identity written down, and no two people share one"
    elif not used_twice:
        why = "no number is on both lists"
    else:
        why = f"the {used_twice} numbers on both lists never meet over the same folder"
    return book(split(PEOPLE, 0)), f"Nobody can open a stranger's files, because {why}.{more}", "good"


WHAT_IF = what_if(
    "Build the wall yourself",
    L(novice="Choose how the two firms share the cluster, how many numbers are on both lists, and what the disk writes down for the owner of a file. There are three ways to bring the orange row to zero. "
             "Try to find them.",
      standard="Choose the layout, the numbers used twice and what is written on the disk. The risk is gone if the lists don't meet, if no number is on both, or if Windows identities are written.",
      expert="Exposure by layout, duplicate UID count and on-disk identity."),
    [("layout", "How they share the cluster", [("one zone for both", "one"), ("a zone for each", "apart"), ("a zone for each, one shared folder", "overlap"), ("a zone for each, a copy for each", "copies")], 0),
     ("twice", "Numbers on both lists", [(str(n), n) for n in (0, 10, 50, 100, 200, 400)], 2),
     ("writes", "The disk writes down", [("the number", "number"), ("a Windows identity", "windows")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The first firm, its list and its folders",
    second="The second firm, its list and its folders",
    good="Reaches its own files and no others",
    warn="Files open to the wrong people",
    off="No way in, or not there yet",
    ledger={"Reach their own files and no others": "good", "Can't get in": "off", "Can open somebody else's": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
