"""The components-and-options menu for the PowerSwitch E3200-ON.

Like anatomy.py, the catalog is data, not code: each ``CatalogCategory``
maps to the chassis regions it slots into (``region_ids`` from anatomy.py)
and lists the orderable options, described for a technically skilled reader
who is new to Dell networking. Contents follow the E3200-ON spec sheet
(August 2024); option lists are representative, not exhaustive.

The first choice is the model, because it fixes the front-panel port bank,
the PoE class, the uplink speed, the network OS and the default PSU all at
once — the E3200 is a series of fixed configurations, not a slot-by-slot
build like a server.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_FANS = [f"fan-{i}" for i in range(3)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="model",
        name="Model",
        blurb=L(
            standard=(
                "The E3200-ON ships as three fixed configurations. Picking the "
                "model sets the access ports, the PoE class, the front uplink "
                "speed and the network OS together — the rest of this menu is "
                "mostly a consequence of it."
            ),
            novice=(
                "The E3200-ON is sold in three fixed versions. Choosing one "
                "settles four things together: the sockets that devices plug "
                "into, how much electrical power those sockets can supply, how "
                "fast the links to the rest of the network are, and which "
                "operating system the switch runs. Most of the other choices "
                "on this page follow from that one."
            ),
            expert=(
                "Three fixed configurations. The model sets access ports, PoE "
                "class, front uplink speed and NOS together."
            ),
        ),
        limits="One model per switch; all are 1RU",
        region_ids=["access-ports", "sfp-uplinks"],
        options=[
            CatalogOption(
                id="mdl-e3224f",
                name="E3224F-ON · 24× 1G SFP (fiber)",
                summary="Fiber distribution switch; runs SmartFabric OS10.",
                details=L(
                    standard=(
                        "24 line-rate 1GbE SFP fiber ports, four 10GbE SFP+ "
                        "uplinks and two rear 100GbE QSFP28. No PoE — it is a "
                        "fiber aggregation/distribution switch. 528 Gbps fabric, "
                        "733 Mpps, 550W PSU, 230W maximum draw on the spec sheet. Runs SmartFabric "
                        "OS10, Dell's easier-to-learn NOS. Americas only."
                    ),
                    novice=(
                        "The version for fibre-optic cable. It has 24 sockets "
                        "for fibre links at one gigabit a second, four faster "
                        "ones on the front and two much faster ones on the "
                        "back for connecting to the rest of the network. Fibre "
                        "carries light and cannot carry electrical power, so "
                        "this version powers no devices. Its job is to gather "
                        "links from other switches. It runs SmartFabric OS10, "
                        "the easier to learn of Dell's two operating systems "
                        "for switches. Dell sells it in the Americas only."
                    ),
                    expert=(
                        "24 x 1GbE SFP, 4 x 10GbE SFP+, 2 x 100GbE QSFP28 "
                        "rear. No PoE. 528 Gbps fabric, 733 Mpps, 550W PSU, "
                        "230W maximum draw (spec sheet). SmartFabric OS10. "
                        "Americas only."
                    ),
                ),
            ),
            CatalogOption(
                id="mdl-e3248p",
                name="E3248P-ON · 48× 1G copper, 30W PoE",
                summary="Classic 48-port PoE access switch; runs SONiC.",
                details=L(
                    standard=(
                        "48 line-rate 1GbE RJ45 copper ports with 802.3at (30W) "
                        "PoE, four 10GbE SFP+ uplinks and two rear 100GbE QSFP28. "
                        "576 Gbps fabric, 800 Mpps, 1050W PSU. The workhorse for "
                        "powering a floor of access points, phones and cameras. "
                        "Runs Enterprise SONiC Distribution by Dell."
                    ),
                    novice=(
                        "The everyday version. It has 48 ordinary copper "
                        "network sockets at one gigabit a second, and each one "
                        "can also send up to 30 watts of electrical power down "
                        "the cable. That is enough to run a floor of wireless "
                        "access points, desk phones and cameras with one cable "
                        "each. Four faster sockets on the front and two much "
                        "faster ones on the back connect it to the rest of the "
                        "network. It runs Dell's supported version of SONiC, "
                        "an open-source operating system for switches."
                    ),
                    expert=(
                        "48 x 1GbE RJ45 with 802.3at (30W), 4 x 10GbE SFP+, 2 "
                        "x 100GbE QSFP28 rear. 576 Gbps fabric, 800 Mpps, "
                        "1050W PSU. Enterprise SONiC."
                    ),
                ),
            ),
            CatalogOption(
                id="mdl-e3248pxe",
                name="E3248PXE-ON · 48× Multigig, 90W PoE",
                summary="Top model: Multigig copper + 90W PoE + 25G uplinks.",
                details=L(
                    standard=(
                        "48 RJ45 ports that auto-sense 1/2.5/5/10GbE (Multigigabit) "
                        "with 802.3bt (90W) PoE, four 25GbE SFP28 uplinks and two "
                        "rear 100GbE QSFP28. The big one: 1560 Gbps fabric, 2167 "
                        "Mpps, 32MB buffer, 1600W PSU. Built for Wi-Fi 6E/7 access "
                        "points that need both Multigig speed and high-wattage PoE. "
                        "Runs Enterprise SONiC."
                    ),
                    novice=(
                        "The top version. Its 48 copper sockets work out for "
                        "themselves how fast the device at the other end can "
                        "go and run at 1, 2.5, 5 or 10 gigabits a second to "
                        "match. Each can also supply up to 90 watts of power. "
                        "The newest wireless access points need both of those "
                        "things: more speed than one gigabit, and more power "
                        "than older switches give. The links to the rest of "
                        "the network are faster to match, and the power supply "
                        "is the largest of the three."
                    ),
                    expert=(
                        "48 x Multigig RJ45 (1/2.5/5/10GbE) with 802.3bt "
                        "(90W), 4 x 25GbE SFP28, 2 x 100GbE QSFP28 rear. 1560 "
                        "Gbps fabric, 2167 Mpps, 32MB buffer, 1600W PSU. For "
                        "Wi-Fi 6E/7 APs. Enterprise SONiC."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="nos",
        name="Network operating system",
        blurb=L(
            standard=(
                "'ON' hardware ships with ONIE, "
                + term("ONIE", "the open installer that loads a disaggregated network OS")
                + " (later boots go straight to that OS), so the software is "
                  "chosen with (and constrained by) the model. Both are "
                  "Linux-based and share the CLI/SNMP/automation surfaces."
            ),
            novice=(
                "A switch needs an operating system, as a computer does. The "
                "letters ON in the name mean the hardware arrives with only a "
                "small installer, called ONIE, which loads whichever network "
                "operating system has been chosen. After that first time the "
                "switch starts straight into that system. Here the choice goes "
                "with the model. Both systems are built on Linux and are "
                "managed in much the same ways."
            ),
            expert=(
                "ONIE loads a disaggregated NOS on first boot; later boots go "
                "straight to it. The NOS is tied to the model. Both are "
                "Linux-based with common CLI, SNMP and automation surfaces."
            ),
        ),
        limits="OS10 on E3224F; Enterprise SONiC on E3248 models",
        region_ids=["cpu"],
        options=[
            CatalogOption(
                id="nos-os10",
                name="SmartFabric OS10",
                summary="Dell's own NOS — easier deployment, lower learning curve.",
                details=(
                    "Dell SmartFabric OS10: a Linux-based network OS aimed at "
                    "easier deployment, broad interoperability and a gentle "
                    "learning curve for network administrators. It is the OS "
                    "for the E3224F fiber model, and the one to pick when you "
                    "want a familiar, fully Dell-supported CLI and SmartFabric "
                    "automation."
                ),
            ),
            CatalogOption(
                id="nos-sonic",
                name="Enterprise SONiC Distribution by Dell",
                summary="Open-source NOS hardened for enterprise, on the 48-port models.",
                details=L(
                    standard=(
                        "Enterprise SONiC Distribution by Dell Technologies: "
                        + term("Enterprise SONiC", "a commercially supported build of SONiC, the open-source network OS born in hyperscale data centers")
                        + ", with enterprise management features and 24/7 "
                          "support. It runs on the E3248P/PXE PoE models and "
                          "suits shops standardizing on an open, "
                          "container-based NOS across a large fabric."
                    ),
                    novice=(
                        "SONiC is an open-source operating system for switches "
                        "that was first written for the giant data centres of "
                        "cloud companies. Dell sells a version of it with "
                        "extra management features for ordinary businesses and "
                        "with round-the-clock support. It runs on the two "
                        "48-socket models. It suits an organisation that wants "
                        "the same open system on every switch across a large "
                        "network."
                    ),
                    expert=(
                        "A commercially supported SONiC build with enterprise "
                        "management features and 24/7 support, on the E3248P "
                        "and E3248PXE. For shops standardizing on an open, "
                        "container-based NOS."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="poe",
        name="Power over Ethernet",
        blurb=L(
            standard=(
                "PoE injects DC power onto the data pairs so an edge device needs "
                "one cable. The class caps the per-port wattage; the total budget "
                "is set by the power supplies."
            ),
            novice=(
                "Power over Ethernet, or PoE, sends electrical power down the "
                "same network cable that carries the data. A device such as a "
                "ceiling access point then needs only that one cable. Two "
                "limits apply. The PoE standard the switch supports sets the "
                "most that any one socket can supply. The switch's power "
                "supplies set the most that all the sockets can supply added "
                "together."
            ),
            expert=(
                "DC power on the data pairs: one cable per edge device. The "
                "class caps per-port watts; the PSUs set the total budget."
            ),
        ),
        limits="48-port copper models only; budget bounded by installed PSUs",
        region_ids=["poe-system", "access-ports"],
        options=[
            CatalogOption(
                id="poe-none",
                name="No PoE (fiber)",
                summary="The E3224F fiber model carries data only.",
                details=(
                    "The E3224F-ON is a fiber switch with no PoE — SFP optical "
                    "links do not carry power. Its job is bandwidth and "
                    "distance, not powering devices, which is why it needs only "
                    "a 550W supply and draws at most 230W (Dell's spec-sheet maximum)."
                ),
            ),
            CatalogOption(
                id="poe-at",
                name="802.3at (Type 2) · 30W/port",
                summary="Standard PoE+ for APs, phones, cameras.",
                details=L(
                    standard=(
                        "The E3248P delivers up to 30W per port (802.3at, 'PoE+') "
                        "across all 48 copper ports — plenty for most wireless "
                        "access points, VoIP handsets, and IP cameras. The 1050W "
                        "supply sizes the shared budget across the ports drawing at "
                        "once; Dell's installation guide caps the PoE budget at "
                        "1440W (48 × 30W), which two internal supplies can meet."
                    ),
                    novice=(
                        "The E3248P can supply up to 30 watts from each of its "
                        "48 copper sockets. This is the standard often called "
                        "PoE+. It is plenty for most wireless access points, "
                        "desk phones and cameras. The devices share one pool "
                        "of power, and the size of the switch's power supply "
                        "decides how big that pool is. Dell's installation "
                        "guide puts the most this model can ever supply at "
                        "1,440 watts, which is all 48 sockets at 30 watts "
                        "each, and two power supplies inside the switch can "
                        "provide it."
                    ),
                    expert=(
                        "E3248P: up to 30W per port (802.3at) on all 48. The "
                        "1050W supply sizes the shared budget; ceiling 1440W "
                        "(48 x 30W) per Dell's installation guide, met by two "
                        "internal supplies."
                    ),
                ),
            ),
            CatalogOption(
                id="poe-bt",
                name="802.3bt (Type 4) · 90W/port",
                summary="High-power PoE for Wi-Fi 6E/7, PTZ cameras, displays.",
                details=L(
                    standard=(
                        "The E3248PXE delivers up to 90W per port (802.3bt, Type 4) "
                        "— enough for the newest multi-radio Wi-Fi 6E/7 access "
                        "points, pan-tilt-zoom cameras, LED luminaires, and small "
                        "displays. At 90W across many ports the 1600W supply, and "
                        "often an external power shelf, is what makes the budget "
                        "add up: Dell's Warnings and Specifications document "
                        "gives a total PoE budget of 4320W, which is 48 ports "
                        "at 90W."
                    ),
                    novice=(
                        "The E3248PXE can supply up to 90 watts from each "
                        "socket, under a newer PoE standard. That is enough "
                        "for the latest wireless access points with several "
                        "radios, for cameras that turn and zoom, for LED "
                        "lighting and for small screens. Ninety watts on many "
                        "sockets at once adds up quickly. The switch's own "
                        "power supply is often not enough, and a separate box "
                        "of extra power supplies, called a power shelf, is "
                        "added beside it. Dell's own specification document "
                        "gives 4,320 watts as the most this model can send to "
                        "devices: all 48 sockets at 90 watts."
                    ),
                    expert=(
                        "E3248PXE: up to 90W per port (802.3bt, Type 4). At "
                        "scale the 1600W supply needs an external shelf: 4320W "
                        "total PoE budget (48 x 90W) per Dell's Warnings and "
                        "Specifications."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="uplinks",
        name="Uplinks",
        blurb=L(
            standard=(
                "How the edge switch hands traffic up to aggregation, distribution "
                "or the core. Front cages for medium speeds; dedicated rear ports "
                "for the fat pipes."
            ),
            novice=(
                "An uplink is a link from this switch up to the bigger "
                "switches that join the building's network together. The "
                "sockets on the front handle medium speeds. Two sockets on the "
                "back are kept for the fastest links."
            ),
            expert=(
                "The hand-off to aggregation, distribution or core: front "
                "cages for medium speeds, rear ports for the fat pipes."
            ),
        ),
        limits="4 front SFP+/SFP28 + 2 rear 100G QSFP28, integrated",
        region_ids=["sfp-uplinks", "qsfp-uplinks"],
        options=[
            CatalogOption(
                id="up-sfpplus",
                name="4× 10GbE SFP+ (front)",
                summary="Ten-gig uplinks on the E3224F/E3248P.",
                details=L(
                    standard=(
                        "Four integrated 10GbE SFP+ cages up front, taking optical "
                        "transceivers or direct-attach copper (DAC). The standard "
                        "uplink for the fiber and 30W-PoE models when 10G to the "
                        "aggregation layer is enough."
                    ),
                    novice=(
                        "Four sockets on the front, each running at ten "
                        "gigabits a second. Each one takes a small plug-in "
                        "module for fibre cable, or a short ready-made copper "
                        "cable with the plugs built on. This is the usual link "
                        "to the next layer of the network on the fibre model "
                        "and the 30 watt model."
                    ),
                    expert=(
                        "Four integrated 10GbE SFP+ cages for optics or DAC, "
                        "on the E3224F and E3248P."
                    ),
                ),
            ),
            CatalogOption(
                id="up-sfp28",
                name="4× 25GbE SFP28 (front)",
                summary="Twenty-five-gig uplinks on the E3248PXE.",
                details=(
                    "The Multigig model upgrades the four front cages to 25GbE "
                    "SFP28, matching the heavier traffic that Multigig access "
                    "ports and high-power APs generate. SFP28 is backward "
                    "compatible with 10G optics."
                ),
            ),
            CatalogOption(
                id="up-qsfp28",
                name="2× 100GbE QSFP28 (rear)",
                summary="High-capacity rear uplinks on every model.",
                details=L(
                    standard=(
                        "Two 100GbE QSFP28 ports on the rear of every E3200, the "
                        "'built-in rear high capacity ports' for handing off to the "
                        "core or spine without using a front cage. Dell documents "
                        "them at 100GbE or 40GbE under both OS10 and Enterprise "
                        "SONiC."
                    ),
                    novice=(
                        "Two sockets on the back of every model, each able to "
                        "run at 100 gigabits a second. They connect the switch "
                        "to the centre of the network and leave the front "
                        "sockets free. Dell's documents say they run at 100 or "
                        "40 gigabits a second under either operating system."
                    ),
                    expert=(
                        "2 x 100GbE QSFP28 on the rear of every model, "
                        "documented at 100GbE or 40GbE under OS10 and "
                        "Enterprise SONiC."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power supplies",
        blurb=L(
            standard=(
                "Dual internal, hot-swap 80 PLUS Platinum supplies (87%+ efficient) "
                "for 1+1 redundancy. Wattage is chosen mostly to size the PoE "
                "budget, not the switch's own draw."
            ),
            novice=(
                "The switch has room for two power supplies inside. With two "
                "fitted, one can fail or be replaced while the switch runs. "
                "They are efficient, wasting little of the electricity as "
                "heat. Their size is chosen mainly by how much power the "
                "switch must send out to devices over its network cables. The "
                "switch itself uses much less."
            ),
            expert=(
                "Dual internal hot-swap 80 PLUS Platinum supplies (87%+), 1+1. "
                "Wattage is sized by the PoE budget, not the switch's own "
                "draw."
            ),
        ),
        limits="2 internal PSU bays; AC or DC on the E3224F",
        region_ids=["psu-1", "psu-2"],
        options=[
            CatalogOption(
                id="pwr-550ac",
                name="550W AC",
                summary="For the E3224F fiber switch.",
                details=(
                    "550W 80 PLUS Platinum AC supply — the E3224F's default and "
                    "redundant option. With no PoE to feed, 550W is ample; add "
                    "a second for 1+1 redundancy."
                ),
            ),
            CatalogOption(
                id="pwr-550dc",
                name="550W DC",
                summary="DC-plant option for the E3224F.",
                details=(
                    "550W 80 PLUS Platinum DC supply for central-office or "
                    "telco environments running on a -48V DC plant. Add two for "
                    "DC redundancy on the E3224F."
                ),
            ),
            CatalogOption(
                id="pwr-1050ac",
                name="1050W AC",
                summary="For the E3248P (30W PoE) budget.",
                details=(
                    "1050W 80 PLUS Platinum AC supply — included on the E3248P "
                    "and the unit that sizes its 802.3at PoE budget. A second "
                    "adds redundancy or extends the budget; it also fits the "
                    "external MPS power shelves."
                ),
            ),
            CatalogOption(
                id="pwr-1600ac",
                name="1600W AC",
                summary="For the E3248PXE (90W PoE) budget.",
                details=L(
                    standard=(
                        "1600W 80 PLUS Platinum AC supply — included on the "
                        "E3248PXE to feed 802.3bt (90W) PoE. Because 90W across "
                        "many ports can exceed even 1600W, this is the model most "
                        "likely to pair with an external power shelf."
                    ),
                    novice=(
                        "The largest power supply, which comes with the "
                        "E3248PXE to feed its 90 watt sockets. Ninety watts on "
                        "many sockets can add up to more than even this supply "
                        "provides. So this is the model most likely to have an "
                        "external box of extra power supplies beside it."
                    ),
                    expert=(
                        "1600W 80 PLUS Platinum AC, included on the E3248PXE "
                        "for 802.3bt. The model most likely to need an "
                        "external shelf."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="shelf",
        name="External power shelf",
        blurb=L(
            standard=(
                "When the internal supplies cannot cover a full load of high-"
                "wattage PoE, an external shelf adds more PSUs dedicated to the PoE "
                "budget. Mounts separately in the rack."
            ),
            novice=(
                "A separate box that holds extra power supplies and mounts in "
                "the rack by the switch. It is used when the supplies inside "
                "the switch cannot provide enough for every socket to deliver "
                "high power at the same time. Its supplies feed only the power "
                "sent out to devices."
            ),
            expert=(
                "Extra PSUs dedicated to the PoE budget when the internal bays "
                "cannot cover it. Rack-mounted separately."
            ),
        ),
        limits="Optional; for E3248P / E3248PXE PoE budgets",
        region_ids=[],
        options=[
            CatalogOption(
                id="shelf-mps1s",
                name="MPS-1S (1 PSU)",
                summary="Single-supply shelf to top up the PoE budget.",
                details=(
                    "An external Modular Power Shelf holding one PSU (1050W AC, "
                    "1600W AC, 2000W AC or 1300W DC). It extends the PoE budget "
                    "of an E3248P or E3248PXE beyond what the two internal bays "
                    "can supply — mounts in the rack alongside the switch."
                ),
            ),
            CatalogOption(
                id="shelf-mps3s",
                name="MPS-3S (up to 3 PSUs)",
                summary="Three-supply shelf for the biggest PoE loads.",
                details=L(
                    standard=(
                        "A larger shelf holding up to three PSUs in any combination "
                        "(1050/1600/2000W AC, or up to three 1300W DC). For a fully "
                        "loaded row of 90W access points, this is how the PoE "
                        "budget is actually met."
                    ),
                    novice=(
                        "The larger box, which holds up to three extra power "
                        "supplies in any mix of sizes. When a whole row of "
                        "access points each needs 90 watts, this shelf is how "
                        "enough power is really provided."
                    ),
                    expert=(
                        "Up to three PSUs in any combination (1050/1600/2000W "
                        "AC, or up to three 1300W DC). How a full row of 90W "
                        "APs is powered."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Cooling",
        blurb=L(
            standard=(
                "Three pluggable, redundant variable-speed fan modules move air "
                "front-to-rear (I/O to PSU) "
                "and spin only as fast as the load needs, keeping cooling power and "
                "noise down."
            ),
            novice=(
                "Three fan units blow air through the switch from the front, "
                "where the cables are, to the back. Each can be pulled out and "
                "replaced, and the switch can spare one. They turn only as "
                "fast as the heat inside requires, which saves power and keeps "
                "the noise down."
            ),
            expert=(
                "Three pluggable, redundant, variable-speed fan modules, "
                "I/O-to-PSU airflow."
            ),
        ),
        limits="Field-replaceable fan modules; I/O-to-PSU airflow",
        region_ids=_FANS,
        options=[
            CatalogOption(
                id="fan-io-psu",
                name="Fan module · I/O-to-PSU airflow",
                summary="Variable-speed, hot-serviceable, Fresh Air rated.",
                details=L(
                    standard=(
                        "The E3200 uses three pluggable, variable-speed fan modules with "
                        "'I/O to PSU' airflow — intake at the port side, exhaust "
                        "past the power supplies — matching a wiring closet where "
                        "cabling is at the front. Dell Fresh Air compliance allows "
                        "operation up to 45°C / 113°F, cutting closet cooling "
                        "costs. Modules are field-replaceable."
                    ),
                    novice=(
                        "Air comes in at the front, where the sockets are, and "
                        "leaves at the back past the power supplies. That "
                        "suits a wiring closet, where the cables are at the "
                        "front. Dell rates the switch to work in air as warm "
                        "as 45 °C, which saves on cooling the closet. The fan "
                        "units can be replaced on site."
                    ),
                    expert=(
                        "Three variable-speed modules, intake at the port "
                        "side, exhaust past the PSUs. Dell Fresh Air: up to "
                        "45°C / 113°F. Field-replaceable."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="mgmt",
        name="Management & deployment",
        blurb=L(
            standard=(
                "How you reach and provision the switch out-of-band — separate from "
                "the data ports — so a closet switch deploys and recovers without a "
                "site visit."
            ),
            novice=(
                "The ways an administrator reaches the switch and sets it up "
                "without going through the sockets that carry everyday "
                "traffic. This is called out-of-band management. With it, a "
                "switch in a distant closet can be installed and rescued "
                "without anyone travelling to it."
            ),
            expert=(
                "Out-of-band access and provisioning, separate from the data "
                "ports, so a closet switch deploys and recovers without a site "
                "visit."
            ),
        ),
        limits="Integrated on every model",
        region_ids=["mgmt-panel"],
        options=[
            CatalogOption(
                id="mgmt-oob",
                name="Out-of-band management port",
                summary="Dedicated 1GbE management on an isolated network.",
                details=L(
                    standard=(
                        "A 10/100/1000BASE-T management port on a network separate "
                        "from the switched data ports, so you can log in and manage "
                        "the switch even if the data plane is misconfigured or "
                        "saturated — the networking equivalent of a server's iDRAC "
                        "port."
                    ),
                    novice=(
                        "A network socket used only for managing the switch, "
                        "on a network of its own apart from the one that "
                        "carries users' traffic. If the main network is "
                        "overloaded or has been set up wrongly, an "
                        "administrator can still log in through this socket "
                        "and fix it. A server's iDRAC port does the same job "
                        "for a server."
                    ),
                    expert=(
                        "10/100/1000BASE-T management port on a network "
                        "separate from the data plane: reachable when the data "
                        "plane is misconfigured or saturated, like a server's "
                        "iDRAC port."
                    ),
                ),
            ),
            CatalogOption(
                id="mgmt-usb-ztp",
                name="USB auto-configuration / ZTP",
                summary="Deploy by flash drive or zero-touch, no TFTP.",
                details=L(
                    standard=(
                        "USB auto-configuration reads a config file from a flash "
                        "drive in the Type-A port and applies it on boot — no "
                        "complex TFTP setup and no sending staff to a remote "
                        "office. With zero-touch provisioning the switch pulls its "
                        "config over the network on first boot instead."
                    ),
                    novice=(
                        "Two ways to set up a new switch without sending an "
                        "expert. In the first, someone puts a memory stick "
                        "holding a settings file into the switch's USB socket, "
                        "and the switch reads the file and applies it when it "
                        "starts. In the second, called zero-touch "
                        "provisioning, the switch fetches its settings over "
                        "the network the first time it is switched on."
                    ),
                    expert=(
                        "A config file on a flash drive in the Type-A port is "
                        "applied at boot, with no TFTP setup. With ZTP the "
                        "switch pulls its config over the network on first "
                        "boot."
                    ),
                ),
            ),
            CatalogOption(
                id="mgmt-console",
                name="Serial console (RJ45 + MicroUSB)",
                summary="Direct serial access when there is no network.",
                details=L(
                    standard=(
                        "Two console options for hands-on setup and recovery: an "
                        "RJ45 RS-232 port (with an RJ45-to-DB9 cable) and a MicroUSB "
                        "Type-B port. The fallback when a switch has no IP yet, or "
                        "when you need to watch it boot at the rack."
                    ),
                    novice=(
                        "Two sockets for connecting a laptop straight to the "
                        "switch with a cable, with no network involved. They "
                        "are the fallback when a new switch has no network "
                        "address yet, or when someone needs to stand at the "
                        "rack and watch what the switch prints as it starts."
                    ),
                    expert=(
                        "RJ45 RS-232 (with an RJ45-to-DB9 cable) and MicroUSB "
                        "Type-B. For a switch with no IP yet, or to watch it "
                        "boot at the rack."
                    ),
                ),
            ),
            CatalogOption(
                id="mgmt-snmp",
                name="CLI / SNMP / OpenManage",
                summary="Familiar CLI plus SNMP and OpenManage Network Manager.",
                details=(
                    "Day-to-day operation through a familiar industry-standard "
                    "CLI, SNMP-based consoles including Dell OpenManage Network "
                    "Manager, and Telnet/SSH. AAA with TACACS+ accounting and "
                    "RADIUS secures administrative access."
                ),
            ),
        ],
    ),
]
