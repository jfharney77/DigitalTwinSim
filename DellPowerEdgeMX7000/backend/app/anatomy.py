"""Chassis-anatomy data: a PowerEdge MX7000, four of its eight slots drawn.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized; favor a correct mental model over exact millimetres (project scope
guardrail).

The view is a logical map, not a floorplan. Each drawn slot is unrolled into
a horizontal lane, front at the left: the profile attached to the slot, the
sled seated in it, and the sled's mezzanine cards. To the right of the lanes
stand the I/O modules as tall strips crossing every lane: Fabric A and
Fabric B first, with nothing between them and the mezzanine cards, then the
main distribution board, then Fabric C behind it, then the storage array
outside the chassis. The management modules and the identity pool sit above
the lanes; the shared fans and power supplies sit below.

The geometry is the lesson, and tests pin it:

* each slot's profile sits in the slot's lane but outside the sled, so the
  sled can leave and the profile stay;
* nothing is drawn between a sled's mezzanine cards and the Fabric A and B
  modules (the chassis has no midplane there);
* the main distribution board is drawn in Fabric C's path and in no other
  fabric's, because that is where Dell's manual puts it.

Four of the eight slots are drawn. The real chassis has eight single-width
bays; the other four would be four more identical lanes.
"""

from __future__ import annotations

from .leveling import L
from .models import ChassisAnatomy, ChassisRegion, Photo, SourceLink, Stat

# The only shipped visual is a self-contained schematic drawn for this
# project, not a Dell product image, with an honest credit line.
CHASSIS_ILLO = Photo(
    url="/mx7000-slot-identity.svg",
    caption=(
        "A slot and its sled, schematically: the profile and its addresses "
        "stay with the slot when the sled is pulled, and the mezzanine cards "
        "plug straight into the Fabric A and B modules."
    ),
    credit="Schematic illustration by this project, not a Dell product image",
)

SLOTS = [1, 2, 3, 4]

#: Top edge of each slot's lane and the lane height, in map units.
LANE_Y = {1: 12.0, 2: 23.0, 3: 34.0, 4: 45.0}
LANE_H = 10.0
#: The I/O strips run from the top of lane 1 to the bottom of lane 4.
STRIP_Y = LANE_Y[1]
STRIP_H = LANE_Y[4] + LANE_H - LANE_Y[1]

_PROFILE_DESC = (
    L(
        standard=(
            "The profile attached to this slot. It is not a part you can hold: it "
            "is a record kept by OpenManage Enterprise Modular (OME-Modular), the "
            "management software that runs on the chassis's management modules. A "
            "profile is made from a template, which is a captured server "
            "configuration: BIOS settings, boot order, network card settings and "
            "iDRAC settings. When the template is tied to an identity pool, the "
            "profile also holds virtual MAC addresses (the Ethernet addresses the "
            "network knows the server by) and virtual WWNs (World Wide Names, the "
            "equivalent for Fibre Channel storage). Dell's guide says a slot "
            "profile lets the slot own the profile and its virtual identities, and "
            "that any server inserted into the slot is guaranteed to get the same "
            "profile and identities deployed. The map draws it in the slot's lane "
            "but outside the sled, because it stays when the sled goes."
        ),
        expert=(
            "The slot's profile: a record in OME-Modular, not a part. It is "
            "made from a template (BIOS, boot order, NIC and iDRAC "
            "settings) and, with an identity pool, holds virtual MACs and "
            "WWNs. Per Dell's guide the slot owns the profile and its "
            "identities, and any server inserted gets the same ones "
            "deployed. Drawn in the lane but outside the sled, because it "
            "stays when the sled goes."
        ),
    )
)

