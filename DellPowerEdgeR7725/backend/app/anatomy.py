"""Server-anatomy data: the Dell PowerEdge R7725, drawn as a block map.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. The drawing is a
logical map, not a photograph of the board — favor a correct mental model
over millimetres (project scope guardrail).

Read it top to bottom, then left to right. Across the top run three bands:
the NUMA nodes the operating system sees. Under the first two sits the
ordinary hardware, a processor with its twelve DIMM slots directly on it,
twice. Under the third band there is no processor: only the CXL memory
cards, in the column of PCIe riser slots at the right, with the CXL link
drawn as a strip between that column and everything on the processor side.
Geometry lessons, all pinned by tests: each DIMM bank sits directly on its
own processor with nothing between; the CXL memory lies outside the DIMM
field, behind the link, in the riser column; exactly one NUMA band covers
no processor, and it is the one over the cards; and the memory blocks are
drawn in proportion to capacity.
"""

from __future__ import annotations

from twinkit.glossary import term

from .engine import (
    CORES_PER_SOCKET,
    CXL_DIMM_GB,
    CXL_DIMMS_PER_MODULE,
    CXL_GB,
    CXL_MODULES,
    DIMM_GB,
    DIMM_MODULE_GB,
    DIMM_SLOTS,
    SOCKETS,
    TOTAL_GB,
)
from .leveling import L
from .models import ServerAnatomy, ServerRegion, SourceLink, Stat

__all__ = [
    "ANATOMY", "MEMORY_INTRO", "MEMORY_INTRO_TITLE", "CORES_PER_SOCKET",
    "CXL_DIMM_GB", "CXL_DIMMS_PER_MODULE", "CXL_GB", "CXL_MODULES", "DIMM_GB",
    "DIMM_MODULE_GB", "DIMM_SLOTS", "SOCKETS", "TOTAL_GB",
]

