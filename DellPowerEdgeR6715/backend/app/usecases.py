"""Three ways an R6715's memory gets bought, as data.

Each config line resolves against ``catalog.py`` (``tests/test_catalog.py``).
All three are representative scenarios, not Dell customer accounts. Every
capacity and bandwidth figure is computed by ``engine.evaluate``; the
workloads themselves are illustrative.
"""

from __future__ import annotations

from .engine import (
    CHANNEL_COUNT,
    SLOTS_TOTAL,
    evaluate,
    peak_bandwidth_gbps,
    slots_for,
    upgrades,
)
from .leveling import L
from .models import Stat, UseCase, UseCaseItem

_ONE_64 = evaluate(slots_for(CHANNEL_COUNT), 64)
_TWO_64 = evaluate(slots_for(SLOTS_TOTAL), 64)
_ONE_128 = evaluate(slots_for(CHANNEL_COUNT), 128)
_SIX_64 = evaluate(slots_for(6), 64)
_PEAK = peak_bandwidth_gbps()
_LOSS = round(100 * (1 - _TWO_64.bandwidth_gbps / _PEAK))
# The host that has 12 x 64 GB and needs 256 GB more.
_UPGRADE = {o.id: o for o in upgrades(12, 64, 768 + 256)}
_ADD_FOUR = _UPGRADE["16x64"]
_SWAP_96 = _UPGRADE["12x96"]


def _gb(n: int) -> str:
    return f"{n:,} GB"


