"""Node-anatomy data: a CPU-only server built on one NVIDIA Grace CPU
Superchip, with a strip for the rack it shares a power feed with.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized; favor a correct mental model over exact millimetres (project scope
guardrail).

The upper part of the map is a top-down look into one node, front at the
left, on the 100 x 46 footprint the PowerEdge twins use so the floorplans can
be compared. Grace servers are built by several makers and differ; this
arrangement is this project's, a conventional layout with the one thing
NVIDIA does state, both processors and their memory on a single module,
placed where it carries the lesson. The lower strip is the rack: its power
feed, and the other nodes that share it.

The geometry lessons, all pinned by tests: every memory bank is on the
module (``on_module``), directly beside its own processor with nothing in
between; the module's outline contains only processors, memory and the link
between the processors; nothing else on the map is memory; and there is no
region, and no region kind, for a DIMM slot.

Two regions of kind ``ghost`` sit in the strip below the module. They are
the dashed outline of where the counterfactual node's DIMM slots would be,
labelled as not here and never lit by the trace. The side-by-side view
(``counterfactual.py``) draws that other node by promoting them.
"""

from __future__ import annotations

from .engine import CF_DIMM_GB, CF_DIMM_SLOTS, CPUS_PER_MODULE, MEMORY_GB
from twinkit.glossary import term

from .leveling import L
from .models import NodeAnatomy, NodeRegion, Photo, SourceLink, Stat

# Photographs of real parts, attached to the regions they illustrate. Local
# files under frontend/public/photos, fetched and locked by
# scripts/fetch_images.py (images.json, photos.lock.json); url, caption and
# credit are literals copied from the lock.
PHOTO_GRACE_LPDDR5X_ON_BOARD = Photo(
    url="/photos/grace-lpddr5x-on-board-1600.webp",
    caption=(
        "A Grace processor (the blue package at the bottom, lid off) with its"
        " LPDDR5X memory soldered in rows on both sides, and no DIMM slot "
        "anywhere. This Grace is on a GB200 compute board at COMPUTEX 2024, "
        "beside two Blackwell GPUs (top); the CPU-only Superchip this twin "
        "draws pairs two such processors and has no GPU."
    ),
    credit="极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons",
)

# The only shipped visual is a self-contained schematic drawn for this
# project, not an NVIDIA product image, with an honest credit line.
NODE_ILLO = Photo(
    url="/grace-memory-on-module.svg",
    caption=(
        "Two processors with their memory on one module, beside a board "
        "that reaches the same bandwidth with twenty DIMM slots."
    ),
    credit="Schematic illustration by this project, not an NVIDIA product image",
)

_FAN_DESC = (
    L(
        standard=(
            "One fan in the wall behind the drive bay, pulling air front to rear "
            "across the module and out past the power supplies. The fan count and "
            "the air-cooled layout are this drawing's assumption: Grace servers "
            "come from several makers in air- and liquid-cooled designs, and the "
            "trace does not model cooling beyond counting the fans' watts in the "
            "'rest' column of the ledger. A 500 W module puts its heat in one "
            "place, processors and memory together, so a single cooler or cold "
            "plate covers both."
        ),
        novice=(
            "This is one of a row of fans behind the drive bay. The fans "
            "pull air in at the front of the server, across the processor "
            "module, and out at the back past the power supplies. The "
            "number of fans, and the choice to draw a server cooled by air, "
            "are assumptions made for this drawing. Grace servers are built "
            "by several companies, some cooled by air and some by liquid. "
            "The playback does not work out anything about cooling. It only "
            "counts the electricity the fans use, inside a column of its "
            "sum called the rest. A module that uses 500 watts puts all its "
            "heat in one place, because the processors and their memory sit "
            "together. So one cooler, or one liquid-cooled plate, covers "
            "both."
        ),
        expert=(
            "One fan in the wall behind the drive bay, front-to-rear across "
            "the module. Fan count and air cooling are this drawing's "
            "assumption; cooling is not modelled beyond fan watts in the "
            "ledger's rest column. A 500 W module concentrates CPU and "
            "memory heat under one cooler or cold plate."
        ),
    )
)

_MEM_DESC = (
    L(
        standard=(
            "One bank of LPDDR5X memory, fixed to the module beside the processor "
            "it serves. LPDDR5X (low-power double data rate 5X) is the DRAM "
            "standard used in phones and thin laptops; NVIDIA supplies it here "
            "with ECC (error-correcting code) and calls it co-packaged. NVIDIA's "
            "stated reasons are power and bandwidth: up to 500 GB/s per processor "
            "in about 16 W, which it puts at one-fifth the power of conventional "
            "DDR5, and up to 1,024 GB/s for the Superchip at 240 or 480 GB (up to "
            "768 GB/s at 960 GB). The price is in what is missing. There is no "
            "slot, so no memory can be added after purchase, and a failed memory "
            "device cannot be exchanged on its own. NVIDIA's datasheet answers "
            "the second point with a design claim, that provisioning and error "
            "detection in the co-packaged memory eliminate the need to service "
            "or replace failed memory in the field; the trace's fault is the "
            "case outside that claim. The drawing shows two banks "
            "per processor to make the position clear; the number of memory "
            "packages on a real module is not given in the NVIDIA sources this "
            "twin read."
        ),
        novice=(
            "This is one block of memory. It is fixed permanently to the "
            "module, right beside the processor it serves. The memory is a "
            "type called LPDDR5X, which stands for low-power double data "
            "rate 5X. It is the kind used in phones and thin laptops. "
            "NVIDIA supplies it here with error correction (ECC), which "
            "lets the memory catch and fix small mistakes in stored data, "
            "and calls the arrangement co-packaged. NVIDIA gives two "
            "reasons for the choice: it uses little electricity, and it "
            "moves data fast. NVIDIA states up to 500 gigabytes per second "
            "for each processor using about 16 watts, which it says is "
            "one-fifth of the power of the usual server memory, DDR5. For "
            "the whole module it states up to 1,024 gigabytes per second "
            "when fitted with 240 or 480 GB, and up to 768 when fitted with "
            "960 GB. The cost lies in what is missing. There is no slot. So "
            "no memory can be added after the server is bought, and a "
            "memory chip that fails cannot be swapped by itself. NVIDIA's "
            "datasheet answers that second point with a claim about the "
            "design. It says the memory is set up with spare capacity and "
            "with ways of detecting errors, so that failed memory never "
            "needs servicing or replacing in the field. The fault in the "
            "playback is the case that falls outside that claim. The "
            "drawing shows two blocks for each processor to make their "
            "position clear. The NVIDIA sources this twin read do not say "
            "how many memory packages a real module has."
        ),
        expert=(
            "One bank of co-packaged LPDDR5X with ECC beside its processor. "
            "NVIDIA: up to 500 GB/s per processor in about 16 W, one-fifth "
            "the power of conventional DDR5; up to 1,024 GB/s per Superchip "
            "at 240 or 480 GB, 768 GB/s at 960 GB. No slot: no upgrade, no "
            "per-device replacement. The datasheet claims provisioning and "
            "error detection remove the need to service failed memory in "
            "the field; the trace's fault is the case outside that claim. "
            "Two banks per processor are drawn for clarity; the real "
            "package count is not in the sources read."
        ),
    )
)

