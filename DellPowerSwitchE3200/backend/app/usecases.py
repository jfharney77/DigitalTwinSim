"""Deployment scenarios for the PowerSwitch E3200-ON.

Same shape as the R760 use cases: each is a specific model plus the options
that follow from it, with the reasoning. Every config line's
category_id/option_id must resolve against catalog.py (enforced in
tests/test_catalog.py), and each part's home regions light up on the
floorplan.
"""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

WIFI_EDGE = UseCase(
    id="wifi-edge",
    title="Wi-Fi 6E/7 campus edge",
    summary=(
        "Power and connect a floor of the newest high-wattage, Multigigabit "
        "wireless access points from a single 1RU closet switch."
    ),
    narrative=[
        L(
            standard=(
                "The scenario: a campus is rolling out Wi-Fi 6E/7. The new access "
                "points are hungry in two ways at once — they can push more than a "
                "gigabit of client traffic, so a plain 1GbE port throttles them, "
                "and their multiple radios draw well past the 30W that classic "
                "PoE+ delivers. A standard gigabit PoE switch is the bottleneck on "
                "both axes."
            ),
            novice=(
                "A campus is installing the newest generation of Wi-Fi. The "
                "new access points, the boxes on the ceiling that laptops and "
                "phones connect to, ask more of the switch in two ways. They "
                "can pass more than one gigabit a second of traffic, so an "
                "ordinary one-gigabit socket holds them back. And their "
                "several radios need a good deal more than the 30 watts that "
                "the older PoE+ standard supplies over a network cable. An "
                "ordinary gigabit switch falls short on both counts."
            ),
            expert=(
                "A Wi-Fi 6E/7 rollout. The APs exceed 1GbE of client traffic "
                "and draw well past PoE+'s 30W, so a standard gigabit PoE "
                "switch is the bottleneck on both axes."
            ),
        ),
        L(
            standard=(
                "The E3248PXE-ON is built exactly for this. Its 48 copper ports "
                "auto-sense 1/2.5/5/10GbE (Multigigabit), so each AP negotiates "
                "the speed it actually needs over the existing cabling, and its "
                "802.3bt PoE delivers up to 90W per port — enough for the "
                "densest Wi-Fi 6E/7 radios with headroom for pan-tilt-zoom cameras "
                "and displays on the same switch. The four 25GbE SFP28 front "
                "uplinks carry the aggregate back toward distribution without "
                "becoming the new bottleneck."
            ),
            novice=(
                "The E3248PXE-ON was made for this. Each of its 48 copper "
                "sockets works out what speed the access point needs, from 1 "
                "up to 10 gigabits a second, and uses the cabling already in "
                "the building. Each socket can also supply up to 90 watts. "
                "That covers the most demanding access points, with power to "
                "spare for cameras that turn and zoom and for small screens on "
                "the same switch. Four fast links on the front carry all that "
                "traffic on towards the rest of the network, so the switch "
                "itself does not become the new slow point."
            ),
            expert=(
                "E3248PXE-ON: 48 Multigig ports (1/2.5/5/10GbE) over existing "
                "cabling, 802.3bt up to 90W per port with headroom for PTZ "
                "cameras and displays, 4 x 25GbE SFP28 uplinks toward "
                "distribution."
            ),
        ),
        L(
            standard=(
                "The catch with 90W is arithmetic: 90W across dozens of ports can "
                "exceed even the 1600W internal supply, so a serious deployment "
                "adds an external power shelf to guarantee the PoE budget (Dell's "
                "Warnings and Specifications document gives a total of "
                "4320W, 48 ports at 90W). "
                "Enterprise SONiC runs the switch as part of a larger open fabric, "
                "and zero-touch provisioning means the closet unit configures "
                "itself on first power-on — no truck roll to a wiring closet."
            ),
            novice=(
                "The difficulty with 90 watts is simple addition. Ninety watts "
                "on dozens of sockets can come to more than the switch's own "
                "1,600 watt power supply can give. A serious installation "
                "therefore adds a separate box of extra power supplies. Dell's "
                "own specification document gives 4,320 watts as the most "
                "the switch can send out to devices. The switch runs Dell's "
                "supported version of the "
                "open-source SONiC system, as one part of a larger network. It "
                "can also fetch its own settings the first time it is switched "
                "on, so nobody has to travel to the wiring closet."
            ),
            expert=(
                "90W across dozens of ports exceeds the 1600W internal supply, "
                "so add an external shelf: 4320W total PoE budget per Dell's "
                "Warnings and Specifications. Enterprise SONiC as "
                "part of a larger open fabric; ZTP configures the closet unit "
                "on first power-on."
            ),
        ),
    ],
    config=[
        UseCaseItem(
            category_id="model", option_id="mdl-e3248pxe", qty=1,
            rationale="Multigig ports + 90W PoE are exactly what Wi-Fi 6E/7 APs need.",
        ),
        UseCaseItem(
            category_id="poe", option_id="poe-bt", qty=1,
            rationale="802.3bt (90W) powers multi-radio APs a 30W switch can't.",
        ),
        UseCaseItem(
            category_id="uplinks", option_id="up-sfp28", qty=1,
            rationale="25GbE uplinks keep the aggregate off the bottleneck.",
        ),
        UseCaseItem(
            category_id="power", option_id="pwr-1600ac", qty=2,
            rationale="1600W supplies size the 90W PoE budget, run 1+1 redundant.",
        ),
        UseCaseItem(
            category_id="shelf", option_id="shelf-mps3s", qty=1,
            rationale="External shelf guarantees the budget when 90W×48 exceeds the internal PSUs.",
        ),
        UseCaseItem(
            category_id="nos", option_id="nos-sonic", qty=1,
            rationale="Enterprise SONiC runs the edge as part of the open fabric.",
        ),
        UseCaseItem(
            category_id="mgmt", option_id="mgmt-usb-ztp", qty=1,
            rationale="Zero-touch provisioning deploys the closet switch with no site visit.",
        ),
    ],
    outcomes=[
        Stat(label="Per-port PoE", value="Up to 90W (802.3bt)"),
        Stat(label="Per-port speed", value="Auto 1/2.5/5/10GbE"),
        Stat(label="Uplinks", value="4× 25G + 2× 100G"),
        Stat(label="Deploy", value="Zero-touch, no truck roll"),
    ],
)