ANATOMY = ServerAnatomy(
    id="poweredge-r7725",
    name="Dell PowerEdge R7725 · 2U two-socket server",
    vendor="Dell Technologies + AMD",
    form_factor="2U rack server, two sockets",
    generation="17th-generation PowerEdge, AMD EPYC 9005",
    year=2024,
    width=100,
    height=64,
    overview=L(
        novice=(
            "This is a server: a computer built to live in a rack in a data "
            "center. It is two rack units tall and holds two very large "
            "processors, which together can have up to 384 cores, the parts "
            "that do the computing. Memory normally comes as sticks called "
            "DIMMs that plug in right beside a processor. Each of these "
            "processors has twelve lanes for memory and each lane takes one "
            "stick, so the server has 24 sockets for memory and no more. "
            "Fill them with the biggest sticks and you have about 6,000 "
            "gigabytes. For some jobs that is not enough, and there is no "
            "25th socket. This server has another way: plug-in cards that "
            "carry extra memory and connect through a link called CXL. The "
            "operating system sees the cards' memory as one more "
            "neighbourhood of ordinary memory, one with no processor in it, "
            "so programs use it without being changed. The honest catch is "
            "that memory on a card is slower to reach than memory beside the "
            "processor. So the operating system keeps the data that is used "
            "all the time beside the processors and moves the rarely used "
            "data out to the cards. Where each piece of data sits decides "
            "how fast things run. It no longer decides whether they fit."
        ),
        plain=(
            "The PowerEdge R7725 is a 2U rack server with two AMD EPYC 9005 "
            "processors, up to 192 cores each. Each processor has twelve "
            "DDR5 memory channels and the board has one DIMM slot per "
            "channel: 24 slots, 6 TB at most. When that is not enough, Dell "
            "offers CXL memory expansion cards. CXL (Compute Express Link) "
            "runs over PCIe wiring and lets a processor use memory on a "
            "device as ordinary memory. Each card carries four more DIMMs. "
            "The operating system can see that memory as a NUMA node with "
            "no processors, so applications use it with no change. It is "
            "slower, because every access crosses the link, so the OS "
            "tiers: frequently used pages stay in the DIMMs and rarely used "
            "pages move to the cards. Placement decides speed, not fit. "
            "Dell supports the cards only in specific builds, and the "
            "tiering shown here is Linux's documented behaviour, not a Dell "
            "procedure."
        ),
        standard=(
            "The Dell PowerEdge R7725 is a 2U two-socket server on AMD EPYC "
            "9005: up to 192 cores and 500 W per socket, twelve DDR5 "
            "channels per socket at one DIMM per channel, so 24 slots and a "
            "6 TB RDIMM maximum. With 384 cores possible, DIMM slots are "
            "the resource that runs out. The one idea here is memory "
            "outside those slots. Dell's CXL Memory Expansion Add-In Card "
            "is a CXL 2.0 Type 3 (memory-only) device: a full-height, "
            "half-length card with four RDIMMs behind a CXL controller, "
            "installed in a PCIe riser slot. Dell's technical guide lists "
            "two builds, and the larger, 24 x 256 GB plus four cards of "
            "4 x 128 GB, reaches 8,192 GB: more than the slots can hold. "
            "Described to the OS as a separate range, that memory comes up "
            "as a NUMA node with no processors, and applications use it "
            "unchanged. The cost is real: Dell quotes idle CXL latency of "
            "up to 300 ns, runs the cards' DIMMs at 4,400 MT/s, and the "
            "links carry far less bandwidth than 24 DDR5 channels. So the "
            "kernel tiers, demoting cold pages and promoting hot ones, and "
            "placement decides speed rather than fit. That is the same "
            "shape of trade as the Pro Max GB300 twin's HBM versus LPDDR5X. "
            "Honest limits: Dell supports only the listed builds, with "
            "native slots fully populated; R7725 CXL is Type 3 only; and "
            "the Linux tiering sequence is this twin's reading of the "
            "kernel documentation, not a Dell-validated procedure. The "
            "spec sheet does not mention CXL at all; the technical guide "
            "and the card's user guide do."
        ),
        technical=(
            "R7725: 2U, 2x EPYC 9005 (192 cores, 500 W max TDP), 12 "
            "channels per socket at 1DPC, 24 RDIMM slots, 6 TB, up to "
            "6,400 MT/s. CXL 2.0 Type 3 only, as Dell's Memory Expansion "
            "AIC (FHHL, 4 RDIMMs, x16 or x8 + x8 port, DIMMs run at "
            "4,400 MT/s). Twin's build: 24 x 256 GB + 4 AIC x (4 x 128 GB) "
            "= 8,192 GB (technical guide Rev. A05). Asserted: "
            "applicationChanges = 0 and swappedToDiskGb = 0 (computed) on "
            "every step; memoryOnlineGb passes 6,144 exactly at CXL "
            "enumeration; one CPU-less NUMA node from boot; DIMMs fill "
            "before CXL; tiering leaves the 6,000 / 1,200 GB split "
            "unchanged while hotInCxlGb goes 400 -> 0 and mean access "
            "133 -> 105 ns (100 / 300 ns model); tiering holds the max "
            "dwell. Geometry pinned: DIMM banks on their processors, CXL "
            "behind the link in the riser column, one band over no "
            "processor, areas to capacity."
        ),
        expert=(
            "R7725: 2x EPYC 9005, 24 slots at 1DPC, 6 TB. CXL 2.0 Type 3 "
            "AICs (4 RDIMMs each) add a CPU-less node: 8,192 GB in Dell's "
            "larger build. Slower tier (up to 300 ns idle, 4,400 MT/s), so "
            "demote/promote; placement is a speed knob, not a fit "
            "constraint."
        ),
    ),
    regions=[
        ServerRegion(
            id="numa-node-0", kind="numanode", label="NUMA node 0 · CPU 1 + 3,072 GB",
            x=6, y=2, w=30, h=6,
            description=L(
                standard=(
                    "Not a part: what the operating system sees. A NUMA node "
                    "(non-uniform memory access) is a group of memory and the "
                    "processors nearest to it. Node 0 is processor 1 and the "
                    "twelve DIMMs on its channels, 3,072 GB in this build. A "
                    "program running on processor 1 gets its memory here first, "
                    "because it is the closest."
                ),
                novice=(
                    "This is not a physical part. It is how the operating system "
                    "sees the machine. Memory is not all equally close to every "
                    "processor, so the operating system sorts it into groups "
                    "called NUMA nodes (NUMA stands for non-uniform memory "
                    "access). Each node is some memory together with the "
                    "processors nearest to it. Node 0 is processor 1 and the "
                    "twelve memory modules on its channels, 3,072 GB in this "
                    "build. A program running on processor 1 is given memory here "
                    "first, because it is the closest."
                ),
                expert=(
                    "An OS view, not a part. Node 0: CPU 1 and its twelve DIMMs, "
                    "3,072 GB here; local allocations land here first."
                ),
            ),
        ),
        ServerRegion(
            id="numa-node-1", kind="numanode", label="NUMA node 1 · CPU 2 + 3,072 GB",
            x=38, y=2, w=30, h=6,
            description=L(
                standard=(
                    "The second ordinary node: processor 2 and its twelve "
                    "DIMMs, 3,072 GB. Reaching across from one processor to the "
                    "other's memory already costs extra time on any two-socket "
                    "server, which is why the operating system tracks nodes at "
                    "all."
                ),
                novice=(
                    "The second ordinary node: processor 2 and its twelve memory "
                    "modules, another 3,072 GB. On any server with two processors, "
                    "a program on one processor can use memory that belongs to the "
                    "other, but reaching across takes extra time. That extra time "
                    "is the reason the operating system keeps track of nodes in "
                    "the first place."
                ),
                expert=(
                    "Node 1: CPU 2 and its twelve DIMMs, 3,072 GB. Cross-socket "
                    "access already costs latency, which is why nodes are tracked."
                ),
            ),
        ),
        ServerRegion(
            id="numa-node-2", kind="numanode", label="Node 2 · no CPUs",
            x=78, y=2, w=16, h=6,
            description=L(
                standard=(
                    "The node this twin is about: 2,048 GB of memory and no "
                    "processors. It is how CXL memory appears to software when "
                    "firmware describes it as a separate range. Linux brings it "
                    "online as ordinary system memory, so any program can be "
                    "given pages here without knowing, and ranks it as a slower "
                    "tier so that it can move cold pages in and hot pages out. "
                    "Drawn over the CXL cards and over no processor, because "
                    "that is exactly what it contains. (Dell's card can also be "
                    "presented merged with the DIMMs; the trace follows the "
                    "separate mode.)"
                ),
                novice=(
                    "The node this twin is about. It has 2,048 GB of memory and no "
                    "processors at all. This is how the memory on the CXL "
                    "expansion cards looks to software when the server's firmware "
                    "describes it as a separate range. Linux brings it into use as "
                    "ordinary memory, so any program can be handed pages here "
                    "(pages are the blocks memory is given out in) without knowing "
                    "it. Linux also ranks it as a slower tier, which lets it move "
                    "rarely used pages in and busy pages out. On the map it is "
                    "drawn over the CXL cards and over no processor, because that "
                    "is exactly what it contains. Dell's card can also be set up "
                    "so that its memory is merged with the DIMMs. The trace "
                    "follows the separate mode."
                ),
                expert=(
                    "Node 2: 2,048 GB, no CPUs. CXL memory presented as a separate "
                    "range, onlined by Linux as system RAM and ranked as a slower "
                    "tier for demotion and promotion. Drawn over the cards and no "
                    "processor. (A merged presentation also exists; the trace uses "
                    "the separate one.)"
                ),
            ),
        ),
        ServerRegion(
            id="dimms-cpu1", kind="dimm", label="12 DDR5 DIMMs · 3,072 GB",
            x=6, y=10, w=30, h=10,
            description=L(
                standard=(
                    "Processor 1's twelve DIMM slots, one for each of its "
                    "twelve DDR5 memory channels, here holding 256 GB "
                    "registered DIMMs (RDIMMs, the server kind, with error "
                    "correction). Each channel can run at up to 6,400 MT/s, "
                    "depending on the processor model and how the slots are "
                    "filled. Drawn directly on the processor with nothing "
                    "between, because that is the whole point of a DIMM slot: "
                    "the shortest path to memory there is. There is no "
                    "thirteenth slot."
                ),
                novice=(
                    "The twelve memory slots that belong to processor 1. A DIMM is "
                    "a memory module, and each slot here is wired to one of the "
                    "processor's twelve DDR5 memory channels. In this build each "
                    "holds a 256 GB registered DIMM, or RDIMM, the kind made for "
                    "servers, with error correction. A channel can run at up to "
                    "6,400 MT/s, depending on the processor model and how the "
                    "slots are filled. The slots are drawn right against the "
                    "processor with nothing in between. That is what a DIMM slot "
                    "is for: it is the shortest path to memory there is. There is "
                    "no thirteenth slot."
                ),
                expert=(
                    "CPU 1's twelve slots, one per DDR5 channel, 256 GB RDIMMs "
                    "here, up to 6,400 MT/s depending on processor model and "
                    "population. Drawn on the processor: the shortest path to "
                    "memory. No thirteenth slot."
                ),
            ),
        ),
        ServerRegion(
            id="dimms-cpu2", kind="dimm", label="12 DDR5 DIMMs · 3,072 GB",
            x=38, y=10, w=30, h=10,
            description=L(
                standard=(
                    "Processor 2's twelve DIMM slots, the twin of the other "
                    "bank. Together the 24 slots hold 6,144 GB with the largest "
                    "module Dell lists, which Dell rounds to 6 TB and gives as "
                    "the server's memory maximum. Dell requires all 24 to be "
                    "populated before CXL memory may be added."
                ),
                novice=(
                    "The twelve memory slots that belong to processor 2, matching "
                    "the other bank. With the largest module Dell lists, the 24 "
                    "slots together hold 6,144 GB. Dell rounds that to 6 TB and "
                    "gives it as the most memory the server can have. There is a "
                    "rule attached: Dell requires all 24 slots to be filled before "
                    "any CXL memory may be added."
                ),
                expert=(
                    "CPU 2's twelve slots. 24 slots hold 6,144 GB at the largest "
                    "listed module, Dell's 6 TB maximum. All 24 must be populated "
                    "before CXL is added."
                ),
            ),
        ),
        ServerRegion(
            id="epyc-cpu1", kind="cpu", label="EPYC 9005 · CPU 1 · up to 192 cores",
            x=6, y=22, w=30, h=12,
            description=L(
                standard=(
                    "An AMD EPYC 9005 processor: up to 192 cores and up to "
                    "500 W in this server, with twelve DDR5 memory channels. "
                    "It also provides the PCIe lanes that the CXL cards use; "
                    "the processor family supports all three CXL 2.0 device "
                    "types, and Dell supports only Type 3, memory, on the "
                    "R7725."
                ),
                novice=(
                    "One of the server's two processors, an AMD EPYC 9005. It can "
                    "have up to 192 cores, draws up to 500 W in this server, and "
                    "has twelve channels for DDR5 memory. It also supplies the "
                    "PCIe lanes, the data paths to the expansion slots, that the "
                    "CXL cards use. The CXL 2.0 standard defines three types of "
                    "device, and this processor family supports all of them. On "
                    "the R7725 Dell supports only Type 3, which is memory."
                ),
                expert=(
                    "EPYC 9005: up to 192 cores, up to 500 W here, twelve DDR5 "
                    "channels, and the PCIe lanes the CXL cards use. The family "
                    "supports all three CXL 2.0 device types; Dell supports only "
                    "Type 3 on the R7725."
                ),
            ),
        ),
        ServerRegion(
            id="epyc-cpu2", kind="cpu", label="EPYC 9005 · CPU 2 · up to 192 cores",
            x=38, y=22, w=30, h=12,
            description=L(
                standard=(
                    "The second processor, identical to the first. With both "
                    "sockets filled the server can have 384 cores sharing 24 "
                    "DIMM slots, which is sixteen slots per hundred cores. "
                    "That ratio is why memory, not compute, is the first thing "
                    "this chassis runs out of."
                ),
                novice=(
                    "The second processor, the same as the first. With both "
                    "sockets filled the server can have 384 cores, and they share "
                    "24 memory slots. That is sixteen slots for every hundred "
                    "cores. With so many cores and so few slots, memory is the "
                    "first thing this server runs short of, before it runs short "
                    "of processing power."
                ),
                expert=(
                    "Identical second CPU. 384 cores on 24 slots, sixteen slots "
                    "per hundred cores: the chassis runs out of memory before "
                    "compute."
                ),
            ),
        ),
        ServerRegion(
            id="cxl-link", kind="cxllink", label="CXL link",
            x=70, y=10, w=6, h=36,
            description=L(
                standard=(
                    "The CXL (Compute Express Link) connection from the "
                    "processors to the cards. It uses PCIe wiring and slots, "
                    "and adds a protocol, CXL.mem, that lets the processor "
                    "read and cache a device's memory as its own. In Dell's "
                    "larger build each card sits on an eight-lane port. Drawn "
                    "as a strip between the processor side and the card "
                    "column because every access to that memory crosses it, "
                    "and that crossing is the cost: more latency per access "
                    "and far less bandwidth than a DDR5 channel bank."
                ),
                novice=(
                    "The connection between the processors and the memory cards. "
                    "CXL stands for Compute Express Link. It runs over the same "
                    "wiring and slots as PCIe, the standard for expansion cards, "
                    "and adds a protocol called CXL.mem that lets a processor read "
                    "and cache memory on a device as if it were its own. In Dell's "
                    "larger build each card is on a port with eight lanes. The "
                    "link is drawn as a strip between the processors and the "
                    "column of cards, because every use of that memory has to "
                    "cross it. The crossing is what the extra memory costs. Each "
                    "access takes longer, and far less data can pass each second "
                    "than through a bank of DDR5 channels."
                ),
                expert=(
                    "CXL over PCIe wiring, with CXL.mem letting the CPU read and "
                    "cache device memory as its own. x8 per card in the larger "
                    "build. Every access to that memory crosses it: added latency "
                    "per access and far less bandwidth than a DDR5 channel bank."
                ),
            ),
        ),
        ServerRegion(
            id="cxl-cards", kind="cxlmemory", label="4 CXL cards · 2,048 GB",
            x=78, y=10, w=16, h=12.5,
            description=L(
                standard=(
                    "Dell CXL Memory Expansion Add-In Cards: full-height, "
                    "half-length PCIe cards, each with four RDIMM slots behind "
                    "a CXL controller. This is CXL Type 3, "
                    + term("CXL Type 3", "a device that offers memory and nothing else")
                    + ". Here four cards hold "
                    "four 128 GB RDIMMs each, 2,048 GB, two cards per "
                    "processor; Dell says 256 GB modules cannot be cooled on "
                    "the card and allows at most two cards per processor. "
                    "Dell runs these DIMMs at 4,400 MT/s although they are "
                    "6,400 MT/s parts, and quotes idle CXL latency of up to "
                    "300 ns depending on configuration. Drawn a third the "
                    "area of the DIMM banks because it holds a third as much."
                ),
                novice=(
                    "These are Dell's CXL Memory Expansion Add-In Cards. Each is a "
                    "PCIe expansion card, full height and half length, with four "
                    "slots for memory modules and a controller chip that connects "
                    "them to the CXL link. The standard calls this a Type 3 "
                    "device: one that offers memory and nothing else. In this "
                    "build there are four cards, two for each processor, and each "
                    "holds four 128 GB modules, 2,048 GB in all. Dell sets two "
                    "limits. Modules of 256 GB cannot be cooled on the card, and a "
                    "processor can have at most two cards. Dell runs the modules "
                    "on the card at 4,400 MT/s, although the parts are rated for "
                    "6,400, and quotes a latency for CXL memory of up to 300 "
                    "nanoseconds when idle, depending on configuration. The cards "
                    "are drawn at a third the area of the DIMM banks because they "
                    "hold a third as much memory."
                ),
                expert=(
                    "Dell CXL Memory Expansion Add-In Cards: full-height, "
                    "half-length, four RDIMM slots behind a CXL controller, Type "
                    "3. Four cards of 4 x 128 GB, 2,048 GB, two per processor (the "
                    "maximum); no 256 GB modules on the card for thermal reasons. "
                    "DIMMs run at 4,400 MT/s though rated 6,400; idle CXL latency "
                    "quoted up to 300 ns. Drawn at a third of the DIMM area for a "
                    "third of the capacity."
                ),
            ),
        ),
        ServerRegion(
            id="pcie-slots", kind="riser", label="PCIe Gen5 riser slots",
            x=78, y=24.5, w=16, h=21.5,
            description=L(
                standard=(
                    "The rest of the riser slots: up to eight PCIe Gen5 slots "
                    "in all, for network cards, storage controllers or "
                    "accelerators. The CXL cards occupy four of the same "
                    "slots. Memory is living where expansion cards live, which "
                    "is the sense in which it is outside the DIMM slots, and a "
                    "slot given to memory is a slot not given to something "
                    "else."
                ),
                novice=(
                    "The remaining expansion slots. The server has up to eight "
                    "PCIe Gen5 slots in all, mounted on risers, and they are where "
                    "network cards, storage controllers or accelerators go. The "
                    "CXL memory cards take four of these same slots. This is what "
                    "it means to say the memory is outside the DIMM slots: it is "
                    "living where expansion cards live. It also means that every "
                    "slot given to memory is a slot that cannot be given to "
                    "something else."
                ),
                expert=(
                    "Up to eight PCIe Gen5 riser slots for NICs, storage "
                    "controllers or accelerators; the CXL cards take four. A slot "
                    "given to memory is a slot not given to I/O."
                ),
            ),
        ),
        ServerRegion(
            id="fans", kind="cooling", label="Six hot-plug fans",
            x=6, y=36, w=62, h=4,
            description=L(
                standard=(
                    "Up to six hot-plug fans pull air front to back across the "
                    "drives, processors, DIMMs and cards. Direct liquid "
                    "cooling is an option Dell requires for some processor "
                    "models and configurations. Cooling is also why the CXL "
                    "cards stop at 128 GB modules."
                ),
                novice=(
                    "Up to six fans pull air from the front of the server to the "
                    "back, across the drives, the processors, the memory modules "
                    "and the cards. They are hot-plug, which means one can be "
                    "replaced while the server runs. Direct liquid cooling is an "
                    "option, and Dell requires it for some processor models and "
                    "configurations. Cooling is also the reason the CXL cards take "
                    "nothing larger than 128 GB modules."
                ),
                expert=(
                    "Up to six hot-plug fans, front to back. DLC is required for "
                    "some processor models and configurations. Cooling is also "
                    "what caps the CXL cards at 128 GB modules."
                ),
            ),
        ),
        ServerRegion(
            id="e3s-nvme", kind="storage", label="E3.S NVMe",
            x=6, y=42, w=16, h=7,
            description=L(
                standard=(
                    "The front drive bays. The densest option is 40 EDSFF E3.S "
                    "Gen5 NVMe drives; other backplanes take 2.5-inch or "
                    "3.5-inch drives. In the trace the workload loads from "
                    "here. Note what does not happen here: no part of the "
                    "workload is swapped back to these drives, because the "
                    "overflow lands in CXL memory instead. (E3.S CXL memory "
                    "modules exist from other vendors; Dell's R7725 documents "
                    "describe these bays as NVMe only.)"
                ),
                novice=(
                    "The drive bays at the front. The densest choice is 40 NVMe "
                    "drives in the E3.S shape; other versions of the bay take "
                    "2.5-inch or 3.5-inch drives. In the trace, this is where the "
                    "work is loaded from. Notice what does not happen here. When "
                    "work does not fit in a server's memory, part of it is "
                    "normally swapped out to drives. Here the overflow goes to CXL "
                    "memory, so nothing is swapped back to these drives. Other "
                    "vendors do make CXL memory modules in the E3.S shape, but "
                    "Dell's documents for the R7725 describe these bays as taking "
                    "NVMe drives only."
                ),
                expert=(
                    "Front bays: up to 40 E3.S Gen5 NVMe, or 2.5-inch and 3.5-inch "
                    "backplanes. The workload loads from here and nothing swaps "
                    "back, because overflow lands on CXL. (E3.S CXL modules exist "
                    "elsewhere; Dell documents these bays as NVMe only.)"
                ),
            ),
        ),
        ServerRegion(
            id="boss", kind="boot", label="BOSS boot",
            x=24, y=42, w=16, h=7,
            description=L(
                standard=(
                    "BOSS (Boot Optimized Storage Solution): a small module "
                    "with two mirrored M.2 drives that holds the operating "
                    "system, so that the front bays are all free for data."
                ),
                novice=(
                    "BOSS stands for Boot Optimized Storage Solution. It is a "
                    "small module with two M.2 drives that hold the operating "
                    "system. The two are mirrored, so each holds a full copy. "
                    "Keeping the operating system here leaves every front bay free "
                    "for data."
                ),
                expert=(
                    "BOSS: mirrored M.2 pair for the OS, leaving the front bays "
                    "for data."
                ),
            ),
        ),
        ServerRegion(
            id="ocp-nic", kind="network", label="OCP NIC 3.0",
            x=42, y=42, w=12, h=7,
            description=L(
                standard=(
                    "The network card, in the OCP NIC 3.0 form factor ("
                    + term("OCP NIC 3.0", "an Open Compute Project standard for a card that slides in from the rear without opening the chassis")
                    + "). The R7725 has two "
                    "such positions. Clients reach the workload through it."
                ),
                novice=(
                    "The network card. It is built to OCP NIC 3.0, an Open Compute "
                    "Project standard for a card that slides in from the back of "
                    "the server without opening the chassis. The R7725 has two "
                    "positions for such cards. The people and programs that use "
                    "the workload reach it through this card."
                ),
                expert=(
                    "OCP NIC 3.0, rear-serviceable, two positions. The client path "
                    "to the workload."
                ),
            ),
        ),
        ServerRegion(
            id="idrac", kind="management", label="iDRAC10",
            x=56, y=42, w=12, h=7,
            description=L(
                standard=(
                    "iDRAC10, the integrated Dell Remote Access Controller: a "
                    "small always-on management computer that boots on "
                    "standby power before the host and reports inventory and "
                    "health, including the CXL cards and their DIMMs."
                ),
                novice=(
                    "iDRAC10, the integrated Dell Remote Access Controller. It is "
                    "a small computer inside the server whose job is managing it. "
                    "It is always on, running on standby power, and it starts "
                    "before the main system does. It reports what hardware is "
                    "installed and whether it is healthy, and that includes the "
                    "CXL cards and the memory modules on them."
                ),
                expert=(
                    "iDRAC10: always-on management controller, up on standby power "
                    "before the host, reporting inventory and health including the "
                    "CXL cards and their DIMMs."
                ),
            ),
        ),
        ServerRegion(
            id="psus", kind="power", label="Two hot-plug power supplies",
            x=6, y=52, w=88, h=6,
            description=L(
                standard=(
                    "Two redundant hot-plug supplies. Dell lists ratings from "
                    "800 W to 3,200 W; a build with two 500 W processors, 24 "
                    "large DIMMs and four memory cards needs one of the larger "
                    "ones. The trace uses a 2,400 W pair and illustrative "
                    "wattages that stay under one supply's rating."
                ),
                novice=(
                    "Two power supplies. They are redundant, so the server keeps "
                    "running if one fails, and hot-plug, so one can be replaced "
                    "without switching off. Dell lists ratings from 800 W to 3,200 "
                    "W. A build like this one, with two 500 W processors, 24 large "
                    "memory modules and four memory cards, needs one of the larger "
                    "ratings. The trace uses a pair of 2,400 W supplies. Its "
                    "wattages are illustrative, and they stay below what one "
                    "supply can deliver alone."
                ),
                expert=(
                    "Two redundant hot-plug PSUs, 800 W to 3,200 W listed; this "
                    "build needs a larger rating. The trace uses a 2,400 W pair "
                    "with illustrative wattages under one supply's rating."
                ),
            ),
        ),
    ],
    stats=[
        Stat(label="Processors", value="2x AMD EPYC 9005, up to 192 cores and 500 W each"),
        Stat(label="DIMM slots", value="24 DDR5 RDIMM slots (12 channels per processor, 1 per channel), up to 6,400 MT/s"),
        Stat(label="DIMM maximum", value="6 TB (24 x 256 GB)"),
        Stat(label="CXL", value="CXL 2.0, Type 3 memory devices only, as Dell CXL Memory Expansion Add-In Cards"),
        Stat(label="CXL card", value="Full-height half-length, 4 RDIMM slots, DIMMs run at 4,400 MT/s; at most 2 cards per processor"),
        Stat(
            label="This twin's build",
            value=(
                f"24 x {DIMM_MODULE_GB} GB + {CXL_MODULES} cards x "
                f"({CXL_DIMMS_PER_MODULE} x {CXL_DIMM_GB} GB) = {TOTAL_GB:,} GB "
                "(a build in Dell's technical guide; the workload on it is illustrative)"
            ),
        ),
        Stat(label="CXL latency", value="Idle latency up to 300 ns depending on configuration (Dell's figure)"),
        Stat(label="Drives", value="Up to 40 EDSFF E3.S Gen5 NVMe at the front; 2.5-inch and 3.5-inch options"),
        Stat(label="Expansion", value="Up to eight PCIe Gen5 slots; two OCP NIC 3.0 positions"),
        Stat(label="Power", value="Hot-plug supplies from 800 W to 3,200 W"),
        Stat(label="Cooling", value="Up to six hot-plug fans; direct liquid cooling optional"),
        Stat(label="Management", value="iDRAC10"),
        Stat(label="Availability", value="Announced October 2024; shipping. Dell's CXL card guide lists R7725 support from March 2025"),
    ],
    photo=None,
    sources=[
        SourceLink(
            label="Dell: PowerEdge R7725 spec sheet (2U, EPYC 9005 up to 192 cores, 24 DIMM slots, 6 TB, drive bays, PSUs, iDRAC10; no mention of CXL)",
            url="https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r7725-spec-sheet.pdf",
        ),
        SourceLink(
            label="Dell: PowerEdge R7725 Technical Guide, Rev. A05 (12 channels per CPU, 500 W TDP, CXL 2.0 Type 3 only, the two supported CXL builds and their rules)",
            url="https://www.delltechnologies.com/asset/en-in/products/servers/technical-support/poweredge-r7725-technical-guide.pdf",
        ),
        SourceLink(
            label="Dell: CXL Memory Expansion Add-In Card User's Guide, introduction (card form factor, four RDIMM slots, how firmware presents the memory)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-r7725/cxl_user_guide_amd/Introduction?guid=guid-f82c7eb5-7b85-4923-b237-276503cc7262&lang=en-us",
        ),
        SourceLink(
            label="Dell: CXL card user's guide, server hardware configuration (supported servers, 4,400 MT/s running speed, the 3,072 GB build)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-r7725/cxl_user_guide_amd/server-hardware-configuration?guid=guid-2ac37950-69db-4267-9d59-4ad2b7c8955f&lang=en-us",
        ),
        SourceLink(
            label="Dell: PowerEdge memory page (CXL only on 17G servers in limited configurations; idle CXL latency up to 300 ns)",
            url="https://www.dell.com/en-us/work/lp/hmc-poweredge-memory",
        ),
        SourceLink(
            label="StorageReview: Dell PowerEdge R7725 review (Dell restricts R7725 CXL to Type 3)",
            url="https://www.storagereview.com/review/dell-poweredge-r7725-review-the-swiss-army-knife-of-ai-compute-and-nvme-storage",
        ),
        SourceLink(
            label="ITPro: Dell PowerEdge R7725 review (40 E3.S drives, 6 TB of DDR5, 500 W processors)",
            url="https://www.itpro.com/infrastructure/servers-and-storage/dell-poweredge-r7725-review-a-mighty-amd-rack-server-with-an-astonishing-core-density",
        ),
        SourceLink(
            label="Linux kernel docs: CXL device types (Type 3 memory expander)",
            url="https://docs.kernel.org/driver-api/cxl/devices/device-types.html",
        ),
        SourceLink(
            label="Linux kernel docs: CXL early boot (NUMA nodes from firmware tables, memory tiers)",
            url="https://docs.kernel.org/driver-api/cxl/linux/early-boot.html",
        ),
        SourceLink(
            label="Linux kernel docs: CXL DAX driver (device memory handed to the page allocator)",
            url="https://docs.kernel.org/driver-api/cxl/linux/dax-driver.html",
        ),
        SourceLink(
            label="Linux kernel docs: CXL reclaim and demotion",
            url="https://docs.kernel.org/driver-api/cxl/allocation/reclaim.html",
        ),
        SourceLink(
            label="Linux kernel ABI: /sys/kernel/mm/numa/demotion_enabled",
            url="https://www.kernel.org/doc/Documentation/ABI/testing/sysfs-kernel-mm-numa",
        ),
        SourceLink(
            label="Linux kernel docs: kernel.numa_balancing, memory-tiering mode and the promotion rate limit",
            url="https://docs.kernel.org/admin-guide/sysctl/kernel.html",
        ),
        SourceLink(
            label="Maruf et al., TPP: Transparent Page Placement for CXL-Enabled Tiered-Memory (CPU-less NUMA node; ~100 ns DRAM, ~170-250 ns CXL)",
            url="https://arxiv.org/abs/2206.02878",
        ),
        SourceLink(
            label="Sun et al., Demystifying CXL Memory with Genuine CXL-Ready Systems and Devices (measured latency and bandwidth of real CXL devices)",
            url="https://arxiv.org/abs/2303.15375",
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
MEMORY_INTRO_TITLE = L(
    novice="What happens when a server needs more memory than it has sockets for",
    plain="More memory than the DIMM slots hold, with no change to the application",
    standard="Memory outside the slots: a CXL tier behind 24 full DIMM slots",
    technical="R7725: POST, CXL enumeration, CPU-less node, fill, spill, tier",
    expert="R7725 CXL memory-tiering trace",
)

MEMORY_INTRO = L(
    novice=(
        "This server has 24 sockets for memory and every one is full. Follow "
        "it from switched off to busy. First the ordinary memory wakes up. "
        "Then the server finds more memory on plug-in cards, and the total "
        "climbs past what the sockets alone could ever hold. The operating "
        "system treats the extra as ordinary memory that happens to be "
        "further away. A database bigger than the sockets' memory loads, "
        "overflows onto the cards, and keeps working. Watch two counters "
        "that never move: changes made to the program, and data pushed out "
        "to disk. Then watch the operating system sort things so the "
        "busiest data ends up in the fastest memory."
    ),
    plain=(
        "Power on, and firmware trains 24 DIMMs: 6,144 GB, the most the "
        "slots can hold. Then it finds four CXL memory cards and the total "
        "rises to 8,192 GB. Linux boots and shows the cards' memory as a "
        "third NUMA node with no processors. A 7,200 GB workload "
        "(illustrative) fills the DIMMs, spills 1,200 GB onto that node, "
        "and the kernel then sorts pages so the hot ones are in DIMMs. "
        "Application changes and swap both stay at zero. Play the trace and "
        "watch each stage light the part of the machine doing the work."
    ),
    standard=(
        "Power on, and POST trains 24 DDR5 DIMMs, one per memory channel: "
        "6,144 GB, the R7725's slot ceiling. Firmware then enumerates four "
        "CXL Type 3 add-in cards, and memory online passes that ceiling to "
        "8,192 GB. The OS boots and sees three NUMA nodes, one with no "
        "processors. An illustrative 7,200 GB workload fills the DIMMs "
        "first, spills into CXL memory, and is then sorted by the kernel's "
        "tiering: cold pages demoted, hot pages promoted. "
        "applicationChanges and swappedToDiskGb read zero on every step. "
        "What the cards do not change is physics: memory behind the link "
        "is slower, so the mean access latency follows where the hot pages "
        "sit. Play the trace and watch each stage light the hardware it "
        "runs on."
    ),
    technical=(
        "POST trains 24 channels (memoryOnlineGb 0 to 6,144); CXL "
        "enumeration adds 2,048 GB on four Type 3 AICs; boot yields three "
        "NUMA nodes, one CPU-less; first-touch fills the DIMM nodes, "
        "fallback spills 1,200 GB to node 2 (400 GB hot); tiering migrates "
        "800 GB and takes mean access from 133 to 105 ns (100 / 300 ns "
        "model). applicationChanges = 0, swappedToDiskGb = 0 throughout."
    ),
    expert=(
        "Train 24 channels, enumerate 4 CXL AICs, boot with a CPU-less "
        "node, fill, spill, tier. Zero app changes, zero swap; hot-page "
        "placement sets latency."
    ),
)