_PSU_DESC = (
    L(
        standard=(
            "One of two hot-swap power supplies, drawn in the rear corners. A "
            "supply has a small standby output, live whenever AC is present, and "
            "a main output that turns on when the node is told to power up. The "
            "count and position are this drawing's assumption, and conversion "
            "loss is part of the illustrative 100 W the trace charges to the rest "
            "of the node. NVIDIA states the module takes a 12 V supply."
        ),
        novice=(
            "This is one of two power supplies, drawn in the back corners "
            "of the server. Either one can be replaced while the server is "
            "running. A power supply has two outputs. A small one, called "
            "standby, is live whenever the server is plugged in. The main "
            "one switches on when the server is told to power up. The "
            "number of supplies and where they sit are assumptions made for "
            "this drawing. Some electricity is lost as heat when a supply "
            "converts it, and the playback counts that loss inside the "
            "illustrative 100 watts it allows for the rest of the server. "
            "NVIDIA states that the module takes its power at 12 volts."
        ),
        expert=(
            "One of two hot-swap PSUs: standby output live on AC, main "
            "output on power-up. Count and position are this drawing's "
            "assumption; conversion loss sits in the illustrative 100 W "
            "rest-of-node figure. The module takes 12 V (NVIDIA)."
        ),
    )
)

_RISER_DESC = (
    L(
        standard=(
            (
                "A PCIe riser: "
                + term("riser", "a small board that turns connectors on the main board into card slots at the rear")
                + ". NVIDIA states the Superchip offers up to eight PCIe Gen 5 "
                "x16 interfaces, 128 lanes, which can be split into narrower "
                "links. How many reach slots, and in what form, is the server "
                "maker's choice; the two risers here are illustrative."
            )
        ),
        novice=(
            "This is a riser, a small circuit board that turns connectors "
            "on the main board into slots for add-in cards at the back of "
            "the server. The cards connect over PCIe, the standard link for "
            "expansion cards. NVIDIA states that the module offers up to "
            "eight of the widest PCIe connections, of the fifth generation, "
            "with 128 lanes in all. Each can be split into several narrower "
            "connections. How many of them actually reach a slot, and in "
            "what form, is up to the company that builds the server. The "
            "two risers shown here are illustrative."
        ),
        expert=(
            "PCIe riser. NVIDIA: up to eight PCIe Gen 5 x16 interfaces, 128 "
            "lanes, with bifurcation. How many reach slots is the server "
            "maker's choice; the two risers are illustrative."
        ),
    )
)

_CPU_DESC = (
    L(
        standard=(
            "One of the module's two Grace processors: 72 Arm Neoverse V2 cores, "
            "each with 64 KB instruction and data caches and 1 MB of second-level "
            "cache, on a mesh NVIDIA calls the Scalable Coherency Fabric. NVIDIA's "
            "product page lists 114 MB of shared third-level cache per processor "
            "(228 MB per Superchip); its 2023 architecture post and datasheet said "
            "234 MB per Superchip, which is 117 MB each. The two processors on the "
            "module give 144 cores, which NVIDIA sizes against a two-socket x86 "
            "server. The processor has no memory channels leaving the module: its "
            "LPDDR5X sits beside it, drawn here as the two banks on either side. "
            "At full load the trace charges both processors 468 W together, which "
            "is NVIDIA's 500 W module figure less the memory watts NVIDIA quotes; "
            "the subtraction is this twin's."
        ),
        novice=(
            "This is one of the two Grace processors on the module. It has "
            "72 cores, the units that do the computing, of a design from "
            "Arm called Neoverse V2. Each core has small, fast stores of "
            "its own for recently used data, called caches, and all the "
            "cores are tied together by a grid of connections that NVIDIA "
            "calls the Scalable Coherency Fabric. NVIDIA's product page "
            "lists 114 MB of a larger cache shared by all the cores of one "
            "processor, which makes 228 MB for the module. NVIDIA's "
            "architecture post of 2023 and its datasheet said 234 MB for "
            "the module, which would be 117 MB each. The two processors "
            "together give 144 cores. NVIDIA compares that with a "
            "conventional server that has two x86 processors. No memory "
            "connections leave the module. The processor's memory sits "
            "right beside it, drawn here as the two blocks on either side. "
            "When working flat out, the playback counts 468 watts for the "
            "two processors together. That is NVIDIA's figure of 500 watts "
            "for the module with the memory's watts taken away. The "
            "subtraction is this twin's own."
        ),
        expert=(
            "One of two Grace processors: 72 Neoverse V2 cores (64 KB L1 I "
            "and D, 1 MB L2) on the Scalable Coherency Fabric. L3: 114 MB "
            "per processor on the product page (228 MB per Superchip); the "
            "2023 architecture post and datasheet said 234 MB per "
            "Superchip. 144 cores per module, sized against two-socket x86. "
            "No memory channels leave the module. The trace charges both "
            "processors 468 W at full load: NVIDIA's 500 W less its quoted "
            "memory watts, the twin's subtraction."
        ),
    )
)

