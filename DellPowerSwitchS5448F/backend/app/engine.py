"""Pure pair engine for the PowerSwitch S5448F-ON.

``simulate()`` returns the deterministic trace of two leaves forming a VLT
domain, a rack of dual-homed servers bonding across them, and one leaf being
reloaded for an upgrade and returning. Same purity rule as every other twin
in this repo: no FastAPI, no IO, no timers — the frontend owns the playback
clock, and each ``FabricState`` is plain data.

The one idea is that two switches look like one to the server, so either can
go away without a bond going down. The counters that say so are computed
from which leaves are forwarding, by small pure functions the tests pin
directly:

* A bond has one member per leaf it is cabled to that is *forwarding* on its
  server-facing ports. A leaf that has booted but is still inside its
  delay-restore timer is up and not forwarding, and counts as nothing.
* A bond is down when it had formed and has no member left. ``bonds_down``
  is that count over the rack's servers, and it exists to be 0.
* The counterfactual is the same rack with one top-of-rack switch: every
  server single-homed to the leaf being upgraded. Its servers are offline
  whenever that leaf is not up.
* Capacity is ports times speed over the leaves that are forwarding. It
  halves while one leaf is out. That is the honest cost, and it is computed
  the same way as the hero counter.

Sourced figures: the port counts and speeds, and the 16 Tb/s fabric they add
up to (Dell's spec sheet); the 30 s heartbeat interval and the 90 s
delay-restore default (Dell's OS10 VLT documentation). The split of the
eight 400 GbE ports into two for the interconnect and six for the spines,
the 48-server rack, and every elapsed time are illustrative.
"""

from __future__ import annotations

from .leveling import L
from .models import Arithmetic, FabricState

# --- the constants -----------------------------------------------------------

#: Dell spec sheet: 48 x 100 GbE SFP56-DD and 8 x 400 GbE QSFP56-DD per switch.
SERVER_PORTS = 48
SERVER_PORT_GBPS = 100
UPLINK_PORTS = 8
UPLINK_PORT_GBPS = 400
#: Dell spec sheet: "16Tbps non-blocking (full duplex)".
PUBLISHED_FABRIC_GBPS = 16_000
#: Illustrative: 400 GbE ports per leaf given to the VLT interconnect.
INTERCONNECT_PORTS = 2
#: Dell's OS10 VLT guide: delay-restore default, seconds.
DELAY_RESTORE_SECONDS = 90
#: Dell KB 000317732: heartbeat interval default, seconds.
HEARTBEAT_SECONDS = 30
#: Illustrative: seconds for one leaf to reload and boot the new image.
RELOAD_SECONDS = 300

LEAF_A = "leaf-a"
LEAF_B = "leaf-b"
LEAVES = (LEAF_A, LEAF_B)
SPINES = ("spine-1", "spine-2")
BONDS = tuple(f"bond-s{i}" for i in range(1, 5))
SERVERS_DRAWN = tuple(f"server-s{i}" for i in range(1, 5))

#: Every server is cabled to both leaves. One per server-facing port.
SERVERS = SERVER_PORTS
DUAL_HOMED = LEAVES
#: The counterfactual rack: one top-of-rack switch, and it is the one that
#: gets upgraded.
SINGLE_HOMED = (LEAF_B,)


# --- the arithmetic ----------------------------------------------------------


def switch_fabric_gbps() -> int:
    """Every port at full rate, both directions: Dell's 16 Tb/s."""
    return 2 * (SERVER_PORTS * SERVER_PORT_GBPS + UPLINK_PORTS * UPLINK_PORT_GBPS)


def spine_uplink_ports() -> int:
    """400 GbE ports per leaf left for the spines after the interconnect."""
    return UPLINK_PORTS - INTERCONNECT_PORTS


def bond_members(forwarding: tuple[str, ...], homed_to: tuple[str, ...]) -> int:
    """Member links up in a bond cabled to ``homed_to``: one per leaf that
    is forwarding on its server-facing ports."""
    return len(set(forwarding) & set(homed_to))


def bond_is_down(formed: bool, members: int) -> bool:
    """A bond that formed and has no member left. An unformed bond is not
    'down'; it has not existed yet."""
    return formed and members == 0


def bonds_down(formed: bool, forwarding: tuple[str, ...], homed_to: tuple[str, ...]) -> int:
    """Servers whose bond is down. Every server is cabled alike, so the
    count is all of them or none."""
    return SERVERS if bond_is_down(formed, bond_members(forwarding, homed_to)) else 0


def server_facing_gbps(forwarding: tuple[str, ...]) -> int:
    return len(forwarding) * SERVER_PORTS * SERVER_PORT_GBPS


def uplink_gbps(forwarding: tuple[str, ...]) -> int:
    return len(forwarding) * spine_uplink_ports() * UPLINK_PORT_GBPS


def capacity_percent(forwarding: tuple[str, ...]) -> int:
    return 100 * len(forwarding) // len(LEAVES)


