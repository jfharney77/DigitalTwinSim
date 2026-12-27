"""Use cases for the PowerEdge R960 twin: build sheets whose category and
option ids must resolve against the catalog (enforced in
``tests/test_catalog.py``). Product facts come from the sources in
``anatomy.py``; the deployments, quantities and outcomes are representative,
not reported customer builds. Latency and bandwidth figures are the twin's
illustrative model and are labelled where they appear. No price is quoted:
Dell sells the server through its sales team."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="in-memory-database",
        title="A 12 TB in-memory database on one server",
        summary=(
            "The build the trace follows: every slot filled, and the "
            "database told where its data lives."
        ),
        narrative=[
            L(
                standard=(
                    "A company's transactional and reporting database has "
                    "grown to 12 TB and runs entirely in memory. The "
                    "vendor supports it on one server or on a cluster, and "
                    "the cluster means re-partitioning the application. A "
                    "two-socket server of the same processor generation "
                    "tops out at 8 TB by Intel's 4 TB per processor, so "
                    "the database fits only with four sockets."
                ),
                novice=(
                    "A company has a database that keeps all its data in "
                    "memory so that it answers quickly. The data has grown "
                    "to 12 terabytes. Splitting it across several servers "
                    "would mean rewriting the programs that use it. A "
                    "server with two processors of this kind holds at most "
                    "8 terabytes, 4 for each processor. So the only single "
                    "server that fits it is one with four processors."
                ),
                expert=(
                    "12 TB in-memory database, scale-up only. 2S tops out "
                    "at 8 TB (Intel: 4 TB per processor), so 4S."
                ),
            ),
            L(
                standard=(
                    "The build fills all 64 slots with 256 GB RDIMMs for "
                    "16 TB, which runs the memory at 4400 MT/s and leaves "
                    "4 TB above the database. The part that is not on the "
                    "build sheet is placement. Left interleaved, three "
                    "accesses in four cross a socket link; partitioned by "
                    "NUMA node, one in ten does. In the twin's "
                    "illustrative model that is 1.525 against 1.07 times "
                    "the local latency, on identical hardware. The trace "
                    "is this build, run both ways."
                ),
                novice=(
                    "The build fills every memory slot, giving 16 "
                    "terabytes: the database's 12 and 4 to spare. The "
                    "part nobody sees on the order form is where the "
                    "database puts its data. Spread evenly, three reads in "
                    "four have to reach across to another processor. Kept "
                    "beside the cores that use it, only one in ten does. "
                    "In this twin's example the first way makes an "
                    "average read take about one and a half times as long "
                    "as the second. The hardware is exactly the same."
                ),
                expert=(
                    "64 x 256 GB, 2DPC, 4400 MT/s, 4 TB headroom. "
                    "Interleaved 1.525 x versus NUMA-aware 1.07 x local "
                    "(illustrative), same hardware."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="r960", qty=1,
                rationale="Four sockets' worth of DIMM slots in one chassis.",
            ),
            UseCaseItem(
                category_id="processors", option_id="four-processors", qty=1,
                rationale="All 64 slots are reachable only with all four processors fitted.",
            ),
            UseCaseItem(
                category_id="memory", option_id="rdimm-64", qty=1,
                rationale="12 TB of data needs more than the 8 TB a one-per-channel build holds.",
            ),
            UseCaseItem(
                category_id="storage", option_id="nvme-24", qty=1,
                rationale="Data files and the log; the read rate sets the restart time.",
            ),
            UseCaseItem(
                category_id="storage", option_id="boss", qty=1,
                rationale="Keeps the operating system off the data drives.",
            ),
            UseCaseItem(
                category_id="placement", option_id="numa-aware", qty=1,
                rationale="Nine accesses in ten stay on the thread's own socket.",
            ),
            UseCaseItem(
                category_id="management", option_id="idrac", qty=1,
                rationale="Names the slot when one of 64 DIMMs faults.",
            ),
        ],
        outcomes=[
            Stat(label="Memory", value="16 TB installed, 12 TB used"),
            Stat(label="Local accesses", value="90% NUMA-aware, 25% interleaved"),
            Stat(label="Average latency", value="1.07 x local against 1.525 x (illustrative)"),
            Stat(label="Bandwidth per socket", value="281.6 GB/s against 160 GB/s (illustrative link capacity)"),
        ],
    ),
    UseCase(
        id="speed-over-capacity",
        title="An analytics host that picks memory speed over capacity",
        summary=(
            "Half the slots filled on purpose: one DIMM per channel for "
            "4800 MT/s, and placement still decides the result."
        ),
        narrative=[
            (
                "A team runs scans over a 6 TB column store. The data fits "
                "in half the slots, and half the slots is also the faster "
                "build: one DIMM per channel runs at 4800 MT/s where two "
                "run at 4400. The channel bus rate per socket goes from "
                "281.6 to 307.2 GB/s, about 9% more, and a scan is the "
                "kind of work that uses it."
            ),
            (
                "The 9% is real only if the scans are local. In the twin's "
                "illustrative model an interleaved workload is held to 160 "
                "GB/s per socket by the links between sockets, whichever "
                "DIMM speed is fitted. The order of decisions is placement "
                "first and DIMM count second. This build is not the one "
                "the trace plays; the trace uses all 64 slots."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="r960", qty=1,
                rationale="Four sockets for 240 cores of scan threads.",
            ),
            UseCaseItem(
                category_id="processors", option_id="four-processors", qty=1,
                rationale="Each processor brings eight more memory channels.",
            ),
            UseCaseItem(
                category_id="memory", option_id="rdimm-32", qty=1,
                rationale="One DIMM per channel runs at 4800 MT/s.",
            ),
            UseCaseItem(
                category_id="storage", option_id="e3s-16", qty=1,
                rationale="Gen5 NVMe to reload the column store.",
            ),
            UseCaseItem(
                category_id="placement", option_id="numa-aware", qty=1,
                rationale="Without it the links, not the channels, set the bandwidth.",
            ),
            UseCaseItem(
                category_id="cooling", option_id="air", qty=1,
                rationale="The default; Dell's thermal matrix decides the fan count.",
            ),
        ],
        outcomes=[
            Stat(label="Memory", value="8 TB installed at 4800 MT/s"),
            Stat(label="Channel bus rate", value="307.2 GB/s per socket (derived)"),
            Stat(label="If interleaved", value="160 GB/s per socket (illustrative link capacity)"),
        ],
    ),
]