# The counterfactual's slots, split evenly between the two processors.
CF_SLOTS_PER_CPU = CF_DIMM_SLOTS // CPUS_PER_MODULE

_GHOST_DESC = L(
    standard=(
        "Not part of this node. The dashed outline marks where memory slots "
        "would sit if the same node kept its memory in DIMMs: the twin's "
        f"counterfactual needs {CF_DIMM_SLOTS} DDR5 slots, {CF_SLOTS_PER_CPU} for "
        f"each processor, to reach the same bandwidth, holding {MEMORY_GB} GB as "
        f"{CF_DIMM_GB} GB modules. On the Grace module that memory is the "
        "LPDDR5X beside each processor, so this node has no slot here and the "
        "trace never lights this outline. The slot count is this twin's "
        "arithmetic, and the position is illustrative. Open the side-by-side "
        "view to see the other node drawn."
    ),
    novice=(
        "This is not part of the server. The dashed outline marks the place "
        "where slots for plug-in memory sticks, called DIMMs, would be if the "
        "same server kept its memory the usual way. The twin's comparison "
        f"server needs {CF_DIMM_SLOTS} slots for DDR5 memory, {CF_SLOTS_PER_CPU} for "
        "each processor, to move data as fast as this one does. They would "
        f"hold {MEMORY_GB} GB as sticks of {CF_DIMM_GB} GB each. On the Grace "
        "module that memory is the LPDDR5X fixed beside each processor. So "
        "this server has no slot here, and the playback never lights this "
        "outline. The number of slots is this twin's own arithmetic, and "
        "where they are drawn is illustrative. Open the side-by-side view to "
        "see the other server drawn."
    ),
    expert=(
        "Not part of this node: where DIMM slots would sit. The "
        f"counterfactual needs {CF_DIMM_SLOTS} DDR5 slots ({CF_SLOTS_PER_CPU} per "
        f"processor) for equal bandwidth, {MEMORY_GB} GB as {CF_DIMM_GB} GB modules. "
        "Never lit. Slot count is the twin's arithmetic; position "
        "illustrative. See the side-by-side view."
    ),
)

