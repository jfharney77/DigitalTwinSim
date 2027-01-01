"""Two fronts of 25 slots, and four slots that only one of them has to give away.

The ledger splits the front of the array in question into slots with data, slots
reserved for new writes and empty slots. It is 25 for both arrays.
"""

from __future__ import annotations

from math import ceil

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BIGGEST_TB, CACHE_DRIVES_1200T, DRIVE_SIZES_TB, FIRST_ORDER, RESERVED, SHELF_SLOTS, SHELVES, SLOTS
from .leveling import L

ACT_PHASE = "slots"
ACT_TITLE = "Fill two fronts of 25 slots, and count the drives that hold data"
INTRO = L(
    novice="A storage array is a box of drives that many servers share. The two boxes here look the same from the front: 25 slots each. In the larger model four of them are never "
           "used for data. The smallest model, the 500T, uses all 25. Find out what the four slots are for, and how the small one does without them.",
    standard="Most PowerStore models keep four of their 25 front slots for special drives that hold the newest writes. The smallest, the 500T, has data in all 25. See what "
             "it does in place of those drives, and what it gives up.",
    expert="PowerStore 500T: DRAM write cache with BBU vaulting, 25 data slots against 21 on the 1000 to 9200.")


def data_slots(model: str) -> int:
    return SLOTS - RESERVED[model]


def front(model: str, drives: int) -> tuple[int, int, int]:
    """Slots with data, reserved and empty, when ``drives`` data drives are bought. The front is filled first."""
    data = min(drives, data_slots(model))
    return data, RESERVED[model], data_slots(model) - data


def raw_tb(drives: int, size: float = BIGGEST_TB) -> float:
    return round(drives * size, 2)


def tb(value: float) -> str:
    return f"{value:g} TB"


def book(model: str, drives: int):
    data, reserved, empty = front(model, drives)
    return ledger("The 25 front slots of the array in question", "slots", [("With a data drive", data), ("Reserved for new writes", reserved), ("Empty", empty)],
                  "Slots at the front", "arithmetic")


def _front_looks(big: int, small: int) -> list:
    """How both fronts and both sums read when the 1200T holds ``big`` data drives and the 500T ``small``."""
    looks = []
    for model, drives, region, sum_region in (("1200T", big, "big-front", "big-sum"), ("500T", small, "small-front", "small-sum")):
        if not drives:
            continue
        data, _, empty = front(model, drives)
        looks += [look(region, f"{data} with data", tone="on", cells=[("on", data), ("off", empty)]),
                  look(sum_region, tb(raw_tb(data)), tone="on", fill=raw_tb(data) / raw_tb(SLOTS))]
        if model == "1200T":
            free = RESERVED[model] - CACHE_DRIVES_1200T
            looks.append(look("big-reserved", "no data", tone="second", cells=[("off", free), ("second", CACHE_DRIVES_1200T)]))
    return looks


def _step(label: str, when: str, model: str, prose: dict[str, str], *, big: int, small: int, lit, lines=(), extra=(), hold: int = 3) -> dict:
    data, _, empty = front(model, small if model == "500T" else big)
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=[*_front_looks(big, small), *extra], lines=lines, hold=hold,
                book=book(model, small if model == "500T" else big),
                readouts=[readout("the array in question", model), readout("its data drives hold", tb(raw_tb(data)))])


_BIG = ["big-front", "big-reserved", "big-sum"]
_SMALL = ["small-front", "small-sum"]


