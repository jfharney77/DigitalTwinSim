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

from .anatomy import BOARDS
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
                details=(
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
                details=(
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
                details=(
                    "HBM4 (fourth-generation high-bandwidth memory) is DRAM "
                    "stacked beside the GPU die on the same package; NVIDIA "
                    "quotes up to 288 GB per Rubin GPU and up to 22 TB/s of "
                    "aggregate bandwidth. For simulation codes the memory is "
                    "often the constraint that decides whether a problem "
                    "fits, and Dell's pitch is running the largest models "
                    "and simulations entirely in memory. Every Rubin GPU in "
                    "the XE8812 is cold-plated; Dell describes the GPUs and "
                    "CPUs as 100% direct liquid-cooled."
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
                details=(
                    "Vera is NVIDIA's second-generation data-center CPU, "
                    "following Grace (72 cores, hence the prior "
                    "generation's 144 per board). NVIDIA specifies 88 "
                    "custom Olympus cores with 176 threads and up to 1.5 TB "
                    "of LPDDR5X memory on SOCAMM modules (small, replaceable "
                    "low-power memory modules). NVLink-C2C, a coherent "
                    "chip-to-chip link NVIDIA quotes at 1.8 TB/s, lets CPU "
                    "and GPU share memory; Dell quotes 50% more memory per "
                    "socket than the prior generation."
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
                details=(
                    "A SuperNIC is NVIDIA's name for a network adapter built "
                    "for GPU traffic, doing RDMA (remote direct memory "
                    "access: moving data into another node's memory without "
                    "either CPU). NVIDIA names ConnectX-9 for the Vera Rubin "
                    "NVL4 platform and quotes 1.6 Tb/s of network bandwidth "
                    "per Rubin GPU for the Rubin platform. Quantum-X800 "
                    "InfiniBand is lossless by construction, since no sender "
                    "transmits without a credit, which is what MPI "
                    "collectives want; the QuantumX800 twin is that fabric's "
                    "story."
                ),
            ),
            CatalogOption(
                id="cx9-spectrum-x",
                name="ConnectX-9 SuperNICs on Spectrum-X Ethernet",
                summary=(
                    "The Ethernet alternative for sites that run AI and "
                    "general workloads on one network."
                ),
                details=(
                    "Spectrum-X is NVIDIA's Ethernet platform for AI "
                    "fabrics, with congestion control and adaptive routing "
                    "doing in time what InfiniBand's credits do by "
                    "construction; the SN6000 twin models it. Dell's "
                    "release names InfiniBand for Doudna; Ethernet for the "
                    "XE8812 is listed here as the general NVIDIA option, not "
                    "as a configuration Dell has published."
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
                details=(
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
            ),
            CatalogOption(
                id="cdu",
                name="Coolant distribution unit",
                summary=(
                    "Pumps and a liquid-to-liquid heat exchanger between the "
                    "rack loop and facility water."
                ),
                details=(
                    "The CDU isolates the rack's treated coolant from the "
                    "building's water and sets the flow and supply "
                    "temperature. Dell has not published whether the "
                    "XE8812 rack uses an in-rack or an in-row CDU; the "
                    "PhysicsCDU and IR7000 twins model the same job at the "
                    "facility layer."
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
                details=(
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
                details=(
                    "Dell states the XE8812 rack supports more than 300 kW. "
                    "Power shelves convert facility power and feed a busbar "
                    "that runs the height of the rack; trays draw from it "
                    "blind-mate. The power-shelf design and its conversion "
                    "efficiency are not published, so this twin's heat "
                    "ledger counts the load delivered to the trays and "
                    "leaves shelf losses outside the boundary, saying so."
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
                details=(
                    "iDRAC (integrated Dell Remote Access Controller) is "
                    "the BMC, the baseboard management controller, that "
                    "supervises each tray: inventory, thermals, firmware, "
                    "power sequencing. In a fanless rack its thermal policy "
                    "is about flow and coolant temperature rather than fan "
                    "curves. Coverage of the XE8812 notes iDRAC for "
                    "deployment and monitoring; the iDRAC twin is its "
                    "bring-up story."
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
                details=(
                    "HPC jobs checkpoint large state at intervals and read "
                    "datasets far larger than any node's memory, so the data "
                    "tier is a separate system: a parallel file system whose "
                    "metadata leaves the data path (the Exascale twin) or "
                    "scale-out NAS (the PowerScale twin). The XE8812's "
                    "tray-local drive options have not been published."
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
                details=(
                    "Dell's PowerRack messaging is production-ready racks "
                    "that can run live workloads within hours of arrival "
                    "(Dell's claim). For a fanless rack the site work that "
                    "matters is facility water at the right temperature and "
                    "flow, and the commissioning check of every branch; the "
                    "trace on the first tab models that order."
                ),
            ),
        ],
    ),
]
