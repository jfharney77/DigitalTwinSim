"""Map data for the PowerEdge R9825 twin: an old row and the server that
replaces it, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized; favor a correct mental model over exact millimetres (project scope
guardrail).

The map has three parts, left to right. On the left, thirteen older 2U
two-socket servers in one rack column, drawn at two map units per rack unit.
In the middle, the data-centre network every workload crosses on its way
over. On the right, the R9825 twice: opened up and seen from above, front at
the left (drive bay, five fans, two processors each between two banks of
memory, then risers, the management controller and two power supplies), and
below that its 3U footprint drawn at the old row's own scale.

The geometry lessons, all pinned by tests: the old row is thirteen identical
boxes; the footprint is to scale, 3U against 26U; the network lies strictly
between the two sides; and inside the server the air meets drives, fans,
processors and the rear in that order.
"""

from __future__ import annotations

from .leveling import L
from .models import NodeAnatomy, NodeRegion, Photo, SourceLink, Stat

# The only shipped visual is a self-contained schematic drawn for this
# project, not a Dell product image, with an honest credit line.
NODE_ILLO = Photo(
    url="/r9825-consolidation.svg",
    caption=(
        "The consolidation, schematically: thirteen 2U servers on the left, "
        "one 3U server on the right, drawn at the same scale."
    ),
    credit="Schematic illustration by this project, not a Dell product image",
)

#: Map units per rack unit in the old row and the footprint.
UNITS_PER_RU = 2.0
OLD_SERVER_COUNT = 13

_LEGACY_DESC = (
    "One of thirteen older two-socket 2U servers the R9825 replaces in this "
    "twin. Thirteen is Dell's number: it says an 18th-generation PowerEdge "
    "can consolidate servers 13 to 1, and trade coverage attributes the "
    "baseline to Dell's 14th generation (2017 to 2019). Dell has not "
    "published which old model or build it counted, so the build here is "
    "the twin's own and illustrative: two 16-core Intel Xeon processors, 32 "
    "cores per server, carrying eight workloads of four cores each and "
    "drawing about 400 W under load. The row is 416 cores in 26 rack units. "
    "The R760 twin opens up a later server of the same 2U two-socket "
    "shape. The map keeps drawing the old servers after they are retired, "
    "unlit."
)

_FAN_DESC = (
    "One of five hot-swap fans behind the drive bay; Dell lists up to five. "
    "They pull air front to rear across the drives, the memory, the "
    "processors and out past the power supplies. The R9825 is sold as an "
    "air-cooled server, with direct liquid cooling (cold plates on the "
    "processors, fed by a coolant loop) as an option. That is the reason "
    "the chassis is 3U and not 2U: two processors of this class need a "
    "larger heatsink and more air than a 2U box moves quietly. Dell's "
    "announcement makes the point that no liquid cooling or data-centre "
    "retrofit is required."
)

_DIMM_DESC = (
    "One of four banks of eight DDR5 slots, 32 in all, 16 per processor. "
    "Dell lists up to 8 TB of registered memory (RDIMM) at up to 8,000 MT/s "
    "(megatransfers per second), or up to 4 TB of MRDIMM at up to 12,800 "
    "MT/s. An MRDIMM (multiplexed-rank DIMM) runs two ranks of memory at "
    "once behind a multiplexer to raise bandwidth. In a consolidation the "
    "memory is usually the limit before the cores are: thirteen old servers "
    "with 384 GB each hold about 5 TB between them, which fits in 8 TB, but "
    "only with large modules in every slot."
)

_CPU_DESC = (
    "One of two AMD EPYC processors of the 6th generation, code-named "
    "Venice and numbered in the 9006 series, in AMD's SP7 socket. Dell "
    "lists up to 256 cores per processor, so 512 cores and 1,024 threads "
    "in the server. One of these processors has as many cores as eight of "
    "the old row's servers. Dell lists no model numbers or power ratings "
    "(TDP, thermal design power) on its product page, so the twin's "
    "wattages are illustrative. The twin counts a new core as worth "
    "exactly one old core. That is conservative on purpose: the argument "
    "then rests on counting, not on a benchmark."
)

