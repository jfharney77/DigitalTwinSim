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

from twinkit.glossary import term

from .anatomy import ENCLOSURES, SLEDS
from .leveling import L
from .models import CatalogCategory, CatalogOption

_CPUS = [f"cpu{n}-{s}-{e}" for e in ENCLOSURES for s in SLEDS for n in (1, 2)]
_MEM = [f"mem-{s}-{e}" for e in ENCLOSURES for s in SLEDS]
_IO = [f"io-{s}-{e}" for e in ENCLOSURES for s in SLEDS]
_BRANCHES = [f"branch-{e}" for e in ENCLOSURES]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Rack platform",
        blurb=L(
            standard=(
                "The M9825 is sold as part of a rack, not as a box: Dell "
                "delivers it in factory-integrated IR7000 racks, its 21-inch "
                "rack built to the Open Compute Project's Open Rack v3 (ORv3) "
                "standard."
            ),
            novice=(
                "You cannot buy an M9825 as a single box. Dell delivers it "
                "already built into a rack at the factory. The rack is "
                "Dell's IR7000. It is 21 inches wide, wider than the usual "
                "19 inches, and follows a shared industry design called "
                "Open Rack version 3 (ORv3), published by a group called "
                "the Open Compute Project."
            ),
            expert=(
                "Rack-delivered only: factory-integrated IR7000, Dell's "
                "21-inch OCP ORv3 rack."
            ),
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
                details=L(
                    standard=(
                        "Dell's May 19, 2026 release describes the M9825 "
                        "as delivering modular, ultra-dense compute in "
                        "factory-integrated IR7000 racks and scaling "
                        "beyond the limits of air-cooled racks. It gives "
                        "no enclosure layout, nodes per rack or cores per "
                        "rack. This twin draws four enclosures of an "
                        "assumed 36, each a 1OU ("
                        + term("1OU", "one Open Rack unit, 48 mm")
                        + ") enclosure of two two-socket sleds, which is the "
                        "M7725's published layout. At 256 cores per "
                        "processor that is 36,864 cores, a figure that is "
                        "this twin's arithmetic and not Dell's. Dell "
                        "stated availability in the second half of 2026; "
                        "no specification sheet had been found when this "
                        "twin was written in November 2026, so it does not "
                        "claim the sled is shipping."
                    ),
                    novice=(
                        "Dell's press release of May 19, 2026 describes "
                        "the M9825 as very dense computing, built from "
                        "modules, delivered in IR7000 racks assembled at "
                        "the factory, and able to go beyond what a rack "
                        "cooled only by air can handle. The release does "
                        "not say how the enclosures are laid out, how many "
                        "servers fit in a rack or how many cores that "
                        "makes. So this twin borrows the layout Dell "
                        "published for the earlier model, the M7725. An "
                        "enclosure is a slim shelf, one Open Rack unit or "
                        "48 mm tall, holding two sleds with two processors "
                        "each. The twin draws four enclosures out of an "
                        "assumed 36. With 256 cores in each processor that "
                        "comes to 36,864 cores. That number is this twin's "
                        "own sum, not a figure from Dell. Dell said the "
                        "product would be available in the second half of "
                        "2026. No specification sheet had been found when "
                        "this twin was written in November 2026, so the "
                        "twin does not claim the sled is shipping."
                    ),
                    expert=(
                        "Dell's May 19, 2026 release: modular, ultra-dense "
                        "compute in factory-integrated IR7000 racks, "
                        "beyond air-cooled limits. No enclosure layout, "
                        "nodes or cores per rack published. The twin "
                        "assumes the M7725 layout: 36 1OU enclosures of "
                        "two two-socket sleds, four drawn; 36,864 cores at "
                        "256 per socket is the twin's arithmetic. "
                        "Availability stated as 2H 2026; no specification "
                        "sheet found as of November 2026."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "The earlier model, and the one whose published "
                        "details this twin borrows. Dell announced the "
                        "M7725 in October 2024 for the wide IR7000 rack, "
                        "not for the standard 19-inch IR5000. Both its "
                        "press release and its specification sheet say so. "
                        "An enclosure called the M7701, one Open Rack unit "
                        "tall, holds two M7725 sleds. Each sled has two "
                        "AMD EPYC 9005 processors of the fifth generation "
                        "with up to 192 cores each, 24 slots for DDR5 "
                        "memory and an iDRAC 10 management chip. A rack "
                        "holds 72 of these servers. That is 72 times 2 "
                        "times 192, or 27,648 cores, which Dell rounds "
                        "down to 27,000. Its processors are cooled by "
                        "liquid and everything else on the sled by air."
                    ),
                    expert=(
                        "Announced October 2024 for the IR7000, not the "
                        "19-inch IR5000. A 1OU M7701 enclosure holds two "
                        "M7725 sleds, each two 5th Gen EPYC 9005 of up to "
                        "192 cores, 24 DDR5 slots, iDRAC 10. 72 nodes are "
                        "27,648 cores (Dell: 27,000). Liquid on CPUs, air "
                        "on the rest. Listed because the twin borrows its "
                        "geometry."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processors",
        name="Processors",
        blurb=L(
            standard=(
                "The whole payload. With no GPU on the sled, the processors "
                "are both the product and most of the heat."
            ),
            novice=(
                "The processors are the reason this rack exists. A sled "
                "has no graphics chip, so the processors are the thing "
                "being bought and also the source of most of the heat."
            ),
            expert=(
                "The payload. No GPU, so the CPUs are the product and most "
                "of the heat."
            ),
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
                details=L(
                    standard=(
                        "AMD's 6th generation EPYC, code name Venice, is "
                        "built on a 2 nm process and tops out at 256 cores "
                        "per processor in its dense-core form, "
                        + term(
                            "dense-core",
                            "a core design shrunk to fit more of them on a "
                            "chip at some cost in peak clock speed",
                        )
                        + ". A two-socket sled is therefore up to 512 cores. "
                        "This is the model the twin's hero counter "
                        "assumes. Coverage of AMD's launch reports the top "
                        "model at a 600 W default power rating; the twin "
                        "uses an illustrative 550 W per processor at full "
                        "load. Which models Dell offers in the M9825 is "
                        "not published."
                    ),
                    novice=(
                        "The sixth generation of AMD's EPYC server "
                        "processor has the code name Venice. It is made "
                        "with a 2-nanometre manufacturing process. In its "
                        "dense-core version it has up to 256 cores in one "
                        "chip. Dense-core means each core has been made "
                        "smaller so that more fit on the chip, and the "
                        "price is a somewhat lower top speed for each one. "
                        "A sled with two of these has up to 512 cores. "
                        "This is the version the twin's headline count "
                        "assumes. Reports on AMD's launch say the top "
                        "model is rated at 600 watts by default. This twin "
                        "uses 550 watts for each processor at full load, "
                        "as an illustration. Dell has not published which "
                        "models it offers in the M9825."
                    ),
                    expert=(
                        "EPYC Venice, 2 nm, up to 256 dense cores per "
                        "socket, 512 per sled: the hero counter's "
                        "assumption. Launch coverage reports a 600 W "
                        "default TDP on the top model; the twin uses an "
                        "illustrative 550 W. Dell's M9825 SKU list is "
                        "unpublished."
                    ),
                ),
            ),
            CatalogOption(
                id="epyc-6th-gen-frequency",
                name="6th Gen AMD EPYC, high-frequency models",
                summary=(
                    "Fewer, faster cores for software licensed per core "
                    "or limited by single-thread speed."
                ),
                details=L(
                    standard=(
                        "The same generation also comes with fewer cores that "
                        "each run faster. Software that is licensed per core, "
                        "or that cannot spread across many threads, is better "
                        "served this way. A rack of these has fewer cores "
                        "online for much the same watts and coolant, which is "
                        "a reminder that cores per rack is the right measure "
                        "only when the work scales with cores. Dell has not "
                        "published which models the M9825 supports."
                    ),
                    novice=(
                        "The same generation of processor is also sold in "
                        "versions with fewer cores, where each core runs "
                        "faster. Some software is paid for by the core, so "
                        "fewer, faster cores cost less in licences. Other "
                        "software cannot split its work across many cores "
                        "at once and gains nothing from having more. Both "
                        "are better served by this version. A rack of "
                        "these has fewer cores running for about the same "
                        "electricity and cooling. So counting cores per "
                        "rack is the right way to judge a rack only when "
                        "the work really does go faster with more cores. "
                        "Dell has not published which models the M9825 "
                        "supports."
                    ),
                    expert=(
                        "The high-frequency parts: fewer, faster cores for "
                        "per-core-licensed or poorly threaded software. "
                        "Fewer cores online for similar watts and coolant, "
                        "so cores per rack is the right metric only when "
                        "work scales with cores. M9825 support is "
                        "unpublished."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb=L(
            standard=(
                "DDR5 memory, sized to the core count. Training it is the "
                "longest stage of bring-up."
            ),
            novice=(
                "The working memory, of a type called DDR5. The more cores "
                "a server has, the more memory it needs. Each time a "
                "server starts, it has to test and tune its memory before "
                "using it, and that is the longest part of starting up."
            ),
            expert=(
                "DDR5, scaled to cores. Memory training dominates "
                "bring-up."
            ),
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
                details=L(
                    standard=(
                        "A core without enough memory behind it does "
                        "little, so memory grows with the core count, and "
                        "with it the time each node spends on memory "
                        "training: "
                        + term(
                            "memory training",
                            "the processor tunes the timing of every "
                            "memory signal before it trusts the result",
                        )
                        + ". That is the stage this twin's trace dwells on. "
                        "Dell has not published the M9825's memory slot "
                        "count or maximum; one third-party report gives up "
                        "to 8 TB per socket. In this twin the memory sits "
                        "in the air lane, as it did on the M7725. Whether "
                        "Dell has moved it under liquid on the M9825 is "
                        "not published."
                    ),
                    novice=(
                        "A core with too little memory to work in gets "
                        "little done, so the amount of memory grows along "
                        "with the number of cores. More memory means a "
                        "longer wait at start-up for a step called memory "
                        "training. In it the processor adjusts the timing "
                        "of every signal going to and from the memory, and "
                        "checks the result, before it will trust the "
                        "memory with real work. This is the step this "
                        "twin's story spends the most time on. Dell has "
                        "not published how many memory slots the M9825 has "
                        "or the most memory it can hold. One outside "
                        "report says up to 8 TB for each processor. In "
                        "this twin the memory is cooled by air, as it was "
                        "on the M7725. Dell has not said whether the M9825 "
                        "cools it with liquid."
                    ),
                    expert=(
                        "Memory scales with cores, and so does memory "
                        "training, the stage the trace dwells on. Slot "
                        "count and maximum are unpublished; one "
                        "third-party report gives up to 8 TB per socket. "
                        "Modelled in the air lane as on the M7725; "
                        "liquid-cooled memory on the M9825 is unconfirmed."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="liquid-cooling",
        name="Liquid cooling",
        blurb=L(
            standard=(
                "Direct liquid cooling (DLC): cold plates on the processors, "
                "fed from the rack's manifolds. One of the two budgets that "
                "bound cores per rack."
            ),
            novice=(
                "Direct liquid cooling, often shortened to DLC, means "
                "cooling a chip by pressing a metal block filled with "
                "flowing liquid, a cold plate, right against it. The cold "
                "plates on the processors are fed from pipes that run up "
                "the sides of the rack. How much heat the liquid can carry "
                "away is one of the two things that limit how many cores a "
                "rack can run."
            ),
            expert=(
                "DLC: CPU cold plates on the rack manifolds. One of the "
                "two budgets bounding cores per rack."
            ),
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
                details=L(
                    standard=(
                        "A cold plate is a metal block with channels for "
                        "coolant, clamped onto the processor. Coolant "
                        "comes from the supply manifold through a quick "
                        "disconnect, "
                        + "a coupling that seals both sides when a sled "
                            "is pulled"
                        + ", and leaves to the return manifold. In this twin "
                        "the plates carry about 79 kW of a 108 kW rack "
                        "(illustrative), and the flow needed to do it "
                        "inside an allowed temperature rise is a hard "
                        "limit on how many processors can run at full "
                        "load. Dell states the M9825 is liquid-cooled and "
                        "scales beyond the limits of air-cooled racks."
                    ),
                    novice=(
                        "A cold plate is a block of metal with small "
                        "channels inside for liquid, clamped on top of the "
                        "processor. Cool liquid arrives from the rack's "
                        "supply pipe through a quick disconnect, a "
                        "coupling that seals itself on both sides when a "
                        "sled is pulled out. It picks up the chip's heat "
                        "and leaves through the return pipe. In this twin "
                        "the cold plates carry away about 79 kW out of the "
                        "rack's 108 kW, both illustrative figures. The "
                        "liquid is only allowed to warm up by a set amount "
                        "on its way through. The flow needed to stay "
                        "inside that amount is a hard limit on how many "
                        "processors can run at full power. Dell says the "
                        "M9825 is liquid-cooled and goes beyond what racks "
                        "cooled by air can do."
                    ),
                    expert=(
                        "Cold plates fed through quick disconnects from "
                        "the supply manifold, returning to the return "
                        "manifold. Here they carry about 79 kW of a 108 kW "
                        "rack (illustrative); the flow needed within the "
                        "allowed delta-T caps processors at full load. "
                        "Dell states the M9825 is liquid-cooled and scales "
                        "beyond air-cooled limits."
                    ),
                ),
            ),
            CatalogOption(
                id="cdu",
                name="Coolant distribution unit (CDU)",
                summary=(
                    "Pumps and a heat exchanger between the rack's loop "
                    "and the building's water."
                ),
                details=L(
                    standard=(
                        "The CDU circulates the rack's own coolant and hands "
                        "its heat to facility water through a heat exchanger, "
                        "so building water never enters a sled. It can sit in "
                        "the rack or serve a row; that is a site decision. Its "
                        "pump flow sets the coolant budget: this twin runs "
                        "120 L/min and a 12 °C maximum rise, both "
                        "illustrative. The PhysicsCDU app in this repo "
                        "simulates the unit itself."
                    ),
                    novice=(
                        "The coolant distribution unit, or CDU, pumps the "
                        "rack's own cooling liquid around a closed loop. "
                        "It passes the heat to the building's water "
                        "through a heat exchanger, where the two liquids "
                        "run past each other without mixing. That way the "
                        "building's water never goes inside a server. The "
                        "unit can sit inside the rack or stand in the row "
                        "and serve several racks, and each site decides "
                        "which. How much liquid its pumps move sets the "
                        "cooling limit. This twin uses 120 litres a minute "
                        "and lets the liquid warm by at most 12 °C. Both "
                        "numbers are illustrative. The PhysicsCDU app in "
                        "this repo simulates the unit on its own."
                    ),
                    expert=(
                        "The CDU circulates rack coolant and rejects to "
                        "facility water through a heat exchanger; in-rack "
                        "or in-row is a site decision. Pump flow sets the "
                        "coolant budget: 120 L/min and a 12 °C maximum "
                        "rise here, both illustrative. See the PhysicsCDU "
                        "app."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="air-side",
        name="Air-side heat",
        blurb=L(
            standard=(
                "Whatever is not under a cold plate still makes heat, and it "
                "has to leave the room somehow."
            ),
            novice=(
                "Not every part of a sled has a cold plate on it. The "
                "parts without one still get warm. Fans blow that heat "
                "into the air, and the warm air has to be dealt with "
                "before it reaches the room."
            ),
            expert=(
                "Everything off the cold plates rejects to air, and that "
                "heat still needs an exit."
            ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "The earlier M7725 cooled its processors with "
                        "liquid and the rest of the sled with air. For the "
                        "warm air, the IR7000 rack offers a rear-door heat "
                        "exchanger, a coil of water pipes across the back "
                        "door, so that this heat ends up in water too. "
                        "Dell describes the rack as able to capture nearly "
                        "100% of the heat it creates. This twin treats the "
                        "M9825 the same way. It counts the heat from the "
                        "memory, the network and storage parts and the "
                        "always-on standby electronics as going into air. "
                        "If Dell has in fact put more of the M9825 under "
                        "liquid, less heat goes to air and more to liquid. "
                        "The two amounts still add up to the power the "
                        "rack takes in, whatever the split."
                    ),
                    expert=(
                        "The M7725 split liquid on CPUs and air on the "
                        "rest, and the IR7000 offers a rear-door heat "
                        "exchanger so air-side heat also lands in water; "
                        "Dell says the rack can capture nearly 100% of its "
                        "heat. The twin books memory, I/O and standby heat "
                        "to air. More liquid coverage on the M9825 would "
                        "shift the columns; the identity with the load "
                        "holds."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Rack power",
        blurb=L(
            standard=(
                "Power shelves and a busbar. The other budget that bounds "
                "cores per rack."
            ),
            novice=(
                "The rack's electricity supply: shelves of power supplies "
                "and the metal bar that carries their output to every "
                "sled. How much power the shelves can deliver is the "
                "second of the two things that limit how many cores a rack "
                "can run."
            ),
            expert=(
                "Shelves and busbar: the other budget bounding cores per "
                "rack."
            ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "In an Open Rack the sleds do not have their own "
                        "power supplies. Shelves in the rack turn the "
                        "building's alternating current into direct "
                        "current once, for everyone, and feed it into a "
                        "busbar, a thick metal bar down the back of the "
                        "rack. Dell's specification for the M7725 lists an "
                        "IR7000 shelf as six supplies of 5,500 watts, 33 "
                        "kW in total. This twin fits five shelves and "
                        "keeps one as a spare, so four shelves, 132 kW, "
                        "can be counted on. The rack needs about 108 kW "
                        "when everything works flat out. Now try it with "
                        "only four shelves, one of them the spare. That "
                        "leaves 99 kW, enough for 66 servers at 1,500 "
                        "watts each. The other six servers, 3,072 of the "
                        "rack's 36,864 cores, could not run at full power. "
                        "The watts for each server are illustrative. What "
                        "matters is the sum."
                    ),
                    expert=(
                        "ORv3 sleds carry no PSUs; shelves rectify once "
                        "onto the busbar. IR7000 shelf: six 5,500 W "
                        "supplies, 33 kW (Dell's M7725 specification). "
                        "Five shelves at N+1 give 132 kW usable against "
                        "about 108 kW. Four give 99 kW, 66 nodes at 1,500 "
                        "W, leaving 3,072 of 36,864 cores unpowered at "
                        "full load. Per-node wattage is illustrative."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="network",
        name="Networking",
        blurb=L(
            standard=(
                "The only thing that joins 72 separate servers into one "
                "machine. There is no in-rack scale-up fabric, because there "
                "are no GPUs to fuse."
            ),
            novice=(
                "The network is the only thing that turns 72 separate "
                "servers into one machine that can work on a single job. "
                "Racks full of graphics chips have a second, special set "
                "of connections inside the rack that joins those chips "
                "together. This rack has no graphics chips, so it has no "
                "such connections."
            ),
            expert=(
                "The sole link joining 72 servers. No in-rack scale-up "
                "fabric: there are no GPUs to fuse."
            ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "A group of servers like this grows by adding more "
                        "servers, which is called scaling out. A big job "
                        "is cut into pieces, one for each server, and the "
                        "pieces send each other data over the network as "
                        "they run. The usual way they do this is a "
                        "standard called MPI, the Message Passing "
                        "Interface. The earlier M7725 gave each server one "
                        "slot for a network card of a standard type, OCP "
                        "3.0, and two general-purpose expansion slots "
                        "called PCIe. What the M9825 offers has not been "
                        "published. Three twins in this repo show the "
                        "network switches these cards plug into: "
                        "DellPowerSwitchSN6000, DellQuantumX800 and "
                        "DellPowerSwitchZ9964F."
                    ),
                    expert=(
                        "Scale-out: jobs are partitioned across nodes and "
                        "exchange data over the network, usually via MPI. "
                        "The M7725 had one OCP 3.0 NIC slot and two PCIe "
                        "slots per node; the M9825's options are "
                        "unpublished. See the fabric twins: "
                        "DellPowerSwitchSN6000, DellQuantumX800, "
                        "DellPowerSwitchZ9964F."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management",
        blurb=L(
            standard=(
                "An iDRAC on every sled and a rack controller above them, "
                "which decides when a sled may draw power."
            ),
            novice=(
                "Every sled has an iDRAC, a small computer that is always "
                "on and looks after that one server. Above them all sits a "
                "controller for the whole rack. It decides the moment each "
                "sled is allowed to start drawing power."
            ),
            expert=(
                "Per-sled iDRAC under a rack controller that gates sled "
                "power."
            ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "The iDRAC, short for integrated Dell Remote "
                        "Access Controller, is a small computer built into "
                        "every PowerEdge server. It runs on a trickle of "
                        "standby power even when the server is off, "
                        "reports what the server's sensors read, and "
                        "switches the server on and off. The M7725 had the "
                        "version called iDRAC 10. In a rack packed this "
                        "tightly, something also has to decide the order "
                        "in which the sleds switch on, and has to refuse "
                        "to switch on a sled whose cooling pipe has no "
                        "liquid flowing. This twin gives that job to the "
                        "rack's controller and has it release the sleds in "
                        "two groups. Dell has not published how the M9825 "
                        "really does it."
                    ),
                    expert=(
                        "iDRAC on every sled (iDRAC 10 on the M7725): "
                        "standby-powered, sensor reporting, power control. "
                        "A rack this dense also needs power-on ordering "
                        "and a refusal to release a sled without branch "
                        "flow; the twin assigns that to rack management as "
                        "a two-wave release. The M9825's sequencing is "
                        "unpublished."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="air-cooled-alternative",
        name="The air-cooled alternative",
        blurb=L(
            standard=(
                "Dell announced air-cooled servers on the same processors at "
                "the same event. They are the other answer to the same "
                "question."
            ),
            novice=(
                "At the same event Dell also announced servers that use "
                "the same processors and are cooled only by air. They "
                "solve the same problem a different way, for sites that "
                "have no liquid cooling."
            ),
            expert=(
                "Air-cooled servers on the same processors, announced "
                "alongside: the other answer."
            ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "Dell's release presents two servers, the R9825 "
                        "with two processors and the R9815 with one, as "
                        "the way to run these processors without liquid "
                        "cooling and without rebuilding the data centre. "
                        "Server height is measured in rack units, written "
                        "U. The R9825 is 3U tall and the R9815 is 2U. "
                        "Cooling by air costs space. A processor this "
                        "powerful needs a tall block of metal fins, a "
                        "heatsink, and a great deal of moving air, so the "
                        "server has to be three units tall. The "
                        "liquid-cooled M7725 enclosure fitted two servers "
                        "into one unit. A site that already has cooling "
                        "liquid piped to its racks can pack more in with "
                        "the M9825. A site that does not can buy the R9825 "
                        "and use more floor."
                    ),
                    expert=(
                        "Dell positions the R9825 (2S, 3U) and R9815 (1S, "
                        "2U) as the path to these processors without "
                        "liquid or retrofits. Air costs space: tall "
                        "heatsinks and high airflow make it 3U where the "
                        "M7725's enclosure fitted two nodes in 1OU. Liquid "
                        "to the rack buys density; without it, the R9825 "
                        "and more floor."
                    ),
                ),
            ),
        ],
    ),
]
