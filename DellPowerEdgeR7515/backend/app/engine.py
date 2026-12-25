"""The R7515 from AC to a running system, then its processor's 128 lanes are spent.

The ledger always adds to 128. It is arithmetic from the lane count of the processor and the
width of each device. How Dell routes individual lanes, and which ones it keeps for the boot
card and the built-in ports, was not read and is not claimed.
"""

from __future__ import annotations

from twinkit.poweredge import act_step, ledger, poweron, stamp

from .leveling import L
from .machine import DRIVES, LANES, LANES_PER_CARD, LANES_PER_DRIVE, C
from .models import PowerOnState

ACT_PHASE = "lanes"
ACT_TITLE = "Spend 128 lanes"
INTRO = L(
    novice="Watch the server start. Then share out its processor's 128 connections: first to the drives, then to the cards. See whether one processor is enough.",
    standard="The R7515 starts, and then its single processor's 128 PCIe lanes are handed out. The ledger always adds to 128.",
    expert="AC to OS, then a 128-lane budget on one socket.")

RUNNING_W = C.watts[-1]
DRIVE_LANES = DRIVES * LANES_PER_DRIVE


def _lanes(drives: int = 0, cards: int = 0):
    return ledger("The processor's PCIe lanes", "lanes", [
        (f"{DRIVES} NVMe drives", drives), ("Cards", cards), ("Free", LANES - drives - cards)], "Lanes from one processor", "arithmetic")


def _act() -> list:
    left = LANES - DRIVE_LANES
    return [
        act_step(L, ACT_PHASE, "128 lanes, one owner", 45, ["cpu1", "board"], RUNNING_W, 30, dict(
            novice=f"The processor has {LANES} lanes to give. A lane is one pair of paths, one in each direction, like a single road. Nothing in this machine is wired "
                   "to anywhere else, because there is nowhere else.",
            standard=f"All {LANES} lanes start free. In a two-socket server half of them would be on the other processor, and dead if it were not fitted. Here there "
                     "is one owner.",
            expert=f"{LANES} Gen4 lanes, one root."), _lanes()),
        act_step(L, ACT_PHASE, "Twenty-four drives take 96", 90, ["bay", "backplane", "cpu1"], RUNNING_W + DRIVES * 10, 48, dict(
            novice=f"Each fast drive gets {LANES_PER_DRIVE} lanes of its own. {DRIVES} drives make {DRIVE_LANES}. No drive waits for another, and no card in the middle "
                   f"has to share things out. There are still {left} left.",
            standard=f"{DRIVES} NVMe drives at {LANES_PER_DRIVE} lanes each take {DRIVE_LANES}. Every drive has its own direct path to the processor, with no switch or "
                     f"controller between them, and {left} lanes remain.",
            expert=f"{DRIVES} × x{LANES_PER_DRIVE} = {DRIVE_LANES}; {left} left."), _lanes(DRIVE_LANES)),
        act_step(L, ACT_PHASE, "Two cards take the rest", 60, ["riser1", "lom", "cpu1"], RUNNING_W + DRIVES * 10 + 45, 52, dict(
            novice=f"Two big cards take {LANES_PER_CARD} each, which is everything that was left. One is a fast network card, so the data on the drives can get out. "
                   "The sum comes to exactly 128.",
            standard=f"Two x{LANES_PER_CARD} cards take the last {left}. A 100 GbE network card is the usual first one: drives this fast are useless if nothing can leave "
                     "the box. The ledger closes with nothing free.",
            expert=f"2 × x{LANES_PER_CARD}: budget closed."), _lanes(DRIVE_LANES, 2 * LANES_PER_CARD)),
        act_step(L, ACT_PHASE, "Nothing on the far side", 60, ["cpu1", "dimm-far", "dimm-near", "bay", "riser1"], RUNNING_W + DRIVES * 10 + 60, 52, dict(
            novice="In a server with two processors, a request often lands on one while the data belongs to the other, and has to cross between them. Here there is "
                   "nothing to cross. Every drive, every card and every stick of memory is next to the only processor there is.",
            standard="Every device and every memory slot hangs off the same processor, so no request ever crosses to another socket. The price is the ceiling: 16 memory "
                     "slots and 64 cores, and no second socket to grow into.",
            expert="All local. Ceiling: 16 DIMMs, 64 cores, no second socket."), _lanes(DRIVE_LANES, 2 * LANES_PER_CARD)),
    ]


def simulate() -> list[PowerOnState]:
    return stamp([*poweron(L, C), *_act()])