def oversubscription() -> float:
    """Server-facing capacity over spine-facing capacity, per leaf."""
    return (SERVER_PORTS * SERVER_PORT_GBPS) / (spine_uplink_ports() * UPLINK_PORT_GBPS)


ARITHMETIC = Arithmetic(
    server_ports=SERVER_PORTS,
    server_port_gbps=SERVER_PORT_GBPS,
    uplink_ports=UPLINK_PORTS,
    uplink_port_gbps=UPLINK_PORT_GBPS,
    interconnect_ports=INTERCONNECT_PORTS,
    spine_uplink_ports=spine_uplink_ports(),
    servers=SERVERS,
    bond_gbps=len(DUAL_HOMED) * SERVER_PORT_GBPS,
    switch_fabric_gbps=switch_fabric_gbps(),
    oversubscription=oversubscription(),
    delay_restore_seconds=DELAY_RESTORE_SECONDS,
    heartbeat_seconds=HEARTBEAT_SECONDS,
)


def _counters(
    *,
    up: tuple[str, ...],
    forwarding: tuple[str, ...],
    formed: bool,
    versions: int,
    primary: str = "",
    pair: bool = False,
    leaf_b_version: int = 1,
) -> dict:
    """Every counter of one step, derived from which leaves are up and which
    are forwarding. ``formed`` is whether the servers' bonds have negotiated."""
    members = bond_members(forwarding, DUAL_HOMED) if formed else 0
    down = bonds_down(formed, forwarding, DUAL_HOMED)
    # One switch, no pair: its ports forward as soon as it is up.
    cf_down = bonds_down(formed, tuple(x for x in up if x in SINGLE_HOMED), SINGLE_HOMED)
    return dict(
        leaves_up=list(up),
        leaves_forwarding=list(forwarding),
        primary_leaf=primary,
        pair_formed=pair,
        versions_in_domain=versions,
        # The image installed on each leaf: 1 is the old one, 2 the upgrade.
        leaf_versions={LEAF_A: 1, LEAF_B: leaf_b_version},
        bond_members_up=members,
        bonds_up=(SERVERS - down) if formed else 0,
        bonds_down=down,
        single_switch_servers_down=cf_down,
        server_facing_gbps=server_facing_gbps(forwarding),
        uplink_gbps=uplink_gbps(forwarding),
        capacity_percent=capacity_percent(forwarding),
    )


_PATH = [*SPINES, "uplinks", "logical-switch", *BONDS, *SERVERS_DRAWN]
_EVERYTHING = [*SPINES, "uplinks", LEAF_A, "vlti", "heartbeat", LEAF_B,
               "logical-switch", *BONDS, *SERVERS_DRAWN]


