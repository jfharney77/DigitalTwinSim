"""The R6525 from AC to a running system, then each processor is cut into neighbourhoods.

The firmware setting is called NUMA nodes per socket (NPS). It regroups the eight memory channels
of each processor and adds none, so the ledger's rows change in number and size and its total
does not. Each change takes a restart, and the restart is this machine's own power-on.
"""

from __future__ import annotations

from twinkit.poweredge import act_step, ledger, poweron, poweron_seconds, stamp

from .leveling import L
from .machine import CHANNEL_GBS, C
from .models import PowerOnState

ACT_PHASE = "numa"
ACT_TITLE = "Cut a processor into neighbourhoods"
INTRO = L(
    novice="Watch the server start. Then change one setting and start it again, twice. Each time the processors are divided into smaller neighbourhoods. Look at the total in "
           "the ledger: it never changes.",
    standard="The R6525 starts, and then its firmware presents each processor as one, two and four NUMA nodes. The ledger lists memory channels by node, and always adds to "
             "sixteen.",
    expert="AC to OS, then NPS1 → NPS2 → NPS4. Sixteen channels throughout.")

RUNNING_W = C.watts[-1]
ALL_CHANNELS = C.sockets * C.channels
_PART = {1: "all of it", 2: "half", 4: "quarter"}
_DIMMS = ["dimm-a1", "dimm-a2", "dimm-b1", "dimm-b2"]


def channels_per_node(nps: int) -> int:
    return C.channels // nps


def node_bandwidth(nps: int) -> float:
    """GB/s of the memory that belongs to one node."""
    return round(channels_per_node(nps) * CHANNEL_GBS, 1)


def _nodes(nps: int):
    rows = [(f"CPU {cpu}, {_PART[nps]}" + (f" {n}" if nps > 1 else ""), channels_per_node(nps)) for cpu in (1, 2) for n in range(1, nps + 1)]
    return ledger("Memory channels in each neighbourhood", "channels", rows, "Channels in the server", "arithmetic")


def _act() -> list:
    again = poweron_seconds(C)
    return [
        act_step(L, ACT_PHASE, "One neighbourhood each", 60, ["cpu1", "cpu2", *_DIMMS], RUNNING_W, 30, dict(
            novice=f"This is how it arrives. Each processor is one neighbourhood with all eight of its memory channels. Any core can use all of them together, up to about "
                   f"{node_bandwidth(1):.0f} gigabytes a second. But some of that memory is on the far side of the chip, and the trip there is longer.",
            standard=f"The default: one node per processor, eight channels each, up to {node_bandwidth(1)} GB/s. Data is spread across all eight, so every request takes an "
                     "average trip, some short and some across the chip.",
            expert=f"NPS1: 8 channels, {node_bandwidth(1)} GB/s per node, interleaved across the die."), _nodes(1)),
        act_step(L, ACT_PHASE, "Two halves", again, ["cpu1", "cpu2", *_DIMMS], 270, 45, dict(
            novice=f"The setting is changed and the server restarts, which takes {again} seconds. Now the operating system sees four neighbourhoods. A program that stays in one has "
                   "half the memory channels, all of them on its own side of the chip.",
            standard=f"After a restart of {again} seconds the operating system sees four nodes of four channels. A program kept inside one gets shorter trips and up to "
                     f"{node_bandwidth(2)} GB/s.",
            expert=f"NPS2: 4 nodes × 4 channels, {node_bandwidth(2)} GB/s each."), _nodes(2)),
        act_step(L, ACT_PHASE, "Four quarters", again, ["cpu1", "cpu2", *_DIMMS], 270, 45, dict(
            novice=f"Changed again, restarted again. Eight small neighbourhoods, two channels each, about {node_bandwidth(4):.0f} gigabytes a second apiece. Add them up and it is still "
                   "sixteen channels. Nothing got faster by itself. The borders are only useful to a program that knows they are there.",
            standard=f"Eight nodes of two channels, {node_bandwidth(4)} GB/s each. The total is still sixteen channels. The trips inside a node are the shortest this processor can "
                     "make, and a program that strays outside its node gains nothing.",
            expert=f"NPS4: 8 nodes × 2 channels, {node_bandwidth(4)} GB/s each; lowest local latency."), _nodes(4)),
        act_step(L, ACT_PHASE, "Eight jobs, one to each", 300, ["cpu1", "cpu2", *_DIMMS], 560, 75, dict(
            novice="Now eight copies of a program are started, and each is told to stay in its own neighbourhood. Every one has its own cores and its own memory next door, and none "
                   "of them gets in another's way. This is what the setting is for.",
            standard="Eight copies of a program are pinned, one to a node. Each uses its own cores and its own two channels, and together they fill all sixteen. One large program "
                     "that wants all the bandwidth at once would be better off at the default.",
            expert="8 ranks pinned one per node: all 16 channels used, all local. NPS1 for a single wide process."), _nodes(4)),
    ]


def simulate() -> list[PowerOnState]:
    return stamp([*poweron(L, C), *_act()])