_PSU_DESC = (
    "One of two hot-swap, redundant power supplies. Dell lists Titanium "
    "units from 1,500 W to 3,200 W, including high-voltage DC inputs, and a "
    "1,400 W unit for -48 V DC. Redundant means either supply can carry the "
    "server alone, so the loaded draw has to fit inside one of them. The "
    "twin's illustrative full-load figure, about 1,850 W, needs the 2,400 W "
    "or 3,200 W units for that to hold."
)

_RISER_DESC = (
    "One of two riser assemblies carrying PCI Express (PCIe) expansion "
    "cards. Dell lists up to eight Gen6 slots with x16 connectors, an OCP "
    "(Open Compute Project) network-card slot, and room for up to two 675 W "
    "double-wide accelerators in a single-processor configuration. In a "
    "consolidation these slots carry the network cards: thirteen servers' "
    "traffic now leaves through one box, so the links have to be sized for "
    "the sum."
)


def _legacy(i: int) -> NodeRegion:
    return NodeRegion(
        id=f"old-s{i:02d}",
        kind="legacy",
        label=f"old server {i} · 2U",
        x=3,
        y=6 + (i - 1) * 2 * UNITS_PER_RU,
        w=22,
        h=3.6,
        description=_LEGACY_DESC,
    )


REGIONS: list[NodeRegion] = [
    *[_legacy(i) for i in range(1, OLD_SERVER_COUNT + 1)],
    NodeRegion(
        id="dc-network",
        kind="network",
        label="data-centre network",
        x=29,
        y=6,
        w=5,
        h=51.6,
        description=(
            "The network both sides are attached to. Every workload crosses "
            "it once on its way from an old server to the new one: its "
            "disk image and configuration are copied or re-pointed, it is "
            "shut down on the old host and started on the new. It crosses "
            "as a planned restart, not a live move. The old row here is "
            "Intel and the R9825 is AMD, and mainstream hypervisors do not "
            "move a running virtual machine between the two processor "
            "families. After the move the network matters in a second way: "
            "traffic that used to arrive at thirteen sets of ports now "
            "arrives at one."
        ),
    ),
    NodeRegion(
        id="e3s-bay",
        kind="storage",
        label="E3.S drive bay",
        x=38,
        y=6,
        w=7,
        h=38,
        description=(
            "The front drive bay. Dell lists up to 16 or up to 32 E3.S NVMe "
            "drives on PCIe Gen6, and 983.04 TB as the maximum for the "
            "16-drive bay. E3.S is a drive shape from the EDSFF family "
            "(Enterprise and Data Center Standard Form Factor) that "
            "replaces the 2.5-inch drive in new servers. The operating "
            "system does not live here: it boots from a separate BOSS "
            "module (Boot Optimized Storage Solution), a mirrored pair of "
            "M.2 drives. The PERC H975i and H965i RAID controllers are the "
            "listed options. PERC is Dell's RAID controller line; see the "
            "PERC 13 twin."
        ),
    ),
    *[
        NodeRegion(
            id=f"fan-{i}",
            kind="cooling",
            label=f"fan {i}",
            x=47,
            y=6 + (i - 1) * 7.8,
            w=4,
            h=6.8,
            description=_FAN_DESC,
        )
        for i in range(1, 6)
    ],
    NodeRegion(id="dimm-1a", kind="memory", label="8 DIMMs", x=54, y=8, w=5, h=15, description=_DIMM_DESC),
    NodeRegion(id="cpu-1", kind="cpu", label="EPYC · 256 cores", x=60, y=8, w=13, h=15, description=_CPU_DESC),
    NodeRegion(id="dimm-1b", kind="memory", label="8 DIMMs", x=74, y=8, w=5, h=15, description=_DIMM_DESC),
    NodeRegion(id="dimm-2a", kind="memory", label="8 DIMMs", x=54, y=27, w=5, h=15, description=_DIMM_DESC),
    NodeRegion(id="cpu-2", kind="cpu", label="EPYC · 256 cores", x=60, y=27, w=13, h=15, description=_CPU_DESC),
    NodeRegion(id="dimm-2b", kind="memory", label="8 DIMMs", x=74, y=27, w=5, h=15, description=_DIMM_DESC),
    NodeRegion(id="riser-1", kind="pcie", label="PCIe Gen6 riser", x=83, y=6, w=14, h=9, description=_RISER_DESC),
    NodeRegion(id="riser-2", kind="pcie", label="PCIe Gen6 riser", x=83, y=16, w=14, h=9, description=_RISER_DESC),
    NodeRegion(
        id="idrac",
        kind="management",
        label="iDRAC",
        x=83,
        y=26,
        w=14,
        h=5,
        description=(
            "The management controller: iDRAC, the integrated Dell Remote "
            "Access Controller, a small always-on computer with its own "
            "network port that can power the server on and off, read its "
            "sensors and update its firmware whether or not the main "
            "system is running. Dell's page lists iDRAC, its Redfish API "
            "and the RACADM command line but does not state the version "
            "or say whether it sits on a separate card as it does in the "
            "R770, so the twin draws one block and does not guess. In a "
            "consolidation this is the block that changes least and "
            "matters more: there are twelve fewer of them to patch, and "
            "this one now watches everything."
        ),
    ),
    NodeRegion(id="psu-1", kind="power", label="PSU 1", x=83, y=32, w=14, h=5.5, description=_PSU_DESC),
    NodeRegion(id="psu-2", kind="power", label="PSU 2", x=83, y=38.5, w=14, h=5.5, description=_PSU_DESC),
    NodeRegion(
        id="new-3u",
        kind="footprint",
        label="R9825 · 3U to scale",
        x=38,
        y=51.6,
        w=22,
        h=3 * UNITS_PER_RU,
        description=(
            "The R9825's place in the rack, drawn at the same scale as the "
            "old row on the left: three rack units against twenty-six. Dell "
            "gives the height as 131.3 mm, the depth as about 875 mm and "
            "the weight as 42.64 kg. The opened-up view above is enlarged "
            "so its parts can be read; this box is the honest size. The "
            "difference between this box and the column on the left, 23 "
            "rack units, is what the consolidation returns to the room."
        ),
    ),
]

