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

from .models import CatalogCategory, CatalogOption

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
            ),
        ],
    ),
    CatalogCategory(
        id="compute-sled",
        name="Compute sleds",
        blurb=(
            "A sled is a complete server on a tray. It brings processors, "
            "memory, drives and its own iDRAC, and borrows power, cooling "
            "and switching from the chassis."
        ),
        limits="Single-width sleds take one bay; the four-socket sled takes two",
        region_ids=_SLEDS,
        options=[
            CatalogOption(
                id="mx760c",
                name="PowerEdge MX760c",
                summary="The current two-socket, single-width sled, and the one the trace assumes.",
                details=(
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
                    "The network mezzanine card carries the connector that "
                    "meets the I/O module at a right angle. Each of its "
                    "ports has a MAC address set at the factory. When a "
                    "profile with virtual identities is deployed, the sled "
                    "presents the profile's MAC addresses in their place. "
                    "A dual-port card gives one port to each of the two "
                    "modules of its fabric. The trace uses one dual-port "
                    "card on Fabric A per sled."
                ),
            ),
            CatalogOption(
                id="mezz-fc",
                name="Fibre Channel mini-mezzanine card (Fabric C)",
                summary="A host bus adapter for Fabric C, used with the Fibre Channel switch modules.",
                details=(
                    "The mini-mezzanine position takes a Fibre Channel host "
                    "bus adapter (HBA) or a SAS controller; Fabric C does "
                    "not carry Ethernet. Each Fibre Channel port has a "
                    "WWPN (World Wide Port Name), and storage arrays admit "
                    "hosts by it. With a profile deployed, the ports "
                    "present the slot's virtual WWPNs. The trace uses one "
                    "dual-port card per sled and boots each sled from the "
                    "array."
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
            ),
            CatalogOption(
                id="mx7116n",
                name="MX7116n Fabric Expander Module",
                summary="Not a switch: it carries its chassis's sled ports to an MX9116n elsewhere.",
                details=(
                    "The Fabric Expander Module (FEM) has no switching "
                    "function and no operating system to maintain. It "
                    "gathers the sled-facing ports of its chassis onto "
                    "cables to a Fabric Switching Engine in another "
                    "chassis, so one pair of switches serves several "
                    "chassis. Dell calls the arrangement a Scalable "
                    "Fabric and documents it for up to ten chassis."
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
            ),
            CatalogOption(
                id="mcm-group",
                name="Multi-chassis management group",
                summary="One lead chassis presents up to 20 chassis in a single console.",
                details=(
                    "Chassis are cabled together through their management "
                    "modules and one is made the lead. Templates, "
                    "identity pools and firmware baselines are then "
                    "managed once for the group. All chassis in one "
                    "Scalable Fabric must belong to the same group, by "
                    "Dell's networking guide."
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
            ),
            CatalogOption(
                id="device-profile",
                name="Device profile",
                summary="The server keeps its profile and addresses when it moves to another slot.",
                details=(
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
            ),
            CatalogOption(
                id="identity-pool",
                name="Identity pool",
                summary="Ranges of virtual MAC addresses and WWNs that profiles reserve from.",
                details=(
                    "An administrator defines ranges of Ethernet MAC "
                    "addresses, Fibre Channel WWNs and, where used, iSCSI "
                    "and FCoE identities. A template tied to the pool "
                    "causes each profile to reserve what its ports need. "
                    "Reservations persist while the profile is attached "
                    "and are reclaimed when it is detached. The trace "
                    "reserves four identities per slot, sixteen in all, "
                    "and shows the count holding through the pull."
                ),
            ),
            CatalogOption(
                id="quick-deploy",
                name="Quick Deploy",
                summary="Per-slot iDRAC network settings, applied when a sled is inserted.",
                details=(
                    "A chassis setting that gives the iDRAC of whatever "
                    "sled is in a slot its management address and "
                    "credentials. It is separate from the profile and "
                    "does the same job one layer down: administrators "
                    "find the replacement's iDRAC at the address the old "
                    "one had."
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
                    "The boot volume lives on a storage array and is "
                    "presented to the sled's WWPNs. A replacement that "
                    "presents the same WWPNs boots the same volume. This "
                    "is what makes the trace's sled stateless, and it is "
                    "a property of the build, not of the chassis. The "
                    "PowerStore and PowerMax twins are arrays of the kind "
                    "that would hold such volumes."
                ),
            ),
            CatalogOption(
                id="boot-local",
                name="Local boot drives",
                summary="The operating system is on the sled's own drives or boot module.",
                details=(
                    "The common arrangement for hypervisor hosts. After a "
                    "swap the slot's profile still returns the settings "
                    "and addresses, but the operating system is on drives "
                    "in the dead sled. A technician moves the drives "
                    "across if the fault spared them, or the host is "
                    "reinstalled and rejoins its cluster under its old "
                    "addresses. Either way the identity work is done; the "
                    "data work is not."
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
            ),
        ],
    ),
]
