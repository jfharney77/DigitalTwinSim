"""Catalog for the MX7000 narrative twin: backend data, not frontend code.

Ten categories, ordered so the things a slot profile touches come after the
hardware they sit on. Every ``region_ids`` entry must resolve against
anatomy.py (enforced in tests/test_catalog.py). Model names and the
behaviour of profiles are Dell's; anything this twin infers is said to be
its reading. Figures not given here are deliberately left out: Dell's own
PDFs refused automated fetches when this twin was built, so the copy stays
with what the reachable sources state.
"""

from __future__ import annotations

from twinkit.glossary import term
from .models import CatalogCategory, CatalogOption
from .leveling import L

_SLEDS = [f"sled-s{i}" for i in (1, 2, 3, 4)]
_MEZZ = [f"mezz-s{i}" for i in (1, 2, 3, 4)]
_PROFILES = [f"profile-s{i}" for i in (1, 2, 3, 4)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="chassis",
        name="Chassis",
        blurb=(
            "One 7U enclosure with eight bays at the front and the fabrics, "
            "fans and management at the rear. It is bought once and "
            "outlives several generations of sled."
        ),
        limits="Eight single-width bays, or four double-width; six I/O module slots; two management modules",
        region_ids=["main-db", "fans", "psus"],
        options=[
            CatalogOption(
                id="mx7000",
                name="PowerEdge MX7000 chassis",
                summary=(
                    "7U, eight sled bays, nine fans, up to six power "
                    "supplies, and no midplane between sleds and Ethernet "
                    "I/O modules."
                ),
                details=(
                    L(
                        standard=(
                            "The chassis is mostly structure, power and air. Sleds "
                            "stand vertically at the front; I/O modules lie "
                            "horizontally at the rear; power supplies load from the "
                            "front. Dell launched it in August 2018 with worldwide "
                            "availability on September 12, 2018, and described it as "
                            "designed to carry several generations of processor and "
                            "network technology. That is Dell's claim, and the basis "
                            "for it is the missing midplane: with nothing fixed "
                            "between a sled's Ethernet cards and the I/O modules, a "
                            "faster fabric needs new cards and new modules but not a "
                            "new chassis. Three Intel sled generations (MX740c, "
                            "MX750c, MX760c) have since shipped for the same bays."
                        ),
                        novice=(
                            "The chassis is a metal enclosure, and most of what it provides "
                            "is a frame, electricity and moving air. The servers, called "
                            "sleds, stand upright at the front. The networking units, "
                            "called I/O modules, lie flat at the back. The power supplies "
                            "slide in from the front. Dell launched it in August 2018 and "
                            "it went on sale worldwide on September 12, 2018. Dell "
                            "described it as designed to carry several generations of "
                            "processor and network technology. That is Dell's claim. The "
                            "reason behind it is something the chassis leaves out. Most "
                            "enclosures of this kind have a circuit board in the middle, "
                            "called a midplane, that joins the servers to the networking "
                            "units, and that board fixes how fast the connections can be. "
                            "Here a sled's Ethernet cards plug straight into the I/O "
                            "modules. A faster network then needs new cards and new "
                            "modules, but the chassis stays. Three generations of Intel "
                            "sled, the MX740c, MX750c and MX760c, have since shipped for "
                            "the same bays."
                        ),
                        expert=(
                            "Structure, power and air: vertical sleds in front, horizontal "
                            "I/O modules at the rear, front-loading supplies. Launched "
                            "August 2018, available worldwide September 12, 2018. Dell's "
                            "multi-generation claim rests on the absent midplane: a faster "
                            "fabric means new mezzanine cards and modules, not a new "
                            "chassis. MX740c, MX750c and MX760c have shipped for the same "
                            "bays."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="compute-sled",
        name="Compute sleds",
        blurb=(
            (
                "A sled is "
                + term("sled", "a complete server on a tray")
                + ". It brings processors, memory, drives and its own iDRAC, "
                "and borrows power, cooling and switching from the chassis."
            )
        ),
        limits="Single-width sleds take one bay; the four-socket sled takes two",
        region_ids=_SLEDS,
        options=[
            CatalogOption(
                id="mx760c",
                name="PowerEdge MX760c",
                summary="The current two-socket, single-width sled, and the one the trace assumes.",
                details=(
                    L(
                        standard=(
                            "A two-socket Intel Xeon Scalable sled for one bay, the "
                            "third generation of the single-width design. It is the "
                            "sled the trace's four lanes stand for, though nothing "
                            "in the replacement story depends on the model. What "
                            "matters is that the replacement is the same model with "
                            "the same mezzanine cards as the sled it replaces. That "
                            "like-for-like assumption is this twin's; it does not "
                            "claim a profile captured on one model applies cleanly "
                            "to another."
                        ),
                        novice=(
                            "This sled is a server with two Intel Xeon Scalable processors "
                            "that fills one bay. It is the third generation of the one-bay "
                            "design. The four lanes in the trace stand for sleds of this "
                            "kind, though the story of replacing a sled does not depend on "
                            "which model it is. What does matter is that the new sled is "
                            "the same model as the one it replaces, with the same adapter "
                            "cards (mezzanine cards) at the back. This twin assumes that "
                            "like-for-like swap. It does not claim that a profile, the "
                            "saved configuration, captured on one model would apply cleanly "
                            "to a different one."
                        ),
                        expert=(
                            "Two-socket Xeon Scalable, single-width, third generation. The "
                            "trace's four lanes stand for it, but the replacement story "
                            "needs only a like-for-like sled with the same mezzanine cards. "
                            "That assumption is this twin's; cross-model profile "
                            "deployment is not claimed."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="mx740c-750c",
                name="PowerEdge MX740c and MX750c",
                summary="The two earlier two-socket sleds, for the same bays.",
                details=(
                    "The MX740c was the launch sled: two Xeon Scalable "
                    "processors, 24 memory slots, two network mezzanine "
                    "positions, one storage mezzanine position and six "
                    "front drive bays, by the launch coverage. The MX750c "
                    "followed with the next Xeon generation. Chassis bought "
                    "in 2018 for MX740c sleds take the later sleds, which is "
                    "the practical meaning of Dell's multi-generation claim."
                ),
            ),
            CatalogOption(
                id="mx840c",
                name="PowerEdge MX840c",
                summary="A four-socket, double-width sled that occupies two bays.",
                details=(
                    "Four Xeon Scalable processors, 48 memory slots, four "
                    "network mezzanine positions, two storage mezzanine "
                    "positions and eight drive bays, by the launch "
                    "coverage. It takes two adjacent bays, so a chassis "
                    "holds four. It is the sled for large single-instance "
                    "databases, and it appears in this twin's third use "
                    "case as the example where the slot's profile is not "
                    "the whole of the server's state."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="mezzanine",
        name="Mezzanine cards",
        blurb=(
            "The adapter cards at the back of each sled. They are the "
            "sled's half of every fabric connection, and the parts whose "
            "factory addresses a profile overrides."
        ),
        limits="Per single-width sled: one card each for Fabrics A and B, one mini-mezzanine for Fabric C",
        region_ids=_MEZZ,
        options=[
            CatalogOption(
                id="mezz-ethernet",
                name="Ethernet mezzanine card (Fabric A or B)",
                summary="Two or four 25 GbE ports that plug directly into the Fabric A or B modules.",
                details=(
                    L(
                        standard=(
                            "The network mezzanine card carries the connector that "
                            "meets the I/O module at a right angle. Each of its "
                            "ports has a MAC address set at the factory. When a "
                            "profile with virtual identities is deployed, the sled "
                            "presents the profile's MAC addresses in their place. "
                            "A dual-port card gives one port to each of the two "
                            "modules of its fabric. The trace uses one dual-port "
                            "card on Fabric A per sled."
                        ),
                        novice=(
                            (
                                "A mezzanine card is "
                                + term("mezzanine card", "a small adapter card at the back of a sled")
                                + ". The network one carries the connector that meets the I/O "
                                "module, the chassis's networking unit, at a right angle. "
                                "Each network port on the card has a MAC address, the "
                                "hardware address a network uses to tell one machine from "
                                "another, and the factory sets it. A profile is the "
                                "configuration the chassis keeps for a slot. When a profile "
                                "that includes virtual identities, meaning addresses chosen "
                                "by the administrator, is deployed, the sled shows the "
                                "network the profile's MAC addresses and hides the factory "
                                "ones. A card with two ports sends one port to each of the "
                                "two modules of its fabric, so there is a spare path. The "
                                "trace uses one two-port card on Fabric A in each sled."
                            )
                        ),
                        expert=(
                            "Carries the orthogonal connector to the I/O module. Factory "
                            "MACs per port are overridden by the profile's virtual MACs on "
                            "deployment. A dual-port card lands one port on each module of "
                            "its fabric. The trace uses one dual-port Fabric A card per "
                            "sled."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="mezz-fc",
                name="Fibre Channel mini-mezzanine card (Fabric C)",
                summary="A host bus adapter for Fabric C, used with the Fibre Channel switch modules.",
                details=(
                    L(
                        standard=(
                            "The mini-mezzanine position takes a Fibre Channel host "
                            "bus adapter (HBA) or a SAS controller; Fabric C does "
                            "not carry Ethernet. Each Fibre Channel port has a "
                            "WWPN (World Wide Port Name), and storage arrays admit "
                            "hosts by it. With a profile deployed, the ports "
                            "present the slot's virtual WWPNs. The trace uses one "
                            "dual-port card per sled and boots each sled from the "
                            "array."
                        ),
                        novice=(
                            (
                                "The smallest card position on a sled, the mini-mezzanine, "
                                "holds a storage adapter. It can be a Fibre Channel host bus "
                                "adapter, or HBA, which connects the sled to a storage "
                                "network, or a SAS controller, which connects it to drives. "
                                "Fabric C, the set of connections this card uses, does not "
                                "carry Ethernet. Every Fibre Channel port has a WWPN, "
                                + term("WWPN", "a World Wide Port Name, which is its unique address")
                                + ". A storage array decides which servers may use it by "
                                "checking that name. When a profile is deployed, the ports "
                                "show the virtual WWPNs that belong to the slot. The trace "
                                "uses one two-port card in each sled, and each sled starts up "
                                "from a volume on the array."
                            )
                        ),
                        expert=(
                            "Takes a Fibre Channel HBA or a SAS controller; Fabric C "
                            "carries no Ethernet. Arrays admit hosts by WWPN, and with a "
                            "profile deployed the ports present the slot's virtual WWPNs. "
                            "The trace uses one dual-port card per sled, booting from the "
                            "array."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="mezz-sas",
                name="SAS mini-mezzanine card (Fabric C)",
                summary="A SAS controller or HBA for reaching storage sleds in the same chassis.",
                details=(
                    "With SAS switch modules in Fabric C, a sled's SAS "
                    "mini-mezzanine card reaches the drives of an MX5016s "
                    "storage sled elsewhere in the chassis. Drive "
                    "assignments are made in OME-Modular. This is the "
                    "composable-storage side of the chassis, which the "
                    "PhysicsMX7000 app models as a storage sled whose "
                    "drives follow their owner."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="ethernet-iom",
        name="Ethernet I/O modules (Fabrics A and B)",
        blurb=(
            "The switches at the rear that the sleds' Ethernet cards plug "
            "into. Two per fabric, for redundancy."
        ),
        limits="Slots A1, A2, B1, B2; Fabric B is populated only when more ports are needed",
        region_ids=["iom-a1", "iom-a2", "iom-b1", "iom-b2"],
        options=[
            CatalogOption(
                id="mx9116n",
                name="MX9116n Fabric Switching Engine",
                summary="A full switch that can also serve the sleds of other chassis.",
                details=(
                    L(
                        standard=(
                            "The Fabric Switching Engine (FSE) is a 25 GbE switch "
                            "for the sleds in its own chassis with extra ports for "
                            "Fabric Expander Modules in others. Run in SmartFabric "
                            "mode, a pair is configured from OME-Modular as one "
                            "fabric: uplinks and VLANs are declared once, and the "
                            "VLANs named in a server template are applied to the "
                            "server-facing ports when the template is deployed. "
                            "Dell's spec sheet lists that integration. The exact "
                            "moment the ports are programmed during a slot-profile "
                            "redeployment is not something this twin found "
                            "published; it shows the ports unchanged, as its "
                            "reading."
                        ),
                        novice=(
                            "The Fabric Switching Engine, or FSE, is a network switch that "
                            "fits in the back of the chassis. It connects the sleds in its "
                            "own chassis at 25 gigabits per second, and it has extra ports "
                            "that reach expander modules in other chassis. It can run in a "
                            "mode called SmartFabric. In that mode two of these switches "
                            "are set up as one network from OME-Modular, the chassis's "
                            "management console. The outgoing links and the VLANs, which "
                            "are separate virtual networks sharing the same cables, are "
                            "declared once. A server template, the saved configuration for "
                            "a kind of server, names the VLANs it needs, and those are "
                            "applied to the ports facing the server when the template is "
                            "deployed. Dell's spec sheet lists that link between the two. "
                            "What this twin did not find published is the exact moment "
                            "those ports are set while a slot's profile is being "
                            "redeployed. It shows the ports unchanged, and that is its own "
                            "reading."
                        ),
                        expert=(
                            "A 25 GbE switch for its chassis with extra ports for Fabric "
                            "Expander Modules elsewhere. In SmartFabric mode a pair is one "
                            "fabric configured from OME-Modular; template VLANs are applied "
                            "to server-facing ports on deployment (Dell's spec sheet). "
                            "When ports are programmed during a slot-profile redeployment "
                            "is unpublished; the twin shows them unchanged, as its reading."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="mx7116n",
                name="MX7116n Fabric Expander Module",
                summary="Not a switch: it carries its chassis's sled ports to an MX9116n elsewhere.",
                details=(
                    L(
                        standard=(
                            "The Fabric Expander Module (FEM) has no switching "
                            "function and no operating system to maintain. It "
                            "gathers the sled-facing ports of its chassis onto "
                            "cables to a Fabric Switching Engine in another "
                            "chassis, so one pair of switches serves several "
                            "chassis. Dell calls the arrangement a Scalable "
                            "Fabric and documents it for up to ten chassis."
                        ),
                        novice=(
                            "The Fabric Expander Module, or FEM, is not a switch. It makes "
                            "no decisions about where traffic goes and has no operating "
                            "system to keep up to date. It simply gathers the network ports "
                            "facing the sleds in its chassis and carries them over cables "
                            "to a Fabric Switching Engine, a real switch, in another "
                            "chassis. That way one pair of switches can serve several "
                            "chassis. Dell calls this arrangement a Scalable Fabric and "
                            "documents it for up to ten chassis."
                        ),
                        expert=(
                            "No switching and no OS. It carries its chassis's sled-facing "
                            "ports to an FSE in another chassis, so one switch pair serves "
                            "several chassis: Dell's Scalable Fabric, documented to ten "
                            "chassis."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="mx5108n",
                name="MX5108n Ethernet switch",
                summary="A smaller switch for a single chassis.",
                details=(
                    "A switch with eight sled-facing ports and a handful "
                    "of uplinks, for deployments of one chassis that will "
                    "not grow into a Scalable Fabric. It can also run in "
                    "SmartFabric mode."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage-iom",
        name="Storage I/O modules (Fabric C)",
        blurb=(
            "The storage fabric's two module slots. Unlike Fabrics A and B, "
            "this fabric reaches the sleds across the main distribution "
            "board."
        ),
        limits="Slots C1 and C2; Fibre Channel or SAS, not Ethernet",
        region_ids=["iom-c1", "iom-c2", "main-db"],
        options=[
            CatalogOption(
                id="mxg610s",
                name="MXG610s Fibre Channel switch",
                summary="Connects the sleds to external Fibre Channel storage; the trace's choice.",
                details=(
                    L(
                        standard=(
                            "A Fibre Channel switch module that joins the sleds' "
                            "Fabric C adapters to a SAN outside the chassis. The "
                            "Connectrix twin in this repo covers what a Fibre "
                            "Channel fabric enforces: a port must log in before it "
                            "can speak, and may speak only to what it was zoned "
                            "with. That is why the WWPN matters so much to a "
                            "replacement sled. Zoning and the array's access list "
                            "are written against WWPNs, by other teams, and a "
                            "sled that arrives with the slot's WWPNs needs neither "
                            "changed."
                        ),
                        novice=(
                            "This is a switch for Fibre Channel, a kind of network used "
                            "only for storage. It connects the storage adapters in the "
                            "sleds to a SAN, a storage network outside the chassis. The "
                            "Connectrix twin in this collection explains the rules of such "
                            "a network: a port has to log in before it can speak, and it "
                            "may speak only to the devices it has been grouped with, which "
                            "is called zoning. That is why a replacement sled's WWPN, the "
                            "unique name of each of its storage ports, matters so much. The "
                            "zoning and the storage array's list of permitted servers are "
                            "both written using WWPNs, and other teams write them. A sled "
                            "that arrives showing the slot's WWPNs needs neither one "
                            "changed."
                        ),
                        expert=(
                            "A Fibre Channel switch joining Fabric C adapters to an "
                            "external SAN. Login before speech and zoning (see the "
                            "Connectrix twin) are why WWPNs matter: zoning and the array's "
                            "access list are keyed to them by other teams, and a sled "
                            "presenting the slot's WWPNs needs neither changed."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="mx5000s",
                name="MX5000s SAS switch",
                summary="Connects compute sleds to MX5016s storage sleds inside the chassis.",
                details=(
                    "A SAS switch module that maps drives in storage sleds "
                    "to compute sleds. With it, storage is composed inside "
                    "the chassis instead of fetched from an array."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage-sled",
        name="Storage sled",
        blurb=(
            "A sled of drives with no processors, for a bay beside the "
            "compute sleds that use it."
        ),
        limits="One bay per storage sled; needs SAS modules in Fabric C",
        region_ids=["iom-c1", "iom-c2"],
        options=[
            CatalogOption(
                id="mx5016s",
                name="PowerEdge MX5016s",
                summary="Sixteen hot-plug SAS drives in a single-width sled.",
                details=(
                    "A single-width sled holding up to sixteen 2.5-inch "
                    "SAS drives, assigned to compute sleds through the "
                    "Fabric C SAS switches. Not drawn on this twin's map, "
                    "which gives all four lanes to compute sleds; see the "
                    "PhysicsMX7000 app for its power and ownership model."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Chassis management",
        blurb=(
            "Two management modules run one console for everything in the "
            "chassis. Profiles, templates and identity pools are stored "
            "here, not on the sleds."
        ),
        limits="Two modules, active and standby; one lead chassis can manage a group of up to 20",
        region_ids=["mm-1", "mm-2"],
        options=[
            CatalogOption(
                id="mx9002m",
                name="MX9002m management module with OME-Modular",
                summary="The chassis's own console and API, kept redundant across two modules.",
                details=(
                    L(
                        standard=(
                            "OpenManage Enterprise Modular (OME-Modular) runs on "
                            "the management modules and manages sleds, I/O "
                            "modules, fans, power and firmware for the chassis. "
                            "It is the sibling of OpenManage Enterprise, the "
                            "fleet console in this repo's "
                            "DellOpenManageEnterprise twin, with the same idea of "
                            "templates and baselines scoped to one chassis or "
                            "group. Each sled still has its own iDRAC, and "
                            "OME-Modular works through it; the difference from "
                            "the C6600 is that here something stands above the "
                            "iDRACs."
                        ),
                        novice=(
                            "OpenManage Enterprise Modular, shortened to OME-Modular, is "
                            "the management software for the chassis. It runs on the two "
                            "management modules and looks after the sleds, the I/O modules, "
                            "the fans, the power and the firmware, which is the built-in "
                            "software of each part. It is a relative of OpenManage "
                            "Enterprise, the console for a whole fleet of servers that the "
                            "DellOpenManageEnterprise twin in this collection describes. It "
                            "uses the same ideas, templates and baselines, but for one "
                            "chassis or one group of chassis. Each sled still has its own "
                            "iDRAC, the small management computer built into every "
                            "PowerEdge server, and OME-Modular does its work through it. "
                            "The difference from the C6600 enclosure is that here there is "
                            "something in charge above the iDRACs."
                        ),
                        expert=(
                            "OME-Modular runs on the management modules and manages sleds, "
                            "I/O modules, fans, power and firmware. A sibling of OpenManage "
                            "Enterprise, with templates and baselines scoped to a chassis "
                            "or group. It works through each sled's iDRAC; unlike the "
                            "C6600, something stands above them."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="mcm-group",
                name="Multi-chassis management group",
                summary="One lead chassis presents up to 20 chassis in a single console.",
                details=(
                    L(
                        standard=(
                            "Chassis are cabled together through their management "
                            "modules and one is made the lead. Templates, "
                            "identity pools and firmware baselines are then "
                            "managed once for the group. All chassis in one "
                            "Scalable Fabric must belong to the same group, by "
                            "Dell's networking guide."
                        ),
                        novice=(
                            "Several chassis can be linked into a group. Cables join their "
                            "management modules, and one chassis is named the lead. After "
                            "that, the templates (saved server configurations), the "
                            "identity pools (stocks of addresses) and the firmware "
                            "baselines (the software versions every part should run) are "
                            "looked after once for the whole group. Dell's networking guide "
                            "says every chassis that shares one Scalable Fabric, a network "
                            "spread over several chassis, has to be in the same group."
                        ),
                        expert=(
                            "Chassis cable together through their management modules under "
                            "a lead. Templates, identity pools and firmware baselines are "
                            "then managed once. Chassis in one Scalable Fabric must share a "
                            "group, per Dell's networking guide."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="profiles",
        name="Templates, profiles and identities",
        blurb=(
            "Where a server's configuration and addresses are kept. The "
            "choice between attaching a profile to a slot or to a device "
            "decides what a replacement sled inherits."
        ),
        limits="A slot holds one profile; Migrate Profile is not offered for slot-based deployment",
        region_ids=[*_PROFILES, "identity-pool"],
        options=[
            CatalogOption(
                id="slot-profile",
                name="Slot profile",
                summary="The slot owns the settings and the virtual addresses; the trace's choice.",
                details=(
                    L(
                        standard=(
                            "A profile created from a template is attached to a "
                            "slot and deployed to whatever server is in it. "
                            "Dell's guide: the slot owns the profile and its "
                            "virtual MACs and WWNs, any server inserted is "
                            "guaranteed the same profile and identities, and "
                            "insertion deploys them automatically. Dell names the "
                            "use rip and replace. Two limits are documented. "
                            "Reinserting the same sled does not redeploy. And a "
                            "sled moved to a different slot does not take the "
                            "identity with it; it takes on the new slot's."
                        ),
                        novice=(
                            "A profile is a saved server configuration, made from a "
                            "template. Here it is attached to a slot, a position in the "
                            "chassis, and applied to whichever server is sitting there. "
                            "Dell's guide puts it this way: the slot owns the profile, "
                            "along with its virtual MAC addresses and WWNs, which are the "
                            "network and storage addresses the administrator assigned. Any "
                            "server put into the slot is guaranteed the same profile and "
                            "the same addresses, and putting it in applies them "
                            "automatically. Dell's name for this use is rip and replace. "
                            "The guide records two limits. Taking the same sled out and "
                            "putting it back does not apply the profile again. And a sled "
                            "moved to a different slot does not carry its addresses with "
                            "it. It takes the addresses of the slot it lands in."
                        ),
                        expert=(
                            "A template-derived profile attached to a slot and deployed to "
                            "whatever server occupies it. Per Dell's guide the slot owns "
                            "the profile and its virtual MACs and WWNs, and insertion "
                            "deploys them automatically (rip and replace). Documented "
                            "limits: reinserting the same sled does not redeploy, and a "
                            "moved sled takes the new slot's identity."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="device-profile",
                name="Device profile",
                summary="The server keeps its profile and addresses when it moves to another slot.",
                details=(
                    L(
                        standard=(
                            "The opposite choice. A profile deployed to a device "
                            "stays with that server, so it can be moved to "
                            "another slot, provided no slot profile is assigned "
                            "there, and keep its virtual identities. It suits "
                            "sleds that are rearranged. It does nothing for a "
                            "sled that has failed: the replacement is a different "
                            "device. For that case OME-Modular offers a Migrate "
                            "Profile action to move a device profile onto a "
                            "spare, which is an operator's decision and not an "
                            "automatic one."
                        ),
                        novice=(
                            "This is the opposite choice. Here the profile, the saved "
                            "configuration with its addresses, is applied to a particular "
                            "server and stays with it. The server can be moved to another "
                            "slot and keep its virtual addresses, as long as that slot has "
                            "no profile of its own. This suits sleds that get rearranged. "
                            "It does not help when a sled has failed, because the "
                            "replacement is a different machine and the profile belongs to "
                            "the old one. For that situation OME-Modular, the chassis's "
                            "management console, has an action called Migrate Profile that "
                            "moves the profile onto a spare sled. A person has to decide to "
                            "do that. It does not happen automatically."
                        ),
                        expert=(
                            "The profile stays with the server, which can move to any slot "
                            "without a slot profile and keep its virtual identities. No "
                            "help on failure, since the replacement is a different device; "
                            "Migrate Profile moves it to a spare, as an operator action."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="identity-pool",
                name="Identity pool",
                summary="Ranges of virtual MAC addresses and WWNs that profiles reserve from.",
                details=(
                    L(
                        standard=(
                            "An administrator defines ranges of Ethernet MAC "
                            "addresses, Fibre Channel WWNs and, where used, iSCSI "
                            "and FCoE identities. A template tied to the pool "
                            "causes each profile to reserve what its ports need. "
                            "Reservations persist while the profile is attached "
                            "and are reclaimed when it is detached. The trace "
                            "reserves four identities per slot, sixteen in all, "
                            "and shows the count holding through the pull."
                        ),
                        novice=(
                            (
                                "An identity pool is "
                                + term("identity pool", "a stock of addresses that an administrator sets up in advance")
                                + ". It holds ranges of MAC addresses for Ethernet, WWNs (World "
                                "Wide Names) for Fibre Channel storage and, where they are "
                                "used, addresses for two other storage methods, iSCSI and "
                                "FCoE. When a template is tied to the pool, every profile "
                                "made from it sets aside the addresses its ports need. Those "
                                "addresses stay set aside for as long as the profile is "
                                "attached, and go back into the pool when it is detached. In "
                                "the trace each slot reserves four addresses, sixteen "
                                "altogether, and the count is shown staying the same while "
                                "the sled is out."
                            )
                        ),
                        expert=(
                            "Administrator-defined ranges of MACs, FC WWNs and, where used, "
                            "iSCSI and FCoE identities. Profiles from a pool-bound "
                            "template reserve what their ports need; reservations persist "
                            "while attached and are reclaimed on detach. The trace reserves "
                            "four per slot, sixteen in all, held through the pull."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="quick-deploy",
                name="Quick Deploy",
                summary="Per-slot iDRAC network settings, applied when a sled is inserted.",
                details=(
                    L(
                        standard=(
                            "A chassis setting that gives the iDRAC of whatever "
                            "sled is in a slot its management address and "
                            "credentials. It is separate from the profile and "
                            "does the same job one layer down: administrators "
                            "find the replacement's iDRAC at the address the old "
                            "one had."
                        ),
                        novice=(
                            "Every sled has an iDRAC, a small built-in computer used to "
                            "manage the server remotely. This chassis setting gives the "
                            "iDRAC of whichever sled is in a slot its management network "
                            "address and its login details. It is separate from the "
                            "profile, and it does the same kind of job one level lower. "
                            "After a swap, administrators find the new sled's iDRAC at the "
                            "same address the old one used."
                        ),
                        expert=(
                            "A chassis setting that assigns the management address and "
                            "credentials to the iDRAC of whatever sled is in a slot. "
                            "Separate from the profile, the same idea one layer down."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="boot",
        name="Where the operating system lives",
        blurb=(
            "A profile restores configuration and identity. It does not "
            "copy disks. Where a sled boots from decides whether a swap "
            "needs anything moved by hand."
        ),
        limits="A choice per sled; the trace assumes boot from SAN on all four",
        region_ids=["san", *_SLEDS],
        options=[
            CatalogOption(
                id="boot-san",
                name="Boot from SAN",
                summary="The sled holds no operating system; it boots a volume on an external array.",
                details=(
                    L(
                        standard=(
                            "The boot volume lives on a storage array and is "
                            "presented to the sled's WWPNs. A replacement that "
                            "presents the same WWPNs boots the same volume. This "
                            "is what makes the trace's sled stateless, and it is "
                            "a property of the build, not of the chassis. The "
                            "PowerStore and PowerMax twins are arrays of the kind "
                            "that would hold such volumes."
                        ),
                        novice=(
                            "The boot volume is the disk a server starts its operating "
                            "system from. In this arrangement it is not inside the sled. It "
                            "lives on a storage array elsewhere, and the array offers it "
                            "to particular WWPNs, the unique names of a server's storage "
                            "ports. A replacement sled that shows the same WWPNs starts up "
                            "from the same volume. This is what lets the sled in the trace "
                            "hold nothing of its own, which engineers call stateless. It "
                            "comes from how the system was built, not from the chassis "
                            "itself. The PowerStore and PowerMax twins show arrays of the "
                            "kind that would hold such volumes."
                        ),
                        expert=(
                            "The boot volume sits on an array, presented to the sled's "
                            "WWPNs; a replacement presenting the same WWPNs boots the same "
                            "volume. This makes the trace's sled stateless, a property of "
                            "the build and not the chassis. PowerStore and PowerMax are "
                            "arrays of that kind."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="boot-local",
                name="Local boot drives",
                summary="The operating system is on the sled's own drives or boot module.",
                details=(
                    L(
                        standard=(
                            "The common arrangement for hypervisor hosts. After a "
                            "swap the slot's profile still returns the settings "
                            "and addresses, but the operating system is on drives "
                            "in the dead sled. A technician moves the drives "
                            "across if the fault spared them, or the host is "
                            "reinstalled and rejoins its cluster under its old "
                            "addresses. Either way the identity work is done; the "
                            "data work is not."
                        ),
                        novice=(
                            "This is the usual arrangement for servers that run virtual "
                            "machines (hypervisor hosts): the operating system is on drives "
                            "inside the sled. After a swap, the slot's profile still gives "
                            "the new sled its settings and addresses. But the operating "
                            "system is on the drives in the dead sled. Either a technician "
                            "moves those drives into the new sled, if the fault did not "
                            "damage them, or the operating system is installed again and "
                            "the server rejoins its group under its old addresses. In both "
                            "cases the work of restoring the server's identity is already "
                            "done. The work of restoring its data is not."
                        ),
                        expert=(
                            "Usual for hypervisor hosts. The slot profile returns settings "
                            "and addresses, but the OS is on the dead sled's drives: move "
                            "them if they survived, or reinstall and rejoin the cluster "
                            "under the old addresses. Identity is handled; data is not."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="plant",
        name="Power and cooling",
        blurb=(
            "Shared by every sled and module. This twin keeps them on and "
            "says little; the physics companion says the rest."
        ),
        limits="Nine fans; up to six 3,000 W supplies; redundancy policy set in OME-Modular",
        region_ids=["fans", "psus"],
        options=[
            CatalogOption(
                id="shared-plant",
                name="Nine fans and a pool of power supplies",
                summary="Hot-swap, shared, and running throughout a sled replacement.",
                details=(
                    L(
                        standard=(
                            "Five rear fans cool the sleds and four front fans "
                            "cool the I/O and management modules; up to six "
                            "3,000 W supplies feed one pool. How one hot sled "
                            "sets the fan speed for all eight, and which "
                            "redundancy policy rides through the loss of a feed, "
                            "are worked live in the PhysicsMX7000 app. For this "
                            "twin the relevant fact is smaller: a sled is pulled "
                            "and seated with the chassis powered, and the fans "
                            "and supplies do not stop for it."
                        ),
                        novice=(
                            "The fans and the power supplies are shared by everything in "
                            "the chassis. Five fans at the back cool the sleds and four at "
                            "the front cool the I/O and management modules. Up to six power "
                            "supplies of 3,000 watts each feed one common pool. Two "
                            "questions follow from sharing: how one hot sled sets the fan "
                            "speed for all eight, and which backup arrangement keeps the "
                            "chassis running when a power feed is lost. The PhysicsMX7000 "
                            "app works through both live. For this twin a smaller fact is "
                            "enough. A sled is pulled out and pushed in while the chassis "
                            "is powered on, and the fans and supplies do not stop for it."
                        ),
                        expert=(
                            "Five rear fans for the sleds, four front fans for the I/O and "
                            "management modules, up to six 3,000 W supplies in one pool. "
                            "Fan coupling and redundancy policy are worked in "
                            "PhysicsMX7000. Here: sleds are swapped with the chassis "
                            "powered, and the plant does not stop."
                        ),
                    )
                ),
            ),
        ],
    ),
]