POE_ACCESS = UseCase(
    id="poe-access",
    title="Enterprise PoE access floor",
    summary=(
        "The bread-and-butter deployment: power and connect a floor of access "
        "points, IP phones and cameras over one cable each."
    ),
    narrative=[
        L(
            standard=(
                "The scenario: a typical office floor. Dozens of ceiling access "
                "points, desk phones, and hallway cameras, each of which wants "
                "network and power. Running separate power to every one is a "
                "non-starter; the point of a PoE access switch is that one "
                "Ethernet cable does both."
            ),
            novice=(
                "An ordinary office floor has dozens of access points on the "
                "ceiling, phones on the desks and cameras in the corridors. "
                "Every one of them needs a network connection and electricity. "
                "Running a separate power cable to each is not practical. A "
                "PoE switch exists so that a single network cable can deliver "
                "both."
            ),
            expert=(
                "A typical office floor: dozens of APs, desk phones and "
                "cameras, each wanting network and power. One Ethernet cable "
                "does both."
            ),
        ),
        L(
            standard=(
                "The E3248P-ON is the workhorse for this. Its 48 gigabit copper "
                "ports each deliver 802.3at (30W) PoE — comfortably enough for "
                "mainstream APs, VoIP handsets and IP cameras — and its 1050W "
                "supply sizes a budget for a whole floor drawing at once. Four "
                "10GbE SFP+ uplinks hand traffic up to the distribution layer, "
                "and the two rear 100GbE ports are there if the site grows into "
                "them."
            ),
            novice=(
                "The E3248P-ON is the usual switch for this job. Each of its "
                "48 one-gigabit copper sockets can supply 30 watts, which is "
                "comfortably enough for everyday access points, phones and "
                "cameras. Its power supply is sized so that a whole floor of "
                "devices can draw power at the same moment. Four faster links "
                "connect it to the next layer of the network. Two much faster "
                "sockets on the back are there in case the site grows."
            ),
            expert=(
                "E3248P-ON: 48 gigabit ports at 802.3at (30W), a 1050W supply "
                "sized for a whole floor drawing at once, 4 x 10GbE SFP+ to "
                "distribution, 2 x 100GbE rear in reserve."
            ),
        ),
        (
            "Operationally the wins are boring in the best way: an out-of-band "
            "management port keeps administration reachable even when the data "
            "plane is busy or misconfigured, MLAG gives active/active uplink "
            "redundancy without spanning tree, and firmware images can be "
            "staged while the floor runs. The reload that activates one still "
            "restarts the switch, and MLAG does nothing for a phone with one "
            "cable into it, so it wants a quiet window. Enterprise SONiC keeps "
            "the access layer consistent with the rest of an open fabric."
        ),
    ],
    config=[
        UseCaseItem(
            category_id="model", option_id="mdl-e3248p", qty=1,
            rationale="48 gigabit PoE ports — the standard access-floor density.",
        ),
        UseCaseItem(
            category_id="poe", option_id="poe-at", qty=1,
            rationale="30W (802.3at) covers mainstream APs, phones and cameras.",
        ),
        UseCaseItem(
            category_id="uplinks", option_id="up-sfpplus", qty=1,
            rationale="10GbE uplinks are plenty for a single access floor.",
        ),
        UseCaseItem(
            category_id="power", option_id="pwr-1050ac", qty=2,
            rationale="1050W supplies size the 30W PoE budget with 1+1 redundancy.",
        ),
        UseCaseItem(
            category_id="nos", option_id="nos-sonic", qty=1,
            rationale="Enterprise SONiC keeps the access layer consistent with the fabric.",
        ),
        UseCaseItem(
            category_id="mgmt", option_id="mgmt-oob", qty=1,
            rationale="Out-of-band port keeps management reachable independent of the data plane.",
        ),
    ],
    outcomes=[
        Stat(label="Ports", value="48× 1GbE, 30W PoE"),
        Stat(label="One cable", value="Power + data to each device"),
        Stat(label="Redundancy", value="1+1 PSU, MLAG uplinks"),
        Stat(label="Upgrades", value="Staged live, reload in a quiet window"),
    ],
)

