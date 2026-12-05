"""Catalog for the Vera Rubin NVL72 compute-tray twin: backend data.
Categories map to regions of the tray drawing via ``region_ids`` (checked in
tests/test_catalog.py). NVIDIA's figures are labelled as NVIDIA's; where
NVIDIA has published nothing in the sources read, the entry says so."""

from __future__ import annotations

from twinkit.glossary import term
from .anatomy import NIC_IDS, SUPERCHIP_IDS
from .models import CatalogCategory, CatalogOption
from .leveling import L

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="rack",
        name="The rack this tray belongs to",
        blurb=(
            "The compute tray is one of 18 in a rack. The rack's "
            "generation decides how the tray is built."
        ),
        limits="72 GPUs and 36 CPUs per rack in 18 compute trays, with 9 NVLink switch trays (NVIDIA)",
        region_ids=["midplane"] + SUPERCHIP_IDS,
        options=[
            CatalogOption(
                id="vr-nvl72",
                name="NVIDIA Vera Rubin NVL72",
                summary="72 Rubin GPUs and 36 Vera CPUs in one liquid-cooled rack; announced as NVL144, shipping since 2026.",
                details=(
                    "The rack this twin draws a tray of. NVIDIA first "
                    "showed it in March 2025 as Vera Rubin NVL144, a name "
                    "that counted the two GPU dies inside each Rubin "
                    "package. It ships as Vera Rubin NVL72, counting "
                    "packages, the same convention as the Blackwell "
                    "racks. NVIDIA describes about 1.3 million components "
                    "and a weight near 4,000 pounds. On status: NVIDIA "
                    "said on May 31, 2026 that the platform was ramping "
                    "into full production with shipments to begin in the "
                    "fall, and press reports from July 2026 describe "
                    "systems reaching named cloud customers, with volume "
                    "still ahead. Tom's Hardware dates the first revenue "
                    "shipments of racks to August 2026, and NVIDIA's "
                    "results release of November 17, 2026 says Vera "
                    "Rubin NVL72 'has shipped', with racks running at "
                    "CoreWeave, Google Cloud, Microsoft Azure, Oracle "
                    "Cloud Infrastructure and Nebius. NVIDIA now uses "
                    "the name NVL144 for a later rack design, Kyber. "
                    "What the rack does once its 72 GPUs "
                    "are joined is the subject of DellPowerEdgeXE9712/, "
                    "which models the previous generation."
                ),
            ),
            CatalogOption(
                id="gb300-nvl72",
                name="NVIDIA GB300 NVL72 (the predecessor)",
                summary="The Blackwell-generation rack whose compute tray is the baseline for NVIDIA's comparison.",
                details=(
                    "The Blackwell Ultra rack that Vera Rubin follows. "
                    "Its compute tray is what NVIDIA compares against: "
                    "about 100 minutes to assemble in StorageReview's "
                    "report of the CES 2026 launch, 'more than 1.5 "
                    "hours' and 'nearly two hours' in NVIDIA's two "
                    "developer blogs, two hours and 43 cables by Jensen "
                    "Huang's count. A Fast Company article that could "
                    "not be opened is summarised as giving two to three "
                    "hours and 50 to 60 cables. He also described it as "
                    "80 percent "
                    "liquid-cooled, against 100 percent for the new "
                    "tray. The twin "
                    "does not reconstruct that tray. Its counterfactual "
                    "is this twin's module list joined with discrete "
                    "cables, which comes to 38."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="tray-architecture",
        name="How the tray is joined",
        blurb=(
            "The decision this twin is about: a midplane with blind-mate "
            "connectors, or a harness of cables."
        ),
        limits="One architecture per tray generation; it is not a buyer's option",
        region_ids=["midplane"],
        options=[
            CatalogOption(
                id="midplane-blindmate",
                name="PCB midplane with blind-mate modules",
                summary="Every module plugs straight into one board; NVIDIA's 'cable-free, hose-free, and fanless' tray.",
                details=(
                    L(
                        standard=(
                            (
                                "A midplane is "
                                + term("midplane", "a circuit board in the middle of an enclosure with connectors on both faces")
                                + (
                                    ". A blind mate is "
                                    + term("blind mate", "a connector pair that aligns itself on guide pins as a part slides in, so nobody needs to see or reach the joint")
                                    + ". Together they replace the harness: power, data and "
                                    "management all cross one connector per module. NVIDIA says "
                                    "this took tray assembly from nearly two hours to five "
                                    "minutes. In NVIDIA's MGX 1.2 specification the midplane "
                                    "carries 'IO and management signals between modules and HPMs' "
                                    "(host processor modules, the superchip boards), and it is "
                                    "one assembly with the coolant manifold. The costs are "
                                    "tolerance (many parts must line up at once), test (a hidden "
                                    "joint has to be proven electrically) and dependency (the "
                                    "midplane is one part every module needs). NVIDIA contributed "
                                    "the tray design to the Open Compute Project in October 2026 "
                                    "as part of its MGX 1.2 reference design."
                                )
                            )
                        ),
                        novice=(
                            "A midplane is a circuit board that stands in the middle of an "
                            "enclosure and has connectors on both of its faces. A blind "
                            "mate is a pair of connectors that line themselves up on guide "
                            "pins as a part slides into place, so that nobody has to see "
                            "the joint or reach it. Together, the two replace the bundle of "
                            "cables, called a harness, that would otherwise join the "
                            "parts. Power, data and management signals all pass through a "
                            "single connector on each module. NVIDIA says this cut the time "
                            "to put a tray together from nearly two hours to five minutes. "
                            "In NVIDIA's MGX 1.2 specification, the midplane carries 'IO "
                            "and management signals between modules and HPMs'. HPM stands "
                            "for host processor module, which is the board that holds the "
                            "superchip. The specification makes the midplane one assembly "
                            "together with the coolant manifold, the pipework that "
                            "distributes cooling liquid. The design has three costs. One is "
                            "tolerance: many parts have to line up at the same moment. One "
                            "is testing: a joint that cannot be seen has to be proven to "
                            "work electrically. One is dependency: the midplane is a single "
                            "part that every module relies on. NVIDIA contributed the tray "
                            "design to the Open Compute Project, an industry group that "
                            "shares hardware designs, in October 2026, as part of its MGX "
                            "1.2 reference design."
                        ),
                        expert=(
                            "A midplane with blind-mate connectors replaces the harness: "
                            "power, data and management cross one connector per module. "
                            "NVIDIA says tray assembly went from nearly two hours to five "
                            "minutes. In MGX 1.2 the midplane carries 'IO and management "
                            "signals between modules and HPMs' and is one assembly with the "
                            "coolant manifold. Costs: tolerance, test of a hidden joint, "
                            "and dependence on one part. Contributed to OCP in October 2026 "
                            "with MGX 1.2."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="cabled-harness",
                name="Discrete cables and hoses (the counterfactual)",
                summary="One cable per power, data and management link; two hoses per coolant coupling.",
                details=(
                    L(
                        standard=(
                            "The older way to join the same modules, and the "
                            "model this twin's second set of counters runs. "
                            "Each electrical medium a module needs is a separate "
                            "cable that a person routes, dresses and connects, "
                            "and each coolant coupling is a supply and a return "
                            "hose. For this drawing's fourteen modules that is "
                            "38 cables and 4 hoses. A cable has real virtues: it "
                            "can be seen, reseated and replaced on its own, and "
                            "it tolerates parts that do not line up exactly. It "
                            "is also the slow, error-prone part of assembly."
                        ),
                        novice=(
                            "This is the older way of joining the same modules, and it is "
                            "what the second set of counters in this twin works out. Every "
                            "kind of electrical connection a module needs is a separate "
                            "cable. A person has to lay each cable along its path, tidy it "
                            "and plug it in. Every connection for cooling liquid is a pair "
                            "of hoses, one bringing liquid in and one taking it away. For "
                            "the fourteen modules in this drawing, that comes to 38 cables "
                            "and 4 hoses. Cables do have real advantages. A cable can be "
                            "seen. It can be unplugged and plugged in again, or replaced, "
                            "without disturbing anything else. And it copes when two parts "
                            "do not line up exactly. It is also the slow part of putting a "
                            "tray together, and the part where mistakes are made."
                        ),
                        expert=(
                            "The older method, and the model behind the twin's second "
                            "counters: one hand-routed cable per electrical medium per "
                            "module, and a supply and return hose per coolant coupling. For "
                            "these fourteen modules, 38 cables and 4 hoses. Cables are "
                            "visible, individually replaceable and tolerant of "
                            "misalignment, and they are the slow, error-prone part of "
                            "assembly."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="superchip",
        name="Compute modules",
        blurb="Two Vera Rubin superchip modules per tray, behind the midplane.",
        limits="2 per tray; 4 Rubin GPUs and 2 Vera CPUs per tray by NVIDIA's rack totals",
        region_ids=SUPERCHIP_IDS,
        options=[
            CatalogOption(
                id="vera-rubin-superchip",
                name="Vera Rubin superchip",
                summary="Two Rubin GPUs and one 88-core Vera CPU on one module, liquid-cooled.",
                details=(
                    L(
                        standard=(
                            (
                                "NVIDIA's name for "
                                + term("superchip (Vera Rubin)", "the board that pairs Rubin GPUs with a Vera CPU")
                                + ". Vera is NVIDIA's Arm-based processor with 88 cores of its "
                                "own design; Rubin is the GPU generation after Blackwell. "
                                "NVIDIA counts about 17,000 components per superchip and uses "
                                "socketed SOCAMM memory modules on the CPU side so that "
                                "memory can be serviced. In the tray each module makes one "
                                "electrical mate to the midplane, one fluid mate to the "
                                "coolant rail, and one NVLink mate to the rack's spine."
                            )
                        ),
                        novice=(
                            "Superchip is NVIDIA's name for the board that puts Rubin "
                            "graphics processors (GPUs) together with a Vera processor "
                            "(CPU). Vera is NVIDIA's own processor. It is based on the Arm "
                            "family of designs and has 88 cores that NVIDIA designed "
                            "itself. Rubin is the generation of GPU that follows Blackwell. "
                            "NVIDIA counts about 17,000 components on each superchip. On "
                            "the processor side, the memory comes on modules of a type "
                            "called SOCAMM that plug into sockets, so that memory can be "
                            "replaced. In the tray, each superchip module makes three "
                            "connections as it slides in: one electrical connection to the "
                            "midplane, one liquid connection to the coolant rail, and one "
                            "connection for NVLink, NVIDIA's link between GPUs, to the "
                            "bundle of cables at the back of the rack."
                        ),
                        expert=(
                            "The board pairing Rubin GPUs with a Vera CPU (88 Arm cores of "
                            "NVIDIA's own design). About 17,000 components per superchip, "
                            "with socketed SOCAMM memory on the CPU side for "
                            "serviceability. Per module: one electrical mate to the "
                            "midplane, one fluid mate to the coolant rail, one NVLink mate "
                            "to the spine."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="scale-out-nic",
        name="Scale-out network modules",
        blurb="Eight SuperNICs in the front bays carry traffic to other racks.",
        limits="8 per tray (NVIDIA); connected through the midplane",
        region_ids=NIC_IDS,
        options=[
            CatalogOption(
                id="connectx-9",
                name="ConnectX-9 SuperNIC",
                summary="NVIDIA's network adapter for the Vera Rubin generation; eight per compute tray.",
                details=(
                    L(
                        standard=(
                            (
                                "A SuperNIC is "
                                + "a network adapter built for GPU-to-GPU traffic between racks"
                                + ", with remote direct memory access (RDMA, which moves data "
                                "between machines without involving their operating systems). "
                                "NVIDIA places eight in the tray's front modular bays and "
                                "says they connect through the midplane. In this twin each "
                                "one is a module with one blind mate inside the tray and one "
                                "cable on its faceplate, and one of them is the module the "
                                "service trace replaces."
                            )
                        ),
                        novice=(
                            "A SuperNIC is a network card made for carrying traffic between "
                            "GPUs in different racks. It supports remote direct memory "
                            "access, or RDMA, which moves data from one machine's memory to "
                            "another's without their operating systems taking part. NVIDIA "
                            "puts eight of these in the bays at the front of the tray and "
                            "says they connect through the midplane, the circuit board in "
                            "the middle of the tray. In this twin, each one is a module "
                            "with one self-aligning connection inside the tray and one "
                            "cable plugged into its front face. One of them is the module "
                            "that gets replaced in the service trace."
                        ),
                        expert=(
                            "A NIC for inter-rack GPU traffic with RDMA. NVIDIA places "
                            "eight in the front bays, connected through the midplane. Here "
                            "each is a module with one blind mate inside and one faceplate "
                            "cable, and one is the module the service trace replaces."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="dpu",
        name="Data processing unit",
        blurb="One DPU per tray runs infrastructure services apart from the host.",
        limits="1 per tray (NVIDIA)",
        region_ids=["dpu"],
        options=[
            CatalogOption(
                id="bluefield-4",
                name="BlueField-4 DPU",
                summary="A network card with its own processor for networking, storage and security services.",
                details=(
                    L(
                        standard=(
                            "A data processing unit keeps infrastructure work, "
                            "such as packet processing, storage access and "
                            "tenant isolation, off the host processors. NVIDIA "
                            "places one BlueField-4 in each compute tray's "
                            "front bays beside the SuperNICs. It mates to the "
                            "midplane like its neighbours."
                        ),
                        novice=(
                            "A data processing unit, or DPU, is a network card with its own "
                            "processor. It takes care of background work so that the main "
                            "processors do not have to. That work includes handling network "
                            "packets, reaching storage, and keeping different customers' "
                            "work apart. NVIDIA puts one BlueField-4 in the front bays of "
                            "each compute tray, next to the SuperNICs. It connects to the "
                            "midplane the same way its neighbours do."
                        ),
                        expert=(
                            "A DPU keeps packet processing, storage access and tenant "
                            "isolation off the hosts. One BlueField-4 per compute tray, in "
                            "the front bays beside the SuperNICs (NVIDIA), mating to the "
                            "midplane like its neighbours."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="local-modules",
        name="Storage and management modules",
        blurb="The drawing's two stand-in modules, labelled illustrative.",
        limits="Not described in the sources this twin read",
        region_ids=["ssd", "bmc"],
        options=[
            CatalogOption(
                id="nvme-module",
                name="Local NVMe module (illustrative)",
                summary="Boot and scratch storage as a front-bay module.",
                details=(
                    L(
                        standard=(
                            "Compute trays carry a small amount of local "
                            "solid-state storage for the operating system and "
                            "scratch data, while the datasets live on external "
                            "storage. The sources read for this twin do not say "
                            "where the Vera Rubin tray keeps it. The drawing "
                            "gives it a front bay and a two-medium mate (power "
                            "and data) so that the ledger has a module that is "
                            "not a three-medium one."
                        ),
                        novice=(
                            "A compute tray holds a small amount of solid-state storage of "
                            "its own, for the operating system and for temporary working "
                            "files. The large collections of data are kept on storage "
                            "outside the rack. The sources read for this twin do not say "
                            "where the Vera Rubin tray keeps its storage. The drawing puts "
                            "it in a front bay and gives it a connection that carries two "
                            "things, power and data. That way the twin's count has one "
                            "module whose connection is not the three-part kind."
                        ),
                        expert=(
                            "A little local SSD for OS and scratch; datasets live "
                            "externally. The sources read do not say where the tray keeps "
                            "it. The drawing gives it a front bay and a two-medium mate "
                            "(power and data) so the ledger has a module that is not "
                            "three-medium."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="management-module",
                name="Management module (illustrative)",
                summary="The tray's management controller, drawn as its own module.",
                details=(
                    L(
                        standard=(
                            "The controller that sequences power, reads sensors "
                            "and reports health independently of the host. Its "
                            "packaging in the Vera Rubin tray is not published "
                            "in what was read. It appears here because the "
                            "management path through the midplane is how a "
                            "failing module is identified by slot."
                        ),
                        novice=(
                            "This is the controller that switches the tray's parts on in "
                            "the right order, reads its sensors, and reports on its health. "
                            "It does this whether or not the main processors are running. "
                            "How it is packaged in the Vera Rubin tray is not published in "
                            "the sources that were read. It is included here because of the "
                            "management signal that runs through the midplane to each "
                            "module. That signal is how a failing module is identified by "
                            "the position it sits in."
                        ),
                        expert=(
                            "Sequences power, reads sensors and reports health "
                            "independently of the host. Its packaging in this tray is not "
                            "published in what was read. Included because the midplane's "
                            "management path is how a failing module is identified by slot."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Liquid cooling",
        blurb="Coolant reaches the modules through an internal manifold and blind-mate couplings.",
        limits="45 °C coolant supply by design (NVIDIA); fully liquid-cooled, no fans in the tray",
        region_ids=["liquid-rail", "rack-coolant"],
        options=[
            CatalogOption(
                id="hose-free-tray",
                name="Hose-free tray cooling",
                summary="Cold plates fed without flexible hoses inside the tray; warm-water supply.",
                details=(
                    "NVIDIA calls the tray hose-free and fanless and "
                    "designs the rack for coolant supplied at 45 "
                    "degrees Celsius, warm enough that many sites can "
                    "reject the heat without chillers. Its MGX 1.2 "
                    "specification, contributed to the Open Compute "
                    "Project, says all of the tray's cooling is done by "
                    "the liquid loop, with blind-mate quick disconnects "
                    "feeding the modules from a manifold on the "
                    "midplane assembly and joining the tray to the rack "
                    "manifold. SDxCentral describes these as connectors "
                    "that let a cold plate be swapped without spillage. "
                    "StorageReview's launch report says two liquid "
                    "hoses remain at the tray's exterior. The twin "
                    "counts couplings only for the two superchip "
                    "modules. That undercounts: the specification's "
                    "front bays are liquid-cooled through their own "
                    "quick disconnects. A machine with no "
                    "fans is the subject of DellPowerEdgeXE8812/, and "
                    "the loop outside the rack of DellIR7000/."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power entry",
        blurb="Direct current arrives on a busbar; in this drawing the midplane distributes it.",
        limits="Busbar rated up to 5,000 A, liquid-cooled (NVIDIA); MGX 1.2 supports racks up to 250 kW",
        region_ids=["power-board", "rack-busbar"],
        options=[
            CatalogOption(
                id="busbar-entry",
                name="Busbar clip and power entry board",
                summary="The tray clips onto the rack's busbar as it slides in.",
                details=(
                    L(
                        standard=(
                            (
                                "The rack's power shelves convert the site's supply to direct "
                                "current and feed a busbar, "
                                + term("busbar", "a metal bar running the rack's height")
                                + ". NVIDIA's design for this generation includes a "
                                "liquid-cooled busbar rated up to 5,000 amps, and adds energy "
                                "storage in the rack to smooth the load GPUs present. The "
                                "tray's power stage as a separate board is the drawing's "
                                "simplification."
                            )
                        ),
                        novice=(
                            "The rack has power shelves, which turn the building's "
                            "electricity into direct current. They feed a busbar, a metal "
                            "bar that runs the full height of the rack and carries power to "
                            "every tray. NVIDIA's design for this generation includes a "
                            "busbar that is cooled by liquid and rated for up to 5,000 "
                            "amps. It also puts energy storage in the rack, to even out the "
                            "swings in the power that GPUs draw. Showing the tray's power "
                            "stage as a separate board is a simplification made by this "
                            "drawing."
                        ),
                        expert=(
                            "Power shelves rectify to DC and feed a full-height busbar. "
                            "This generation's design includes a liquid-cooled busbar rated "
                            "to 5,000 A and in-rack energy storage to smooth GPU load. The "
                            "separate power-stage board is the drawing's simplification."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="scale-up",
        name="NVLink spine",
        blurb="Where the rack's cables are: the GPU-to-GPU interconnect behind the trays.",
        limits="About 5,000 copper cables in four cartridges; 9 NVLink switch trays (NVIDIA)",
        region_ids=["rack-spine"],
        options=[
            CatalogOption(
                id="spine-cartridges",
                name="Preintegrated spine cable cartridges",
                summary="Four cartridges of copper cable join every compute tray to every switch tray.",
                details=(
                    L(
                        standard=(
                            "NVLink is NVIDIA's interconnect for joining GPUs "
                            "into one domain. In this rack it runs over copper "
                            "at the rear: NVIDIA describes four modular, "
                            "preintegrated cable cartridges with about 5,000 "
                            "cables, and sixth-generation NVLink at 3.6 TB/s "
                            "per GPU. The cartridges are why 'cable-free' is a "
                            "claim about the tray and not the rack. The cables "
                            "were gathered into a part that is built and tested "
                            "once."
                        ),
                        novice=(
                            "NVLink is NVIDIA's connection for joining many GPUs so that "
                            "they work as one group. In this rack it runs over copper "
                            "cables at the back. NVIDIA describes four cartridges, each a "
                            "ready-made block of cables that slots in as a unit, holding "
                            "about 5,000 cables between them. This is the sixth generation "
                            "of NVLink, and it carries 3.6 terabytes per second for each "
                            "GPU. The cartridges are the reason that 'cable-free' is a "
                            "claim about the tray and not about the rack. The cables have "
                            "not gone away. They have been gathered into a part that is "
                            "built and tested once."
                        ),
                        expert=(
                            "NVLink over rear copper: four modular, preintegrated "
                            "cartridges with about 5,000 cables, and sixth-generation "
                            "NVLink at 3.6 TB/s per GPU (NVIDIA). They are why 'cable-free' "
                            "is a claim about the tray, not the rack: the cables became a "
                            "part built and tested once."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="nvlink-switch-tray",
                name="NVLink switch tray",
                summary="Nine per rack; NVIDIA says they can be replaced while the rack runs, where a compute tray must go offline.",
                details=(
                    L(
                        standard=(
                            "The switch trays sit among the compute trays and "
                            "terminate the spine. NVIDIA says a switch tray can "
                            "be put in maintenance mode and replaced while the "
                            "rack keeps running, and that the rack tolerates "
                            "several being unavailable. That is the "
                            "serviceability claim NVIDIA spells out. For the "
                            "compute tray NVIDIA says the opposite: it 'must be "
                            "taken offline during maintenance'. This twin "
                            "services a front-bay module of a compute tray, "
                            "which is its own scenario."
                        ),
                        novice=(
                            "The switch trays sit among the compute trays, and the bundle "
                            "of NVLink cables at the back of the rack ends at them. NVIDIA "
                            "says a switch tray can be put into a maintenance mode and "
                            "replaced while the rack keeps running, and that the rack can "
                            "cope with several of them being out of action. That is the "
                            "claim about ease of service that NVIDIA spells out. For the "
                            "compute tray NVIDIA says the opposite: it 'must be taken "
                            "offline during maintenance'. This twin shows the servicing of "
                            "a module in a front bay of a compute tray. That is a scenario "
                            "of the twin's own."
                        ),
                        expert=(
                            "Switch trays terminate the spine. NVIDIA says one can enter "
                            "maintenance mode and be replaced with the rack running, and "
                            "that several may be unavailable. The compute tray, by "
                            "contrast, 'must be taken offline during maintenance'. "
                            "Servicing a compute tray's front-bay module is this twin's own "
                            "scenario."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="fabric",
        name="Scale-out network cabling",
        blurb="The cables that do exist at the tray: on the faceplate, to other racks.",
        limits="Nine cables in this drawing, one per front network module (illustrative)",
        region_ids=["fabric"],
        options=[
            CatalogOption(
                id="ethernet-fabric",
                name="Ethernet fabric",
                summary="Scale-out over NVIDIA's Spectrum-X Ethernet.",
                details=(
                    "The network between racks, plugged into the "
                    "SuperNIC faceplates. NVIDIA's Ethernet platform for "
                    "this use is Spectrum-X. What such a fabric must "
                    "prove under load is the subject of "
                    "DellPowerSwitchSN6000/."
                ),
            ),
            CatalogOption(
                id="infiniband-fabric",
                name="InfiniBand fabric",
                summary="Scale-out over NVIDIA's Quantum InfiniBand.",
                details=(
                    "The alternative scale-out network, lossless by "
                    "construction through credit-based flow control. "
                    "DellQuantumX800/ models it. Either way the cables "
                    "land on the tray's faceplate and stay with the "
                    "rack when a tray is withdrawn."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="build",
        name="Who builds the tray",
        blurb="NVIDIA publishes the design; partners build and integrate the racks.",
        limits="MGX 1.2 reference design, contributed to the Open Compute Project (October 2026)",
        region_ids=["midplane"],
        options=[
            CatalogOption(
                id="partner-built",
                name="Partner-built to the MGX reference design",
                summary="System makers build Vera Rubin racks to NVIDIA's open MGX design.",
                details=(
                    L(
                        standard=(
                            (
                                "MGX is "
                                + "NVIDIA's modular reference design for racks"
                                + ". NVIDIA's May 2026 release lists system builders including "
                                "Dell Technologies, HPE, Lenovo, Supermicro, Foxconn, Quanta "
                                "and Wistron, and NVIDIA contributed the Vera Rubin rack and "
                                "tray designs to the Open Compute Project in October 2026, as "
                                "revision 1.2.0 of the MGX rack and trays specification. A "
                                "rack that arrives built and tested is the subject of "
                                "DellPowerRack/; the tray design moves the same kind of work "
                                "one level down, from the rack to the tray."
                            )
                        ),
                        novice=(
                            "MGX is NVIDIA's reference design for racks, a published "
                            "pattern built from standard modules that other companies can "
                            "follow. NVIDIA's announcement of May 2026 lists companies that "
                            "build systems to it, including Dell Technologies, HPE, "
                            "Lenovo, Supermicro, Foxconn, Quanta and Wistron. In October "
                            "2026 NVIDIA contributed the designs of the Vera Rubin rack and "
                            "tray to the Open Compute Project, an industry group that "
                            "shares hardware designs. They are revision 1.2.0 of the MGX "
                            "rack and trays specification. The DellPowerRack twin is about "
                            "a rack that arrives already built and tested. The tray design "
                            "moves the same kind of work down one level, from the rack to "
                            "the tray."
                        ),
                        expert=(
                            "NVIDIA's modular rack reference design. The May 2026 release "
                            "lists builders including Dell Technologies, HPE, Lenovo, "
                            "Supermicro, Foxconn, Quanta and Wistron; the Vera Rubin rack "
                            "and tray designs went to OCP in October 2026 as MGX rack and "
                            "trays revision 1.2.0. DellPowerRack covers a rack delivered "
                            "built and tested; this moves that work down to the tray."
                        ),
                    )
                ),
            ),
        ],
    ),
]