def simulate() -> list[IdeaState]:
    full_big, full_small = data_slots("1200T"), data_slots("500T")
    return number([
        step(L, SETUP, "Two arrays, 25 slots each", dict(
            novice="Two boxes of drives, seen from the front and laid out flat. At the top is a PowerStore 1200T, at the bottom the smallest of the family, the 500T. Each has 25 slots, and "
                   "a drive slides into each slot. On the right are the servers that use them.",
            standard="A PowerStore 1200T at the top and a 500T at the bottom, each with 25 slots at the front. Behind each front are two nodes, the computers that run the array.",
            expert="1200T above, 500T below. 25 front slots each, dual node."),
             when="in the catalog", lit=["big-front", "big-reserved", "small-front", "big-host", "small-host"]),
        step(L, SETUP, "Why a new write needs a safe place", dict(
            novice="A server hands over something to be saved and waits for the word \"done\". The array says it before the data are in their final place, so until then they must lie "
                   "somewhere a power cut can't hurt them. The 1200T has special drives for that. They sit at the front, in the blue slots.",
            standard="An array says \"done\" before a write has reached its final place. Until then the write must survive a power cut. The 1200T copies it to special fast drives, and "
                     "slots 21 to 24 at its front are reserved for them.",
            expert="1200T: writes land in DRAM and NVRAM drives before the ack. Slots 21 to 24 are reserved for NVRAM."),
             when="with every write", lit=["big-host", "big-nodes", "big-reserved"],
             looks=[look("big-reserved", "new writes", tone="second", cells=[("off", RESERVED["1200T"] - CACHE_DRIVES_1200T), ("second", CACHE_DRIVES_1200T)])],
             lines=[line("big-host", "big-nodes", tone="second"), line("big-nodes", "big-reserved", tone="second")]),
        _step("The 1200T with its first 12 drives", "the first order", "1200T", dict(
            novice="A firm buys the 1200T with twelve data drives, in yellow. Four slots are reserved, and only two of those hold a special drive. Nine slots are still empty. The bar on "
                   "the right shows what twelve of the biggest drives hold.",
            standard="12 data drives, 4 reserved slots of which two are in use, and 9 empty. With drives of 15.36 TB that is 184.32 TB before protection.",
            expert="12 data, 4 reserved (NVRAM in 23 and 24), 9 empty. 184.32 TB raw."), big=FIRST_ORDER, small=0, lit=_BIG),
        _step("The 1200T filled up", "two years later", "1200T", dict(
            novice="More drives are bought until none fits. That is at 21. Four slots at the right end still hold no data, and never will.",
            standard="The front is full at 21 data drives, 322.56 TB. Four of 25 slots, 16% of the front, hold no data.",
            expert="21 data drives, 322.56 TB raw. 16% of the front is NVRAM."), big=full_big, small=0, lit=_BIG),
        _step("The 500T with the same 12 drives", "the first order", "500T", dict(
            novice="Now the smaller array, bought with the same twelve drives. It has no blue slots. Thirteen are empty, against nine in the other one.",
            standard="The 500T with the same 12 drives holds the same 184.32 TB. No slot is reserved, and 13 are empty where the 1200T has 9.",
            expert="12 data, 0 reserved, 13 empty. 184.32 TB raw."), big=full_big, small=FIRST_ORDER, lit=_SMALL),
        _step("The 500T filled up", "two years later", "500T", dict(
            novice="All 25 slots are full, and every one holds data. The 500T puts new writes in the memory of one node and copies them to the memory of the other before it says "
                   "\"done\". Memory takes no slot at the front.",
            standard="25 data drives, 384 TB, which is 61.44 TB more than the 1200T's front. A new write lies in the memory of both nodes before the server hears \"done\", and "
                     "memory takes no slot.",
            expert="25 data drives, 384 TB raw. Write cache is mirrored DRAM, so no NVRAM slots."), big=full_big, small=full_small,
              lit=[*_SMALL, "small-host", "memory-a", "memory-b"], hold=5,
              lines=[line("small-host", "memory-a", tone="second"), line("memory-a", "memory-b", tone="second")],
              extra=[look("memory-a", "new write", tone="second"), look("memory-b", "same write", tone="second")]),
        _step("The power fails", "a bad night", "500T", dict(
            novice="Ordinary memory is empty after a power cut, so each node has a battery. It doesn't run the array. It keeps the node awake just long enough to write the newest data to a "
                   "small module inside. Then the node switches off. Nothing that was called \"done\" is lost.",
            standard="Memory forgets without power. A battery in each node keeps it running while the newest writes are saved to a small internal module. Then the node switches "
                     "itself off, and nothing that was acknowledged is lost.",
            expert="BBU holds each node up while the cache is vaulted to its 240 GB M.2 device, then the node powers off."), big=full_big, small=full_small,
              lit=["memory-a", "memory-b", "battery-a", "battery-b", "module-a", "module-b"], hold=4,
              lines=[line(f"battery-{n}", f"memory-{n}", tone="good", weight=0.25) for n in "ab"] + [line(f"memory-{n}", f"module-{n}", tone="second", weight=0.4) for n in "ab"],
              extra=[look("memory-a", "awake", tone="second"), look("memory-b", "awake", tone="second"), look("battery-a", "on", tone="good"), look("battery-b", "on", tone="good"),
                     look("module-a", "saved", tone="second"), look("module-b", "saved", tone="second"), look("small-host", "no power", tone="off")]),
        _step("More speed is needed", "in the third year", "500T", dict(
            novice="Both arrays are too slow one day. The 1200T can get bigger nodes, and its drives stay where they are. For the 500T Dell's paper lists no such change. It can take more "
                   "drives on extra shelves, but it stays a 500T.",
            standard="The 1200T can be given the nodes of a larger model with its drives in place. Dell's paper lists no such path for the 500T. It can grow to 97 drives with three "
                     "shelves, and it can't grow faster.",
            expert="Data-in-place upgrade: 1200T to 3200T is listed, nothing for the 500. The 500T scales out to 97 drives only."), big=full_big, small=full_small,
              lit=["bigger-nodes", "big-nodes", "shelves", "small-front"],
              lines=[line("bigger-nodes", "big-nodes", tone="good")],
              extra=[look("bigger-nodes", "drives stay", tone="good"), look("shelves", "room, not speed", tone="warn")]),
    ])


