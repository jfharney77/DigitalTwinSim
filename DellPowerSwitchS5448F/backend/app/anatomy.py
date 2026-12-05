"""Rack-map data: a pair of PowerSwitch S5448F-ON leaves and what hangs off them.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized: four servers stand for the 48 a pair can dual-home, two spines for
however many the fabric has (project scope guardrail: a correct mental model
over real counts).

Top to bottom, the map reads as the path a frame takes out of the rack, and
the middle of it is the lesson:

* the **spines** and the **uplink band** of routed 400 GbE links;
* the **two leaves**, drawn as mirror-image equals, with the **VLT
  interconnect** between them and the smaller **heartbeat** path under it;
* the **logical switch**: the one LACP partner every server believes it is
  cabled to. It is the only thing under the leaves that spans both of them,
  and it is not a box anyone can buy;
* one **bond** per server, and the **servers** themselves.

The geometry lessons, all pinned by tests: the leaves are identical and
mirrored, because neither is privileged; the interconnect sits strictly
between them; the logical switch spans both leaves and sits between them and
every bond; every server has exactly one bond directly above it; and the
cables from each bond to *both* leaves are derived from region kinds by the
frontend.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import FabricAnatomy, FabricRegion, Photo, SourceLink, Stat

PAIR_ILLO = Photo(
    url="/s5448f-pair.svg",
    caption=(
        "What is cabled and what the server sees: two leaves with a server's "
        "two cables going to both, beside the single switch the server's "
        "bond believes it is talking to."
    ),
    credit="Schematic illustration by this project — not a Dell product image",
)

_SPINE_DESC = L(
    standard=(
        "A spine switch: the layer above the leaves that joins this rack to "
        "every other rack. Each leaf has its own routed 400 GbE uplinks to every "
        "spine, so when one leaf is out the rack still reaches the fabric "
        "through the other, at half the uplink capacity. The spines are not part "
        "of the pair and need no special configuration for it; they see two "
        "ordinary routers. A small fabric can use S5448F-ON switches here as "
        "well, which Dell's spec sheet lists as an application."
    ),
    novice=(
        "A spine switch belongs to the layer above the leaf switches. It "
        "joins this rack to every other rack. Each leaf has its own "
        "400-gigabit uplinks to every spine. So when one leaf is out of "
        "action, the rack still reaches the rest of the network through "
        "the other leaf, with half the uplink capacity. The spines are "
        "not part of the pair and need no special settings for it. To "
        "them the two leaves are just two ordinary routers. A small "
        "network can use S5448F-ON switches as its spines too; Dell's "
        "spec sheet lists that as a use."
    ),
    expert=(
        "The layer joining racks. Each leaf has its own routed 400 GbE "
        "uplinks to every spine, so one leaf out leaves half the uplink "
        "capacity. Spines see two ordinary routers and need no pairing "
        "configuration. S5448F-ON can serve here too (Dell)."
    ),
)

_SERVER_DESC = L(
    standard=(
        "A dual-homed server, standing for one of up to 48 under this pair. It "
        "has two 100 GbE ports and runs one cable to each leaf. The server knows "
        "nothing about the pair: it runs an ordinary LACP bond (Link Aggregation "
        "Control Protocol, IEEE 802.3ad), which is designed for two cables to "
        "one switch. A VxRail node, a PowerStore appliance port pair or any "
        "host with a standard bond is cabled this way."
    ),
    novice=(
        "A server with two network connections, standing for one of up to "
        "48 under this pair of switches. It has two 100-gigabit ports and "
        "runs one cable to each switch. The server knows nothing about "
        "there being a pair. It joins its two cables in the ordinary, "
        "standard way, called an LACP bond (Link Aggregation Control "
        "Protocol, IEEE 802.3ad). That method was designed for two cables "
        "going to one switch. A VxRail node, a pair of ports on a "
        "PowerStore appliance, or any computer with a standard bond is "
        "cabled like this."
    ),
    expert=(
        "One of up to 48 dual-homed servers: two 100 GbE ports, one cable "
        "per leaf, an ordinary 802.3ad LACP bond with no knowledge of the "
        "pair. A VxRail node or a PowerStore port pair is cabled this "
        "way."
    ),
)

_BOND_DESC = L(
    standard=(
        "The server's bond: two physical links presented to the operating "
        "system as one interface. LACP will only bundle links whose far ends "
        "report the same system identity, which is why the two leaves must "
        "answer with one shared MAC address. While both links are up the bond "
        "carries 200 Gb/s; with one link it carries 100 Gb/s and stays up. The "
        "bond goes down only if both links do."
    ),
    novice=(
        "The bond is the server's two network cables joined so that its "
        "operating system sees them as a single connection. The standard "
        "method for this, LACP, will only join cables whose far ends "
        "report the same identity. That is why the two switches must "
        "answer with one shared address. While both cables are working "
        "the bond carries 200 gigabits a second. With one cable it "
        "carries 100 gigabits a second and stays up. The bond goes down "
        "only if both cables do."
    ),
    expert=(
        "Two links presented as one interface. LACP bundles only links "
        "reporting one system identity, hence the leaves' shared MAC. 200 "
        "Gb/s with both members, 100 Gb/s with one; down only if both "
        "are."
    ),
)


def _server(i: int) -> list[FabricRegion]:
    x = 6 + 23 * (i - 1)
    return [
        FabricRegion(
            id=f"bond-s{i}", kind="bond", label=f"Bond {i}",
            x=x, y=45, w=19, h=5, description=_BOND_DESC,
        ),
        FabricRegion(
            id=f"server-s{i}", kind="server", label=f"Server {i}",
            x=x, y=53, w=19, h=10, description=_SERVER_DESC,
        ),
    ]


def _leaf(letter: str, x: float) -> FabricRegion:
    other = "B" if letter == "a" else "A"
    return FabricRegion(
        id=f"leaf-{letter}", kind="leaf", label=f"Leaf {letter.upper()} · S5448F-ON",
        x=x, y=20, w=34, h=14,
        description=L(
            standard=(
                "One PowerSwitch S5448F-ON: 1RU, 48 ports of 100 GbE (SFP56-DD) "
                "facing the servers and 8 ports of 400 GbE (QSFP56-DD) facing up, "
                "plus two 10 GbE SFP+ ports. Dell's spec sheet gives a 16 Tb/s "
                "full-duplex switch fabric, which is exactly every port at full "
                "rate in both directions: (48 x 100 + 8 x 400) x 2. It has two "
                "hot-swap power supplies and six fan trays, and boots through "
                "ONIE into SmartFabric OS10 or Enterprise SONiC. Dell does not "
                "name the switching chip; the sheet says only that its pipeline "
                "is programmable in NPL, Broadcom's language. In this twin two "
                "of the eight 400 GbE ports go to the interconnect and six to "
                f"the spines (illustrative). Leaf {other} is its identical peer: "
                "the pair has a primary and a secondary role, but the role "
                "decides only who speaks for the pair in control protocols, "
                "never who forwards traffic."
            ),
            novice=(
                "One PowerSwitch S5448F-ON, a network switch one rack unit "
                "high, the thinnest standard size. It has 48 ports at 100 "
                "gigabits a second facing the servers, 8 ports at 400 gigabits "
                "a second facing up towards the rest of the network, and two "
                "10-gigabit ports. Dell's spec sheet says the switch can move "
                "16 terabits a second. That is exactly every port running at "
                "full speed in both directions: (48 x 100 + 8 x 400) x 2. It "
                "has two power supplies and six fan trays that can be swapped "
                "while it runs. It starts through a small installer called "
                "ONIE into one of two operating systems, SmartFabric OS10 or "
                "Enterprise SONiC. Dell does not name the chip that does the "
                "switching; the sheet says only that its behaviour can be "
                "programmed in NPL, a language from Broadcom. In this twin, "
                "two of the eight 400-gigabit ports link the two switches "
                "together and six go up to the spines, an illustrative split. "
                f"Leaf {other} is its identical partner. One of the pair is "
                "called the primary and the other the secondary. That role "
                "only decides which one speaks for the pair when control "
                "messages are exchanged. It never decides which one passes "
                "traffic, because both always do."
            ),
            expert=(
                "S5448F-ON, 1RU: 48 x 100 GbE SFP56-DD down, 8 x 400 GbE "
                "QSFP56-DD up, 2 x 10 GbE SFP+. 16 Tb/s full duplex is every "
                "port at line rate both ways. Dual hot-swap PSUs, six fan "
                "trays, ONIE into OS10 or Enterprise SONiC. Chip unnamed; "
                "NPL-programmable. Here two 400 GbE ports form the VLTi and "
                f"six go to the spines (illustrative). Leaf {other} is the "
                "peer; primary and secondary are control-plane roles only."
            ),
        ),
    )


ANATOMY = FabricAnatomy(
    id="s5448f",
    name="PowerSwitch S5448F-ON · a leaf pair",
    vendor="Dell Technologies",
    form_factor="1RU data-centre leaf / top-of-rack switch, deployed in pairs",
    generation="48 x 100 GbE + 8 x 400 GbE · shipping (Dell spec sheet dated 2022)",
    year=2022,
    width=100,
    height=66,
    photo=PAIR_ILLO,
    overview=L(
        novice=(
            "A server in a data centre usually has two network cables, so "
            "that one can fail without cutting it off. The simplest way to "
            "use two cables is to join them into a bond: one connection made "
            "of two wires. But the standard way of bonding expects both "
            "wires to end on the same switch, the box that passes data "
            "between computers, and if that one switch is turned off both "
            "wires go dead together. This twin shows how two Dell "
            "PowerSwitch S5448F-ON switches solve that. They sit at the top "
            "of a rack, talk to each other over their own cables, and agree "
            "to answer every server with the same identity. Each server "
            "runs one cable to each switch and believes it is plugged into "
            "a single switch. Now either switch can be turned off, for a "
            "software upgrade or because it failed, and each server simply "
            "loses one of its two wires. The cost is real and the twin "
            "counts it: while one switch is out, the rack has half its "
            "network capacity. The map draws the two real switches, and "
            "under them the one imaginary switch the servers think they see."
        ),
        plain=(
            "The S5448F-ON is a Dell 1RU data-centre switch with 48 ports "
            "of 100 GbE for servers and 8 ports of 400 GbE for uplinks. It "
            "is normally installed in pairs at the top of a rack. The two "
            "switches form a VLT domain (Virtual Link Trunking, in Dell's "
            "SmartFabric OS10; Enterprise SONiC calls the same idea MC-LAG) "
            "and answer each server's bond with one shared identity, so a "
            "server with one cable to each switch sees a single switch. "
            "Either switch can then be reloaded for an upgrade without any "
            "server's bond going down. What the rack gives up is capacity: "
            "with one switch out, every bond runs on one cable and the rack "
            "has half its uplinks. The map shows the two leaves, the links "
            "between them, and the single logical switch the servers see."
        ),
        standard=(
            "The PowerSwitch S5448F-ON is a 1RU leaf: 48 x 100 GbE "
            "(SFP56-DD) down, 8 x 400 GbE (QSFP56-DD) up, and a 16 Tb/s "
            "full-duplex fabric, running SmartFabric OS10 or Enterprise "
            "SONiC. The lesson is what two of them do together. A server's "
            "LACP bond (link aggregation, IEEE 802.3ad) will only bundle "
            "links that end on one partner. Two leaves in a VLT domain "
            "(Virtual Link Trunking; MC-LAG in SONiC) share state over an "
            "interconnect, the VLTi, and answer LACP with one system MAC, "
            "so a server cabled to both sees a single partner. Either leaf "
            "can be reloaded and the bond stays up on the other. The price "
            "is capacity: bonds run at half rate and the rack has half its "
            "uplinks until the leaf is back and its delay-restore timer "
            "has run. The map draws the two leaves as equals, the VLTi and "
            "heartbeat between them, and beneath them the one logical "
            "switch every bond believes it is attached to."
        ),
        technical=(
            "S5448F-ON: 1RU, 48 x 100G SFP56-DD (2 x 50G PAM4) + 8 x 400G "
            "QSFP56-DD + 2 x SFP+, 16 Tb/s full duplex, 2.6 Bpps, OS10 or "
            "Enterprise SONiC over ONIE. Paired as a VLT domain (MC-LAG in "
            "SONiC): VLTi port channel for state sync and failover "
            "forwarding, heartbeat over OOB management, non-preemptive "
            "primary/secondary election, shared vlt-mac as the LACP actor "
            "system ID so a dual-homed bond sees one partner. Reloading a "
            "peer drops each VLT LAG to one member; on return, "
            "delay-restore (90 s default per Dell's VLT guide) holds its "
            "VLT ports down while tables sync. Cost: 50% of server-facing "
            "and uplink capacity for the duration. Map: mirrored leaves, "
            "VLTi and backup between, logical switch spanning both."
        ),
        expert=(
            "1RU 48 x 100G + 8 x 400G leaf, 16 Tb/s. VLT / MC-LAG pair: "
            "shared LACP system ID, VLTi + OOB heartbeat, non-preemptive "
            "roles, delay-restore on rejoin. Peer reload: LAGs at one "
            "member, 50% capacity, no bond down."
        ),
    ),
    regions=[
        FabricRegion(
            id="spine-1", kind="spine", label="Spine 1",
            x=14, y=2, w=30, h=8, description=_SPINE_DESC,
        ),
        FabricRegion(
            id="spine-2", kind="spine", label="Spine 2",
            x=56, y=2, w=30, h=8, description=_SPINE_DESC,
        ),
        FabricRegion(
            id="uplinks", kind="uplink", label="Routed 400 GbE uplinks",
            x=6, y=13, w=88, h=4,
            description=L(
                standard=(
                    "The uplinks from the leaves to the spines. Each leaf has "
                    "eight 400 GbE QSFP56-DD ports. In this twin six per leaf "
                    "run to the spines and two form the interconnect, an "
                    "illustrative split: 2,400 Gb/s of uplink per leaf against "
                    "4,800 Gb/s of server ports, a 2:1 oversubscription. These "
                    "are ordinary routed links. The pairing below them is a "
                    "Layer 2 arrangement for the servers and does not reach "
                    "this far up; when a leaf reloads, the spines simply lose "
                    "a routing neighbour and send everything to the other."
                ),
                novice=(
                    "These are the links from the leaf switches up to the spine "
                    "switches. Each leaf has eight 400-gigabit ports. In this twin, "
                    "six on each leaf run to the spines and two form the link between "
                    "the pair; that split is an example. It gives each leaf 2,400 "
                    "gigabits a second going up, against 4,800 gigabits a second of "
                    "ports facing the servers. The servers could offer twice what the "
                    "uplinks carry, a ratio called 2 to 1 oversubscription. These are "
                    "ordinary routed links. The pairing beneath them is an "
                    "arrangement made for the servers and does not reach this far up. "
                    "When a leaf restarts, the spines simply lose one neighbour and "
                    "send everything to the other leaf."
                ),
                expert=(
                    "Six of eight 400 GbE QSFP56-DD ports per leaf to the spines, two "
                    "to the interconnect (illustrative): 2,400 Gb/s against 4,800 "
                    "Gb/s, 2:1. Ordinary routed links; the Layer 2 pairing stops "
                    "below them, and a reloading leaf is just a lost routing "
                    "neighbour."
                ),
            ),
        ),
        _leaf("a", 6),
        FabricRegion(
            id="vlti", kind="interconnect", label="VLTi",
            x=42, y=21, w=16, h=5,
            description=L(
                standard=(
                    "The VLT interconnect (VLTi): "
                    + term("VLTi", "the direct links between the two leaves")
                    + ", here two 400 GbE ports per leaf (illustrative). "
                    "The leaves use it to keep their MAC and ARP tables "
                    "identical and to carry traffic that arrives at one leaf "
                    "for a server whose link to that leaf is down. Dell's "
                    "guidance is a static port channel on dedicated ports, "
                    "never 1 GbE. In Enterprise SONiC the equivalent is the "
                    "MC-LAG peer link. If the VLTi fails while both leaves are "
                    "alive, the secondary shuts its server-facing ports so the "
                    "two cannot disagree: half the capacity, and still no bond "
                    "down."
                ),
                novice=(
                    "The VLT interconnect, or VLTi, is the direct link between the "
                    "two switches of the pair. Here it is two 400-gigabit ports on "
                    "each switch, an illustrative choice. The switches use it for two "
                    "things. They keep their tables of where every computer is "
                    "identical. And they pass along data that arrives at one switch "
                    "for a server whose cable to that switch is down. Dell's guidance "
                    "is to use dedicated ports joined in a fixed group, and never "
                    "1-gigabit links. In Dell's SONiC software the same thing is "
                    "called the MC-LAG peer link. If this link fails while both "
                    "switches are alive, the secondary switch shuts its server-facing "
                    "ports so the two cannot disagree. The rack then has half its "
                    "capacity, and still no bond goes down."
                ),
                expert=(
                    "The direct inter-leaf links, here two 400 GbE ports per leaf "
                    "(illustrative). Synchronises MAC and ARP tables and carries "
                    "traffic for servers whose link to the receiving leaf is down. A "
                    "static port channel on dedicated ports, never 1 GbE; SONiC's "
                    "MC-LAG peer link. On VLTi failure with both alive, the secondary "
                    "shuts its server-facing ports."
                ),
            ),
        ),
        FabricRegion(
            id="heartbeat", kind="backup", label="Heartbeat",
            x=44, y=29, w=12, h=4,
            description=L(
                standard=(
                    "The backup link: a heartbeat between the leaves that does "
                    "not use the VLTi. Dell recommends running it over the "
                    "out-of-band management network, and its default interval "
                    "in OS10 is 30 seconds. It carries no traffic and no table "
                    "state. Its one job is to answer a question the VLTi cannot "
                    "answer about itself: when the VLTi goes quiet, is the "
                    "other leaf dead, or only the link to it? The answer "
                    "decides whether the surviving leaf takes over alone or the "
                    "secondary steps back. Enterprise SONiC's MC-LAG calls its "
                    "counterpart the keepalive session."
                ),
                novice=(
                    "The heartbeat is a backup 'are you there' check between the two "
                    "switches that does not use the VLTi, the direct link between "
                    "them. Dell recommends running it over the separate network used "
                    "for managing equipment. In OS10 it checks every 30 seconds "
                    "unless changed. It carries no user data and none of the "
                    "switches' tables. It has one job, which is to answer a question "
                    "the VLTi cannot answer about itself. When the VLTi goes quiet, "
                    "is the other switch dead, or is it only the link to it? The "
                    "answer decides whether the surviving switch takes over alone or "
                    "the secondary steps back. Dell's SONiC software calls its "
                    "version the keepalive session."
                ),
                expert=(
                    "Liveness check independent of the VLTi, recommended over "
                    "out-of-band management; 30 s default in OS10. No traffic, no "
                    "table state. Distinguishes a dead peer from a dead VLTi, which "
                    "decides takeover versus the secondary stepping back. SONiC: the "
                    "keepalive session."
                ),
            ),
        ),
        _leaf("b", 60),
        FabricRegion(
            id="logical-switch", kind="logical",
            label="One logical switch · the LACP partner every server sees",
            x=6, y=37, w=88, h=5,
            description=L(
                standard=(
                    "This is not hardware. It is what the pair looks like from "
                    "below: one LACP partner with one system MAC address (the "
                    "vlt-mac in OS10, the MC-LAG system MAC in SONiC), reached "
                    "over two cables. Because both leaves answer with that one "
                    "identity, a server's standard bond accepts a link to each "
                    "of them as members of the same group. Dell's reference "
                    "architecture notes that the shared MAC is optional and "
                    "that without it the surviving leaf's port channels flap "
                    "when the primary fails, so this twin configures it. The "
                    "band spans both leaves on the map because it is made of "
                    "both, and it stays lit while either one is forwarding."
                ),
                novice=(
                    "This is not a piece of hardware. It is how the pair of switches "
                    "looks to a server below: one partner, with one identity, reached "
                    "over two cables. That identity is a single address, called the "
                    "vlt-mac in OS10 and the MC-LAG system MAC in SONiC. Because both "
                    "switches answer with it, a server's ordinary bond accepts a "
                    "cable to each of them as two parts of the same connection. "
                    "Dell's reference design notes that the shared address is "
                    "optional, and that without it the connections on the surviving "
                    "switch drop and come back when the primary fails. So this twin "
                    "sets it. The band is drawn across both switches on the map "
                    "because it is made of both, and it stays lit while either one is "
                    "passing traffic."
                ),
                expert=(
                    "Not hardware: the single LACP partner and system MAC (vlt-mac in "
                    "OS10, MC-LAG system MAC in SONiC) the pair presents. The shared "
                    "MAC is optional per Dell, but without it the survivor's port "
                    "channels flap on primary failure, so the twin configures it. Lit "
                    "while either leaf forwards."
                ),
            ),
        ),
        *[r for i in range(1, 5) for r in _server(i)],
    ],
    stats=[
        Stat(label="Form factor", value="1RU, 11.67 kg with PSUs and fans (Dell)"),
        Stat(label="Server-facing ports", value="48 x 100 GbE SFP56-DD (also 10/25/50 GbE)"),
        Stat(label="Uplink ports", value="8 x 400 GbE QSFP56-DD, plus 2 x 10 GbE SFP+"),
        Stat(label="Switch fabric", value="16 Tb/s full duplex, 2.6 Bpps (Dell)"),
        Stat(label="Power", value="920 W max, 250 W typical; 2 PSUs, 1+1 (Dell spec sheet)"),
        Stat(label="Cooling", value="6 hot-swap fan trays, either airflow direction"),
        Stat(label="Control plane", value="Intel C3758 8-core, 32 GB DDR4 ECC (Dell)"),
        Stat(label="Network OS", value="SmartFabric OS10 or Enterprise SONiC, via ONIE"),
        Stat(label="Pairing", value="VLT (OS10) or MC-LAG (SONiC): two peers per domain"),
        Stat(label="Delay-restore", value="90 s default in OS10 (Dell VLT guide)"),
        Stat(label="Switching chip", value="Not named by Dell (NPL-programmable pipeline)"),
    ],
    sources=[
        SourceLink(
            label="Dell — PowerSwitch S5448F-ON spec sheet (2022; read from a reseller's copy of Dell's PDF): ports, 16 Tb/s, power, CPU, OS options, VLT",
            url="https://www.netsolutionworks.com/datasheets/dell-emc-powerswitch-s5448f-on-spec-sheet.pdf",
        ),
        SourceLink(
            label="Dell support — PowerSwitch S5448F-ON Warnings and Specifications (ports, 6 fan modules, 2 PSUs, weight)",
            url="https://www.dell.com/support/manuals/en-us/networking-s5448f-on/s5448f_on_warnings_pub",
        ),
        SourceLink(
            label="Dell KB 000317732 — SmartFabric OS10 Virtual Link Trunking Layer 2 Reference Architecture (VLTi, 30 s heartbeat, vlt-mac, non-preemptive election)",
            url="https://www.dell.com/support/kbdoc/en-ca/000317732/smartfabric-os10-virtual-link-trunking-layer-2-reference-architecture",
        ),
        SourceLink(
            label="Dell InfoHub — SmartFabric OS10 VLT Reference Architecture Guide, best practices (delay-restore 90 s default, OOB backup link; read through search excerpts only)",
            url="https://infohub.delltechnologies.com/en-us/l/dell-emc-smartfabric-os10-virtual-link-trunking-reference-architecture-guide-1/best-practices-for-vlt-deployment-3/",
        ),
        SourceLink(
            label="Dell support video — Upgrade SmartFabric OS10 in VLT using SCP (one switch at a time, secondary first; read through search excerpts only)",
            url="https://www.dell.com/support/contents/en-cy/videos/videoplayer/upgrade-smartfabric-os10-in-vlt-using-scp/6394778993112",
        ),
        SourceLink(
            label="Dell KB 000213968 — SONiC MC-LAG and the keepalive session (peer link, keepalive, MC-LAG system MAC; read through search excerpts only)",
            url="https://www.dell.com/support/kbdoc/en-gp/000213968/sonic-mclag-will-get-affected-when-keepalive-session-status-gets-down?lang=en",
        ),
        SourceLink(
            label="Dell KB 000181766 — Enterprise SONiC Distribution versions (lists the S5448F-ON; read through search excerpts only)",
            url="https://www.dell.com/support/kbdoc/000181766/enterprise-sonic-distribution-versions",
        ),
        SourceLink(
            label="Dell InfoHub — SmartFabric OS10 Switch Configuration Guide for VxRail (a VLT pair as the top-of-rack; title seen, page not opened)",
            url="https://infohub.delltechnologies.com/l/dell-emc-smartfabric-os10-switch-configuration-guide-for-vxrail/vlt-validation-commands-46",
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
PAIR_INTRO_TITLE = L(
    novice="How two switches pretend to be one, so either can be switched off",
    plain="Two switches that look like one to every server",
    standard="Two switches look like one to the server",
    technical="S5448F-ON VLT pair: a peer reload with no bond down",
    expert="VLT peer reload: LAGs degrade, none drop",
)

PAIR_INTRO = L(
    novice=(
        "Watch two switches start up at the top of a rack, agree to act as "
        "one, and connect a rack of servers with two cables each. Then "
        "watch one of the switches get turned off for a software upgrade "
        "and come back. The counter to keep an eye on is bonds down: the "
        "number of servers that lost their network connection. It stays at "
        "zero the whole way through. The counter beside it shows what "
        "would have happened with a single switch, where all 48 servers "
        "would have gone dark. The capacity figure shows the price: for "
        "the few minutes one switch is away, the rack has half its usual "
        "network capacity."
    ),
    plain=(
        "The first half of the trace forms the pair: both S5448F-ON leaves "
        "boot, link to each other, and present one identity to the servers, "
        "whose two-cable bonds then come up. The second half upgrades one "
        "leaf: the new software is staged, the leaf reloads, rejoins, waits "
        "out a safety timer and resumes. Bonds down stays at zero "
        "throughout, where a rack with a single switch would have had 48 "
        "servers offline. Capacity is the cost: it drops to 50% from the "
        "reload until the timer ends."
    ),
    standard=(
        "The trace has two halves. First, two S5448F-ON leaves boot, form a "
        "VLT domain over the interconnect and heartbeat, elect roles and "
        "share one LACP system MAC, and every server's bond comes up with a "
        "member on each leaf. Then the secondary leaf is upgraded: image "
        "staged, reload, rejoin, delay-restore, ports back. Every step "
        "computes each bond's member count from which leaves are "
        "forwarding. Bonds down is zero on every step; the same reload on a "
        "single top-of-rack switch would take all 48 servers offline. The "
        "cost is on the next line: server-facing and uplink capacity both "
        "halve from the reload until delay-restore expires."
    ),
    technical=(
        "Steps 0-5: OS10 boot, VLT domain up (VLTi + OOB heartbeat), "
        "non-preemptive election, shared vlt-mac, VLT LAGs at two members. "
        "Steps 6-12: secondary-first upgrade per Dell guidance. Bond "
        "members = leaves forwarding on VLT ports, so a booted peer inside "
        "delay-restore (90 s default) still counts as zero. bondsDown = 0 "
        "on all steps; single-ToR counterfactual = 48 down during reload. "
        "Capacity 9,600/4,800 Gb/s down and up drops to 4,800/2,400."
    ),
    expert=(
        "VLT pair bring-up, then secondary-first reload: LAG members 2, 1, "
        "2; bondsDown 0; capacity 50% through delay-restore."
    ),
)
