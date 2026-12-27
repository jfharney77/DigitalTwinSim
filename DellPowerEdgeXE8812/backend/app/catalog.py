"""Component catalog for the PowerEdge XE8812 twin: backend data, not
frontend code, exactly like the other rack twins. Categories map onto the
anatomy's regions via ``region_ids`` so the UI can light up where an option
physically lives. Copy is written for a technically skilled reader new to
liquid-cooled HPC: Dell and NVIDIA vocabulary (NVL4, CDU, SuperNIC, ORv3,
HBM4, MPI) is spelled out on first use.

The XE8812 was announced on June 22, 2026 and Dell says it will be globally
available in early 2027. Dell's own figures are labeled as Dell's; NVIDIA
platform figures as NVIDIA's; everything else is illustrative. Where a
configuration detail is not published (boards per tray, NICs per board,
in-rack or in-row CDU), the option says so rather than inventing it.
"""

from __future__ import annotations

from twinkit.glossary import term

from .anatomy import BOARDS
from .leveling import L
from .models import CatalogCategory, CatalogOption

_GPUS = [f"gpu{g}-{b}" for b in BOARDS for g in range(1, 5)]
_CPUS = [f"cpu-{b}" for b in BOARDS]
_NVLINK = [f"nvlink-{b}" for b in BOARDS]
_NICS = [f"nic-{b}" for b in BOARDS]
_BRANCHES = [f"branch-{b}" for b in BOARDS]
_SENSORS = [f"sensor-{b}" for b in BOARDS]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Rack platform",
        blurb=(
            "One rack, built as a single liquid-cooled system: up to 144 GPUs "
            "in Dell's PowerRack 9100, an ORv3-style rack (Open Rack version "
            "3, the Open Compute Project's rack standard)."
        ),
        limits="Up to 144 GPUs (36 NVL4 boards) per rack (Dell); boards per tray not published",
        region_ids=["supply-manifold", "return-manifold", "power-shelves"],
        options=[
            CatalogOption(
                id="xe8812-powerrack-9100",
                name="PowerEdge XE8812 in PowerRack 9100",
                summary=(
                    "The announced configuration: fanless compute trays "
                    "carrying Vera Rubin NVL4 boards, up to 144 GPUs per "
                    "rack, more than 300 kW supported (Dell's figures)."
                ),
                details=L(
                    standard=(
                        "Dell announced the XE8812 on June 22, 2026 in the "
                        "PowerRack 9100, which it describes as an ORv3-style "
                        "rack built on open standards, and says the platform "
                        "will be globally available in early 2027. The rack is "
                        "delivered as a system: trays, manifolds, busbar and "
                        "management integrated before it arrives. The tray "
                        "layout (how many NVL4 boards share a tray, and the "
                        "tray height) has not been published; this twin draws "
                        "four boards of the 36 a full rack holds and does not "
                        "draw trays."
                    ),
                    novice=(
                        "Dell announced the XE8812 on June 22, 2026. It comes in a rack "
                        "called the PowerRack 9100, which Dell describes as an ORv3-style "
                        "rack built on open standards, meaning it follows a shared "
                        "industry design and not a Dell-only one. Dell says it will be "
                        "available worldwide in early 2027. The rack arrives as one "
                        "finished system. The trays of computers, the pipes that share "
                        "out the coolant (manifolds), the power bar that runs up the rack "
                        "(busbar) and the management equipment are all put together "
                        "before delivery. Dell has not published how the trays are laid "
                        "out: how many NVL4 boards share a tray, or how tall a tray is. "
                        "So this twin draws four boards out of the 36 a full rack holds, "
                        "and does not draw trays at all."
                    ),
                    expert=(
                        "Announced June 22, 2026 in the ORv3-style PowerRack 9100; global "
                        "availability early 2027 (Dell). Delivered integrated: trays, "
                        "manifolds, busbar, management. Tray layout unpublished; the twin "
                        "draws four of 36 boards and no trays."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="nvl4-board",
        name="Vera Rubin NVL4 board",
        blurb=(
            "The unit the rack is built from: four Rubin GPUs and two Vera "
            "CPUs joined on one board, the whole NVLink domain."
        ),
        limits="4 GPUs + 2 CPUs per board (NVIDIA platform); 36 boards per 144-GPU rack",
        region_ids=_GPUS + _CPUS + _NVLINK,
        options=[
            CatalogOption(
                id="vr-nvl4",
                name="NVIDIA Vera Rubin NVL4",
                summary=(
                    "Four Rubin GPUs and two Vera CPUs on one board, with "
                    "native FP64 for simulation codes."
                ),
                details=L(
                    standard=(
                        "NVL4 is NVIDIA's HPC-oriented board: its predecessor, "
                        "GB200 NVL4, joined four Blackwell GPUs and two Grace "
                        "CPUs, and Vera Rubin NVL4 keeps the four-and-two shape "
                        "(NVIDIA partners describe scalable units of 288 NVL4 "
                        "nodes carrying 1,152 Rubin GPUs and 576 Vera CPUs). "
                        "The NVLink domain is the board: four GPUs, no NVLink "
                        "switch trays. NVIDIA's June 2026 announcement stresses "
                        "native FP64 (double-precision) performance, the "
                        "arithmetic most scientific simulation still needs. "
                        "NVIDIA has not published the board's internal link "
                        "topology."
                    ),
                    novice=(
                        "NVL4 is the board NVIDIA builds for scientific computing. The "
                        "earlier version, GB200 NVL4, joined four Blackwell graphics "
                        "processors (GPUs) and two Grace main processors (CPUs). Vera "
                        "Rubin NVL4 keeps the same four-and-two shape with the newer "
                        "chips. NVIDIA's partners describe building blocks of 288 of "
                        "these boards, holding 1,152 Rubin GPUs and 576 Vera CPUs. NVLink "
                        "is NVIDIA's very fast private link between GPUs. Here it joins "
                        "only the four GPUs on one board, and there are no separate "
                        "NVLink switch trays. NVIDIA's June 2026 announcement stresses "
                        "native FP64 performance. FP64 means double-precision arithmetic, "
                        "numbers kept to about sixteen digits, which most scientific "
                        "simulation still needs. NVIDIA has not published how the links "
                        "inside the board are wired."
                    ),
                    expert=(
                        "NVIDIA's HPC board: four Rubin GPUs, two Vera CPUs, following "
                        "GB200 NVL4. Partner scalable units are 288 nodes, 1,152 GPUs, "
                        "576 CPUs. The NVLink domain is the board; no switch trays. "
                        "Native FP64 is stressed in the June 2026 announcement. Internal "
                        "link topology unpublished."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="gpu",
        name="GPUs and GPU memory",
        blurb="NVIDIA Rubin: the arithmetic, and the HBM4 stacks that feed it.",
        limits="4 per board, up to 144 per rack",
        region_ids=_GPUS,
        options=[
            CatalogOption(
                id="rubin",
                name="NVIDIA Rubin GPU",
                summary=(
                    "NVIDIA quotes up to 288 GB of HBM4 per GPU; Dell quotes "
                    "50% more GPU memory than the prior generation."
                ),
                details=L(
                    standard=(
                        "HBM4 ("
                        + term("HBM4", "fourth-generation high-bandwidth memory")
                        + ") is DRAM "
                        "stacked beside the GPU die on the same package; NVIDIA "
                        "quotes up to 288 GB per Rubin GPU and up to 22 TB/s of "
                        "aggregate bandwidth. For simulation codes the memory is "
                        "often the constraint that decides whether a problem "
                        "fits, and Dell's pitch is running the largest models "
                        "and simulations entirely in memory. Every Rubin GPU in "
                        "the XE8812 is cold-plated; Dell describes the GPUs and "
                        "CPUs as 100% direct liquid-cooled."
                    ),
                    novice=(
                        "A GPU, or graphics processor, is the chip that does the heavy "
                        "calculation, and it works on data held in its own memory. HBM4 "
                        "is the fourth generation of high-bandwidth memory: memory chips "
                        "stacked right beside the GPU inside the same package, so data "
                        "moves between them very quickly. NVIDIA quotes up to 288 GB of "
                        "it for each Rubin GPU, and up to 22 TB a second of total data "
                        "flow. For simulation programs, memory is often what decides "
                        "whether a problem fits at all. Dell's pitch is that the largest "
                        "models and simulations can run entirely in memory. Every Rubin "
                        "GPU in the XE8812 has a cold plate on it, a metal block with "
                        "coolant running through. Dell describes the GPUs and CPUs as "
                        "100% direct liquid-cooled."
                    ),
                    expert=(
                        "Up to 288 GB HBM4 per GPU and up to 22 TB/s aggregate bandwidth "
                        "(NVIDIA). Memory often decides whether a simulation fits; Dell's "
                        "pitch is fully in-memory runs. Every GPU is cold-plated; GPUs "
                        "and CPUs are 100% direct liquid-cooled per Dell."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cpu",
        name="Host processors",
        blurb="Two NVIDIA Vera CPUs per board, coherently attached to the GPUs.",
        limits="2 per board; 176 cores per board (Dell), 88 per Vera (NVIDIA)",
        region_ids=_CPUS,
        options=[
            CatalogOption(
                id="vera",
                name="NVIDIA Vera CPU",
                summary=(
                    "88 Arm-based Olympus cores each; two per board is the "
                    "176 cores Dell quotes, up from 144."
                ),
                details=L(
                    standard=(
                        "Vera is NVIDIA's second-generation data-center CPU, "
                        "following Grace (72 cores, hence the prior "
                        "generation's 144 per board). NVIDIA specifies 88 "
                        "custom Olympus cores with 176 threads and up to 1.5 TB "
                        "of LPDDR5X memory on SOCAMM modules (small, replaceable "
                        "low-power memory modules). NVLink-C2C, "
                        + term("NVLink-C2C", "a coherent chip-to-chip link NVIDIA quotes at 1.8 TB/s")
                        + ", lets CPU "
                        "and GPU share memory; Dell quotes 50% more memory per "
                        "socket than the prior generation."
                    ),
                    novice=(
                        "A CPU is the general-purpose processor that runs the programs "
                        "and feeds work to the GPUs. Vera is NVIDIA's second data-centre "
                        "CPU. The first, Grace, had 72 cores, which is why the previous "
                        "generation had 144 on a board. NVIDIA says Vera has 88 Olympus "
                        "cores of its own design, able to run 176 threads of work, and up "
                        "to 1.5 TB of LPDDR5X memory. That memory comes on SOCAMM "
                        "modules: small, low-power memory boards that can be replaced. A "
                        "link called NVLink-C2C connects the CPU straight to the GPU. "
                        "NVIDIA quotes it at 1.8 TB a second, and it lets the two chips "
                        "share memory. Dell quotes 50% more memory per processor than the "
                        "generation before."
                    ),
                    expert=(
                        "NVIDIA's second data-center CPU after Grace (72 cores). 88 "
                        "Olympus cores, 176 threads, up to 1.5 TB LPDDR5X on SOCAMM. "
                        "NVLink-C2C at 1.8 TB/s gives coherent CPU-GPU memory sharing. "
                        "Dell: 50% more memory per socket than the prior generation."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="scale-out",
        name="Scale-out networking",
        blurb=(
            "Where the small NVLink domains become one machine: SuperNICs on "
            "every board, and the fabric they join."
        ),
        limits="NIC count per NVL4 board not published",
        region_ids=_NICS,
        options=[
            CatalogOption(
                id="cx9-quantum-x800",
                name="ConnectX-9 SuperNICs on Quantum-X800 InfiniBand",
                summary=(
                    "The fabric Dell names for NERSC's Doudna: lossless, "
                    "credit-based InfiniBand at 800 Gb/s per port."
                ),
                details=L(
                    standard=(
                        "A SuperNIC is "
                        + "NVIDIA's name for a network adapter built for GPU traffic"
                        + ", doing RDMA (remote direct memory "
                        "access: moving data into another node's memory without "
                        "either CPU). NVIDIA names ConnectX-9 for the Vera Rubin "
                        "NVL4 platform and quotes 1.6 Tb/s of network bandwidth "
                        "per Rubin GPU for the Rubin platform. Quantum-X800 "
                        "InfiniBand is lossless by construction, since no sender "
                        "transmits without a credit, which is what MPI "
                        "collectives want; the QuantumX800 twin is that fabric's "
                        "story."
                    ),
                    novice=(
                        "A network card connects a computer to the network. SuperNIC is "
                        "NVIDIA's name for a network card built for GPU traffic. It does "
                        "RDMA, remote direct memory access, which means it puts data "
                        "straight into another machine's memory without either machine's "
                        "main processor handling it. NVIDIA names the ConnectX-9 card for "
                        "the Vera Rubin NVL4 platform and quotes 1.6 Tb a second of "
                        "network capacity for each Rubin GPU on the Rubin platform. "
                        "Quantum-X800 InfiniBand is the network those cards plug into "
                        "here. It never drops data, because no sender may transmit until "
                        "the receiver has told it there is room; that permission is "
                        "called a credit. Scientific programs that pass messages between "
                        "many machines with MPI want exactly that. This repo's "
                        "QuantumX800 twin tells that network's story."
                    ),
                    expert=(
                        "ConnectX-9 SuperNICs (RDMA) are NVIDIA's adapter for Vera Rubin "
                        "NVL4; 1.6 Tb/s of network bandwidth per Rubin GPU is quoted for "
                        "the Rubin platform. Quantum-X800 InfiniBand is credit-based and "
                        "lossless by construction, which suits MPI collectives. See the "
                        "QuantumX800 twin."
                    ),
                ),
            ),
            CatalogOption(
                id="cx9-spectrum-x",
                name="ConnectX-9 SuperNICs on Spectrum-X Ethernet",
                summary=(
                    "The Ethernet alternative for sites that run AI and "
                    "general workloads on one network."
                ),
                details=L(
                    standard=(
                        "Spectrum-X is NVIDIA's Ethernet platform for AI "
                        "fabrics, with congestion control and adaptive routing "
                        "doing in time what InfiniBand's credits do by "
                        "construction; the SN6000 twin models it. Dell's "
                        "release names InfiniBand for Doudna; Ethernet for the "
                        "XE8812 is listed here as the general NVIDIA option, not "
                        "as a configuration Dell has published."
                    ),
                    novice=(
                        "Ethernet is the ordinary kind of network that most computers "
                        "use. Spectrum-X is NVIDIA's version of it built for AI. Plain "
                        "Ethernet can drop data when it gets crowded. Spectrum-X avoids "
                        "that by watching for crowding and steering traffic around it as "
                        "it happens, where InfiniBand prevents it in advance with its "
                        "credit system. This repo's SN6000 twin shows how. Note what is "
                        "and is not published. Dell's announcement names InfiniBand for "
                        "the Doudna supercomputer. Ethernet for the XE8812 is listed here "
                        "as NVIDIA's general alternative. It is not a setup Dell has "
                        "published."
                    ),
                    expert=(
                        "NVIDIA's Ethernet AI fabric: congestion control and adaptive "
                        "routing achieve in time what InfiniBand's credits do by "
                        "construction (the SN6000 twin). Listed as the general NVIDIA "
                        "option; Dell's release names only InfiniBand, for Doudna."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="liquid-cooling",
        name="Liquid cooling",
        blurb=(
            "The only cooling there is: cold plates on every hot part, a "
            "branch per board, manifolds, and the coolant plant."
        ),
        limits="Fanless, 100% direct liquid-cooled CPUs and GPUs (Dell)",
        region_ids=_BRANCHES + ["supply-manifold", "return-manifold", "cdu"],
        options=[
            CatalogOption(
                id="dlc-fanless",
                name="Fanless direct liquid cooling",
                summary=(
                    "Cold plates carry every watt; there is no fan to fall "
                    "back on and no air path to size."
                ),
                details=L(
                    standard=(
                        "DLC (direct liquid cooling) presses a cold plate, a "
                        "copper block with coolant channels, onto each hot "
                        "package. Most liquid-cooled servers still keep fans for "
                        "the parts without plates: memory, NICs, drives, power "
                        "conversion. Dell describes the XE8812 as fanless, so "
                        "its trays have no air path at all. The gains are "
                        "density, silence, no fan power, and heat that sits in "
                        "one pipe where warm-water cooling or reuse can take it; "
                        "the cost is that the loop is the only cooling, so "
                        "commissioning checks every branch before power and "
                        "operations treat flow as a hard precondition."
                    ),
                    novice=(
                        "Direct liquid cooling, or DLC, presses a cold plate onto each "
                        "hot chip. A cold plate is a copper block with channels inside "
                        "that coolant flows through, carrying the heat away. Most "
                        "liquid-cooled servers still keep fans for the parts that have no "
                        "plate, such as memory, network cards, drives and power circuits. "
                        "Dell describes the XE8812 as fanless, so no air moves through "
                        "its trays at all. That brings several gains. More computing fits "
                        "in the space. It is quiet. No electricity is spent on fans. And "
                        "all the heat ends up in one pipe, where it can be cooled with "
                        "warm water or put to use. The price is that the liquid loop is "
                        "the only cooling there is. So every branch of pipe is checked "
                        "before the power goes on, and the people running it treat "
                        "coolant flow as something that must be there first."
                    ),
                    expert=(
                        "Cold plates on every hot package and, per Dell, no fans, so no "
                        "air path at all. Gains: density, silence, no fan power, heat in "
                        "one pipe for warm-water rejection or reuse. Cost: the loop is "
                        "the only cooling, so every branch is checked before power and "
                        "flow is a hard precondition."
                    ),
                ),
            ),
            CatalogOption(
                id="cdu",
                name="Coolant distribution unit",
                summary=(
                    "Pumps and a liquid-to-liquid heat exchanger between the "
                    "rack loop and facility water."
                ),
                details=L(
                    standard=(
                        "The CDU isolates the rack's treated coolant from the "
                        "building's water and sets the flow and supply "
                        "temperature. Dell has not published whether the "
                        "XE8812 rack uses an in-rack or an in-row CDU; the "
                        "PhysicsCDU and IR7000 twins model the same job at the "
                        "facility layer."
                    ),
                    novice=(
                        "A coolant distribution unit, or CDU, sits between the rack's own "
                        "coolant and the building's water. The rack's coolant is "
                        "specially treated, and the CDU keeps it apart from the "
                        "building's water while passing the heat across from one to the "
                        "other. It also sets how fast the coolant flows and how cool it "
                        "is when it goes in. Dell has not said whether the XE8812 rack's "
                        "CDU sits inside the rack or beside it in the row. This repo's "
                        "PhysicsCDU and IR7000 twins show the same job done at the scale "
                        "of the building."
                    ),
                    expert=(
                        "Isolates treated rack coolant from facility water and sets flow "
                        "and supply temperature. In-rack or in-row is unpublished. "
                        "PhysicsCDU and IR7000 model the same job at the facility layer."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="leak-flow",
        name="Leak and flow instrumentation",
        blurb=(
            "The sensors that make a fanless rack safe: no verified flow, "
            "no power."
        ),
        limits="Sensor layout not published; per-branch sensing is this twin's model",
        region_ids=_SENSORS,
        options=[
            CatalogOption(
                id="per-branch-sensing",
                name="Per-branch leak and flow sensing",
                summary=(
                    "Each board's branch is checked for leaks and flow "
                    "before its board may power on."
                ),
                details=L(
                    standard=(
                        "With no fans, a branch without flow leaves its board "
                        "with no heat path, and a modern GPU would overheat in "
                        "seconds. So the model gates power per branch: pressure "
                        "decay proves there are no leaks (above all at the "
                        "dry-break quick disconnects where trays couple to the "
                        "manifolds), and a flow reading proves the cold plates "
                        "get what they need. Dell has not published the "
                        "XE8812's instrumentation; this is how the twin models "
                        "commissioning, and why that stage is its longest."
                    ),
                    novice=(
                        "Each board has its own branch of coolant pipe. With no fans, a "
                        "branch with no coolant flowing leaves its board with no way to "
                        "lose heat, and a modern GPU would overheat within seconds. So "
                        "the twin only lets a board have power once its own branch has "
                        "passed two checks. First, the branch is pressurised and watched: "
                        "if the pressure holds, there are no leaks. The places most "
                        "likely to leak are the quick disconnects, the couplings where a "
                        "tray joins the main pipes, which seal themselves when pulled "
                        "apart. Second, a flow reading shows the cold plates are getting "
                        "the coolant they need. Dell has not published what sensors the "
                        "XE8812 really has. This is how the twin models the checking, and "
                        "it is why that stage is the longest in the trace."
                    ),
                    expert=(
                        "No flow means no heat path, and a GPU overheats in seconds, so "
                        "the model gates power per branch: pressure decay for leaks "
                        "(chiefly at the dry-break quick disconnects) and a flow reading "
                        "for the cold plates. Dell's instrumentation is unpublished; this "
                        "is the twin's commissioning model and its longest stage."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="rack-power",
        name="Rack power",
        blurb="Power shelves and a busbar sized for more than 300 kW per rack.",
        limits="More than 300 kW per rack supported (Dell)",
        region_ids=["power-shelves"],
        options=[
            CatalogOption(
                id="power-300kw",
                name="300 kW-class rack power",
                summary=(
                    "Busbar power to every tray, at a density several times "
                    "an air-cooled rack's ceiling."
                ),
                details=L(
                    standard=(
                        "Dell states the XE8812 rack supports more than 300 kW. "
                        "Power shelves convert facility power and feed a busbar "
                        "that runs the height of the rack; trays draw from it "
                        "blind-mate. Dell has not published the shelves' rating, "
                        "their conversion efficiency or how they are cooled, so "
                        "the heat ledger on the trays counts the load delivered "
                        "to them and nothing else. The Telemetry panel's 'to the "
                        "room' counter draws the wider boundary, around the whole "
                        "rack. It estimates three things that are not on a tray: "
                        "the shelves' conversion loss, the busbar's resistance, "
                        "and the heat the rack's warm outer surfaces give the "
                        "room. At full load that is about 0.5 to 8.6 kW, and "
                        "nearly all of the range is the shelf question. The Open "
                        "Rack power shelves whose data sheets were read for this "
                        "twin are cooled by fans of their own. If this rack's are "
                        "too, 'no fans' describes the trays, not the rack, and "
                        "the room takes about 8 kW of a 308 kW draw; if they are "
                        "liquid-cooled it takes under 1 kW. Every input to that "
                        "counter is an estimate, listed in spec_room.md."
                    ),
                    novice=(
                        "Dell says the XE8812 rack supports more than 300 kilowatts of "
                        "power, several times what a rack cooled by air can handle. Units "
                        "called power shelves take the building's electricity and convert "
                        "it to the form the computers use. They feed a busbar, a thick "
                        "metal bar that runs the full height of the rack. The trays "
                        "connect to the bar simply by being pushed into place, with no "
                        "cables to plug in by hand. Dell has not published how big the "
                        "power shelves are, how much energy they lose as heat when "
                        "converting, or how they are kept cool. So this twin's main count "
                        "of heat covers only the power delivered to the trays. A second "
                        "counter on the first page, labelled 'to the room', looks at the "
                        "whole rack instead. It adds up three things that are not on any "
                        "tray: the heat the power shelves make, the heat the busbar makes, "
                        "and the warmth the outside of the rack gives off, the way a warm "
                        "radiator heats a room. At full power that comes to somewhere "
                        "between about half a kilowatt and 8.6 kilowatts. The gap is "
                        "wide because of one thing nobody outside Dell knows yet. Power "
                        "shelves of this kind from other makers have their own small "
                        "fans. If these do too, their heat goes into the room and 'no "
                        "fans' is true of the trays but not of the whole rack. If they "
                        "are cooled by liquid, almost nothing reaches the room. Every "
                        "number behind that counter is an estimate, and the twin says so."
                    ),
                    expert=(
                        "More than 300 kW per rack (Dell). Power shelves feed a "
                        "full-height busbar; trays blind-mate to it. Shelf rating, "
                        "efficiency and cooling are unpublished, so the tray ledger "
                        "counts delivered load only. The 'to the room' counter is the "
                        "rack boundary: shelf loss, busbar I²R, surface convection and "
                        "radiation, 0.5 to 8.6 kW at full load, estimates throughout. "
                        "Air-cooled shelves put about 8 kW in the room and have fans; "
                        "liquid-cooled ones leave under 1 kW."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management",
        blurb="iDRAC on every tray and rack-level control over power and coolant.",
        limits="iDRAC per tray (Network World); rack controller design not published",
        region_ids=["rack-mgmt"],
        options=[
            CatalogOption(
                id="idrac-openmanage",
                name="iDRAC and OpenManage",
                summary=(
                    "Dell's always-on controllers watch sensors and gate "
                    "power; the fleet sees every tray through them."
                ),
                details=L(
                    standard=(
                        "iDRAC (integrated Dell Remote Access Controller) is "
                        "the BMC, the baseboard management controller, that "
                        "supervises each tray: inventory, thermals, firmware, "
                        "power sequencing. In a fanless rack its thermal policy "
                        "is about flow and coolant temperature rather than fan "
                        "curves. Coverage of the XE8812 notes iDRAC for "
                        "deployment and monitoring; the iDRAC twin is its "
                        "bring-up story."
                    ),
                    novice=(
                        "Every tray has a small computer on it that is always on, even "
                        "when the tray itself is off. Its general name is a baseboard "
                        "management controller, or BMC. Dell's is called iDRAC, the "
                        "integrated Dell Remote Access Controller. It keeps a list of the "
                        "parts, watches temperatures, looks after the built-in software "
                        "and controls the order in which things power on. In most servers "
                        "it manages heat by speeding fans up and down. In a rack with no "
                        "fans it watches coolant flow and coolant temperature instead. "
                        "Coverage of the XE8812 mentions iDRAC for setting up and "
                        "monitoring the machine. This repo's iDRAC twin tells the story "
                        "of how it starts up."
                    ),
                    expert=(
                        "iDRAC is the per-tray BMC: inventory, thermals, firmware, power "
                        "sequencing. In a fanless rack its thermal policy concerns flow "
                        "and coolant temperature, not fan curves. Coverage notes iDRAC "
                        "for deployment and monitoring; see the iDRAC twin."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="External storage",
        blurb=(
            "Scientific data lives off the rack, on parallel storage the "
            "fabric reaches."
        ),
        limits="Tray-local storage not published",
        region_ids=[],
        options=[
            CatalogOption(
                id="parallel-fs",
                name="Parallel file system (Exascale / PowerScale)",
                summary=(
                    "Checkpoints and datasets on a parallel file system, "
                    "reached over the same scale-out fabric."
                ),
                details=L(
                    standard=(
                        "HPC jobs checkpoint large state at intervals and read "
                        "datasets far larger than any node's memory, so the data "
                        "tier is a separate system: a parallel file system whose "
                        "metadata leaves the data path (the Exascale twin) or "
                        "scale-out NAS (the PowerScale twin). The XE8812's "
                        "tray-local drive options have not been published."
                    ),
                    novice=(
                        "Big scientific jobs save their progress at intervals so they can "
                        "pick up again after a failure; each save is called a checkpoint. "
                        "They also read sets of data far bigger than any one machine's "
                        "memory. So the data lives on a separate system built for the "
                        "purpose. One kind is a parallel file system, which lets many "
                        "machines read and write at once and keeps the bookkeeping about "
                        "files (metadata) out of the way of the data itself; this repo's "
                        "Exascale twin shows one. Another kind is scale-out file storage, "
                        "shown in the PowerScale twin. Dell has not published what drives "
                        "can be fitted in the XE8812's own trays."
                    ),
                    expert=(
                        "Checkpoints and datasets exceed node memory, so the data tier is "
                        "separate: a parallel file system with metadata out of the data "
                        "path (Exascale twin) or scale-out NAS (PowerScale twin). "
                        "Tray-local drive options are unpublished."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="delivery",
        name="Delivery and services",
        blurb="Racks integrated at the factory and brought up on site.",
        limits="Availability: early 2027 (Dell)",
        region_ids=[],
        options=[
            CatalogOption(
                id="rack-integration",
                name="Factory rack integration",
                summary=(
                    "Racks arrive built, plumbed and tested; site work is "
                    "power, water and fabric."
                ),
                details=L(
                    standard=(
                        "Dell's PowerRack messaging is production-ready racks "
                        "that can run live workloads within hours of arrival "
                        "(Dell's claim). For a fanless rack the site work that "
                        "matters is facility water at the right temperature and "
                        "flow, and the commissioning check of every branch; the "
                        "trace on the first tab models that order."
                    ),
                    novice=(
                        "Dell's message for its PowerRack line is that racks arrive ready "
                        "for real work and can be running it within hours of delivery. "
                        "That is Dell's claim. For a rack with no fans, the work that "
                        "matters at the site is supplying building water at the right "
                        "temperature and flow rate, and then checking every branch of "
                        "coolant pipe before anything is powered. The trace on the first "
                        "tab follows that order."
                    ),
                    expert=(
                        "PowerRack racks arrive production-ready, live within hours "
                        "(Dell's claim). For a fanless rack the site work is facility "
                        "water at the right temperature and flow plus the per-branch "
                        "commissioning check; the trace models that order."
                    ),
                ),
            ),
        ],
    ),
]