ANATOMY = NodeAnatomy(
    id="poweredge-r9825",
    name="PowerEdge R9825 · one 3U server in place of a row",
    vendor="Dell Technologies",
    form_factor="3U rack server, two sockets, air-cooled (liquid optional)",
    generation="18th-generation PowerEdge, AMD EPYC Venice",
    year=2026,
    width=100,
    height=64,
    regions=REGIONS,
    overview=L(
        novice=(
            "A server is a computer built to sit in a rack and run other "
            "people's programs all day. Its size is counted in processor "
            "cores, the parts that do the computing. On the left of this "
            "map are thirteen servers from a few years ago, stacked in a "
            "rack, each with 32 cores in this twin's example. On the right "
            "is one new server, the Dell PowerEdge R9825, with 512 cores. "
            "It is drawn twice: large and opened up so you can see inside, "
            "and small at the bottom, at the same scale as the old stack. "
            "The stripe in the middle is the network between them. The "
            "twin follows what it takes to move every program from the "
            "thirteen onto the one and switch the thirteen off, and it "
            "keeps count the whole way so that nothing goes missing. Dell "
            "announced the server in May 2026 and said it would be "
            "available in the second half of 2026. The old servers' "
            "details and all the power figures are examples, not "
            "measurements."
        ),
        plain=(
            "The Dell PowerEdge R9825 is a 3U server with two AMD EPYC "
            "processors of up to 256 cores each, 512 in the box. Dell "
            "says its new server generation can replace older servers 13 "
            "to 1. This map draws that claim: thirteen older 2U servers on "
            "the left, the network in the middle, and the R9825 on the "
            "right, opened up and also as a small box at the old row's "
            "scale. The old servers here have 32 cores each, 416 in all, "
            "which is the twin's example and not Dell's published "
            "baseline. The trace moves every workload across, one planned "
            "restart each, and keeps a ledger so that none is ever on a "
            "server that is switched off. Announced May 2026; Dell said "
            "available in the second half of 2026. Watts and timings are "
            "illustrative."
        ),
        standard=(
            "The Dell PowerEdge R9825 is a 3U, two-socket, air-cooled "
            "server on AMD's 6th-generation EPYC processors (code name "
            "Venice), with up to 256 cores per socket and 512 in the box, "
            "32 DDR5 slots for up to 8 TB, and PCIe Gen6. Dell announced "
            "it on May 19, 2026 and said it would be available in the "
            "second half of 2026. Dell's headline for the generation is "
            "consolidation, 13 older servers to 1, and this map draws the "
            "claim instead of repeating it. On the left are thirteen older "
            "2U two-socket servers; in the middle the network; on the "
            "right the R9825, opened up, and below it its 3U footprint at "
            "the old row's scale. Dell has not published the build behind "
            "its ratio, so the old row is the twin's own: 32 cores per "
            "server, 416 in 26 rack units. Counting a new core as worth "
            "one old core and no more, 416 fits in 512. The trace then "
            "does the move, one planned restart per workload because the "
            "old row is Intel and the new server is AMD, and keeps a "
            "ledger: no workload is ever on a powered-off server, and a "
            "server counts as retired only when it is both empty and off. "
            "Watts and timings are illustrative."
        ),
        technical=(
            "R9825: 3U 2S AMD EPYC 9006 (Venice, SP7), up to 256 cores per "
            "socket, 32 DDR5 slots (8 TB RDIMM at up to 8,000 MT/s or 4 TB "
            "MRDIMM at up to 12,800 MT/s), up to 32 E3.S Gen6 NVMe, up to "
            "eight PCIe Gen6 x16 slots, air-cooled with optional DLC. "
            "Announced May 19, 2026; availability stated as 2H 2026. Map: "
            "thirteen 2U legacy hosts (twin's build: 2 x 16 cores, 8 "
            "workloads x 4 cores, ~400 W; Dell's 13:1 baseline is "
            "unpublished), the network, the opened R9825 and its 3U "
            "footprint to scale. Capacity check at 1 new core = 1 old "
            "core: 416 <= 512. Cross-vendor, so cold migration: one "
            "planned restart per workload. Ledger: onOld + onNew + "
            "stranded = total; retired = drained and off. Watts and "
            "timings illustrative."
        ),
        expert=(
            "R9825, 3U 2S EPYC Venice, 512 cores, 8 TB DDR5, PCIe Gen6, "
            "air. 2H 2026 per Dell. 13 x 2U legacy (416 cores, 26U, "
            "twin's build) into 3U; cold migration; workloadsStranded = 0."
        ),
    ),
    stats=[
        Stat(label="Processors", value="Two 6th Gen AMD EPYC (Venice, SP7), up to 256 cores each (Dell)"),
        Stat(label="Cores in the server", value="Up to 512, 1,024 threads"),
        Stat(label="Memory", value="32 DDR5 slots: 8 TB RDIMM at up to 8,000 MT/s, or 4 TB MRDIMM at up to 12,800 MT/s (Dell)"),
        Stat(label="Drives", value="Up to 16 or 32 E3.S Gen6 NVMe; BOSS-N1/N2 boot mirror (Dell)"),
        Stat(label="Expansion", value="Up to eight PCIe Gen6 x16 slots; OCP 3.0 slot (Dell)"),
        Stat(label="Power", value="Two hot-swap Titanium supplies, 1,500 W to 3,200 W (Dell)"),
        Stat(label="Cooling", value="Up to five hot-swap fans; direct liquid cooling optional (Dell)"),
        Stat(label="Size", value="3U, 131.3 mm high, about 875 mm deep, 42.64 kg (Dell)"),
        Stat(label="Sibling", value="R9815: one socket, 2U, up to 256 cores, 16 DDR5 slots (Dell)"),
        Stat(label="Availability", value="Announced May 19, 2026; Dell said 2H 2026. No price or order status on Dell's page"),
        Stat(label="Dell's consolidation claim", value="13 to 1 for the 18th generation; baseline build unpublished"),
        Stat(label="The twin's old row", value="13 x 2U, 32 cores each: 416 cores, 26U, about 5.2 kW (illustrative)"),
    ],
    photo=NODE_ILLO,
    sources=[
        SourceLink(
            label="Dell: PowerEdge R9825 product page (sockets, cores, memory, drives, slots, supplies, fans, dimensions)",
            url="https://www.dell.com/en-us/shop/ipovw/poweredge-r9825",
        ),
        SourceLink(
            label="Dell: PowerEdge R9815 product page (the one-socket 2U sibling)",
            url="https://www.dell.com/en-us/shop/ipovw/poweredge-r9815",
        ),
        SourceLink(
            label="Dell press release of May 2026, as reprinted by Al Bawaba (13-to-1 and 70% claims; R9825 and R9815 paragraph; footnote text not reproduced)",
            url="https://www.albawaba.net/business/pr/dell-technologies-reimagines-modern-data-1628460",
        ),
        SourceLink(
            label="ServeTheHome: Dell showcases upcoming EPYC Venice PowerEdge systems (2U and 3U, 512 cores in 3U, second half of 2026)",
            url="https://servethehome.com/dell-showcases-upcoming-epyc-venice-poweredge-systems-adds-new-5-8pb-powerstore-elite",
        ),
        SourceLink(
            label="SiliconANGLE: 18th-generation PowerEdge coverage (13 servers of Dell's 14th generation into one; read as a search summary, article not opened)",
            url="https://siliconangle.com/?p=850508",
        ),
    ],
)


