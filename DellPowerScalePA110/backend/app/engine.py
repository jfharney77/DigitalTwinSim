"""One second of requests at a storage cluster: from memory, from drives, or left waiting.

A request that repeats can be answered from memory. One that comes for the first
time needs a drive, and only ordinary nodes have drives. The three rows always
add to the thousand requests of that second.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import MORNING_REPEATS, NODE_CPU, NODE_DRIVES, NODE_MEMORY, NODES, PA_MEMORY, REQUESTS
from .leveling import L

ACT_PHASE = "serve"
ACT_TITLE = "One second of requests, with a box that has no drives"
INTRO = L(
    novice="A storage cluster is a row of boxes that together hold a company's files. When it gets slow, the usual cure is one more box full of drives. The PA110 is a box without any drives. "
           "It keeps what somebody has asked for in its memory, in case the next person wants the same. Watch it for one second in the morning and one second at night.",
    standard="The PA110 joins a PowerScale cluster and brings processor and memory, and no drives. It answers what has been asked for before. For everything else, the drives of the other "
             "nodes are still where the queue is.",
    expert="Compute and L1 cache without capacity: helps cached reads, not uncached concurrent ones.")


def serve(nodes: int, repeats: int, *, pa: bool = False, warm: bool = False) -> tuple[int, int, int, int]:
    """Requests answered from the PA110's memory, from the nodes' own memory, from drives, and left waiting.

    ``repeats`` is how many of the second's requests are for files opened before.
    ``warm`` says that the PA110 has had time to collect them."""
    own = min(repeats, nodes * NODE_MEMORY)
    shelf = min(repeats - own, PA_MEMORY) if pa and warm else 0
    hands = nodes * NODE_CPU + (PA_MEMORY if pa else 0)
    drives = min(REQUESTS - own - shelf, nodes * NODE_DRIVES, hands - own - shelf)
    return shelf, own, drives, REQUESTS - own - shelf - drives


def book(shelf: int, own: int, drives: int, waiting: int):
    return ledger("One second of requests", "requests",
                  [("Answered from memory", shelf + own), ("Answered from drives", drives), ("Still waiting", waiting)], "All that arrive in that second", "arithmetic")


#: Drives drawn on the map: twelve to a node, in the grid's reading order.
_DRIVES_DRAWN = 48


#: How a box reads that hasn't been bought yet.
NO_PA110 = [look("pa-cpu", "not here yet", tone="off"), look("shelf", tone="off"), look("no-drives", tone="off")]
NO_NODE_5 = [look("cpu-5", "not here yet", tone="off"), look("memory-5", tone="off"), look("drives-5", tone="off")]


def _step(label: str, when: str, prose: dict[str, str], *, repeats: int, pa: bool = False, warm: bool = False, extra: bool = False, shelf_text: str = "", lit: list[str], hold: int = 3) -> dict:
    nodes = NODES + (1 if extra else 0)
    got = serve(nodes, repeats, pa=pa, warm=warm)
    shelf, own, drives, waiting = got
    memory = shelf + own
    busy = drives / (nodes * NODE_DRIVES)
    full = memory + drives == nodes * NODE_CPU and not pa
    looks = [
        look("requests", f"{waiting} wait" if waiting else "nobody waits", tone="warn" if waiting else "good", cells=[("on", memory // 10), ("second", drives // 10), ("warn", waiting // 10)]),
        look("processors", "all full" if full else "busy", tone="warn" if full else "second", cells=[("warn" if full else "second", NODES)]),
        look("node-memory", f"{own} answers" if own else "no repeats", tone="on" if own else "off"),
        look("drives", "all busy" if busy >= 1 else f"{busy:.0%} busy", tone="warn" if busy >= 1 else "second",
             cells=[("second", round(_DRIVES_DRAWN * busy)), ("off", _DRIVES_DRAWN - round(_DRIVES_DRAWN * busy))]),
        look("room", "what five nodes hold" if extra else "what four nodes hold", tone="second", fill=nodes / (NODES + 1)),
    ]
    lines = [line("processors", "requests", tone="second", weight=0.7)]
    if pa:
        looks += [look("pa-cpu", "busy", tone="on"), look("shelf", shelf_text, tone="on" if shelf else "off", fill=0.9 if warm else 0.04), look("no-drives", "none", tone="off")]
        lines += [line("pa-cpu", "requests", tone="on" if shelf else "second", weight=0.7 if shelf else 0.3), line("node-memory", "shelf", tone="second", weight=0.35)]
        if shelf:
            lines.append(line("shelf", "pa-cpu", tone="on", weight=0.7))
    if extra:
        looks += [look("cpu-5", "busy", tone="second"), look("memory-5", "no repeats", tone="off"), look("drives-5", "all busy", tone="warn", cells=[("second", 12)])]
        lines.append(line("cpu-5", "requests", tone="second", weight=0.35))
    looks += [*([] if pa else NO_PA110), *([] if extra else NO_NODE_5)]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(*got),
                readouts=[readout("requests for files opened before", str(repeats)), readout("answered in this second", str(REQUESTS - waiting))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A row of boxes with drives", dict(
            novice="Four boxes, called nodes, stand in a rack and act as one big disk for a design office. Each has a processor at the top, some memory, and a stack of drives below. "
                   "The drives hold the files. The processor takes a request, fetches the file and sends it out.",
            standard="Four nodes form one PowerScale cluster. Each has a processor that takes requests, some memory, and the drives on which the files lie.",
            expert="Four-node cluster: front end, L1/L2 cache, data drives."),
             when="Sunday", lit=["processors", "node-memory", "drives"],
             looks=[look("drives", "all files", tone="second", cells=[("second", _DRIVES_DRAWN)]), look("room", "what four nodes hold", tone="second", fill=NODES / (NODES + 1)), *NO_PA110, *NO_NODE_5]),
        step(L, SETUP, "Two kinds of request", dict(
            novice="The bar at the top is one second of work: a thousand requests, ten to a square. Some are for a file that somebody opened a moment ago. A box may still have that file in "
                   "memory and can hand it out at once. The others are for files that nobody has touched today, and for those a drive has to work.",
            standard="The bar at the top is one second: 1,000 requests, ten to a square. In the morning half of them are for files that somebody has already opened, and memory can answer those. The "
                     "other half need a drive. All numbers of requests here are made up to show the pattern.",
            expert="1,000 requests a second, ten per cell; 50% repeats in the morning. Illustrative load."),
             when="before eight", lit=["requests", "node-memory", "drives"],
             looks=[look("requests", "half have been asked for before", tone="on", cells=[("on", MORNING_REPEATS // 10), ("second", (REQUESTS - MORNING_REPEATS) // 10)]), *NO_PA110, *NO_NODE_5]),
        _step("Eight in the morning", "Monday, 08:00", dict(
            novice="Everybody arrives and opens the same drawings. The four processors are full, and 400 requests have to wait. The drives still have something to spare. So the office is short of "
                  "processors here, and not of drives.",
            standard="The processors of the four nodes are full at 600 requests a second, and 400 wait. The drives are only 83% busy. Another node with drives would bring more of what isn't short.",
            expert="CPU-bound: 600 served, 400 queued, drives at 83%."),
              repeats=MORNING_REPEATS, lit=["requests", "processors", "drives"]),
        _step("The PA110 joins, with nothing in its memory", "Tuesday, 08:00", dict(
            novice="The office adds a PA110. It has a processor and a lot of memory, and where the others have drives it has nothing. Its memory is still empty, so for now it is one more pair of "
                   "hands. It takes requests and sends for the files to its neighbours. Now their drives are busy to the last one, and 300 requests wait.",
            standard="The PA110 is in the cluster and its memory is empty. Its processor takes requests, and every file has to come from the drives of the other four. They reach their 600 a "
                     "second, and 300 requests wait. The room for files is the same as yesterday.",
            expert="Cold cache: CPU relieved, now drive-bound at 600. 300 queued."),
              repeats=MORNING_REPEATS, pa=True, shelf_text="empty", lit=["pa-cpu", "shelf", "no-drives", "drives", "room"], hold=4),
        _step("An hour later the shelf is full", "Tuesday, 09:00", dict(
            novice="What everybody opens now lies in the PA110's memory. The next person who wants it gets it at once, and no drive moves. Half of the thousand requests are answered from memory. "
                   "The other half go to the drives, which can manage that. Nobody waits. And the company has not bought a single drive.",
            standard="The files that everybody opens now lie in memory: 400 answers a second come from the PA110 and 100 from the nodes' own memory. That leaves 500 for the drives, fewer than the "
                     "600 they can do. Nobody waits, and the cluster has as much room as before.",
            expert="Warm L1: 500 from cache, 500 from drives, queue empty, capacity unchanged."),
              repeats=MORNING_REPEATS, pa=True, warm=True, shelf_text="400 answers", lit=["requests", "pa-cpu", "shelf", "no-drives"], hold=5),
        _step("At night every file is new", "Tuesday, 23:00", dict(
            novice="At night a program checks new films, a thousand every second in small pieces, and each piece only once. Nothing that lies in memory is ever asked for again. The PA110 is still "
                   "there and can't help. All the work lands on the same drives as before, and 400 requests wait.",
            standard="A nightly job reads new films, every piece once. No request repeats, so memory answers nothing. The drives give their 600 a second and 400 wait, with the PA110 in the rack.",
            expert="0% repeats: cache useless, drive-bound at 600, 400 queued."),
              repeats=0, pa=True, warm=True, shelf_text="no use", lit=["requests", "shelf", "drives"], hold=4),
        _step("A full node for the night", "Wednesday, 23:00", dict(
            novice="For the night the office buys an ordinary node with drives after all. Now five stacks of drives work, and 750 requests are answered. 250 still wait. The bar at the bottom "
                   "has grown too: the office has also paid for room that it didn't need.",
            standard="A fifth node with drives brings 150 more requests a second, 750 in all, and 250 still wait. It also brings room for files that nobody asked for. That is the price of "
                     "speed when nothing repeats.",
            expert="Fifth storage node: 750 served, 250 queued, plus unneeded capacity."),
              repeats=0, pa=True, warm=True, extra=True, shelf_text="no use", lit=["cpu-5", "drives-5", "room", "requests"], hold=4),
    ])


def _answer(nodes: int, repeats: int, bought: tuple[bool, int]):
    pa, more = bought
    got = serve(nodes + more, repeats, pa=pa, warm=True)
    waiting = got[3]
    other = serve(nodes + 1, repeats)[3] if pa else serve(nodes, repeats, pa=True, warm=True)[3]
    full = serve(nodes + 1, repeats)[3]
    room = "The cluster has no more room than before." if not more else "It also brings room for files."
    name = "a full node" if pa else "a PA110"
    if not waiting:
        said, tone = f"Nobody waits: memory answers {got[0] + got[1]} requests and drives answer {got[2]}. {room}", "good"
    elif not pa and not more:
        said, tone = f"{waiting} requests wait. With a PA110 it would be {other or 'none'}, and with one more full node {full or 'none'}.", "off"
    elif other < waiting:
        said, tone = f"{waiting} requests wait. With {name} instead, {f'only {other} would' if other else 'nobody would have to'}. {room}", "warn"
    else:
        said, tone = f"{waiting} requests wait. With {name} instead, {'just as many' if other == waiting else other} would. {room}", "on"
    return book(*got), said, tone


WHAT_IF = what_if(
    "Buy for your own mix",
    L(novice="Choose how many boxes with drives there are, how many of the requests are for something already opened, and what you add. The memory has had time to fill. Look for the share of "
             "repeats at which the box without drives becomes the better one.",
      standard="Nodes, share of repeated requests, and what you add. The PA110's memory counts as filled. With four nodes, the full node wins at a tenth of repeats and the PA110 at a quarter.",
      expert="Cache-hit share against drive count; crossover between 10% and 25% repeats at four nodes."),
    [("repeats", "Requests for files opened before", [(f"{p}%", p * REQUESTS // 100) for p in (0, 10, 25, 50, 75, 90)], 3),
     ("bought", "What you add", [("Nothing", (False, 0)), ("A PA110", (True, 0)), ("A full node", (False, 1))], 1),
     ("nodes", "Nodes with drives today", [(str(n), n) for n in (4, 5, 6)], 0)],
    lambda repeats, bought, nodes: _answer(nodes, repeats, bought))


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Answers from memory, and the PA110",
    second="Answers from drives, and the nodes with them",
    good="Nobody has to wait",
    warn="Waiting, or as busy as it can be",
    off="Not there, or not in use",
    ledger={"Answered from memory": "on", "Answered from drives": "second", "Still waiting": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
