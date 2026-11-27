"""Component catalog for the PowerSwitch S5448F-ON twin — backend data, not
frontend code, exactly like the other twins. Categories map onto the rack
map's regions via ``region_ids`` so the UI can light up where an option lives.
Copy is written for a technically skilled reader new to data-centre
switching: LACP, VLT, MC-LAG, ONIE, breakout and oversubscription are spelled
out on first use. Hardware figures come from Dell's S5448F-ON spec sheet;
pairing behaviour from Dell's OS10 VLT and SONiC MC-LAG documentation; sizing
is the twin's own arithmetic (engine.py) and is labelled illustrative."""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

_LEAVES = ["leaf-a", "leaf-b"]
_SPINES = ["spine-1", "spine-2"]
_BONDS = [f"bond-s{i}" for i in range(1, 5)]
_SERVERS = [f"server-s{i}" for i in range(1, 5)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Switch platform",
        blurb=(
            "One 1RU switch, sold in two airflow directions so it can face "
            "either way in a hot-aisle / cold-aisle rack."
        ),
        limits="One model: 48 x 100 GbE + 8 x 400 GbE + 2 x 10 GbE. The airflow direction is fixed by the fans and power supplies fitted, and the two must match",
        region_ids=_LEAVES,
        options=[
            CatalogOption(
                id="s5448f-io-to-psu",
                name="S5448F-ON — I/O panel to PSU airflow",
                summary=(
                    "The standard build: cold air enters at the port side "
                    "and leaves at the power-supply side."
                ),
                details=(
                    "A 1RU switch, 11.67 kg with supplies and fans fitted. "
                    "Dell's spec sheet rates the fabric at 16 Tb/s full "
                    "duplex and 2.6 billion packets per second, with a "
                    "920 W maximum and 250 W typical draw. The control "
                    "plane is an 8-core Intel C3758 with 32 GB of memory. "
                    "Dell does not name the switching chip; the sheet says "
                    "its pipeline is programmable in NPL, Broadcom's "
                    "network programming language."
                ),
            ),
            CatalogOption(
                id="s5448f-psu-to-io",
                name="S5448F-ON — PSU to I/O panel airflow",
                summary=(
                    "The reverse build for racks where the ports face the "
                    "hot aisle, with tighter limits on optics power."
                ),
                details=(
                    "Same switch with fans and supplies that blow the other "
                    "way. Because the optics then sit in pre-heated air, "
                    "Dell restricts their power: its spec sheet allows 15 W "
                    "optics in all eight 400 GbE ports in the standard "
                    "direction and 6 W in this one, with a few ports "
                    "allowed more. Check the optics list before choosing "
                    "this direction for long-reach 400 GbE."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="server-ports",
        name="Server-facing ports",
        blurb=(
            "48 SFP56-DD cages at 100 GbE: the ports each server's two "
            "cables land on, one cable per leaf."
        ),
        limits="48 per switch, so 48 dual-homed servers per pair. These are 2 x 50G PAM4 ports: QSFP28 optics and breakouts do not work in them (Dell)",
        region_ids=[*_BONDS, *_SERVERS],
        options=[
            CatalogOption(
                id="ports-100g",
                name="100 GbE on SFP56-DD",
                summary=(
                    "The native speed: one 100 GbE link per server per "
                    "leaf, a 200 Gb/s bond across the pair."
                ),
                details=(
                    "SFP56-DD is a double-density small form-factor cage "
                    "that carries 100 GbE as two 50 Gb/s lanes with PAM4 "
                    "signalling (four voltage levels per symbol, two bits). "
                    "Dell's spec sheet is explicit that this is not the "
                    "older 4 x 25 Gb/s 100 GbE: QSFP28 optics and breakout "
                    "cables will not work here, so the server NIC and "
                    "cable have to match."
                ),
            ),
            CatalogOption(
                id="ports-10-25",
                name="10 / 25 / 50 GbE in the same cages",
                summary=(
                    "The cages also take SFP28 and SFP+ optics, so existing "
                    "25 GbE servers can move onto the pair unchanged."
                ),
                details=(
                    "Dell lists the 100 GbE ports as multi-rate: 10, 25, 50 "
                    "and 100 GbE, with support for its existing 25 GbE "
                    "(SFP28) and 10 GbE (SFP+) optics and cables. A rack "
                    "can therefore start with 25 GbE servers bonded at "
                    "50 Gb/s and move to 100 GbE one server at a time. The "
                    "pairing works the same at any speed; only the "
                    "capacity arithmetic changes."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="uplink-ports",
        name="Uplink ports",
        blurb=(
            "Eight QSFP56-DD cages at 400 GbE per leaf, shared between the "
            "spines and the interconnect to the other leaf."
        ),
        limits="8 per switch. Every port given to the interconnect is one fewer toward the spines, which sets the oversubscription",
        region_ids=["uplinks", *_SPINES],
        options=[
            CatalogOption(
                id="uplink-400g",
                name="400 GbE to the spines",
                summary=(
                    "Routed 400 GbE links from each leaf to every spine; "
                    "six per leaf in this twin."
                ),
                details=(
                    "With six of eight ports facing the spines, each leaf "
                    "has 2,400 Gb/s of uplink against 4,800 Gb/s of server "
                    "ports. That 2:1 ratio is the oversubscription: the "
                    "servers could in principle offer twice what the "
                    "uplinks carry. The split is this twin's illustration, "
                    "not a Dell rule. Each leaf's uplinks are its own, so "
                    "losing a leaf removes its uplinks along with its "
                    "server ports."
                ),
            ),
            CatalogOption(
                id="uplink-breakout",
                name="Breakout to 4 x 100 GbE or 2 x 200 GbE",
                summary=(
                    "A 400 GbE port split into slower links, to reach more "
                    "spines or 100 GbE spines already in place."
                ),
                details=(
                    "Dell lists the 400 GbE ports as multi-rate (10 through "
                    "400 GbE) and offers breakout cables from QSFP56-DD to "
                    "four QSFP28 or two QSFP56. Breakout is how a leaf "
                    "with eight cages reaches more than eight spine ports, "
                    "and how it joins a fabric whose spines are still "
                    "100 GbE. These ports, unlike the server-facing ones, "
                    "do accept QSFP28 optics."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="nos",
        name="Network operating system",
        blurb=(
            "The switch is open networking hardware: it ships with an "
            "installer, and the operating system is a separate choice."
        ),
        limits="Both leaves of a pair must run the same OS and, outside an upgrade window, the same version of it",
        region_ids=_LEAVES,
        options=[
            CatalogOption(
                id="os10",
                name="Dell SmartFabric OS10",
                summary=(
                    "Dell's own Linux-based network OS; calls the pairing "
                    "VLT (Virtual Link Trunking)."
                ),
                details=(
                    "OS10 is the operating system the spec sheet leads "
                    "with and the one this twin's trace runs. It provides "
                    "the Layer 2 and Layer 3 protocols a leaf needs (LACP, "
                    "spanning tree, OSPF, BGP, VRRP) and VLT for pairing. "
                    "It keeps two image partitions, active and standby, "
                    "which is what lets a new version be staged while the "
                    "old one is still forwarding."
                ),
            ),
            CatalogOption(
                id="enterprise-sonic",
                name="Enterprise SONiC Distribution by Dell Technologies",
                summary=(
                    "Dell's supported build of the open-source SONiC; calls "
                    "the pairing MC-LAG."
                ),
                details=(
                    "SONiC (Software for Open Networking in the Cloud) is "
                    "the open-source network OS first written for cloud "
                    "data centres. Dell's 2022 spec sheet for this switch "
                    "marked it as roadmap; Dell's support pages now list "
                    "the S5448F-ON among Enterprise SONiC platforms. Its "
                    "MC-LAG (multi-chassis link aggregation) does the same "
                    "job as VLT with different names: a peer link, a "
                    "keepalive session, and an MC-LAG system MAC. The "
                    "Z9964F and SN6000 twins run SONiC in AI fabrics."
                ),
            ),
            CatalogOption(
                id="onie-only",
                name="No OS — ONIE only",
                summary=(
                    "The bare switch with only the installer, for sites "
                    "that load their own network OS."
                ),
                details=(
                    "ONIE (the Open Network Install Environment) is a small "
                    "boot environment that finds and installs a network OS "
                    "over the network. It runs only when no OS is "
                    "installed. The E3200 twin follows a switch through "
                    "that first boot step by step."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="pairing",
        name="Multi-chassis link aggregation",
        blurb=(
            "The feature this twin is about: two switches answering a "
            "server's bond as one partner."
        ),
        limits="Two switches per domain. The servers need nothing but a standard LACP bond",
        region_ids=["logical-switch", "vlti", *_LEAVES],
        options=[
            CatalogOption(
                id="vlt",
                name="VLT in SmartFabric OS10",
                summary=(
                    "Virtual Link Trunking: a two-switch domain with a "
                    "shared LACP identity, an interconnect and a heartbeat."
                ),
                details=(
                    "LACP (Link Aggregation Control Protocol) bundles links "
                    "only when the far ends report one system ID. A VLT "
                    "domain gives both leaves the same one, the vlt-mac, "
                    "and synchronises their forwarding tables over the "
                    "interconnect, so a bond with a member on each leaf "
                    "works as if both ended on one switch. The leaves "
                    "elect a primary and a secondary; the election is "
                    "non-preemptive and the role affects control "
                    "decisions, not forwarding. Dell notes the shared MAC "
                    "is optional, and that leaving it out makes the "
                    "survivor's port channels flap when the primary fails."
                ),
            ),
            CatalogOption(
                id="mclag",
                name="MC-LAG in Enterprise SONiC",
                summary=(
                    "The same arrangement under SONiC: peer link, keepalive "
                    "session, MC-LAG system MAC, active and standby roles."
                ),
                details=(
                    "MC-LAG in Dell's SONiC pairs two switches behind one "
                    "LACP identity, as VLT does. One difference Dell "
                    "documents: SONiC synchronises state over the "
                    "keepalive session, where OS10 uses the interconnect, "
                    "so in SONiC the keepalive must be up for the pair to "
                    "operate. This twin's trace is the OS10 sequence; the "
                    "SONiC one has the same shape and different timer "
                    "values."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="interconnect",
        name="Interconnect between the leaves",
        blurb=(
            "The links the two leaves share state over, and fall back on "
            "when a server has lost its cable to one of them."
        ),
        limits="Dell: a static port channel, never 1 GbE. Ports used here are taken from the uplink budget",
        region_ids=["vlti"],
        options=[
            CatalogOption(
                id="vlti-2x400",
                name="VLTi on two 400 GbE ports",
                summary=(
                    "Two of the eight QSFP56-DD ports per leaf, as one "
                    "800 Gb/s port channel (this twin's choice)."
                ),
                details=(
                    "In normal running the interconnect carries table "
                    "synchronisation and little data, because each leaf "
                    "sends traffic up its own uplinks. It earns its "
                    "bandwidth in a partial failure: if one server loses "
                    "its cable to leaf A, traffic arriving at leaf A for "
                    "that server crosses the interconnect to leaf B. Two "
                    "links rather than one means the interconnect itself "
                    "survives a cable or optic failure."
                ),
            ),
            CatalogOption(
                id="vlti-breakout",
                name="VLTi on broken-out 100 GbE links",
                summary=(
                    "One 400 GbE port split four ways for a slimmer "
                    "interconnect, leaving seven ports for the spines."
                ),
                details=(
                    "A site that would rather keep its 400 GbE ports for "
                    "uplinks can build the interconnect from a breakout: "
                    "4 x 100 GbE from a single cage. That improves the "
                    "oversubscription to about 1.7:1 and puts the whole "
                    "interconnect on one cage, which is the trade. "
                    "Illustrative sizing; Dell's guidance is about the "
                    "port-channel type, not its width."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="liveness",
        name="Peer liveness and return timers",
        blurb=(
            "How a leaf decides its partner is gone, and how long a "
            "returning leaf waits before taking traffic."
        ),
        limits="The heartbeat must not share fate with the interconnect, or it answers nothing",
        region_ids=["heartbeat"],
        options=[
            CatalogOption(
                id="heartbeat-oob",
                name="Heartbeat over out-of-band management",
                summary=(
                    "A backup link through the management network, checked "
                    "every 30 seconds by default in OS10."
                ),
                details=(
                    "If the interconnect goes down, each leaf needs to know "
                    "whether the other is still alive. If the heartbeat "
                    "still answers, both are alive and only the link "
                    "between them failed: the secondary shuts its "
                    "server-facing ports so the two cannot forward from "
                    "different tables (a split brain), and every bond "
                    "carries on through the primary. If the heartbeat is "
                    "silent too, the peer is gone and the survivor takes "
                    "the primary role. Either way no bond goes down."
                ),
            ),
            CatalogOption(
                id="delay-restore",
                name="Delay-restore timer",
                summary=(
                    "A rejoining leaf keeps its server-facing ports down "
                    "for a set time; 90 seconds by default in OS10."
                ),
                details=(
                    "A leaf that has just booted has empty tables. "
                    "Delay-restore holds its server-facing port channels "
                    "down while it relearns addresses from its peer and "
                    "its routes from the spines, so that servers do not "
                    "send it traffic it would drop. The cost is that the "
                    "half-capacity window after a reload is longer than "
                    "the reload. Dell advises a value no shorter than the "
                    "IGMP query interval where multicast snooping is in "
                    "use. A Dell SONiC example shows 300 seconds."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="host-attachment",
        name="How servers attach",
        blurb=(
            "The protection belongs to the bond, so it reaches only "
            "servers that are cabled to both leaves."
        ),
        limits="A server on one cable gets the capacity of the pair's fabric and none of its redundancy",
        region_ids=[*_BONDS, *_SERVERS],
        options=[
            CatalogOption(
                id="lacp-dual-homed",
                name="Dual-homed LACP bond",
                summary=(
                    "One cable to each leaf, bonded with standard LACP: "
                    "the arrangement the trace shows."
                ),
                details=(
                    "The server runs the same bond it would run against a "
                    "single switch (IEEE 802.3ad, mode 4 on Linux) and "
                    "needs no knowledge of the pair. Both links carry "
                    "traffic. When a leaf goes away the bond drops to one "
                    "member and half its rate and stays up, which is the "
                    "hero counter of this twin."
                ),
            ),
            CatalogOption(
                id="orphan-port",
                name="Single-homed (orphan) port",
                summary=(
                    "A server or appliance with one cable to one leaf. It "
                    "works, and it goes down with that leaf."
                ),
                details=(
                    "Dell's VLT documentation calls a port attached to "
                    "only one peer an orphan port. It forwards normally "
                    "and can reach dual-homed servers through the "
                    "interconnect, but when its leaf reloads it is "
                    "offline for the whole reload. The counterfactual "
                    "column in this twin's telemetry is a rack made "
                    "entirely of such ports."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="gateway",
        name="Routing at the leaf",
        blurb=(
            "The pair is a Layer 2 trick for the servers. Above it, each "
            "leaf is an ordinary router, and the servers' gateway has to "
            "survive a reload too."
        ),
        limits="The spines see two routers, not one; nothing about the pairing reaches them",
        region_ids=["uplinks", *_SPINES, *_LEAVES],
        options=[
            CatalogOption(
                id="vrrp-active-active",
                name="Active/active gateway on both leaves",
                summary=(
                    "Both leaves answer for the servers' default gateway, "
                    "so routed traffic survives the loss of either."
                ),
                details=(
                    "Dell's spec sheet lists VRRP Active/Active and Routed "
                    "VLT among the OS10 features. VRRP (Virtual Router "
                    "Redundancy Protocol) normally has one router answer "
                    "for a shared gateway address while the other waits. "
                    "On a VLT pair both forward for it, so a packet "
                    "leaving a server is routed by whichever leaf its "
                    "bond hashed it to, with no detour across the "
                    "interconnect."
                ),
            ),
            CatalogOption(
                id="routed-uplinks",
                name="Routed uplinks with BGP or OSPF",
                summary=(
                    "Each leaf peers with every spine on its own, and the "
                    "spines balance across both leaves."
                ),
                details=(
                    "The uplinks are point-to-point routed links running "
                    "BGP or OSPF, both listed on Dell's spec sheet. When a "
                    "leaf reloads, its routing sessions drop and the "
                    "spines send the rack's traffic to the other leaf. "
                    "When it returns, those sessions have to converge "
                    "before it should take server traffic, which is part "
                    "of what delay-restore waits for."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power-cooling",
        name="Power and cooling",
        blurb=(
            "Redundancy inside each box: two power supplies and six fan "
            "trays, all hot-swappable."
        ),
        limits="920 W maximum, 250 W typical per switch (Dell). Fan and supply airflow directions must match",
        region_ids=_LEAVES,
        options=[
            CatalogOption(
                id="psu-ac",
                name="Two AC power supplies, 1+1",
                summary=(
                    "Either supply can carry the switch; put them on "
                    "separate feeds."
                ),
                details=(
                    "The two leaves protect the rack against losing a "
                    "switch; the two supplies protect each switch against "
                    "losing a feed. Dell's support documentation notes "
                    "that redundant operation needs high-line input "
                    "(200 to 240 V). The PhysicsRackPower twin shows what "
                    "happens to a rack when a whole feed is lost."
                ),
            ),
            CatalogOption(
                id="psu-dc",
                name="DC power supplies",
                summary="The same 1+1 arrangement for DC-fed facilities.",
                details=(
                    "Dell lists DC supplies in both airflow directions. "
                    "Nothing else about the switch changes."
                ),
            ),
            CatalogOption(
                id="fan-trays",
                name="Six fan trays",
                summary=(
                    "Twelve rotors in six hot-swap trays, with one rotor "
                    "of redundancy (Dell: 11 + 1)."
                ),
                details=(
                    "Each tray holds two rotors and can be replaced with "
                    "the switch running. The trays set the airflow "
                    "direction and must match the supplies."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="operations",
        name="Upgrades and sizing",
        blurb=(
            "What the pair asks of the people running it: an order of "
            "operations, and headroom."
        ),
        limits="Design and procedure, not parts",
        region_ids=[],
        options=[
            CatalogOption(
                id="upgrade-secondary-first",
                name="Upgrade one leaf at a time, secondary first",
                summary=(
                    "Dell's procedure for a VLT pair, and the sequence the "
                    "trace follows."
                ),
                details=(
                    "Stage the image on the secondary, reload it, wait for "
                    "it to rejoin and for delay-restore to expire, check "
                    "the pair, then do the same to the other leaf. Dell "
                    "accepts mismatched versions for the length of the "
                    "procedure and requires matching ones in production. "
                    "It also warns that an upgrade always carries some "
                    "risk of traffic loss: frames in flight when a leaf "
                    "goes down are lost."
                ),
            ),
            CatalogOption(
                id="size-for-half",
                name="Size the rack to run on one leaf",
                summary=(
                    "If normal load needs more than half the pair's "
                    "capacity, losing a leaf degrades service."
                ),
                details=(
                    "Both leaves forward all the time, so it is easy to "
                    "let a rack grow into the full capacity of both. Then "
                    "a reload, or a failure, leaves the rack short. The "
                    "rule that follows from this twin's arithmetic is to "
                    "keep steady load under 50% of the pair on both the "
                    "server side and the uplink side. No bond down is a "
                    "promise about reachability, not about throughput."
                ),
            ),
        ],
    ),
]