def _answer(model: str, drives: int, size: float):
    most = data_slots(model) + SHELVES * SHELF_SLOTS
    fitted = min(drives, most)
    data, _, _ = front(model, drives)
    shelves = ceil((fitted - data) / SHELF_SLOTS)
    if drives > most:
        said, tone = f"The {model} stops at {most} data drives, front and three shelves together, so {drives - most} of the {drives} stay in their boxes.", "warn"
    elif shelves:
        said, tone = (f"{data} drives fit at the front and {fitted - data} go into {shelves} extra {'shelf' if shelves == 1 else 'shelves'}. "
                      f"Together they hold {tb(raw_tb(fitted, size))} before protection."), "second"
    else:
        left = data_slots(model) - data
        room = "none is left" if not left else f"{left} {'slot is' if left == 1 else 'slots are'} left"
        said, tone = f"All {drives} drives fit at the front of the {model}, and {room}. They hold {tb(raw_tb(fitted, size))} before protection.", "good"
    return book(model, fitted), said, tone


WHAT_IF = what_if(
    "Fill it yourself",
    L(novice="Choose an array, a number of data drives and their size. Look for the number at which one array needs an extra shelf and the other doesn't.",
      standard="Choose the model, the number of data drives and their size. Between 22 and 25 drives only the 1200T needs a shelf, and beyond 93 only the 500T still has room.",
      expert="Drive count against 21 or 25 front slots and three 24-slot enclosures."),
    [("model", "Array", [("PowerStore 500T", "500T"), ("PowerStore 1200T", "1200T")], 0),
     ("drives", "Data drives", [(str(n), n) for n in (6, 12, 21, 22, 25, 45, 73, 93, 97)], 3),
     ("size", "Size of each", [(tb(s), s) for s in DRIVE_SIZES_TB], 3)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Holds data",
    second="Keeps the newest writes safe",
    good="Battery power, or drives that stay in place",
    warn="More room, and no more speed",
    off="Empty, or without power",
    ledger={"With a data drive": "on", "Reserved for new writes": "second", "Empty": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