def simulate() -> list[FabricState]:
    """Two leaves from dark to one logical switch, then one leaf's upgrade."""
    t_stage = 3_600
    t_reload = t_stage + 60
    t_booted = t_reload + RELOAD_SECONDS
    t_rejoined = t_booted + 30
    t_restored = t_rejoined + DELAY_RESTORE_SECONDS
    return [
        FabricState(
            step=0,
            phase="off",
            label="Racked and cabled, dark",
            description=L(
                novice=(
                    "Two network switches sit at the top of a rack, switched "
                    "off. A switch is the box that passes data between "
                    "computers. Below them are servers, and each server has "
                    "two network cables: one runs to the left switch and one "
                    "to the right. A few more cables run directly between "
                    "the two switches. Nothing is powered yet. The question "
                    "this twin answers is what it takes for a server to "
                    "treat those two cables to two different boxes as one "
                    "connection, and what that buys when one box has to be "
                    "turned off."
                ),
                plain=(
                    "Two S5448F-ON switches sit at the top of a rack, cabled "
                    "and dark. Every server below has one 100 GbE cable to "
                    "each switch. The switches are also cabled to each other "
                    "and to the spine switches above. The trace will join "
                    "the two into a pair that servers see as one switch, and "
                    "then take one of them out of service to show what the "
                    "servers notice."
                ),
                standard=(
                    "Two PowerSwitch S5448F-ON leaves sit racked and cabled, "
                    "dark. Each is 1RU with 48 ports of 100 GbE for servers "
                    "and 8 ports of 400 GbE facing up. Every server has one "
                    "cable to each leaf; two 400 GbE ports per leaf run "
                    "across to the other leaf, and six run to the spines "
                    "(an illustrative split). Nothing here is redundant yet. "
                    "Two cables to two independent switches is two separate "
                    "networks, and a standard server bond would refuse to "
                    "combine them."
                ),
                technical=(
                    "Two S5448F-ON, dark: 48 x 100G SFP56-DD down, 8 x 400G "
                    "QSFP56-DD up per leaf, of which 2 cabled as VLTi and 6 "
                    "to spines (illustrative). 48 servers dual-homed, one "
                    "100G link to each leaf. No domain, no LAG; an LACP bond "
                    "to two unrelated system IDs would not aggregate."
                ),
                expert=(
                    "2 x S5448F-ON dark. 48 dual-homed hosts, 2 x 400G VLTi, "
                    "6 x 400G uplinks per leaf."
                ),
            ),
            active_regions=[],
            elapsed_seconds=0,
            cycle_cost=1,
            **_counters(up=(), forwarding=(), formed=False, versions=0),
        ),
        FabricState(
            step=1,
            phase="boot",
            label="Both leaves boot the network OS",
            description=L(
                novice=(
                    "Both switches are powered on and start their operating "
                    "system. A switch like this is sold as hardware with a "
                    "small built-in installer called ONIE, which fetches and "
                    "installs whichever network operating system the owner "
                    "chose. Dell supports two on this model: its own "
                    "SmartFabric OS10, and Enterprise SONiC, an open-source "
                    "system. This twin runs OS10. The two switches boot side "
                    "by side but separately. Neither knows about the other "
                    "yet, and no server can use them."
                ),
                plain=(
                    "Both leaves power on and boot. The S5448F-ON ships with "
                    "ONIE, a small installer that loads the network "
                    "operating system the buyer picks: Dell's SmartFabric "
                    "OS10 or Enterprise SONiC. Here it is OS10, already "
                    "installed, so each leaf boots straight into it. They "
                    "are still two unrelated switches."
                ),
                standard=(
                    "Both leaves power up and boot. The S5448F-ON is an "
                    "open-networking switch: it carries ONIE (the Open "
                    "Network Install Environment), which installs the "
                    "network OS of the buyer's choice, and Dell supports "
                    "SmartFabric OS10 and Enterprise SONiC on it. This twin "
                    "runs OS10, so each leaf boots it from disk and programs "
                    "its switching chip. The E3200 twin follows that boot in "
                    "detail. At this point they are two independent "
                    "switches running the same version."
                ),
                technical=(
                    "Both leaves boot OS10 from the active partition (ONIE "
                    "only runs with no NOS installed; see the E3200 twin). "
                    "Dell supports OS10 and Enterprise SONiC on this "
                    "platform. One version in the rack, no VLT domain yet, "
                    "server-facing ports not forwarding."
                ),
                expert="Both peers boot OS10. Same version, no domain.",
            ),
            active_regions=[LEAF_A, LEAF_B],
            elapsed_seconds=240,
            cycle_cost=3,
            **_counters(up=LEAVES, forwarding=(), formed=False, versions=1),
        ),
        FabricState(
            step=2,
            phase="pair",
            label="The interconnect and the heartbeat come up",
            description=L(
                novice=(
                    "The two switches find each other. They do it over two "
                    "separate paths. The first is the set of cables that "
                    "run directly between them, called the interconnect. "
                    "They will use it to keep their records identical: "
                    "which server is on which cable, and so on. The second "
                    "is a small check-in message sent across the separate "
                    "management network every 30 seconds, called the "
                    "heartbeat. It exists for one bad moment: if the direct "
                    "cables go quiet, the heartbeat tells each switch "
                    "whether its partner has died or only the cables have."
                ),
                plain=(
                    "The leaves discover each other and form a VLT domain. "
                    "Two links make it work. The VLT interconnect, or VLTi, "
                    "is the direct cabling between them, used to keep their "
                    "tables in step. The backup link is a heartbeat over "
                    "the management network, every 30 seconds by default, "
                    "that lets each leaf tell a dead partner from a dead "
                    "interconnect."
                ),
                standard=(
                    "The leaves form a VLT domain (Virtual Link Trunking). "
                    "The VLT interconnect, the VLTi, comes up on the two "
                    "400 GbE ports cabled between them; they will use it to "
                    "synchronise MAC and ARP tables and to carry traffic "
                    "for a server whose link to one leaf is down. A second, "
                    "separate path carries a heartbeat: Dell recommends the "
                    "out-of-band management network, and the default "
                    "interval is 30 seconds. The heartbeat carries no "
                    "traffic. It answers one question when the VLTi goes "
                    "silent: is the peer dead, or just the link?"
                ),
                technical=(
                    "VLT domain up: discovery interfaces on 2 x 400G form "
                    "the VLTi port channel (static, per Dell guidance) for "
                    "MAC/ARP sync and failover forwarding; backup "
                    "destination over OOB management carries the heartbeat "
                    "(30 s default interval) for split-brain arbitration. "
                    "SONiC equivalents: MC-LAG peer link and keepalive "
                    "session."
                ),
                expert="VLTi up on 2 x 400G; OOB heartbeat at 30 s. Domain formed.",
            ),
            active_regions=[LEAF_A, "vlti", "heartbeat", LEAF_B],
            elapsed_seconds=300,
            cycle_cost=2,
            **_counters(up=LEAVES, forwarding=(), formed=False, versions=1),
        ),
        FabricState(
            step=3,
            phase="pair",
            label="Roles elected, and one identity shared",
            description=L(
                novice=(
                    "Now the two switches settle two things. First, who "
                    "speaks for the pair. One becomes the primary and the "
                    "other the secondary. This matters less than it sounds: "
                    "both switches carry data equally, and the roles only "
                    "decide who takes the lead on housekeeping and who "
                    "steps back if they ever lose touch. Second, and this "
                    "is the trick the whole twin rests on, they agree on a "
                    "single shared identity, a hardware address, that both "
                    "will give to any server that asks who it is connected "
                    "to. From below, the two switches now look like one. "
                    "The long band on the map is that one imaginary switch."
                ),
                plain=(
                    "The pair elects roles: leaf A becomes primary and leaf "
                    "B secondary. The role affects control decisions only; "
                    "both leaves forward traffic. Then they adopt one "
                    "shared system MAC address, which both will use when a "
                    "server's bond asks who its partner is. That shared "
                    "identity is the logical switch drawn under the leaves."
                ),
                standard=(
                    "Two decisions finish the pair. The leaves elect a "
                    "primary and a secondary: by default the lower system "
                    "MAC wins, here leaf A, and the election is "
                    "non-preemptive, so a primary that reloads comes back "
                    "as secondary. The role governs control protocols and "
                    "who yields in a split; it has no effect on forwarding. "
                    "Then both leaves take one shared VLT MAC as their LACP "
                    "system ID. From a server's side there is now a single "
                    "link-aggregation partner reachable over two cables: "
                    "the logical switch on the map."
                ),
                technical=(
                    "Election: lowest system MAC (or primary-priority) "
                    "wins, non-preemptive; role affects control plane and "
                    "split handling only. Both peers adopt a common vlt-mac "
                    "as LACP actor system ID. Dell notes vlt-mac is "
                    "optional and that without it the secondary's VLT port "
                    "channels flap on primary failure; configured here. "
                    "Server-facing ports still not forwarding."
                ),
                expert="A primary, B secondary (non-preemptive). Shared vlt-mac as LACP system ID.",
            ),
            active_regions=[LEAF_A, "vlti", "heartbeat", LEAF_B, "logical-switch"],
            elapsed_seconds=305,
            cycle_cost=1,
            **_counters(up=LEAVES, forwarding=(), formed=False, versions=1,
                        primary=LEAF_A, pair=True),
        ),
        FabricState(
            step=4,
            phase="bond",
            label="Each server's bond sees one partner",
            description=L(
                novice=(
                    "The servers now set up their network connections. Each "
                    "one wants to join its two cables into a bond, a single "
                    "connection made of two wires. The standard method for "
                    "this, called LACP, has each end announce who it is, "
                    "and a server will only bond cables whose far ends "
                    "announce the same identity. The server asks down its "
                    "left cable and its right cable, and both switches "
                    "answer with the shared address. The server concludes "
                    "it has two cables to one switch and bonds them. All 48 "
                    "servers in the rack do the same. Each now has a "
                    "200-gigabit connection made of two 100-gigabit wires."
                ),
                plain=(
                    "Every server negotiates its bond with LACP, the "
                    "standard protocol for combining links. LACP only "
                    "combines links whose far ends report the same "
                    "identity. Both leaves report the shared MAC, so each "
                    "server bonds its two cables into one 200 Gb/s "
                    "connection. All 48 bonds are up with two members each, "
                    "one on each leaf."
                ),
                standard=(
                    "The server-facing ports come up and every server runs "
                    "LACP (Link Aggregation Control Protocol, IEEE "
                    "802.3ad). LACP bundles links only if the partner on "
                    "each reports the same system ID. Leaf A and leaf B "
                    "both report the shared VLT MAC, so the server "
                    "aggregates a link to each into one 200 Gb/s bond. "
                    "Nothing on the server is special: it is the same bond "
                    "configuration it would use against one switch. All 48 "
                    "bonds are up with two members, one per leaf, and the "
                    "member count on every later step is computed from "
                    "which leaves are forwarding."
                ),
                technical=(
                    "VLT port channels up on both peers; hosts run standard "
                    "802.3ad. Partner system ID identical on both links "
                    "(vlt-mac), so each host aggregates across the two "
                    "chassis: 48 LAGs, 2 members each, 200G per host. No "
                    "host-side awareness of the pair. Members per LAG = "
                    "peers forwarding on VLT ports."
                ),
                expert="48 host LAGs up, 2 members each, one per peer. Standard 802.3ad on the host.",
            ),
            active_regions=[LEAF_A, "vlti", "heartbeat", LEAF_B, "logical-switch",
                            *BONDS, *SERVERS_DRAWN],
            elapsed_seconds=320,
            cycle_cost=2,
            **_counters(up=LEAVES, forwarding=LEAVES, formed=True, versions=1,
                        primary=LEAF_A, pair=True),
        ),
        FabricState(
            step=5,
            phase="traffic",
            label="Traffic flows through both leaves",
            description=L(
                novice=(
                    "The rack is working. Every server sends data up both "
                    "of its cables at once, and both switches pass it on to "
                    "the spine switches above, which connect this rack to "
                    "the rest of the data centre. Neither switch is a "
                    "spare. This is the difference from keeping a second "
                    "switch on standby: both are in use all the time, so "
                    "the rack gets the capacity of two. Remember that, "
                    "because it is also where the cost comes from. A rack "
                    "that uses both switches fully will feel it when one "
                    "goes away."
                ),
                plain=(
                    "Traffic runs through both leaves. Each server spreads "
                    "its flows across its two links, and each leaf sends "
                    "them up its own six 400 GbE uplinks. Both leaves are "
                    "active, not one working and one waiting. The rack has "
                    "9,600 Gb/s of server-facing capacity and 4,800 Gb/s "
                    "of uplink, all in use."
                ),
                standard=(
                    "Steady forwarding. Each server hashes its flows across "
                    "both bond members, and each leaf forwards what it "
                    "receives up its own routed uplinks, so the VLTi stays "
                    "nearly idle. Both leaves are active: the pair offers "
                    "2 x 48 x 100 Gb/s = 9,600 Gb/s toward the servers and "
                    "2 x 6 x 400 Gb/s = 4,800 Gb/s toward the spines, a 2:1 "
                    "oversubscription with this illustrative port split. "
                    "The PowerStore twin's two active/active nodes are the "
                    "same idea in storage: no standby, and so no spare "
                    "capacity when one is lost."
                ),
                technical=(
                    "Active/active forwarding: host hashes across 2 LAG "
                    "members; each peer routes north on its own 6 x 400G, "
                    "VLTi carries sync and little data. 9,600 Gb/s "
                    "server-facing, 4,800 Gb/s uplink, 2:1. No standby "
                    "capacity, as with PowerStore's active/active nodes."
                ),
                expert="Active/active. 9,600 down, 4,800 up, 2:1. VLTi near idle.",
            ),
            active_regions=_EVERYTHING,
            elapsed_seconds=360,
            cycle_cost=2,
            **_counters(up=LEAVES, forwarding=LEAVES, formed=True, versions=1,
                        primary=LEAF_A, pair=True),
        ),
        FabricState(
            step=6,
            phase="stage",
            label="The new image is staged on leaf B",
            description=L(
                novice=(
                    "Time passes, and the switches need a software upgrade. "
                    "A switch has to restart to run new software, and a "
                    "restarting switch passes no data for several minutes. "
                    "With one switch per rack that means an outage for "
                    "every server in it. Here the plan is to upgrade one "
                    "switch at a time. Dell's guidance is to start with the "
                    "secondary, leaf B. First the new software is copied "
                    "onto leaf B and set to run at its next restart. "
                    "Nothing changes yet: leaf B keeps working on the old "
                    "version while the new one waits on its disk."
                ),
                plain=(
                    "An upgrade is due. A switch must reload to run a new "
                    "OS image, and it forwards nothing while it does. The "
                    "pair is upgraded one leaf at a time, and Dell's "
                    "guidance is to start with the secondary, here leaf B. "
                    "The new image is installed to leaf B's standby "
                    "partition and set as the next boot. Leaf B keeps "
                    "forwarding on the old version; no server sees "
                    "anything."
                ),
                standard=(
                    "An upgrade window opens. A reload takes a switch out "
                    "of forwarding for minutes, which in a rack with a "
                    "single top-of-rack switch is an outage for every "
                    "server. Dell's guidance for a VLT pair is one switch "
                    "at a time, secondary first, so leaf B goes first. The "
                    "new OS10 image is installed to its standby partition "
                    "and selected for the next boot. That is all this step "
                    "does: leaf B still runs and forwards on the old "
                    "version, both bond members are up, and capacity is "
                    "whole."
                ),
                technical=(
                    "Maintenance window. Dell guidance: upgrade one VLT "
                    "peer at a time, secondary first (show vlt to "
                    "confirm). Image installed to B's standby partition, "
                    "boot system standby set. No forwarding change: 2 LAG "
                    "members, 100% capacity, one running version."
                ),
                expert="Image staged on secondary's standby partition. No data-plane change.",
            ),
            active_regions=_EVERYTHING,
            elapsed_seconds=t_stage,
            cycle_cost=1,
            **_counters(up=LEAVES, forwarding=LEAVES, formed=True, versions=1,
                        primary=LEAF_A, pair=True),
        ),
        FabricState(
            step=7,
            phase="reload",
            label="Leaf B reloads; every bond drops to one member",
            description=L(
                novice=(
                    "Leaf B restarts. Its cables to every server go dead at "
                    "once. Each server notices that one of the two wires in "
                    "its bond has stopped, and carries on with the other "
                    "one. The bond itself, the thing the server's programs "
                    "actually use, stays up. That is the counter to watch: "
                    "bonds down is zero. The line beside it shows the same "
                    "moment in a rack with only one switch: 48 servers "
                    "offline. The cost shows too. Every server is down to "
                    "one 100-gigabit wire, and the rack has lost half its "
                    "links to the rest of the data centre. Data that was "
                    "already on leaf B's wires at the instant it stopped "
                    "is lost and has to be sent again."
                ),
                plain=(
                    "Leaf B reloads and its links drop. Every bond loses "
                    "one member and keeps the other, so no bond goes down: "
                    "the hero counter stays at zero, where a single-switch "
                    "rack would have 48 servers offline. Capacity halves on "
                    "both sides, to 4,800 Gb/s toward the servers and "
                    "2,400 Gb/s of uplink. Frames in flight on leaf B's "
                    "links when they dropped are lost and retransmitted by "
                    "the applications."
                ),
                standard=(
                    "Leaf B reloads. Its 48 server links, its uplinks and "
                    "the VLTi all drop together. Each server's bond sees "
                    "one member fail, moves its flows to the other, and "
                    "stays up: bonds down is 0, computed from one leaf "
                    "still forwarding. The same reload on a lone "
                    "top-of-rack switch would put all 48 servers offline. "
                    "Leaf A, already primary, carries everything. The "
                    "honest costs are two. Capacity halves: 4,800 Gb/s "
                    "server-facing and 2,400 Gb/s of uplink. And frames in "
                    "flight on leaf B's links are lost, which is why Dell "
                    "says an upgrade always carries some risk of traffic "
                    "loss; no bond down is not the same as no frame lost."
                ),
                technical=(
                    "Secondary reloads: its VLT members, uplinks and VLTi "
                    "go down. Host LAGs rehash to the surviving member; "
                    "LAG operstate stays up (bondsDown = 0; single-ToR "
                    "counterfactual 48). A stays primary, so no role "
                    "change and no LACP system ID question. Capacity "
                    "4,800 / 2,400 Gb/s (50%). In-flight frames on B's "
                    "links are lost; no Dell convergence figure was found."
                ),
                expert="B reloads. LAGs at 1 member, 0 down (single ToR: 48). 50% capacity. In-flight loss only.",
            ),
            active_regions=[*SPINES, "uplinks", LEAF_A, "logical-switch",
                            *BONDS, *SERVERS_DRAWN],
            elapsed_seconds=t_reload,
            cycle_cost=2,
            **_counters(up=(LEAF_A,), forwarding=(LEAF_A,), formed=True, versions=1,
                        primary=LEAF_A, pair=True),
        ),
        FabricState(
            step=8,
            phase="reload",
            label="Leaf B boots the new version while leaf A carries the rack",
            description=L(
                novice=(
                    "This is the long wait. Leaf B is starting up on its "
                    "new software, which takes several minutes, about five "
                    "in this twin. For all of that time the rack is running "
                    "on leaf A alone. Every server is connected and "
                    "working, at half speed. There is also no safety net "
                    "now: if leaf A failed during these minutes, every "
                    "server really would go offline. That is why upgrades "
                    "are done in quiet hours, and why this is the longest "
                    "step in the trace. Being protected against one switch "
                    "being away means spending a while with no protection "
                    "against the second."
                ),
                plain=(
                    "Leaf B boots the new image, about five minutes here "
                    "(illustrative). Leaf A carries the whole rack at half "
                    "capacity for that time. All 48 bonds are up on one "
                    "member. The rack also has no redundancy while this "
                    "lasts: a fault on leaf A now would take every server "
                    "down. This is the longest stage of the trace."
                ),
                standard=(
                    "Leaf B boots the new OS10 image, about five minutes "
                    "in this twin (illustrative; no Dell figure for the reload "
                    "time). This is the longest stage, and it is the real "
                    "price of the design. For its whole length the rack "
                    "runs on leaf A: every bond up on one member, half the "
                    "server-facing capacity, half the uplinks. And the "
                    "redundancy that makes the upgrade invisible is the "
                    "thing being spent. With leaf B away the rack is a "
                    "single-switch rack, and a fault on leaf A would put "
                    "all 48 servers offline. Hence a maintenance window, "
                    "and a rack sized to run on half."
                ),
                technical=(
                    "B boots the standby image (about 300 s, illustrative). "
                    "Longest stage. Rack runs N+0 on A: 48 LAGs at one "
                    "member, 4,800 / 2,400 Gb/s. Exposure window: any "
                    "fault on A now is a full rack outage. Sizing rule "
                    "that follows: steady-state load must fit in 50%."
                ),
                expert="B booting, about 300 s. N+0 on A, 50% capacity. Longest stage.",
            ),
            active_regions=[*SPINES, "uplinks", LEAF_A, LEAF_B, "logical-switch",
                            *BONDS, *SERVERS_DRAWN],
            elapsed_seconds=t_booted,
            cycle_cost=6,
            **_counters(up=(LEAF_A,), forwarding=(LEAF_A,), formed=True, versions=1,
                        primary=LEAF_A, pair=True),
        ),
        FabricState(
            step=9,
            phase="rejoin",
            label="Leaf B rejoins the pair as secondary, on the new version",
            description=L(
                novice=(
                    "Leaf B has finished starting up on the new software. "
                    "It finds leaf A again over the direct cables and the "
                    "heartbeat, and takes its place back as the secondary. "
                    "For now the pair is running two different software "
                    "versions, the old one on leaf A and the new one on "
                    "leaf B. Dell allows that during an upgrade but not as "
                    "a permanent arrangement. Notice what has not happened: "
                    "leaf B's cables to the servers are still switched off. "
                    "The switch is awake, but it is not carrying any "
                    "server's data yet, and every bond still has one wire."
                ),
                plain=(
                    "Leaf B is up on the new image. The VLTi and heartbeat "
                    "return and leaf B rejoins the domain as secondary. The "
                    "pair now runs two OS versions, which Dell accepts "
                    "during an upgrade and not in normal production. Leaf "
                    "B's server-facing ports are still held down, so bonds "
                    "remain at one member and capacity at 50%."
                ),
                standard=(
                    "Leaf B is up on the new image. The VLTi re-forms, the "
                    "heartbeat resumes, and leaf B rejoins as secondary; "
                    "leaf A never stopped being primary. The domain now "
                    "holds two OS10 versions. Dell requires matching "
                    "versions in production and accepts a mismatch for the "
                    "length of an upgrade, which is one more reason not to "
                    "linger here. Being up is not the same as forwarding: "
                    "leaf B's server-facing ports stay down, so every bond "
                    "still has one member and the rack is still at half "
                    "capacity."
                ),
                technical=(
                    "B up on new image; VLTi and heartbeat restored; B "
                    "rejoins as secondary (A unchanged). Two versions in "
                    "the domain: acceptable during the upgrade procedure "
                    "per Dell, not in production. B's VLT port channels "
                    "remain down pending delay-restore; LAGs at one "
                    "member, 50%."
                ),
                expert="B back as secondary, mixed versions. VLT ports still held down.",
            ),
            active_regions=[*SPINES, "uplinks", LEAF_A, "vlti", "heartbeat", LEAF_B,
                            "logical-switch", *BONDS, *SERVERS_DRAWN],
            elapsed_seconds=t_rejoined,
            cycle_cost=2,
            **_counters(up=LEAVES, forwarding=(LEAF_A,), formed=True, versions=2,
                        primary=LEAF_A, pair=True, leaf_b_version=2),
        ),
        FabricState(
            step=10,
            phase="rejoin",
            label="Delay-restore holds leaf B's server ports down",
            description=L(
                novice=(
                    "Leaf B is awake but deliberately waits before taking "
                    "any server's data. The wait is a timer, 90 seconds by "
                    "default. The reason is that leaf B has just started "
                    "with an empty memory. It does not yet know which "
                    "server is on which cable or where to send anything. "
                    "It is copying all of that from leaf A over the direct "
                    "cables. If it switched its server cables on "
                    "immediately, servers would start sending it data it "
                    "could only drop. So it stays quiet until it has "
                    "caught up. Ninety more seconds at half capacity buys "
                    "a clean return."
                ),
                plain=(
                    "Leaf B waits out its delay-restore timer, 90 seconds "
                    "by default, with its server-facing ports down. It "
                    "booted with empty tables and is relearning MAC "
                    "addresses, ARP entries and routes from leaf A and "
                    "the spines. Opening its ports before that finished "
                    "would attract traffic it could not yet forward. Bonds "
                    "stay at one member until the timer ends."
                ),
                standard=(
                    "Delay-restore. A rejoining leaf holds its VLT port "
                    "channels down for a timer, 90 seconds by default in "
                    "OS10, while it synchronises MAC and ARP tables with "
                    "its peer over the VLTi and its routing sessions to "
                    "the spines converge. Without the delay, each server "
                    "would see its second member return and immediately "
                    "hash half its flows to a leaf that does not yet know "
                    "where anything is. So the half-capacity window is "
                    "longer than the reload by design. In Enterprise SONiC "
                    "MC-LAG has the same timer; a Dell example shows it "
                    "set to 300 seconds."
                ),
                technical=(
                    "delay-restore (90 s default, OS10): VLT port channels "
                    "on the rejoining secondary stay down while MAC/ARP "
                    "sync over VLTi and northbound routing converge, "
                    "preventing blackholing on member restore. Peer is up, "
                    "members still 1, capacity 50%. SONiC MC-LAG has the "
                    "equivalent (300 s in a Dell example output; default "
                    "not confirmed here)."
                ),
                expert="delay-restore 90 s: B syncing, VLT LAGs held down. Still 1 member.",
            ),
            active_regions=[*SPINES, "uplinks", LEAF_A, "vlti", "heartbeat", LEAF_B,
                            "logical-switch", *BONDS, *SERVERS_DRAWN],
            elapsed_seconds=t_restored,
            cycle_cost=4,
            **_counters(up=LEAVES, forwarding=(LEAF_A,), formed=True, versions=2,
                        primary=LEAF_A, pair=True, leaf_b_version=2),
        ),
        FabricState(
            step=11,
            phase="restore",
            label="Leaf B's ports come up; every bond is whole again",
            description=L(
                novice=(
                    "The timer ends and leaf B switches its server cables "
                    "back on. Each server sees its second wire return, "
                    "checks that the switch on the other end still gives "
                    "the same shared identity as before, and adds the wire "
                    "back into its bond. Leaf B is running different "
                    "software now, but it answers with the same address, "
                    "so to the server nothing about its partner has "
                    "changed. Every bond is back to two wires and the rack "
                    "is back to full capacity. Through all of it, no "
                    "server's bond went down."
                ),
                plain=(
                    "Delay-restore expires and leaf B brings its "
                    "server-facing ports up. LACP on each server sees the "
                    "same partner identity as before and restores the "
                    "second member. Bonds are back to two members and "
                    "200 Gb/s, and rack capacity returns to 100%. Bonds "
                    "down never left zero."
                ),
                standard=(
                    "The timer expires and leaf B's VLT port channels come "
                    "up. Each server's LACP sees the same system ID it saw "
                    "before the reload, because the shared VLT MAC belongs "
                    "to the pair and not to either box, and re-adds the "
                    "link. All 48 bonds return to two members; capacity is "
                    "back to 9,600 Gb/s down and 4,800 Gb/s up. The window "
                    "at half capacity ran from the reload to this moment, "
                    "about seven minutes in this twin, and across it the "
                    "count of bonds down was zero on every step."
                ),
                technical=(
                    "delay-restore expiry: B's VLT port channels up, LACP "
                    "partner system ID unchanged (vlt-mac), hosts re-add "
                    "the member. 48 LAGs at 2 members, 100% capacity. "
                    "Degraded window = reload + rejoin + delay-restore, "
                    "about 420 s here (illustrative apart from the 90 s). "
                    "bondsDown = 0 throughout."
                ),
                expert="B's VLT LAGs up. 2 members, 100%. 0 bonds down across the window.",
            ),
            active_regions=_EVERYTHING,
            elapsed_seconds=t_restored + 5,
            cycle_cost=1,
            **_counters(up=LEAVES, forwarding=LEAVES, formed=True, versions=2,
                        primary=LEAF_A, pair=True, leaf_b_version=2),
        ),
        FabricState(
            step=12,
            phase="steady",
            label="One leaf upgraded, and no bond was ever down",
            description=L(
                novice=(
                    "The rack is back to normal with one switch upgraded. "
                    "The job is half done: leaf A still runs the old "
                    "software and gets the same treatment next. When leaf "
                    "A restarts, leaf B will take over as primary, and "
                    "leaf A will come back as the secondary. The roles "
                    "swap and stay swapped, which is fine, because the "
                    "role never decided who carries data. The summary is "
                    "two numbers. Servers that lost their connection: "
                    "none, where one switch per rack would have cut off "
                    "all 48. Capacity while a switch was away: half. "
                    "Two switches acting as one buy the first number and "
                    "cost the second."
                ),
                plain=(
                    "Steady again, with leaf B upgraded and two versions "
                    "in the pair. Leaf A is upgraded next, the same way. "
                    "When it reloads, leaf B becomes primary, and leaf A "
                    "returns as secondary and stays that way. Across this "
                    "upgrade no bond went down, against 48 servers offline "
                    "with a single switch, and the rack spent the window "
                    "at 50% capacity."
                ),
                standard=(
                    "Steady state, half way through the job. Leaf B runs "
                    "the new version; leaf A is next, by the same "
                    "sequence, and until then the domain is on mixed "
                    "versions. When leaf A reloads, leaf B takes the "
                    "primary role, and because the election is "
                    "non-preemptive leaf A returns as secondary. Nothing "
                    "is lost by that: the role never decided who forwards. "
                    "The ledger for one leaf's upgrade is bonds down 0, "
                    "against 48 servers offline behind a single switch, "
                    "paid for with half the rack's capacity for the length "
                    "of the reload plus delay-restore. A VxRail cluster's "
                    "top-of-rack pair is this arrangement."
                ),
                technical=(
                    "Steady, mixed versions pending A's upgrade (same "
                    "sequence; B takes primary on A's reload, A returns "
                    "secondary, non-preemptive). Per-peer upgrade ledger: "
                    "bondsDown 0 vs 48 single-ToR; 50% capacity for reload "
                    "+ delay-restore; N+0 exposure for the same window."
                ),
                expert="B done, A next (roles swap, stay swapped). 0 bonds down; 50% for the window.",
            ),
            active_regions=_EVERYTHING,
            elapsed_seconds=t_restored + 120,
            cycle_cost=1,
            **_counters(up=LEAVES, forwarding=LEAVES, formed=True, versions=2,
                        primary=LEAF_A, pair=True, leaf_b_version=2),
        ),
    ]
