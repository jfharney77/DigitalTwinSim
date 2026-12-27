"""Component catalog for the PowerSwitch S5448F-ON twin — backend data, not
frontend code, exactly like the other twins. Categories map onto the rack
map's regions via ``region_ids`` so the UI can light up where an option lives.
Copy is written for a technically skilled reader new to data-centre
switching: LACP, VLT, MC-LAG, ONIE, breakout and oversubscription are spelled
out on first use. Hardware figures come from Dell's S5448F-ON spec sheet;
pairing behaviour from Dell's OS10 VLT and SONiC MC-LAG documentation; sizing
is the twin's own arithmetic (engine.py) and is labelled illustrative."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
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
                details=L(
                    standard=(
                        "A 1RU switch, 11.67 kg with supplies and fans fitted. "
                        "Dell's spec sheet rates the fabric at 16 Tb/s full "
                        "duplex and 2.6 billion packets per second, with a "
                        "920 W maximum and 250 W typical draw. The control "
                        "plane is an 8-core Intel C3758 with 32 GB of memory. "
                        "Dell does not name the switching chip; the sheet says "
                        "its pipeline is programmable in NPL, Broadcom's "
                        "network programming language."
                    ),
                    novice=(
                        "A network switch joins computers together and passes data "
                        "between them. This one is 1RU, one rack unit high, which is the "
                        "thinnest standard size, and weighs 11.67 kg with its power "
                        "supplies and fans fitted. Dell's spec sheet says it can move 16 "
                        "terabits of data a second, counting both directions, and 2.6 "
                        "billion packets a second. It draws 250 watts in typical use and "
                        "920 at most. The part that runs the switch's own software is an "
                        "8-core Intel C3758 processor with 32 GB of memory. Dell does not "
                        "name the chip that does the actual switching. The sheet says "
                        "only that its behaviour can be programmed in NPL, a programming "
                        "language from the chip maker Broadcom. In this standard build, "
                        "cool air comes in at the side with the network ports and leaves "
                        "at the side with the power supplies."
                    ),
                    expert=(
                        "1RU, 11.67 kg fitted. 16 Tb/s full duplex, 2.6 Bpps, 920 W "
                        "maximum, 250 W typical (Dell). 8-core Intel C3758, 32 GB. "
                        "Switching chip unnamed; pipeline programmable in NPL."
                    ),
                ),
            ),
            CatalogOption(
                id="s5448f-psu-to-io",
                name="S5448F-ON — PSU to I/O panel airflow",
                summary=(
                    "The reverse build for racks where the ports face the "
                    "hot aisle, with tighter limits on optics power."
                ),
                details=L(
                    standard=(
                        "Same switch with fans and supplies that blow the other "
                        "way. Because the optics then sit in pre-heated air, "
                        "Dell restricts their power: its spec sheet allows 15 W "
                        "optics in all eight 400 GbE ports in the standard "
                        "direction and 6 W in this one, with a few ports "
                        "allowed more. Check the optics list before choosing "
                        "this direction for long-reach 400 GbE."
                    ),
                    novice=(
                        "This is the same switch with fans and power supplies that blow "
                        "the other way, for racks where the network ports face the warm "
                        "side. The catch concerns the optics, the small plug-in modules "
                        "that turn electrical signals into light for fibre cables. In "
                        "this direction they sit in air the switch has already warmed, so "
                        "Dell limits how much power they may use. Its spec sheet allows "
                        "15-watt optics in all eight 400 GbE ports in the standard "
                        "direction and only 6-watt ones in this direction, with a few "
                        "ports allowed more. Long-distance 400 GbE optics use more power, "
                        "so check Dell's optics list before choosing this direction for "
                        "them."
                    ),
                    expert=(
                        "Reverse airflow. Optics sit in pre-heated air, so Dell limits "
                        "them: 15 W in all eight 400 GbE ports in the standard direction, "
                        "6 W here, with a few ports allowed more. Check the optics list "
                        "for long-reach 400 GbE."
                    ),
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
                details=L(
                    standard=(
                        "SFP56-DD is "
                        + term("SFP56-DD", "a double-density small form-factor cage that carries 100 GbE as two 50 Gb/s lanes with PAM4 signalling")
                        + " (four voltage levels per symbol, two bits). "
                        "Dell's spec sheet is explicit that this is not the "
                        "older 4 x 25 Gb/s 100 GbE: QSFP28 optics and breakout "
                        "cables will not work here, so the server NIC and "
                        "cable have to match."
                    ),
                    novice=(
                        "These are the ports the servers plug into, each carrying 100 "
                        "gigabits a second. The socket is called SFP56-DD, a small socket "
                        "with twice the usual number of contacts. It carries 100 GbE as "
                        "two streams of 50 gigabits each, using a signalling method "
                        "called PAM4 that sends two bits at a time by using four voltage "
                        "levels. Dell's spec sheet is clear that this is not the older "
                        "kind of 100 GbE, which used four streams of 25 gigabits. The "
                        "older plug-in modules (QSFP28) and their splitter cables will "
                        "not work in these sockets. So the network card in the server and "
                        "the cable both have to match this newer kind."
                    ),
                    expert=(
                        "SFP56-DD: 100 GbE as 2 x 50 Gb/s PAM4. Not 4 x 25 Gb/s; QSFP28 "
                        "optics and breakouts do not work here, so server NIC and cable "
                        "must match."
                    ),
                ),
            ),
            CatalogOption(
                id="ports-10-25",
                name="10 / 25 / 50 GbE in the same cages",
                summary=(
                    "The cages also take SFP28 and SFP+ optics, so existing "
                    "25 GbE servers can move onto the pair unchanged."
                ),
                details=L(
                    standard=(
                        "Dell lists the 100 GbE ports as multi-rate: 10, 25, 50 "
                        "and 100 GbE, with support for its existing 25 GbE "
                        "(SFP28) and 10 GbE (SFP+) optics and cables. A rack "
                        "can therefore start with 25 GbE servers bonded at "
                        "50 Gb/s and move to 100 GbE one server at a time. The "
                        "pairing works the same at any speed; only the "
                        "capacity arithmetic changes."
                    ),
                    novice=(
                        "The same sockets also work at slower speeds. Dell lists them as "
                        "running at 10, 25, 50 or 100 gigabits a second, and says they "
                        "accept its existing 25-gigabit (SFP28) and 10-gigabit (SFP+) "
                        "modules and cables. So a rack can start with its present "
                        "25-gigabit servers, each using two links joined together for 50 "
                        "gigabits in all, and move to 100-gigabit links one server at a "
                        "time. The pairing of the two switches works the same way at any "
                        "speed. Only the sums about capacity change."
                    ),
                    expert=(
                        "Multi-rate 10/25/50/100 GbE cages accepting Dell's SFP28 and "
                        "SFP+ optics. Start at 25 GbE with 50 Gb/s bonds and migrate per "
                        "server; pairing is identical, only the capacity arithmetic "
                        "changes."
                    ),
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
                details=L(
                    standard=(
                        "With six of eight ports facing the spines, each leaf "
                        "has 2,400 Gb/s of uplink against 4,800 Gb/s of server "
                        "ports. That 2:1 ratio is the oversubscription: the "
                        "servers could in principle offer twice what the "
                        "uplinks carry. The split is this twin's illustration, "
                        "not a Dell rule. Each leaf's uplinks are its own, so "
                        "losing a leaf removes its uplinks along with its "
                        "server ports."
                    ),
                    novice=(
                        "Uplinks are the links from this switch (a leaf) up to the spine "
                        "switches, the layer that joins racks together. Each leaf has "
                        "eight 400-gigabit ports, and in this twin six of them go to the "
                        "spines. That gives each leaf 2,400 gigabits a second going up, "
                        "against 4,800 gigabits a second of ports facing the servers. The "
                        "servers could in principle send twice what the uplinks can "
                        "carry. That 2 to 1 ratio is called oversubscription. The "
                        "six-and-two split is this twin's example, not a Dell rule. Each "
                        "leaf's uplinks belong to it alone, so if a leaf is lost, its "
                        "uplinks go with its server ports."
                    ),
                    expert=(
                        "Six of eight 400 GbE ports per leaf to the spines: 2,400 Gb/s up "
                        "against 4,800 Gb/s down, 2:1 oversubscription. Illustrative "
                        "split, not a Dell rule. Uplinks are per leaf and are lost with "
                        "it."
                    ),
                ),
            ),
            CatalogOption(
                id="uplink-breakout",
                name="Breakout to 4 x 100 GbE or 2 x 200 GbE",
                summary=(
                    "A 400 GbE port split into slower links, to reach more "
                    "spines or 100 GbE spines already in place."
                ),
                details=L(
                    standard=(
                        "Dell lists the 400 GbE ports as multi-rate (10 through "
                        "400 GbE) and offers breakout cables from QSFP56-DD to "
                        "four QSFP28 or two QSFP56. Breakout is how a leaf "
                        "with eight cages reaches more than eight spine ports, "
                        "and how it joins a fabric whose spines are still "
                        "100 GbE. These ports, unlike the server-facing ones, "
                        "do accept QSFP28 optics."
                    ),
                    novice=(
                        "Breakout means splitting one fast port into several slower links "
                        "with a special cable. Dell lists the 400-gigabit ports as "
                        "working at any speed from 10 to 400, and offers cables that "
                        "split one port into four 100-gigabit links or two 200-gigabit "
                        "links. This is how a switch with only eight of these ports can "
                        "reach more than eight ports on the spine switches above it. It "
                        "is also how it joins a network whose spine switches still run at "
                        "100 gigabits. Unlike the server-facing ports, these ports do "
                        "accept the older QSFP28 modules."
                    ),
                    expert=(
                        "400 GbE ports are multi-rate (10 to 400 GbE) with QSFP56-DD "
                        "breakouts to 4 x QSFP28 or 2 x QSFP56: more than eight spine "
                        "ports from eight cages, or 100 GbE spines. These ports do accept "
                        "QSFP28."
                    ),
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
                details=L(
                    standard=(
                        "OS10 is the operating system the spec sheet leads "
                        "with and the one this twin's trace runs. It provides "
                        "the Layer 2 and Layer 3 protocols a leaf needs (LACP, "
                        "spanning tree, OSPF, BGP, VRRP) and VLT for pairing. "
                        "It keeps two image partitions, active and standby, "
                        "which is what lets a new version be staged while the "
                        "old one is still forwarding."
                    ),
                    novice=(
                        "A switch needs its own operating system, just as a computer "
                        "does. OS10 is Dell's, built on Linux. It is the one Dell's spec "
                        "sheet puts first and the one this twin's trace runs. It provides "
                        "the standard network protocols a leaf switch needs, and a "
                        "feature called VLT (Virtual Link Trunking) that makes two "
                        "switches act as a pair. It keeps two copies of its software, one "
                        "in use and one standing by. That is what lets a new version be "
                        "loaded into the spare copy while the old one carries on passing "
                        "traffic."
                    ),
                    expert=(
                        "Dell's Linux-based NOS and the one the trace runs: LACP, "
                        "spanning tree, OSPF, BGP, VRRP, and VLT. Active and standby "
                        "image partitions let a new version be staged while the old one "
                        "forwards."
                    ),
                ),
            ),
            CatalogOption(
                id="enterprise-sonic",
                name="Enterprise SONiC Distribution by Dell Technologies",
                summary=(
                    "Dell's supported build of the open-source SONiC; calls "
                    "the pairing MC-LAG."
                ),
                details=L(
                    standard=(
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
                    novice=(
                        "SONiC (Software for Open Networking in the Cloud) is an "
                        "operating system for switches whose code is open for anyone to "
                        "use. It was first written for the data centres of cloud "
                        "companies. Dell sells a version that it supports. Dell's 2022 "
                        "spec sheet for this switch listed it as planned for the future; "
                        "Dell's support pages now list the S5448F-ON among the switches "
                        "it runs on. Its way of pairing two switches is called MC-LAG "
                        "(multi-chassis link aggregation). It does the same job as OS10's "
                        "VLT under different names: a peer link between the two, a "
                        "keepalive session that checks the other is alive, and a shared "
                        "address called the MC-LAG system MAC. This repo's Z9964F and "
                        "SN6000 twins run SONiC in networks built for AI."
                    ),
                    expert=(
                        "Dell's supported SONiC build: roadmap on the 2022 spec sheet, "
                        "now listed for the S5448F-ON on Dell's support pages. MC-LAG is "
                        "VLT's equivalent: peer link, keepalive session, MC-LAG system "
                        "MAC. Z9964F and SN6000 run SONiC in AI fabrics."
                    ),
                ),
            ),
            CatalogOption(
                id="onie-only",
                name="No OS — ONIE only",
                summary=(
                    "The bare switch with only the installer, for sites "
                    "that load their own network OS."
                ),
                details=L(
                    standard=(
                        "ONIE (the Open Network Install Environment) is a small "
                        "boot environment that finds and installs a network OS "
                        "over the network. It runs only when no OS is "
                        "installed. The E3200 twin follows a switch through "
                        "that first boot step by step."
                    ),
                    novice=(
                        "You can buy the switch with no operating system on it, for sites "
                        "that want to load their own. All it carries then is ONIE, the "
                        "Open Network Install Environment. ONIE is a small starter "
                        "program that looks on the network for an operating system and "
                        "installs it. It runs only when no operating system is installed. "
                        "This repo's E3200 twin follows a switch through that first start "
                        "step by step."
                    ),
                    expert=(
                        "Bare switch with ONIE, which discovers and installs a NOS over "
                        "the network and runs only when none is installed. The E3200 twin "
                        "traces that boot."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "A server can join two network cables into one faster, safer "
                        "connection called a bond. The rule book for doing that is LACP, "
                        "the Link Aggregation Control Protocol, and it will only join "
                        "cables whose far ends report the same identity. That normally "
                        "means both cables go to one switch. VLT gets round this. It "
                        "gives both switches the same identity, an address called the "
                        "vlt-mac, and keeps their internal tables in step over the link "
                        "between them. A bond with one cable to each switch then works as "
                        "if both ended on a single switch. The two switches choose a "
                        "primary and a secondary. The choice does not switch back by "
                        "itself later, and it affects only who makes control decisions, "
                        "not who passes traffic. Dell notes the shared address is "
                        "optional, and that without it, connections on the surviving "
                        "switch drop and come back when the primary fails."
                    ),
                    expert=(
                        "Both leaves present one LACP system ID, the vlt-mac, and "
                        "synchronise forwarding tables over the interconnect, so a bond "
                        "split across them behaves as single-switch. Primary/secondary "
                        "election is non-preemptive and control-only. The shared MAC is "
                        "optional; without it the survivor's port channels flap on "
                        "primary failure."
                    ),
                ),
            ),
            CatalogOption(
                id="mclag",
                name="MC-LAG in Enterprise SONiC",
                summary=(
                    "The same arrangement under SONiC: peer link, keepalive "
                    "session, MC-LAG system MAC, active and standby roles."
                ),
                details=L(
                    standard=(
                        "MC-LAG in Dell's SONiC pairs two switches behind one "
                        "LACP identity, as VLT does. One difference Dell "
                        "documents: SONiC synchronises state over the "
                        "keepalive session, where OS10 uses the interconnect, "
                        "so in SONiC the keepalive must be up for the pair to "
                        "operate. This twin's trace is the OS10 sequence; the "
                        "SONiC one has the same shape and different timer "
                        "values."
                    ),
                    novice=(
                        "MC-LAG is how Dell's SONiC operating system makes two switches "
                        "act as one, the same job VLT does in OS10. The two switches "
                        "share one identity, so a server can join a cable to each into a "
                        "single bond. Dell documents one difference. In SONiC the two "
                        "switches keep each other up to date over the keepalive session, "
                        "the regular 'are you there' exchange. OS10 does that over the "
                        "direct link between the switches. So in SONiC the keepalive must "
                        "be working for the pair to operate at all. This twin's trace "
                        "shows the OS10 sequence. The SONiC one has the same shape with "
                        "different timer settings."
                    ),
                    expert=(
                        "SONiC's equivalent of VLT: two switches behind one LACP "
                        "identity. Documented difference: state synchronises over the "
                        "keepalive session, not the peer link, so the keepalive must be "
                        "up. The trace is the OS10 sequence; SONiC's has the same shape "
                        "and other timer values."
                    ),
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
                details=L(
                    standard=(
                        "In normal running the interconnect carries table "
                        "synchronisation and little data, because each leaf "
                        "sends traffic up its own uplinks. It earns its "
                        "bandwidth in a partial failure: if one server loses "
                        "its cable to leaf A, traffic arriving at leaf A for "
                        "that server crosses the interconnect to leaf B. Two "
                        "links rather than one means the interconnect itself "
                        "survives a cable or optic failure."
                    ),
                    novice=(
                        "The interconnect is the direct link between the two switches of "
                        "the pair. Here it uses two of each switch's eight 400-gigabit "
                        "ports, joined into one 800-gigabit connection; that is this "
                        "twin's choice. In normal running it carries little real traffic. "
                        "Mostly the switches use it to keep their tables in step, because "
                        "each switch sends traffic up through its own uplinks. It earns "
                        "its capacity when something partly fails. If one server loses "
                        "its cable to leaf A, data that arrives at leaf A for that server "
                        "crosses the interconnect to leaf B and reaches the server that "
                        "way. Using two links, not one, means the interconnect itself "
                        "survives a failed cable or plug-in module."
                    ),
                    expert=(
                        "Two QSFP56-DD ports per leaf as an 800 Gb/s port channel (the "
                        "twin's choice). Carries table sync and little data normally; in "
                        "a partial failure it carries traffic for a server whose link to "
                        "this leaf is down. Two links survive a cable or optic failure."
                    ),
                ),
            ),
            CatalogOption(
                id="vlti-breakout",
                name="VLTi on broken-out 100 GbE links",
                summary=(
                    "One 400 GbE port split four ways for a slimmer "
                    "interconnect, leaving seven ports for the spines."
                ),
                details=L(
                    standard=(
                        "A site that would rather keep its 400 GbE ports for "
                        "uplinks can build the interconnect from a breakout: "
                        "4 x 100 GbE from a single cage. That improves the "
                        "oversubscription to about 1.7:1 and puts the whole "
                        "interconnect on one cage, which is the trade. "
                        "Illustrative sizing; Dell's guidance is about the "
                        "port-channel type, not its width."
                    ),
                    novice=(
                        "A site that wants to keep its 400-gigabit ports for uplinks can "
                        "build the link between the two switches another way. It takes a "
                        "single 400-gigabit port and splits it with a breakout cable into "
                        "four 100-gigabit links. That leaves seven ports for the spines "
                        "and improves the ratio of server capacity to uplink capacity to "
                        "about 1.7 to 1. The price is that the whole link between the "
                        "switches now depends on one socket. The sizes here are "
                        "illustrative. Dell's guidance is about what kind of connection "
                        "to use, not how wide to make it."
                    ),
                    expert=(
                        "4 x 100 GbE from one cage as the interconnect, leaving seven "
                        "uplink ports: about 1.7:1 oversubscription, with the whole VLTi "
                        "on one cage. Illustrative; Dell's guidance concerns port-channel "
                        "type, not width."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "The heartbeat is a second, separate 'are you there' check "
                        "between the two switches. It runs over the management network, "
                        "the network used to administer equipment, and not over the "
                        "direct link between them. In OS10 it checks every 30 seconds "
                        "unless changed. It matters when the direct link goes down, "
                        "because each switch then needs to know whether the other is "
                        "still alive. If the heartbeat still answers, both are alive and "
                        "only the link failed. The secondary then shuts its server-facing "
                        "ports, so the two cannot pass traffic using tables that disagree "
                        "(a situation called split brain), and every server's bond "
                        "carries on through the primary. If the heartbeat is silent as "
                        "well, the other switch is gone, and the survivor takes the "
                        "primary role. Either way, no bond goes down."
                    ),
                    expert=(
                        "Backup liveness over out-of-band management, 30 s default in "
                        "OS10. VLTi down with heartbeat up: the secondary shuts its "
                        "server-facing ports to prevent split brain. Heartbeat silent "
                        "too: the survivor takes primary. No bond goes down in either "
                        "case."
                    ),
                ),
            ),
            CatalogOption(
                id="delay-restore",
                name="Delay-restore timer",
                summary=(
                    "A rejoining leaf keeps its server-facing ports down "
                    "for a set time; 90 seconds by default in OS10."
                ),
                details=L(
                    standard=(
                        "A leaf that has just booted has empty tables. "
                        "Delay-restore "
                        + term("delay-restore", "holds its server-facing port channels down while it relearns addresses from its peer and its routes from the spines")
                        + ", so that servers do not "
                        "send it traffic it would drop. The cost is that the "
                        "half-capacity window after a reload is longer than "
                        "the reload. Dell advises a value no shorter than the "
                        "IGMP query interval where multicast snooping is in "
                        "use. A Dell SONiC example shows 300 seconds."
                    ),
                    novice=(
                        "A switch that has just restarted knows nothing yet. Its tables "
                        "of where every computer is are empty. The delay-restore timer "
                        "keeps its server-facing ports switched off for a set time while "
                        "it relearns addresses from its partner and routes from the spine "
                        "switches. Otherwise servers would send it traffic it would have "
                        "to throw away. In OS10 the timer is 90 seconds unless changed. "
                        "The price is that the rack runs at half capacity for longer than "
                        "the restart itself takes. Where a feature called multicast "
                        "snooping is in use, Dell advises setting the timer no shorter "
                        "than the IGMP query interval, a related timer. One Dell example "
                        "for SONiC shows 300 seconds."
                    ),
                    expert=(
                        "Holds a rejoining leaf's server-facing port channels down (90 s "
                        "default in OS10) while it relearns MACs from the peer and routes "
                        "from the spines. Extends the half-capacity window past the "
                        "reload. No shorter than the IGMP query interval with snooping; a "
                        "Dell SONiC example shows 300 s."
                    ),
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
                details=L(
                    standard=(
                        "The server runs the same bond it would run against a "
                        "single switch (IEEE 802.3ad, mode 4 on Linux) and "
                        "needs no knowledge of the pair. Both links carry "
                        "traffic. When a leaf goes away the bond drops to one "
                        "member and half its rate and stays up, which is the "
                        "hero counter of this twin."
                    ),
                    novice=(
                        "This is the arrangement the trace shows. The server has one "
                        "cable to each switch and joins the two into one connection, a "
                        "bond, using the standard method called LACP (IEEE 802.3ad, known "
                        "as mode 4 on Linux). It is exactly the bond the server would set "
                        "up with a single switch, and the server needs to know nothing "
                        "about there being two. Both cables carry traffic. When one "
                        "switch goes away, the bond drops to one cable and half its "
                        "speed, and stays up. The count of bonds that stay up is the "
                        "headline number of this twin."
                    ),
                    expert=(
                        "A standard 802.3ad bond (mode 4 on Linux), one member per leaf, "
                        "unaware of the pair. Both links forward. Losing a leaf halves "
                        "the bond's rate and leaves it up: the twin's hero counter."
                    ),
                ),
            ),
            CatalogOption(
                id="orphan-port",
                name="Single-homed (orphan) port",
                summary=(
                    "A server or appliance with one cable to one leaf. It "
                    "works, and it goes down with that leaf."
                ),
                details=L(
                    standard=(
                        "Dell's VLT documentation calls "
                        + term("orphan port", "a port attached to only one peer")
                        + " an orphan port. It forwards normally "
                        "and can reach dual-homed servers through the "
                        "interconnect, but when its leaf reloads it is "
                        "offline for the whole reload. The counterfactual "
                        "column in this twin's telemetry is a rack made "
                        "entirely of such ports."
                    ),
                    novice=(
                        "Some servers or appliances have only one cable, to only one of "
                        "the two switches. Dell's VLT documentation calls the port they "
                        "plug into an orphan port. It works normally, and it can reach "
                        "the two-cable servers by way of the link between the switches. "
                        "But when its switch restarts, it is offline for the whole "
                        "restart. This twin's readings include a 'what if' column, and "
                        "that column is a rack built entirely of ports like this."
                    ),
                    expert=(
                        "Dell's term for a port attached to one VLT peer. Forwards "
                        "normally and reaches dual-homed servers over the interconnect, "
                        "but is offline for its leaf's whole reload. The telemetry's "
                        "counterfactual column is a rack of these."
                    ),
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
                details=L(
                    standard=(
                        "Dell's spec sheet lists VRRP Active/Active and Routed "
                        "VLT among the OS10 features. VRRP (Virtual Router "
                        "Redundancy Protocol) normally has one router answer "
                        "for a shared gateway address while the other waits. "
                        "On a VLT pair both forward for it, so a packet "
                        "leaving a server is routed by whichever leaf its "
                        "bond hashed it to, with no detour across the "
                        "interconnect."
                    ),
                    novice=(
                        "Every server has a default gateway, the address it sends traffic "
                        "to when the destination is outside its own network. VRRP, the "
                        "Virtual Router Redundancy Protocol, lets two routers share one "
                        "such address. Normally only one of them answers for it while the "
                        "other waits in reserve. On a VLT pair both switches route "
                        "traffic sent to it. A packet leaving a server is routed by "
                        "whichever switch the server's bond happened to send it to, with "
                        "no side trip across the link between the switches. So routed "
                        "traffic survives the loss of either switch. Dell's spec sheet "
                        "lists VRRP Active/Active and Routed VLT among OS10's features."
                    ),
                    expert=(
                        "VRRP Active/Active and Routed VLT (Dell's OS10 feature list): "
                        "both leaves forward for the shared gateway, so a packet is "
                        "routed by whichever leaf the bond hashed it to, with no VLTi "
                        "detour."
                    ),
                ),
            ),
            CatalogOption(
                id="routed-uplinks",
                name="Routed uplinks with BGP or OSPF",
                summary=(
                    "Each leaf peers with every spine on its own, and the "
                    "spines balance across both leaves."
                ),
                details=L(
                    standard=(
                        "The uplinks are point-to-point routed links running "
                        "BGP or OSPF, both listed on Dell's spec sheet. When a "
                        "leaf reloads, its routing sessions drop and the "
                        "spines send the rack's traffic to the other leaf. "
                        "When it returns, those sessions have to converge "
                        "before it should take server traffic, which is part "
                        "of what delay-restore waits for."
                    ),
                    novice=(
                        "The uplinks are separate one-to-one links, each from one leaf "
                        "switch to one spine switch. Over each link the two switches "
                        "exchange routes, their lists of which networks can be reached "
                        "which way, using a routing protocol: BGP or OSPF, both listed on "
                        "Dell's spec sheet. When a leaf restarts, those exchanges stop, "
                        "and the spines send the rack's traffic to the other leaf. When "
                        "it comes back, the exchanges have to settle again before it "
                        "should take traffic from servers. That settling is part of what "
                        "the delay-restore timer waits for."
                    ),
                    expert=(
                        "Point-to-point routed links running BGP or OSPF. A reloading "
                        "leaf's sessions drop and the spines shift the rack to its peer; "
                        "on return the sessions must converge first, part of what "
                        "delay-restore waits for."
                    ),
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
                details=L(
                    standard=(
                        "The two leaves protect the rack against losing a "
                        "switch; the two supplies protect each switch against "
                        "losing a feed. Dell's support documentation notes "
                        "that redundant operation needs high-line input "
                        "(200 to 240 V). The PhysicsRackPower twin shows what "
                        "happens to a rack when a whole feed is lost."
                    ),
                    novice=(
                        "Each switch has two power supplies, and either one can run the "
                        "switch alone; '1+1' means one needed plus one spare. The two "
                        "switches protect the rack against losing a switch. The two "
                        "supplies protect each switch against losing one of its power "
                        "feeds, so plug them into separate feeds. Dell's support "
                        "documentation notes that this only works on the higher mains "
                        "voltage range, 200 to 240 volts. This repo's PhysicsRackPower "
                        "twin shows what happens to a rack when a whole feed is lost."
                    ),
                    expert=(
                        "1+1 AC supplies on separate feeds: the pair covers a lost "
                        "switch, the supplies a lost feed. Redundant operation needs "
                        "high-line input (200 to 240 V) per Dell. See PhysicsRackPower "
                        "for a lost feed."
                    ),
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
                details=L(
                    standard=(
                        "Each tray holds two rotors and can be replaced with "
                        "the switch running. The trays set the airflow "
                        "direction and must match the supplies."
                    ),
                    novice=(
                        "The switch is cooled by six fan trays. Each tray holds two fans, "
                        "twelve in all, and Dell says the switch needs eleven of them, so "
                        "one can fail. A tray can be pulled out and replaced while the "
                        "switch keeps running. The trays decide which way the air flows "
                        "through the switch, and they must blow the same way as the power "
                        "supplies."
                    ),
                    expert=(
                        "Six hot-swap trays of two rotors, 11 + 1 redundant (Dell). They "
                        "set the airflow direction and must match the supplies."
                    ),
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
                details=L(
                    standard=(
                        "Stage the image on the secondary, reload it, wait for "
                        "it to rejoin and for delay-restore to expire, check "
                        "the pair, then do the same to the other leaf. Dell "
                        "accepts mismatched versions for the length of the "
                        "procedure and requires matching ones in production. "
                        "It also warns that an upgrade always carries some "
                        "risk of traffic loss: frames in flight when a leaf "
                        "goes down are lost."
                    ),
                    novice=(
                        "This is Dell's procedure for updating the software on a pair, "
                        "and it is the sequence the trace follows. Load the new software "
                        "onto the secondary switch. Restart it. Wait for it to rejoin the "
                        "pair and for the delay-restore timer to run out. Check that the "
                        "pair is healthy. Then do the same to the other switch. Dell "
                        "accepts the two switches running different versions for as long "
                        "as the procedure takes, and requires matching versions in normal "
                        "service. It also warns that an upgrade always carries some risk "
                        "of losing traffic: data that is in transit at the moment a "
                        "switch goes down is lost."
                    ),
                    expert=(
                        "Stage on the secondary, reload, wait for rejoin and "
                        "delay-restore, verify, repeat on the other leaf. Version "
                        "mismatch is accepted only for the procedure. Frames in flight "
                        "when a leaf goes down are lost."
                    ),
                ),
            ),
            CatalogOption(
                id="size-for-half",
                name="Size the rack to run on one leaf",
                summary=(
                    "If normal load needs more than half the pair's "
                    "capacity, losing a leaf degrades service."
                ),
                details=L(
                    standard=(
                        "Both leaves forward all the time, so it is easy to "
                        "let a rack grow into the full capacity of both. Then "
                        "a reload, or a failure, leaves the rack short. The "
                        "rule that follows from this twin's arithmetic is to "
                        "keep steady load under 50% of the pair on both the "
                        "server side and the uplink side. No bond down is a "
                        "promise about reachability, not about throughput."
                    ),
                    novice=(
                        "Both switches pass traffic all the time, so it is easy to let a "
                        "rack grow until it needs the full capacity of both. Then a "
                        "restart or a failure of one switch leaves the rack short. The "
                        "rule that follows from this twin's arithmetic is to keep the "
                        "normal load under half of what the pair can carry, both on the "
                        "side facing the servers and on the uplinks. 'No bond down' is a "
                        "promise that every server can still be reached. It is not a "
                        "promise about how much traffic gets through."
                    ),
                    expert=(
                        "Both leaves forward, so racks drift into the pair's full "
                        "capacity and a reload leaves them short. Keep steady load under "
                        "50% of the pair on server side and uplinks. No bond down is "
                        "about reachability, not throughput."
                    ),
                ),
            ),
        ],
    ),
]
