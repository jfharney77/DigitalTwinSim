"""600 callers, four nodes, and the addresses that decide who goes where when a node fails.

The ledger is the callers on each node. An address never disappears: when its
node fails it moves, with everyone who uses it, to the node with the fewest.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ADDRESSES_EACH, CALLERS, CALLERS_EACH, NODES, WINDOWS_ONE_IN
from .leveling import L

ACT_PHASE = "answer"
ACT_TITLE = "A node fails, first with one address each and then with three"
INTRO = L(
    novice="A PowerScale is a large store for files, made of several boxes called nodes. Each node can hand out every file, so it doesn't matter which one a computer asks. SmartConnect sees to it that they "
           "don't all ask the same one. It is a kind of doorman who tells each caller a different door. This page shows why he needs more doors than there are rooms.",
    standard="Four nodes serve the same files under one name, and SmartConnect gives each caller the address of a different node. When a node fails, its address moves to another. With one address to a node "
             "the whole crowd lands on one neighbour. With three to a node it splits three ways.",
    expert="SmartConnect dynamic pools: why N × (N − 1) addresses, on Dell's four-node, 600-client example.")


def homes(each: int) -> dict[int, list[int]]:
    """Addresses 1, 2, 3 ... dealt out to the nodes in turn, ``each`` to a node."""
    return {n: [n + NODES * i for i in range(each)] for n in range(1, NODES + 1)}


def after_failure(at: dict[int, list[int]], dead: int, movable: bool = True) -> dict[int, list[int]]:
    """Move the dead node's addresses one by one to whichever living node has the fewest."""
    now = {n: list(a) for n, a in at.items()}
    if movable:
        alive = [n for n in now if n != dead and now[n]]
        for address in now[dead]:
            now[min(alive, key=lambda n: (len(now[n]), n))].append(address)
        now[dead] = []
    return now


def callers(at: dict[int, list[int]], each: int) -> list[int]:
    """Callers on each node, when every address has the same number of them."""
    per_address = CALLERS // (NODES * each)
    return [per_address * len(at[n]) for n in range(1, NODES + 1)]


def writers_cut_off(moved: int) -> int:
    """Of the callers who moved, those who were writing from Windows."""
    return moved // WINDOWS_ONE_IN


def book(load: list[int], waiting: int | None = None):
    rows = [(f"On node {n + 1}", v) for n, v in enumerate(load)]
    if waiting is not None:
        rows.append(("Waiting, no node answers", waiting))
    return ledger("Where the callers are", "callers", rows, "Everyone who asked for the name", "arithmetic")


def _names(addresses: list[int]) -> str:
    return "none" if not addresses else str(addresses[0]) if len(addresses) == 1 else ", ".join(map(str, addresses[:-1])) + f" and {addresses[-1]}"


def _step(label: str, when: str, each: int, dead: int | None, moved: int, prose: dict[str, str], lit: list[str], hold: int = 3) -> dict:
    home = homes(each)
    now = after_failure(home, dead) if dead else home
    load = callers(now, each)
    cut = writers_cut_off(moved)
    top = max(load)
    looks = [look("callers", f"{CALLERS} callers", tone="second", cells=[("second", 45), ("on" if moved else "second", 15)]),
             look("name", "one name, a different answer each time", tone="second"), look("pool", f"{NODES * each}", tone="second"),
             look("cut-off", str(cut), tone="warn" if cut else "off")]
    lines = [line("name", "callers", tone="second", weight=0.15)]
    for n in range(1, NODES + 1):
        v = load[n - 1]
        own = len([a for a in now[n] if a in home[n]])
        dark = n == dead
        tone = "off" if dark else "warn" if v >= 2 * CALLERS_EACH else "on" if v > CALLERS_EACH else "good"
        looks += [look(f"doors-{n}", _names(now[n]), tone="off" if dark else "second", cells=[("second", own), ("on", len(now[n]) - own)]),
                  look(f"load-{n}", "failed" if dark else str(v), tone=tone, fill=v / (2 * CALLERS_EACH))]
        if v:
            lines.append(line("callers", f"node-{n}", tone=tone, weight=v / CALLERS))
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(load),
                readouts=[readout("busiest node", f"{top} callers"), readout("Windows writers cut off", str(cut))])


