"""The R940 from AC to a running two-processor system, then the second floor goes in.

The ledger counts memory slots by floor. The counts are Dell's; the seconds and watts are
typical. Dell sells both builds. Whether it supports turning one into the other in the field
was not checked, so the act shows what the module adds and does not promise an upgrade.
"""

from __future__ import annotations

from twinkit.poweredge import act_step, ledger, poweron, stamp

from .leveling import L
from .machine import C, FULL, FULL_IDLE_W, FULL_RESTART_SECONDS, SLOTS_PER_CPU
from .models import PowerOnState

ACT_PHASE = "expand"
ACT_TITLE = "Add a second floor"
INTRO = L(
    novice="Watch the server start with two processors. Then the power goes off, a tray with two more is lowered in on top of them, and it starts again as a bigger "
           "machine.",
    standard="The R940 starts with two processors. Then it is shut down, the processor expansion module is lowered in, and it starts again with four. The ledger counts "
             "memory slots by floor.",
    expert="AC to OS as 2S, then the PEM and a restart as 4S.")

_GROUND = ["cpu1", "cpu2", "dimm-1a", "dimm-1b", "dimm-2a", "dimm-2b"]
_UPPER = ["cpu3", "cpu4", "dimm-3a", "dimm-3b", "dimm-4a", "dimm-4b"]


def _slots(upper: int):
    return ledger("Memory slots a processor can reach directly", "slots", [
        ("System board, processors 1 and 2", C.sockets * SLOTS_PER_CPU), ("Expansion module, processors 3 and 4", upper * SLOTS_PER_CPU)],
        "Memory slots in the server", "arithmetic")


def _act() -> list:
    return [
        act_step(L, ACT_PHASE, "Two processors on the ground floor", 60, _GROUND, C.watts[-1], 28, dict(
            novice="The server is running with two processors and 24 places for memory. All of it is on the main board. Above them is a great deal of empty air.",
            standard="The machine is running as a two-processor server: 24 memory slots, 12 to each processor, all on the system board. The space above them is empty.",
            expert="2S, 24 DIMM slots, planar only."), _slots(0)),
        act_step(L, ACT_PHASE, "The second floor is lowered in", 900, ["pem", "cpu3", "cpu4"], 0, 0, dict(
            novice="The power is off and both cords are out. The tray comes down by its handle until it clicks. On it are two more processors and 24 more places for memory. From "
                   "above, the first two processors have disappeared. They are still there, underneath. Dell sells the machine both ways; whether one can be "
                   "turned into the other at your site is a question for Dell.",
            standard="Power off, cords out. The expansion module is lowered by its handle until it clicks into place over processors 1 and 2, and cables join the floors so that "
                     "the four can reach each other's memory. Seen from above, the first two processors are now hidden. Dell sells both builds; whether it "
                     "supports adding the module on site was not checked.",
            expert="PEM seated over CPU1/CPU2; UPI cabled between floors. Cold operation. Field support not checked."), _slots(2)),
        act_step(L, ACT_PHASE, "Four processors start together", FULL_RESTART_SECONDS, [*_GROUND, *_UPPER], 640, 60, dict(
            novice=f"The server starts again, and it takes longer. There are {FULL.dimms} memory places to test and tune where there were {C.dimms}, and four processors have to find "
                   "each other before the operating system can be let in.",
            standard=f"The restart is longer: {FULL.dimms} slots to train where there were {C.dimms}, and four sockets to bring into one memory map before the operating system "
                     "loads.",
            expert=f"4S POST: {FULL.dimms} DIMMs trained, UPI topology up."), _slots(2)),
        act_step(L, ACT_PHASE, "One machine on two floors", 60, [*_GROUND, *_UPPER, "pem"], FULL_IDLE_W, 32, dict(
            novice="To the operating system this is one computer with twice the processors and twice the memory. But three quarters of that memory now belongs to somebody else's "
                   "processor, and some of it is on another floor. It can all be reached. The nearest quarter is reached fastest.",
            standard="One operating system sees four processors and 48 slots. For any one core, a quarter of the memory is on its own processor and three quarters is a trip across to "
                     "another. Software that uses a machine this size well keeps its work near its data.",
            expert="4 NUMA nodes; 1/4 of memory local to any core."), _slots(2)),
    ]


def simulate() -> list[PowerOnState]:
    return stamp([*poweron(L, C), *_act()])