ANATOMY = NodeAnatomy(
    id="grace-cpu-superchip",
    name="NVIDIA Grace CPU Superchip · 144 cores with their memory on the module",
    vendor="NVIDIA",
    form_factor="One processor module in a CPU-only server node (node layout illustrative)",
    generation="Grace (Arm Neoverse V2), shipping since 2023; successor Vera announced in full production March 2026, generally available on Oracle's cloud since October 27, 2026",
    year=2023,
    width=100,
    height=60,
    overview=L(
        novice=(
            "A server's processor does its work on data held in memory, "
            "and in almost every server that memory comes as sticks, "
            "called DIMMs, pushed into rows of slots on the main board. "
            "The sticks can be pulled out, replaced or swapped for bigger "
            "ones. This simulation is about a server processor that does "
            "it differently. The NVIDIA Grace CPU Superchip is a single "
            "board, roughly the size of a paperback, carrying two "
            "processors with 72 cores each and all of their memory. The "
            "memory is the low-power kind used in phones, with the error "
            "checking servers need, and it is fixed to the board next to "
            "the processors at the factory. NVIDIA says that memory needs "
            "about a fifth of the power of ordinary server memory for the "
            "same speed. That matters because data centres run out of "
            "power before they run out of floor: if each server draws "
            "less, more of them fit under the same limit. The simulation "
            "fills a rack that has a fixed power limit, first with these "
            "servers and then, on paper, with the same servers using "
            "ordinary memory sticks, and counts how many fit each way. "
            "Then one server's memory fails, and you see what the design "
            "costs: with no slots, no memory can be added later, and the "
            "repair is to replace the whole board, processors included. "
            "The power figures marked as NVIDIA's are NVIDIA's claims. "
            "The rack and the sums are illustrative."
        ),
        plain=(
            "The NVIDIA Grace CPU Superchip is a server processor module: "
            "two 72-core Arm processors and their memory on one board, "
            "drawing 500 W in total by NVIDIA's figure. The memory is "
            "LPDDR5X, a low-power type from phones and laptops, fitted "
            "with error correction and mounted on the module in place of "
            "DIMM (dual in-line memory module) slots. NVIDIA says it "
            "delivers up to 500 GB/s per processor in about 16 W, around "
            "one-fifth the power of conventional DDR5. The trace takes a "
            "rack with a fixed 20,000 W budget (illustrative) and fills "
            "it twice with the same model: with Grace nodes, and with a "
            "counterfactual whose memory sits in DIMM slots. The ledger "
            "is exact: cores plus memory plus the rest equals the node's "
            "watts, and nodes times watts never exceeds the budget. It "
            "comes to 33 nodes against 27. The cost is shown too. DIMM "
            "slots are 0, so memory that can be added later is 0, and a "
            "memory fault is cured by replacing the whole module. "
            "Grace's successor, Vera, is covered at the end."
        ),
        standard=(
            "The NVIDIA Grace CPU Superchip puts two Grace processors, "
            "144 Arm Neoverse V2 cores in all, and their memory on one "
            "module, joined by NVLink-C2C at 900 GB/s. It has shipped "
            "since 2023 in CPU-only servers and supercomputers as well as "
            "beside GPUs. This twin is about one decision in it: the "
            "memory is on the module. Where a conventional server has "
            "DIMM (dual in-line memory module) slots, Grace has LPDDR5X, "
            "the low-power DRAM of phones and laptops, co-packaged with "
            "ECC (error correction) in 240, 480 or 960 GB. NVIDIA states "
            "500 W for the module with its memory, up to 500 GB/s of "
            "memory bandwidth per processor in about 16 W, and that this "
            "is roughly one-fifth the power of conventional DDR5. The "
            "trace turns that into a rack. A feed budgeted at 20,000 W "
            "(illustrative) is filled with Grace nodes, and beside it a "
            "counterfactual rack is filled with the same node whose "
            "memory has been moved into DIMM slots: same cores, same "
            "bandwidth, same everything else. Two identities hold with "
            "no tolerance: coresWatts + memoryWatts + restWatts = "
            "nodeWatts, and rackWatts never exceeds the budget. The "
            "result is 33 nodes against 27. The hero counters are "
            "dimmSlots, which is 0, and memoryUpgradableGb, which is 0 "
            "because of it; both come out of the same memory model that "
            "gives the counterfactual 20 slots and 4,640 GB of headroom. "
            "The second zero is the price, and the trace charges it: one "
            "node's memory fails, and the unit that has to be replaced "
            "is the whole module, 480 GB and 144 cores for one bad "
            "device. NVIDIA's ratio is NVIDIA's claim; the rack, the "
            "rest-of-node watts, the fault and the service times are "
            "illustrative. NVIDIA's broader claim of twice the "
            "performance per watt against x86 servers is not modelled. "
            "The successor, the Vera CPU, was announced as in full "
            "production in March 2026, and NVIDIA's Vera page puts "
            "its LPDDR5X on SOCAMM, detachable and field-replaceable "
            "modules. One caution on the fault: NVIDIA's datasheet says "
            "the co-packaged memory's provisioning and error detection "
            "eliminate the need to service or replace failed memory in "
            "the field, so the fault here is the case NVIDIA's claim "
            "does not cover."
        ),
        technical=(
            "Grace CPU Superchip: 2 x 72 Neoverse V2 on one module, "
            "NVLink-C2C 900 GB/s, LPDDR5X with ECC co-packaged "
            "(240/480/960 GB; up to 1,024 GB/s at 240/480, 768 GB/s at "
            "960), 500 W TDP with memory, up to 8 x PCIe Gen 5 x16 (all "
            "NVIDIA). Shipping since 2023. NVIDIA's memory claim: up to "
            "500 GB/s in about 16 W, about one-fifth the power of "
            "conventional DDR5. The twin's model: memory watts = "
            "bandwidth x cost per GB/s (32 mW LPDDR5X, 160 mW DDR5 at "
            "NVIDIA's ratio); full-load node 468 + 32 + 100 = 600 W; a "
            "same-cores DIMM counterfactual 468 + 160 + 100 = 728 W in "
            "20 DDR5-6400 slots; 20,000 W budget gives 33 vs 27 nodes. "
            "dimmSlots 0 and memoryUpgradableGb 0 are computed; service "
            "unit for one failed memory device is the module (480 GB, "
            "144 cores) vs one DIMM. Rack budget, rest watts, idle "
            "figures, DIMM sizes, fault and service times are "
            "illustrative; NVIDIA's 2x perf/W claim vs x86 is not "
            "modelled. Successor: Vera, 88 Olympus cores, up to 1.2 TB/s "
            "LPDDR5X, full production announced March 2026, on "
            "field-replaceable SOCAMM modules (NVIDIA). NVIDIA's "
            "datasheet claims memory provisioning and error detection "
            "eliminate field memory service; the fault step is the case "
            "outside that claim."
        ),
        expert=(
            "Grace CPU Superchip: 2 x 72 V2, LPDDR5X+ECC co-packaged, "
            "500 W with memory (NVIDIA). Model: 32 W memory vs 160 W in "
            "DIMMs at NVIDIA's 5x; 600 vs 728 W nodes; 33 vs 27 in 20 kW "
            "(illustrative). dimmSlots 0, upgradable 0, service unit = "
            "module (twin's reading; NVIDIA's datasheet says no field "
            "memory service is needed). Vera follows on SOCAMM."
        ),
    ),
    regions=[
        NodeRegion(
            id="drive-bay", kind="storage", label="Drive bay",
            x=0, y=0, w=9, h=46,
            description=(
                L(
                    standard=(
                        "The front drive bay. Which drives a Grace server carries "
                        "is the server maker's choice, and the bay here is "
                        "illustrative: it is drawn because a node needs somewhere "
                        "to boot from, and its watts are part of the 100 W the "
                        "trace charges to the rest of the node. NVMe (Non-Volatile "
                        "Memory Express) drives would attach to the module's PCIe "
                        "lanes like any other device."
                    ),
                    novice=(
                        "This is the space at the front of the server for storage "
                        "drives. Which drives a Grace server has is decided by the "
                        "company that builds the server, so the bay here is "
                        "illustrative. It is drawn because a server needs something to "
                        "start up from. The electricity it uses is counted inside the "
                        "100 watts the playback allows for the rest of the server. Fast "
                        "solid-state drives of the NVMe kind would connect to the "
                        "module's PCIe links, the same way any other add-in device "
                        "does."
                    ),
                    expert=(
                        "Front drive bay, illustrative: the server maker chooses the "
                        "drives, and its watts are inside the trace's 100 W "
                        "rest-of-node figure. NVMe would attach to the module's PCIe "
                        "lanes."
                    ),
                )
            ),
        ),
        *[
            NodeRegion(
                id=f"fan-{i}", kind="cooling", label=f"Fan {i}",
                x=11, y=round(0.3 + 7.6 * (i - 1), 2), w=5, h=6.8,
                description=_FAN_DESC,
            )
            for i in range(1, 7)
        ],
        NodeRegion(
            id="mem-a-1", kind="memory", label="LPDDR5X",
            x=20, y=5, w=9, h=14, on_module=True, description=_MEM_DESC,
        ),
        NodeRegion(
            id="cpu-a", kind="cpu", label="Grace CPU · 72 cores",
            photo=PHOTO_GRACE_LPDDR5X_ON_BOARD,
            x=30, y=5, w=20, h=14, on_module=True, description=_CPU_DESC,
        ),
        NodeRegion(
            id="mem-a-2", kind="memory", label="LPDDR5X",
            x=51, y=5, w=9, h=14, on_module=True, description=_MEM_DESC,
        ),
        NodeRegion(
            id="c2c", kind="c2c", label="NVLink-C2C",
            x=34, y=20, w=12, h=6, on_module=True,
            description=(
                L(
                    standard=(
                        "NVLink-C2C, NVIDIA's chip-to-chip link, joining the "
                        "module's two processors at 900 GB/s so that they behave "
                        "as one 144-core machine. It is a link between "
                        "processors on the same module, not a memory bus: each "
                        "processor reaches its own LPDDR5X directly. The same "
                        "link family joins a Grace processor to a GPU in "
                        "NVIDIA's Grace Hopper and Grace Blackwell parts (see "
                        "DellProMaxGB300/ and DellPowerEdgeXE9712/); on this "
                        "CPU-only module both ends are processors."
                    ),
                    novice=(
                        "This is NVLink-C2C, a link NVIDIA makes for joining one chip "
                        "directly to another. Here it joins the two processors on the "
                        "module at 900 gigabytes per second, so that they work together "
                        "as a single machine with 144 cores. It connects one processor "
                        "to the other and is not a route to memory. Each processor "
                        "reaches its own memory directly. The same kind of link joins a "
                        "Grace processor to a GPU in two other NVIDIA products, Grace "
                        "Hopper and Grace Blackwell, which appear in the "
                        "DellProMaxGB300 and DellPowerEdgeXE9712 twins. On this module "
                        "there is no GPU, and both ends of the link are processors."
                    ),
                    expert=(
                        "NVLink-C2C at 900 GB/s between the module's two processors, "
                        "making one 144-core machine. A CPU-to-CPU link, not a memory "
                        "bus. The same link family joins Grace to a GPU in Grace Hopper "
                        "and Grace Blackwell (DellProMaxGB300/, DellPowerEdgeXE9712/)."
                    ),
                )
            ),
        ),
        NodeRegion(
            id="mem-b-1", kind="memory", label="LPDDR5X",
            x=20, y=27, w=9, h=14, on_module=True, description=_MEM_DESC,
        ),
        NodeRegion(
            id="cpu-b", kind="cpu", label="Grace CPU · 72 cores",
            x=30, y=27, w=20, h=14, on_module=True, description=_CPU_DESC,
        ),
        NodeRegion(
            id="mem-b-2", kind="memory", label="LPDDR5X",
            x=51, y=27, w=9, h=14, on_module=True, description=_MEM_DESC,
        ),
        # Where the counterfactual node's slots would be: outside the module,
        # in the strip below it, one outline for each processor's share.
        NodeRegion(
            id="ghost-ddr5-a", kind="ghost", label="DIMM slots · not here",
            x=20, y=42.5, w=19, h=3.5, description=_GHOST_DESC,
        ),
        NodeRegion(
            id="ghost-ddr5-b", kind="ghost", label="DIMM slots · not here",
            x=41, y=42.5, w=19, h=3.5, description=_GHOST_DESC,
        ),
        NodeRegion(
            id="psu-1", kind="power", label="PSU 1",
            x=64, y=0, w=36, h=8.5, description=_PSU_DESC,
        ),
        NodeRegion(
            id="riser-1", kind="riser", label="PCIe riser",
            x=66, y=9.5, w=34, h=6, description=_RISER_DESC,
        ),
        NodeRegion(
            id="nic", kind="network", label="Network card",
            x=66, y=16.5, w=34, h=6,
            description=(
                L(
                    standard=(
                        "The node's network card, on the module's PCIe lanes. "
                        "What is fitted depends on the system and the server "
                        "maker. The card here is illustrative, and its watts "
                        "are part of the 100 W the trace charges to the rest of "
                        "the node."
                    ),
                    novice=(
                        "This is the server's network card. It connects to the module "
                        "over PCIe, the standard link for add-in cards. Which card is "
                        "fitted depends on the system and on the company that builds "
                        "the server. The card shown here is illustrative. The "
                        "electricity it uses is counted inside the 100 watts the "
                        "playback allows for the rest of the server."
                    ),
                    expert=(
                        "The node's NIC on the module's PCIe lanes; illustrative, with "
                        "its watts inside the 100 W rest-of-node figure."
                    ),
                )
            ),
        ),
        NodeRegion(
            id="bmc", kind="management", label="Management controller",
            x=66, y=23.5, w=34, h=6,
            description=(
                L(
                    standard=(
                        "The baseboard management controller (BMC): a small "
                        "separate computer that wakes on standby power, lets an "
                        "administrator reach the node remotely, powers it on and "
                        "off, and logs hardware faults, including the "
                        "uncorrectable memory errors that start the trace's "
                        "repair. It belongs to the server maker's board, not to "
                        "the Grace module. The trace charges it 10 W on standby "
                        "(illustrative)."
                    ),
                    novice=(
                        "This is the baseboard management controller, or BMC. It is a "
                        "small, separate computer inside the server. It wakes up as "
                        "soon as the server is plugged in, on a trickle of standby "
                        "power. It lets an administrator reach the server from far away "
                        "and switch it on and off. It also keeps a record of hardware "
                        "faults. That includes memory errors that cannot be corrected, "
                        "which are what set off the repair in the playback. The BMC is "
                        "part of the board made by the server's builder and not part of "
                        "the Grace module. The playback counts 10 watts for it on "
                        "standby, an illustrative figure."
                    ),
                    expert=(
                        "BMC: up on standby power, remote access and power control, "
                        "hardware fault logging, including the uncorrectable memory "
                        "errors that start the trace's repair. Part of the server "
                        "maker's board, not the Grace module. 10 W on standby in the "
                        "trace (illustrative)."
                    ),
                )
            ),
        ),
        NodeRegion(
            id="riser-2", kind="riser", label="PCIe riser",
            x=66, y=30.5, w=34, h=6, description=_RISER_DESC,
        ),
        NodeRegion(
            id="psu-2", kind="power", label="PSU 2",
            x=64, y=37.5, w=36, h=8.5, description=_PSU_DESC,
        ),
        NodeRegion(
            id="rack-feed", kind="feed", label="Rack feed · 20,000 W budget",
            x=0, y=50, w=24, h=10,
            description=(
                L(
                    standard=(
                        (
                            "The rack's power feed and its budget: "
                            + term("power budget", "the most the rack may draw, fixed by breakers and upstream distribution")
                            + ". The trace uses 20,000 W, an illustrative figure for an "
                            "air-cooled rack. Every node count in the twin is this number "
                            "divided by a node's full-load watts, rounded down, and the "
                            "trace never lets the rack's total exceed it. A rack normally "
                            "has more mounting positions than its feed can power, which is "
                            "why a design that spends fewer watts on memory fits more "
                            "nodes."
                        )
                    ),
                    novice=(
                        "This is the supply of electricity to the whole rack, and its "
                        "limit. The limit is the most power the rack is allowed to "
                        "draw. It is set by the circuit breakers and by the wiring that "
                        "feeds the rack. The playback uses 20,000 watts, an "
                        "illustrative figure for a rack cooled by air. Every count of "
                        "servers in this twin comes from one sum: that limit, divided "
                        "by the watts one server uses when working flat out, rounded "
                        "down. The playback never lets the rack's total go above the "
                        "limit. A rack usually has more shelf positions than its "
                        "electricity supply can run. That is why a design that spends "
                        "fewer watts on memory fits more servers into the rack."
                    ),
                    expert=(
                        "Rack feed and budget, set by breakers and upstream "
                        "distribution: 20,000 W in the trace (illustrative, "
                        "air-cooled). Node count is budget over full-load node watts, "
                        "floored; the total never exceeds it. Racks are power-limited "
                        "before position-limited, so fewer memory watts means more "
                        "nodes."
                    ),
                )
            ),
        ),
        NodeRegion(
            id="rack-nodes", kind="rack", label="Nodes in the rack",
            x=26, y=50, w=74, h=10,
            description=(
                L(
                    standard=(
                        "The rack's nodes, each one the same as the node drawn "
                        "above. The trace racks one, measures it at 600 W under "
                        "full load, and then fills the rack to 33, which draw "
                        "19,800 W. A 34th would take the total to 20,400 W and "
                        "is refused. The counterfactual rack, built from the "
                        "same node with its memory in DIMM slots at 728 W, stops "
                        "at 27. For scale, NVIDIA's announcement of the "
                        "Isambard 3 supercomputer gives 384 Grace CPU Superchips "
                        "in under 270 kW, about 700 W for each including "
                        "everything around it. The twin's rack and node figures "
                        "are illustrative and are not Isambard's."
                    ),
                    novice=(
                        "These are the servers in the rack, called nodes. Each one is "
                        "the same as the server drawn above. The playback puts one in "
                        "the rack and measures it at 600 watts when working flat out. "
                        "Then it fills the rack with 33, which together draw 19,800 "
                        "watts. A 34th would bring the total to 20,400 watts, over the "
                        "limit, so it is refused. The comparison rack uses the same "
                        "server with its memory moved into ordinary plug-in slots. That "
                        "server draws 728 watts, and the rack stops at 27. For a sense "
                        "of scale, NVIDIA's announcement of a supercomputer called "
                        "Isambard 3 gives 384 Grace modules in under 270 kilowatts, "
                        "about 700 watts for each module together with everything "
                        "around it. The figures for the twin's rack and server are "
                        "illustrative and are not Isambard's."
                    ),
                    expert=(
                        "The rack's nodes. One measures 600 W at full load; 33 draw "
                        "19,800 W; a 34th (20,400 W) is refused. The DIMM "
                        "counterfactual at 728 W stops at 27. Scale: Isambard 3, 384 "
                        "Superchips in under 270 kW, about 700 W each all-in (NVIDIA). "
                        "The twin's figures are illustrative, not Isambard's."
                    ),
                )
            ),
        ),
    ],
    stats=[
        Stat(label="Status", value="Shipping since 2023. Successor Vera: in full production per NVIDIA, March 2026; generally available on Oracle's cloud, October 27, 2026"),
        Stat(label="Memory service", value="NVIDIA's datasheet: provisioning and error detection eliminate the need to service or replace failed memory in the field. The trace's fault is the case outside that claim"),
        Stat(label="Cores", value="144 Arm Neoverse V2, as two 72-core processors on one module (NVIDIA)"),
        Stat(label="Memory", value="LPDDR5X with ECC, co-packaged: 240, 480 or 960 GB (NVIDIA)"),
        Stat(label="Memory bandwidth", value="Up to 1,024 GB/s at 240 or 480 GB; up to 768 GB/s at 960 GB (NVIDIA)"),
        Stat(label="Memory power", value="Up to 500 GB/s in about 16 W; about one-fifth of conventional DDR5 (NVIDIA's claim)"),
        Stat(label="Module power", value="500 W including memory, 12 V supply (NVIDIA)"),
        Stat(label="DIMM slots", value="0: the memory is on the module"),
        Stat(label="Memory upgradable in the field", value="0 GB: capacity is fixed when the module is ordered"),
        Stat(label="Processor link", value="NVLink-C2C, 900 GB/s between the two processors (NVIDIA)"),
        Stat(label="Expansion", value="Up to 8 x PCIe Gen 5 x16, 128 lanes (NVIDIA)"),
        Stat(label="Node and rack", value="Layout, 100 W rest-of-node and 20,000 W budget are illustrative"),
    ],
    photo=NODE_ILLO,
    sources=[
        SourceLink(
            label="NVIDIA: Grace CPU Superchip product page (cores, cache, LPDDR5X sizes and bandwidth, 500 W, 16 W per 500 GB/s, one-fifth of DDR5, PCIe)",
            url="https://www.nvidia.com/en-us/data-center/grace-cpu-superchip/",
        ),
        SourceLink(
            label="NVIDIA developer blog, 2023: Grace CPU Superchip architecture in depth (co-packaged LPDDR5X with ECC, 500 W TDP with memory, one-eighth the power per GB/s vs eight-channel DDR5)",
            url="https://developer.nvidia.com/blog/nvidia-grace-cpu-superchip-architecture-in-depth",
        ),
        SourceLink(
            label="NVIDIA press release, May 21, 2023: Isambard 3, 384 Grace CPU Superchips in under 270 kW",
            url="https://nvidianews.nvidia.com/news/nvidia-grace-drives-wave-of-new-energy-efficient-arm-supercomputers",
        ),
        SourceLink(
            label="ServeTheHome: Isambard 3 at ISC 2023 (144 cores per Superchip, about 700 W each all-in by the author's estimate)",
            url="https://www.servethehome.com/nvidia-notches-a-modest-grace-superchip-win-at-isc-2023-arm-hpe/",
        ),
        SourceLink(
            label="NVIDIA press release, March 16, 2026: Vera CPU, 88 Olympus cores, up to 1.2 TB/s LPDDR5X, in full production, partners in the second half of 2026",
            url="https://nvidianews.nvidia.com/news/nvidia-launches-vera-cpu-purpose-built-for-agentic-ai",
        ),
        SourceLink(
            label="Inside Deep Tech, September 2026: SOCAMM guide (third-party; Grace's memory described as soldered, a bad package as a board event)",
            url="https://www.insidedeeptech.com/socamm-lpddr5x-ai-server-memory-full-guide/",
        ),
        SourceLink(
            label="NVIDIA: Grace CPU Superchip datasheet, October 2023, archived copy of a reseller mirror (co-packaged memory's provisioning and error detection eliminate the need to service or replace failed memory in the field; 500 W module; 234 MB L3)",
            url="https://web.archive.org/web/20251029203700/https://www.amax.com/content/files/2023/12/NVIDIA_Grace_CPU_Superchip_Datasheet.pdf",
        ),
        SourceLink(
            label="NVIDIA: Vera CPU product page (LPDDR5X on SOCAMM, detachable and field-replaceable modules with upgradable capacity; up to 1.5 TB)",
            url="https://www.nvidia.com/en-us/data-center/vera-cpu/",
        ),
        SourceLink(
            label="NVIDIA and Oracle press release, October 27, 2026: Vera CPUs generally available on Oracle Cloud Infrastructure",
            url="https://nvidianews.nvidia.com/news/nvidia-and-oracle-expand-nvidia-vera-rubin-to-multi-gigawatt-scale-and-bring-nvidia-vera-cpu-to-oracle-cloud-infrastructure",
        ),
        SourceLink(
            label="NVIDIA blog, August 27, 2026: Vera shipping; first Vera CPU server delivered to AWS, after Oracle, Anthropic, OpenAI and SpaceXAI",
            url="https://blogs.nvidia.com/blog/vera-cpu-delivery/",
        ),
        SourceLink(
            label="ServeTheHome, March 24, 2025: Micron SOCAMM beside Grace processors on GB300 boards at GTC 2025",
            url="https://www.servethehome.com/micron-socamm-memory-powers-next-gen-nvidia-grace-gb300-servers/",
        ),
        SourceLink(
            label="Green et al., Cray User Group 2025: Evaluation of the NVIDIA Grace Superchip in the HPE/Cray XD Isambard 3 supercomputer (six racks of 64 XD224 servers, 256 GB LPDDR5X per node, 240 GB usable)",
            url="https://cug.org/proceedings/cug2025_proceedings/includes/files/pap139s2-file1.pdf",
        ),
        SourceLink(
            label="Tom's Hardware, March 22, 2023: NVIDIA says Grace systems ship in the second half of 2023; Grace in production and sampling",
            url="https://www.tomshardware.com/news/nvidia-ceo-jensen-huang-grace-delay",
        ),
        SourceLink(
            label="Supermicro press release, October 18, 2023: shipments begin for its NVIDIA MGX family, which lists Grace CPU Superchip servers",
            url="https://ir.supermicro.com/news/news-details/2023/Supermicro-Starts-Shipments-of-NVIDIA-GH200-Grace-Hopper-Superchip-Based-Servers-the-Industrys-First-Family-of-NVIDIA-MGX-Systems/default.aspx",
        ),
    ],
)


