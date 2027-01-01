"""Eighty disks in twenty drawers: which group misses how many when a drawer is out.

A disk is a place: (node, group, position). A drawer is a list of places. The
rule for a group is Dell's usual one: any two disks, or everything in one node.
"""

from __future__ import annotations

from typing import Iterable

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DISKS, DRAWERS, GROUP_DISKS, GROUPS, NODES, PER_DRAWER, SPARE_DISKS, SPARE_NODES
from .leveling import L

ACT_PHASE = "drawer"
ACT_TITLE = "Change one dead disk, and take three healthy ones away to reach it"
INTRO = L(
    novice="A box full of disks keeps the files of a whole company. One disk dies and has to be changed. It lies in a drawer with three healthy ones, so pulling the drawer takes four disks away at once. "
           "The store can bear the loss of two. Watch why nothing happens.",
    standard="The A3100 packs 80 disks into drawers of four. To change one, you pull out all four. Each of the four belongs to a different group, so no group misses more than one, and the files stay readable.",
    expert="A3100: 80 drives, 5 sleds per node, 4 drives per sled, one per disk pool. A pulled sled costs each pool one drive.")

NAMES = "ABCD"
Place = tuple[int, int, int]


def drawer(node: int, n: int, careless: bool = False) -> list[Place]:
    """The four places in drawer ``n`` of a node: one of each group, or, in the careless box, four of one."""
    if careless and n < GROUPS:
        return [(node, n, p) for p in range(PER_DRAWER)]
    return [(node, g, n) for g in range(GROUPS)]


def misses(away: Iterable[Place], group: int) -> int:
    return sum(1 for _, g, _ in away if g == group)


def readable(away: Iterable[Place], group: int) -> bool:
    """Dell's usual rule: two disks may be missing, or any number of them in one node."""
    gone = [p for p in away if p[1] == group]
    return len(gone) <= SPARE_DISKS or len({node for node, _, _ in gone}) <= SPARE_NODES


def worst(away: Iterable[Place]) -> int:
    gone = list(away)
    return max(misses(gone, g) for g in range(GROUPS))


def book(out: set[Place], dead: set[Place]):
    healthy = len(out - dead)
    return ledger("Where the 80 disks are", "disks", [("In place", DISKS - healthy - len(dead)), ("Healthy, in an open drawer", healthy), ("Dead", len(dead))], "Disks in the box", "arithmetic")


#: The story: a disk of group B dies in the third drawer of node 2, and later one of group A in node 4.
NODE = 1
FIRST: Place = (NODE, 1, 2)
SECOND: Place = (3, 0, 0)
#: The same story in the careless box, where the drawer holds four of group A.
FIRST_CARELESS: Place = (NODE, 0, 2)


def _cells(node: int, out: set[Place], dead: set[Place], shown: str = "second"):
    return [("warn" if p in dead and p not in out else "off" if p in out else shown, 1) for p in ((node, g, c) for g in range(GROUPS) for c in range(DRAWERS))]


def _looks(out: set[Place], dead: set[Place], pulled: list[Place], held: str):
    away = out | dead
    looks = []
    for n in range(NODES):
        gone = sum(1 for p in away if p[0] == n)
        open_here = any(p[0] == n for p in out)
        looks.append(look(f"node-{n + 1}", f"{DRAWERS * GROUPS - gone} of 20", tone="on" if open_here else "warn" if gone else "second", cells=_cells(n, out, dead)))
    for g in range(GROUPS):
        m = misses(away, g)
        ok = readable(away, g)
        looks.append(look(f"group-{g + 1}", f"misses {m}" if m else "complete", tone="warn" if not ok else "on" if m else "good", fill=m / GROUP_DISKS if m else None))
    if pulled:
        looks.append(look("open-drawer", held, tone="on", cells=[("warn" if p in dead else "on", 1) for p in pulled]))
    else:
        looks.append(look("open-drawer", "all are shut", tone="off", cells=[("off", PER_DRAWER)]))
    w = worst(away)
    bad = [g for g in range(GROUPS) if not readable(away, g)]
    looks.append(look("meter", f"{w}, and {SPARE_DISKS} are allowed" if w else "none", tone="warn" if bad else "on" if w else "good", fill=min(1.0, w / GROUPS) if w else None))
    looks.append(look("files", f"group {NAMES[bad[0]]} can't be read" if bad else "all can be read", tone="warn" if bad else "good"))
    return looks


def _step(label: str, when: str, out: Iterable[Place], dead: Iterable[Place], prose: dict[str, str], *, lit: list[str], held: str = "one of each", hold: int = 3) -> dict:
    pulled = list(out)
    o, d = set(pulled), set(dead)
    w = worst(o | d)
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=_looks(o, d, pulled, held), hold=hold, book=book(o, d),
                readouts=[readout("the worst group misses", f"{w} of {GROUP_DISKS}"), readout("disks away in all", str(len(o | d)))])