_SLED_DESC = (
    L(
        standard=(
            "The compute sled seated in this slot: a full server on a tray, with "
            "its own processors, memory, front drive bays and its own iDRAC "
            "(integrated Dell Remote Access Controller, the small always-on "
            "management computer in every PowerEdge server). The single-width "
            "two-socket sleds are the MX740c, MX750c and MX760c, one per Intel "
            "generation; the MX840c is a double-width four-socket sled that takes "
            "two bays. The sled has a service tag and factory-set network "
            "addresses of its own. With a slot profile deployed, the addresses it "
            "shows the network are the slot's, not its own. Sleds are pulled and "
            "seated from the front of a running chassis."
        ),
        novice=(
            "This is the compute sled sitting in this slot. A sled is a "
            "complete server built on a tray that slides into the chassis. "
            "It has its own processors, memory and drive bays at the front. "
            "It also has its own iDRAC, short for integrated Dell Remote "
            "Access Controller, a small management computer that is always "
            "on and is found in every PowerEdge server. The sleds that fill "
            "one bay and hold two processors are the MX740c, MX750c and "
            "MX760c, one for each generation of Intel processor. The MX840c "
            "holds four processors and is wide enough to take two bays. "
            "Each sled has its own service tag, which is Dell's serial "
            "number for it, and its own network addresses set at the "
            "factory. Once a slot profile has been applied, though, the "
            "addresses it shows the network are the slot's and not its own. "
            "Sleds are pulled out and pushed in from the front while the "
            "chassis is running."
        ),
        expert=(
            "The compute sled: processors, memory, front drive bays and its "
            "own iDRAC. Single-width two-socket: MX740c, MX750c, MX760c. "
            "Double-width four-socket: MX840c. It has its own service tag "
            "and factory addresses, but with a slot profile deployed it "
            "presents the slot's. Hot-pluggable from the front."
        ),
    )
)

_MEZZ_DESC = (
    L(
        standard=(
            "The sled's mezzanine cards: small adapter cards at the back of the "
            "sled whose connectors face the rear of the chassis. A single-width "
            "sled has two network mezzanine positions, one for Fabric A and one "
            "for Fabric B, and a smaller mini-mezzanine position for Fabric C, "
            "which takes a Fibre Channel or SAS host bus adapter. The Fabric A and "
            "B cards plug straight into the I/O modules: the sled stands vertically, "
            "the I/O module lies horizontally, and the two meet at a right-angle "
            "connector Dell calls a direct orthogonal connector. There is no "
            "circuit board between them."
        ),
        novice=(
            "These are the sled's mezzanine cards. They are small adapter "
            "cards at the back of the sled, with connectors that face the "
            "rear of the chassis, and they are how the sled reaches the "
            "networks. A sled that fills one bay has two positions for "
            "network cards, one for Fabric A and one for Fabric B. A fabric "
            "here means one set of network connections. There is also a "
            "smaller position, the mini-mezzanine, for Fabric C. That one "
            "takes a storage adapter, either Fibre Channel or SAS, of the "
            "kind called a host bus adapter. The Fabric A and B cards plug "
            "straight into the I/O modules, the networking units at the "
            "back. The sled stands upright and the I/O module lies flat, so "
            "the two meet at a right angle. Dell calls the connector that "
            "joins them a direct orthogonal connector. There is no circuit "
            "board between them."
        ),
        expert=(
            "The mezzanine cards. A single-width sled has network positions "
            "for Fabrics A and B and a mini-mezzanine for Fabric C (Fibre "
            "Channel or SAS HBA). A and B cards mate with the I/O modules "
            "through direct orthogonal connectors, with no board between."
        ),
    )
)

_IOM_A_DESC = (
    L(
        standard=(
            "One of the two Fabric A I/O modules (slots A1 and A2), the chassis's "
            "primary Ethernet fabric. Every sled's Fabric A mezzanine card mates "
            "directly with both, one port to each, for redundancy. The choices are "
            "a full switch (the MX9116n Fabric Switching Engine or the MX5108n), a "
            "Fabric Expander Module (the MX7116n, which has no switch of its own "
            "and extends an MX9116n in another chassis), or a pass-through module. "
            "In SmartFabric mode the pair is configured as one fabric from "
            "OME-Modular, and the VLANs (virtual networks) named in a server "
            "template are applied to the server-facing ports. Because no midplane "
            "sits between sled and module, changing the fabric's speed means "
            "changing the mezzanine cards and the modules, not the chassis; Dell "
            "and the trade press made that the design's headline claim in 2018."
        ),
        novice=(
            "This is one of the two I/O modules for Fabric A, in slots A1 "
            "and A2. Fabric A is the chassis's main Ethernet network. The "
            "Fabric A card in every sled plugs directly into both modules, "
            "one port to each, so that one can fail without cutting the "
            "sled off. There are three kinds of module to choose from. One "
            "is a full switch: the MX9116n Fabric Switching Engine or the "
            "MX5108n. Another is a Fabric Expander Module, the MX7116n, "
            "which has no switch of its own and passes its connections to "
            "an MX9116n in another chassis. The third is a pass-through "
            "module. In a mode called SmartFabric, the two modules are set "
            "up as one network from OME-Modular, the management console. A "
            "server template, the saved configuration for a kind of server, "
            "names the VLANs (virtual networks) it needs, and those are "
            "applied to the ports facing the server. No circuit board, or "
            "midplane, sits between a sled and a module. So changing the "
            "network's speed means changing the cards and the modules, and "
            "the chassis stays. Dell and the trade press made that the "
            "design's main selling point in 2018."
        ),
        expert=(
            "A Fabric A module (A1, A2), the primary Ethernet fabric; each "
            "sled's Fabric A card lands one port on each. Options: a switch "
            "(MX9116n FSE or MX5108n), the MX7116n FEM extending an "
            "MX9116n elsewhere, or pass-through. In SmartFabric mode the "
            "pair is one fabric and template VLANs are applied to "
            "server-facing ports. No midplane, so a speed change means new "
            "cards and modules, not a chassis."
        ),
    )
)

