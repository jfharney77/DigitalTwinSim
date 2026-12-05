"""Fabric-map data: one Connectrix ED-DCX7-8B director, its devices, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized: three hosts and two array ports stand for the hundreds a director
carries, two port blades for eight, and one fabric for the two (A and B) a
real storage network always builds (project scope guardrail: a correct mental
model over real counts).

Left to right, the map reads as the path a frame takes:

* **hosts** (initiators) on the left;
* the **host-side port blade**, where each host's link lands and where
  the fabric's zoning is enforced in hardware;
* two **core routing blades** in the middle, which carry frames from one
  port blade to another;
* the **storage-side port blade**;
* **array ports** (targets) on the right.

Above that row, and off it, sits the control plane: the two **control
processor blades** and the **fabric services** that run on the active one
(fabric login, the name server, the zone database), with **SANnav** small
and beside. Along the bottom, power and cooling.

The geometry lessons, all pinned by tests: every host is strictly left of
the director and every array port strictly right, so nothing reaches storage
except through it; the core blades sit between the port blades; the control
plane sits above the data row and never on it, because it grants permission
and then carries no I/O; and the manager is the smallest thing drawn.
"""

from __future__ import annotations

from .leveling import L
from .models import FabricAnatomy, FabricRegion, Photo, SourceLink, Stat

#: A licensed photograph, locked in ``photos.lock.json`` (docs/IMAGE_PIPELINE.md).
PHOTO_FC_SFP_TRANSCEIVER = Photo(
    url="/photos/fc-sfp-transceiver-1600.webp",
    caption="A generic Fibre Channel SFP+ optical transceiver (a QLogic-branded 16 Gb/s part, not Dell's). Every port on a director's port blade takes a module like this one, and the fibre plugs into the module.",
    credit="Antonio Kless · CC BY-SA 4.0 · Wikimedia Commons",
)

FABRIC_ILLO = Photo(
    url="/dcx7-login-and-zoning.svg",
    caption=(
        "Log in, then speak only inside your zone, schematically: three hosts "
        "and two array ports on one director, the three zones drawn as "
        "outlines, and the one frame aimed across a zone boundary stopped at "
        "the port blade."
    ),
    credit="Schematic illustration by this project — not a Dell or Broadcom product image",
)

_CORE_DESC = (
    "One of two core routing blades (Brocade's name is CR64-8). Port blades "
    "do not connect to each other directly: a frame that enters on one blade "
    "and leaves on another crosses a core blade, over the chassis backplane. "
    "Both core blades are active at once and traffic is shared between them, "
    "so losing one halves the blade-to-blade capacity without cutting any "
    "path. Dell quotes 1.4 microseconds blade to blade, against 460 "
    "nanoseconds for two ports on the same blade. The core blades also carry "
    "the 32 inter-chassis link (ICL) connectors that join one director "
    "directly to another."
)