# The landing page's prose, leveled by the same mechanism as everything
# else; the frontend renders whatever it is sent.
WATTS_INTRO_TITLE = L(
    novice="What a server gains and gives up when its memory is built onto the processor",
    plain="What it buys, and costs, to put a server's memory on the processor module",
    standard="What happens to a rack's power budget when the memory is on the module",
    technical="Grace CPU Superchip: the node ledger, the rack budget, and the service unit",
    expert="Grace CPU Superchip rack-power trace",
)

WATTS_INTRO = L(
    novice=(
        "Most servers hold their memory on sticks that plug into slots. "
        "This server processor has its memory built onto the same board "
        "as its two processors, using the low-power memory found in "
        "phones. Play the timeline. A rack with a fixed power limit is "
        "filled with these servers, and beside it the same sums are done "
        "for a version with ordinary memory sticks, so you can see how "
        "many servers fit each way. Then one server's memory fails, and "
        "you see the cost: the whole board has to be replaced, and no "
        "memory can ever be added. NVIDIA's power claim is labelled as "
        "NVIDIA's. The rack, the fault and the timings are illustrative."
    ),
    plain=(
        "The Grace CPU Superchip carries two 72-core processors and "
        "their LPDDR5X memory on one module, with no DIMM slots. The "
        "trace measures one node's watts as cores plus memory plus the "
        "rest, fills a 20,000 W rack with such nodes, and runs the same "
        "model for a node with its memory in DIMM slots. The counters to "
        "watch are DIMM slots and upgradable memory, both 0, and nodes "
        "within the budget for each design. A memory fault near the end "
        "shows the price. NVIDIA's one-fifth memory-power figure is "
        "NVIDIA's claim; the rack arithmetic is illustrative."
    ),
    standard=(
        "The Grace CPU Superchip has shipped since 2023: two 72-core "
        "Arm processors and their LPDDR5X on one 500 W module. The trace "
        "takes a rack with a fixed power budget, measures one node as "
        "coresWatts + memoryWatts + restWatts, and fills the rack until "
        "one more node would break the budget. The cf fields run the "
        "same node through the same model with its memory in DIMM slots "
        "at the power ratio NVIDIA claims. dimmSlots and "
        "memoryUpgradableGb are computed and are zero; the first is why "
        "33 nodes fit where 27 would, and the second is the price, "
        "which the trace charges when a memory fault takes the whole "
        "module out. The budget, the rest-of-node watts, the fault and "
        "the timings are illustrative."
    ),
    technical=(
        "Shipping since 2023. Trace: empty rack, node racked, standby, "
        "rails up, full load (468 + 32 + 100 = 600 W), fill to 33 "
        "nodes, 34th refused, uncorrectable memory fault, whole-module "
        "swap (max cycleCost), steady. cf* fields are a same-cores DIMM "
        "counterfactual at NVIDIA's claimed 5x memory power: 728 W, 27 "
        "nodes. dimmSlots and memoryUpgradableGb computed 0. Budget, "
        "rest watts, fault and timings illustrative."
    ),
    expert=(
        "Grace CPU Superchip: node ledger, 20 kW rack fill, memory "
        "fault. DIMM counterfactual alongside at NVIDIA's ratio. "
        "Illustrative numbers."
    ),
)