_IOM_B_DESC = (
    L(
        standard=(
            "One of the two Fabric B I/O module slots (B1 and B2): a second "
            "Ethernet fabric, connected the same direct way as Fabric A and used "
            "when a sled needs more network ports than Fabric A gives it. The "
            "build this twin traces leaves Fabric B unpopulated, so these two "
            "strips never light. They are drawn because the slots exist, and "
            "because they share Fabric A's property: nothing stands between them "
            "and the mezzanine cards."
        ),
        novice=(
            "This is one of the two positions for Fabric B modules, B1 and "
            "B2. Fabric B is a second Ethernet network. It connects to the "
            "sleds in the same direct way as Fabric A, and it is used when "
            "a sled needs more network ports than Fabric A provides. The "
            "setup this twin follows leaves Fabric B empty, so these two "
            "strips never light up. They are drawn because the positions "
            "exist in the chassis, and because they share Fabric A's main "
            "feature: nothing stands between them and the sleds' adapter "
            "cards."
        ),
        expert=(
            "A Fabric B slot (B1, B2): a second Ethernet fabric, connected "
            "as directly as Fabric A, for sleds needing more ports. "
            "Unpopulated in this build, so it never lights. Drawn because "
            "the slots exist and share the no-midplane property."
        ),
    )
)

_IOM_C_DESC = (
    L(
        standard=(
            "One of the two Fabric C I/O modules (slots C1 and C2), the storage "
            "fabric. It carries no Ethernet. The choices are the MXG610s Fibre "
            "Channel switch, which connects sleds to an external storage array, "
            "and the MX5000s SAS switch, which connects them to MX5016s storage "
            "sleds in the same chassis. The build traced here uses the Fibre "
            "Channel pair: each sled boots from a volume on an external array, "
            "and the array recognises the sled by its WWN."
        ),
        novice=(
            "This is one of the two I/O modules for Fabric C, in slots C1 "
            "and C2. Fabric C is for storage and carries no Ethernet. There "
            "are two kinds of module. The MXG610s is a switch for Fibre "
            "Channel, a network used only for storage, and it connects the "
            "sleds to a storage array outside the chassis. The MX5000s is a "
            "switch for SAS, a common drive connection, and it connects "
            "the sleds to MX5016s storage sleds, which are trays of drives "
            "in the same chassis. The setup followed here uses a pair of "
            "the Fibre Channel switches. Each sled starts up from a disk "
            "volume on an outside array, and the array recognises the sled "
            "by its WWN, the unique name of its storage port."
        ),
        expert=(
            "A Fabric C module (C1, C2): storage, no Ethernet. Either the "
            "MXG610s Fibre Channel switch to an external array or the "
            "MX5000s SAS switch to MX5016s sleds. This build uses the Fibre "
            "Channel pair; each sled boots from an array volume and is "
            "recognised by WWN."
        ),
    )
)


def _lane(idx: int) -> list[ChassisRegion]:
    y = LANE_Y[idx]
    return [
        ChassisRegion(
            id=f"profile-s{idx}", kind="profile", label=f"Slot {idx} profile",
            x=2, y=y, w=11, h=LANE_H, description=_PROFILE_DESC,
        ),
        ChassisRegion(
            id=f"sled-s{idx}", kind="compute", label=f"Sled in slot {idx}",
            x=15, y=y, w=22, h=LANE_H, description=_SLED_DESC,
        ),
        ChassisRegion(
            id=f"mezz-s{idx}", kind="mezzanine", label="Mezz cards",
            x=38, y=y, w=9, h=LANE_H, description=_MEZZ_DESC,
        ),
    ]


def _strip(rid: str, kind: str, label: str, x: float, w: float, desc: str) -> ChassisRegion:
    return ChassisRegion(
        id=rid, kind=kind, label=label, x=x, y=STRIP_Y, w=w, h=STRIP_H,
        description=desc,
    )


