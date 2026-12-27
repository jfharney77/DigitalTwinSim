"""Capability catalog for the SmartFabric Manager twin — backend data, not
frontend code, exactly like the other twins. Categories map onto the map's
regions via ``region_ids`` so the UI can light up where an option lives.
Copy is written for a technically skilled reader new to fabric management:
SONiC, blueprint, leaf and spine, zero-touch provisioning, LLDP, RoCE and
EVPN are spelled out on first use. Facts come from Dell's SmartFabric
Manager for SONiC spec sheet, Dell's AI blueprints guide and Dell's SC25
announcements, all listed in the anatomy sources; Dell's claims are labelled
as Dell's, and what those pages do not state is said to be unstated."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_SWITCHES = ["spine-1", "spine-2", "leaf-1", "leaf-2", "leaf-3", "leaf-4"]
_RACKS = ["rack-1", "rack-2", "rack-3", "rack-4"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="appliance",
        name="The manager",
        blurb=(
            "What you deploy: one virtual appliance on the management "
            "network. It holds the blueprints, the intent and the "
            "inventory, and it is never in the path of a packet."
        ),
        limits="Dell's spec sheet: up to 192 switches per SFM; high availability relies on the host's own VM HA mechanism",
        region_ids=["intent", "oob"],
        options=[
            CatalogOption(
                id="sfm-appliance",
                name="SmartFabric Manager for SONiC virtual appliance",
                summary=(
                    "A virtual machine that automates deploying and "
                    "managing SONiC fabrics on Dell PowerSwitch switches."
                ),
                details=L(
                    standard=(
                        "SmartFabric Manager for SONiC (SFM) is not software "
                        "on the switches. It is a virtual appliance that "
                        "reaches them over the out-of-band management network. "
                        "Dell's spec sheet gives a limit of 192 switches, "
                        "says several fabrics can be managed in one site or "
                        "across sites when out-of-band connectivity links "
                        "them, and says high availability is provided by the "
                        "hypervisor's own virtual-machine HA. It has local "
                        "user accounts and role-based access control with "
                        "custom read or write profiles. Version 1.4 was "
                        "released with Enterprise SONiC 4.5 in May 2025. Dell "
                        "said in November 2025 that the next release would be "
                        "globally available in the first half of 2026; this "
                        "twin could not confirm which version number shipped. "
                        "Dell's sizing for the appliance is not reproduced "
                        "here."
                    ),
                    novice=(
                        "SmartFabric Manager for SONiC, or SFM, does not run on "
                        "the network switches themselves. It is a virtual "
                        "appliance, a ready-made computer that exists as software "
                        "and runs on a server you already have. It reaches the "
                        "switches over a separate network kept only for managing "
                        "equipment. Dell's spec sheet says one copy can look "
                        "after up to 192 switches. It can manage several "
                        "networks, at one site or at several, as long as their "
                        "management networks are joined. If the server it runs on "
                        "fails, it relies on the usual feature of virtual-machine "
                        "software that restarts it elsewhere. It has its own user "
                        "accounts, and what each person may view or change can be "
                        "set by role. Version 1.4 came out in May 2025 together "
                        "with version 4.5 of the switch software, Enterprise "
                        "SONiC. In November 2025 Dell said the next release would "
                        "be available worldwide in the first half of 2026. This "
                        "twin could not confirm which version number shipped. "
                        "Dell's guidance on how large the appliance should be is "
                        "not repeated here."
                    ),
                    expert=(
                        "A virtual appliance on the out-of-band network, not "
                        "software on the switches. Per Dell's spec sheet: "
                        "192-switch limit, multiple fabrics in or across sites "
                        "given OOB connectivity, HA from the hypervisor's VM HA, "
                        "local accounts and RBAC with custom profiles. 1.4 "
                        "shipped with Enterprise SONiC 4.5 in May 2025; the next "
                        "release was announced in November 2025 for 1H 2026 and "
                        "its version number is unconfirmed here. Sizing not "
                        "reproduced."
                    ),
                ),
            ),
            CatalogOption(
                id="cli-per-switch",
                name="One switch at a time, at its command line",
                summary=(
                    "The arrangement a fabric manager replaces: sign in "
                    "to each switch and type its configuration."
                ),
                details=L(
                    standard=(
                        "Every SONiC switch can be configured by hand at its "
                        "own command line, and small networks are run this "
                        "way. The cost grows with the fabric: the lines for a "
                        "leaf differ from its neighbour's in a handful of "
                        "numbers, which is exactly where copying and editing "
                        "goes wrong, and nothing compares the cabling with "
                        "any plan. In this twin's trace that method would "
                        "mean 90 typed lines across six switches and a "
                        "crossed pair of cables that nothing checks. It is "
                        "listed as the contrast, not as a recommendation "
                        "against the command line for troubleshooting."
                    ),
                    novice=(
                        "Any switch running SONiC can be set up by signing in to "
                        "it and typing its settings, and small networks are run "
                        "that way. The trouble grows with the size of the "
                        "network. The settings for one switch differ from the "
                        "next one's in only a few numbers. Copying a block of "
                        "settings and changing those few numbers is exactly where "
                        "mistakes creep in. And nothing checks whether the cables "
                        "match any plan. In this twin's trace, working by hand "
                        "would mean typing 90 lines across six switches, with two "
                        "cables swapped and nothing to notice it. This option is "
                        "listed for comparison. It is not advice against using a "
                        "switch's own command line to track down a fault."
                    ),
                    expert=(
                        "Per-switch CLI works and small networks use it. Cost "
                        "scales with the fabric: neighbouring leaves differ in a "
                        "handful of numbers, where copy-and-edit fails, and "
                        "nothing checks cabling against a plan. In the trace: 90 "
                        "typed lines on six switches and an unchecked crossed "
                        "pair. Listed as the contrast."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="blueprints",
        name="Blueprints",
        blurb=(
            "A fabric design as data: the switches, their roles, their "
            "port breakouts, the networks and the wiring plan."
        ),
        limits="Dell's guide: GPU blueprints cover a standalone switch and 2-tier leaf and spine only; no 3-tier GPU blueprint",
        region_ids=["blueprint-builtin", "blueprint-user"],
        options=[
            CatalogOption(
                id="bp-gpu-backend",
                name="Built-in GPU back-end blueprint",
                summary=(
                    "Dell's predefined designs for the network that joins "
                    "GPU servers to each other."
                ),
                details=L(
                    standard=(
                        "Dell's guide lists a standalone blueprint (one switch, up "
                        "to 64 GPUs, eight per PowerEdge XE9680), a pure-rail "
                        "blueprint for 64 to 128 GPUs, and six rail-optimized "
                        "leaf-and-spine blueprints, routed or bridged, from 512 to "
                        "8,192 GPUs. Rail-optimized means "
                        + term(
                            "rail-optimized",
                            "the Nth network port of every server lands on the "
                            "same leaf, so GPUs that talk most are one hop apart"
                        )
                        + ". The guide names the PowerSwitch Z9664F-ON (400 GbE) and "
                        "Z9864F-ON (800 GbE) for these fabrics. This twin's "
                        "two-spine, four-leaf fabric is smaller than any of them "
                        "and is illustrative."
                    ),
                    novice=(
                        "A blueprint is a ready-made design for a network. These "
                        "ones are for the network that joins the servers full of "
                        "GPUs, the processors that do AI work, to one another. "
                        "Dell's guide lists several sizes. The smallest is a "
                        "single switch for up to 64 GPUs, eight in each PowerEdge "
                        "XE9680 server. The next serves 64 to 128 GPUs. Then come "
                        "six larger designs for 512 to 8,192 GPUs, built in two "
                        "layers of switches called leaves and spines. Those six "
                        "are described as rail-optimized. That means the first "
                        "network port of every server goes to one switch, the "
                        "second port of every server to another, and so on, so "
                        "that the GPUs that talk to each other most are only one "
                        "step apart. The guide names two Dell switch models for "
                        "these networks, the Z9664F-ON and the Z9864F-ON. The "
                        "network in this twin, two spines and four leaves, is "
                        "smaller than any of Dell's designs and is only an "
                        "example."
                    ),
                    expert=(
                        "Per Dell's guide: standalone (one switch, up to 64 GPUs, "
                        "eight per XE9680), pure-rail for 64 to 128 GPUs, and six "
                        "rail-optimized leaf-and-spine blueprints, routed or "
                        "bridged, from 512 to 8,192 GPUs. Rail-optimized lands "
                        "port N of every server on the same leaf. Z9664F-ON (400 "
                        "GbE) and Z9864F-ON (800 GbE) named. The twin's 2x4 "
                        "fabric is smaller and illustrative."
                    ),
                ),
            ),
            CatalogOption(
                id="bp-frontend",
                name="Built-in front-end and management blueprints",
                summary=(
                    "Designs for the converged or access fabric and for "
                    "the out-of-band management network."
                ),
                details=(
                    "An AI cluster has three networks: the GPU back end, a front "
                    "end that carries storage and user traffic, and the "
                    "out-of-band management network. Dell's spec sheet says SFM "
                    "has blueprints for all three and an integrated view of them. "
                    "For front-end fabrics it lists three-tier Clos designs (a "
                    "Clos network is the leaf-and-spine pattern, generalized), BGP "
                    "EVPN with VXLAN (a way to stretch Layer 2 segments over a "
                    "routed fabric), plain Layer 3 BGP, and Layer 2 with MC-LAG, "
                    + term(
                        "MC-LAG",
                        "a pair of leaves presenting one logical link"
                    )
                    + ", at the leaf layer only. Dell's guide walks through a "
                    "two-by-two converged example."
                ),
            ),
            CatalogOption(
                id="bp-user",
                name="User-defined blueprint",
                summary=(
                    "A built-in blueprint, edited; the original is kept."
                ),
                details=L(
                    standard=(
                        "Dell's guide says each blueprint that is modified "
                        "creates a user-defined blueprint while keeping the "
                        "original untouched, and warns that deleted originals "
                        "cannot be recovered. Front-end blueprints are edited "
                        "in the interface. GPU blueprints are exported as a "
                        "workbook with sheets for nodes, breakouts, fabrics, "
                        "networks, downlinks and the inventory of devices and "
                        "their network ports, edited, and imported; the guide "
                        "notes this needs Microsoft Excel. Dell's spec sheet "
                        "describes the purpose as design once, deploy many "
                        "times across sites or fabrics, and lists a "
                        "programmatic API for blueprint management."
                    ),
                    novice=(
                        "You can change one of Dell's designs to suit your own "
                        "site. Dell's guide says that when you do, your changed "
                        "version is saved as a new blueprint of your own and the "
                        "original is left as it was. It also warns that an "
                        "original, once deleted, cannot be got back. Designs for "
                        "the general-purpose network are changed on screen. "
                        "Designs for the GPU network are changed differently. You "
                        "save the design out as a spreadsheet workbook, with "
                        "sheets listing the switches, how their ports are split, "
                        "the networks, the connections down to the servers, and "
                        "the servers and their network ports. You edit the sheets "
                        "and load the workbook back in. The guide notes that this "
                        "needs Microsoft Excel. Dell's spec sheet sums up the "
                        "purpose as designing once and deploying many times, at "
                        "many sites or for many networks. It also lists a way for "
                        "programs to manage blueprints."
                    ),
                    expert=(
                        "Per Dell's guide, a modified blueprint becomes "
                        "user-defined and the original is kept; deleted originals "
                        "are unrecoverable. Front-end blueprints are edited in "
                        "the UI; GPU blueprints are exported as a workbook "
                        "(nodes, breakouts, fabrics, networks, downlinks, "
                        "inventory), edited in Excel and imported. Design once, "
                        "deploy many; programmatic blueprint API listed."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="intent",
        name="Declaring the fabric",
        blurb=(
            "The few fabric-wide values a person states, and the "
            "per-switch configuration the manager computes from them."
        ),
        limits="Dell publishes the fields an operator edits; it does not publish the configuration SFM generates from them",
        region_ids=["intent", "derive"],
        options=[
            CatalogOption(
                id="create-infrastructure",
                name="Create Infrastructure",
                summary=(
                    "Bind a blueprint to a named fabric and its values."
                ),
                details=L(
                    standard=(
                        "In Dell's interface a blueprint becomes a deployable "
                        "fabric through Create Infrastructure. The guide's "
                        "examples edit the fabric name, BGP autonomous system "
                        "numbers (the identity each switch routes under), a "
                        "VTEP address, NTP and DNS servers, and for GPU "
                        "blueprints switch address management, link "
                        "aggregation groups and networks. This twin calls the "
                        "result the intent and counts nine values in its "
                        "example. The word intent is this twin's, used "
                        "because the values describe a fabric and not a "
                        "device."
                    ),
                    novice=(
                        "A blueprint is a general design. To turn it into a real "
                        "network, you use a step that Dell's screens call Create "
                        "Infrastructure, where you fill in the details the design "
                        "leaves open. The examples in Dell's guide fill in the "
                        "network's name, the numbers that identify each switch to "
                        "its neighbours when they exchange routes, one particular "
                        "address, and the servers that provide the time and look "
                        "up names. For GPU networks there are a few more. This "
                        "twin calls the finished set of answers the intent, and "
                        "its example has nine of them. The word is this twin's "
                        "own choice. It is used because the answers describe a "
                        "whole network and not any one switch."
                    ),
                    expert=(
                        "Create Infrastructure turns a blueprint into a "
                        "deployable fabric. The guide's examples set fabric name, "
                        "BGP AS numbers, a VTEP address, NTP and DNS, and for GPU "
                        "blueprints switch address management, LAGs and networks. "
                        "The twin calls the result the intent (its own word) and "
                        "counts nine values."
                    ),
                ),
            ),
            CatalogOption(
                id="derived-config",
                name="Derived per-switch configuration",
                summary=(
                    "Every switch's settings computed from the intent "
                    "and the wiring plan."
                ),
                details=L(
                    standard=(
                        "The manager, not the operator, turns the intent into "
                        "configuration. In this twin a function produces 17 "
                        "lines for each spine and 14 for each leaf, 90 in "
                        "all, from nine values. Those lines are illustrative "
                        "pseudo-configuration. What Dell does state is that "
                        "for a GPU fabric SFM automatically configures "
                        "RoCEv2 (RDMA over Converged Ethernet, which lets "
                        "servers read each other's memory across the "
                        "network), the PFC watchdog (which breaks a stuck "
                        "pause on a lossless link) and dynamic load "
                        "balancing, enabled by default."
                    ),
                    novice=(
                        "The person states a few facts about the network. The "
                        "manager works out from them the detailed settings for "
                        "every switch. In this twin, a small program produces 17 "
                        "lines of settings for each spine switch and 14 for each "
                        "leaf switch, 90 lines in all, from the nine values. "
                        "Those lines are made up for illustration and are not "
                        "real switch commands. Dell does state one thing about "
                        "what is generated. For a GPU network, the manager sets "
                        "up three features on its own, switched on by default. "
                        "One is RoCEv2, which lets servers read each other's "
                        "memory directly across the network. One is the PFC "
                        "watchdog, which frees a link that has become stuck in a "
                        "paused state. The third is dynamic load balancing."
                    ),
                    expert=(
                        "The manager computes configuration from intent: here 17 "
                        "lines per spine and 14 per leaf, 90 from nine values, as "
                        "illustrative pseudo-configuration. Dell does state that "
                        "for a GPU fabric SFM configures RoCEv2, the PFC watchdog "
                        "and dynamic load balancing automatically, enabled by "
                        "default."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="discovery",
        name="Finding the switches",
        blurb=(
            "How the manager learns which switches exist, before it "
            "learns how they are cabled."
        ),
        limits="Dell's spec sheet: PowerSwitch S and Z series and the N3248TE, on Enterprise SONiC 4.3 or later",
        region_ids=["validate", "oob", *_SWITCHES],
        options=[
            CatalogOption(
                id="switch-discovery",
                name="Switch discovery and inventory",
                summary=(
                    "Find SONiC switches on the management network, or "
                    "add them by hand, and keep an inventory."
                ),
                details=L(
                    standard=(
                        "Dell's spec sheet says SFM discovers Dell "
                        "PowerSwitch S and Z series switches and the N3248TE "
                        "running SONiC version 4.3 or above, lets switches be "
                        "added manually, keeps an inventory of them, and can "
                        "launch an SSH session to one from that inventory. "
                        "It also discovers and displays end devices by "
                        "static onboarding, which means they are taken from "
                        "the blueprint's inventory sheets and not learned "
                        "from the wire. Dell announced at SC25 that SFM "
                        "would extend to Enterprise SONiC on NVIDIA "
                        "Spectrum-X Ethernet platforms."
                    ),
                    novice=(
                        "Before the manager can set up switches, it has to know "
                        "which ones exist. Dell's spec sheet says it can find "
                        "certain Dell switches on its own: the S and Z series and "
                        "one model called the N3248TE, when they run SONiC "
                        "version 4.3 or later. Switches can also be added by "
                        "hand. The manager keeps a list of them, and from that "
                        "list you can open a secure command-line session to any "
                        "one. It also shows the servers and other devices plugged "
                        "into the switches. Those are not detected over the "
                        "network. They are taken from the lists in the blueprint, "
                        "which Dell calls static onboarding. At the SC25 "
                        "conference Dell announced that the manager would be "
                        "extended to cover Enterprise SONiC running on NVIDIA's "
                        "Spectrum-X Ethernet switches."
                    ),
                    expert=(
                        "Per the spec sheet: discovers PowerSwitch S and Z series "
                        "and the N3248TE on SONiC 4.3 or above, allows manual "
                        "addition, keeps an inventory and launches SSH from it. "
                        "End devices appear by static onboarding from the "
                        "blueprint's inventory sheets. SC25: extension to "
                        "Enterprise SONiC on NVIDIA Spectrum-X announced."
                    ),
                ),
            ),
            CatalogOption(
                id="ztp",
                name="Zero-touch provisioning",
                summary=(
                    "A factory-fresh switch fetches its software and "
                    "first settings from the network."
                ),
                details=L(
                    standard=(
                        "Zero-touch provisioning (ZTP) is the general "
                        "technique by which a new switch, on first power-up, "
                        "asks the management network where to find its "
                        "operating-system image and an initial configuration. "
                        "Dell's spec sheet lists it under fabric discovery "
                        "and validation. Dell's public pages do not describe "
                        "SFM's ZTP sequence step by step, so this twin shows "
                        "discovery as one step and does not model the image "
                        "download. The DellPowerSwitchE3200 twin follows one "
                        "switch through ONIE, the installer that loads a "
                        "network operating system in the first place."
                    ),
                    novice=(
                        "A brand-new switch arrives with nothing set up. "
                        "Zero-touch provisioning, or ZTP, is the general way of "
                        "dealing with that without anyone typing at it. When the "
                        "switch is first powered on, it asks the management "
                        "network where to find its operating system and its first "
                        "settings, and fetches them. Dell's spec sheet lists the "
                        "feature. Dell's public pages do not describe, step by "
                        "step, how the manager carries it out. So this twin shows "
                        "finding the switches as a single step and does not show "
                        "the download. The DellPowerSwitchE3200 twin follows one "
                        "switch through ONIE, the small installer program that "
                        "puts a network operating system on a switch in the first "
                        "place."
                    ),
                    expert=(
                        "ZTP: a new switch asks the management network for its OS "
                        "image and initial configuration on first power-up. "
                        "Listed on Dell's spec sheet; SFM's sequence is not "
                        "publicly described, so the twin shows discovery as one "
                        "step with no image download. See DellPowerSwitchE3200 "
                        "for ONIE."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="validation",
        name="Cabling validation",
        blurb=(
            "The check between the plan and the push: is every cable "
            "where the blueprint says it is?"
        ),
        limits="Dell names the feature and not the mechanism; the neighbour-table reading and the deploy gate are this twin's reading",
        region_ids=["validate", "blueprint-user", "oob"],
        options=[
            CatalogOption(
                id="cabling-validation",
                name="Network cabling validation",
                summary=(
                    "Compare what each port is actually connected to "
                    "with the blueprint's wiring plan."
                ),
                details=L(
                    standard=(
                        "Dell's spec sheet lists fabric discovery and connectivity "
                        "validation within a given fabric based on blueprints, and "
                        "network cabling validation. Dell's guide puts a Validate "
                        "step before Deploy. The usual way to learn a port's "
                        "neighbour is LLDP, "
                        + term(
                            "LLDP",
                            "the Link Layer Discovery Protocol, in which every "
                            "switch announces its name and port on every link"
                        )
                        + ". This twin assumes that mechanism and models a hard "
                        "gate: nothing is pushed while any link mismatches or the "
                        "reading is out of date. Whether SFM blocks or only warns "
                        "is not stated in the pages this twin could open."
                    ),
                    novice=(
                        "This check answers one question: is every cable plugged "
                        "in where the design says it should be? Dell's spec sheet "
                        "lists the feature, and Dell's guide puts a Validate step "
                        "before the Deploy step. The usual way to find out what "
                        "is on the other end of a cable is a method called LLDP, "
                        "in which every switch announces its own name and port "
                        "number on every cable it has. This twin assumes that is "
                        "the method used. It also makes the check a hard stop. "
                        "Nothing is sent to the switches while any cable is in "
                        "the wrong place, or while the information about the "
                        "cables is out of date. Whether Dell's product actually "
                        "refuses to continue, or only gives a warning, is not "
                        "stated in the pages this twin was able to open."
                    ),
                    expert=(
                        "The spec sheet lists blueprint-based fabric discovery, "
                        "connectivity validation and cabling validation; the "
                        "guide places Validate before Deploy. The twin assumes "
                        "LLDP and models a hard gate: no push on any mismatch or "
                        "stale reading. Whether SFM blocks or warns is not stated "
                        "in the pages opened."
                    ),
                ),
            ),
            CatalogOption(
                id="trust-the-cabling",
                name="Deploy and find out",
                summary=(
                    "The alternative: push the configuration and "
                    "discover miswires from their symptoms."
                ),
                details=L(
                    standard=(
                        "Without a check, a miscabled link shows up later "
                        "and indirectly. If each link has its own addresses, "
                        "the routing session on a miswired link fails and "
                        "somebody traces it. If sessions are formed with "
                        "whoever is on the cable, as in this twin's derived "
                        "configuration, the session comes up and nothing "
                        "looks wrong: in the trace's example two racks would "
                        "each depend on a single spine until the day it "
                        "failed. The engine runs that counterfactual in its "
                        "tests and counts two miscabled links carrying "
                        "traffic."
                    ),
                    novice=(
                        "If nobody checks the cables, a cable in the wrong place "
                        "is found out later and in a roundabout way. There are "
                        "two cases. If every connection has its own addresses, "
                        "the two switches on a wrongly placed cable fail to set "
                        "up their exchange of routes, and someone tracks down "
                        "why. But if each switch is set to pair up with whatever "
                        "is on the other end of the cable, as in this twin's "
                        "generated settings, the pairing succeeds and nothing "
                        "looks wrong. In the trace's example, two racks would "
                        "each depend on a single spine switch, and nobody would "
                        "know until the day that switch failed. The engine's "
                        "tests run that what-if and count two wrongly placed "
                        "cables carrying traffic."
                    ),
                    expert=(
                        "Unchecked, a miswire surfaces late and indirectly. With "
                        "per-link addressing the session fails and gets traced; "
                        "with sessions formed to whoever is on the cable, as "
                        "here, it comes up clean and two racks each depend on one "
                        "spine. The engine's tests run that counterfactual: two "
                        "miscabled links carrying traffic."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="deployment",
        name="Deployment",
        blurb=(
            "Sending each switch the configuration derived for it, over "
            "the management network."
        ),
        limits="Dell's guide: the deploy window shows progress and status; per-switch timings are not published",
        region_ids=["deploy", "oob", *_SWITCHES],
        options=[
            CatalogOption(
                id="edit-and-deploy",
                name="Edit & Deploy",
                summary=(
                    "Push a validated infrastructure to its switches."
                ),
                details=L(
                    standard=(
                        "Dell's guide: select the infrastructure, choose "
                        "Edit & Deploy, then Deploy, and the same window "
                        "displays progress and status. Dell's May 2025 blog "
                        "calls this plug-and-play automation and a "
                        "cornerstone of the Dell AI Factory offering. In "
                        "this twin the push writes exactly the derived "
                        "lines, so lines pushed equals lines derived on "
                        "every switch and no switch carries a hand-typed "
                        "line. The twelve minutes shown are illustrative."
                    ),
                    novice=(
                        "This is the step that sends the settings to the "
                        "switches. Dell's guide gives the sequence: select the "
                        "network you created, choose Edit & Deploy, then Deploy, "
                        "and the same window shows progress and status. A Dell "
                        "blog from May 2025 calls this plug-and-play automation "
                        "and a cornerstone of what Dell sells as its AI Factory. "
                        "In this twin, what is sent is exactly the set of lines "
                        "the manager worked out. On every switch the count of "
                        "lines sent equals the count of lines worked out, and no "
                        "switch holds a line that someone typed by hand. The "
                        "twelve minutes shown is an example."
                    ),
                    expert=(
                        "Guide: select the infrastructure, Edit & Deploy, Deploy, "
                        "with progress in the same window. Dell's May 2025 blog "
                        "calls it plug-and-play automation. In the twin, lines "
                        "pushed equals lines derived on every switch and none is "
                        "hand-typed. Twelve minutes is illustrative."
                    ),
                ),
            ),
            CatalogOption(
                id="rest-api",
                name="The same steps through the REST API",
                summary=(
                    "Every function scriptable, including blueprints."
                ),
                details=L(
                    standard=(
                        "Dell's spec sheet says SFM offers a REST API for "
                        "all functionalities, which customers can use to "
                        "integrate fabric-level operations by scripting, "
                        "and a programmatic API for blueprint management. "
                        "That is how a deployment pipeline, or a tool such "
                        "as the one the DellAutomationStudio spec "
                        "describes, would drive the same blueprint, "
                        "validate and deploy sequence without the interface."
                    ),
                    novice=(
                        "Everything the manager can do on screen, another program "
                        "can ask it to do. Dell's spec sheet says it offers a "
                        "REST API, a standard way for programs to send requests "
                        "to one another, covering all of its functions, plus one "
                        "for managing blueprints. Customers can use it to write "
                        "scripts that carry out operations on a whole network. An "
                        "automated system for releasing changes could then run "
                        "the same sequence of blueprint, check and deploy without "
                        "anyone using the screens. So could a tool like the one "
                        "described in this repo's DellAutomationStudio spec."
                    ),
                    expert=(
                        "REST API for all functions and a programmatic blueprint "
                        "API, per the spec sheet: how a pipeline, or a tool like "
                        "the DellAutomationStudio spec's, drives blueprint, "
                        "validate and deploy without the UI."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="lifecycle",
        name="Lifecycle",
        blurb=(
            "Keeping a running fabric on one software version and "
            "recovering from a failed switch."
        ),
        limits="Features as listed on Dell's spec sheet; this twin's trace ends before any of them runs",
        region_ids=["monitor", *_SWITCHES],
        options=[
            CatalogOption(
                id="image-management",
                name="SONiC image upgrades with rollback",
                summary=(
                    "Upgrade or downgrade one switch, a batch or the "
                    "whole fabric."
                ),
                details=L(
                    standard=(
                        "Dell's spec sheet lists uniform network-operating-"
                        "system version maintenance, upgrade and downgrade "
                        "of SONiC images on one switch, several in a batch, "
                        "or an entire fabric, automatic rollback on failure, "
                        "and a maintenance mode that routes traffic around "
                        "a switch to reduce downtime. The "
                        "DellOpenManageEnterprise twin shows the same idea "
                        "for server firmware: a declared version, drift "
                        "measured against it, and a planned window."
                    ),
                    novice=(
                        "Switches run an operating system, and a network works "
                        "best when every switch runs the same version of it. "
                        "Dell's spec sheet lists the tools for that. The manager "
                        "can keep one version across the whole network. It can "
                        "move to a newer or older version on one switch, on a "
                        "group, or on all of them. If an update fails it goes "
                        "back to the previous version on its own. It also has a "
                        "maintenance mode that steers traffic around a switch "
                        "while it is being worked on, so less is interrupted. The "
                        "DellOpenManageEnterprise twin shows the same idea "
                        "applied to the built-in software of servers: a chosen "
                        "version, a measure of how far each machine has strayed "
                        "from it, and a planned time to put that right."
                    ),
                    expert=(
                        "Per the spec sheet: uniform NOS version, SONiC upgrade "
                        "and downgrade per switch, batch or fabric, automatic "
                        "rollback on failure, and a maintenance mode that routes "
                        "around a switch. The server-firmware analogue is "
                        "DellOpenManageEnterprise."
                    ),
                ),
            ),
            CatalogOption(
                id="switch-replacement",
                name="Faulty-switch replacement and fabric backup",
                summary=(
                    "Restore a dead switch's configuration onto its "
                    "replacement; snapshot the whole fabric."
                ),
                details=L(
                    standard=(
                        "Dell's spec sheet says SFM can replace a faulty "
                        "switch by restoring the old switch's configuration "
                        "onto the new unit automatically, and back up and "
                        "restore an entire fabric snapshot in one click. "
                        "Both follow from keeping the intent: a manager "
                        "that derived a switch's configuration can produce "
                        "it again for the unit that takes its place."
                    ),
                    novice=(
                        "When a switch breaks, its replacement has to be given "
                        "the same settings the old one had. Dell's spec sheet "
                        "says the manager does this automatically, putting the "
                        "old switch's settings onto the new one. It also says the "
                        "manager can save a copy of an entire network's settings, "
                        "and restore it, with one click. Both abilities come from "
                        "the same source. The manager kept the original "
                        "description of the network. Having worked out a switch's "
                        "settings from that description once, it can work them "
                        "out again for whatever unit takes that switch's place."
                    ),
                    expert=(
                        "Restores a faulty switch's configuration onto its "
                        "replacement automatically, and backs up or restores a "
                        "whole-fabric snapshot in one click. Both follow from "
                        "keeping the intent."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="monitoring",
        name="Monitoring",
        blurb=(
            "Watching the fabric after it is built, from beside it."
        ),
        limits="Dell describes telemetry and analytics in general terms; no metric list is reproduced here",
        region_ids=["monitor", "oob"],
        options=[
            CatalogOption(
                id="telemetry",
                name="Telemetry and analytics",
                summary=(
                    "Health and performance data collected from the "
                    "switches over the management network."
                ),
                details=L(
                    standard=(
                        "Dell's spec sheet describes monitoring, telemetry "
                        "and analytics and an integrated view of the "
                        "back-end, front-end and management fabrics. The "
                        "data comes to the manager over the out-of-band "
                        "network; the fabric's own traffic does not. The "
                        "DellPowerSwitchSN6000 twin shows what such "
                        "telemetry has to catch on an AI fabric, including "
                        "a link that reports up and is quietly corrupting "
                        "frames."
                    ),
                    novice=(
                        "The manager collects readings from the switches about "
                        "their health and how well they are performing. Dell's "
                        "spec sheet describes this, along with a single view "
                        "covering all three networks in an AI installation. The "
                        "readings travel to the manager over the separate "
                        "management network. The traffic the switches carry for "
                        "their users never goes to the manager. The "
                        "DellPowerSwitchSN6000 twin shows what readings like "
                        "these need to catch on an AI network. One example is a "
                        "connection that reports itself as working while it is "
                        "quietly damaging the data passing through it."
                    ),
                    expert=(
                        "Monitoring, telemetry and analytics with an integrated "
                        "view of back-end, front-end and management fabrics, "
                        "collected over OOB; fabric traffic never reaches the "
                        "manager. See DellPowerSwitchSN6000 for what it must "
                        "catch, including a link that is up and corrupting "
                        "frames."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="integrations",
        name="AI Factory and OpenManage Enterprise",
        blurb=(
            "What Dell announced at SC25 for tying the fabric to the "
            "servers and storage it connects."
        ),
        limits="Announced November 2025 for global availability in 1H 2026; the mechanisms are unpublished and not modelled",
        region_ids=["integrations", *_RACKS],
        options=[
            CatalogOption(
                id="ai-factory-blueprints",
                name="Dell AI Factory integration",
                summary=(
                    "Automated blueprints for the fabrics of a Dell AI "
                    "Factory, with PowerScale deployment support."
                ),
                details=(
                    "Dell's November 17, 2025 release says SmartFabric "
                    "Manager now includes Dell AI Factory integration, "
                    "with automated blueprints for faster, error-free "
                    "setup, and new automated deployment support for "
                    "Dell PowerScale storage. Those are Dell's words "
                    "and Dell's claims. The release gave global "
                    "availability as the first half of 2026."
                ),
            ),
            CatalogOption(
                id="ome-integration",
                name="OpenManage Enterprise integration",
                summary=(
                    "A rack-scale link to the server console, for one "
                    "view from GPU servers to fabric."
                ),
                details=L(
                    standard=(
                        "The same release describes rack-scale integration "
                        "with OpenManage Enterprise (OME), offering "
                        "end-to-end visibility across the GPU "
                        "infrastructure and faster troubleshooting. OME is "
                        "the console that manages PowerEdge servers through "
                        "their iDRACs; the DellOpenManageEnterprise twin "
                        "follows one firmware baseline through it. Dell has "
                        "not published which system holds which inventory "
                        "or how the two are joined, so this twin draws the "
                        "block and lights it on no step."
                    ),
                    novice=(
                        "OpenManage Enterprise, or OME, is Dell's program for "
                        "managing servers. It works through the small management "
                        "computer built into each server, called an iDRAC. The "
                        "DellOpenManageEnterprise twin follows that program "
                        "through one job. Dell's November 2025 release describes "
                        "a connection between it and SmartFabric Manager at the "
                        "scale of a whole rack. The aim is a single view that "
                        "runs from the GPU servers through to the network, and "
                        "quicker fault-finding. Dell has not published which of "
                        "the two programs holds which list of equipment, or how "
                        "the two are joined together. So this twin draws the "
                        "block and never lights it up."
                    ),
                    expert=(
                        "Rack-scale integration with OpenManage Enterprise for "
                        "end-to-end visibility and faster troubleshooting, per "
                        "the same release. Which system holds which inventory and "
                        "how they join is unpublished, so the block is drawn and "
                        "lit on no step."
                    ),
                ),
            ),
        ],
    ),
]