# --- the trace's premise, said up front (DCI-020 verdict: relabel) ----------
# The fault and swap steps are a what-if. NVIDIA's datasheet says the case
# should not arise, so the page says so above the fold and under the hero
# counter, not only inside the two steps. See trace_decision.json.
PREMISE_SOURCE = next(
    s for s in ANATOMY.sources if "NVIDIA_Grace_CPU_Superchip_Datasheet" in s.url
)

PREMISE_TITLE = L(
    novice="The broken-memory part of this story is a what-if",
    standard="The memory fault and the module swap are the twin's what-if",
    expert="Fault and swap: counterfactual to NVIDIA's claim",
)

PREMISE = L(
    novice=(
        "Near the end, one server's memory breaks and the whole processor "
        "board is replaced. Nobody has reported that happening. This "
        "project made it up as a what-if, to show what the design would cost if a repair "
        "were ever needed. NVIDIA says the opposite: its datasheet says the "
        "memory is built so that failed memory does not need to be "
        "serviced or replaced on site. NVIDIA does not say what happens if "
        "that is not enough, and this project could not check the claim "
        "either way. Treat the fault, the swap and their times as a "
        "question asked of the design, not as a record of what these "
        "servers do."
    ),
    standard=(
        "Steps 8 and 9 play a memory fault that costs the whole module. "
        "That is a what-if, not a reported event. NVIDIA's datasheet says "
        "the co-packaged memory \"employs a novel provisioning and "
        "error-detection technique, which eliminates the need to service "
        "or replace failed memory in the field\". The trace takes the case "
        "that claim does not cover; NVIDIA describes no such case and no "
        "field procedure, and the twin could not test the claim. The "
        "fault, the swap and the 120 minutes are illustrative."
    ),
    expert=(
        "Fault and module swap are a what-if against NVIDIA's datasheet "
        "(\"eliminates the need to service or replace failed memory in the "
        "field\"). Not a reported event; times illustrative."
    ),
)

# One line, shown directly under the hero counter.
HERO_CAPTION = L(
    novice=(
        "Zero slots saves power. The repair shown near the end is a "
        "what-if this project made up: NVIDIA says this memory never needs "
        "repair on site."
    ),
    standard=(
        "Zero slots is the saving. The module swap later in the trace is "
        "the twin's what-if; NVIDIA's datasheet says failed memory needs "
        "no field service."
    ),
    expert="0 slots: the saving. Swap is a what-if; NVIDIA claims no field memory service.",
)
