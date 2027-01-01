"""One file makes twenty servers alike, and the same file empties four of them.

The ledger sorts the twenty servers: set like the model, different from it, or
set like the model with nothing left on the disks.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DRIFTED, HOURS_BY_HAND, SERVERS
from .leveling import L

ACT_PHASE = "apply"
ACT_TITLE = "Send the same file to new servers, and later to working ones"
INTRO = L(
    novice="A server has hundreds of settings. A configuration profile is a file with all of them in it, written by one server and read by others, so that they come out the same. It makes twenty new servers alike in an afternoon. "
           "Half a year later the same file is sent to four that have gone their own way. Watch the two rows of squares on the right.",
    standard="A Server Configuration Profile holds a server's settings: BIOS, network cards, the management chip, and how the disks are put together. On a new server all of it is welcome. On a server at work, the part about the disks erases "
             "them.",
    expert="SCP clone import against bare-metal and in-service targets. RAIDresetConfig=True doesn't look at the data.")

PARTS = ("part-bios", "part-network", "part-idrac")


def apply(count: int, at_work: bool, disks: bool) -> tuple[int, int, int]:
    """What ``count`` differing servers become: like the model, still different, emptied.

    The disks part resets the controller. On a new server there is nothing to lose."""
    emptied = count if at_work and disks else 0
    return count - emptied, 0, emptied


def fleet(same: int, different: int, emptied: int):
    return ledger("The twenty servers", "servers", [("Set like the model", same), ("Different from it", different), ("Set like the model, and empty", emptied)], "All servers", "illustrative")


def hours(by_hand: bool) -> int:
    return HOURS_BY_HAND * (SERVERS if by_hand else 1)


def _step(label: str, when: str, state: tuple[int, int, int], data: tuple[int, int, int], used: str, prose: dict[str, str], *, writes: bool = False, restored: bool = False, hold: int = 3) -> dict:
    """``data``: servers with their data, with none yet, and with their data gone. ``used``: "all", "none" or "without disks"."""
    same, different, emptied = state
    kept, none_yet, lost = data
    sending = used == "all"
    looks = [
        look("settings", f"{same + emptied} of {SERVERS} alike", tone="good" if not different else "second", cells=[("good", same + emptied), ("second", different)]),
        look("data", f"{lost} emptied" if lost else "restored" if restored else "none yet" if none_yet else "all there", tone="warn" if lost else "good" if kept else "off", cells=[("good", kept), ("warn", lost), ("off", none_yet)]),
        *[look(p, tone="on" if used != "none" or writes else "off") for p in PARTS],
        look("part-disks", "cut out" if used == "without disks" else "erase, set up" if sending or writes else "", tone="off" if used == "without disks" or (used == "none" and not writes) else "warn" if lost else "on"),
        look("backup", "used" if restored else "ready" if kept or lost else "nothing yet", tone="good" if restored else "second" if kept or lost else "off"),
        look("preview", "not used" if sending else "", tone="off"),
        look("restart", str(SERVERS - 1) if sending and none_yet else str(DRIFTED) if sending else "0", tone="second" if sending else "off"),
    ]
    lines = []
    if writes:
        lines += [line(a, b, tone="second", weight=0.3) for a, b in (("model-bios", "part-bios"), ("model-network", "part-network"), ("model-idrac", "part-idrac"), ("model-disks", "part-disks"))]
    if sending:
        lines += [line(p, "settings", tone="on", weight=0.3) for p in PARTS] + [line("part-disks", "data", tone="warn" if lost else "on", weight=0.3)]
    if restored:
        lines.append(line("backup", "data", tone="good", weight=0.4))
    lit = ["settings", "data", "file", *(["model", "model-bios", "model-network", "model-idrac", "model-disks"] if writes else []), *(PARTS if used != "none" or writes else ()), *(["part-disks"] if sending or writes else []),
           *(["restart"] if sending else []), *(["backup"] if restored else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=fleet(same, different, emptied),
                readouts=[readout("part of the file in use", {"all": "all of it", "none": "none", "without disks": "all but the disks"}[used]), readout("servers with their data", str(kept))])


def simulate() -> list[IdeaState]:
    new, at_work = SERVERS - 1, SERVERS - DRIFTED
    fresh, again = apply(new, False, True), apply(DRIFTED, True, True)
    return number([
        step(L, SETUP, "Hundreds of small switches", dict(
            novice="On the left is one server. It has hundreds of settings, in four groups: how it starts, how its network cards work, how it can be managed from afar, and how its disks are put together into one large one. Setting all of them by hand "
                   "takes about an hour, and nobody does it the same way twice.",
            standard="A server with its four groups of settings: the BIOS, the network cards, the iDRAC, which is a small computer for remote management, and the RAID, which says how the disks are put together. By hand this is about an hour of "
                     "work.",
            expert="Attributes by component: BIOS, NIC, iDRAC, RAID. Assume an hour per box by hand."),
             when="the first server", lit=["model", "model-bios", "model-network", "model-idrac", "model-disks"]),
        step(L, SETUP, "A file, and two rows of squares", dict(
            novice="In the middle is the file that this page is about. It has the same four parts. On the right are twenty servers, drawn twice. The upper squares show their settings and the lower ones the data on their disks. They have just been "
                   "delivered, so there are no data yet.",
            standard="In the middle the configuration profile, with a part for each group. On the right the twenty servers of the fleet, drawn twice: their settings above, the data on their disks below. They are new and empty.",
            expert="SCP with four component sections. Fleet of 20, shown as config state and data state."),
             when="the other nineteen", lit=["file", *PARTS, "part-disks", "settings", "data"], looks=[look("settings", "20 servers", tone="second", cells=[("off", SERVERS)]), look("data", "none yet", tone="off", cells=[("off", SERVERS)])]),
        _step("One is set by hand and writes the file", "Monday morning", (1, new, 0), (0, SERVERS, 0), "none", dict(
            novice="Somebody sets one server with care. Then that server writes all its settings into the file by itself. In the upper row it is the one green square. The other nineteen are blue, which means different.",
            standard="One server is set by hand, and its iDRAC writes all settings into a file, as a clone. One server is like the model, and nineteen are not yet.",
            expert="Golden server exported in clone mode. 1 of 20 conforms."), writes=True),
        _step("The file goes to the nineteen", "Monday afternoon", (1 + fresh[0], fresh[1], fresh[2]), (0, SERVERS, 0), "all", dict(
            novice="The file is sent to the nineteen others. They restart and come up exactly like the first. Even their disks are put together the right way. One hour of work has set twenty servers. The lower squares are dark, because there "
                   "is nothing on the disks yet.",
            standard="The file is applied to the other nineteen, all of it. They restart and are like the model, disks included. One hour of work in place of twenty. The part about the disks erases first, and here there is nothing to erase.",
            expert="Clone import on 19 bare-metal targets: all conform, virtual disks created. RAID reset is harmless on empty drives."), hold=4),
        _step("Half a year later, four are different", "a night in June", (at_work, DRIFTED, 0), (SERVERS, 0, 0), "none", dict(
            novice="The servers have been working for six months, and their disks are full, so the lower squares are green. One night there was trouble, and somebody changed settings on four of them. Those four are blue. Somebody remembers "
                   "the file.",
            standard="All twenty are at work now and full of data. During a fault one night, four were changed by hand and no longer match the model. The file from the first day is still there.",
            expert="In service, 20 with data. Four drifted after a manual change.")),
        _step("The same file, on the four", "the next morning", (at_work + again[0], again[1], again[2]), (at_work, 0, again[2]), "all", dict(
            novice="The same file, the same command. In the upper row all twenty squares are green again. Now look at the lower row. Four squares are orange. The file also said how the disks are to be put together, and that begins with wiping them. "
                   "The file says what a server should be. It doesn't ask what is on it.",
            standard="The file is applied in full to the four, as it was on the first day. The settings are right on all twenty. The part about the disks has reset the controller first, and that erases every virtual disk: four servers are "
                     "empty. The file is the same, and only the servers were different.",
            expert="Clone import on 4 in-service targets: config 20 of 20, RAIDresetConfig=True wiped the virtual disks on all four."), hold=5),
        _step("Back from the backup, and a second file", "the day after", (SERVERS, 0, 0), (SERVERS, 0, 0), "without disks", dict(
            novice="The data come back from the backup, which takes a day and only works because there is one. For next time somebody makes a second file, with the part about the disks cut out. It would have put the four right without "
                   "touching their data. It can't set up a new server on its own, though.",
            standard="The data return from the backup. For servers at work there is now a second file without the RAID part, as Dell advises. It costs something as well: it can't prepare a new server's disks, so there are two files to "
                     "keep in step.",
            expert="Restore, then keep an SCP without the RAID component for in-service drift. Price: two templates to maintain."), restored=True, hold=4),
    ])


def _answer(count: int, at_work: bool, kind: str):
    disks = kind == "clone"
    same, different, emptied = apply(count, at_work, disks)
    one = count == 1
    who = f"{'The' if one else f'All {count}'} server{'' if one else 's'}"
    are, their = ("is", "its") if one else ("are", "their")
    if emptied:
        said, tone = f"{who} {are} set like the model, and {their} data are gone. The file reset the disk controller first.", "warn"
    elif not at_work and not disks:
        said, tone = f"{who} {are} set like the model except for {their} disks, which somebody still has to put together by hand.", "second"
    elif at_work:
        said, tone = f"{who} {are} set like the model again, and {their} data are untouched.", "good"
    else:
        said, tone = f"{who} {are} set like the model, disks included. There was nothing on them to lose.", "good"
    return fleet(SERVERS - count + same, different, emptied), said, tone


WHAT_IF = what_if(
    "Send a file yourself",
    L(novice="Choose the servers and the file. Only one combination does harm. Find it, and see that it uses the same file that works best elsewhere.",
      standard="Choose the servers, whether they are at work, and the kind of file. The clone file is the best choice for new servers and the worst for servers at work.",
      expert="Target count, target state, template. Only a clone import on in-service targets destroys data."),
    [("count", "Servers that differ", [(str(n), n) for n in (1, DRIFTED, 10, SERVERS - 1)], 1),
     ("state", "They are", [("New and empty", False), ("At work, full of data", True)], 1),
     ("kind", "The file", [("Clone, all of it", "clone"), ("Without the part about the disks", "cut")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="A part of the file that is used",
    second="Different from the model, or standing by",
    good="Set like the model, or data still there",
    warn="Data gone",
    off="Nothing yet, or not used",
    ledger={"Set like the model": "good", "Different from it": "second", "Set like the model, and empty": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