ANATOMY = ChassisAnatomy(
    id="mx7000",
    name="PowerEdge MX7000 · slots, sleds and fabrics",
    vendor="Dell Technologies",
    form_factor="7U modular chassis, eight single-width sled bays (four drawn)",
    generation="PowerEdge MX (launched 2018; sleds MX740c, MX750c, MX760c, MX840c, MX5016s)",
    year=2018,
    width=100,
    height=64,
    overview=L(
        novice=(
            "This is a Dell server chassis: a metal box about as tall as "
            "seven pizza boxes stacked up, with room for eight computers. "
            "Each computer is a tray, called a sled, that slides into a "
            "numbered slot at the front. The box supplies the fans, the "
            "electricity and the network switches, and the sleds share "
            "them. This simulation is about one thing that follows from "
            "that arrangement. A computer on a network has addresses, "
            "like a phone has a number, and it has a long list of settings. "
            "In this chassis you can make all of that belong to the slot "
            "instead of to the computer sitting in it. Then when a sled "
            "breaks, somebody pulls it out and pushes a new one into the "
            "same slot, and the chassis gives the new sled the old one's "
            "addresses and settings by itself. The network and the storage "
            "system cannot tell that anything was replaced, and nobody "
            "types anything in. The other sleds keep working throughout. "
            "The map draws four of the eight slots, each as a row: the "
            "slot's saved settings on the left, then the sled, then the "
            "sled's connector cards, which plug straight into the network "
            "switches at the back of the box."
        ),
        plain=(
            "The PowerEdge MX7000 is a 7U chassis with eight bays for "
            "server sleds. The chassis provides shared fans, pooled power "
            "supplies, network and storage switches called I/O modules, "
            "and two management modules that run OpenManage Enterprise "
            "Modular. This twin follows one consequence. A server's "
            "settings and its network and storage addresses can be stored "
            "as a profile attached to a slot, not to a sled. When the sled "
            "in that slot fails and a new one is inserted, the chassis "
            "deploys the slot's profile to the new sled automatically. It "
            "comes up with the same addresses, so the network and the "
            "storage array treat it as the same server, and the other "
            "sleds are not touched. The map draws four slots as lanes: the "
            "profile, the sled, and the sled's mezzanine cards, which "
            "connect directly to the I/O modules with no board in between."
        ),
        standard=(
            "The PowerEdge MX7000 is Dell's 7U modular chassis: eight "
            "single-width sled bays, nine shared fans, up to six pooled "
            "3,000 W power supplies, six I/O module slots in three "
            "fabrics, and two MX9002m management modules running "
            "OpenManage Enterprise Modular (OME-Modular). The PhysicsMX7000 "
            "app in this repo covers what the sleds share physically. This "
            "twin covers what a slot owns logically. In OME-Modular a "
            "server's configuration is captured as a template; a profile "
            "made from it, with virtual MAC addresses and WWNs (World Wide "
            "Names, the Fibre Channel equivalent) drawn from an identity "
            "pool, can be attached to a slot. Dell's guide states the "
            "result: the slot owns the profile and its identities, and any "
            "server inserted into the slot gets them deployed "
            "automatically. Dell calls the use of this rip and replace. "
            "The trace runs it: the sled in slot 3 fails, is pulled and "
            "replaced, and the replacement logs in to the network and the "
            "storage array with the addresses the old sled used. Three "
            "counters stay at zero: identities changed, settings "
            "re-entered, neighbours disturbed. The map also draws the "
            "chassis's other well-known property. The sleds' Fabric A and "
            "B mezzanine cards mate directly with the I/O modules, with no "
            "midplane; Fabric C, the storage fabric, is the exception and "
            "runs across the main distribution board. Compare the C6600 "
            "twin, where a replaced sled is simply a new server, because "
            "that enclosure shares power and cooling and nothing else."
        ),
        technical=(
            "MX7000: 7U, 8 single-width bays (4 drawn), 9 fans, up to "
            "6x 3,000 W PSUs, 2x MX9002m running OME-Modular, I/O fabrics "
            "A and B (Ethernet, direct orthogonal connectors, no midplane) "
            "and C (FC or SAS, via the main distribution board). "
            "Templates capture BIOS, boot, NIC and iDRAC attributes; "
            "profiles add virtual MACs and WWNs from an identity pool. A "
            "slot profile makes the slot the owner: insertion of a server "
            "the profile has not been deployed to triggers automatic "
            "deployment (rip and replace). Reinsertion of the same sled "
            "does not redeploy; Migrate Profile is not offered for "
            "slot-based deployment. Trace: slot 3 faults, is pulled, "
            "replaced, deployed, FLOGIs with the same WWPNs and boots the "
            "same SAN LUN. identitiesChanged = settingsReEntered = "
            "neighboursDisturbed = 0 throughout."
        ),
        expert=(
            "MX7000, 4 of 8 bays drawn. Slot profiles own vMAC/vWWN from "
            "the identity pool; insert triggers auto-deploy. Fabrics A/B "
            "orthogonal, no midplane; C via the main DB. Slot 3 swapped: "
            "same identities, no re-entry, neighbours untouched."
        ),
    ),
    photo=CHASSIS_ILLO,
    regions=[
        ChassisRegion(
            id="mm-1", kind="management", label="MX9002m · 1",
            x=2, y=2, w=14, h=7,
            description=(
                L(
                    standard=(
                        "The active management module (MX9002m). The chassis has "
                        "two, in the bottom row at the rear, and they are "
                        "redundant: one is active, one is on standby. They run "
                        "OpenManage Enterprise Modular, a web console and API for "
                        "the whole chassis: sleds, I/O modules, fans and power. "
                        "Unlike the C6600 enclosure, which has no console of its "
                        "own, this is a real place to log in. It is also where "
                        "templates, profiles and identity pools live, and it is "
                        "what notices a sled being inserted and starts the "
                        "profile deployment. A lead chassis can manage a group of "
                        "up to 20 chassis from one console."
                    ),
                    novice=(
                        "This is the management module that is currently in charge. Its "
                        "model name is MX9002m. The chassis has two of them, in the "
                        "bottom row at the back, so that one can cover for the other: "
                        "one is active and one waits on standby. They run OpenManage "
                        "Enterprise Modular, a website and a programming interface "
                        "(API) for controlling the whole chassis: its sleds, I/O "
                        "modules, fans and power. The C6600 enclosure has no console of "
                        "its own, but this chassis gives you a real place to log in. "
                        "The templates, profiles and identity pools, which are the "
                        "saved server configurations and the stock of addresses they "
                        "draw on, are kept here too. This module is also what notices a "
                        "sled being pushed in and starts applying the slot's profile "
                        "to it. One chassis acting as lead can manage a group of up to "
                        "20 chassis from a single console."
                    ),
                    expert=(
                        "The active MX9002m; a redundant active/standby pair sits in "
                        "the rear bottom row. Runs OME-Modular, the console and API for "
                        "sleds, I/O modules, fans and power. Templates, profiles and "
                        "identity pools live here, and it detects insertion and starts "
                        "profile deployment. A lead chassis manages a group of up to "
                        "20."
                    ),
                )
            ),
        ),
        ChassisRegion(
            id="mm-2", kind="management", label="MX9002m · 2",
            x=17, y=2, w=14, h=7,
            description=(
                L(
                    standard=(
                        "The standby management module. It holds a synchronised "
                        "copy of what the active one knows, including the "
                        "profiles and the identity reservations, and takes over "
                        "if the active module fails. Losing a management module "
                        "does not stop the sleds: they keep running. That they "
                        "also keep their addresses, because the identities were "
                        "written into each sled when its profile was deployed, "
                        "is this twin's reading and not a line from Dell's guide."
                    ),
                    novice=(
                        "This is the management module that waits in reserve. It keeps "
                        "an up-to-date copy of everything the active one knows, "
                        "including the profiles and the record of which addresses are "
                        "set aside for which slot. If the active module fails, this one "
                        "takes over. Losing a management module does not stop the "
                        "sleds. They keep running. This twin also reads it that they "
                        "keep their addresses, because the addresses were written into "
                        "each sled when its profile was applied. That last point is "
                        "this twin's own reading and is not a line from Dell's guide."
                    ),
                    expert=(
                        "The standby module: a synchronised copy of profiles and "
                        "identity reservations, taking over on failure. Sleds keep "
                        "running through a module loss. That they also keep their "
                        "addresses, written in at deployment, is this twin's reading "
                        "and not Dell's text."
                    ),
                )
            ),
        ),
        ChassisRegion(
            id="identity-pool", kind="pool", label="Identity pool",
            x=33, y=2, w=14, h=7,
            description=(
                L(
                    standard=(
                        "The identity pool: ranges of virtual MAC addresses, "
                        "Fibre Channel WWNs and, if used, iSCSI and FCoE "
                        "identities, defined once by an administrator in "
                        "OME-Modular. When a profile is made from a template tied "
                        "to the pool, the profile reserves the identities it "
                        "needs. The reservation belongs to the profile, and with "
                        "a slot profile, to the slot. It is not returned when the "
                        "sled is pulled; it is returned only when the profile is "
                        "detached. The addresses this twin shows are illustrative "
                        "and use a locally administered range."
                    ),
                    novice=(
                        "The identity pool is a stock of addresses that an "
                        "administrator sets up once in OME-Modular, the chassis's "
                        "management console. It holds ranges of virtual MAC addresses, "
                        "which are Ethernet addresses chosen by the administrator in "
                        "place of the factory ones. It holds WWNs, the matching "
                        "addresses for Fibre Channel storage. And, if they are used, it "
                        "holds addresses for two other storage methods, iSCSI and "
                        "FCoE. When a profile is made from a template that is tied to "
                        "the pool, the profile sets aside the addresses it needs. Those "
                        "addresses belong to the profile, and when the profile is "
                        "attached to a slot, they belong to the slot. Pulling the sled "
                        "out does not return them to the pool. They go back only when "
                        "the profile is detached. The addresses shown in this twin are "
                        "examples. They come from a range reserved for addresses that "
                        "organisations assign themselves."
                    ),
                    expert=(
                        "The identity pool: ranges of virtual MACs, FC WWNs and, if "
                        "used, iSCSI and FCoE identities, defined once in OME-Modular. "
                        "A pool-bound profile reserves what it needs; the reservation "
                        "belongs to the profile, hence the slot, and is released only "
                        "on detach, not on a pull. Addresses shown are illustrative, "
                        "from a locally administered range."
                    ),
                )
            ),
        ),
        *[r for idx in SLOTS for r in _lane(idx)],
        _strip("iom-a1", "fabric", "Fabric A1", 50, 4, _IOM_A_DESC),
        _strip("iom-a2", "fabric", "Fabric A2", 55, 4, _IOM_A_DESC),
        _strip("iom-b1", "fabric", "Fabric B1", 60, 4, _IOM_B_DESC),
        _strip("iom-b2", "fabric", "Fabric B2", 65, 4, _IOM_B_DESC),
        _strip(
            "main-db", "distribution", "Main DB", 72, 3,
            (
                "The main distribution board (Dell's manuals shorten it to "
                "Main DB): the board inside the chassis that carries power "
                "from the supplies to the sleds and the management signals "
                "between them and the management modules. It is also how "
                "Fabric C reaches the sleds. Dell's owner's manual says "
                "Fabric C is connected on the Main DB between sleds at the "
                "front and I/O modules at the rear; another Dell document "
                "calls the same thing a midplane for Fabric C. So the "
                "accurate form of the famous claim is that the MX7000 has "
                "no midplane for its Ethernet fabrics. The map draws the "
                "board only in Fabric C's path. In the real chassis it "
                "also feeds every sled its power."
            ),
        ),
        _strip("iom-c1", "storagefabric", "Fabric C1", 77, 4, _IOM_C_DESC),
        _strip("iom-c2", "storagefabric", "Fabric C2", 82, 4, _IOM_C_DESC),
        _strip(
            "san", "external", "SAN array", 90, 8,
            (
                "A storage array outside the chassis, reached over Fibre "
                "Channel from the Fabric C modules. It is not part of the "
                "MX7000; it is drawn because the replacement story ends "
                "here. Each sled in this build has no operating system on "
                "its own drives. It boots from a volume on the array, an "
                "arrangement called boot from SAN (storage area network). "
                "The array presents each volume only to the WWN it was "
                "told to, so a sled that arrives with a different WWN "
                "sees nothing. A sled that arrives with the slot's WWN "
                "sees the old sled's boot volume and starts from it. The "
                "PowerStore and PowerMax twins in this repo are arrays of "
                "this kind."
            ),
        ),
        ChassisRegion(
            id="fans", kind="cooling", label="Nine shared fans",
            x=2, y=57, w=46, h=5,
            description=(
                L(
                    standard=(
                        "The chassis's nine hot-swap fans, folded into one block: "
                        "five at the rear that cool the sleds and four at the "
                        "front that cool the I/O and management modules. No sled "
                        "has fans of its own. The consequences of sharing them, "
                        "including one busy sled raising fan power for all eight, "
                        "are the subject of the PhysicsMX7000 app and are not "
                        "repeated here. In this trace the fans run on every step "
                        "and matter in one way: pulling a sled does not stop them."
                    ),
                    novice=(
                        "The chassis has nine fans, drawn here as one block. Each can "
                        "be replaced while the chassis is running, which is called "
                        "hot-swap. Five at the back cool the sleds, and four at the "
                        "front cool the I/O and management modules. No sled has fans of "
                        "its own. Sharing fans has consequences. For example, one busy "
                        "sled raises the power spent on fans for all eight. The "
                        "PhysicsMX7000 app covers those, and they are not repeated "
                        "here. In this trace the fans run on every step, and they "
                        "matter in one way: pulling a sled out does not stop them."
                    ),
                    expert=(
                        "Nine hot-swap fans as one block: five rear for the sleds, four "
                        "front for the I/O and management modules. Sleds have none. "
                        "Shared-fan effects are in PhysicsMX7000. Here they run on "
                        "every step, and a sled pull does not stop them."
                    ),
                )
            ),
        ),
        ChassisRegion(
            id="psus", kind="power", label="Six pooled power supplies",
            x=50, y=57, w=48, h=5,
            description=(
                L(
                    standard=(
                        "Up to six 3,000 W hot-swap power supplies, pooled: none "
                        "belongs to a sled, and all of them feed the main "
                        "distribution board. How many are needed, and which "
                        "redundancy policy survives the loss of a supply or of a "
                        "whole feed, is arithmetic the PhysicsMX7000 app runs "
                        "live. Here they are on throughout. A sled swap is done "
                        "with the chassis powered."
                    ),
                    novice=(
                        "The chassis takes up to six power supplies of 3,000 watts "
                        "each, and each can be replaced while the chassis runs. They "
                        "are pooled. None of them belongs to a particular sled. All of "
                        "them feed the main distribution board, the part that carries "
                        "power to everything in the chassis. How many supplies are "
                        "needed, and which backup arrangement keeps things running if "
                        "one supply or a whole incoming power feed is lost, is "
                        "arithmetic the PhysicsMX7000 app works through live. In this "
                        "twin they are simply on the whole time. A sled is swapped with "
                        "the chassis powered on."
                    ),
                    expert=(
                        "Up to six pooled 3,000 W hot-swap supplies feeding the main "
                        "distribution board. Sizing and redundancy policy are worked in "
                        "PhysicsMX7000. Here they are on throughout; sleds are swapped "
                        "with the chassis powered."
                    ),
                )
            ),
        ),
    ],
    stats=[
        Stat(label="Chassis", value="7U, eight single-width bays (four drawn)"),
        Stat(label="Shared plant", value="9 fans, up to 6x 3,000 W power supplies"),
        Stat(label="Management", value="2x MX9002m running OME-Modular"),
        Stat(label="I/O fabrics", value="A and B Ethernet, C storage; two modules each"),
        Stat(label="Fabrics A and B", value="Direct orthogonal connectors, no midplane"),
        Stat(label="Fabric C", value="Fibre Channel or SAS, across the main distribution board"),
        Stat(label="Slot profile", value="The slot owns the settings and the virtual MACs and WWNs"),
        Stat(label="Sled replaced", value="Profile deployed automatically on insert"),
        Stat(label="Availability", value="Shipping since September 2018"),
    ],
    sources=[
        SourceLink(
            label="Dell OpenManage Enterprise-Modular Edition for PowerEdge MX7000 User's Guide, version 1.10.2, third-party mirror (slot and device profiles; automatic deployment on insert; rip and replace). Read through search excerpts; the page itself refused automated fetches",
            url="https://www.manualowl.com/m/Dell/PowerEdge-MX7000/Manual/592707?page=50",
        ),
        SourceLink(
            label="Dell white paper: PowerEdge MX7000 Templates and Profiles (identity pools, profile operations). Not opened: HTTP 403",
            url="https://downloads.dell.com/manuals/common/DellEMC_MX7000_Templates_Profiles.pdf",
        ),
        SourceLink(
            label="Dell Direct from Development tech note: PowerEdge MX7000 Direct Orthogonal Connectors. Read through search excerpts; the link now redirects",
            url="https://infohub.delltechnologies.com/p/direct-from-development-poweredge-mx7000-direct-orthogonal-connectors/",
        ),
        SourceLink(
            label="ServeTheHome: In-depth Dell EMC PowerEdge MX Review, January 2019 (no midplane, sleds connect directly to fabric modules, fans, six 3 kW supplies)",
            url="https://www.servethehome.com/in-depth-dell-emc-poweredge-mx-review-hands-on-with-a-woweredge/2/",
        ),
        SourceLink(
            label="Blades Made Simple: A First Look at the Dell EMC PowerEdge MX, August 2018 (Fabrics A, B and C; sled models; Fabric Switching Engine and Expander Module; availability)",
            url="https://bladesmadesimple.com/2018/08/a-first-look-at-the-dell-emc-poweredge-mx/",
        ),
        SourceLink(
            label="StorageReview: Dell EMC Launches PowerEdge MX, August 2018 (no midplane; worldwide availability September 12, 2018). Read through search excerpts",
            url="https://www.storagereview.com/dell_emc_launches_poweredge_mx",
        ),
        SourceLink(
            label="Dell Networking MX9116n spec sheet (SmartFabric Services: VLAN settings integrated with server deployment templates; 20-chassis management group). Read through search excerpts",
            url="https://i.dell.com/sites/csdocuments/Product_Docs/en/DellEMCNetworkingMX9116nSpecSheet.pdf",
        ),
        SourceLink(
            label="Dell PowerEdge MX Networking Deployment Guide: Scalable Fabric Architecture (up to ten chassis in one fabric). Read through search excerpts",
            url="https://infohub.delltechnologies.com/en-us/l/dell-poweredge-mx-networking-deployment-guide-1/scalable-fabric-architecture-62/",
        ),
    ],
)


