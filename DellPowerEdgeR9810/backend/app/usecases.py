"""Use cases for the PowerEdge R9810 twin: build sheets whose category and
option ids must resolve against the catalog (enforced in
``tests/test_catalog.py``). Product facts come from the sources in
``anatomy.py``. The R9810 is announced and not on sale, so there are no
reported deployments: every scenario, quantity and outcome here is
representative, and the outcomes are arithmetic on stated maxima, not
measurements."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="database-on-one-node",
        title="A transactional database that stops caring about NUMA",
        summary=(
            "The workload the trace models: many threads, one large shared "
            "buffer pool. Representative, not a reported deployment."
        ),
        narrative=[
            (
                "A transactional database keeps most of its data in one "
                "large in-memory structure, the buffer pool, that every "
                "worker thread reads and writes. On a two-socket server "
                "that pool cannot be near everyone. Wherever its pages "
                "land, about half of them are on the other socket from any "
                "given thread. Database administrators respond with "
                "settings: interleave the pool across nodes so the cost is "
                "at least even, bind the instance to one socket and waste "
                "the other, or run two instances and split the data."
            ),
            (
                "On a one-socket server none of those settings applies. "
                "The trace shows it with a placement model: 160 threads, "
                "70% of accesses to shared data, and a count of accesses "
                "that cross a socket boundary. It is zero here and 35% on "
                "a two-socket machine of equal size, rising to 41% once "
                "the scheduler has moved threads about. Those percentages "
                "are the model's, for an illustrative mix."
            ),
            (
                "The limits are real. The database's licence almost "
                "certainly counts cores, so 192 cores cost what they cost. "
                "The server cannot take a second processor when the "
                "database outgrows it. And the R9810 is announced for "
                "2027, so the sizing below is a sketch against Dell's "
                "stated maxima."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="r9810-1s", qty=2,
                rationale="A primary and a standby replica.",
            ),
            UseCaseItem(
                category_id="processor", option_id="diamond-rapids", qty=2,
                rationale="One per server; there is no second socket to fill.",
            ),
            UseCaseItem(
                category_id="memory", option_id="all-channels", qty=2,
                rationale="Every channel populated so the buffer pool gets full bandwidth.",
            ),
            UseCaseItem(
                category_id="topology", option_id="single-node", qty=2,
                rationale="One node: no interleave or binding policy to choose.",
            ),
            UseCaseItem(
                category_id="licensing", option_id="per-core", qty=2,
                rationale="Databases count cores; one socket does not change the bill.",
            ),
            UseCaseItem(
                category_id="boot", option_id="boot-module", qty=2,
                rationale="The operating system on its own mirror.",
            ),
        ],
        outcomes=[
            Stat(label="Cross-socket accesses", value="0 (computed by the twin's model)"),
            Stat(label="Same workload on two sockets", value="35%, then 41% after migration (illustrative mix)"),
            Stat(label="NUMA placement settings to manage", value="None with sub-NUMA clustering off"),
            Stat(label="Status", value="Representative; server available 2027 per Dell"),
        ],
    ),
    UseCase(
        id="virtualization-licence-arithmetic",
        title="Virtualization hosts, and what one socket does to the bill",
        summary=(
            "Consolidating two-socket hosts onto one-socket ones, with the "
            "licence arithmetic done honestly. Representative."
        ),
        narrative=[
            (
                "A hypervisor on a two-socket host has to decide, for "
                "every virtual machine, which node its virtual processors "
                "and its memory go on. Small machines fit inside one node "
                "and are kept there. A machine wider than one socket "
                "spans both, and the hypervisor has to show it a virtual "
                "NUMA layout so the guest can make its own placement "
                "decisions. On a one-socket host of up to 192 cores, a "
                "virtual machine can be as wide as the host and still sit "
                "on one node."
            ),
            (
                "The saving people expect from one socket is licensing, "
                "and here care is needed. Dell's announcement does say "
                "single-socket servers reduce licensing costs, but it "
                "says so about the R8815 and R6815, its 1U AMD models, "
                "and not about the R9810. Where a licence counts sockets, "
                "eight one-socket hosts count eight where eight "
                "two-socket hosts count sixteen. Where it counts cores, "
                "as most hypervisor licences now do, the count is cores "
                "times hosts and the socket count does not enter."
            ),
            (
                "What one socket does give the virtualization team is "
                "fewer things to get wrong: no wide virtual machines "
                "straddling nodes, no network card on the far socket. "
                "What it takes away is headroom per host, since a "
                "two-socket server of the same generation holds twice "
                "the cores and memory."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="r9810-1s", qty=8,
                rationale="Eight hosts in one cluster.",
            ),
            UseCaseItem(
                category_id="processor", option_id="diamond-rapids", qty=8,
                rationale="One per host.",
            ),
            UseCaseItem(
                category_id="memory", option_id="all-channels", qty=8,
                rationale="All sixteen channels on every host.",
            ),
            UseCaseItem(
                category_id="networking", option_id="ocp-nic", qty=8,
                rationale="The card is local to every core; no affinity tuning.",
            ),
            UseCaseItem(
                category_id="licensing", option_id="per-socket", qty=8,
                rationale="Where terms count sockets: 8 against 16 for two-socket hosts.",
            ),
            UseCaseItem(
                category_id="licensing", option_id="per-core", qty=8,
                rationale="Where terms count cores: unchanged by the socket count.",
            ),
            UseCaseItem(
                category_id="management", option_id="idrac", qty=8,
                rationale="Remote management on every host.",
            ),
        ],
        outcomes=[
            Stat(label="Per-socket licences, 8 hosts", value="8, against 16 on two-socket hosts"),
            Stat(label="Per-core licences, 8 hosts", value="Up to 1,536 cores either way (8 x 192)"),
            Stat(label="Widest VM on one NUMA node", value="The whole host, with sub-NUMA clustering off"),
            Stat(label="Status", value="Representative; Dell's licensing claim is for other models"),
        ],
    ),
    UseCase(
        id="memory-bandwidth-per-core",
        title="Work that is limited by memory bandwidth",
        summary=(
            "Analytics and CPU inference that wait on memory, sized by "
            "arithmetic on the stated maxima. Representative."
        ),
        narrative=[
            (
                "Some workloads are limited less by how fast cores "
                "compute than by how fast memory can feed them: scans "
                "over large in-memory tables, graph analytics, inference "
                "on a processor. For these the useful number is memory "
                "bandwidth per core. The GPU twin in this collection "
                "calls the same condition memory-bound and draws it as a "
                "roofline."
            ),
            (
                "The stated figures allow a rough comparison. The R9810 "
                "has sixteen channels at up to 12,800 MT/s feeding up to "
                "192 cores. An R770 socket has eight channels at up to "
                "6,400 MT/s feeding up to 86 P-cores. Channels times "
                "transfer rate, divided by cores, comes to about 1,067 "
                "per core here against about 595 there, roughly 1.8 "
                "times. Transfer rate is a proxy for bandwidth and "
                "maxima are not a benchmark, so this is an indication of "
                "direction, not a result."
            ),
            (
                "One socket adds a second effect for this kind of work. "
                "All sixteen channels serve every core. On two sockets a "
                "thread is served at full speed only by its own "
                "socket's eight, and data on the other side arrives "
                "over the link. Dell's own phrase for the generation is "
                "double the memory bandwidth; nothing has been measured "
                "by anyone outside Dell."
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="r9810-1s", qty=4,
                rationale="Four analytics nodes.",
            ),
            UseCaseItem(
                category_id="processor", option_id="diamond-rapids", qty=4,
                rationale="One per node.",
            ),
            UseCaseItem(
                category_id="memory", option_id="all-channels", qty=4,
                rationale="Bandwidth is the point: no channel left empty.",
            ),
            UseCaseItem(
                category_id="topology", option_id="single-node", qty=4,
                rationale="One pool of memory served by all sixteen channels.",
            ),
            UseCaseItem(
                category_id="cooling", option_id="air-cooled", qty=4,
                rationale="Stand-in; the R9810's cooling is unpublished.",
            ),
            UseCaseItem(
                category_id="storage", option_id="front-drives", qty=4,
                rationale="Local scratch for data being loaded.",
            ),
        ],
        outcomes=[
            Stat(label="Channels x MT/s per core", value="About 1,067, against about 595 for an R770 socket (arithmetic on maxima)"),
            Stat(label="Channels local to every core", value="16 of 16"),
            Stat(label="Measured results", value="None: the server is not available until 2027"),
        ],
    ),
]