# The landing page's prose, leveled by the same mechanism as everything
# else; the frontend renders whatever it is sent.
CONSOLIDATE_INTRO_TITLE = L(
    novice="What it takes for one new server to replace thirteen old ones",
    plain="What happens when one server takes over the work of a row",
    standard="What happens when one R9825 replaces a row of older servers",
    technical="R9825 consolidation: capacity check, cold migration, retirement",
    expert="R9825 consolidation trace",
)

CONSOLIDATE_INTRO = L(
    novice=(
        "Thirteen older servers are running 104 programs between them. One "
        "new server has more computing power than all thirteen together. "
        "Replacing them sounds like a sum, and the sum is the easy part. "
        "The work is moving every program across without losing one, and "
        "not switching off any old server until it is empty. Play the "
        "timeline. Watch the counters on the right: where the programs "
        "are, how many old servers are still on, and how much power and "
        "rack space both sides are using. For a while the answer is more "
        "of everything, before it is less."
    ),
    plain=(
        "The old row is thirteen 2U servers with 416 cores, carrying 104 "
        "workloads. The R9825 has 512 cores in 3U. The trace racks it, "
        "powers it, checks the sum, moves one old server's workloads as a "
        "pilot and then the other twelve, keeps the old row on for a "
        "while as a way back, and only then switches it off and pulls it "
        "out. Each workload restarts once, on purpose. Play the trace and "
        "watch the ledger: no workload is ever on a server that is off."
    ),
    standard=(
        "Dell's claim for this server generation is 13-to-1 consolidation. "
        "The trace takes the claim literally: thirteen older two-socket "
        "servers, 416 cores in 26 rack units, hand 104 workloads to one "
        "R9825 with 512 cores in 3U. The sum is checked before anything "
        "moves, counting a new core as one old core. Then the move "
        "happens the way it has to between Intel and AMD hosts, with one "
        "planned restart per workload, a pilot first, the old row kept "
        "powered as the way back, and retirement last. Two things are "
        "worth watching. The ledger: workloads on the old row, on the new "
        "server and stranded always sum to 104, and stranded stays zero. "
        "And the overlap: power and rack space both rise before they "
        "fall."
    ),
    technical=(
        "Consolidation of 13 x 2U legacy hosts (2 x 16 cores, 8 x 4-core "
        "workloads each) onto one R9825 (512 cores, 3U). Capacity check at "
        "1:1 core equivalence: 416 <= 512. Cross-vendor cold migration: "
        "plannedRestarts = workloadsOnNew. Ledger: workloadsOnOld + "
        "workloadsOnNew + workloadsStranded = 104 on every step; "
        "oldServersRetired counts hosts both drained and off. Power and "
        "rack units peak during overlap. Watts and hours illustrative."
    ),
    expert=(
        "13 x 2U (416 cores) into 3U (512 cores). Cold migration, 104 "
        "restarts. workloadsStranded = 0; retired = drained and off."
    ),
)