_GROUP_IDS = [f"group-{g + 1}" for g in range(GROUPS)]
_NODE_IDS = [f"node-{n + 1}" for n in range(NODES)]
_CPU_IDS = [f"computer-{n + 1}" for n in range(NODES)]
_PULLED = drawer(NODE, FIRST[2])
_PULLED_CARELESS = drawer(NODE, 0, careless=True)


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Eighty disks, twenty drawers", dict(
            novice="You are looking down into a box about 18 cm high. It holds four small computers, called nodes, and each has twenty large disks. There is no room to reach every disk from the "
                   "front, so they lie in drawers, four in a row, one behind the other. Here a drawer is one narrow column.",
            standard="Four nodes share a box four units high, each with 20 disks. The disks lie in five drawers to a node, four deep. On the map each column is a drawer, seen from above. The "
                     "nodes work in pairs and keep a copy of each other's newest writes.",
            expert="4U, 4 nodes, 5 sleds per node, 4 drives per sled. Node pairs mirror their journals."),
             when="before anything happens", lit=[*_NODE_IDS, *_CPU_IDS],
             looks=[look(n, "20 disks", tone="second", cells=[("on" if i % DRAWERS == 0 else "second", 1) for i in range(20)]) for n in _NODE_IDS],
             lines=[line("computer-1", "computer-2", tone="second"), line("computer-3", "computer-4", tone="second")]),
        step(L, SETUP, "Four groups, and a file stays in one", dict(
            novice="The store sorts its disks into four groups, A to D. On the map a group is a row that runs through all four nodes, twenty disks long. A file is cut into pieces, and all of its pieces stay inside "
                   "one group. A group can do without two of its disks, or without everything it has in one node. Then it can still work out the missing pieces.",
            standard="The disks form four groups of 20, one row each. Every file lives in one group only. By default a group stays readable with any two disks missing, or with everything missing that it "
                     "has in one node.",
            expert="4 disk pools × 20 drives. Default +2d:1n per pool."),
             when="before anything happens", lit=[*_GROUP_IDS, *_NODE_IDS],
             looks=[*(look(n, "5 of each", tone="second", cells=[("on", DRAWERS), ("second", 15)]) for n in _NODE_IDS), look("group-1", "this row", tone="on"),
                    *(look(g, "20 disks", tone="second") for g in _GROUP_IDS[1:])]),
        _step("All is well", "Thursday, 09:00", [], [], dict(
            novice="Every disk is in place, every drawer is shut, and every file can be read. Blue stands for a disk that is working.",
            standard="80 disks in place, no group misses any, all drawers shut.",
            expert="80 of 80 up, pools intact."), lit=[*_NODE_IDS, "files"]),
        _step("One disk dies", "Thursday, 23:00", [], [FIRST], dict(
            novice="In node 2 a disk stops working. It is the orange one, in row B. Nobody is called out of bed. The store works out what was on it and writes that again on the free space of other disks. By the "
                   "morning the data is safe, and only the dead disk has to be changed.",
            standard="A disk of group B fails in node 2. The store starts by itself to write its content again on free space elsewhere. When that is done, the dead disk may be replaced.",
            expert="Drive in pool B, node 2, fails. SmartFail and rebuild to free space, then replace."),
              lit=["node-2", "group-2", "meter"]),
        _step("The drawer is pulled out", "Friday, 09:00", _PULLED, [FIRST], dict(
            novice="A technician pulls out the drawer with the dead disk. Three healthy disks come out with it and go off. Four are away now, and a group can only do without two. Look at the "
                   "rows, though. Each row has lost one square. The drawer held one disk of each group, so four disks away means one from each of four groups. Nobody working with the files notices anything.",
            standard="The drawer comes out with the dead disk and three healthy ones. Four disks are away, and each belongs to a different group, so every group misses one. All files can be read, and each "
                     "group could still do without one more.",
            expert="Sled out: 4 drives gone, 1 per pool. Every pool at −1, one drive of margin left."),
              lit=["open-drawer", "node-2", *_GROUP_IDS], hold=5),
        _step("And now another disk dies", "Friday, 09:01", _PULLED, [FIRST, SECOND], dict(
            novice="The worst moment for more bad luck: while the drawer is still open, a disk dies in node 4. It belongs to row A. Now row A misses two, one in the open drawer and one in node 4. "
                   "Two is just what the rule allows. The files can still be read. This is the reserve that was kept by having one of each in the drawer.",
            standard="While the drawer is open, a disk of group A fails in node 4. Group A now misses two, which is the limit, and everything can still be read. That reserve is what the layout is for.",
            expert="Concurrent failure, pool A, node 4: A at −2, still within +2d."),
              lit=["node-4", "group-1", "meter", "files"], hold=4),
        _step("The same bad luck in a careless box", "in a box that nobody sells", _PULLED_CARELESS, [FIRST_CARELESS, SECOND], dict(
            novice="Here is a box as somebody might build it without thinking, with four disks of row A in one drawer. The same thing happens: the drawer is pulled, and a disk of row A dies in node 4. The same number of disks "
                   "is away as a moment ago. But now all five are from one row. The files in row A can't be read until the drawer is back in.",
            standard="In this box the drawer holds four of group A. Pulling it alone would still be allowed, since all four are in one node. With the second failure group A misses five in two nodes, and its files "
                     "can't be read. The ledger is the same as in the step before.",
            expert="Counterfactual: 4 of pool A per sled. A at −5 across two nodes, beyond +2d:1n, pool unavailable. Same drive count."),
              lit=["open-drawer", "group-1", "meter", "files"], held="four of A", hold=4),
        _step("One drawer at a time", "Friday, 09:03, the real box again", [], [SECOND], dict(
            novice="Back to the real box. The new disk is in, and the drawer is shut again after two minutes. The second dead disk is still waiting in node 4. The technician has to leave it "
                   "until the store has finished with the first job. Two open drawers would take two disks from every row at once, and then there is no reserve left in any of them. That patience is "
                   "the price.",
            standard="The new disk is in and the drawer shut. The disk in node 4 has to wait its turn. Two drawers open in different nodes would take two from every group, and one more failure anywhere would "
                     "stop a group.",
            expert="Sled back, pools whole except A at −1. Never two sleds in different nodes: all four pools go to −2."),
              lit=["node-4", "open-drawer", "group-1"], hold=4),
    ])


