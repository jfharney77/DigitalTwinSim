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

from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="chassis",
        name="Director chassis",
        blurb=(
            "Two sizes of the same design. A director differs from a fixed "
            "switch in being modular and in having two of everything that "
            "could fail."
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
                details=(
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
            ),
            CatalogOption(
                id="ed-dcx7-4b",
                name="ED-DCX7-4B — 8U, four port-blade slots",
                summary=(
                    "The small chassis: 192 device ports at 64 Gb/s with "
                    "48-port blades, plus 16 inter-chassis link connectors."
                ),
                details=(
                    "Four horizontal slots in 8 rack units, with the same "
                    "blades, the same Fabric OS and the same redundancy as "
                    "the larger chassis. Dell lists 15.7 Tb/s of aggregate "
                    "bandwidth with 48-port 64 Gb/s blades. It is the "
                    "choice for a fabric that needs director availability "
                    "and will not outgrow 256 ports."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="port-blades",
        name="Port blades",
        blurb=(
            "The cards devices plug into. Each port negotiates speed, holds "
            "the buffers behind its credits and applies the zone filters."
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
                details=(
                    "SFP+ is the small pluggable optical module a Fibre "
                    "Channel port takes. Each port senses the speed of the "
                    "device at the other end, so a 64 Gb/s blade serves "
                    "older 16 and 32 Gb/s adapters without change. Dell's "
                    "sheet gives the 64 Gb/s line rate as 57.8 Gb/s and "
                    "notes that 4 Gb/s is not supported. Dell sells it "
                    "populated with short-wave or long-wave optics."
                ),
            ),
            CatalogOption(
                id="blade-64g-64",
                name="64-port 64 Gb/s blade (Brocade FC64-64)",
                summary=(
                    "64 ports on one blade using double-density SFP-DD "
                    "optics: 512 ports at 64 Gb/s in the 8-slot chassis."
                ),
                details=(
                    "SFP-DD is a pluggable module that carries two links in "
                    "the space of one SFP+. Broadcom added this blade in "
                    "2023 and Dell lists it at 64, 32 and 16 Gb/s. It "
                    "raises the 8-slot chassis from 384 to 512 device ports "
                    "at the cost of different optics and cabling (the SN "
                    "connector in place of the usual LC)."
                ),
            ),
            CatalogOption(
                id="blade-32g-48",
                name="48-port 32 Gb/s blade",
                summary=(
                    "48 SFP+ ports at 32 Gb/s, also running 16, 10, 8 and "
                    "4 Gb/s, for devices that will never use 64."
                ),
                details=(
                    "The blade for older estates: it is the only one of the "
                    "three that still runs 4 Gb/s. A chassis can carry it "
                    "beside 64 Gb/s blades, which is how a director "
                    "outlives several generations of servers and arrays "
                    "without a fabric rebuild."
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
                details=(
                    "Fibre Channel over IP (FCIP) tunnels storage traffic "
                    "across a wide-area network to a second data centre, "
                    "which is how array replication such as PowerMax SRDF "
                    "reaches a distant site. Dell lists in-flight "
                    "compression and AES-GCM-256 encryption on the blade."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="core-routing",
        name="Core routing blades and inter-chassis links",
        blurb=(
            "Two blades in the middle of the chassis carry every frame that "
            "enters on one port blade and leaves on another, and connect "
            "directors to each other."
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
                details=(
                    "Port blades connect to the core blades over a passive "
                    "backplane, a board with connectors and no active "
                    "parts. Both core blades carry traffic all the time, so "
                    "losing one reduces blade-to-blade capacity and cuts no "
                    "path. Two ports on the same port blade switch locally "
                    "without crossing the core: 460 nanoseconds at 64 Gb/s "
                    "by Dell's sheet."
                ),
            ),
            CatalogOption(
                id="icl",
                name="Inter-chassis links (ICLs)",
                summary=(
                    "Optical connectors on the core blades that join "
                    "directors directly, without spending device ports."
                ),
                details=(
                    "An inter-switch link (ISL) is a Fibre Channel link "
                    "between two switches. An ICL is the same thing leaving "
                    "from the core blade through a four-lane QSFP "
                    "connector, so the device ports stay free for devices. "
                    "Dell lists 32 connectors (128 ports) on the 8-slot "
                    "chassis, enough for nine chassis in a full mesh or "
                    "twelve in a core-edge design, up to 4,608 ports."
                ),
            ),
            CatalogOption(
                id="isl-trunking",
                name="ISL trunking",
                summary=(
                    "Up to eight 64 Gb/s links between two switches treated "
                    "as one 512 Gb/s link (Dell)."
                ),
                details=(
                    "A trunk spreads frames across its member links while "
                    "keeping them in order, so a pair of switches can be "
                    "joined by more bandwidth than one link carries and can "
                    "lose a member link without a path change. It applies "
                    "between directors and from a director to edge "
                    "switches."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="control",
        name="Control processors and Fabric OS",
        blurb=(
            "Two blades run the director's operating system and the fabric "
            "services. They switch no I/O."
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
                details=(
                    "Frames between devices are forwarded by hardware on "
                    "the port and core blades. The control processor "
                    "handles what needs software: logins, the name server, "
                    "zoning changes, routing between switches, management. "
                    "That split is why a control processor can fail over "
                    "without interrupting I/O already in flight."
                ),
            ),
            CatalogOption(
                id="fabric-os",
                name="Fabric OS",
                summary=(
                    "Broadcom's operating system for Brocade switches, "
                    "which Dell ships on Connectrix B-Series."
                ),
                details=(
                    "Dell lists non-disruptive firmware download and "
                    "activation: a new release is loaded on the standby "
                    "control processor, the two swap roles, and the other "
                    "is upgraded, while the blades keep switching. The "
                    "fabric can also be divided into Virtual Fabrics, "
                    "logical switches that share the chassis and are "
                    "managed apart."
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
                details=(
                    "On 100-120 V the 8-slot chassis needs all four "
                    "supplies. On 200-240 V two are enough, three give 2+1 "
                    "and four give 2+2, so each pair can sit on a separate "
                    "power feed. The 4-slot chassis runs on one and takes "
                    "two. Dell does not print a single maximum draw that "
                    "this twin can quote for a given blade mix, so no watts "
                    "are shown."
                ),
            ),
            CatalogOption(
                id="airflow",
                name="Fan trays and airflow direction",
                summary=(
                    "Three trays of two fans, ordered for port-side intake "
                    "or port-side exhaust."
                ),
                details=(
                    "The direction is chosen at order time to match the "
                    "aisle the ports face, so the director can sit with "
                    "its cabling toward either the hot or the cold aisle. "
                    "A tray can be swapped while the chassis runs."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="login-naming",
        name="Fabric login and the name server",
        blurb=(
            "The services every port meets first: one hands out addresses, "
            "the other is the directory."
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
                details=(
                    "A World Wide Name (WWN) is a 64-bit identifier fixed "
                    "to an adapter port, in the way a MAC address is fixed "
                    "to an Ethernet port. Fabric login is sent to the "
                    "well-known address FFFFFE. Until it is accepted the "
                    "port has no address and the fabric forwards nothing "
                    "for it."
                ),
            ),
            CatalogOption(
                id="name-server",
                name="Name server",
                summary=(
                    "The fabric's directory, at FFFFFC: ports register "
                    "themselves and hosts query it for targets."
                ),
                details=(
                    "Each port registers its names, address and the "
                    "protocols it speaks. A host's query is answered with "
                    "the ports it shares a zone with and no others. When "
                    "a zoned device joins or leaves, the fabric sends the "
                    "others a registered state change notification (RSCN) "
                    "so they look again."
                ),
            ),
            CatalogOption(
                id="npiv",
                name="NPIV",
                summary=(
                    "N_Port ID Virtualization: several logins, each with "
                    "its own WWN and address, through one physical port."
                ),
                details=(
                    "A hypervisor uses it to give a virtual machine its "
                    "own identity on the fabric, so the machine can be "
                    "zoned to its storage and keep that zoning when it "
                    "moves to another host. It is also how a small switch "
                    "in a blade enclosure presents its servers to a "
                    "director without becoming a switch in the fabric."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="zoning",
        name="Zoning",
        blurb=(
            "The administrator's statement of who may talk to whom. It "
            "filters the directory and it filters frames."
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
                details=(
                    "Zoning by WWN follows a device if its cable moves to "
                    "another port; zoning by port number does not. Keeping "
                    "one initiator per zone means two hosts that share an "
                    "array port still share no zone, so they cannot "
                    "address each other and one host's state changes are "
                    "not announced to the other."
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
                details=(
                    "A peer zone gets the isolation of one-initiator zones "
                    "from a single zone per array port, which keeps large "
                    "zone sets manageable. Target-driven zoning lets the "
                    "array create its own peer zones as hosts are "
                    "provisioned on it. Dell lists both among the "
                    "director's fabric services."
                ),
            ),
            CatalogOption(
                id="default-no-access",
                name="Default zoning: no access",
                summary=(
                    "A device in no zone reaches nothing. Permission is "
                    "something added, never something assumed."
                ),
                details=(
                    "The alternative default, all access, lets every "
                    "unzoned device see every other, and exists for "
                    "bringing up a small fabric quickly. With no access as "
                    "the default, forgetting to zone a new server leaves "
                    "it isolated, which is the safe way to fail."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="flow-control",
        name="Buffer credits",
        blurb=(
            "A frame is sent only while the sender holds a credit from the "
            "receiver. One option, on purpose: it is how the protocol "
            "works, not a feature to enable."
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
                details=(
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
            ),
        ],
    ),
    CatalogCategory(
        id="congestion",
        name="Congestion handling",
        blurb=(
            "Credits prevent loss and cannot prevent waiting. These are the "
            "tools that find the device everyone is waiting for."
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
                details=(
                    "A slow-drain device is one that accepts frames more "
                    "slowly than they arrive, so it returns credits late "
                    "and the frames queued for it hold buffers that other "
                    "flows need. The symptom appears on ports that are "
                    "healthy. Monitoring credit starvation per port is "
                    "what points at the cause instead of the victims. Dell "
                    "lists it under diagnostics, with the Monitoring and "
                    "Alerting Policy Suite (MAPS) that acts on it."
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
                details=(
                    "A virtual channel is a subdivision of a link with "
                    "credits of its own. Quarantine puts the slow device's "
                    "traffic on a low-priority one. Traffic Optimizer, "
                    "which Dell lists among the fabric services, sorts "
                    "flows by characteristics such as speed and protocol "
                    "before any device misbehaves. Neither repairs the "
                    "device. They limit how far its waiting spreads."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="protocols",
        name="Storage protocols",
        blurb=(
            "Fibre Channel is the transport. What rides on it depends on "
            "the host and the array, and several can share one director."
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
                details=(
                    "After port login a host performs a process login for "
                    "the Fibre Channel Protocol for SCSI and sees the "
                    "array's volumes as disks. Almost every array and "
                    "every hypervisor supports it, which is why it is "
                    "still the default."
                ),
            ),
            CatalogOption(
                id="fc-nvme",
                name="NVMe over Fibre Channel",
                summary=(
                    "The NVMe command set on the same ports, cables and "
                    "zones, for flash arrays that are held back by SCSI."
                ),
                details=(
                    "NVMe is the storage protocol designed for flash, with "
                    "many parallel queues and less work per command. It "
                    "uses the same login, naming and zoning as SCSI, and "
                    "the two run side by side on one port. Dell's claim of "
                    "a 50% latency reduction over the previous generation "
                    "of director is made with these workloads in mind."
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
                details=(
                    "A mainframe reaches its disk and tape over FICON, and "
                    "its channel definitions name the director's ports "
                    "directly, so directors are the usual mainframe "
                    "switch. CUP (control unit port) lets the mainframe's "
                    "own tools manage and monitor the director in band. "
                    "PowerMax is the Dell array that takes FICON; the "
                    "PowerMax twin covers it."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management and security",
        blurb=(
            "Where zones are written and alerts are read, and how the "
            "fabric defends its own configuration."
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
                details=(
                    "One place to write zones, watch port health and "
                    "congestion across every switch in a fabric, and "
                    "push firmware. SANnav Global View rolls up several "
                    "portals. The director can also be managed alone "
                    "through its web tools, command line or REST API. "
                    "Dell's phrase for the monitoring and automatic "
                    "actions together is the autonomous SAN; that is "
                    "Dell's description."
                ),
            ),
            CatalogOption(
                id="fabric-security",
                name="Fabric security",
                summary=(
                    "Device authentication, switch authentication, "
                    "encrypted links between switches and secure boot."
                ),
                details=(
                    "Zoning decides who may talk; it does not prove a "
                    "device is who its WWN says. Dell lists DH-CHAP "
                    "authentication between switches and devices, Device "
                    "Connection Control (which binds a WWN to a port), "
                    "switch binding, AES-GCM-256 encryption on "
                    "inter-switch links, role-based access control and "
                    "secure boot. A WWN can be forged, which is why "
                    "these exist beside zoning."
                ),
            ),
        ],
    ),
]
