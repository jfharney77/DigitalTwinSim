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
                details=(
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
            ),
            CatalogOption(
                id="cli-per-switch",
                name="One switch at a time, at its command line",
                summary=(
                    "The arrangement a fabric manager replaces: sign in "
                    "to each switch and type its configuration."
                ),
                details=(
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
                details=(
                    "Dell's guide lists a standalone blueprint (one "
                    "switch, up to 64 GPUs, eight per PowerEdge XE9680), "
                    "a pure-rail blueprint for 64 to 128 GPUs, and six "
                    "rail-optimized leaf-and-spine blueprints, routed or "
                    "bridged, from 512 to 8,192 GPUs. Rail-optimized "
                    "means the Nth network port of every server lands on "
                    "the same leaf, so GPUs that talk most are one hop "
                    "apart. The guide names the PowerSwitch Z9664F-ON "
                    "(400 GbE) and Z9864F-ON (800 GbE) for these fabrics. "
                    "This twin's two-spine, four-leaf fabric is smaller "
                    "than any of them and is illustrative."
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
                    "An AI cluster has three networks: the GPU back end, "
                    "a front end that carries storage and user traffic, "
                    "and the out-of-band management network. Dell's spec "
                    "sheet says SFM has blueprints for all three and an "
                    "integrated view of them. For front-end fabrics it "
                    "lists three-tier Clos designs (a Clos network is the "
                    "leaf-and-spine pattern, generalized), BGP EVPN with "
                    "VXLAN (a way to stretch Layer 2 segments over a "
                    "routed fabric), plain Layer 3 BGP, and Layer 2 with "
                    "MC-LAG, a pair of leaves presenting one logical "
                    "link, at the leaf layer only. Dell's guide walks "
                    "through a two-by-two converged example."
                ),
            ),
            CatalogOption(
                id="bp-user",
                name="User-defined blueprint",
                summary=(
                    "A built-in blueprint, edited; the original is kept."
                ),
                details=(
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
                details=(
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
            ),
            CatalogOption(
                id="derived-config",
                name="Derived per-switch configuration",
                summary=(
                    "Every switch's settings computed from the intent "
                    "and the wiring plan."
                ),
                details=(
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
                details=(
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
            ),
            CatalogOption(
                id="ztp",
                name="Zero-touch provisioning",
                summary=(
                    "A factory-fresh switch fetches its software and "
                    "first settings from the network."
                ),
                details=(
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
                details=(
                    "Dell's spec sheet lists fabric discovery and "
                    "connectivity validation within a given fabric based "
                    "on blueprints, and network cabling validation. "
                    "Dell's guide puts a Validate step before "
                    "Deploy. The usual way to learn a port's neighbour "
                    "is LLDP, the Link Layer Discovery Protocol, in "
                    "which every switch announces its name and port on "
                    "every link. This twin assumes that mechanism and "
                    "models a hard gate: nothing is pushed while any "
                    "link mismatches or the reading is out of date. "
                    "Whether SFM blocks or only warns is not stated in "
                    "the pages this twin could open."
                ),
            ),
            CatalogOption(
                id="trust-the-cabling",
                name="Deploy and find out",
                summary=(
                    "The alternative: push the configuration and "
                    "discover miswires from their symptoms."
                ),
                details=(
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
                details=(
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
            ),
            CatalogOption(
                id="rest-api",
                name="The same steps through the REST API",
                summary=(
                    "Every function scriptable, including blueprints."
                ),
                details=(
                    "Dell's spec sheet says SFM offers a REST API for "
                    "all functionalities, which customers can use to "
                    "integrate fabric-level operations by scripting, "
                    "and a programmatic API for blueprint management. "
                    "That is how a deployment pipeline, or a tool such "
                    "as the one the DellAutomationStudio spec "
                    "describes, would drive the same blueprint, "
                    "validate and deploy sequence without the interface."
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
                details=(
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
            ),
            CatalogOption(
                id="switch-replacement",
                name="Faulty-switch replacement and fabric backup",
                summary=(
                    "Restore a dead switch's configuration onto its "
                    "replacement; snapshot the whole fabric."
                ),
                details=(
                    "Dell's spec sheet says SFM can replace a faulty "
                    "switch by restoring the old switch's configuration "
                    "onto the new unit automatically, and back up and "
                    "restore an entire fabric snapshot in one click. "
                    "Both follow from keeping the intent: a manager "
                    "that derived a switch's configuration can produce "
                    "it again for the unit that takes its place."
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
                details=(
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
                details=(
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
            ),
        ],
    ),
]
