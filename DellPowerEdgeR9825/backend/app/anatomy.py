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

_LEGACY_DESC = L(
    standard=(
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
    ),
    novice=(
        "One of the thirteen older servers that the R9825 replaces in this twin. "
        "Each is two rack units high and has two processors. The number thirteen "
        "comes from Dell, which says a server of its 18th generation can take "
        "over from thirteen older ones. Press coverage says the comparison is "
        "with Dell's 14th generation, sold from 2017 to 2019. Dell has not said "
        "which old model it counted or how it was fitted out, so this twin made "
        "up its own example. Each old server has two 16-core Intel Xeon "
        "processors, 32 cores in all. It runs eight workloads that use four cores "
        "each, and it draws about 400 W when busy. The whole row is 416 cores in "
        "26 units of rack height. The R760 twin opens up a later server of the "
        "same shape. After the old servers are switched off, the map keeps "
        "drawing them, unlit."
    ),
    expert=(
        "One of thirteen two-socket 2U servers being retired. Thirteen is Dell's "
        "ratio; trade coverage puts the baseline at the 14th generation (2017 to "
        "2019), and the counted build is unpublished. The twin's illustrative "
        "build: two 16-core Xeons, eight four-core workloads, about 400 W loaded; "
        "416 cores in 26U for the row. Still drawn, unlit, after retirement."
    ),
)

_FAN_DESC = L(
    standard=(
        "One of five hot-swap fans behind the drive bay; Dell lists up to five. "
        "They pull air front to rear across the drives, the memory, the "
        "processors and out past the power supplies. The R9825 is sold as an "
        "air-cooled server, with direct liquid cooling (cold plates on the "
        "processors, fed by a coolant loop) as an option. That is the reason "
        "the chassis is 3U and not 2U: two processors of this class need a "
        "larger heatsink and more air than a 2U box moves quietly. Dell's "
        "announcement makes the point that no liquid cooling or data-centre "
        "retrofit is required."
    ),
    novice=(
        "One of five fans that sit behind the drives. Dell lists up to five. "
        "Hot-swap means a fan can be pulled out and replaced while the server "
        "keeps running. The fans pull air in at the front, across the drives, the "
        "memory and the processors, and out past the power supplies at the back. "
        "The R9825 is sold as a server cooled by air. Cooling the processors with "
        "liquid, using plates fed from a loop of coolant, is offered as an "
        "option. Air cooling is the reason the case is 3U high and not 2U. Two "
        "processors of this size need bigger heatsinks and more air than a 2U "
        "case can move without a great deal of noise. Dell's announcement makes a "
        "point of saying that no liquid cooling and no changes to the data centre "
        "are needed."
    ),
    expert=(
        "One of up to five hot-swap fans, front to rear across drives, memory, "
        "processors and supplies. Air-cooled, DLC optional. The third rack unit "
        "buys the heatsink volume and airflow; Dell states no liquid cooling or "
        "retrofit is required."
    ),
)

_DIMM_DESC = L(
    standard=(
        "One of four banks of eight DDR5 slots, 32 in all, 16 per processor. "
        "Dell lists up to 8 TB of registered memory (RDIMM) at up to 8,000 MT/s "
        "(megatransfers per second), or up to 4 TB of MRDIMM at up to 12,800 "
        "MT/s. An MRDIMM (multiplexed-rank DIMM) runs two ranks of memory at "
        "once behind a multiplexer to raise bandwidth. In a consolidation the "
        "memory is usually the limit before the cores are: thirteen old servers "
        "with 384 GB each hold about 5 TB between them, which fits in 8 TB, but "
        "only with large modules in every slot."
    ),
    novice=(
        "One of four groups of eight memory slots. There are 32 slots in all, 16 "
        "for each processor. Memory is the working space the server uses while "
        "programs run, and it plugs in as modules. Dell lists two kinds. With the "
        "ordinary kind, RDIMM, the server can hold up to 8 TB, working at up to "
        "8,000 MT/s, a measure of how fast data moves in and out. With the faster "
        "kind, MRDIMM, it holds up to 4 TB at up to 12,800 MT/s. An MRDIMM gets "
        "its speed by reading two groups of memory chips at the same time. When "
        "many old servers are replaced by one, memory usually runs short before "
        "cores do. Thirteen old servers with 384 GB each hold about 5 TB between "
        "them. That fits inside 8 TB, but only with a large module in every slot."
    ),
    expert=(
        "One of four banks of eight DDR5 slots: 32 total, 16 per socket. Up to 8 "
        "TB RDIMM at 8,000 MT/s or 4 TB MRDIMM at 12,800 MT/s. Memory binds "
        "before cores: the old row's roughly 5 TB (13 x 384 GB) needs large "
        "modules in every slot."
    ),
)