FIBER_DISTRIBUTION = UseCase(
    id="fiber-distribution",
    title="Fiber branch distribution",
    summary=(
        "A low-power Layer 3 distribution switch for fiber runs in a "
        "branch or server room — routing, not powering devices."
    ),
    narrative=[
        L(
            standard=(
                "The scenario: a branch or a small server room that needs a "
                "Layer 3 distribution point for fiber links — aggregating other "
                "switches, routing between subnets, reaching the core — with no "
                "need to power endpoints. Paying for (and cooling) a big PoE "
                "budget here would be waste."
            ),
            novice=(
                "A branch office or small server room needs a meeting point "
                "for its fibre-optic links. The switch there gathers the links "
                "from other switches, passes traffic between the office's "
                "separate networks and connects to the centre of the "
                "organisation's network. Nothing plugged into it needs power "
                "from the switch. Paying for a large power supply, and then "
                "for cooling it, would be money wasted here."
            ),
            expert=(
                "A branch or small server room needing a Layer 3 distribution "
                "point for fibre: aggregation, inter-subnet routing, core "
                "reach, no endpoints to power. A PoE budget would be waste."
            ),
        ),
        L(
            standard=(
                "The E3224F-ON fits this precisely. Its 24 fiber SFP ports take "
                "the branch's optical links, it does full non-blocking Layer 3 "
                "routing in hardware (BGP, OSPF, VRF-lite to carve the box into "
                "isolated virtual routers), and with no PoE it draws at most 230W "
                "(Dell's spec-sheet maximum) on a single 550W supply. The two "
                "rear 100GbE QSFP28 ports uplink to the core far above what the "
                "branch will use."
            ),
            novice=(
                "The E3224F-ON fits this need. Its 24 sockets take the "
                "branch's fibre links. It can route, which means passing "
                "traffic between separate networks, and it does so in its "
                "switching chip at full speed. It can also be divided into "
                "several isolated virtual routers. Because it sends no power "
                "out to devices, it uses at most 230 watts by Dell's "
                "specification sheet and runs on one small power supply. The "
                "two fast sockets on the back connect it to the centre of the "
                "network with far more capacity than the branch will use."
            ),
            expert=(
                "E3224F-ON: 24 SFP ports, non-blocking Layer 3 in hardware "
                "(BGP, OSPF, VRF-lite), at most 230W (spec-sheet maximum) on "
                "one 550W supply. 2 x 100GbE QSFP28 to the core, far above "
                "branch demand."
            ),
        ),
        (
            "It runs SmartFabric OS10, the more approachable NOS, which suits "
            "a site without a data-center networking team on hand. Add a "
            "second 550W supply for redundancy, manage it over the serial "
            "console for initial turn-up and SNMP/CLI thereafter, and it is a "
            "durable, unobtrusive distribution layer."
        ),
    ],
    config=[
        UseCaseItem(
            category_id="model", option_id="mdl-e3224f", qty=1,
            rationale="24 fiber SFP ports for a distribution role with no endpoints to power.",
        ),
        UseCaseItem(
            category_id="poe", option_id="poe-none", qty=1,
            rationale="No PoE needed — saves power, cooling and cost.",
        ),
        UseCaseItem(
            category_id="uplinks", option_id="up-qsfp28", qty=1,
            rationale="Rear 100GbE uplinks to the core, well above branch demand.",
        ),
        UseCaseItem(
            category_id="power", option_id="pwr-550ac", qty=2,
            rationale="550W is ample without PoE; two give 1+1 redundancy at 230W max draw.",
        ),
        UseCaseItem(
            category_id="nos", option_id="nos-os10", qty=1,
            rationale="SmartFabric OS10's lower learning curve suits a branch team.",
        ),
        UseCaseItem(
            category_id="mgmt", option_id="mgmt-console", qty=1,
            rationale="Serial console for initial turn-up where there's no management network yet.",
        ),
    ],
    outcomes=[
        Stat(label="Ports", value="24× 1G SFP fiber"),
        Stat(label="Draw", value="230W max (spec sheet)"),
        Stat(label="Routing", value="L3 BGP/OSPF, VRF-lite"),
        Stat(label="Uplinks", value="2× 100G QSFP28"),
    ],
)

USE_CASES: list[UseCase] = [
    WIFI_EDGE,
    POE_ACCESS,
    FIBER_DISTRIBUTION,
]
