"""Three builds an R6615 is considered for, as data. Representative, not Dell
customer accounts; every outcome is read from the engine."""

from __future__ import annotations

from .engine import judge
from .leveling import L
from .models import BoardRequest, Stat, UseCase, UseCaseItem

BUILDS: dict[str, BoardRequest] = {
    "bandwidth-first": BoardRequest(dimms=12, dimm_gb=16, cpu="9174F"),
    "cache-in-memory": BoardRequest(dimms=12, dimm_gb=256, cpu="9654"),
    "grows-next-year": BoardRequest(dimms=6, dimm_gb=128, cpu="9224"),
}


def _outcomes(case_id: str) -> list[Stat]:
    v = judge(BUILDS[case_id])
    return [
        Stat(label="Capacity", value=f"{v.capacity_gb:,} GB"),
        Stat(label="Bandwidth ceiling", value=f"{v.ceiling_gbs:g} GB/s (arithmetic, not measured)"),
        Stat(label="Per core", value=f"{v.per_core_gbs:g} GB/s on {v.cores} cores"),
        Stat(label="Read it all once", value=f"{v.sweep_seconds:g} s at the ceiling"),
        Stat(label="To double it", value=v.growth.text),
    ]


USE_CASES: list[UseCase] = [
    UseCase(
        id="bandwidth-first", title="Simulation that needs speed, not space",
        summary=L(
            novice="A small calculation that reads memory constantly. Twelve small sticks give it full speed for the least memory.",
            standard="A bandwidth-bound solver with a small data set: 12 x 16 GB and 16 fast cores.",
            expert="12 x 16, 9174F: 28.8 GB/s per core.",
        ),
        narrative=[
            L(
                novice="An engineering team runs simulations whose data fits in about 100 GB. Their program spends its time waiting for memory.",
                standard="The working set is about 100 GB, and the solver waits on memory bandwidth.",
                expert="~100 GB working set, bandwidth bound.",
            ),
            L(
                novice="Fewer, bigger sticks would hold the same data and leave memory paths idle. Twelve of the smallest stick use every path.",
                standard="Two 128 GB modules would hold the data on two channels. Twelve 16 GB modules hold it on twelve, at six times the ceiling.",
                expert="12 channels over 2: 6x the ceiling.",
            ),
        ],
        config=[
            UseCaseItem(category_id="memory", option_id="16", qty=12, rationale="Every channel used, at the smallest size."),
            UseCaseItem(category_id="processor", option_id="9174F", qty=1, rationale="Few cores, so each gets the largest share."),
            UseCaseItem(category_id="cooling", option_id="hs-v2", qty=1, rationale="320 W is over the smaller heat sink's 240 W."),
        ],
        outcomes=_outcomes("bandwidth-first"), build=BUILDS["bandwidth-first"],
    ),
    UseCase(
        id="cache-in-memory", title="A 3 TB cache in one slim server",
        summary=L(
            novice="A huge store of data kept in memory. The server holds 3 TB, and reads it no faster than it would read 192 GB.",
            standard="An in-memory cache at Dell's 3 TB maximum: sixteen times the capacity, the same ceiling.",
            expert="12 x 256, 9654: 3 TB at 460.8 GB/s.",
        ),
        narrative=[
            L(
                novice="A web company wants its whole product catalogue in memory, in as little rack space as possible.",
                standard="The goal is capacity per rack unit, and each request touches little of the data.",
                expert="Capacity per U; sparse access.",
            ),
            L(
                novice="That works well for looking up one item at a time. Scanning everything takes almost seven seconds at best, so nightly scans need planning.",
                standard="Point lookups never notice the ceiling. A full scan does: at least 6.67 seconds. This board is also at the server's maximum, so the next step is a second server.",
                expert="Scans cost 6.67 s minimum; no growth left.",
            ),
        ],
        config=[
            UseCaseItem(category_id="memory", option_id="256", qty=12, rationale="The only way to 3 TB here."),
            UseCaseItem(category_id="processor", option_id="9654", qty=1, rationale="Cores for request handling, not scanning."),
            UseCaseItem(category_id="power", option_id="800x2", qty=1, rationale="A pair, so one failure does not empty the cache."),
        ],
        outcomes=_outcomes("cache-in-memory"), build=BUILDS["cache-in-memory"],
    ),
    UseCase(
        id="grows-next-year", title="A host that will double next year",
        summary=L(
            novice="A server that will need twice the memory in a year. Half the slots are left empty on purpose, and memory is slower until they are filled.",
            standard="6 x 128 GB now and six more later: nothing is replaced, at half the ceiling until then.",
            expert="6 x 128 now, +6 later.",
        ),
        narrative=[
            L(
                novice="A company runs virtual machines on this server and expects twice as many next year.",
                standard="A virtualisation host starts at 768 GB and is budgeted to reach 1,536 GB.",
                expert="VM host, 768 GB to 1.5 TB.",
            ),
            L(
                novice="Filling all twelve slots today would be faster, and next year every stick would be thrown away. Their machines use little memory speed, so they accept the slower year.",
                standard="Twelve 64 GB modules would run at twice the ceiling today and be discarded next year. These machines are not limited by bandwidth, so the idle channels are the cheaper loss.",
                expert="Idle channels over 12 discarded RDIMMs.",
            ),
        ],
        config=[
            UseCaseItem(category_id="memory", option_id="128", qty=6, rationale="Leaves six slots to grow into."),
            UseCaseItem(category_id="processor", option_id="9224", qty=1, rationale="The page's selected processor."),
            UseCaseItem(category_id="cooling", option_id="hs", qty=1, rationale="200 W is within the smaller heat sink's limit."),
        ],
        outcomes=_outcomes("grows-next-year"), build=BUILDS["grows-next-year"],
    ),
]