_CPU_DESC = L(
    standard=(
        "One of two AMD EPYC processors of the 6th generation, code-named "
        "Venice and numbered in the 9006 series, in AMD's SP7 socket. Dell "
        "lists up to 256 cores per processor, so 512 cores and 1,024 threads "
        "in the server. One of these processors has as many cores as eight of "
        "the old row's servers. Dell lists no model numbers or power ratings "
        "(TDP, thermal design power) on its product page, so the twin's "
        "wattages are illustrative. The twin counts a new core as worth "
        "exactly one old core. That is conservative on purpose: the argument "
        "then rests on counting, not on a benchmark."
    ),
    novice=(
        "One of the server's two processors, the chips that do its computing. "
        "They are AMD EPYC chips of the 6th generation. AMD's working name for "
        "them is Venice, their model numbers are in the 9006 series, and the "
        "socket they sit in is called SP7. Dell lists up to 256 cores in each "
        "one. A core is one independent worker, so the server has 512, and it can "
        "keep 1,024 streams of work going at once. One of these chips has as many "
        "cores as eight of the old servers put together. Dell's product page "
        "gives no model numbers and no figures for how much heat the chips are "
        "designed to produce, so the wattages in this twin are examples. The twin "
        "counts one new core as worth exactly one old core. That is cautious on "
        "purpose. It means the argument rests on counting, and not on a speed "
        "test."
    ),
    expert=(
        "One of two 6th-generation EPYC (Venice, 9006 series, SP7): up to 256 "
        "cores each, 512 cores and 1,024 threads in the box, eight old servers' "
        "worth of cores per socket. No models or TDP published, so wattages are "
        "illustrative. One new core counts as one old core, by design."
    ),
)

_PSU_DESC = L(
    standard=(
        "One of two hot-swap, redundant power supplies. Dell lists Titanium "
        "units from 1,500 W to 3,200 W, including high-voltage DC inputs, and a "
        "1,400 W unit for -48 V DC. Redundant means either supply can carry the "
        "server alone, so the loaded draw has to fit inside one of them. The "
        "twin's illustrative full-load figure, about 1,850 W, needs the 2,400 W "
        "or 3,200 W units for that to hold."
    ),
    novice=(
        "One of the server's two power supplies, which turn electricity from the "
        "building into the kind the parts inside use. Either can be replaced "
        "while the server runs. Dell lists high-efficiency Titanium units from "
        "1,500 W to 3,200 W, some of which take high-voltage direct current, and "
        "a 1,400 W unit that runs on -48 V direct current. There "
        "are two so that the server keeps running if one fails. That means one "
        "supply on its own has to be able to carry the whole server. The twin's "
        "example figure for a fully busy server is about 1,850 W, so the 2,400 W "
        "or 3,200 W units are needed for the spare to be a real one."
    ),
    expert=(
        "One of two hot-swap redundant supplies. Titanium, 1,500 W to 3,200 W "
        "including HVDC inputs, plus 1,400 W at -48 V DC. Loaded draw must fit "
        "one supply: the illustrative 1,850 W needs the 2,400 W or 3,200 W units."
    ),
)