#: Which drawers are open, as (node, drawer) pairs. In the careless box the first drawer of a node holds group A.
#: The first one is open because one of its disks is dead, as in the story.
_OPEN = [("none", []), ("one", [(0, 0)]), ("two in one node", [(0, 0), (0, 1)]), ("two in different nodes", [(0, 0), (1, 0)]), ("three in different nodes", [(0, 0), (1, 0), (2, 0)]),
         ("all five of a node", [(0, d) for d in range(DRAWERS)])]


def _answer(careless: bool, opened: list[tuple[int, int]], extra: int):
    out = {p for node, n in opened for p in drawer(node, n, careless)}
    dead = {(3, 0, p) for p in range(extra)} | ({drawer(*opened[0], careless)[0]} if opened else set())
    away = out | dead
    bad = [g for g in range(GROUPS) if not readable(away, g)]
    most = worst(away)
    if not away:
        return book(out, dead), "Every disk is in its place, and no group misses any.", "good"
    lead = f"{len(away)} disk{' is' if len(away) == 1 else 's are'} away, and the worst group misses {most}."
    if not bad:
        gone = [p for p in away if misses(away, p[1]) == most]
        reserve = most < SPARE_DISKS
        tail = "All files can be read, with one disk to spare." if reserve else "All files can be read, and there is nothing to spare: one more disk in another node would be too many."
        if len({p[0] for p in gone}) == 1 and most > SPARE_DISKS:
            tail = "All files can be read, but only because everything missing is in one node. One more disk in another node would be too many."
        return book(out, dead), f"{lead} {tail}", "good" if reserve else "on"
    names = " and ".join([", ".join(NAMES[g] for g in bad[:-1]), NAMES[bad[-1]]]) if len(bad) > 1 else NAMES[bad[0]]
    return book(out, dead), f"{lead} The files in group{'s' if len(bad) > 1 else ''} {names} can't be read until a drawer is back in.", "warn"


WHAT_IF = what_if(
    "Open drawers, and add some bad luck",
    L(novice="Choose what is in a drawer, which drawers are open, and how many disks of row A have died in node 4 in the meantime. The first drawer is open because one of its own disks is dead. Look for the point where one more thing makes files unreadable.",
      standard="Choose the layout, the open drawers, and how many disks of group A have failed in node 4. The first open drawer holds a dead disk of its own, which is why it is open. One drawer leaves a reserve of one in the real box and none in the careless one.",
      expert="Sled layout, open sleds and concurrent pool A failures under +2d:1n."),
    [("layout", "A drawer holds", [("one of each group", False), ("four of one group", True)], 0),
     ("open", "Open drawers", _OPEN, 1),
     ("extra", "Dead disks of group A in node 4", [("none", 0), ("one", 1), ("two", 2)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="In the open drawer, or a group that misses some",
    second="In place and working",
    good="Complete, or can be read",
    warn="Dead, or more missing than the rule allows",
    off="Out of its place, or a drawer that is shut",
    ledger={"In place": "second", "Healthy, in an open drawer": "on", "Dead": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
