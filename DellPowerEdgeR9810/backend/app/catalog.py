"""Component catalog for the PowerEdge R9810 twin: backend data, not frontend
code, exactly like the chassis twins. Categories map onto the anatomy's
regions via ``region_ids`` so the UI can light up where an option physically
lives. Copy is written for a technically skilled reader new to the product:
vocabulary (NUMA, sub-NUMA clustering, MT/s, OCP NIC, BOSS, iDRAC) is spelled
out on first use.

The R9810 is announced, not shipping, and Dell has published no option list.
So this catalog is honest about being thin: each entry says what Dell or
Intel has stated, and what is a stand-in from Dell's current servers. Nothing
here is an orderable configuration."""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

_FANS = [f"fan-{i}" for i in range(1, 7)]
_DIMMS = ["dimm-a", "dimm-b", "dimm-c", "dimm-d"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Platform: one socket or two",
        blurb=(
            "The first decision, and the one this twin is about: how many "
            "processor sockets the server has."
        ),
        limits="R9810: 2U, one socket. Announced May 2026; Dell states availability in 2027",
        region_ids=["cpu"],
        options=[
            CatalogOption(
                id="r9810-1s",
                name="PowerEdge R9810 (one socket)",
                summary=(
                    "Dell's high-end single-socket 2U server for Intel's "
                    "Diamond Rapids processor."
                ),
                details=(
                    "Dell's press release describes the R9810 as a "
                    "high-end, single-socket 2U server with double the "
                    "memory bandwidth, more cache and up to 50% more cores "
                    "than the previous generation, 'with PCIe expansion'. "
                    "One socket means one processor package, all memory "
                    "channels on it, and no link to a second package. The "
                    "operating system sees one NUMA (non-uniform memory "
                    "access) node unless a firmware option splits it. "
                    "Nothing else is published: no spec sheet, no "
                    "technical guide, no price."
                ),
            ),
            CatalogOption(
                id="two-socket-alternative",
                name="A two-socket server instead",
                summary=(
                    "Twice the ceiling for cores and memory, and two NUMA "
                    "nodes to manage."
                ),
                details=(
                    "The alternative to one large socket is two. Today "
                    "that is the R770 (see its twin): two Xeon 6 "
                    "processors of up to 86 P-cores each, eight memory "
                    "channels per processor. A footnote in Dell's release "
                    "names an 'R9810/R9820' pair without describing the "
                    "second model, so a two-socket Diamond Rapids server "
                    "is implied and not detailed. Two sockets hold more in "
                    "total. They also mean an inter-socket link, two NUMA "
                    "nodes, and placement decisions for every workload "
                    "larger than one node."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb="One Intel Diamond Rapids processor: the only one the board has room for.",
        limits="Up to 192 cores per Dell's footnote; Intel has described up to 256 for the family",
        region_ids=["cpu"],
        options=[
            CatalogOption(
                id="diamond-rapids",
                name="Intel Diamond Rapids (P-core)",
                summary=(
                    "Intel's next server processor; Dell says it scales to "
                    "192 cores against 128 per socket before."
                ),
                details=(
                    "Dell's release says the R9810 is 'equipped with Intel "
                    "Diamond Rapids P-core CPUs' and that the processor "
                    "scales up to 192 cores where Granite Rapids offered "
                    "128 per socket. Techzine, reporting Intel's Hot Chips "
                    "2026 presentation, gives up to 256 cores, 16 memory "
                    "channels at 12,800 MT/s, 128 lanes of PCIe Gen6 and "
                    "Intel's 18A-P process. The core figures differ; this "
                    "twin uses Dell's for Dell's server. Which processor "
                    "models the R9810 will take, their power draw and "
                    "their prices are unpublished. Press leaks mention "
                    "about 500 W and a 9,324-pin socket; neither is "
                    "confirmed in a source this twin could open."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb=(
            "Sixteen channels on one processor. How many are populated "
            "decides how much bandwidth the cores share."
        ),
        limits="Up to 12,800 MT/s (Dell). Slot count, module type and maximum capacity unpublished",
        region_ids=_DIMMS,
        options=[
            CatalogOption(
                id="all-channels",
                name="All sixteen channels populated",
                summary="One or more modules on every channel: full memory bandwidth.",
                details=(
                    "Memory bandwidth scales with the number of channels "
                    "in use, so the usual rule on any server is to "
                    "populate every channel before adding capacity per "
                    "channel. The trace fits sixteen 64 GB modules for "
                    "1,024 GB, an illustrative build. Dell states memory "
                    "at up to 12,800 MT/s (megatransfers per second), "
                    "double its 17th-generation servers, without naming "
                    "the module type; multiplexed-rank modules are the "
                    "industry's route to that speed, and that Dell uses "
                    "them here is an inference, not a published fact."
                ),
            ),
            CatalogOption(
                id="half-channels",
                name="Eight channels populated",
                summary="Cheaper, and half the bandwidth for the same cores.",
                details=(
                    "A build that fills only half the channels still "
                    "boots and still has one NUMA node, but its cores "
                    "share half the memory bandwidth. With up to 192 cores "
                    "on one package that matters more than it did when a "
                    "socket had a few dozen. This is general memory "
                    "arithmetic, not a Dell configuration rule; Dell has "
                    "published no population guidance for the R9810."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="topology",
        name="NUMA topology",
        blurb=(
            "What the firmware tells the operating system about where "
            "memory is. A firmware setting, not a part."
        ),
        limits="One node by default in this twin; sub-NUMA clustering support on the R9810 is unpublished",
        region_ids=["cpu", *_DIMMS],
        options=[
            CatalogOption(
                id="single-node",
                name="One NUMA node",
                summary="Every core and all the memory in one node; the trace's setting.",
                details=(
                    "With one socket and no further division, the "
                    "firmware describes a single node. The scheduler has "
                    "no NUMA level to balance across, the allocator has "
                    "one pool, and tools that bind workloads to nodes "
                    "have nothing to do. This is the configuration the "
                    "trace models and the one in which cross-socket "
                    "accesses are zero by construction."
                ),
            ),
            CatalogOption(
                id="sub-numa-clustering",
                name="Sub-NUMA clustering",
                summary=(
                    "A firmware option on large Intel processors that "
                    "presents one socket as several nodes."
                ),
                details=(
                    "A processor with many cores and channels is not "
                    "perfectly uniform inside: a core is slightly nearer "
                    "some memory controllers than others. Sub-NUMA "
                    "clustering (SNC) exposes that to the operating "
                    "system as two or more nodes within the package, "
                    "which can help software that is NUMA-aware and "
                    "hinder software that is not. The nodes share a "
                    "package and are not separated by an inter-socket "
                    "link, so the cost of crossing between them is "
                    "smaller than between sockets. Current Xeon servers "
                    "offer it; whether the R9810 does, and with what "
                    "default, is unpublished. The twin's zero is a count "
                    "of socket crossings and would stay zero with SNC "
                    "on, but the claim of one node would not."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="expansion",
        name="PCIe expansion",
        blurb="Card slots at the rear, all wired to the one processor.",
        limits="Dell: 'with PCIe expansion'. Slot count, generation and GPU support unpublished",
        region_ids=["riser-1", "riser-2"],
        options=[
            CatalogOption(
                id="pcie-risers",
                name="PCIe risers",
                summary="Riser boards carrying add-in card slots; two drawn as a stand-in.",
                details=(
                    "Dell's only statement is that the R9810 comes 'with "
                    "PCIe expansion'. Techzine reports Intel describing "
                    "128 lanes of PCIe Gen6 on Diamond Rapids, which is "
                    "the budget a single-socket board has to divide "
                    "between slots, drives and network cards. On a "
                    "two-socket board that budget doubles and so does "
                    "the bookkeeping: each slot belongs to a socket. "
                    "Here every slot belongs to the same one. The two "
                    "risers drawn are illustrative."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="networking",
        name="Networking",
        blurb="The network card: where socket count is felt most often in practice.",
        limits="Unpublished for the R9810; an OCP NIC 3.0 card is drawn as on Dell's current servers",
        region_ids=["ocp-nic"],
        options=[
            CatalogOption(
                id="ocp-nic",
                name="OCP NIC 3.0 card",
                summary="A hot-pluggable network card in the Open Compute Project form factor.",
                details=(
                    "Dell's current PowerEdge servers take their main "
                    "network ports on OCP NIC 3.0 cards, and this twin "
                    "assumes the R9810 does too. On a two-socket server "
                    "a fast network card is the usual reason to learn "
                    "about NUMA: its interrupts and the threads that "
                    "process packets should run on the socket the card "
                    "is wired to, or every packet crosses the "
                    "inter-socket link. On one socket that tuning step "
                    "does not exist."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Drives",
        blurb="The front drive bay.",
        limits="Unpublished: count, form factor and interface are not in any source",
        region_ids=["drive-bay"],
        options=[
            CatalogOption(
                id="front-drives",
                name="Front drive bay",
                summary="A drive bay and backplane, drawn because a 2U server has one.",
                details=(
                    "Nothing is published about the R9810's storage. The "
                    "R770 offers up to 40 E3.S NVMe drives (a slim "
                    "solid-state form factor), and a successor "
                    "generation would be expected to offer something "
                    "similar, but that is expectation. What follows from "
                    "the socket count is that NVMe drives, which attach "
                    "over PCIe, all attach to the same processor."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="boot",
        name="Boot device",
        blurb="Where the operating system lives.",
        limits="Unpublished; a mirrored boot module is drawn as on Dell's current servers",
        region_ids=["boss"],
        options=[
            CatalogOption(
                id="boot-module",
                name="Mirrored boot module",
                summary="Two small solid-state drives in a mirror, separate from the data drives.",
                details=(
                    "Dell's current servers boot from a module it calls "
                    "BOSS (Boot Optimized Storage Solution): two M.2 "
                    "drives in a hardware mirror, reachable from the "
                    "rear. Whether the R9810 carries the same module is "
                    "not stated. The trace boots from it."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Cooling",
        blurb="One socket concentrates the heat that two would spread.",
        limits="Dell: the 18th generation has air- and liquid-cooled designs. The R9810's cooling is unpublished",
        region_ids=_FANS,
        options=[
            CatalogOption(
                id="air-cooled",
                name="Air cooling",
                summary="A fan wall behind the drives; six fans drawn as a stand-in.",
                details=(
                    "The twin draws six fans, as on the R770. Dell has "
                    "not said how the R9810 is cooled. The physics that "
                    "will decide it: a single processor of up to 192 "
                    "cores puts its whole thermal load under one "
                    "heatsink, where a two-socket server spreads a "
                    "similar total across two. The fan duty in the "
                    "trace is illustrative."
                ),
            ),
            CatalogOption(
                id="liquid-cooled",
                name="Direct liquid cooling",
                summary="A cold plate on the processor; not announced for this model.",
                details=(
                    "Dell's release says the 18th generation is "
                    "delivered 'through advanced air- and liquid-cooling "
                    "designs' and names the M9825 as liquid-cooled. It "
                    "does not say whether the R9810 has a liquid-cooled "
                    "build. It is listed here as a question to ask, not "
                    "an option to order."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power",
        blurb="Two hot-swap supplies, drawn in the rear corners.",
        limits="Ratings and count unpublished; every wattage in the trace is illustrative",
        region_ids=["psu-1", "psu-2"],
        options=[
            CatalogOption(
                id="redundant-psus",
                name="Redundant power supplies",
                summary="A pair of supplies, either of which can carry the server.",
                details=(
                    "The usual PowerEdge arrangement and this twin's "
                    "assumption. The trace peaks near 820 W for a "
                    "mid-size build under load, a figure chosen to show "
                    "scale and not taken from Dell."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management",
        blurb="The controller that wakes first and stays up.",
        limits="iDRAC version and packaging for the 18th generation are unpublished",
        region_ids=["idrac"],
        options=[
            CatalogOption(
                id="idrac",
                name="iDRAC",
                summary="Dell's management controller, on standby power whenever AC is present.",
                details=(
                    "iDRAC (integrated Dell Remote Access Controller) "
                    "gives remote console, power control, sensors and "
                    "firmware updates. On the 17th-generation R770 it is "
                    "iDRAC10 on a separate card, and the R770 twin "
                    "follows it through a power-on. Dell's release says "
                    "the 18th generation has 'unified management and "
                    "security built in' and Impress Cloud Watch reports "
                    "post-quantum cryptographic resistance among its "
                    "features; no source names the controller."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="licensing",
        name="Software licensing",
        blurb=(
            "Not a part of the server, and often the larger cost. Whether "
            "one socket saves money depends on what the licence counts."
        ),
        limits="Dell makes its licensing-cost claim for the R8815 and R6815, not for the R9810",
        region_ids=[],
        options=[
            CatalogOption(
                id="per-socket",
                name="Licensed per socket",
                summary="This server counts once; a two-socket server counts twice.",
                details=(
                    "Some software, and some support contracts, are "
                    "still priced by the number of populated processor "
                    "sockets. For those, one socket holding the cores "
                    "that used to need two halves the count. Terms "
                    "often carry a cap on cores per socket, so the "
                    "actual licence text decides."
                ),
            ),
            CatalogOption(
                id="per-core",
                name="Licensed per core",
                summary="192 cores cost the same in one package as in two.",
                details=(
                    "Most hypervisors, Windows Server and the large "
                    "commercial databases are now licensed by core "
                    "count. For those, moving from two sockets to one "
                    "saves nothing by itself; only running fewer cores "
                    "does. A single socket can still help indirectly, "
                    "if avoiding cross-socket traffic lets the same "
                    "work run on fewer cores, but that is a result to "
                    "measure, and this server cannot be measured yet."
                ),
            ),
        ],
    ),
]