USE_CASES: list[UseCase] = [
    UseCase(
        id="virtualization-host",
        title="A virtualization host that runs out of memory first",
        summary=(
            "A host full of virtual machines is limited by how much memory "
            "it has long before its cores are busy. Capacity wins."
        ),
        narrative=[
            L(
                novice=(
                    "This server runs many virtual machines, each a pretend "
                    "computer with its own share of memory. Most of them sit "
                    "nearly idle, so the processor has time to spare. What "
                    "runs out is memory: when it is all handed out, no more "
                    "virtual machines fit, however idle the processor is."
                ),
                standard=(
                    "The host runs a few hundred mostly idle virtual "
                    "machines. Its cores are lightly loaded and its memory "
                    "is fully allocated, so the number of machines it can "
                    "hold is set by gigabytes, not by cores or bandwidth."
                ),
                expert="VM density is memory-bound; cores and bandwidth are idle.",
            ),
            L(
                novice=(
                    f"So this build fills all 24 slots. It gets "
                    f"{_gb(_TWO_64.capacity_gb)}, twice what twelve sticks "
                    f"would give. Two sticks share every channel, so memory "
                    f"moves about {_LOSS} percent slower at most. For this "
                    f"work that is a fair price, because the virtual "
                    f"machines were not waiting on memory speed."
                ),
                standard=(
                    f"All 24 slots hold 64 GB RDIMMs: "
                    f"{_gb(_TWO_64.capacity_gb)} at 4,000 MT/s, a "
                    f"{_TWO_64.bandwidth_gbps} GB/s ceiling against "
                    f"{_PEAK} GB/s at twelve DIMMs. The {_LOSS}% the bus "
                    f"gives up was not being used. This is the trace's "
                    f"24-DIMM step."
                ),
                expert=(
                    f"24 x 64 GB, 2DPC: {_gb(_TWO_64.capacity_gb)}, "
                    f"{_TWO_64.bandwidth_gbps} GB/s. Bandwidth loss is unused headroom."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="memory-modules", option_id="rdimm-64", qty=24,
                        rationale="The size that fills the board without needing the stronger fans."),
            UseCaseItem(category_id="population", option_id="dimms-24", qty=1,
                        rationale="Capacity is the limit, so every slot is filled."),
            UseCaseItem(category_id="processor", option_id="epyc-9355p", qty=1,
                        rationale="The cores are lightly loaded; 32 are enough."),
            UseCaseItem(category_id="cooling", option_id="fans-standard", qty=4,
                        rationale="Dell's matrix allows standard fans with 64 GB RDIMMs in two of the three configurations it tabulates."),
        ],
        outcomes=[
            Stat(label="Memory", value=_gb(_TWO_64.capacity_gb)),
            Stat(label="Bus speed", value=f"{_TWO_64.bus_mts:,} MT/s"),
            Stat(label="Bandwidth ceiling", value=f"{_TWO_64.bandwidth_gbps} GB/s"),
            Stat(label="Against twelve DIMMs", value=f"2x the capacity, {_LOSS}% less bandwidth"),
        ],
    ),
    UseCase(
        id="bandwidth-bound-analytics",
        title="An analytics node that waits on memory bandwidth",
        summary=(
            "A scan-heavy job on 160 cores is limited by how fast memory "
            "can be read. Twelve DIMMs, and not one more."
        ),
        narrative=[
            L(
                novice=(
                    "This server sweeps through large tables of data with "
                    "every core at once. Each core is fast. What they all "
                    "wait for is data arriving from memory, and all 160 of "
                    "them share the same twelve channels. For this job the "
                    "amount that can move each second is the limit."
                ),
                standard=(
                    "A columnar scan on 160 cores is bound by memory "
                    "bandwidth: the cores can consume data faster than "
                    "twelve channels deliver it. Its working set fits in "
                    f"{_gb(_ONE_64.capacity_gb)}."
                ),
                expert="Scan workload, bandwidth-bound; working set fits at 1DPC.",
            ),
            L(
                novice=(
                    f"So this build stops at twelve sticks, one on every "
                    f"channel: {_gb(_ONE_64.capacity_gb)} at the best speed. "
                    f"Adding twelve more would double the memory the job "
                    f"does not need and slow down the thing it is waiting "
                    f"for. Six sticks would be worse in the other "
                    f"direction: half the channels would carry nothing, and "
                    f"only {_SIX_64.bandwidth_gbps} gigabytes could move "
                    f"each second."
                ),
                standard=(
                    f"Twelve 64 GB RDIMMs at one per channel: every channel "
                    f"at 5,200 MT/s, a {_ONE_64.bandwidth_gbps} GB/s "
                    f"ceiling. Filling the second slots would cut that to "
                    f"{_TWO_64.bandwidth_gbps} GB/s for capacity the job "
                    f"does not use, and a six-DIMM build would leave half "
                    f"the channels empty at {_SIX_64.bandwidth_gbps} GB/s."
                ),
                expert=(
                    f"12 x 64 GB, 1DPC: {_ONE_64.bandwidth_gbps} GB/s. 2DPC "
                    f"gives {_TWO_64.bandwidth_gbps}; six DIMMs {_SIX_64.bandwidth_gbps}."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="memory-modules", option_id="rdimm-64", qty=12,
                        rationale="One per channel covers the working set."),
            UseCaseItem(category_id="population", option_id="dimms-12", qty=1,
                        rationale="Every channel populated at the highest speed: the bandwidth peak."),
            UseCaseItem(category_id="processor", option_id="epyc-9845", qty=1,
                        rationale="160 cores share twelve channels, so none can be left empty or slowed."),
        ],
        outcomes=[
            Stat(label="Memory", value=_gb(_ONE_64.capacity_gb)),
            Stat(label="Bus speed", value=f"{_ONE_64.bus_mts:,} MT/s"),
            Stat(label="Bandwidth ceiling", value=f"{_ONE_64.bandwidth_gbps} GB/s"),
            Stat(label="Slots left empty", value=f"{SLOTS_TOTAL - CHANNEL_COUNT} of {SLOTS_TOTAL}, on purpose"),
        ],
    ),
    UseCase(
        id="capacity-and-speed",
        title="An in-memory database that needs both",
        summary=(
            "The data set needs 1.5 TB and the queries are bandwidth-hungry. "
            "Twelve larger DIMMs reach the capacity without the slower bus."
        ),
        narrative=[
            L(
                novice=(
                    "This database keeps all its data in memory and needs "
                    f"{_gb(_ONE_128.capacity_gb)} of it. It also reads that "
                    "data hard, so it cares how much can move each second. "
                    "It wants the capacity of the full board and the speed "
                    "of the half-full one."
                ),
                standard=(
                    f"The database needs {_gb(_ONE_128.capacity_gb)} "
                    "resident and is sensitive to memory bandwidth. With "
                    "64 GB modules that capacity takes all 24 slots and "
                    "the 4,000 MT/s bus."
                ),
                expert=f"{_gb(_ONE_128.capacity_gb)} resident, bandwidth-sensitive.",
            ),
            L(
                novice=(
                    "The answer is fewer, bigger sticks: twelve sticks of "
                    "128 gigabytes, one on every channel. Same memory as "
                    "24 smaller sticks, and every channel runs at its best "
                    "speed. There are costs. Bigger sticks cost more for "
                    "each gigabyte, which this twin does not price. Dell "
                    "asks for its stronger fans with them. And if the data "
                    "grows, the next step is the second slots after all."
                ),
                standard=(
                    f"Twelve 128 GB RDIMMs at one per channel hold the same "
                    f"{_gb(_ONE_128.capacity_gb)} at 5,200 MT/s, a "
                    f"{_ONE_128.bandwidth_gbps} GB/s ceiling. Dell's thermal "
                    "matrix lists the high-performance silver fan for "
                    "128 GB modules in every configuration. Price per "
                    "gigabyte is not modelled. Twelve slots stay free, and "
                    "using them later means accepting the slower bus. This "
                    "is the trace's last step."
                ),
                expert=(
                    f"12 x 128 GB, 1DPC: {_gb(_ONE_128.capacity_gb)}, "
                    f"{_ONE_128.bandwidth_gbps} GB/s; HPR Silver fans."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="memory-modules", option_id="rdimm-128", qty=12,
                        rationale="Twice the size, so twelve reach what twenty-four 64 GB modules hold."),
            UseCaseItem(category_id="population", option_id="dimms-12", qty=1,
                        rationale="One per channel keeps the bus at 5,200 MT/s."),
            UseCaseItem(category_id="cooling", option_id="fans-hpr-silver", qty=4,
                        rationale="Dell's thermal matrix asks for this fan with 128 GB RDIMMs."),
            UseCaseItem(category_id="processor", option_id="epyc-9575f", qty=1,
                        rationale="Fewer, faster cores, each with a larger share of the twelve channels."),
        ],
        outcomes=[
            Stat(label="Memory", value=_gb(_ONE_128.capacity_gb)),
            Stat(label="Bus speed", value=f"{_ONE_128.bus_mts:,} MT/s"),
            Stat(label="Bandwidth ceiling", value=f"{_ONE_128.bandwidth_gbps} GB/s"),
            Stat(label="The same capacity at 24 x 64 GB", value=f"{_TWO_64.bandwidth_gbps} GB/s"),
        ],
    ),
    UseCase(
        id="vm-host-256-more",
        title="The VM host that needed 256 GB more",
        summary=(
            "A host with 768 GB has run out. Four more modules solve it and "
            "cost bandwidth; twelve new ones keep the speed."
        ),
        narrative=[
            L(
                novice=(
                    "This server has twelve memory sticks of 64 gigabytes, "
                    "768 gigabytes in all, and every bit of it is handed out "
                    "to virtual machines. The team needs 256 gigabytes more. "
                    "The cheapest looking move is to add four sticks of the "
                    "same kind into empty slots."
                ),
                standard=(
                    "A virtualization host with 12 x 64 GB, 768 GB, has no "
                    "memory left to allocate and needs 256 GB more. Twelve "
                    "slots are free."
                ),
                expert="12 x 64 GB host, needs +256 GB.",
            ),
            L(
                novice=(
                    f"Adding four sticks gives {_gb(_ADD_FOUR.capacity_gb)}. "
                    f"All twelve old sticks stay, though {_ADD_FOUR.moved} of "
                    f"them may have to move to another slot. The cost is "
                    f"speed: the most that can move falls from {_PEAK} to "
                    f"{_ADD_FOUR.bandwidth_gbps} gigabytes a second. Twelve "
                    f"new sticks of 96 gigabytes would keep the speed and "
                    f"give {_gb(_SWAP_96.capacity_gb)}, but all twelve old "
                    f"sticks come out. These machines were waiting for "
                    f"memory to hold things, not to move them, so the team "
                    f"adds four."
                ),
                standard=(
                    f"Adding 4 x 64 GB keeps all twelve, moves "
                    f"{_ADD_FOUR.moved} of them in this twin's layout, and "
                    f"gives {_gb(_ADD_FOUR.capacity_gb)} at "
                    f"{_ADD_FOUR.bandwidth_gbps} GB/s, down from {_PEAK}. "
                    f"Replacing with 12 x 96 GB holds "
                    f"{_gb(_SWAP_96.capacity_gb)} at "
                    f"{_SWAP_96.bandwidth_gbps} GB/s, pulls all twelve and "
                    f"needs the high-performance silver fans. The host is "
                    f"short of capacity, not bandwidth, so it adds four."
                ),
                expert=(
                    f"+4 x 64: {_gb(_ADD_FOUR.capacity_gb)}, "
                    f"{_ADD_FOUR.bandwidth_gbps} GB/s, {_ADD_FOUR.moved} moved. "
                    f"12 x 96: {_SWAP_96.bandwidth_gbps} GB/s, 12 pulled, HPR fans."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="memory-modules", option_id="rdimm-64", qty=16,
                        rationale="Twelve already fitted and four bought of the same module, since Dell supports no mixing."),
            UseCaseItem(category_id="population", option_id="dimms-16", qty=1,
                        rationale="The smallest allowed count of this module that reaches 1,024 GB."),
        ],
        outcomes=[
            Stat(label="Memory", value=_gb(_ADD_FOUR.capacity_gb)),
            Stat(label="Modules bought", value=str(_ADD_FOUR.bought)),
            Stat(label="Bandwidth ceiling", value=f"{_ADD_FOUR.bandwidth_gbps} GB/s, from {_PEAK}"),
            Stat(label="Instead, 12 x 96 GB", value=f"{_SWAP_96.bandwidth_gbps} GB/s, 12 pulled"),
        ],
    ),
]
