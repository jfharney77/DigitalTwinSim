"""The upgrade planner's prose, leveled. Numbers come from
``engine.upgrades``; the ones quoted here are computed from it."""

from __future__ import annotations

from .engine import upgrades
from .leveling import L
from .models import UpgradeNotes

_FROM_768 = {o.id: o for o in upgrades(12, 64, 1024)}
_ADD = _FROM_768["16x64"]
_SWAP = _FROM_768["12x96"]

UPGRADE_NOTES = UpgradeNotes(
    intro_title="Upgrade the memory: keep the DIMMs or pull them",
    intro=L(
        novice=(
            "Most servers already have some memory sticks in them when more "
            "is needed. There are two ways on. You can keep the sticks and "
            "add more of the same size, but past twelve sticks two have to "
            "share a path to the processor, and memory then moves more "
            "slowly. Or you can take them all out and fit bigger sticks, "
            "which keeps the speed and leaves you with a box of old sticks. "
            "Pick what is in the server now and how much memory you need."
        ),
        standard=(
            "A populated R6715 can reach a larger capacity by adding modules "
            "of the size it has, or by replacing them all with a larger size. "
            f"From 12 x 64 GB to at least 1,024 GB, adding four keeps all "
            f"twelve and lands at {_ADD.bandwidth_gbps} GB/s; twelve 96 GB "
            f"modules hold {_SWAP.capacity_gb:,} GB at "
            f"{_SWAP.bandwidth_gbps} GB/s and pull all twelve. Pick a starting "
            "build and a target."
        ),
        expert=(
            f"Add (keeps modules, may go 2DPC) vs replace (keeps 1DPC). "
            f"12x64 to 1 TB: {_ADD.bandwidth_gbps} vs {_SWAP.bandwidth_gbps} GB/s."
        ),
    ),
    bandwidth_note=L(
        novice=(
            "The speed shown is the most that could ever move, worked out by "
            "multiplication. A real program moves less. And a program that "
            "has run out of memory has a bigger problem than speed: it has "
            "to keep swapping data out to the drives, which are far slower. "
            "For that program, slower memory with no swapping is a large "
            "step forward."
        ),
        standard=(
            "Bandwidth here is the arithmetic peak, not application "
            "throughput. A workload that is short of capacity and swapping "
            "gains from the added memory even at 256 GB/s, because nothing "
            "goes to the drives any more."
        ),
        expert="Peak, not throughput. A capacity-bound host gains even at 256 GB/s.",
    ),
    moving_note=L(
        novice=(
            "The new build is drawn the way Dell says to fill an empty "
            "server. Dell's manual, as read for this page, does not say how "
            "to add sticks to one that is already filled, so this page "
            "assumes the same order. Some of the sticks you keep may then "
            "have to move to another slot."
        ),
        standard=(
            "Assumption: an upgraded server is laid out in Dell's order for a "
            "fresh fill. The manual's installation guidelines give that order "
            "and state no rule for adding to a populated server, so some kept "
            "modules may have to move."
        ),
        expert="Assumed: fresh-fill order applies to upgrades; kept modules may move.",
    ),
    reading_note=L(
        novice=(
            "How the 16 and 20 stick builds sit on the board is this page's "
            "reading of Dell's slot list. Dell gives the order and does not "
            "say what it adds up to. Prices and what is in stock are left out."
        ),
        standard=(
            "The 16 and 20 DIMM layouts are this twin's reading of Dell's "
            "slot list: eight and ten channels with two DIMMs each. Price and "
            "availability of module sizes are not modelled."
        ),
        expert="16/20 DIMM layouts: the twin's reading. No price or availability.",
    ),
)
