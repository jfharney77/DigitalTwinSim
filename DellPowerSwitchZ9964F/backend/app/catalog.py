"""Component catalog for the PowerSwitch Z9964F-ON twin — backend data, not
frontend code, exactly like the other twins. Categories map onto the fabric
map's regions via ``region_ids`` so the UI can light up where an option lives.
Copy is written for a technically skilled reader new to AI fabrics: radix,
Clos, SerDes, breakout, SONiC and RoCE are spelled out on first use. Figures
come from Dell's quick reference guide and SC25 announcement, Broadcom's
Tomahawk 6 materials, or the twin's own arithmetic (engine.py); claims are
labeled as whose they are."""

from __future__ import annotations

from twinkit.glossary import term
from .models import CatalogCategory, CatalogOption
from .leveling import L

_SPINES = [f"spine-s{i}" for i in range(1, 5)]
_LEAVES = [f"leaf-l{i}" for i in range(1, 9)]
_PODS = [f"pod-p{i}" for i in range(1, 9)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Switch platform",
        blurb=(
            "One Tomahawk 6 switch in two bodies: air-cooled for ordinary "
            "racks, or direct liquid cooled for ORv3 racks beside liquid-cooled "
            "GPUs."
        ),
        limits="Both carry the same 102.4 Tb/s ASIC and the same port modes; they differ in cooling, height and power feed",
        region_ids=["chassis", "asic"],
        options=[
            CatalogOption(
                id="z9964f-air",
                name="Z9964F-ON — 3U air-cooled",
                summary=(
                    "The air-cooled model for standard EIA racks, 1+1 "
                    "redundant AC or DC supplies, 4,987 W maximum (Dell)."
                ),
                details=(
                    L(
                        standard=(
                            "A 3U switch that fits any rack with front-to-back or "
                            "back-to-front airflow. Dell's quick reference guide lists "
                            "a 4,987 W maximum, which is a lot of heat for one network "
                            "box and the reason the chassis is taller than earlier "
                            "2U Z-series switches. Choose it where the network rows "
                            "are still air-cooled even if the GPU racks are not."
                        ),
                        novice=(
                            "This version of the switch is cooled by air. It is 3U tall, "
                            "meaning it takes three of the standard slots in an equipment "
                            "rack, and it fits any rack, with air flowing through it either "
                            "from front to back or from back to front. Dell's quick "
                            "reference guide lists a maximum power draw of 4,987 watts. "
                            "That is a lot of heat for one piece of network equipment, and "
                            "it is why this chassis is taller than the earlier 2U switches "
                            "in Dell's Z series. Choose it where the rows of network "
                            "equipment are still cooled by air, even if the racks of GPUs "
                            "are not."
                        ),
                        expert=(
                            "3U, air-cooled, either airflow direction, any rack. 4,987 W "
                            "maximum per Dell's quick reference guide, hence taller than "
                            "earlier 2U Z-series. For air-cooled network rows beside "
                            "liquid-cooled GPU racks."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="z9964fl-dlc",
                name="Z9964FL-ON — 2U ORv3, direct liquid cooled",
                summary=(
                    "The liquid-cooled model: 2U in an OCP ORv3 rack, fed "
                    "from the DC busbar, 100% DLC, 4,207 W maximum (Dell)."
                ),
                details=(
                    L(
                        standard=(
                            "DLC (direct liquid cooling) puts a cold plate on the "
                            "ASIC and carries its heat into the rack's coolant loop "
                            "through quick disconnects, so no fan wall is needed. "
                            "ORv3 (Open Rack version 3) is the Open Compute Project "
                            "rack with a shared DC busbar in place of per-device AC "
                            "supplies. This is the body for switches that sit in the "
                            "same liquid-cooled rows as the GPU racks they serve; the "
                            "IR7000 and PhysicsCDU twins cover that loop."
                        ),
                        novice=(
                            "DLC stands for direct liquid cooling. A cold plate, a metal "
                            "block with liquid running through it, sits on the main "
                            "switching chip (the ASIC) and carries its heat into the rack's "
                            "coolant pipes. The connections are quick disconnects, "
                            "fittings that can be unplugged without spilling. With the heat "
                            "leaving in liquid, the switch needs no wall of fans. ORv3, or "
                            "Open Rack version 3, is a rack design from the Open Compute "
                            "Project. In it, one shared bar carrying DC power, called a "
                            "busbar, feeds every device, so the devices do not each need "
                            "their own AC power supplies. This is the version of the switch "
                            "for rows where the GPU racks are cooled by liquid and the "
                            "switches serving them sit alongside. The IR7000 and PhysicsCDU "
                            "twins explain that coolant system."
                        ),
                        expert=(
                            "A cold plate on the ASIC rejects into the rack loop through "
                            "quick disconnects, with no fan wall. ORv3 supplies a shared DC "
                            "busbar. The body for switches in liquid-cooled GPU rows; see "
                            "the IR7000 and PhysicsCDU twins for the loop."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="asic",
        name="Switching ASIC",
        blurb=(
            "Broadcom Tomahawk 6, 102.4 Tb/s: the chip whose port count sets "
            "how many tiers a fabric needs."
        ),
        limits="One ASIC per switch; 512 SerDes at 200G-class (Broadcom also offers a 1,024 x 100G version)",
        region_ids=["asic"],
        options=[
            CatalogOption(
                id="tomahawk6",
                name="Broadcom Tomahawk 6 (BCM78910 series)",
                summary=(
                    "102.4 Tb/s on one die: double the Tomahawk 5, shipping "
                    "from Broadcom since June 2025."
                ),
                details=(
                    L(
                        standard=(
                            (
                                "A SerDes (serializer/deserializer) is "
                                + "the circuit that turns parallel data into one fast serial lane"
                                + ". Tomahawk 6 has 512 of them at 212.5 Gb/s PAM4 (about 200 "
                                "Gb/s of Ethernet each), which is what makes 512 x 200 Gb/s "
                                "ports possible. Dell lists 267 MB of on-chip packet buffer "
                                "and 850 ns latency for the switch. Broadcom's own "
                                "positioning is 100,000+ XPUs (accelerators) in a two-tier "
                                "network at 200 Gb/s per link, which is the arithmetic this "
                                "twin shows: 512 x 512 / 2 = 131,072."
                            )
                        ),
                        novice=(
                            "Tomahawk 6 is the chip that does the switching. To understand "
                            "it, start with a SerDes, short for serializer/deserializer. "
                            "That is the circuit that takes data arriving side by side and "
                            "sends it out as one very fast stream, called a lane. Tomahawk "
                            "6 has 512 of them. Each runs at 212.5 gigabits per second "
                            "using a signalling method called PAM4, which works out to "
                            "about 200 gigabits per second of usable Ethernet. That is what "
                            "makes 512 ports of 200 gigabits per second possible. Dell "
                            "lists 267 megabytes of memory on the chip for holding packets "
                            "that are waiting (the packet buffer), and a delay through the "
                            "switch of 850 nanoseconds. Broadcom, which makes the chip, "
                            "says it is meant for networks of more than 100,000 XPUs, its "
                            "word for AI accelerators, built in two layers of switches with "
                            "200 gigabits per second on each link. That is the sum this "
                            "twin shows: 512 times 512, divided by 2, is 131,072."
                        ),
                        expert=(
                            "512 SerDes at 212.5 Gb/s PAM4 (about 200 Gb/s Ethernet each) "
                            "give 512 x 200 Gb/s ports. Dell lists 267 MB of packet buffer "
                            "and 850 ns latency. Broadcom positions it for 100,000+ XPUs in "
                            "two tiers at 200 Gb/s per link: 512 x 512 / 2 = 131,072."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="port-modes",
        name="Port modes and breakout",
        blurb=(
            "The same 102.4 Tb/s, cut four ways. Breakout is where the radix "
            "is chosen."
        ),
        limits="64 OSFP224 cages; up to 64 x 1.6TbE, 128 x 800GbE, 256 x 400GbE, 512 x 200GbE or 512 x 100GbE (Dell)",
        region_ids=["ports"],
        options=[
            CatalogOption(
                id="ports-1600",
                name="64 × 1.6TbE",
                summary="Fewest, fastest ports: radix 64.",
                details=(
                    L(
                        standard=(
                            "Each OSFP224 cage runs as one 1.6 Tb/s port. Right for "
                            "spine-to-spine or data-center interconnect where a few "
                            "very fat pipes are wanted. Radix 64 makes a poor "
                            "building block for a big two-tier fabric: 64 x 64 / 2 "
                            "is 2,048 endpoints."
                        ),
                        novice=(
                            "A cage is one of the sockets on the front of the switch, of a "
                            "type called OSFP224. In this setting each cage works as a "
                            "single port carrying 1.6 terabits per second. That suits links "
                            "between the top-level switches, or between data centers, "
                            "where a few very large connections are wanted. The number of "
                            "ports a switch has is called its radix, and here it is only "
                            "64. That makes a poor building block for a large network of "
                            "two layers. 64 times 64, divided by 2, is 2,048 devices."
                        ),
                        expert=(
                            "One 1.6 Tb/s port per OSFP224 cage. For spine-to-spine or "
                            "data-center interconnect. Radix 64 gives only 64 x 64 / 2 = "
                            "2,048 endpoints in two tiers."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="ports-800",
                name="128 × 800GbE",
                summary="Matches an 800 Gb/s GPU NIC one to one: radix 128.",
                details=(
                    L(
                        standard=(
                            "Each cage splits into two 800 Gb/s ports. Plug an "
                            "800 Gb/s NIC straight in and the fabric is simple, but "
                            "radix 128 reaches only 8,192 endpoints in two tiers. "
                            "Faster ports, smaller fabric: the trade this twin is "
                            "about."
                        ),
                        novice=(
                            "In this setting each socket (cage) on the front of the switch "
                            "is divided into two ports of 800 gigabits per second. A "
                            "network card of that speed can be plugged straight in, and the "
                            "network is simple. But the switch then has only 128 ports, "
                            "which engineers call a radix of 128, and a network built in "
                            "two layers of such switches reaches only 8,192 devices. Faster "
                            "ports give a smaller network. That trade is what this twin is "
                            "about."
                        ),
                        expert=(
                            "Two 800 Gb/s ports per cage. An 800 Gb/s NIC plugs straight "
                            "in, but radix 128 reaches only 8,192 endpoints in two tiers. "
                            "Faster ports, smaller fabric."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="ports-200",
                name="512 × 200GbE",
                summary="Most ports: radix 512, a two-tier ceiling of 131,072.",
                details=(
                    L(
                        standard=(
                            (
                                "Each cage splits eight ways. Breakout means "
                                + term("breakout", "one physical cage feeding several logical ports")
                                + ", usually over a splitter cable or a module with several "
                                "fibre pairs. At radix 512 a non-blocking two-tier fabric "
                                "reaches 131,072 endpoints. GPUs with 800 Gb/s NICs join as "
                                "four 200 Gb/s ports, one in each of four fabric planes, "
                                "keeping full bandwidth per GPU and the high radix per "
                                "switch."
                            )
                        ),
                        novice=(
                            "In this setting each socket (cage) on the front of the switch "
                            "is divided eight ways. This is called breakout. One physical "
                            "socket feeds several separate ports, usually through a cable "
                            "that splits or a module that holds several pairs of optical "
                            "fibres. The switch then has 512 ports, a radix of 512. A "
                            "network built in two layers of such switches, with enough "
                            "paths that no traffic ever has to wait for a free one "
                            "(non-blocking), reaches 131,072 devices. A GPU whose network "
                            "card runs at 800 gigabits per second joins as four ports of "
                            "200 gigabits per second, one in each of four separate copies "
                            "of the network, called planes. The GPU keeps its full speed, "
                            "and every switch keeps its large number of ports."
                        ),
                        expert=(
                            "Eight-way breakout per cage. At radix 512 a non-blocking "
                            "two-tier fabric reaches 131,072 endpoints. An 800 Gb/s NIC "
                            "joins as four 200 Gb/s ports, one per plane, keeping full "
                            "bandwidth per GPU and high radix per switch."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="topology",
        name="Fabric topology",
        blurb=(
            "How many tiers, and how many planes. The radix decides the "
            "first; the NIC decides the second."
        ),
        limits="Non-blocking two tiers up to 131,072 endpoints per plane at 200 Gb/s; beyond that, add planes or a third tier",
        region_ids=[*_SPINES, *_LEAVES, "ghost-tier"],
        options=[
            CatalogOption(
                id="two-tier",
                name="Two-tier leaf/spine (Clos)",
                summary=(
                    "Every leaf to every spine; any endpoint to any other in "
                    "three switch hops."
                ),
                details=(
                    L(
                        standard=(
                            "A Clos network, after Charles Clos's 1953 telephone "
                            "switching design, builds a large non-blocking switch out "
                            "of small ones. Two tiers need (3N / radix) switches for N "
                            "endpoints and two links per endpoint. At radix 512 that "
                            "holds up to 131,072 endpoints; the twin's trace builds "
                            "exactly that with 768 switches."
                        ),
                        novice=(
                            (
                                "A Clos network is "
                                + term("Clos network", "a way of building one large switch out of many small ones")
                                + ". It is named after Charles Clos, who designed it for "
                                "telephone exchanges in 1953. Built correctly, it never makes "
                                "one conversation wait for another to finish, which is what "
                                "non-blocking means. With two layers of switches, called "
                                "tiers, connecting N devices takes 3N divided by the radix "
                                "switches, where the radix is the number of ports on each "
                                "switch, and it takes two links for each device. With "
                                "512-port switches, two tiers can hold up to 131,072 devices. "
                                "The trace in this twin builds exactly that network, using "
                                "768 switches."
                            )
                        ),
                        expert=(
                            "A Clos network (Charles Clos, 1953) builds a large "
                            "non-blocking switch from small ones. Two tiers need 3N / radix "
                            "switches and two links per endpoint: at radix 512, up to "
                            "131,072 endpoints. The trace builds that with 768 switches."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="multi-plane",
                name="Multi-plane two-tier",
                summary=(
                    "Several identical two-tier fabrics side by side, one NIC "
                    "port per GPU in each."
                ),
                details=(
                    L(
                        standard=(
                            "An 800 Gb/s NIC split into four 200 Gb/s ports can join "
                            "four separate planes. Each plane is a full two-tier "
                            "fabric of up to 131,072 endpoints, so the GPU count per "
                            "plane, not per port, is what the ceiling limits. Dell "
                            "describes multi-plane two-tier designs scaling to over "
                            "100,000 GPUs; the cost is more switches in total, and "
                            "the benefit is that no packet crosses more than three."
                        ),
                        novice=(
                            "A network card (NIC) of 800 gigabits per second can be divided "
                            "into four ports of 200 gigabits per second, and each port can "
                            "join a different network. Each of those networks is called a "
                            "plane. Each plane is a complete two-layer network of up to "
                            "131,072 device ports. So the limit applies to the number of "
                            "GPUs in each plane. It is not divided among a GPU's ports. "
                            "Dell describes two-layer designs with several planes that grow "
                            "to more than 100,000 GPUs. The cost is more switches in "
                            "total. The benefit is that no packet of data ever passes "
                            "through more than three switches."
                        ),
                        expert=(
                            "Four 200 Gb/s ports from one 800 Gb/s NIC join four planes, "
                            "each a full two-tier fabric of up to 131,072 endpoints, so the "
                            "ceiling limits GPUs per plane. Dell describes multi-plane "
                            "two-tier designs past 100,000 GPUs. More switches in total; no "
                            "packet crosses more than three."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="three-tier",
                name="Three-tier (the counterfactual)",
                summary=(
                    "What a radix-256 switch needs past 32,768 endpoints: a "
                    "super-spine tier and five-hop worst-case paths."
                ),
                details=(
                    L(
                        standard=(
                            "Listed for comparison, not recommended with this switch "
                            "below its ceiling. A third tier multiplies reach by "
                            "radix / 2, at the price of another full set of links and "
                            "(2t - 1) N / radix switches in total. At 131,072 "
                            "endpoints a radix-256 design needs 2,560 switches "
                            "against this switch's 768 in two tiers. Dell's own "
                            "comparison claims 66.7% fewer switches and 40% fewer "
                            "optics; the twin's per-link arithmetic gives 70% and a "
                            "third."
                        ),
                        novice=(
                            "This option is listed so that it can be compared. It is not "
                            "recommended with this switch for any network below the "
                            "two-layer limit. Adding a third layer of switches multiplies "
                            "the number of devices the network can reach by half the radix, "
                            "the number of ports on each switch. The price is another "
                            "complete set of links, and the total number of switches "
                            "becomes (2t - 1) times N divided by the radix, where t is the "
                            "number of layers and N the number of devices. For 131,072 "
                            "devices, a design using 256-port switches needs 2,560 of them. "
                            "This switch needs 768, in two layers. Dell's own comparison "
                            "claims 66.7% fewer switches and 40% fewer optical modules. The "
                            "arithmetic in this twin, which counts every link, gives 70% "
                            "and a third."
                        ),
                        expert=(
                            "For comparison only. A third tier multiplies reach by radix / "
                            "2 at the cost of another full link set and (2t - 1) N / radix "
                            "switches. At 131,072 endpoints: 2,560 radix-256 switches "
                            "against 768 here in two tiers. Dell claims 66.7% fewer "
                            "switches and 40% fewer optics; this twin's per-link arithmetic "
                            "gives 70% and a third."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="optics",
        name="Optics and cabling",
        blurb=(
            "Every tier boundary is a full set of links. Removing a tier "
            "removes a set."
        ),
        limits="OSFP224 cages; 1.6T modules can fan out to eight 200 Gb/s links",
        region_ids=["optics-band", "ports"],
        options=[
            CatalogOption(
                id="osfp-1600-optics",
                name="1.6T OSFP224 optical modules",
                summary="Eight 200 Gb/s lanes per module, for leaf-to-spine runs.",
                details=(
                    L(
                        standard=(
                            "A pluggable transceiver turns the switch's electrical "
                            "lanes into light for runs longer than copper allows. "
                            "One 1.6T module can serve eight 200 Gb/s links through "
                            "a fan-out fibre. In a non-blocking fabric there are as "
                            "many links per tier boundary as endpoints, so the "
                            "optics bill grows with the number of tiers, not just "
                            "the number of GPUs."
                        ),
                        novice=(
                            (
                                "A transceiver is "
                                + term("transceiver", "a module that plugs into a socket on the switch and turns its electrical signals into light")
                                + ". Light travels down glass fibre much farther than an "
                                "electrical signal travels down copper, so transceivers are "
                                "used for the longer connections. One module of 1.6 terabits "
                                "per second can serve eight links of 200 gigabits per second "
                                "through a fibre cable that fans out. In a network where no "
                                "traffic ever has to wait for a free path, there are as many "
                                "links between each layer of switches and the next as there "
                                "are devices attached. So the bill for optical modules grows "
                                "with the number of layers, and not only with the number of "
                                "GPUs."
                            )
                        ),
                        expert=(
                            "Pluggable optics for runs beyond copper reach; one 1.6T module "
                            "serves eight 200 Gb/s links through a fan-out fibre. A "
                            "non-blocking fabric has as many links per tier boundary as "
                            "endpoints, so optics cost scales with tier count."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="copper-dac",
                name="Direct-attach copper",
                summary="Short, passive, cheap links within a rack.",
                details=(
                    "At 200G-class lanes, passive copper reaches only a "
                    "couple of metres, so it suits leaf-to-server runs "
                    "inside a rack. Broadcom's 100G-SerDes version of "
                    "Tomahawk 6 exists partly to extend copper reach; this "
                    "twin's switch uses the 200G lanes."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="nos",
        name="Network operating system",
        blurb="Open-source SONiC, supported and validated by Dell.",
        limits="Dell lists Enterprise SONiC as the operating system for the Z9964 series",
        region_ids=["nos"],
        options=[
            CatalogOption(
                id="enterprise-sonic",
                name="Enterprise SONiC Distribution by Dell Technologies",
                summary=(
                    "Dell's supported build of SONiC, the open NOS from the "
                    "hyperscale clouds."
                ),
                details=(
                    L(
                        standard=(
                            "SONiC (Software for Open Networking in the Cloud) runs "
                            "each network function in its own container and talks to "
                            "the ASIC through SAI, the Switch Abstraction Interface, "
                            "so one NOS spans silicon from several vendors. Dell's "
                            "distribution adds validation, support and lifecycle "
                            "tooling; the SC25 release said Enterprise SONiC support "
                            "for PowerSwitch would be globally available in 1H26."
                        ),
                        novice=(
                            "SONiC stands for Software for Open Networking in the Cloud. It "
                            "is a network operating system, or NOS, the software that runs "
                            "a switch. It runs each of its functions in a separate sealed "
                            "package called a container. It controls the switching chip "
                            "(the ASIC) through SAI, the Switch Abstraction Interface, a "
                            "standard set of commands. Because of that, the same operating "
                            "system works on chips from several manufacturers. Dell's "
                            "version adds testing, support and tools for managing software "
                            "versions over time. Dell's announcement at the SC25 conference "
                            "said that Enterprise SONiC support for PowerSwitch would be "
                            "available worldwide in the first half of 2026."
                        ),
                        expert=(
                            "Containerized network functions driving the ASIC through SAI, "
                            "so one NOS spans multi-vendor silicon. Dell's distribution "
                            "adds validation, support and lifecycle tooling; the SC25 "
                            "release put global availability of Enterprise SONiC support "
                            "for PowerSwitch in 1H26."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="fabric-manager",
        name="Fabric management",
        blurb=(
            "The controller that builds the fabric, then watches it from "
            "outside the data path."
        ),
        limits="Control plane only; carries no data traffic",
        region_ids=["manager"],
        options=[
            CatalogOption(
                id="smartfabric-manager",
                name="SmartFabric Manager for SONiC",
                summary=(
                    "Blueprint-driven build, lifecycle and monitoring, with "
                    "Dell AI factory integration (added at SC25)."
                ),
                details=(
                    L(
                        standard=(
                            "Hundreds of switches with 512 ports each cannot be "
                            "configured by hand. SmartFabric Manager applies a "
                            "blueprint that assigns leaf and spine roles, pushes "
                            "configuration, checks cabling and tracks firmware. "
                            "Dell's SC25 release added AI factory blueprints and "
                            "rack-scale integration with OpenManage Enterprise for "
                            "end-to-end visibility across the GPU infrastructure."
                        ),
                        novice=(
                            "Nobody can set up hundreds of switches with 512 ports each by "
                            "hand. SmartFabric Manager does it from a blueprint, a "
                            "description of the whole network. It decides which switches "
                            "are leaves, the ones that devices plug into, and which are "
                            "spines, the ones that join the leaves together. It sends each "
                            "switch its settings, checks that the cables are plugged into "
                            "the right places, and keeps track of the versions of built-in "
                            "software. Dell's SC25 announcement added blueprints for AI "
                            "factories. It also added a link to OpenManage Enterprise, "
                            "Dell's server management console, so that the whole GPU "
                            "installation can be seen from end to end."
                        ),
                        expert=(
                            "Applies a blueprint: assigns leaf and spine roles, pushes "
                            "configuration, checks cabling, tracks firmware. Dell's SC25 "
                            "release added AI factory blueprints and rack-scale OpenManage "
                            "Enterprise integration for end-to-end visibility."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="transport",
        name="Transport and congestion control",
        blurb=(
            "What runs over the fabric: RDMA over Ethernet, tuned so large "
            "collectives do not stall."
        ),
        limits="Dell lists the switch as optimized for RoCE",
        region_ids=[*_LEAVES, *_SPINES],
        options=[
            CatalogOption(
                id="roce",
                name="RoCE v2 with ECN/PFC",
                summary=(
                    "Remote direct memory access over Ethernet, the transport "
                    "GPU collectives use today."
                ),
                details=(
                    L(
                        standard=(
                            "RoCE (RDMA over Converged Ethernet) lets one GPU server "
                            "write into another's memory without the CPU. It wants a "
                            "fabric that rarely drops packets, so switches mark "
                            "congestion (ECN) and can pause a sender (PFC). The "
                            "SN6000 twin is the lesson on proving that under load; "
                            "this twin's lesson is how few switches the traffic has "
                            "to cross."
                        ),
                        novice=(
                            "RoCE stands for RDMA over Converged Ethernet. It lets one GPU "
                            "server write data directly into the memory of another, across "
                            "the network, without either machine's main processor handling "
                            "it. It needs a network that hardly ever loses a packet of "
                            "data. So the switches do two things. They mark packets when "
                            "traffic is building up, which is called ECN, as a warning to "
                            "the sender. And they can tell a sender to stop for a moment, "
                            "which is called PFC. The SN6000 twin is the lesson on proving "
                            "that this holds under heavy load. The lesson of this twin is "
                            "how few switches the traffic has to pass through."
                        ),
                        expert=(
                            "RDMA over Converged Ethernet: memory-to-memory writes between "
                            "GPU servers, bypassing the CPU. It needs a near-lossless "
                            "fabric, hence ECN marking and PFC pause. The SN6000 twin "
                            "proves that under load; this twin is about hop count."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="ultra-ethernet",
                name="Ultra Ethernet features",
                summary=(
                    "Dell's blog calls the Tomahawk 6 Ultra Ethernet "
                    "compliant."
                ),
                details=(
                    L(
                        standard=(
                            "The Ultra Ethernet Consortium specifies a transport for "
                            "AI and HPC that sprays packets across many paths and "
                            "tolerates reordering. A two-tier fabric with 256 or more "
                            "spines gives it many equal paths to spray across. Which "
                            "features Enterprise SONiC enables on this switch, and "
                            "when, is not stated in the sources this twin uses."
                        ),
                        novice=(
                            "The Ultra Ethernet Consortium is an industry group that has "
                            "defined a new way of carrying data for AI and scientific "
                            "computing. It scatters the packets of one conversation across "
                            "many routes at once, which is called spraying, and it copes "
                            "when they arrive out of order. A two-layer network with 256 or "
                            "more top-level switches (spines) gives it many equally good "
                            "routes to scatter across. Which of these features Dell's "
                            "Enterprise SONiC software switches on for this switch, and "
                            "when, is not stated in the sources this twin uses."
                        ),
                        expert=(
                            "The UEC transport sprays packets across many paths and "
                            "tolerates reordering; 256 or more spines in two tiers give it "
                            "many equal paths. Which features Enterprise SONiC enables on "
                            "this switch, and when, is not in this twin's sources."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="endpoints",
        name="Endpoints and NICs",
        blurb=(
            "An endpoint is a NIC port, not a GPU. How NICs split decides how "
            "many planes the fabric has."
        ),
        limits="Counted at 200 Gb/s per endpoint port in this twin",
        region_ids=_PODS,
        options=[
            CatalogOption(
                id="nic-800-as-4x200",
                name="800 Gb/s NIC as 4 × 200 Gb/s",
                summary="One GPU, four planes, full bandwidth.",
                details=(
                    L(
                        standard=(
                            "An 800 Gb/s NIC (a ConnectX-8-class SuperNIC, for "
                            "example) can present four 200 Gb/s ports. Each joins a "
                            "different plane, so a GPU keeps 800 Gb/s of fabric "
                            "bandwidth while every switch runs at radix 512. This is "
                            "the pairing that turns 131,072 endpoints per plane into "
                            "131,072 GPUs."
                        ),
                        novice=(
                            "A network card (NIC) of 800 gigabits per second, such as one "
                            "of the ConnectX-8 SuperNIC class, can present itself as four "
                            "ports of 200 gigabits per second. Each port joins a different "
                            "copy of the network, called a plane. So the GPU still has 800 "
                            "gigabits per second of connection in total, while every switch "
                            "runs with all 512 of its ports. This pairing is what turns "
                            "131,072 device ports in each plane into 131,072 GPUs."
                        ),
                        expert=(
                            "An 800 Gb/s NIC (ConnectX-8 class) presents four 200 Gb/s "
                            "ports, one per plane: 800 Gb/s per GPU with every switch at "
                            "radix 512. This turns 131,072 endpoints per plane into 131,072 "
                            "GPUs."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="nic-400",
                name="400 Gb/s NIC as 2 × 200 Gb/s",
                summary="Two planes for the previous NIC generation.",
                details=(
                    "The same idea at half the bandwidth per GPU: two planes "
                    "of 200 Gb/s. Useful where existing HGX servers with "
                    "400 GbE NICs join a new Tomahawk 6 fabric."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="services",
        name="Deployment and services",
        blurb=(
            "Validated designs and delivery for fabrics measured in hundreds "
            "of switches."
        ),
        limits="Not a physical part of the switch",
        region_ids=[],
        options=[
            CatalogOption(
                id="ai-factory-design",
                name="Dell AI Factory validated network design",
                summary=(
                    "Reference topologies and blueprints for GPU fabrics, "
                    "applied through SmartFabric Manager."
                ),
                details=(
                    "Dell's AI Factory designs pair PowerEdge GPU servers, "
                    "PowerSwitch fabrics and storage with tested "
                    "configurations. For this switch the design decisions "
                    "are the ones the twin shows: link speed per port, "
                    "planes per GPU, and whether the endpoint count stays "
                    "under the two-tier ceiling."
                ),
            ),
        ],
    ),
]
