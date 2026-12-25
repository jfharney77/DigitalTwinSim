"""The R7525 from AC to a running system, then one processor link is traded for lanes.

Arithmetic from AMD's published design: 128 lanes a processor, and 16 from each side for every
link between them. The ledger holds both processors' lanes, 256, on every step. The trade is a
build choice made with cables, not a setting changed on a running server.
"""

from __future__ import annotations

from twinkit.poweredge import act_step, ledger, poweron, stamp

from .leveling import L
from .machine import DRIVES, LANES_PER_CARD, LANES_PER_CPU, LANES_PER_DRIVE, LANES_PER_LINK, LINKS_FULL, LINKS_REDUCED, C
from .models import PowerOnState

ACT_PHASE = "lanes"
ACT_TITLE = "Trade a processor link for lanes"
INTRO = L(
    novice="Watch the server start. Then fill it with drives and run out of connections. There is one more place to find some: the wires the two processors use to talk "
           "to each other.",
    standard="The R7525 starts, and then its lanes are handed out. When they run short, one of the four links between the processors is given up, and its lanes go to "
             "devices.",
    expert="AC to OS, then the xGMI trade: 4 links and 128 lanes, or 3 and 160.")

RUNNING_W = C.watts[-1]
ALL_LANES = C.sockets * LANES_PER_CPU
DRIVE_LANES = DRIVES * LANES_PER_DRIVE


def link_lanes(links: int) -> int:
    """Lanes the links take from both processors together."""
    return C.sockets * LANES_PER_LINK * links


def device_lanes(links: int) -> int:
    return ALL_LANES - link_lanes(links)


def _lanes(links: int, drives: int = 0, cards: int = 0):
    return ledger("Both processors' lanes", "lanes", [
        (f"{links} links between the processors", link_lanes(links)), (f"{DRIVES} NVMe drives", drives), ("Cards", cards),
        ("Free", device_lanes(links) - drives - cards)], "Lanes in two processors", "arithmetic")


def _act() -> list:
    four, three = device_lanes(LINKS_FULL), device_lanes(LINKS_REDUCED)
    left4, left3 = four - DRIVE_LANES, three - DRIVE_LANES
    busy = RUNNING_W + DRIVES * 10
    return [
        act_step(L, ACT_PHASE, "Four links, half the lanes", 45, ["cpu1", "cpu2", "links-a", "links-b"], RUNNING_W, 30, dict(
            novice=f"Two processors have {ALL_LANES} lanes between them. But they have to talk to each other, and they use lanes for that too. Four links take half. "
                   f"That leaves {four} for drives and cards, the same as a server with only one of these processors.",
            standard=f"The two processors have {ALL_LANES} lanes. Four links between them take {LANES_PER_LINK} from each side, {link_lanes(4)} in all, so {four} are left "
                     "for devices. That is no more than one processor offers alone.",
            expert=f"4 × xGMI consume {link_lanes(4)} of {ALL_LANES}; {four} for I/O, same as 1S."), _lanes(4)),
        act_step(L, ACT_PHASE, "The drives take most of the rest", 60, ["bay", "backplane", "links-a", "links-b"], busy, 45, dict(
            novice=f"Twenty-four fast drives take four lanes each, {DRIVE_LANES} together. Only {left4} are left. That is two big cards, in a server with room for many "
                   "more.",
            standard=f"{DRIVES} NVMe drives take {DRIVE_LANES} lanes. {left4} remain, enough for two x16 cards in a chassis with room for up to eight.",
            expert=f"{DRIVES} × x4 = {DRIVE_LANES}; {left4} left."), _lanes(4, DRIVE_LANES)),
        act_step(L, ACT_PHASE, "One link becomes 32 lanes", 60, ["links-a", "links-b", "cpu1", "cpu2"], busy, 45, dict(
            novice=f"This build is cabled differently. One of the four links is left out, and the connectors it would have used feed devices instead. The processors now "
                   f"talk over three links, a quarter slower. In exchange {three - four} more lanes reach the drives and cards: {left3} free where there were {left4}.",
            standard=f"Cabled with three links instead of four, the server gives {three - four} more lanes to devices, 16 from each processor. {left3} are free where there "
                     "were "
                     f"{left4}. The cost is a quarter of the bandwidth between the processors.",
            expert=f"3 × xGMI: {three} I/O lanes, {left3} free; socket-to-socket bandwidth × 3/4."), _lanes(3, DRIVE_LANES)),
        act_step(L, ACT_PHASE, "Four cards instead of two", 60, ["riser1", "riser2", "riser3", "riser4"], busy + 90, 52, dict(
            novice="Four big cards fit instead of two, two on each processor. If each processor mostly works on its own drives and cards, the slower road between them is "
                   "hardly used. If the work wanders, this was the wrong trade.",
            standard="Four x16 cards now fit, two on each processor. The trade pays when each processor keeps to its own drives, cards and memory. Work that wanders between "
                     "the sockets feels the missing link.",
            expert="4 × x16. Good for NUMA-pinned I/O, bad for chatty cross-socket work."), _lanes(3, DRIVE_LANES, 4 * LANES_PER_CARD)),
    ]


def simulate() -> list[PowerOnState]:
    return stamp([*poweron(L, C), *_act()])
