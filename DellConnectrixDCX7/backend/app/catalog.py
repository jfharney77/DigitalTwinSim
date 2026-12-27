"""Catalog for the Connectrix ED-DCX7 twin — backend data, like the anatomy.

Eleven categories: the first five are what you order (chassis, port blades,
core blades, control processors, power), the next four are what the fabric
does (login and naming, zoning, credits, congestion handling), and the last
two are what runs over and around it (protocols, management). Each category
maps to map regions via ``region_ids``; ``tests/test_catalog.py`` enforces
that the ids are real and that every use-case line resolves to an option.

Figures are Dell's, from the ED-DCX7 specification sheet (h18421), unless a
line says otherwise. Feature names that belong to Fabric OS are Broadcom's.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="chassis",
        name="Director chassis",
        blurb=L(
            standard=(
                "Two sizes of the same design. A director differs from a fixed "
                "switch in being modular and in having two of everything that "
                "could fail."
            ),
            novice=(
                "The director comes in two sizes that are built the same way. "
                "A director is a large switch made of cards you slide in, "
                "called blades, where a fixed switch is one sealed box. It "
                "also carries two of every part that could fail, so a single "
                "failure does not stop it."
            ),
            expert=(
                "Two chassis, one design: modular, with every failure-prone "
                "part duplicated."
            ),
        ),
        limits="Chassis ship empty: blades, power supplies and fans are ordered separately (Dell)",
        region_ids=["power-cooling", "core-c1", "core-c2"],
        options=[
            CatalogOption(
                id="ed-dcx7-8b",
                name="ED-DCX7-8B — 14U, eight port-blade slots",
                summary=(
                    "The large chassis: 384 device ports at 64 Gb/s with "
                    "48-port blades, plus 32 inter-chassis link connectors."
                ),
                details=L(
                    standard=(
                        "Eight vertical slots for port blades, two core routing "
                        "blades and two control processors in 14 rack units. "
                        "Dell's specification sheet gives 384 device ports at 64 "
                        "Gb/s with the 48-port blade and 30.9 Tb/s of aggregate "
                        "chassis bandwidth, and 512 ports and 39.6 Tb/s with the "
                        "64-port blade. The sheet's own overview paragraph "
                        "states the two port counts the other way round (512 at "
                        "64 Gb/s, 384 at 32 Gb/s); the per-blade arithmetic, 8 x "
                        "48 and 8 x 64, is what this twin follows."
                    ),
                    novice=(
                        "The tall version, 14 rack units high. It has eight "
                        "upright slots for port blades, the cards that servers "
                        "and storage plug into, and it also holds two core "
                        "blades and two control blades. With the 48-socket "
                        "blade that makes 8 x 48 = 384 sockets at the top "
                        "speed of 64 gigabits a second. With the 64-socket "
                        "blade it makes 8 x 64 = 512. Dell's specification "
                        "sheet gives those two numbers in its table and then "
                        "states them the other way round in its opening "
                        "paragraph. This twin follows the arithmetic."
                    ),
                    expert=(
                        "14U, 8 vertical port-blade slots, 2 core blades, 2 "
                        "CPs. 384 x 64G with FC64-48 (30.9 Tb/s aggregate) or "
                        "512 x 64G with FC64-64 (39.6 Tb/s). The sheet's "
                        "overview swaps the two counts; this twin follows 8 x "
                        "48 and 8 x 64."
                    ),
                ),
            ),
            CatalogOption(
                id="ed-dcx7-4b",
                name="ED-DCX7-4B — 8U, four port-blade slots",
                summary=(
                    "The small chassis: 192 device ports at 64 Gb/s with "
                    "48-port blades, plus 16 inter-chassis link connectors."
                ),
                details=L(
                    standard=(
                        "Four horizontal slots in 8 rack units, with the same "
                        "blades, the same Fabric OS and the same redundancy as "
                        "the larger chassis. Dell lists 15.7 Tb/s of aggregate "
                        "bandwidth with 48-port 64 Gb/s blades. It is the "
                        "choice for a fabric that needs director availability "
                        "and will not outgrow 256 ports."
                    ),
                    novice=(
                        "The short version, 8 rack units high, with four slots "
                        "that lie flat. It takes the same blades, runs the "
                        "same software and has the same spare parts as the "
                        "tall one. It suits a storage network that wants a "
                        "director's reliability and will never need more than "
                        "256 sockets."
                    ),
                    expert=(
                        "8U, 4 horizontal slots, same blades, Fabric OS and "
                        "redundancy. 15.7 Tb/s aggregate with FC64-48 (Dell). "
                        "For fabrics that stay under 256 ports."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="port-blades",
        name="Port blades",
        blurb=L(
            standard=(
                "The cards devices plug into. Each port negotiates speed, holds "
                "the buffers behind its credits and applies the zone filters."
            ),
            novice=(
                "These are the cards with the sockets that servers and storage "
                "plug into. Each socket, called a port, agrees a speed with "
                "the device on the other end of the cable. It holds the memory "
                "that incoming data waits in. It also checks every piece of "
                "data against the list of who is allowed to talk to whom."
            ),
            expert=(
                "Device-facing cards. Per port: speed negotiation, the receive "
                "buffers behind its credits, the zone filters."
            ),
        ),
        limits="Blade types can be mixed in one chassis; any Fibre Channel port can face a device or another switch",
        region_ids=["blade-hosts", "blade-storage"],
        options=[
            CatalogOption(
                id="blade-64g-48",
                name="48-port 64 Gb/s blade (Brocade FC64-48)",
                summary=(
                    "48 SFP+ ports at 64 Gb/s, also running 32, 16, 10 and "
                    "8 Gb/s. The blade this twin draws."
                ),
                details=L(
                    standard=(
                        "SFP+ is the small pluggable optical module a Fibre "
                        "Channel port takes. Each port senses the speed of the "
                        "device at the other end, so a 64 Gb/s blade serves "
                        "older 16 and 32 Gb/s adapters without change. Dell's "
                        "sheet gives the 64 Gb/s line rate as 57.8 Gb/s and "
                        "notes that 4 Gb/s is not supported. Dell sells it "
                        "populated with short-wave or long-wave optics."
                    ),
                    novice=(
                        "Each socket on this blade takes a small plug-in "
                        "module called an SFP+, which turns electrical signals "
                        "into light for the fibre cable. A port works out how "
                        "fast the device at the other end can go and matches "
                        "it, so this blade serves older, slower adapter cards "
                        "with no change. It does not go as low as 4 gigabits a "
                        "second. Dell sells the blade with the modules already "
                        "fitted, for short or long cable runs."
                    ),
                    expert=(
                        "SFP+, autonegotiating 64/32/16/10/8G; no 4G. 64G line "
                        "rate 57.8 Gb/s (Dell). Sold populated, SWL or LWL."
                    ),
                ),
            ),
            CatalogOption(
                id="blade-64g-64",
                name="64-port 64 Gb/s blade (Brocade FC64-64)",
                summary=(
                    "64 ports on one blade using double-density SFP-DD "
                    "optics: 512 ports at 64 Gb/s in the 8-slot chassis."
                ),
                details=L(
                    standard=(
                        "SFP-DD is "
                        + term("SFP-DD", "a pluggable module that carries two links in the space of one SFP+")
                        + ". Broadcom added this blade in 2023 and Dell lists "
                          "it at 64, 32 and 16 Gb/s. It raises the 8-slot "
                          "chassis from 384 to 512 device ports at the cost of "
                          "different optics and cabling (the SN connector in "
                          "place of the usual LC)."
                    ),
                    novice=(
                        "This blade fits 64 sockets where the other fits 48. "
                        "It does that with a module called SFP-DD, which "
                        "carries two links in the space one normally takes. In "
                        "the tall chassis that raises the count from 384 "
                        "sockets to 512. The price is that the modules and the "
                        "cable plugs are a different kind from the usual ones, "
                        "so the cabling has to change with it."
                    ),
                    expert=(
                        "SFP-DD, two links per cage; 64/32/16G. Added by "
                        "Broadcom in 2023. 384 to 512 ports in the 8-slot "
                        "chassis, on SN connectors instead of LC."
                    ),
                ),
            ),
            CatalogOption(
                id="blade-32g-48",
                name="48-port 32 Gb/s blade",
                summary=(
                    "48 SFP+ ports at 32 Gb/s, also running 16, 10, 8 and "
                    "4 Gb/s, for devices that will never use 64."
                ),
                details=L(
                    standard=(
                        "The blade for older estates: it is the only one of the "
                        "three that still runs 4 Gb/s. A chassis can carry it "
                        "beside 64 Gb/s blades, which is how a director "
                        "outlives several generations of servers and arrays "
                        "without a fabric rebuild."
                    ),
                    novice=(
                        "A blade for older equipment. It is the only one of "
                        "the three that still talks to devices at 4 gigabits a "
                        "second. It can sit in the same chassis as the faster "
                        "blades. That is how one director stays in service "
                        "while several generations of servers and storage come "
                        "and go around it, with nobody rebuilding the network."
                    ),
                    expert=(
                        "The only blade of the three that still runs 4G. Mixes "
                        "with 64G blades, so the fabric survives several "
                        "server and array generations."
                    ),
                ),
            ),
            CatalogOption(
                id="blade-extension",
                name="SAN extension blade (Brocade SX6)",
                summary=(
                    "Carries Fibre Channel and IP storage replication "
                    "between sites: 16 x 32 Gb/s FC ports, 16 x 1/10 GbE "
                    "and 2 x 40 GbE."
                ),
                details=L(
                    standard=(
                        "Fibre Channel over IP (FCIP) tunnels storage traffic "
                        "across a wide-area network to a second data centre, "
                        "which is how array replication such as PowerMax SRDF "
                        "reaches a distant site. Dell lists in-flight "
                        "compression and AES-GCM-256 encryption on the blade."
                    ),
                    novice=(
                        "Storage is often copied to a second data centre far "
                        "away, so the data survives if the first site is lost. "
                        "This blade carries that copying traffic. It wraps the "
                        "storage network's traffic inside ordinary "
                        "internet-style traffic, a method called Fibre Channel "
                        "over IP, so it can cross a long-distance link. Dell "
                        "lists that the blade can squeeze the data smaller and "
                        "scramble it on the way."
                    ),
                    expert=(
                        "FCIP tunnels for inter-site replication such as "
                        "PowerMax SRDF. In-flight compression and AES-GCM-256 "
                        "(Dell)."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="core-routing",
        name="Core routing blades and inter-chassis links",
        blurb=L(
            standard=(
                "Two blades in the middle of the chassis carry every frame that "
                "enters on one port blade and leaves on another, and connect "
                "directors to each other."
            ),
            novice=(
                "Two cards sit in the middle of the chassis. Data that comes "
                "in on one port blade and has to leave on a different one "
                "crosses one of them. They are also where one director is "
                "cabled to another."
            ),
            expert=(
                "Two blades switch all blade-to-blade traffic and carry the "
                "ICLs."
            ),
        ),
        limits="Two per chassis, both active; 32 ICL connectors on the 8-slot model, 16 on the 4-slot (Dell)",
        region_ids=["core-c1", "core-c2"],
        options=[
            CatalogOption(
                id="core-blades",
                name="Core routing blades (Brocade CR64-8 / CR64-4)",
                summary=(
                    "Redundant active/active switching between port blades; "
                    "Dell quotes 1.4 microseconds blade to blade."
                ),
                details=L(
                    standard=(
                        "Port blades connect to the core blades over a passive "
                        "backplane, a board with connectors and no active "
                        "parts. Both core blades carry traffic all the time, so "
                        "losing one reduces blade-to-blade capacity and cuts no "
                        "path. Two ports on the same port blade switch locally "
                        "without crossing the core: 460 nanoseconds at 64 Gb/s "
                        "by Dell's sheet."
                    ),
                    novice=(
                        "The port blades reach the core blades through the "
                        "backplane, a board at the back of the chassis that is "
                        "only connectors and wiring, with no active parts on "
                        "it. Both core "
                        "blades work all the time. If one is lost, the "
                        "director can carry less between blades, and every "
                        "route still works. When two devices are plugged into "
                        "the same port blade, their data never visits the core "
                        "at all, which is quicker."
                    ),
                    expert=(
                        "Passive backplane to both cores, active/active: "
                        "losing one costs capacity, not paths. Same-blade "
                        "traffic switches locally, 460 ns at 64G (Dell)."
                    ),
                ),
            ),
            CatalogOption(
                id="icl",
                name="Inter-chassis links (ICLs)",
                summary=(
                    "Optical connectors on the core blades that join "
                    "directors directly, without spending device ports."
                ),
                details=L(
                    standard=(
                        "An inter-switch link (ISL) is a Fibre Channel link "
                        "between two switches. An ICL is the same thing leaving "
                        "from the core blade through a four-lane QSFP "
                        "connector, so the device ports stay free for devices. "
                        "Dell lists 32 connectors (128 ports) on the 8-slot "
                        "chassis, enough for nine chassis in a full mesh or "
                        "twelve in a core-edge design, up to 4,608 ports."
                    ),
                    novice=(
                        "Big storage networks need several directors joined "
                        "together. Normally a link between two switches uses "
                        "up a socket that a server could have had. An "
                        "inter-chassis link leaves from the core blade "
                        "instead, through a wider plug that carries four links "
                        "at once, so every socket on the port blades stays "
                        "free for devices. Dell lists 32 of these plugs on the "
                        "tall chassis. That is enough to join nine chassis so "
                        "each is cabled to every other, or twelve in a "
                        "hub-and-spoke layout, up to 4,608 sockets in all."
                    ),
                    expert=(
                        "ISLs from the core blades over QSFP, four lanes each, "
                        "spending no device ports. 32 connectors (128 ports) "
                        "on the 8-slot: nine chassis full mesh or twelve "
                        "core-edge, 4,608 ports (Dell)."
                    ),
                ),
            ),
            CatalogOption(
                id="isl-trunking",
                name="ISL trunking",
                summary=(
                    "Up to eight 64 Gb/s links between two switches treated "
                    "as one 512 Gb/s link (Dell)."
                ),
                details=L(
                    standard=(
                        "A trunk spreads frames across its member links while "
                        "keeping them in order, so a pair of switches can be "
                        "joined by more bandwidth than one link carries and can "
                        "lose a member link without a path change. It applies "
                        "between directors and from a director to edge "
                        "switches."
                    ),
                    novice=(
                        "Two switches can be joined by several cables that "
                        "behave as one fat link. The switches spread the data "
                        "across the cables and still deliver it in the order "
                        "it was sent. The pair gets more capacity than one "
                        "cable can carry, and if one cable fails the rest "
                        "carry on without the route changing."
                    ),
                    expert=(
                        "In-order frame distribution across member links; a "
                        "lost member causes no path change. Director to "
                        "director and director to edge."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="control",
        name="Control processors and Fabric OS",
        blurb=L(
            standard=(
                "Two blades run the director's operating system and the fabric "
                "services. They switch no I/O."
            ),
            novice=(
                "Two cards run the director's software: its operating system "
                "and the services that let devices join and find each other. "
                "None of the data that servers send to storage passes through "
                "them."
            ),
            expert=(
                "Two blades run Fabric OS and the fabric services. No I/O "
                "crosses them."
            ),
        ),
        limits="Two per chassis, active and standby",
        region_ids=["cp-active", "cp-standby"],
        options=[
            CatalogOption(
                id="control-processors",
                name="Redundant control processor blades",
                summary=(
                    "One active and one standby, kept in sync, each with "
                    "its own Ethernet management port, serial console and "
                    "USB port."
                ),
                details=L(
                    standard=(
                        "Frames between devices are forwarded by hardware on "
                        "the port and core blades. The control processor "
                        "handles what needs software: logins, the name server, "
                        "zoning changes, routing between switches, management. "
                        "That split is why a control processor can fail over "
                        "without interrupting I/O already in flight."
                    ),
                    novice=(
                        "Moving data between devices is done by dedicated "
                        "chips on the port and core blades. The control "
                        "processor does the jobs that need software: letting "
                        "devices log in, keeping the directory of who is "
                        "connected, changing who may talk to whom, and "
                        "management. Because the two jobs are kept apart, the "
                        "spare control processor can take over from the "
                        "working one while data that is already moving keeps "
                        "moving."
                    ),
                    expert=(
                        "Forwarding is in port and core blade hardware; the CP "
                        "runs login, name server, zoning, inter-switch routing and management. "
                        "Hence CP failover without I/O interruption."
                    ),
                ),
            ),
            CatalogOption(
                id="fabric-os",
                name="Fabric OS",
                summary=(
                    "Broadcom's operating system for Brocade switches, "
                    "which Dell ships on Connectrix B-Series."
                ),
                details=L(
                    standard=(
                        "Dell lists non-disruptive firmware download and "
                        "activation: a new release is loaded on the standby "
                        "control processor, the two swap roles, and the other "
                        "is upgraded, while the blades keep switching. The "
                        "fabric can also be divided into Virtual Fabrics, "
                        "logical switches that share the chassis and are "
                        "managed apart."
                    ),
                    novice=(
                        "The director's software can be replaced while it "
                        "works. The new version is loaded onto the spare "
                        "control processor, the two swap jobs, and then the "
                        "other one is updated. The blades keep moving data "
                        "throughout. The software can also split one chassis "
                        "into several separate logical switches, called "
                        "Virtual Fabrics, each managed on its own."
                    ),
                    expert=(
                        "Non-disruptive download and activation by CP role "
                        "swap (Dell). Virtual Fabrics partition the chassis "
                        "into separately managed logical switches."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power and cooling",
        blurb="Hot-swappable supplies and fan trays, ordered with the chassis.",
        limits="8-slot: up to four supplies and three fan trays; five of six fans must run (Dell)",
        region_ids=["power-cooling"],
        options=[
            CatalogOption(
                id="psu-redundant",
                name="Redundant power supplies",
                summary=(
                    "Two supplies carry the 8-slot chassis on 200-240 V; "
                    "four give 2+2 redundancy."
                ),
                details=L(
                    standard=(
                        "On 100-120 V the 8-slot chassis needs all four "
                        "supplies. On 200-240 V two are enough, three give 2+1 "
                        "and four give 2+2, so each pair can sit on a separate "
                        "power feed. The 4-slot chassis runs on one and takes "
                        "two. Dell does not print a single maximum draw that "
                        "this twin can quote for a given blade mix, so no watts "
                        "are shown."
                    ),
                    novice=(
                        "How many power supplies the tall chassis needs "
                        "depends on the voltage of the wall power. On the "
                        "lower voltage it needs all four. On the higher "
                        "voltage two are enough, so a third or a fourth is a "
                        "spare, and with four the supplies can be split in "
                        "pairs across two separate power feeds. The short "
                        "chassis runs on one supply and has room for two. Dell "
                        "does not publish one maximum power figure that fits "
                        "every mix of blades, so this twin shows no watts."
                    ),
                    expert=(
                        "8-slot: 4 required at 100-120 V; at 200-240 V 2 carry "
                        "it, 2+1 or 2+2 on split feeds. 4-slot: 1 required, 2 "
                        "fitted. No watts shown: Dell prints no single maximum "
                        "draw for a given blade mix."
                    ),
                ),
            ),
            CatalogOption(
                id="airflow",
                name="Fan trays and airflow direction",
                summary=(
                    "Three trays of two fans, ordered for port-side intake "
                    "or port-side exhaust."
                ),
                details=L(
                    standard=(
                        "The direction is chosen at order time to match the "
                        "aisle the ports face, so the director can sit with "
                        "its cabling toward either the hot or the cold aisle. "
                        "A tray can be swapped while the chassis runs."
                    ),
                    novice=(
                        "Data centres line up their racks so that cold air "
                        "comes in on one side, the cold aisle, and hot air "
                        "leaves on the other, the hot aisle. The director's "
                        "fans can be ordered to blow either way, so its cables "
                        "can face whichever aisle the site prefers. The choice "
                        "is made when the director is bought. A fan tray can "
                        "be replaced while the director runs."
                    ),
                    expert=(
                        "Direction fixed at order to suit the aisle the ports "
                        "face. Trays hot-swap."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="login-naming",
        name="Fabric login and the name server",
        blurb=L(
            standard=(
                "The services every port meets first: one hands out addresses, "
                "the other is the directory."
            ),
            novice=(
                "Two services that every newly connected device meets before "
                "anything else. One gives the device an address on the "
                "network. The other is a directory where devices list "
                "themselves and look each other up."
            ),
            expert=(
                "The first two services a port meets: address assignment and "
                "the directory."
            ),
        ),
        limits="6,000 active devices per switch certified (Dell)",
        region_ids=["svc-login", "svc-nameserver"],
        options=[
            CatalogOption(
                id="fabric-login",
                name="Fabric login (FLOGI)",
                summary=(
                    "A port's first frame: it presents its World Wide Name "
                    "and receives a 24-bit address and its credits."
                ),
                details=L(
                    standard=(
                        "A World Wide Name (WWN) is "
                        + term("World Wide Name", "a 64-bit identifier fixed to an adapter port")
                        + ", in the way a MAC address is fixed to an Ethernet "
                          "port. Fabric login is sent to the well-known "
                          "address FFFFFE. Until it is accepted the port has "
                          "no address and the fabric forwards nothing for it."
                    ),
                    novice=(
                        "Every adapter port has a World Wide Name, a 64-bit "
                        "number fixed to it at the factory, in the way an "
                        "Ethernet port has a fixed MAC address. The first "
                        "thing a port does is send that name to a special "
                        "address the whole network knows, FFFFFE, and ask to "
                        "join. Until the network says yes, the port has no "
                        "address of its own and nothing it sends is passed on."
                    ),
                    expert=(
                        "FLOGI to FFFFFE with the port WWN; the accept assigns "
                        "the 24-bit FCID. No accept, no forwarding."
                    ),
                ),
            ),
            CatalogOption(
                id="name-server",
                name="Name server",
                summary=(
                    "The fabric's directory, at FFFFFC: ports register "
                    "themselves and hosts query it for targets."
                ),
                details=L(
                    standard=(
                        "Each port registers its names, address and the "
                        "protocols it speaks. A host's query is answered with "
                        "the ports it shares a zone with and no others. When "
                        "a zoned device joins or leaves, the fabric sends the "
                        "others a registered state change notification (RSCN) "
                        "so they look again."
                    ),
                    novice=(
                        "After joining, each port tells the directory its "
                        "names, its address and which storage languages it "
                        "speaks. When a server asks the directory what storage "
                        "exists, the answer lists only the ports the server "
                        "shares a zone with, a zone being an administrator's "
                        "list of devices allowed to talk. Everything else is "
                        "left out as if it were not there. When a device in a "
                        "server's zone arrives or leaves, the network sends "
                        "the others a notice so they ask again."
                    ),
                    expert=(
                        "Ports register names, FCID and FC-4 types. Queries "
                        "are zone-filtered. Membership changes go out as RSCNs "
                        "to zoned peers."
                    ),
                ),
            ),
            CatalogOption(
                id="npiv",
                name="NPIV",
                summary=(
                    "N_Port ID Virtualization: several logins, each with "
                    "its own WWN and address, through one physical port."
                ),
                details=L(
                    standard=(
                        "A hypervisor uses it to give a virtual machine its "
                        "own identity on the fabric, so the machine can be "
                        "zoned to its storage and keep that zoning when it "
                        "moves to another host. It is also how a small switch "
                        "in a blade enclosure presents its servers to a "
                        "director without becoming a switch in the fabric."
                    ),
                    novice=(
                        "One physical port can log in several times, each time "
                        "under a different name and with its own address. "
                        "Virtualization software uses this to give each "
                        "virtual machine its own identity on the storage "
                        "network. The machine can then be allowed its own "
                        "storage, and it keeps that permission when it moves "
                        "to another physical server. A small switch inside a "
                        "blade enclosure uses the same trick to present its "
                        "servers to the director without counting as another "
                        "switch in the network."
                    ),
                    expert=(
                        "Per-VM WWNs: zoning follows the VM across hosts. Also "
                        "how a small switch in a blade enclosure "
                        "presents servers without joining the fabric as a "
                        "switch."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="zoning",
        name="Zoning",
        blurb=L(
            standard=(
                "The administrator's statement of who may talk to whom. It "
                "filters the directory and it filters frames."
            ),
            novice=(
                "A zone is a short list of devices that are allowed to talk to "
                "one another. The administrator writes the zones. The network "
                "then uses them twice: it hides everything outside a device's "
                "zones from the directory, and it throws away data sent across "
                "a zone boundary."
            ),
            expert=(
                "Who may talk to whom. Filters name-server answers and filters "
                "frames."
            ),
        ),
        limits="Two ports may exchange frames only if some zone in the active zone set names both",
        region_ids=["svc-zoning", "blade-hosts", "blade-storage"],
        options=[
            CatalogOption(
                id="wwn-zoning",
                name="WWN zoning, one initiator per zone",
                summary=(
                    "Each zone names one host port and the target ports it "
                    "needs, by World Wide Name. What this twin runs."
                ),
                details=L(
                    standard=(
                        "Zoning by WWN follows a device if its cable moves to "
                        "another port; zoning by port number does not. Keeping "
                        "one initiator per zone means two hosts that share an "
                        "array port still share no zone, so they cannot "
                        "address each other and one host's state changes are "
                        "not announced to the other."
                    ),
                    novice=(
                        "A zone can list devices by their World Wide Names or "
                        "by the sockets they are plugged into. Listing by name "
                        "means the permission follows the device if its cable "
                        "is moved. Listing by socket does not. Putting only "
                        "one server in each zone has a second benefit. Two "
                        "servers that use the same storage port still have no "
                        "zone in common, so they cannot reach each other, and "
                        "what happens to one is not announced to the other."
                    ),
                    expert=(
                        "WWN membership follows a recabled device; port "
                        "membership does not. Single-initiator zones: hosts "
                        "sharing a target port share no zone, so no "
                        "host-to-host addressing and no cross-host RSCNs."
                    ),
                ),
            ),
            CatalogOption(
                id="peer-zoning",
                name="Peer zoning and target-driven zoning",
                summary=(
                    "One zone with a principal member, usually the array "
                    "port, that may talk to every peer while peers may not "
                    "talk to each other."
                ),
                details=L(
                    standard=(
                        "A peer zone gets the isolation of one-initiator zones "
                        "from a single zone per array port, which keeps large "
                        "zone sets manageable. Target-driven zoning lets the "
                        "array create its own peer zones as hosts are "
                        "provisioned on it. Dell lists both among the "
                        "director's fabric services."
                    ),
                    novice=(
                        "Writing one zone for every server gives a long list "
                        "on a large network. A peer zone gets the same "
                        "separation from one zone per storage port: the "
                        "storage port may talk to every server in the zone, "
                        "and the servers may not talk to each other. "
                        "Target-driven zoning goes a step further and lets the "
                        "storage array write these zones itself as servers are "
                        "set up on it. Dell lists both."
                    ),
                    expert=(
                        "Single-initiator isolation from one zone per target "
                        "port. With target-driven zoning the array creates its "
                        "peer zones at host provisioning. Both in Dell's "
                        "fabric services list."
                    ),
                ),
            ),
            CatalogOption(
                id="default-no-access",
                name="Default zoning: no access",
                summary=(
                    "A device in no zone reaches nothing. Permission is "
                    "something added, never something assumed."
                ),
                details=L(
                    standard=(
                        "The alternative default, all access, lets every "
                        "unzoned device see every other, and exists for "
                        "bringing up a small fabric quickly. With no access as "
                        "the default, forgetting to zone a new server leaves "
                        "it isolated, which is the safe way to fail."
                    ),
                    novice=(
                        "A network needs a rule for devices nobody has put in "
                        "a zone. One choice lets them see everything, which is "
                        "handy for getting a small network running quickly. "
                        "The other lets them see nothing. With the second "
                        "rule, a new server that someone forgot to zone is "
                        "simply cut off until the mistake is noticed. That is "
                        "the harmless way for the mistake to turn out."
                    ),
                    expert=(
                        "The alternative, all access, is for quick bring-up of "
                        "small fabrics. With no access, an unzoned server "
                        "fails isolated."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="flow-control",
        name="Buffer credits",
        blurb=L(
            standard=(
                "A frame is sent only while the sender holds a credit from the "
                "receiver. One option, on purpose: it is how the protocol "
                "works, not a feature to enable."
            ),
            novice=(
                "A sender may transmit a piece of data, called a frame, only "
                "while it holds a credit from the receiver, a credit being the "
                "receiver's promise that it has room. This catalog section has "
                "a single entry because credits are not an extra you switch "
                "on. They are how Fibre Channel works."
            ),
            expert=(
                "No credit, no frame. One option: it is the protocol, not a "
                "feature."
            ),
        ),
        limits="24,000 frame buffers per switching ASIC; 2,112-byte maximum payload (Dell)",
        region_ids=["blade-hosts", "blade-storage", "core-c1", "core-c2"],
        options=[
            CatalogOption(
                id="bb-credit",
                name="Buffer-to-buffer credit",
                summary=(
                    "Each link end is told how many frames it may have "
                    "outstanding; each frame spends one and the receiver "
                    "hands it back."
                ),
                details=L(
                    standard=(
                        "The count is exchanged at fabric login and stands for "
                        "receive buffers at the far end of that one link, so "
                        "the rule holds hop by hop. It makes the fabric "
                        "lossless without any device having to react to "
                        "congestion in time, which is the same design as "
                        "InfiniBand's credit-based flow control in the "
                        "Quantum-X800 twin, and the opposite default from "
                        "Ethernet. Long links need more credits, because more "
                        "frames are in flight at once. Dell also lists credit "
                        "recovery, which restores credits lost to link errors."
                    ),
                    novice=(
                        "When a link comes up, each end tells the other how "
                        "many frames it has room for. That number is the "
                        "sender's stock of credits. Every frame sent spends "
                        "one, and the receiver gives it back once it has dealt "
                        "with the frame. The rule applies to each cable "
                        "separately, one hop at a time. Because nothing is "
                        "sent without room waiting for it, nothing has to be "
                        "thrown away, and no device has to notice congestion "
                        "and slow down in time. InfiniBand, in the "
                        "Quantum-X800 twin, works the same way, and Ethernet "
                        "by default does not. A long cable holds more frames "
                        "in flight at once, so it needs more credits. Dell "
                        "also lists credit recovery, which gives back credits "
                        "that were lost to errors on the link."
                    ),
                    expert=(
                        "Exchanged at FLOGI, per link, hop by hop: lossless "
                        "without end-device congestion reaction, as in "
                        "InfiniBand (Quantum-X800 twin) and unlike default "
                        "Ethernet. Long links need more credits. Credit "
                        "recovery listed (Dell)."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="congestion",
        name="Congestion handling",
        blurb=L(
            standard=(
                "Credits prevent loss and cannot prevent waiting. These are the "
                "tools that find the device everyone is waiting for."
            ),
            novice=(
                "Credits make sure nothing is lost. They cannot stop things "
                "from having to wait. These tools look for the one device that "
                "everybody else is waiting for."
            ),
            expert=(
                "Credits stop loss, not waiting. These find the device causing "
                "the wait."
            ),
        ),
        limits="Feature names are Broadcom's (Fabric OS); the effect shown in the trace is illustrative",
        region_ids=["blade-hosts", "blade-storage"],
        options=[
            CatalogOption(
                id="fpi-monitoring",
                name="Fabric Performance Impact monitoring",
                summary=(
                    "Watches each port for time spent with no credit to "
                    "send and flags the device behind it."
                ),
                details=L(
                    standard=(
                        "A slow-drain device is "
                        + term("slow-drain device", "one that accepts frames more slowly than they arrive")
                        + ", so it returns credits late and the frames queued "
                          "for it hold buffers that other flows need. The "
                          "symptom appears on ports that are healthy. "
                          "Monitoring credit starvation per port is what "
                          "points at the cause instead of the victims. Dell "
                          "lists it under diagnostics, with the Monitoring and "
                          "Alerting Policy Suite (MAPS) that acts on it."
                    ),
                    novice=(
                        "Sometimes a device takes in data more slowly than the "
                        "data arrives. This is called slow drain. The device "
                        "is late giving credits back, so data bound for it "
                        "piles up in memory that other traffic needs. The "
                        "trouble then shows up on ports that have nothing "
                        "wrong with them. This monitoring measures, for each "
                        "port, how long it sat unable to send for want of a "
                        "credit. That points at the device causing the wait "
                        "and not at the ones suffering from it."
                    ),
                    expert=(
                        "Per-port credit-starvation time identifies the "
                        "slow-drain device, not its victims. Listed under "
                        "diagnostics with MAPS, which acts on it (Dell)."
                    ),
                ),
            ),
            CatalogOption(
                id="slow-drain-quarantine",
                name="Slow-drain device quarantine and Traffic Optimizer",
                summary=(
                    "Moves traffic bound for a flagged device, or groups "
                    "traffic by kind, onto separate virtual channels so "
                    "slow flows stop holding up fast ones."
                ),
                details=L(
                    standard=(
                        "A virtual channel is "
                        + term("virtual channel", "a subdivision of a link with credits of its own")
                        + ". Quarantine puts the slow device's traffic on a "
                          "low-priority one. Traffic Optimizer, which Dell "
                          "lists among the fabric services, sorts flows by "
                          "characteristics such as speed and protocol before "
                          "any device misbehaves. Neither repairs the device. "
                          "They limit how far its waiting spreads."
                    ),
                    novice=(
                        "A link can be divided into several lanes, called "
                        "virtual channels, and each lane has its own credits. "
                        "Quarantine moves the traffic for a slow device into a "
                        "low-priority lane, so its waiting no longer uses up "
                        "credits that others need. Traffic Optimizer sorts "
                        "traffic into lanes by kind, such as by speed, before "
                        "anything goes wrong. Neither one mends the slow "
                        "device. They keep its waiting from spreading."
                    ),
                    expert=(
                        "Virtual channels carry their own credits. Quarantine "
                        "moves the flagged device's flows to a low-priority "
                        "VC; Traffic Optimizer classifies flows by speed and "
                        "protocol in advance. Containment, not repair."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="protocols",
        name="Storage protocols",
        blurb=L(
            standard=(
                "Fibre Channel is the transport. What rides on it depends on "
                "the host and the array, and several can share one director."
            ),
            novice=(
                "Fibre Channel is the road. Different kinds of traffic can "
                "travel on it, depending on what the server and the storage "
                "both understand, and several kinds can use one director at "
                "once."
            ),
            expert=(
                "FC is the transport; the upper-layer protocol is the host's "
                "and array's choice, and several coexist."
            ),
        ),
        limits="SCSI and NVMe traffic run concurrently (Dell); FICON is not supported on the 64-port 32 Gb/s blade (Dell)",
        region_ids=["host-h1", "host-h2", "host-h3", "stor-s1", "stor-s2"],
        options=[
            CatalogOption(
                id="fcp-scsi",
                name="SCSI over Fibre Channel (FCP)",
                summary=(
                    "The long-standing way open-systems servers reach "
                    "block storage. What the trace carries."
                ),
                details=L(
                    standard=(
                        "After port login a host performs a process login for "
                        "the Fibre Channel Protocol for SCSI and sees the "
                        "array's volumes as disks. Almost every array and "
                        "every hypervisor supports it, which is why it is "
                        "still the default."
                    ),
                    novice=(
                        "SCSI is the long-established set of commands that "
                        "computers use to read and write disks. Once a server "
                        "has logged in to a storage port, it logs in once more "
                        "for SCSI, and then the storage's volumes appear to it "
                        "as ordinary disks. Nearly all storage and all "
                        "virtualization software understand it, so it remains "
                        "the usual choice."
                    ),
                    expert=(
                        "PLOGI then PRLI for FCP; LUNs appear as disks. "
                        "Near-universal array and hypervisor support keeps it "
                        "the default."
                    ),
                ),
            ),
            CatalogOption(
                id="fc-nvme",
                name="NVMe over Fibre Channel",
                summary=(
                    "The NVMe command set on the same ports, cables and "
                    "zones, for flash arrays that are held back by SCSI."
                ),
                details=L(
                    standard=(
                        "NVMe is the storage protocol designed for flash, with "
                        "many parallel queues and less work per command. It "
                        "uses the same login, naming and zoning as SCSI, and "
                        "the two run side by side on one port. Dell's claim of "
                        "a 50% latency reduction over the previous generation "
                        "of director is made with these workloads in mind."
                    ),
                    novice=(
                        "SCSI was designed when storage meant spinning disks. "
                        "NVMe is a newer set of commands designed for flash "
                        "storage, which has no moving parts: it runs many "
                        "queues of work side by side and does less work for "
                        "each command. It needs no new network. It uses the "
                        "same login, the same directory and the same zones, "
                        "and both kinds of traffic can share one port. When "
                        "Dell claims this director halves the delay of the one "
                        "before it, these are the workloads it has in mind."
                    ),
                    expert=(
                        "Same FLOGI, name server and zoning as FCP, concurrent "
                        "on one port. Dell's 50% latency claim over the prior "
                        "director generation is aimed at these workloads."
                    ),
                ),
            ),
            CatalogOption(
                id="ficon",
                name="FICON",
                summary=(
                    "The IBM mainframe's storage protocol on Fibre "
                    "Channel, with cascading between directors and FICON "
                    "CUP."
                ),
                details=L(
                    standard=(
                        "A mainframe reaches its disk and tape over FICON, and "
                        "its channel definitions name the director's ports "
                        "directly, so directors are the usual mainframe "
                        "switch. CUP (control unit port) lets the mainframe's "
                        "own tools manage and monitor the director in band. "
                        "PowerMax is the Dell array that takes FICON; the "
                        "PowerMax twin covers it."
                    ),
                    novice=(
                        "FICON is how an IBM mainframe reaches its disks and "
                        "tapes over Fibre Channel. A mainframe's configuration "
                        "names the director's ports directly, which is why "
                        "mainframes are normally connected through directors. "
                        "A feature called CUP lets the mainframe's own tools "
                        "watch and manage the director over the same cables "
                        "that carry the data. PowerMax is the Dell storage "
                        "array that speaks FICON, and the PowerMax twin covers "
                        "it."
                    ),
                    expert=(
                        "Channel definitions name director ports, hence "
                        "directors for mainframe. CUP gives in-band management "
                        "from the host. PowerMax is the Dell FICON array (see "
                        "its twin)."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management and security",
        blurb=L(
            standard=(
                "Where zones are written and alerts are read, and how the "
                "fabric defends its own configuration."
            ),
            novice=(
                "The place where an administrator writes zones and reads "
                "warnings, and the protections that stop the network's own "
                "settings from being tampered with."
            ),
            expert=(
                "Zone authoring, alerting, and protection of the fabric's own "
                "configuration."
            ),
        ),
        limits="Reaches the director over the control processors' Ethernet ports; no storage frame passes through it",
        region_ids=["sannav"],
        options=[
            CatalogOption(
                id="sannav",
                name="SANnav Management Portal",
                summary=(
                    "Broadcom's management application for Brocade "
                    "fabrics, sold by Dell with Connectrix B-Series."
                ),
                details=L(
                    standard=(
                        "One place to write zones, watch port health and "
                        "congestion across every switch in a fabric, and "
                        "push firmware. SANnav Global View rolls up several "
                        "portals. The director can also be managed alone "
                        "through its web tools, command line or REST API. "
                        "Dell's phrase for the monitoring and automatic "
                        "actions together is the autonomous SAN; that is "
                        "Dell's description."
                    ),
                    novice=(
                        "SANnav is one screen for the whole storage network: "
                        "an administrator writes zones there, watches the "
                        "health of every port and every switch, and sends out "
                        "software updates. A larger version, Global View, "
                        "gathers several of these screens into one. A single "
                        "director can also be managed by itself, through a web "
                        "page, typed commands or a programming interface. Dell "
                        "calls the combination of watching and automatic "
                        "action the autonomous SAN. That phrase is Dell's."
                    ),
                    expert=(
                        "Fabric-wide zoning, port health, congestion and "
                        "firmware. Global View aggregates portals. Per-switch: "
                        "Web Tools, CLI, REST. \"Autonomous SAN\" is Dell's "
                        "phrase."
                    ),
                ),
            ),
            CatalogOption(
                id="fabric-security",
                name="Fabric security",
                summary=(
                    "Device authentication, switch authentication, "
                    "encrypted links between switches and secure boot."
                ),
                details=L(
                    standard=(
                        "Zoning decides who may talk; it does not prove a "
                        "device is who its WWN says. Dell lists DH-CHAP "
                        "authentication between switches and devices, Device "
                        "Connection Control (which binds a WWN to a port), "
                        "switch binding, AES-GCM-256 encryption on "
                        "inter-switch links, role-based access control and "
                        "secure boot. A WWN can be forged, which is why "
                        "these exist beside zoning."
                    ),
                    novice=(
                        "Zoning decides who may talk. It takes each device's "
                        "World Wide Name on trust, and a name can be faked. "
                        "These features close that gap. Devices and switches "
                        "can be made to prove who they are. A name can be tied "
                        "to one socket, so the same name appearing elsewhere "
                        "is refused. Links between switches can be encrypted. "
                        "Administrators get only the powers their role needs, "
                        "and the director checks its own software as it "
                        "starts."
                    ),
                    expert=(
                        "Zoning authorizes; it does not authenticate, and WWNs "
                        "can be spoofed. DH-CHAP, Device Connection Control, "
                        "switch binding, AES-GCM-256 on ISLs, RBAC, secure "
                        "boot (Dell)."
                    ),
                ),
            ),
        ],
    ),
]