def simulate() -> list[IdeaState]:
    doors, loads = [f"doors-{n}" for n in range(1, NODES + 1)], [f"load-{n}" for n in range(1, NODES + 1)]
    return number([
        step(L, SETUP, "Four boxes, the same files", dict(
            novice="At the bottom is a company's store of files. Four boxes, called nodes, stand in front of it, and each of them can fetch any file. So a computer that wants a file can ask whichever node it "
                   "likes, and it should not matter which.",
            standard="Four PowerScale nodes serve one common store. Any node can hand out any file, so any node will do.",
            expert="Four-node OneFS cluster, single namespace, any node serves any file."),
             when="day 1", lit=["node-1", "node-2", "node-3", "node-4", "store"]),
        step(L, SETUP, "One name, and a doorman", dict(
            novice="The users know only one name for the store. When a computer asks where that name lives, SmartConnect answers. It works like a doorman: it gives the first caller the number of node 1, the next "
                   "the number of node 2, and so on. Such a number is called an address.",
            standard="All computers use one name. SmartConnect answers the question for it, and gives each caller the next address in turn. The callers spread out by themselves.",
            expert="SmartConnect zone: delegated DNS, round robin over the pool."),
             when="day 1", lit=["name", "callers", "pool"], looks=[look("name", "one name, a different answer each time", tone="second"), look("callers", f"{CALLERS} callers", tone="second")],
             lines=[line("name", "callers", tone="second", weight=0.3)]),
        _step("One address for each node", "day 1", 1, None, 0, dict(
            novice="Each node has one address, a blue square with its number under it. 600 computers have asked, and 150 of them went to each node. It could hardly be fairer.",
            standard="Four nodes with one address each, and 150 callers on every node.",
            expert="4 addresses, 150 clients each."), [*doors, *loads]),
        _step("All of them to one neighbour", "day 90", 1, 4, CALLERS_EACH, dict(
            novice="Node 4 fails. Its address, number 4, moves to node 1, in yellow, so that nobody is left standing. But everybody who used number 4 comes with it. Node 1 now has 300 callers, twice as many as "
                   "before. Nodes 2 and 3 notice nothing. One is crowded and two are bored.",
            standard="Node 4 fails and its one address moves to node 1, with all 150 callers. Node 1 has 300 while nodes 2 and 3 stay at 150. The users on node 1 see a slow store and the rest see nothing.",
            expert="Address 4 lands on node 1: 300/150/150."), ["doors-1", "load-1", "load-2", "load-3", "load-4", "cut-off"], hold=4),
        _step("Three addresses for each node", "day 91", ADDRESSES_EACH, None, 0, dict(
            novice="Node 4 has been repaired. Now each node is given three addresses, though one would do for the work. The doorman has twelve numbers to give out, and 50 callers use each. On "
                   "every node there are still 150. Today it makes no difference at all.",
            standard="Node 4 is back, and each node gets three addresses, twelve in all, with 50 callers on each. The load is the same as on day 1. It looks like waste.",
            expert="12 = 4 × 3 addresses, 50 clients each. Steady state unchanged."), [*doors, "pool"]),
        _step("Three ways and not one", "day 200", ADDRESSES_EACH, 4, CALLERS_EACH, dict(
            novice="Node 4 fails again. This time it leaves three addresses behind, 4, 8 and 12, and each goes to a different node. The crowd of 150 breaks up into three groups of 50. Every node that is left has "
                   "200 callers, a third more than before, and none is crowded.",
            standard="The same failure. The three addresses go to three different nodes and take 50 callers each. Every living node now has 200, a third more, and none has 300.",
            expert="Addresses 4, 8 and 12 to nodes 1, 2 and 3: 200/200/200."), [*doors, *loads], hold=5),
        _step("Coming home breaks things too", "day 201", ADDRESSES_EACH, None, CALLERS_EACH, dict(
            novice="Node 4 is back, and its three addresses go home, because this store is set to do that by itself. For most callers that is a hiccup. For the 15 who were just writing to a file from Windows, "
                   "the line breaks. It broke for 15 yesterday, and it breaks for 15 today. Moving is never free.",
            standard="Node 4 returns and this pool is set to send its addresses home. Each move breaks a Windows session. Of the 150 callers about 15 were writing from Windows, and they are cut off, as others "
                     "were when the node failed. Windows shares that are written to belong in a pool with fixed addresses.",
            expert="Automatic rebalance: 150 clients move back, ~15 SMB writers reset again. Put SMB writers in a static pool."), ["doors-4", "load-4", "cut-off"], hold=4),
    ])


def _answer(each: int, movable: bool, failures: int):
    at = homes(each)
    for dead in range(NODES, NODES - failures, -1):
        at = after_failure(at, dead, movable)
    if not movable:
        alive = {n: a if n <= NODES - failures else [] for n, a in at.items()}
        load = callers(alive, each)
        waiting = CALLERS - sum(load)
        return book(load, waiting), f"The addresses stay with the dead node{'s' if failures > 1 else ''}. {waiting} callers get no answer until they ask for the name again, and nobody else notices.", "off"
    load = callers(at, each)
    top, low = max(load), min(v for v in load if v)
    b = book(load, 0)
    if top == low and top >= 2 * CALLERS_EACH:
        return b, f"The {load.count(top)} nodes that are left have {top} callers each, twice the ordinary load. No number of addresses helps when half of the nodes are gone.", "warn"
    if top == low:
        return b, f"Every node that is left has {top} callers. The crowd has split evenly.", "good"
    return b, f"The busiest node has {top} callers and the quietest {low}.", "warn" if top >= 2 * CALLERS_EACH else "on"


WHAT_IF = what_if(
    "Hand out the addresses",
    L(novice="Choose how many addresses each node gets, whether they may move, and how many nodes fail. Look for the smallest number of addresses at which the crowd splits evenly, and see whether more is any "
             "better.",
      standard="Choose addresses per node, whether they may move, and how many nodes fail. Three is the fewest that splits one failure evenly. Two and five do not.",
      expert="Addresses per node, static or dynamic, failures. Even split needs a multiple of N − 1."),
    [("each", "Addresses for each node", [(str(n), n) for n in (1, 2, 3, 5, 6)], 0),
     ("movable", "When a node fails its addresses", [("move", True), ("stay", False)], 0),
     ("failures", "Nodes that fail", [("1", 1), ("2, one after the other", 2)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Callers and addresses that had to move",
    second="Callers and addresses in their usual place",
    good="An equal share of the callers",
    warn="Overloaded or cut off",
    ledger={"On node 1": "second", "On node 2": "second", "On node 3": "second", "On node 4": "second", "Waiting, no node answers": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