ANATOMY = FabricAnatomy(
    id="dcx7",
    name="Connectrix ED-DCX7-8B · Fibre Channel director",
    vendor="Dell Technologies (Connectrix B-Series; built by Broadcom as the Brocade X7)",
    form_factor="14U chassis, 8 port-blade slots (ED-DCX7-4B: 8U, 4 slots)",
    generation="Gen 7 Fibre Channel, 64 Gb/s",
    year=2020,
    width=100,
    height=66,
    overview=L(
        novice=(
            "This is a director: a large, very reliable switch for a storage "
            "network. A storage network is a separate network whose only job "
            "is to connect servers to the disk arrays that hold their data, "
            "and most large ones speak a protocol called Fibre Channel. The "
            "director is a tall chassis that takes cards called blades. Port "
            "blades have the sockets that servers and storage plug into, 48 "
            "to a blade. Core blades sit in the middle and carry traffic from "
            "one port blade to another. Two control blades run the software. "
            "The thing to notice is that plugging a cable in gets a server "
            "nothing. It has to log in to the network and be given an "
            "address. It has to register its name. Then it can only see, and "
            "only send to, the storage that an administrator has put in the "
            "same zone as it, a zone being a short list of devices allowed to "
            "talk to one another. And even then it may send a piece of data "
            "only when the other end has said it has room for it. The map "
            "draws servers on the left, storage on the right, the director "
            "between them, and the parts that hand out permission in a row "
            "above, out of the path the data takes."
        ),
        plain=(
            "The Connectrix ED-DCX7-8B is Dell's 64 Gb/s Fibre Channel "
            "director, the Brocade X7 built by Broadcom: a 14U chassis with "
            "eight port-blade slots, two core routing blades and two control "
            "processor blades. Fibre Channel is the network that carries "
            "block storage traffic between servers (initiators) and arrays "
            "(targets). A device does not get to send by being plugged in. "
            "It logs in to the fabric and receives an address, registers "
            "with the fabric's name server, and learns only about the "
            "targets it shares a zone with, a zone being an administrator's "
            "list of devices allowed to talk. It then logs in to a target and "
            "sends I/O, one frame per credit the receiver has granted. On "
            "the map, hosts are on the left, array ports on the right, the "
            "data path runs through the blades between them, and the login, "
            "name and zoning services sit above that path because they grant "
            "permission and carry no I/O."
        ),
        standard=(
            "The Connectrix ED-DCX7-8B is Dell's 64 Gb/s Fibre Channel "
            "director, the Dell-branded Brocade X7 from Broadcom: a 14U "
            "chassis with eight port-blade slots, two active/active core "
            "routing blades and two active/standby control processor blades. "
            "With 48-port blades it carries 384 device ports at 64 Gb/s; "
            "Dell's specification sheet also lists a 64-port blade that takes "
            "it to 512. A director is the high-availability end of Fibre "
            "Channel switching, and Fibre Channel is a network in which a "
            "device must log in before it can speak and may speak only to "
            "what it was zoned with. A port performs fabric login (FLOGI) to "
            "get its 24-bit address, registers its World Wide Name (WWN) "
            "with the name server, and asks who else is there; the answer "
            "contains only members of its zones. It then performs port login "
            "(PLOGI) to a target and sends I/O under buffer-to-buffer "
            "credits: a frame is transmitted only while the sender holds a "
            "credit from the receiver. The map puts hosts on the left, array "
            "ports on the right, the port and core blades between them, and "
            "the fabric services above the data row, off the path of every "
            "I/O frame."
        ),
        technical=(
            "ED-DCX7-8B (Brocade X7-8): 14U, 8 port-blade slots, 2 CR64-8 "
            "core routing blades (active/active, 32 ICL QSFPs), 2 control "
            "processors (active/standby), Fabric OS. FC64-48 blades give 384 "
            "x 64G device ports; Dell also lists an FC64-64 SFP-DD blade for "
            "512. Access model: FLOGI to FFFFFE assigns the FCID and "
            "exchanges BB credit; PLOGI to the name server at FFFFFC and "
            "registration; name-server queries are zone-filtered; frame-level "
            "zoning is enforced in the port-blade ASICs; PLOGI and "
            "PRLI to the target; then class 3 I/O under R_RDY credit return. "
            "The map separates the control plane (CPs and services, top row) "
            "from the data path (port blade, core blade, port blade)."
        ),
        expert=(
            "X7-8 as Connectrix: 8 slots, 2 CR64-8, 2 CP. FLOGI, NS "
            "registration, zone-filtered GID, PLOGI/PRLI, class 3 under BB "
            "credit. Hard zoning in the port ASICs; control plane off the data path."
        ),
    ),
    regions=[
        # --- fabric services (run on the active control processor) ----------
        FabricRegion(
            id="svc-login", kind="service", label="Fabric login",
            x=24, y=3, w=16, h=7,
            description=(
                "The fabric login server, reached at the well-known address "
                "FFFFFE. Every device port's first frame goes here: FLOGI "
                "(fabric login) carries the port's World Wide Name, a 64-bit "
                "identifier burned into the adapter, and asks to join. The "
                "reply assigns a 24-bit Fibre Channel address and states how "
                "many buffer-to-buffer credits each side grants the other. "
                "Until that reply arrives the port has no address and "
                "nothing it sends is forwarded."
            ),
        ),
        FabricRegion(
            id="svc-nameserver", kind="service", label="Name server",
            x=42, y=3, w=16, h=7,
            description=(
                "The fabric's directory, at the well-known address FFFFFC. "
                "After fabric login a port logs in here and registers its "
                "names, its address and the protocols it speaks (SCSI over "
                "Fibre Channel, NVMe over Fibre Channel, or FICON for a "
                "mainframe). Hosts then ask it which targets exist. The "
                "answer is filtered: a host is told only about ports it "
                "shares a zone with, so a device outside its zones is not "
                "merely blocked, it is unlisted."
            ),
        ),
        FabricRegion(
            id="svc-zoning", kind="service", label="Zone database",
            x=60, y=3, w=16, h=7,
            description=(
                "The active zone set: the list of zones in force. A zone is "
                "a named group of ports, usually identified by World Wide "
                "Name, that may talk to one another; two ports with no zone "
                "in common may not. This twin runs with default zoning set "
                "to no access, so a device in no zone reaches nothing. The "
                "database lives on the control processor, but enforcement "
                "does not: the zone set is compiled into filters in the "
                "port-blade hardware, which check a frame before it is "
                "delivered to a zone member and discard it on a mismatch."
            ),
        ),
        FabricRegion(
            id="sannav", kind="manager", label="SANnav",
            x=85, y=3, w=12, h=6,
            description=(
                "SANnav Management Portal, Broadcom's management application "
                "for Brocade fabrics, which Dell sells with Connectrix "
                "B-Series. It runs on a separate server and reaches the "
                "director over the control processors' Ethernet management "
                "ports. This is where an administrator writes zones and "
                "where the director's health and congestion alerts are "
                "shown. No storage frame passes through it."
            ),
        ),
        # --- control processors ---------------------------------------------
        FabricRegion(
            id="cp-active", kind="control", label="Control processor (active)",
            x=24, y=12, w=25, h=6,
            description=(
                "The active control processor blade. It runs Fabric OS, the "
                "director's operating system, and with it the fabric "
                "services drawn above: login, the name server and the zone "
                "database. It does not switch I/O. Frames between devices "
                "are forwarded by the hardware on the port and core blades, "
                "which is why the standby can take over, or firmware can be "
                "upgraded, without interrupting traffic (Dell lists "
                "non-disruptive firmware activation)."
            ),
        ),
        FabricRegion(
            id="cp-standby", kind="control", label="Control processor (standby)",
            x=51, y=12, w=25, h=6,
            description=(
                "The standby control processor blade, kept in sync with the "
                "active one and ready to take over. Dell describes the pair "
                "as redundant active/passive. With two control processors, "
                "two core blades, redundant power supplies, fans and World "
                "Wide Name cards, the chassis has no single point of failure, "
                "which is what separates a director from a fixed switch."
            ),
        ),
        # --- the data path ----------------------------------------------------
        FabricRegion(
            id="blade-hosts", photo=PHOTO_FC_SFP_TRANSCEIVER, kind="portblade", label="Port blade · hosts",
            x=24, y=22, w=10, h=35,
            description=(
                "A 48-port 64 Gb/s port blade (Brocade's FC64-48), standing "
                "for the blades the hosts plug into. Each port negotiates "
                "its speed with the device (64, 32, 16, 10 or 8 Gb/s), holds "
                "the receive buffers behind its credits, and holds the "
                "zoning filters compiled from the zone database. A frame "
                "addressed to a port its sender is not zoned with is "
                "discarded by port-blade hardware and never delivered; "
                "which blade's chip does the check is a platform detail "
                "this twin does not assert. A real fabric usually mixes "
                "hosts and storage "
                "across blades; the two are separated here so the path is "
                "easy to follow."
            ),
        ),
        FabricRegion(
            id="core-c1", kind="core", label="Core routing blade 1",
            x=39, y=24, w=22, h=14, description=_CORE_DESC,
        ),
        FabricRegion(
            id="core-c2", kind="core", label="Core routing blade 2",
            x=39, y=41, w=22, h=14, description=_CORE_DESC,
        ),
        FabricRegion(
            id="blade-storage", kind="portblade", label="Port blade · storage",
            x=66, y=22, w=10, h=35,
            description=(
                "A second 48-port 64 Gb/s port blade, standing for the "
                "blades the arrays plug into. An array's front-end port is "
                "one device to the fabric but is shared by every host zoned "
                "to it, which is where congestion in a storage network "
                "starts: if one of those hosts stops taking delivery, the "
                "frames waiting for it use up the buffers this port's "
                "credits stand for."
            ),
        ),
        # --- hosts (initiators) -----------------------------------------------
        FabricRegion(
            id="host-h1", kind="host", label="Database host",
            x=3, y=23, w=15, h=9,
            description=(
                "A database server with a Fibre Channel host bus adapter "
                "(HBA), the card that plays the part a network card plays on "
                "Ethernet. In Fibre Channel terms it is an initiator: it "
                "starts conversations. It is in one zone, db_powermax, with "
                "the PowerMax port, so that port is the only target the name "
                "server will tell it about."
            ),
        ),
        FabricRegion(
            id="host-h2", kind="host", label="Virtualization host",
            x=3, y=35, w=15, h=9,
            description=(
                "A hypervisor host whose virtual machines keep their disks "
                "on the PowerStore array. It is in the zone vm_powerstore "
                "with the PowerStore port. It shares that array port with "
                "the test host, which matters later: when the test host "
                "stops returning credits, this host is the one kept waiting."
            ),
        ),
        FabricRegion(
            id="host-h3", kind="host", label="Test host",
            x=3, y=47, w=15, h=9,
            description=(
                "A test server, properly cabled, logged in and registered, "
                "and zoned to the PowerStore port in the zone "
                "test_powerstore. It plays two parts in the trace. First it "
                "aims a login at the PowerMax port, which it is not zoned "
                "with: it is inside the fabric with a valid address, which "
                "is exactly the position zoning exists to constrain. Later "
                "it becomes a slow-drain device, one that takes frames more "
                "slowly than they arrive and so is slow to hand credits back."
            ),
        ),
        # --- storage (targets) ------------------------------------------------
        FabricRegion(
            id="stor-s1", kind="storage", label="PowerMax port",
            x=82, y=24, w=15, h=14,
            description=(
                "A front-end Fibre Channel port on a PowerMax array, a "
                "target: it answers conversations that initiators start. "
                "One zone names it, db_powermax, with the database host. The "
                "same array would take FICON, the mainframe's protocol on "
                "Fibre Channel, on other ports of this director; the "
                "PowerMax twin in this repo covers what is behind the port."
            ),
        ),
        FabricRegion(
            id="stor-s2", kind="storage", label="PowerStore port",
            x=82, y=41, w=15, h=14,
            description=(
                "A front-end Fibre Channel port on a PowerStore appliance. "
                "Two zones name it, one with the virtualization host and one "
                "with the test host, so two hosts share this one port and "
                "its credits. Zones are written per host on purpose: the two "
                "hosts can each reach the port and cannot reach each other."
            ),
        ),
        # --- chassis ----------------------------------------------------------
        FabricRegion(
            id="power-cooling", kind="chassis", label="Power supplies and fan trays",
            x=24, y=59, w=52, h=5,
            description=(
                "Up to four power supplies and three fan trays of two fans "
                "each, all hot-swappable. Dell's specification sheet says "
                "two supplies carry the system on 200 to 240 V and four give "
                "2+2 redundancy, and that the chassis needs five of its six "
                "fans. Airflow is ordered in either direction, port-side "
                "intake or port-side exhaust. The chassis ships empty: "
                "blades, supplies and fans are ordered separately."
            ),
        ),
    ],
    stats=[
        Stat(label="Chassis", value="ED-DCX7-8B: 14U, 8 vertical port-blade slots · ED-DCX7-4B: 8U, 4 horizontal slots (Dell)"),
        Stat(label="Device ports (8-slot)", value="384 × 64 Gb/s with 48-port blades · 512 × 64 Gb/s with the 64-port SFP-DD blade (Dell)"),
        Stat(label="Chassis-to-chassis", value="32 ICL connectors on the core blades, 128 ports (Dell)"),
        Stat(label="Aggregate bandwidth (Dell)", value="30.9 Tb/s with 48-port 64G blades · 39.6 Tb/s with 64-port 64G blades"),
        Stat(label="Port-to-port latency (Dell)", value="460 ns on one blade at 64 Gb/s, including FEC · 1.4 µs blade to blade"),
        Stat(label="Frame buffers", value="24,000 per switching ASIC (Dell)"),
        Stat(label="Frame size / classes", value="2,112-byte payload · class 2, class 3, class F"),
        Stat(label="Mainframe", value="FICON, FICON cascading, FICON CUP"),
        Stat(label="Fabric limits (Dell)", value="6,000 active devices per switch; 56 switches and 19 hops certified"),
        Stat(label="Management", value="Fabric OS · SANnav Management Portal · REST API, CLI, Web Tools"),
        Stat(label="Availability (Dell)", value="Designed for 99.999% uptime; redundant control processors, core blades, power, fans, WWN cards"),
    ],
    photo=FABRIC_ILLO,
    sources=[
        SourceLink(
            label="Dell — Connectrix ED-DCX7 Enterprise Directors specification sheet (h18421, © 2024): chassis, blades, bandwidth, latency, frame buffers, fabric services, power and cooling",
            url="https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/h18421-connectrix-ed-dcx7-directors-ss.pdf",
        ),
        SourceLink(
            label="Dell — Connectrix storage networking product page",
            url="https://www.dell.com/en-us/dt/storage/connectrix.htm",
        ),
        SourceLink(
            label="Broadcom — Brocade X7 Director product brief",
            url="https://docs.broadcom.com/doc/X7-Director-PB",
        ),
        SourceLink(
            label="Broadcom — NetApp and Brocade product quick reference guide (X7-8 port and ICL rows)",
            url="https://docs.broadcom.com/doc/netapp-and-brocade-product-quick-reference-guide",
        ),
        SourceLink(
            label="Blocks & Files — Broadcom 64G Fibre Channel director blade (Aug 16, 2023): the 64-port blade and 512 ports",
            url="https://blocksandfiles.com/2023/08/16/broadcom-64g-fibre-channel-director/",
        ),
        SourceLink(
            label="StorageReview — 64G Fibre Channel expands with Brocade X7 director and 7850 switch",
            url="https://www.storagereview.com/news/64g-fibre-channel-expands-with-brocade-x7-director-7850-switch",
        ),
        SourceLink(
            label="Fujitsu — Brocade X7 Director data sheet (the same hardware, another vendor's sheet)",
            url="https://sp.ts.fujitsu.com/dmsp/Publications/public/ds_brocade-X7-Director-ww-en.pdf",
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
FABRIC_INTRO_TITLE = L(
    novice="Why plugging a server into a storage network gets it nothing",
    plain="How a host earns the right to reach its storage",
    standard="Log in before you speak, and speak only inside your zone",
    technical="ED-DCX7: FLOGI, name server, zoning, PLOGI, credits",
    expert="FLOGI, NS, zone, PLOGI, BB credit",
)

FABRIC_INTRO = L(
    novice=(
        "Watch three servers and two storage arrays join a storage network. "
        "Nothing can be sent at first. Each device has to log in and get an "
        "address, register its name, and be told which storage it is allowed "
        "to see. Only then does a server open a conversation with its "
        "storage and start moving data. After that the network is tested "
        "twice. One server tries to reach storage it was never given "
        "permission for, and the counter of frames delivered outside a zone "
        "stays at zero while a second counter shows the attempt was thrown "
        "away. Then one server gets slow, and you can see the real price of "
        "a network that never sends without permission: a neighbour sharing "
        "the same storage port has to wait."
    ),
    plain=(
        "The first half of the trace is permission: the director boots, "
        "links come up, each device logs in to the fabric, registers with "
        "the name server, learns only about the targets in its zones, and "
        "logs in to one. The second half is traffic under buffer credits, "
        "tested twice. A logged-in host aims a frame at a target outside "
        "its zones, and the hero counter, frames delivered outside a zone, "
        "stays at zero while the discard counter moves. Then a host stops "
        "returning credits, and a neighbour on the same array port stalls "
        "until the slow device's traffic is moved aside."
    ),
    standard=(
        "The trace has two halves. First, permission: the director boots "
        "and runs its self-tests, device links come up, and each port "
        "performs fabric login, registers with the name server, receives a "
        "zone-filtered answer about who it may reach, and performs port "
        "login to its target. Then, traffic: I/O flows one buffer-to-buffer "
        "credit per frame, and the rule is tested twice. A host that is "
        "logged in and zoned elsewhere aims a frame at a target outside its "
        "zones; frames delivered outside a zone stays at zero and the port "
        "blade's discard counter moves. Then that host becomes a slow-drain "
        "device, and the honest cost of never sending without a credit "
        "appears: the host sharing its array port waits, until the slow "
        "flow is quarantined."
    ),
    technical=(
        "Steps 0-6: boot and POST (max dwell), link up, FLOGI to FFFFFE, "
        "name-server registration at FFFFFC, zone-filtered query, "
        "PLOGI/PRLI. Steps 7-11: class 3 I/O under BB credit; an "
        "out-of-zone PLOGI discarded in hardware (frames outside zone 0, "
        "discards 1); a slow-drain initiator backing credits up to a shared "
        "target port (victim stall 700 ms/s, illustrative); quarantine to a "
        "low-priority virtual channel; steady."
    ),
    expert=(
        "Boot, FLOGI, NS, zone-filtered GID, PLOGI; then BB-credit I/O, an "
        "out-of-zone probe (0 delivered), slow drain and quarantine."
    ),
)


# --- Flow paths (future_enhancements/11) -----------------------------------
# The zoned I/O, for the moving markers on the fabric page: each host to the
# host-side port blade, that blade across the backplane to both core routing
# blades, the cores to the storage-side blade, and that blade to each array
# port. Every line is drawn in a gap between two blocks, so no marker crosses
# a label. The lines share one label and one field, ``io_gbps``: the legend
# gives the fabric's total once and no line claims a share of it. Only the
# host-to-storage direction is drawn.
from twinkit.flow import FlowPath  # noqa: E402

_R = {r.id: r for r in ANATOMY.regions}
_IO = dict(
    kind="data", label="Zoned I/O (hosts to storage drawn)",
    rate_field="io_gbps", unit="Gb/s",
)


def _mid(region) -> float:
    return region.y + region.h / 2


def _flow_paths() -> list[FlowPath]:
    host_blade, store_blade = _R["blade-hosts"], _R["blade-storage"]
    paths: list[FlowPath] = []
    for r in ANATOMY.regions:
        if r.kind == "host":
            paths.append(FlowPath(
                id=f"{r.id}-link", **_IO,
                points=[(r.x + r.w, _mid(r)), (host_blade.x, _mid(r))],
            ))
        elif r.kind == "core":
            paths.append(FlowPath(
                id=f"hosts-{r.id}", **_IO,
                points=[(host_blade.x + host_blade.w, _mid(r)), (r.x, _mid(r))],
            ))
            paths.append(FlowPath(
                id=f"{r.id}-storage", **_IO,
                points=[(r.x + r.w, _mid(r)), (store_blade.x, _mid(r))],
            ))
        elif r.kind == "storage":
            paths.append(FlowPath(
                id=f"{r.id}-link", **_IO,
                points=[(store_blade.x + store_blade.w, _mid(r)), (r.x, _mid(r))],
            ))
    return paths


ANATOMY = ANATOMY.model_copy(update={"flow_paths": _flow_paths()})