_RISER_DESC = L(
    standard=(
        "One of two riser assemblies carrying PCI Express (PCIe) expansion "
        "cards. Dell lists up to eight Gen6 slots with x16 connectors, an OCP "
        "(Open Compute Project) network-card slot, and room for up to two 675 W "
        "double-wide accelerators in a single-processor configuration. In a "
        "consolidation these slots carry the network cards: thirteen servers' "
        "traffic now leaves through one box, so the links have to be sized for "
        "the sum."
    ),
    novice=(
        "One of two frames that hold add-in cards. The cards plug in through a "
        "standard connection called PCI Express, or PCIe. Dell lists up to eight "
        "slots of generation 6, with full-width connectors. It also "
        "lists a slot for a network card made to an open standard called OCP, and "
        "room for up to two large 675 W accelerator cards if the server is built "
        "with only one processor. When many servers are replaced by one, these "
        "slots are where the network cards go. The traffic of thirteen servers "
        "now leaves through a single machine, so its network links have to be big "
        "enough for all of it added together."
    ),
    expert=(
        "One of two PCIe risers: up to eight Gen6 x16 slots, an OCP NIC slot, and "
        "up to two 675 W double-wide accelerators in a single-processor build. In "
        "a consolidation they carry NICs sized for thirteen servers' summed "
        "traffic."
    ),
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
        description=L(
            standard=(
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
            novice=(
                "The network that both the old servers and the new one are "
                "connected to. Every workload crosses it once on the way from an "
                "old server to the new one. Its stored disk and its settings are "
                "copied across or pointed at the new server. Then it is shut down "
                "on the old machine and started on the new one. This is a planned "
                "restart. The workload does not keep running during the move. The "
                "reason is that the old servers here have Intel processors and "
                "the R9825 has AMD ones, and the common systems for running "
                "virtual machines will not move a running one between the two "
                "makes. The network matters in a second way afterwards. Traffic "
                "that used to arrive at thirteen sets of network ports now "
                "arrives at one."
            ),
            expert=(
                "The shared network. Each workload crosses once as a planned "
                "restart: image and configuration copied or re-pointed, shut "
                "down, started on the new host. No live move from Intel to AMD. "
                "Afterwards thirteen servers' traffic arrives at one set of "
                "ports."
            ),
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
        description=L(
            standard=(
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
            novice=(
                "The space at the front of the server for drives. Dell lists "
                "versions with up to 16 or up to 32 drives of a shape called "
                "E3.S, connected over PCIe Gen6, and gives 983.04 TB as the most "
                "the 16-drive version can hold. E3.S is a newer drive shape that "
                "takes the place of the familiar 2.5-inch drive in new servers. "
                "The software the server starts up from is not kept here. It is "
                "on a separate small module called BOSS, which holds two matching "
                "drives so that one can fail. The listed options for controlling "
                "the drives are the PERC H975i and H965i. PERC is Dell's family "
                "of controllers that combine drives for safety. The PERC 13 "
                "twin covers the H975i. The H965i belongs to the generation "
                "before it, PERC 12."
            ),
            expert=(
                "Front bay: up to 16 or 32 E3.S NVMe on PCIe Gen6, 983.04 TB "
                "maximum for the 16-drive bay. Boot is on a separate BOSS "
                "mirrored M.2 pair. PERC H975i and H965i listed; see the PERC 13 "
                "twin."
            ),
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
        description=L(
            standard=(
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
            novice=(
                "The management controller, called iDRAC. It is a small computer "
                "inside the server that is always on and has its own network "
                "connection. It can switch the server on and off, read its "
                "sensors and update its built-in software, whether or not the "
                "main system is running. Dell's page lists iDRAC and two ways to "
                "give it instructions, called Redfish and RACADM. It does not say "
                "which version is fitted, or whether the controller is on its own "
                "separate card as it is in the R770. So the twin draws a single "
                "block and does not guess. When many servers are replaced by one, "
                "this part changes least and matters more. There are twelve fewer "
                "of them to keep up to date, and this one now watches over "
                "everything."
            ),
            expert=(
                "iDRAC, the always-on BMC: power control, sensors, firmware, "
                "independent of the host. Redfish and RACADM listed; version and "
                "card placement unstated, so one block is drawn. Twelve fewer to "
                "patch, and this one watches everything."
            ),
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
        description=L(
            standard=(
                "The R9825's place in the rack, drawn at the same scale as the "
                "old row on the left: three rack units against twenty-six. Dell "
                "gives the height as 131.3 mm, the depth as about 875 mm and "
                "the weight as 42.64 kg. The opened-up view above is enlarged "
                "so its parts can be read; this box is the honest size. The "
                "difference between this box and the column on the left, 23 "
                "rack units, is what the consolidation returns to the room."
            ),
            novice=(
                "The space the R9825 takes up in a rack, drawn to the same scale "
                "as the old row on the left. It is three rack units high against "
                "the old row's twenty-six. Dell "
                "gives the server's height as 131.3 mm, its depth as about 875 mm "
                "and its weight as 42.64 kg. The opened-up picture above is drawn "
                "larger so that its parts can be read. This box shows the true "
                "size. The gap between this box and the column on the left is 23 "
                "rack units, and that is the space the consolidation gives back "
                "to the room."
            ),
            expert=(
                "The R9825's footprint at the old row's scale: 3U against 26U. "
                "131.3 mm high, about 875 mm deep, 42.64 kg. The 23U difference "
                "is what the consolidation returns."
            ),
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