# The landing page's prose, leveled by the same mechanism as everything
# else; the frontend renders whatever it is sent.
REPLACE_INTRO_TITLE = L(
    novice="A broken computer is swapped for a new one, and the network never learns the difference",
    plain="Replacing a sled: the new one takes over the old one's settings and addresses",
    standard="A sled is replaced, and its identity stays with the slot",
    technical="MX7000 trace: slot-3 fault, pull, insert, automatic profile deployment, same vMAC and vWWN",
    expert="MX7000 slot-profile rip and replace",
)

REPLACE_INTRO = L(
    novice=(
        "This chassis holds server computers on trays called sleds. Each "
        "numbered slot keeps a saved copy of its sled's settings and "
        "network addresses. Play the timeline. Four sleds are working. One "
        "breaks. A person pulls it out and pushes in a new one, and that "
        "is the last thing a person does. The chassis copies the slot's "
        "saved settings and addresses into the new sled, which takes a "
        "while, and the new sled then starts up as if it were the old "
        "one. Three counters at the side stay at zero the whole time: "
        "addresses that changed, settings somebody had to type in again, "
        "and neighbouring sleds that were bothered."
    ),
    plain=(
        "In an MX7000, a server's configuration and its network and "
        "storage addresses can be attached to a slot as a profile. The "
        "trace shows what that buys. Four sleds are running. The sled in "
        "slot 3 fails and is pulled; the slot keeps its profile and its "
        "addresses. A replacement is inserted, and the chassis deploys the "
        "profile to it automatically, which is the longest stage. The new "
        "sled logs in to the network and the storage array with the old "
        "addresses and boots the same operating system. Three counters "
        "stay at zero: identities changed, settings re-entered, and "
        "neighbours disturbed."
    ),
    standard=(
        "In OpenManage Enterprise Modular a profile, holding a server's "
        "settings and its virtual MAC addresses and WWNs, can be attached "
        "to a slot. Dell's guide says the slot then owns it, and that a "
        "server inserted into the slot gets it deployed automatically. "
        "The trace tests that. The sled in slot 3 halts on a hardware "
        "fault and is pulled; its service tag leaves, its addresses do "
        "not. A replacement with a different service tag and different "
        "factory addresses is seated. The management module deploys the "
        "slot's profile to it, the long stage, and the sled then logs in "
        "to the fabrics as the server the network and the array already "
        "know. Watch slots 1, 2 and 4: nothing about them moves. Dell "
        "publishes the behaviour; the timings, and booting from a SAN "
        "volume so that no drive has to move, are this twin's choices."
    ),
    technical=(
        "Trace of a slot-profile rip and replace: four slots with "
        "profiles attached and 16 pool identities reserved; slot 3 faults "
        "and is pulled (reservations kept); a new service tag is seated "
        "and inventoried; automatic profile deployment (max dwell); FLOGI "
        "with the slot's WWPNs, same VLANs on the same server-facing "
        "ports; boot from the same SAN LUN. identitiesChanged, "
        "settingsReEntered and neighboursDisturbed are computed and are 0 "
        "on every step."
    ),
    expert=(
        "Slot 3: fault, pull, insert, auto-deploy, FLOGI with the same "
        "vWWPNs, SAN boot. Three counters at 0 throughout."
    ),
)
