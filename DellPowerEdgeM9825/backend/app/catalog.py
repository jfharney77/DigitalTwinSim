"""Component catalog for the PowerEdge M9825 twin: backend data, not frontend
code, exactly like the other rack twins. Categories map onto the anatomy's
regions via ``region_ids`` so the UI can light up where an option physically
lives. Copy is written for a technically skilled reader new to dense
liquid-cooled compute: Dell and AMD vocabulary (OU, ORv3, DLC, CDU, iDRAC,
MPI) is spelled out on first use.

Dell announced the M9825 on May 19, 2026 and said it would be available in
the second half of 2026. Its release gives three facts about the sled:
liquid-cooled, 6th Gen AMD EPYC, factory-integrated IR7000 racks. Dell's
figures are labeled as Dell's and AMD's as AMD's. Where a configuration
detail is not published (enclosure layout, nodes per rack, memory slots,
network options, what beyond the processors is under liquid), the option
says so, and where this twin fills the gap from the predecessor M7725 it
says that too.
"""

from __future__ import annotations

from .anatomy import ENCLOSURES, SLEDS
from .models import CatalogCategory, CatalogOption

_CPUS = [f"cpu{n}-{s}-{e}" for e in ENCLOSURES for s in SLEDS for n in (1, 2)]
_MEM = [f"mem-{s}-{e}" for e in ENCLOSURES for s in SLEDS]
_IO = [f"io-{s}-{e}" for e in ENCLOSURES for s in SLEDS]
_BRANCHES = [f"branch-{e}" for e in ENCLOSURES]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Rack platform",
        blurb=(
            "The M9825 is sold as part of a rack, not as a box: Dell "
            "delivers it in factory-integrated IR7000 racks, its 21-inch "
            "rack built to the Open Compute Project's Open Rack v3 (ORv3) "
            "standard."
        ),
        limits="Nodes and cores per rack not published; this twin assumes the M7725's 72 nodes",
        region_ids=["supply-manifold", "return-manifold", "power-shelves"],
        options=[
            CatalogOption(
                id="m9825-ir7000",
                name="PowerEdge M9825 in a factory-integrated IR7000",
                summary=(
                    "The announced configuration: liquid-cooled sleds on "
                    "6th Gen AMD EPYC processors, racked, plumbed and "
                    "tested before delivery (Dell)."
                ),
                details=(
                    "Dell's May 19, 2026 release describes the M9825 as "
                    "delivering modular, ultra-dense compute in "
                    "factory-integrated IR7000 racks and scaling beyond "
                    "the limits of air-cooled racks. It gives no enclosure "
                    "layout, nodes per rack or cores per rack. This twin "
                    "draws four enclosures of an assumed 36, each a 1OU "
                    "(one Open Rack unit, 48 mm) enclosure of two "
                    "two-socket sleds, which is the M7725's published "
                    "layout. At 256 cores per processor that is 36,864 "
                    "cores, a figure that is this twin's arithmetic and "
                    "not Dell's. Dell stated availability in the second "
                    "half of 2026; no specification sheet had been found "
                    "when this twin was written in November 2026, so it "
                    "does not claim the sled is shipping."
                ),
            ),
            CatalogOption(
                id="m7725-ir7000",
                name="PowerEdge M7725 in an IR7000 (the predecessor)",
                summary=(
                    "The generation before: 64 or 72 two-socket nodes of "
                    "EPYC 9005 processors, 24,000 to 27,000 cores per rack "
                    "(Dell)."
                ),
                details=(
                    "Dell announced the M7725 in October 2024 for the "
                    "IR7000, not the 19-inch IR5000, and both its release "
                    "and its specification sheet say so. A 1OU M7701 "
                    "enclosure holds two M7725 sleds; each sled has two "
                    "5th Gen AMD EPYC 9005 processors of up to 192 cores, "
                    "24 DDR5 memory slots and an iDRAC 10. Seventy-two "
                    "such nodes are 72 × 2 × 192 = 27,648 cores, which "
                    "Dell rounds to 27,000. Its processors are cooled by "
                    "liquid and the rest of the sled by air. It is listed "
                    "here because it is the published machine this twin "
                    "borrows its geometry from."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processors",
        name="Processors",
        blurb=(
            "The whole payload. With no GPU on the sled, the processors "
            "are both the product and most of the heat."
        ),
        limits="Two sockets per sled (third-party coverage); up to 256 cores per processor (AMD)",
        region_ids=_CPUS,
        options=[
            CatalogOption(
                id="epyc-6th-gen-dense",
                name="6th Gen AMD EPYC, dense-core models",
                summary=(
                    "AMD's Venice generation at its highest core counts: "
                    "up to 256 cores and 512 threads in one processor "
                    "(AMD)."
                ),
                details=(
                    "AMD's 6th generation EPYC, code name Venice, is built "
                    "on a 2 nm process and tops out at 256 cores per "
                    "processor in its dense-core form, a core design "
                    "shrunk to fit more of them on a chip at some cost in "
                    "peak clock speed. A two-socket sled is therefore up "
                    "to 512 cores. This is the model the twin's hero "
                    "counter assumes. Coverage of AMD's launch reports the "
                    "top model at a 600 W default power rating; the twin "
                    "uses an illustrative 550 W per processor at full "
                    "load. Which models Dell offers in the M9825 is not "
                    "published."
                ),
            ),
            CatalogOption(
                id="epyc-6th-gen-frequency",
                name="6th Gen AMD EPYC, high-frequency models",
                summary=(
                    "Fewer, faster cores for software licensed per core "
                    "or limited by single-thread speed."
                ),
                details=(
                    "The same generation also comes with fewer cores that "
                    "each run faster. Software that is licensed per core, "
                    "or that cannot spread across many threads, is better "
                    "served this way. A rack of these has fewer cores "
                    "online for much the same watts and coolant, which is "
                    "a reminder that cores per rack is the right measure "
                    "only when the work scales with cores. Dell has not "
                    "published which models the M9825 supports."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb=(
            "DDR5 memory, sized to the core count. Training it is the "
            "longest stage of bring-up."
        ),
        limits="Slot count and capacity not published by Dell; up to 8 TB per socket per third-party coverage",
        region_ids=_MEM,
        options=[
            CatalogOption(
                id="ddr5-rdimm",
                name="DDR5 registered memory",
                summary=(
                    "Server DDR5 in registered modules (RDIMMs), trained "
                    "by the processor at every cold start."
                ),
                details=(
                    "A core without enough memory behind it does little, "
                    "so memory grows with the core count, and with it the "
                    "time each node spends on memory training: the "
                    "processor tunes the timing of every memory signal "
                    "before it trusts the result. That is the stage this "
                    "twin's trace dwells on. Dell has not published the "
                    "M9825's memory slot count or maximum; one "
                    "third-party report gives up to 8 TB per socket. In "
                    "this twin the memory sits in the air lane, as it did "
                    "on the M7725. Whether Dell has moved it under liquid "
                    "on the M9825 is not published."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="liquid-cooling",
        name="Liquid cooling",
        blurb=(
            "Direct liquid cooling (DLC): cold plates on the processors, "
            "fed from the rack's manifolds. One of the two budgets that "
            "bound cores per rack."
        ),
        limits="Liquid-cooled (Dell); which parts beyond the processors, not published",
        region_ids=_BRANCHES + ["supply-manifold", "return-manifold", "cdu", "facility-water"],
        options=[
            CatalogOption(
                id="dlc-cpu-cold-plates",
                name="Cold plates on the processors",
                summary=(
                    "Coolant through a metal plate on each processor "
                    "carries its heat straight to the rack's manifolds."
                ),
                details=(
                    "A cold plate is a metal block with channels for "
                    "coolant, clamped onto the processor. Coolant comes "
                    "from the supply manifold through a quick disconnect, "
                    "a coupling that seals both sides when a sled is "
                    "pulled, and leaves to the return manifold. In this "
                    "twin the plates carry about 79 kW of a 108 kW rack "
                    "(illustrative), and the flow needed to do it inside "
                    "an allowed temperature rise is a hard limit on how "
                    "many processors can run at full load. Dell states the "
                    "M9825 is liquid-cooled and scales beyond the limits "
                    "of air-cooled racks."
                ),
            ),
            CatalogOption(
                id="cdu",
                name="Coolant distribution unit (CDU)",
                summary=(
                    "Pumps and a heat exchanger between the rack's loop "
                    "and the building's water."
                ),
                details=(
                    "The CDU circulates the rack's own coolant and hands "
                    "its heat to facility water through a heat exchanger, "
                    "so building water never enters a sled. It can sit in "
                    "the rack or serve a row; that is a site decision. Its "
                    "pump flow sets the coolant budget: this twin runs "
                    "120 L/min and a 12 °C maximum rise, both "
                    "illustrative. The PhysicsCDU app in this repo "
                    "simulates the unit itself."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="air-side",
        name="Air-side heat",
        blurb=(
            "Whatever is not under a cold plate still makes heat, and it "
            "has to leave the room somehow."
        ),
        limits="About 29 kW of 108 kW in this twin (illustrative); the real split is not published",
        region_ids=["rear-door"] + _MEM + _IO,
        options=[
            CatalogOption(
                id="rear-door-hx",
                name="Rear-door heat exchanger",
                summary=(
                    "A water-cooled coil across the back of the rack that "
                    "takes the heat out of the air before it reaches the "
                    "room."
                ),
                details=(
                    "The M7725 cooled its processors with liquid and the "
                    "rest of the sled with air, and the IR7000 offers a "
                    "rear-door heat exchanger so that air-side heat also "
                    "ends up in water; Dell describes the rack as able to "
                    "capture nearly 100% of the heat it creates. This twin "
                    "models the M9825 the same way and books memory, I/O "
                    "and standby heat to air. If Dell has put more of the "
                    "M9825 under liquid, the air column shrinks and the "
                    "liquid column grows; the identity between them and "
                    "the load does not change."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Rack power",
        blurb=(
            "Power shelves and a busbar. The other budget that bounds "
            "cores per rack."
        ),
        limits="33 kW per IR7000 shelf (Dell, M7725 specification); five shelves, N+1, in this twin",
        region_ids=["power-shelves"],
        options=[
            CatalogOption(
                id="shelf-33kw",
                name="33 kW power shelf",
                summary=(
                    "Six 5,500 W supplies in one shelf, feeding a DC "
                    "busbar the sleds clip onto."
                ),
                details=(
                    "In an Open Rack the sleds carry no power supplies of "
                    "their own. Shelves convert the building's AC to DC "
                    "once and feed a busbar, a metal bar down the back of "
                    "the rack. Dell's M7725 specification lists the "
                    "IR7000 shelf at six 5,500 W supplies, 33 kW. This "
                    "twin fits five and holds one in reserve (N+1), so "
                    "132 kW is usable against about 108 kW at full load. "
                    "With four shelves the usable 99 kW covers 66 nodes at "
                    "1,500 W, so 3,072 of the rack's 36,864 cores could "
                    "not be run at full load. The per-node wattage is "
                    "illustrative; the arithmetic is the point."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="network",
        name="Networking",
        blurb=(
            "The only thing that joins 72 separate servers into one "
            "machine. There is no in-rack scale-up fabric, because there "
            "are no GPUs to fuse."
        ),
        limits="M9825 network options not published",
        region_ids=_IO,
        options=[
            CatalogOption(
                id="cluster-nic",
                name="Cluster network card",
                summary=(
                    "A high-speed Ethernet or InfiniBand card per sled, "
                    "onto the cluster's leaf switches."
                ),
                details=(
                    "CPU clusters scale out: a job is divided across "
                    "nodes, and the pieces exchange data over the network, "
                    "usually through MPI (the Message Passing Interface). "
                    "The M7725 offered an OCP 3.0 network card slot and "
                    "two PCIe slots per node; the M9825's options are not "
                    "published. The fabric twins in this repo "
                    "(DellPowerSwitchSN6000, DellQuantumX800, "
                    "DellPowerSwitchZ9964F) are what these cards plug "
                    "into."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management",
        blurb=(
            "An iDRAC on every sled and a rack controller above them, "
            "which decides when a sled may draw power."
        ),
        limits="One management controller per sled; M9825 iDRAC generation not published",
        region_ids=["rack-mgmt"] + _IO,
        options=[
            CatalogOption(
                id="idrac-rack-controller",
                name="iDRAC and rack management",
                summary=(
                    "The always-on controller on each sled, and the rack "
                    "controller that sequences power against flow and "
                    "shelf capacity."
                ),
                details=(
                    "The iDRAC (integrated Dell Remote Access Controller) "
                    "is the small computer on every PowerEdge that runs "
                    "on standby power, reports sensors and switches the "
                    "server on and off; the M7725 carried iDRAC 10. In a "
                    "rack this dense something must also decide the order "
                    "in which sleds power on, and refuse to release one "
                    "whose branch has no flow. This twin gives that job "
                    "to rack management and models a two-wave release. "
                    "Dell has not published the M9825's sequencing."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="air-cooled-alternative",
        name="The air-cooled alternative",
        blurb=(
            "Dell announced air-cooled servers on the same processors at "
            "the same event. They are the other answer to the same "
            "question."
        ),
        limits="Not part of an M9825 rack; listed for comparison",
        region_ids=[],
        options=[
            CatalogOption(
                id="r9825-air",
                name="PowerEdge R9825 and R9815",
                summary=(
                    "Dual-socket 3U and single-socket 2U servers on 6th "
                    "Gen AMD EPYC, with no liquid cooling required (Dell)."
                ),
                details=(
                    "Dell's release positions the R9825 (dual-socket, 3U) "
                    "and R9815 (single-socket, 2U) as the way to run these "
                    "processors without liquid cooling or data centre "
                    "retrofits. The price of air is space: a processor of "
                    "this power needs a tall heatsink and a great deal of "
                    "airflow, so the server is three rack units where the "
                    "M7725's liquid-cooled enclosure fitted two nodes in "
                    "one. A site that already has liquid to the rack buys "
                    "density with the M9825; a site that does not buys the "
                    "R9825 and uses more floor."
                ),
            ),
        ],
    ),
]
