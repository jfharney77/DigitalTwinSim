"""One box, one size: what a second one has to store again.

Every store on the floor is split into blocks held for the first time, blocks
another box already holds, and free room. The total is what stands on the floor,
so it moves when a box is bought.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import (CACHE_DRIVES, DATA_DRIVES, DD6410_TB, HELD_TB, NEW_FOR_FIRST_BOX_TB, NEW_TB, NODE_TB, PARITY_TB, RAW_TB, SHARED_CARELESS_TB, SHARED_SORTED_TB,
                    SQUARE_TB, UNEXPLAINED_TB)
from .leveling import L

ACT_PHASE = "grow"
ACT_TITLE = "Outgrow it, and see what the second box stores"
#: Why the ledger's total is allowed to move.
MOVING_TOTAL = "the total is the capacity on the floor, and buying a second box or another model changes it"
INTRO = L(
    novice="Backups repeat themselves. Tonight's copy of a computer is almost the same as last night's. This box saves room by keeping each piece only once. It comes in "
           "one size and it is sold full. Watch what happens when a company outgrows it and puts a second one beside it.",
    standard="A Data Domain stores each block of data once. The All-Flash Ready Node does that on an ordinary 2U server and comes in one size, 220 TB. A site that "
             "outgrows it buys a second, and the second does not know what the first one holds.",
    expert="Fixed 220 TBu node, no shelves. The second node is a second dedupe domain.")

Store = tuple[int, int, int]


def store(first: int, again: int, size: int) -> Store:
    """One system: TB held for the first time anywhere, TB another box holds too, TB free."""
    return first, again, size - first - again


def ready_nodes(new: int, shared: int, held: int = HELD_TB) -> list[Store]:
    """The Ready Nodes it takes. While everything fits in one, nothing is held twice."""
    if held + new <= NODE_TB:
        return [store(held + new, 0, NODE_TB)]
    here = min(NEW_FOR_FIRST_BOX_TB, new)
    return [store(held + here, 0, NODE_TB), store(new - here, shared, NODE_TB)]


def one_that_grows(new: int, held: int = HELD_TB) -> list[Store]:
    """The same blocks on one DD6410 at its full size."""
    return [store(min(held + new, DD6410_TB), 0, DD6410_TB)]


def book(stores: list[Store]):
    first, again, free = (sum(s[i] for s in stores) for i in range(3))
    return ledger("What the space on the floor holds", "TB",
                  [("Blocks held for the first time", first), ("The same blocks held again", again), ("Free", free)], "All the space on the floor", "arithmetic")


def _look(region: str, s: Store, text: str = ""):
    first, again, free = s
    return look(region, text or f"{free} TB free", tone="warn" if again else "on",
                cells=[("on", first // SQUARE_TB), ("warn", again // SQUARE_TB), ("off", free // SQUARE_TB)])


_BAYS = [("second", DATA_DRIVES), ("good", CACHE_DRIVES)]


def _absent(*regions: str) -> list:
    """Drawn as not there: a machine nobody has bought at this point of the story."""
    return [look(r, tone="off") for r in regions]


_NODE_1, _NODE_2 = (tuple(f"{part}-{n}" for part in ("box", "store", "bays", "index")) for n in (1, 2))


def _step(label: str, when: str, stores: list[Store], prose: dict[str, str], lit: list[str], looks: list, lines: list, hold: int = 3) -> dict:
    b = book(stores)
    first, again, free = (r.value for r in b.rows)
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=b,
                readouts=[readout("boxes on the floor", str(len(stores))), readout("stored twice", f"{again:g} TB"), readout("free", f"{free:g} TB")])


def simulate() -> list[IdeaState]:
    one = ready_nodes(0, 0)
    empty = store(0, 0, NODE_TB)
    careless, tidy = ready_nodes(NEW_TB, SHARED_CARELESS_TB), ready_nodes(NEW_TB, SHARED_SORTED_TB)
    grown = one_that_grows(NEW_TB)
    both_to_one = [line("jobs-a", "box-1", tone="on", weight=0.4), line("jobs-b", "box-1", tone="on", weight=0.4)]
    split = [line("jobs-a", "box-1", tone="on", weight=0.4), line("jobs-b", "box-2", tone="on", weight=0.4)]
    return number([
        step(L, SETUP, "An ordinary server, sold full", dict(
            novice="This is a normal server, as tall as two shelves of a rack, with backup software on it. It has room for 24 drives at the front and all 24 are there when it "
                   "arrives. The blue ones hold backups. The four green ones only help it work faster.",
            standard=f"A PowerEdge R760 with 24 flash drives. Twenty hold data, {RAW_TB:g} TB in all. The room of two in every ten, {PARITY_TB:g} TB, covers for drives that fail, "
                     f"and {UNEXPLAINED_TB:.2f} TB goes to things Dell does not list. What is left is {NODE_TB} TB.",
            expert="R760, 2 × (8+2) × 15.36 TB RAID 6 plus 4 cache SSDs: 307.2 raw, 220 TBu."),
             when="delivery day", lit=["box-1", "bays-1"], looks=[look("bays-1", "24 of 24 full", tone="second", cells=_BAYS), *_absent(*_NODE_2, "grower")]),
        step(L, SETUP, "Each block is kept once", dict(
            novice="A backup is cut into small blocks. For each one the box looks in its own list: do I have this already? If so, it only writes a note. If not, it "
                   "stores the block and adds it to the list. That is how a small box can hold a great many backups.",
            standard="Every incoming block is looked up in the box's index. A known block costs a reference, a new one costs disk. The index covers this box and "
                     "nothing else.",
            expert="Inline dedupe against a per-system fingerprint index."),
             when="the first night", lit=["jobs-a", "jobs-b", "index-1", "store-1"],
             looks=[look("index-1", "seen it?", tone="second"), look("store-1", "new blocks only", tone="on", cells=[("on", 6)]), *_absent(*_NODE_2, "grower")], lines=both_to_one),
        _step("One box, nearly full", "a few years on", one, dict(
            novice="Each square is two terabytes. Yellow squares hold blocks, dark ones are free. All the jobs come here, so nothing is stored twice. Twenty terabytes are "
                   "left.",
            standard="The box holds 200 TB of different blocks and has 20 TB free. Every job writes to it, so every block is there once.",
            expert="200 TB unique, 20 free, one dedupe domain."),
              ["jobs-a", "jobs-b", "store-1", "index-1"], [_look("store-1", one[0]), look("index-1", "200 TB", tone="second"), *_absent(*_NODE_2, "grower")], both_to_one),
        _step("50 TB are due, and no bay is empty", "budget meeting", one, dict(
            novice="The company has bought new machines, and they will bring 50 terabytes that the box has never seen. It has room for 20. With many machines you would now "
                   "push in more drives. Here all 24 places are taken, and Dell sells no extra shelf for it.",
            standard="Another 50 TB of new blocks are on their way and 20 TB are free. All 24 bays are taken and Dell lists no expansion shelf for this model.",
            expert="50 TB due, 20 free, 0 bays, no shelf support."),
              ["jobs-b", "store-1", "bays-1"],
              [_look("store-1", one[0]), look("bays-1", "none empty", tone="warn", cells=_BAYS), look("jobs-b", "50 TB more", tone="warn"),
               *_absent(*_NODE_2, "grower")], []),
        _step("A second box goes in the rack", "three weeks later", [*one, empty], dict(
            novice="So a second box is bought, exactly like the first. Now there are 240 free terabytes. But its list is empty. It has never heard of anything the first one "
                   "holds, and there is no way for it to ask.",
            standard="A second Ready Node doubles the space to 440 TB. Its index is empty, and it cannot look anything up in the first one's.",
            expert="440 TBu in two domains. Node 2's index: empty."),
              ["box-2", "store-2", "index-2"],
              [_look("store-1", one[0]), look("index-1", "200 TB", tone="second"), _look("store-2", empty), look("index-2", "nothing", tone="warn"), *_absent("grower")], []),
        _step("Half the jobs move over", "the same evening", careless, dict(
            novice="Someone with ten minutes to spare points half of the backup jobs at the new box. Those machines have a lot in common with the ones that stayed: the same "
                   "Windows, the same programs. The first box had all of that. The second doesn't know, so it stores 40 terabytes again, shown in orange.",
            standard="Half the jobs are pointed at the new box without looking at what is in them. They bring 40 TB of new blocks and 40 TB that box 1 already "
                     "holds. Box 2 has never seen those, so it stores them again.",
            expert="Arbitrary split: 40 TB stored twice across the two domains."),
              ["jobs-a", "jobs-b", "store-1", "store-2", "index-2"],
              [_look("store-1", careless[0]), look("index-1", "210 TB", tone="second"), _look("store-2", careless[1], "40 TB twice"), look("index-2", "all new to it", tone="warn"),
               *_absent("grower")],
              split, hold=5),
        _step("Sort the jobs, like with like", "a month later", tidy, dict(
            novice="Now somebody takes the time. Machines that resemble the ones on the first box go back to it, and the new kind of machine goes to the second. When the old "
                   "copies have expired, only 10 terabytes are still held twice. Nothing was bought for that.",
            standard="Jobs that resemble what box 1 holds go back to it, and box 2 keeps the machines that are different. Once the moved copies have expired, 10 TB "
                     "are held twice and 30 TB are free again. It took planning and no purchase.",
            expert="Affinity by data type: overlap down from 40 to 10 TB after expiry."),
              ["jobs-a", "jobs-b", "store-1", "store-2", "index-2"],
              [_look("store-1", tidy[0]), look("index-1", "210 TB", tone="second"), _look("store-2", tidy[1], "10 TB twice"), look("index-2", "50 TB", tone="second"),
               *_absent("grower")],
              split),
        _step("The same blocks in one that grows", "another story", grown, dict(
            novice="Here is the choice that was there at the start. A different model, the DD6410, begins small and takes extra shelves up to 256 terabytes. Everything goes to "
                   "one box, so nothing is stored twice. It works with spinning hard drives, though, and it has only 6 terabytes left.",
            standard="The same 250 TB on one DD6410 at its largest: nothing is held twice. The price is hard drives where the Ready Node has flash, and only 6 TB of "
                     "room at the very top of its range.",
            expert="One DD6410 at 256 TBu: no overlap, HDD, 6 TB headroom."),
              ["jobs-a", "jobs-b", "grower"],
              [_look("grower", grown[0]), look("jobs-a", tone="on"), look("jobs-b", tone="on"), *_absent(*_NODE_1, *_NODE_2)],
              [line("jobs-a", "grower", tone="on", weight=0.4), line("jobs-b", "grower", tone="on", weight=0.4)], hold=4),
    ])


def _answer(new: int, shared: int, kind: str):
    if kind == "grow":
        stores = one_that_grows(new)
        over = HELD_TB + new - DD6410_TB
        if over > 0:
            return book(stores), f"Even at its largest a DD6410 is {over} TB too small. Nothing is stored twice, but this needs the next model up.", "warn"
        return book(stores), f"Everything fits in one DD6410, nothing is stored twice, and {stores[0][2]} TB are free.", "good"
    stores = ready_nodes(new, shared)
    if len(stores) == 1:
        return book(stores), f"One Ready Node still holds it all, with {f'{stores[0][2]} TB free' if stores[0][2] else 'no room left'}. There is no second box to share with, so nothing is stored twice.", "good"
    said = f"It takes two Ready Nodes. They hold {HELD_TB + new} TB of different blocks and " + (f"store {shared} TB of them twice." if shared else "nothing twice.")
    return book(stores), said, "warn" if shared else "good"


WHAT_IF = what_if(
    "Grow it your way",
    L(novice="The first box holds 200 terabytes. Choose how much more is coming, how much the two halves of your jobs have in common, and which kind of machine you buy. "
             "Find the point where one box is no longer enough.",
      standard="The first box holds 200 TB. Choose what is coming, how much the two groups of jobs share, and the machine. Up to 20 TB more, one box does it and the overlap "
               "does not matter.",
      expert="Unique growth, cross-node overlap, platform. Knee at 220 TB."),
    [("new", "New blocks on the way", [(f"{n} TB", n) for n in (10, 20, 30, 40, 50, 60)], 4),
     ("shared", "What both groups of jobs contain", [("nothing", 0), *[(f"{n} TB", n) for n in (10, 20, 40, 80)]], 3),
     ("kind", "What you buy", [("Ready Nodes", "nodes"), ("One DD6410, 256 TB", "grow")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Blocks held for the first time, and the jobs",
    second="The list of known blocks, and data drives",
    good="The drives that keep the list",
    warn="Held twice, or no room left",
    ledger={"Blocks held for the first time": "on", "The same blocks held again": "warn", "Free": "rest"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
