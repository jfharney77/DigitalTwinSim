"""Server-anatomy data: a PowerEdge R770 (2U, two Xeon 6, rear I/O), annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized; favor a correct mental model over exact millimetres (project scope
guardrail).

The view is a top-down look into the 2U chassis, front at the left, on the
same 100 x 46 canvas as the R760 twin so the two can be compared. The drive
bay and the fan wall come first. Then the host processor module (HPM), drawn
as the T that ITPro's review describes: a wide bar carrying two processors
and four banks of memory, and a stem running back between the two power
supplies in the rear corners. Everything else plugs into the stem: two
risers, an OCP network card, the BOSS boot module, and the DC-SCM card that
carries iDRAC10.

The geometry lessons, all pinned by tests: the DC-SCM is drawn outside the
HPM, the only thing between them is one connector (the DC-SCI), the DC-SCM is
smaller than either processor, and the HPM's stem runs between the supplies.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import NodeAnatomy, NodeRegion, Photo, SourceLink, Stat

# The only shipped visual is a self-contained schematic drawn for this
# project, not a Dell product image, with an honest credit line.
NODE_ILLO = Photo(
    url="/r770-modules.svg",
    caption=(
        "The server as modules, schematically: a host processor module, and "
        "a management card that wakes first, joined by one standard connector."
    ),
    credit="Schematic illustration by this project, not a Dell product image",
)

_FAN_DESC = (
    "One of six hot-swap fans in a wall behind the drive bay. Dell offers "
    "them in two grades it calls high-performance Silver and Gold; the "
    "hotter processors and GPU builds need Gold. They pull air front to rear "
    "across the drives, the memory, the processors and out past the power "
    "supplies. In this twin they stay still until the main rails come up: on "
    "standby power the only thing awake is the management card, and it does "
    "not need them."
)

_DIMM_DESC = (
    "One of four banks of eight DDR5 slots, 32 in all, 16 per processor. "
    "Each Xeon 6 has eight memory channels with two slots per channel. Dell "
    "rates the server for registered DDR5 at up to 6,400 MT/s (megatransfers "
    "per second) with one module per channel and 5,200 MT/s with two, and "
    "for up to 8 TB with 256 GB modules on the P-core processors. The "
    "memory is part of the host processor module: it is soldered-down "
    "sockets on the same board as the processors. Every module has to be "
    "trained at power-on, which is the longest stage in the trace."
)

_CPU_DESC = (
    "One of two Intel Xeon 6 processors. Dell sells the R770 with either "
    "kind: P-cores (performance cores, up to 86 per processor) or E-cores "
    "(efficient cores, up to 144 per processor). The processors, their "
    "voltage regulators and the memory sit on the host processor module, "
    "which is what used to be called the motherboard. They receive no power "
    "until the management card on the other side of the DC-SCI connector "
    "has finished checking the firmware they are about to run."
)

_PSU_DESC = (
    "One of two hot-swap power supplies. ITPro's review notes that the "
    "board is T-shaped so the supplies can sit one on each side of the "
    "chassis, which improves airflow; this drawing puts one in each rear "
    "corner for that reason. Dell lists ratings from 800 W to 3,200 W, most "
    "of them Titanium efficiency. A supply has two outputs that matter "
    "here: a small standby output that is live whenever AC is present, and "
    "the main 12 V output that turns on only when the server is told to "
    "power up. DC-MHS has its own supply specification, M-CRPS; the sources "
    "this twin read do not say whether Dell's units follow it."
)

_RISER_DESC = (
    "A PCIe riser: a small board that turns connectors on the host "
    "processor module into card slots at the rear. On a DC-MHS server the "
    "riser reaches the board through M-XIO, the family's standard "
    "connector for PCIe and CXL (Compute Express Link) peripherals, "
    "instead of a connector only one vendor's board has. StorageReview "
    "counts up to eight PCIe Gen5 slots depending on configuration, and "
    "GPUs up to two 350 W double-wide cards. Power for hungry cards comes "
    "over a separate standard connector, PICPWR, which can meter it."
)

ANATOMY = NodeAnatomy(
    id="r770",
    name="PowerEdge R770 · 2U Xeon 6 server built from DC-MHS modules",
    vendor="Dell Technologies",
    form_factor="2U rack server, two sockets, rear I/O or front (cold-aisle) I/O",
    generation="17th-generation PowerEdge (Intel Xeon 6, iDRAC10)",
    year=2025,
    width=100,
    height=46,
    overview=L(
        novice=(
            "This is Dell's standard two-processor rack server, the machine "
            "that replaces the PowerEdge R760. From the outside it looks like "
            "its predecessor. The change is in how it is put together. In "
            "most servers, one big circuit board, the motherboard, carries "
            "everything: the processors, the memory, and also the small "
            "separate computer that manages the machine and lets an "
            "administrator reach it remotely. Here those are separate parts. "
            "The processors and memory sit on one board, called the host "
            "processor module. The management computer, which Dell calls "
            "iDRAC10, sits on its own small card. The two meet at a single "
            "connector whose shape and wiring are published by an industry "
            "group, the Open Compute Project, so the parts on either side "
            "can be designed and replaced independently. This simulation "
            "shows one consequence. When you plug the server in, the small "
            "card wakes first and alone, checks that the startup software "
            "has not been tampered with, and only then lets the big board "
            "have power."
        ),
        plain=(
            "The R770 is Dell's 2U, two-processor server on Intel Xeon 6, the "
            "successor to the R760. What is new is the construction: it "
            "follows the Open Compute Project's DC-MHS standard, which splits "
            "a server into modules with published connectors. The board with "
            "the processors and memory is the host processor module (HPM). "
            "The management controller, iDRAC10, is no longer a chip on that "
            "board; it is a separate card, the DC-SCM, plugged into one "
            "standard connector. In the power-on trace that separation is "
            "visible: standby power wakes only the DC-SCM, iDRAC10 boots "
            "there and verifies the host's firmware, and the HPM is energized "
            "only after that. The same split is what lets Dell build the "
            "server with its ports at the rear or at the front."
        ),
        standard=(
            "The PowerEdge R770 is Dell's 2U two-socket Intel Xeon 6 server "
            "and the R760's successor: 32 DDR5 slots, up to 40 E3.S NVMe "
            "drives, and iDRAC10. StorageReview calls it Dell's first full "
            "adoption of the Open Compute Project's DC-MHS (Data Center "
            "Modular Hardware System), and that is the idea this twin is "
            "built around: the motherboard stops being the server. The "
            "board that carries the processors and memory is a host "
            "processor module (HPM). The management controller is not on "
            "it. iDRAC10 lives on a DC-SCM (Datacenter-ready Secure Control "
            "Module), a separate card that also holds the root of trust and, "
            "by Dell's account, the BIOS and platform control logic, and "
            "joins the HPM through one standard edge connector, the DC-SCI. "
            "Risers reach the HPM over M-XIO connectors, the BOSS boot "
            "module is a DC-MHS card, and peripheral power runs over "
            "PICPWR. The power-on trace shows what the split means in "
            "practice: standby power reaches the DC-SCM alone, iDRAC10 "
            "boots and verifies the host firmware there, and the HPM draws "
            "its first watt only afterwards. The drawing says the same "
            "thing in space: the DC-SCM sits outside the HPM, and one "
            "connector is all that lies between them."
        ),
        technical=(
            "2U 2S Xeon 6 (up to 86 P-cores or 144 E-cores per socket), 32 "
            "DDR5 RDIMM, up to 40 E3.S Gen5 NVMe, up to four OCP NIC 3.0, "
            "rear or front I/O. DC-MHS construction: HPM carries sockets, "
            "DIMMs and VRs; DC-SCM carries iDRAC10 (Nuvoton Arbel, four "
            "64-bit cores, 2 GB DDR4, OpenBMC-based), the hardware root of "
            "trust and, per Dell, BIOS and control FPGA logic; DC-SCI joins "
            "them. M-XIO risers, BOSS-N1 DC-MHS, PICPWR peripheral power. "
            "Asserted: scm + host + peripheral = total watts on every step; "
            "host watts 0 until firmware is verified; unverifiedHostWatts 0 "
            "throughout; memory training holds max dwell. Geometry pinned: "
            "SCM outside the HPM, one connector between, stem between the "
            "PSUs. The HPM form factor Dell uses is not stated in the "
            "sources read."
        ),
        expert=(
            "2U 2S Xeon 6, DC-MHS: HPM + DC-SCM (iDRAC10, RoT, BIOS flash) "
            "over DC-SCI; M-XIO risers, PICPWR. SCM up and firmware verified "
            "on standby before HPM main rails."
        ),
    ),
    regions=[
        NodeRegion(
            id="drive-bay", kind="storage", label="Drive bay",
            x=0, y=0, w=9, h=46,
            description=(
                L(
                    standard=(
                        (
                            "The front drive bay and its backplane. "
                            "The R770's densest option is 40 E3.S NVMe "
                            "drives (E3.S is "
                            + term(
                                "E3.S",
                                "a slim solid-state form factor from the "
                                "EDSFF family",
                            )
                            + (
                                "; StorageReview lists 614.4 TB at that "
                                "count), with smaller E3.S builds of 8, "
                                "16 and 32, and 2.5-inch SAS/SATA builds "
                                "of 16 or 24. A front PERC (PowerEdge "
                                "RAID Controller) card sits behind the "
                                "backplane in the builds that use one. "
                                "The backplane takes its power over "
                                "PICPWR, "
                                + term(
                                    "PICPWR",
                                    "DC-MHS's standard connector for "
                                    "peripheral power",
                                )
                                + ". In the front-I/O version of the "
                                "server the network cards and management "
                                "port move to this face, and the drive "
                                "count falls to make room."
                            )
                        )
                    ),
                    novice=(
                        "The front of the server is where the storage "
                        "drives slide in. Behind them is the backplane, a "
                        "board the drives plug into. The fullest version "
                        "of the R770 holds 40 drives of a slim "
                        "solid-state type called E3.S, which belongs to a "
                        "family of drive shapes known as EDSFF. They are "
                        "NVMe drives, which means they talk to the "
                        "processors directly over fast PCIe links. The "
                        "review site StorageReview puts 40 of them at "
                        "614.4 TB. Smaller versions take 8, 16 or 32 E3.S "
                        "drives, and others take 16 or 24 of the older "
                        "2.5-inch SAS or SATA drives. Some versions have "
                        "a PERC card behind the backplane. PERC is the "
                        "PowerEdge RAID Controller, a card that groups "
                        "drives so that one can fail without losing data. "
                        "The backplane gets its power through PICPWR, the "
                        "standard plug that DC-MHS defines for powering "
                        "parts other than the main board. DC-MHS is the "
                        "set of open standards this server is built to. "
                        "There is also a front-I/O version of the server. "
                        "In it the network cards and the management port "
                        "move to this front face, and some drive bays are "
                        "given up to make room."
                    ),
                    expert=(
                        "Front bay and backplane: up to 40 E3.S NVMe "
                        "(614.4 TB per StorageReview), or 8, 16 or 32 "
                        "E3.S, or 16 or 24 2.5-inch SAS/SATA, with a "
                        "front PERC where used. Backplane power over "
                        "PICPWR. Front-I/O builds move NICs and the "
                        "management port here and lose bays."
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
            id="dimm-a", kind="memory", label="DDR5 · 8 slots",
            x=18, y=0.5, w=30, h=5, description=_DIMM_DESC,
        ),
        NodeRegion(
            id="cpu-1", kind="cpu", label="Xeon 6 · CPU 1",
            x=24, y=6.5, w=18, h=10.5, description=_CPU_DESC,
        ),
        NodeRegion(
            id="dimm-b", kind="memory", label="DDR5 · 8 slots",
            x=18, y=18, w=30, h=4.5, description=_DIMM_DESC,
        ),
        NodeRegion(
            id="dimm-c", kind="memory", label="DDR5 · 8 slots",
            x=18, y=23.5, w=30, h=4.5, description=_DIMM_DESC,
        ),
        NodeRegion(
            id="cpu-2", kind="cpu", label="Xeon 6 · CPU 2",
            x=24, y=29, w=18, h=10.5, description=_CPU_DESC,
        ),
        NodeRegion(
            id="dimm-d", kind="memory", label="DDR5 · 8 slots",
            x=18, y=40.5, w=30, h=5, description=_DIMM_DESC,
        ),
        NodeRegion(
            id="hpm-stem", kind="hpm", label="HPM stem",
            x=50, y=10, w=10, h=26,
            description=(
                L(
                    standard=(
                        (
                            "The rear part of the host processor "
                            "module (HPM): the stem of the T. An HPM "
                            "is "
                            + term(
                                "HPM",
                                "the DC-MHS name for the board that "
                                "carries the processors and memory, the "
                                "board a conventional server calls its "
                                "motherboard",
                            )
                            + ". What it no longer carries is the "
                            "management controller. The stem is where "
                            "the rest of the server plugs in: M-XIO "
                            "connectors for the risers, the sockets "
                            "for OCP cards and the BOSS module, PICPWR "
                            "connectors for peripheral power, and the "
                            "DC-SCI edge connector for the management "
                            "card. It also holds the board's own "
                            "sequencing logic and voltage regulators, "
                            "which bring the main rails up when the "
                            "management card asks. DC-MHS defines "
                            "several HPM sizes; the sources this twin "
                            "read do not say which one Dell's board "
                            "follows."
                        )
                    ),
                    novice=(
                        "This is the back part of the server's main "
                        "board. The board is shaped like a letter T, and "
                        "this is the upright of the T. In an ordinary "
                        "server the main board is called the motherboard. "
                        "In DC-MHS, the set of open standards this server "
                        "follows, it is called the host processor module, "
                        "or HPM, and it carries the processors and the "
                        "memory. One thing a motherboard used to carry is "
                        "missing from it: the management controller, the "
                        "small computer that looks after the server, now "
                        "lives on a card of its own. The stem is where "
                        "everything else plugs into the board. It has "
                        "M-XIO connectors for the risers, which are the "
                        "carriers that hold add-in cards. It has sockets "
                        "for OCP network cards and for the BOSS module "
                        "that holds the operating system. It has PICPWR "
                        "connectors that send power to other parts, and "
                        "the DC-SCI edge connector that the management "
                        "card plugs into. The stem also holds the board's "
                        "own sequencing logic and voltage regulators. "
                        "These switch on the main power lines inside the "
                        "server, in the right order, when the management "
                        "card asks them to. DC-MHS allows several sizes "
                        "of board. The sources this twin read do not say "
                        "which size Dell's board is."
                    ),
                    expert=(
                        "The stem of the T-shaped HPM, the DC-MHS board "
                        "for processors and memory, without the BMC. "
                        "Attach points: M-XIO for risers, OCP and BOSS "
                        "sockets, PICPWR, and the DC-SCI edge connector. "
                        "Holds the sequencing logic and VRs that raise "
                        "the main rails on the management card's request. "
                        "Which DC-MHS HPM outline Dell follows is not "
                        "stated in the sources read."
                    ),
                )
            ),
        ),
        NodeRegion(
            id="psu-1", kind="power", label="PSU 1",
            x=62, y=0, w=38, h=8.5, description=_PSU_DESC,
        ),
        NodeRegion(
            id="riser-1", kind="riser", label="Riser · M-XIO",
            x=64, y=9.5, w=36, h=5, description=_RISER_DESC,
        ),
        NodeRegion(
            id="ocp-nic", kind="network", label="OCP NIC 3.0",
            x=66, y=15.5, w=34, h=5,
            description=(
                L(
                    standard=(
                        "An OCP NIC 3.0 card: a network adapter in the Open Compute "
                        "Project's standard small form factor, hot-insertable from "
                        "the rear without opening the lid. Dell offers cards from "
                        "1 GbE to 400 GbE, and StorageReview counts up to four OCP "
                        "slots across the rear and the front riser. The OCP card "
                        "was the first standard module most servers adopted; "
                        "DC-MHS extends the same approach to the rest of the "
                        "machine."
                    ),
                    novice=(
                        "A network card connects the server to the "
                        "network. This one is built to a standard small "
                        "size called OCP NIC 3.0, set by the Open Compute "
                        "Project, a group of companies that publish "
                        "shared hardware designs. It slides in from the "
                        "back of the server without anyone taking the lid "
                        "off. Dell offers these cards at speeds from 1 "
                        "GbE up to 400 GbE, and StorageReview counts up "
                        "to four OCP slots between the back of the server "
                        "and the front riser. The OCP card was the first "
                        "standard, swappable part that most servers took "
                        "up. DC-MHS takes the same idea and applies it to "
                        "the rest of the machine."
                    ),
                    expert=(
                        "OCP NIC 3.0, hot-insertable from the rear with "
                        "the lid on. 1 GbE to 400 GbE; up to four OCP "
                        "slots across rear and front riser "
                        "(StorageReview). The first standard module most "
                        "servers adopted; DC-MHS extends the approach."
                    ),
                )
            ),
        ),
        NodeRegion(
            id="boss", kind="boot", label="BOSS-N1 DC-MHS",
            x=66, y=21.5, w=34, h=3.5,
            description=(
                L(
                    standard=(
                        "The BOSS-N1 (Boot Optimized Storage Solution): two M.2 NVMe "
                        "drives in a hardware mirror that hold the operating system, "
                        "so every front bay is free for data. In the R760 it was a "
                        "cabled module. Here it is a DC-MHS card that plugs "
                        "straight into the board, between the two rear OCP slots "
                        "(ITPro), and StorageReview notes the newer drives carry "
                        "heatsinks."
                    ),
                    novice=(
                        "BOSS-N1 stands for Boot Optimized Storage "
                        "Solution. It is a small module holding two M.2 "
                        "NVMe drives, which are solid-state drives about "
                        "the size of a stick of gum. The two are kept as "
                        "exact copies of each other, called a mirror, by "
                        "hardware on the module, so if one fails the "
                        "other carries on. The operating system lives "
                        "here. That leaves every drive bay on the front "
                        "free for data. In the older R760 this module was "
                        "joined to the board by a cable. Here it is a "
                        "DC-MHS card that plugs straight into the board, "
                        "between the two OCP slots at the back, as "
                        "ITPro's review describes. StorageReview notes "
                        "that the newer drives carry heatsinks, the metal "
                        "fins that help them shed heat."
                    ),
                    expert=(
                        "BOSS-N1: two M.2 NVMe drives in a hardware "
                        "mirror for the OS, freeing every front bay. A "
                        "direct-plug DC-MHS card between the rear OCP "
                        "slots (ITPro) where the R760's was cabled; the "
                        "newer drives carry heatsinks (StorageReview)."
                    ),
                )
            ),
        ),
        NodeRegion(
            id="dc-sci", kind="connector", label="DC-SCI",
            x=61, y=26, w=4, h=5,
            description=(
                L(
                    standard=(
                        (
                            "The DC-SCI (Datacenter-ready Secure "
                            "Control Interface): the edge connector "
                            "between the management card and the host "
                            "processor module, and the joint this twin "
                            "is about. Its pinout is an Open Compute "
                            "Project specification, not a Dell "
                            "drawing. Across it run standby power to "
                            "the card, the low-speed management buses, "
                            "the flash and serial links to the host, "
                            "and LTPI, "
                            + term(
                                "LTPI",
                                "a tunnel that carries many slow signals "
                                "over a few fast pairs",
                            )
                            + ". Because the interface is fixed, the "
                            "board on one side and the card on the "
                            "other can be revised separately."
                        )
                    ),
                    novice=(
                        "DC-SCI stands for Datacenter-ready Secure "
                        "Control Interface. It is the connector along the "
                        "edge of the management card, where that card "
                        "plugs into the main board. This joint is what "
                        "the whole twin is about. Which signal goes on "
                        "which pin is laid down in a specification from "
                        "the Open Compute Project, not in a private Dell "
                        "drawing. Several things cross the connector. "
                        "There is standby power, the small supply that "
                        "keeps the management card running while the rest "
                        "of the server is off. There are the slow buses "
                        "the card uses to read sensors and control parts. "
                        "There are the links to the server's firmware "
                        "chips and its serial console. And there is LTPI, "
                        "a tunnel that packs many slow signals onto a few "
                        "fast pairs of wires. Because the connector is "
                        "fixed by a standard, the board on one side and "
                        "the card on the other can each be redesigned "
                        "without changing the other."
                    ),
                    expert=(
                        "DC-SCI: the OCP-specified edge connector between "
                        "the DC-SCM and the HPM, the joint this twin is "
                        "about. Carries standby power, low-speed "
                        "management buses, flash and serial links to the "
                        "host, and LTPI. A fixed interface lets board and "
                        "card be revised separately."
                    ),
                )
            ),
        ),
        NodeRegion(
            id="dc-scm", kind="scm", label="DC-SCM · iDRAC10",
            x=66, y=26, w=34, h=5,
            description=(
                L(
                    standard=(
                        (
                            "The DC-SCM (Datacenter-ready Secure "
                            "Control Module): "
                            + term(
                                "DC-SCM",
                                "a card about the size of an OCP network "
                                "card that carries iDRAC10, the server's "
                                "BMC (baseboard management controller)",
                            )
                            + ". In ITPro's review unit it occupied the "
                            "right-hand rear OCP position. Dell's "
                            "support article describes iDRAC10 as "
                            "built on a Nuvoton Arbel chip with four "
                            "64-bit cores at 1 GHz and 2 GB of memory, "
                            "running software based on OpenBMC with "
                            "Dell's own additions, with a hardware "
                            "root of trust; the article says the "
                            "DC-SCM also holds the BIOS and control "
                            "FPGA logic. This is the part that wakes "
                            "first. It runs on standby power whenever "
                            "the server has AC, with the host on or "
                            "off. The iDRAC twin in this repo covers "
                            "its predecessor, iDRAC9, which was "
                            "soldered to the motherboard."
                        )
                    ),
                    novice=(
                        "DC-SCM stands for Datacenter-ready Secure "
                        "Control Module. It is a card about the size of "
                        "an OCP network card, and it carries iDRAC10. "
                        "iDRAC10 is the server's BMC, or baseboard "
                        "management controller: a small computer inside "
                        "the server that watches its health and can "
                        "switch it on and off from far away. In the "
                        "server ITPro reviewed, the card sat in the "
                        "right-hand OCP position at the back. Dell's "
                        "support article says iDRAC10 is built on a chip "
                        "called Nuvoton Arbel, with four 64-bit cores "
                        "running at 1 GHz and 2 GB of memory. Its "
                        "software is based on OpenBMC, an open-source "
                        "project, with Dell's own additions. It has a "
                        "hardware root of trust, a key fixed in the chip "
                        "that all firmware is checked against. The "
                        "article also says this card holds the BIOS, the "
                        "server's start-up firmware, and control FPGA "
                        "logic. This is the part of the server that wakes "
                        "first. It runs on standby power whenever the "
                        "server is plugged in, whether the server itself "
                        "is on or off. The iDRAC twin in this repo covers "
                        "the version before it, iDRAC9, which was "
                        "soldered onto the motherboard."
                    ),
                    expert=(
                        "DC-SCM: an OCP-NIC-sized card carrying iDRAC10, "
                        "in the right-hand rear OCP position on ITPro's "
                        "unit. Per Dell: Nuvoton Arbel, four 64-bit cores "
                        "at 1 GHz, 2 GB, OpenBMC-based with Dell "
                        "additions, hardware root of trust, plus the BIOS "
                        "and control FPGA logic. Wakes first, on standby "
                        "power whenever AC is present. The iDRAC twin "
                        "covers the soldered-down iDRAC9."
                    ),
                )
            ),
        ),
        NodeRegion(
            id="riser-2", kind="riser", label="Riser · M-XIO",
            x=64, y=32, w=36, h=4.5, description=_RISER_DESC,
        ),
        NodeRegion(
            id="psu-2", kind="power", label="PSU 2",
            x=62, y=37.5, w=38, h=8.5, description=_PSU_DESC,
        ),
    ],
    stats=[
        Stat(label="Processors", value="2x Intel Xeon 6: up to 86 P-cores or 144 E-cores each"),
        Stat(label="Memory", value="32 DDR5 RDIMM slots, up to 6,400 MT/s; up to 8 TB on P-core parts"),
        Stat(label="Drives", value="Up to 40 E3.S Gen5 NVMe (614.4 TB, StorageReview); or 16/24 x 2.5-inch SAS/SATA"),
        Stat(label="Management", value="iDRAC10 on a DC-SCM card: Nuvoton Arbel, 4 cores, 2 GB (Dell)"),
        Stat(label="Construction", value="OCP DC-MHS: HPM, DC-SCM over DC-SCI, M-XIO risers, PICPWR, BOSS-N1 DC-MHS"),
        Stat(label="Networking", value="Up to four OCP NIC 3.0 cards, 1 GbE to 400 GbE"),
        Stat(label="Expansion", value="Up to eight PCIe Gen5 slots; up to two 350 W double-wide GPUs"),
        Stat(label="Power", value="Two hot-swap supplies, 800 W to 3,200 W"),
        Stat(label="Cooling", value="Six hot-swap fans (Silver or Gold); direct liquid cooling optional"),
        Stat(label="I/O position", value="Rear, or front (cold-aisle) I/O: a first for the R7x0 line"),
        Stat(label="Size", value="2U, 86.8 mm high, about 802 mm deep (815 mm with front I/O)"),
    ],
    photo=NODE_ILLO,
    sources=[
        SourceLink(
            label="StorageReview: Dell PowerEdge R770 review (DC-MHS, HPM, M-XIO, PICPWR, drive and PSU options)",
            url="https://www.storagereview.com/review/dell-poweredge-r770-review-modular-powerful-and-ai-ready",
        ),
        SourceLink(
            label="ITPro: Dell PowerEdge R770 review (T-shaped board, DC-SCM in an OCP position, hot and cold aisle)",
            url="https://www.itpro.com/infrastructure/servers-and-storage/dell-poweredge-r770-review-an-incredibly-flexible-and-powerful-xeon-6-rack-server",
        ),
        SourceLink(
            label="Dell support: iDRAC10 overview (DC-MHS, DC-SCM, OpenBMC base, Nuvoton Arbel, root of trust, licences)",
            url="https://www.dell.com/support/kbdoc/en-us/000348267",
        ),
        SourceLink(
            label="ITPro: Dell iDRAC10 review (iDRAC10 ships as a DC-SCM module on Gen17 servers)",
            url="https://www.itpro.com/infrastructure/servers-and-storage/dell-idrac10-review-the-best-remote-server-management-solution-just-got-even-better",
        ),
        SourceLink(
            label="Dell support: PowerEdge R770 manuals and documents",
            url="https://www.dell.com/support/product-details/en-au/product/poweredge-R770/resources/manuals",
        ),
        SourceLink(
            label="Open Compute Project: DC-MHS project page (the specification family)",
            url="https://www.opencompute.org/projects/dc-mhs",
        ),
        SourceLink(
            label="Open Compute Project: DC-SCM specification, revision 2.1",
            url="https://www.opencompute.org/documents/ocp-dc-scm-rev2-1-ver1-1-pdf-1",
        ),
        SourceLink(
            label="Open Compute Project: DC-SCM 2.0 LTPI specification",
            url="https://www.opencompute.org/documents/ocp-dc-scm-2-0-ltpi-ver-1-0-pdf",
        ),
    ],
)


# The Power-on page's landing prose, leveled by the same mechanism as
# everything else; the frontend renders whatever it is sent.
POWERON_INTRO_TITLE = L(
    novice="What happens inside this server between plugging it in and it being ready",
    plain="What happens when a server built from standard modules powers on",
    standard="What happens when a DC-MHS server powers on",
    technical="R770 power-on: standby, DC-SCM, verification, then the HPM",
    expert="R770 power-on trace",
)

POWERON_INTRO = L(
    novice=(
        "A server has two computers in it: the big one that does the work, "
        "and a small one that looks after it. In this server they are "
        "separate parts joined by one connector. When the power cord goes "
        "in, only the small one wakes. It starts itself, checks that the "
        "big computer's startup software is genuine, and finds out which "
        "parts are fitted. Only then does the big computer get power, test "
        "its memory, find its drives and start its operating system. Play "
        "the timeline and watch which parts light up, and in what order."
    ),
    plain=(
        "The R770 is built from modules. The management controller, "
        "iDRAC10, sits on its own card, the DC-SCM, separate from the board "
        "with the processors. When AC is applied, standby power wakes only "
        "that card. iDRAC10 boots, verifies the host firmware and "
        "identifies the fitted modules. Then the main rails come up, the "
        "processors train their memory, find their devices and boot. Play "
        "the trace and watch each stage light the part it runs on."
    ),
    standard=(
        "The R770 is a host processor module (HPM) and a management card "
        "(the DC-SCM, carrying iDRAC10) joined by one standard connector. "
        "When AC is applied, the supplies' standby output wakes the DC-SCM "
        "and nothing else. iDRAC10 boots from its hardware root of trust, "
        "verifies the host firmware, and identifies every module on the "
        "sideband buses. Only then do the main rails energize the HPM: the "
        "processors train 32 DDR5 slots, enumerate PCIe and boot from the "
        "BOSS mirror. Play the trace and watch each stage light the "
        "hardware it runs on."
    ),
    technical=(
        "Power-on of a DC-MHS 2U: standby rail to the DC-SCM over DC-SCI, "
        "iDRAC10 boot from the hardware root of trust, host firmware "
        "verification (firmwareVerified false to true with hostWatts 0), "
        "module inventory on standby, main rails and fans, DDR5 training "
        "(max dwell), PCIe enumeration over M-XIO, UEFI boot from BOSS-N1. "
        "Watts are a three-term ledger by module. Timings and watts are "
        "illustrative."
    ),
    expert=(
        "DC-MHS bring-up: standby, DC-SCM boot, RoT verify, inventory, main "
        "rails, DDR5 training, PCIe, UEFI boot. unverifiedHostWatts = 0."
    ),
)
