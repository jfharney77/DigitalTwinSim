"""Use cases for the PowerEdge R9810 twin: build sheets whose category and
option ids must resolve against the catalog (enforced in
``tests/test_catalog.py``). Product facts come from the sources in
``anatomy.py``. The R9810 is announced and not on sale, so there are no
reported deployments: every scenario, quantity and outcome here is
representative, and the outcomes are arithmetic on stated maxima, not
measurements."""

from __future__ import annotations

from .leveling import L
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
            L(
                standard=(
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
                novice=(
                    "A transactional database is the kind that records sales, "
                    "bookings and payments. It keeps most of its data in one large "
                    "area of memory called the buffer pool, and every one of its "
                    "worker threads reads from that pool and writes to it. On a "
                    "server with two sockets, each processor has its own memory, so "
                    "the pool cannot be close to every thread. Wherever a piece of "
                    "the pool ends up, about half of the pool is on the far socket "
                    "from any one thread. Database administrators deal with this "
                    "through settings. They can spread the pool evenly over both "
                    "sockets, so that at least the cost is the same for everyone. "
                    "They can tie the database to one socket and leave the other "
                    "unused. Or they can run two copies of the database and divide "
                    "the data between them."
                ),
                expert=(
                    "The buffer pool is read and written by every worker thread. On "
                    "2S about half its pages are remote from any given thread, so "
                    "DBAs interleave across nodes, bind to one socket and waste the "
                    "other, or run two instances and split the data."
                ),
            ),
            L(
                standard=(
                    "On a one-socket server none of those settings applies. "
                    "The trace shows it with a placement model: 160 threads, "
                    "70% of accesses to shared data, and a count of accesses "
                    "that cross a socket boundary. It is zero here and 35% on "
                    "a two-socket machine of equal size, rising to 41% once "
                    "the scheduler has moved threads about. Those percentages "
                    "are the model's, for an illustrative mix."
                ),
                novice=(
                    "On a server with one socket, none of those settings is needed. "
                    "The trace shows this with a simple model of where threads and "
                    "data sit. It has 160 threads, and 70% of the times they touch "
                    "memory they are touching data that all of them share. The "
                    "model counts how often a thread has to reach across to another "
                    "socket. Here the count is zero. On a two-socket machine of the "
                    "same size it is 35%, and it rises to 41% after the operating "
                    "system has moved threads from one processor to the other. "
                    "These percentages come from the model and from one made-up mix "
                    "of work. They are not measurements."
                ),
                expert=(
                    "On 1S none of those settings applies. The placement model: 160 "
                    "threads, 70% of accesses to shared data, cross-socket accesses "
                    "counted. Zero here; 35% on an equal 2S machine, 41% after "
                    "migration. The model's figures, for an illustrative mix."
                ),
            ),
            L(
                standard=(
                    "The limits are real. The database's licence almost "
                    "certainly counts cores, so 192 cores cost what they cost. "
                    "The server cannot take a second processor when the "
                    "database outgrows it. And the R9810 is announced for "
                    "2027, so the sizing below is a sketch against Dell's "
                    "stated maxima."
                ),
                novice=(
                    "There are real limits. The database is almost certainly "
                    "licensed by the number of cores, so 192 cores cost the same "
                    "however they are packaged. The server has no room for a second "
                    "processor if the database grows beyond what one can do. And "
                    "Dell has announced the R9810 for 2027, so the sizing below is "
                    "a sketch based on the largest figures Dell has stated. It is "
                    "not a build anyone can order."
                ),
                expert=(
                    "Limits: the licence almost certainly counts cores; no second "
                    "processor when the database outgrows the box; announced for "
                    "2027, so the sizing is a sketch against Dell's stated maxima."
                ),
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
            L(
                standard=(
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
                novice=(
                    "A hypervisor is the software that lets one server run many "
                    "virtual machines, each of which behaves like a separate "
                    "computer. On a host with two sockets, the hypervisor has to "
                    "decide for every virtual machine which processor, and which "
                    "processor's memory, it will use. A small virtual machine fits "
                    "inside one socket's share and is kept there. A virtual machine "
                    "that needs more cores than one socket has must be spread over "
                    "both. The hypervisor then has to describe that split layout to "
                    "the virtual machine, so the software inside can decide for "
                    "itself where to keep its data. On a host with one socket and "
                    "up to 192 cores, a virtual machine can be as large as the "
                    "whole host and still sit in one place."
                ),
                expert=(
                    "On a 2S host the hypervisor places each VM's vCPUs and memory "
                    "on a node; a VM wider than a socket spans both and needs a "
                    "virtual NUMA layout. On a 1S host of up to 192 cores a VM can "
                    "be as wide as the host on one node."
                ),
            ),
            L(
                standard=(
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
                novice=(
                    "The saving people expect from a single socket is in software "
                    "licences, and this needs care. Dell's announcement does say "
                    "that single-socket servers reduce licensing costs. But it says "
                    "so about the R8815 and R6815, which are its 1U models with AMD "
                    "processors. It does not say so about the R9810. Where a "
                    "licence is priced by the socket, eight hosts with one socket "
                    "each count as eight, and eight hosts with two sockets each "
                    "count as sixteen. Where a licence is priced by the core, as "
                    "most hypervisor licences are now, the count is the number of "
                    "cores multiplied by the number of hosts. The number of sockets "
                    "makes no difference to it."
                ),
                expert=(
                    "Dell's licensing-cost claim is made for the R8815 and R6815 "
                    "(1U AMD), not the R9810. Per-socket terms: eight 1S hosts "
                    "count 8 against 16 for 2S. Per-core terms, now the norm for "
                    "hypervisors: cores times hosts, socket count irrelevant."
                ),
            ),
            L(
                standard=(
                    "What one socket does give the virtualization team is "
                    "fewer things to get wrong: no wide virtual machines "
                    "straddling nodes, no network card on the far socket. "
                    "What it takes away is headroom per host, since a "
                    "two-socket server of the same generation holds twice "
                    "the cores and memory."
                ),
                novice=(
                    "What a single socket does give the team that runs the virtual "
                    "machines is fewer ways to make a mistake. No large virtual "
                    "machine is stretched across two processors. No network card is "
                    "wired to the processor on the far side. What it takes away is "
                    "spare capacity in each host. A two-socket server of the same "
                    "generation holds twice as many cores and twice as much memory."
                ),
                expert=(
                    "One socket removes failure modes: no wide VMs straddling "
                    "nodes, no NIC on the far socket. It costs headroom per host: a "
                    "same-generation 2S server holds twice the cores and memory."
                ),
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
            L(
                standard=(
                    "Some workloads are limited less by how fast cores "
                    "compute than by how fast memory can feed them: scans "
                    "over large in-memory tables, graph analytics, inference "
                    "on a processor. For these the useful number is memory "
                    "bandwidth per core. The GPU twin in this collection "
                    "calls the same condition memory-bound and draws it as a "
                    "roofline."
                ),
                novice=(
                    "Some kinds of work are held back less by how fast the cores "
                    "can calculate than by how fast memory can supply them with "
                    "data. Examples are searching through very large tables held in "
                    "memory, analysing networks of connected data, and running AI "
                    "models on an ordinary processor instead of a graphics chip. "
                    "For these, the useful number is memory bandwidth per core: how "
                    "much data each core can be sent every second. The GPU twin in "
                    "this collection calls the same situation memory-bound and "
                    "draws it as a chart called a roofline."
                ),
                expert=(
                    "Scans over large in-memory tables, graph analytics and CPU "
                    "inference wait on memory, so the metric is bandwidth per core. "
                    "The GPU twin calls this memory-bound and draws it as a "
                    "roofline."
                ),
            ),
            L(
                standard=(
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
                novice=(
                    "The published figures allow a rough comparison. The R9810 has "
                    "sixteen memory channels running at up to 12,800 MT/s "
                    "(megatransfers per second), and they feed up to 192 cores. One "
                    "socket of an R770 has eight channels at up to 6,400 MT/s "
                    "feeding up to 86 P-cores. Multiply the channels by the speed "
                    "and divide by the cores. That gives about 1,067 for each core "
                    "here against about 595 there, which is roughly 1.8 times as "
                    "much. Be careful with this. Transfer rate is only a stand-in "
                    "for bandwidth, and these are the highest figures stated, not "
                    "the result of a test. The sum shows which way the difference "
                    "points and nothing more."
                ),
                expert=(
                    "R9810: 16 channels at up to 12,800 MT/s over up to 192 cores. "
                    "R770 socket: 8 at up to 6,400 MT/s over up to 86 P-cores. "
                    "Channels x rate / cores: about 1,067 against about 595, "
                    "roughly 1.8x. A proxy on maxima, not a benchmark."
                ),
            ),
            L(
                standard=(
                    "One socket adds a second effect for this kind of work. "
                    "All sixteen channels serve every core. On two sockets a "
                    "thread is served at full speed only by its own "
                    "socket's eight, and data on the other side arrives "
                    "over the link. Dell's own phrase for the generation is "
                    "double the memory bandwidth; nothing has been measured "
                    "by anyone outside Dell."
                ),
                novice=(
                    "A single socket helps this kind of work in a second way. All "
                    "sixteen channels serve every core. In a server with two "
                    "sockets, a thread gets full speed only from the eight channels "
                    "that belong to its own processor. Data held on the other side "
                    "has to arrive over the link between the two. Dell's own phrase "
                    "for this generation is double the memory bandwidth. Nobody "
                    "outside Dell has measured anything yet."
                ),
                expert=(
                    "All sixteen channels serve every core; on 2S a thread gets "
                    "full speed from its own socket's eight and the rest arrives "
                    "over the link. 'Double the memory bandwidth' is Dell's phrase; "
                    "nothing is independently measured."
                ),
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
