"""Chassis-anatomy data: the PowerStore base enclosure, annotated.

Like the GPU app's die anatomies and the R760's chassis floorplan, the
enclosure is *data*, not code: regions placed in a normalized coordinate
space the frontend renders as SVG. Geometry is stylized, traced from Dell's
own product photos and the PowerStore hardware guide — favor a correct
mental model over exact millimetres (project scope guardrail).

Top-down view: front of the enclosure (the 25 NVMe drive slots) at x=0,
rear (I/O modules and PSUs) at x=100. Node A is the top half, Node B the
bottom half — two mirror-image controller canisters in one 2U box. That
side-by-side layout is a drawing convention: in the real chassis the two 1U
nodes stack vertically, Node A on the bottom and Node B inverted on top
(Dell's "Introduction to the Platform" white paper, H18149).
"""

from __future__ import annotations

from . import line_art as _art
from twinkit.glossary import term

from .leveling import L
from .models import ChassisAnatomy, ChassisRegion, LineArt, Photo, PhotoHotspot, SourceLink, Stat


def _box(region_id: str, x0: float, y0: float, x1: float, y1: float) -> PhotoHotspot:
    """A rectangular hotspot, corners in 0-1 photo coordinates."""
    return PhotoHotspot(region_id=region_id,
                        points=[(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


# --- Product photographs (local files served from frontend/public) ----------

_CREDIT = "Dell Technologies product image"

P_FRONT = Photo(
    url="/powerstore2.webp",
    caption=("The base enclosure from the front: 25 hot-swap 2.5″ NVMe "
             "slots — there are no spinning disks or SAS SSDs in the data "
             "path, every slot speaks PCIe."),
    credit=_CREDIT,
)

# Hotspots on the front-and-rear photo, traced by eye with
# tools/hotspot_editor.html. Only what shows from outside is outlined: the
# fans, battery backup units, DIMMs, CPUs, node boards and the interconnect
# are inside the canisters, and the four NVRAM slots cannot be told from the
# other drives through the bezel. Slot 0 is taken to be the I/O module slot
# nearer the embedded module on each node (Node B is inverted, so its order
# mirrors Node A's).
_REAR_HOTSPOTS = [
    _box("drive-bay", 0.125, 0.040, 0.950, 0.345),
    # Node B, the upper canister.
    _box("psu-b", 0.035, 0.605, 0.228, 0.755),
    _box("iomod-b2", 0.236, 0.610, 0.415, 0.750),
    _box("iomod-b1", 0.421, 0.610, 0.605, 0.750),
    _box("mgmt-b", 0.742, 0.615, 0.862, 0.750),
    _box("embedded-b", 0.868, 0.620, 0.998, 0.750),
    # Node A, the lower canister.
    _box("embedded-a", 0.030, 0.785, 0.200, 0.930),
    _box("mgmt-a", 0.206, 0.785, 0.330, 0.930),
    _box("iomod-a1", 0.465, 0.780, 0.645, 0.930),
    _box("iomod-a2", 0.651, 0.780, 0.836, 0.930),
    _box("psu-a", 0.846, 0.775, 0.998, 0.935),
]

P_REAR = Photo(
    url="/powerstore4.webp",
    caption=("Front bezel and rear view of the appliance. The rear is two "
             "stacked 1U controller canisters — Node B on top, inverted, "
             "above Node A — each a complete x86 computer with its own power "
             "supply. The floorplan here lays them side by side instead. "
             "From outside you can see the drive bay behind the bezel and, "
             "on each node, the power supply, two I/O module slots, the "
             "embedded module's four-port card and the management ports; "
             "everything else in the drawing is inside the canisters."),
    credit=_CREDIT,
    hotspots=_REAR_HOTSPOTS,
)

P_NODES = Photo(
    url="/powerstore1.webp",
    caption=("Rear port map: each node exposes an embedded module (mezz "
             "ports, management and service ports) plus two slots for "
             "hot-swap I/O modules."),
    credit=_CREDIT,
)

P_IOMOD = Photo(
    url="/powerstore3.webp",
    caption=("A 100 GbE I/O module mid-service. The orange touch-points mark "
             "everything that can be swapped in the field without powering "
             "the appliance down."),
    credit=_CREDIT,
)


# --- Per-node region descriptions (shared A/B text) --------------------------

_FAN_DESC = L(
    standard=(
        "The node's internal fan pack: seven redundant fan modules, of which "
        "the node can lose one and keep running. Airflow runs front to rear: in "
        "over the NVMe drives, through the node canister, out past the PSU. "
        "Cooling is per node — losing one node's fans never takes down the other."
    ),
    novice=(
        "The set of fans inside this node. There are seven fan modules, "
        "and the node keeps running if one of them fails. Air moves "
        "from the front of the box to the back. It comes in over the "
        "drives, passes through the node, and leaves past the power "
        "supply. Each node is cooled by its own fans, so if one node "
        "loses its fans, the other node is not affected."
    ),
    expert=(
        "Seven redundant fan modules per node, N+1. Front-to-rear "
        "airflow over the drives, through the canister, out past the "
        "PSU. Cooling is per node."
    ),
)

_BBU_DESC = L(
    standard=(
        "Battery backup unit. On AC loss it does not keep the array running — "
        "it powers the NVRAM drive slots and the node's management controller "
        "just long enough for the NVRAM drives to 'vault': "
        + term(
            "vault",
            "copy their volatile contents into flash inside the same "
            "drive",
        )
        + ", so no acknowledged write "
        "is ever lost. Each node's BBU backs half of the NVRAM slots. Think "
        "brief ride-through, not minutes of UPS."
    ),
    novice=(
        "This is the battery backup unit. When the mains power fails, "
        "it does not keep the array running. It supplies power to the "
        "slots that hold the NVRAM drives, and to the node's small "
        "management computer, for just long enough for the NVRAM drives "
        "to 'vault'. NVRAM drives are the fast drives that hold new "
        "writes. Vaulting means each one copies what it holds in "
        "working memory into permanent flash memory inside the same "
        "drive. That way, no write that a server was told was safe is "
        "ever lost. Each node's battery backs half of the NVRAM slots. "
        "It gives a brief moment of power. It is not the kind of "
        "battery supply that keeps equipment running for minutes."
    ),
    expert=(
        "On AC loss the BBU holds up the NVRAM drive slots and the "
        "node's management controller long enough for the NVRAM drives "
        "to vault to their own flash. Each node's BBU backs half the "
        "NVRAM slots. Ride-through, not a UPS."
    ),
)

_CPU_DESC = L(
    standard=(
        "The node's Intel Xeon Scalable processors. Each controller node is a "
        "complete x86 server in a canister — dual-socket on the 1200T through "
        "9200T, single-socket on the entry 500T — and the model tiers differ "
        "mainly in core count and DRAM. Dell's spec sheet lists the 5200T at "
        "four CPUs, 96 cores and 1,152 GB of memory per appliance. All data "
        "services — deduplication, compression, RAID math — run here."
    ),
    novice=(
        "These are the node's processors, from Intel's Xeon Scalable "
        "range. Each controller node is a complete server, of the same "
        "kind as an ordinary PC-style server, packed into a unit that "
        "slides into the back of the box. The models from the 1200T to "
        "the 9200T have two processors in each node, and the smallest "
        "model, the 500T, has one. The models differ mostly in how many "
        "processor cores and how much memory they have. Dell's spec "
        "sheet lists the 5200T with four processors, 96 cores and 1,152 "
        "GB of memory for the whole appliance. All of the array's work "
        "on data is done here: finding duplicate data, compressing it, "
        "and working out the extra information that lets the array "
        "survive a failed drive."
    ),
    expert=(
        "Intel Xeon Scalable. Each node is an x86 server in a canister: "
        "dual-socket on the 1200T to 9200T, single-socket on the 500T; "
        "tiers differ mainly in cores and DRAM. 5200T: four CPUs, 96 "
        "cores, 1,152 GB per appliance. Dedupe, compression and RAID "
        "math run here."
    ),
)

_DIMM_DESC = L(
    standard=(
        "The node's DRAM bank. Used for the operating system, metadata, and "
        "read caching. It is not where a write is made safe: before the host "
        "gets an acknowledgement the write is committed to a mirrored pair of "
        "NVRAM drives in the shared front bay, so a node failure never loses an "
        "acknowledged write. (The PowerStore 500 has no NVRAM drives and caches "
        "writes in node DRAM; this map is the 5200T.)"
    ),
    novice=(
        "This is the node's main working memory, called DRAM. It is "
        "used by the operating system, for the array's records of where "
        "data is stored, and to keep copies of recently read data close "
        "at hand. It forgets everything when the power goes off, so it "
        "is not where a new write is made safe. Before a server is told "
        "that its write succeeded, the write is stored on a mirrored "
        "pair of NVRAM drives in the drive bay that both nodes share. "
        "So if a node fails, no write that was confirmed is lost. (The "
        "PowerStore 500 has no NVRAM drives and holds new writes in "
        "node memory. This map shows the 5200T.)"
    ),
    expert=(
        "DRAM for the OS, metadata and read cache. Not the write-safety "
        "point: writes commit to a mirrored NVRAM pair in the shared "
        "bay before acknowledgement. (The 500 has no NVRAM drives and "
        "caches writes in node DRAM; this map is the 5200T.)"
    ),
)

_EMBEDDED_DESC = L(
    standard=(
        "Embedded module: the node's built-in connectivity — a 4-port mezzanine "
        "card (used for the intra-cluster network on multi-appliance setups and "
        "for host traffic) that doesn't consume either I/O module slot."
    ),
    novice=(
        "The embedded module is the network connection built into the "
        "node. It is a card with four ports. The ports carry traffic to "
        "and from the servers that use the storage. When several "
        "appliances are joined together, they also carry the network "
        "that links the appliances. Because the card is built in, it "
        "does not use up either of the node's two slots for plug-in "
        "network modules."
    ),
    expert=(
        "The node's built-in 4-port mezzanine: host traffic and, on "
        "multi-appliance systems, the intra-cluster network, without "
        "spending an I/O module slot."
    ),
)

_MGMT_DESC = L(
    standard=(
        "Management and service ports, both 1 GbE copper. The management port "
        "carries the PowerStore Manager web UI and REST API; the service port "
        "is a direct-attach path for initial configuration and on-site support. "
        "On the real hardware both sit on the embedded module; they are drawn "
        "as their own block here because management traffic is kept off the "
        "data path entirely."
    ),
    novice=(
        "These are two network ports for looking after the array, not "
        "for carrying stored data. Both use ordinary copper network "
        "cable at 1 gigabit per second. The management port carries "
        "PowerStore Manager, the web page used to run the array, and "
        "the REST API, the interface that programs use to control it. "
        "The service port is for plugging a laptop straight in, to set "
        "the array up for the first time or for a support engineer on "
        "site. On the real hardware both ports are on the embedded "
        "module. They are drawn here as a block of their own because "
        "management traffic is kept completely apart from the traffic "
        "that carries data."
    ),
    expert=(
        "Management and service ports, 1 GbE copper: PowerStore Manager "
        "and REST on one, direct-attach initial configuration and "
        "support on the other. Physically on the embedded module; drawn "
        "separately because management stays off the data path."
    ),
)

_IOMOD_DESC = L(
    standard=(
        "Hot-swap I/O module slot. Field-replaceable cards — 32 Gb Fibre "
        "Channel, 10/25 GbE, or 100 GbE — set the array's front-end personality. "
        "Both nodes must carry matching modules so either node can serve any "
        "host path. Orange handles mark it as customer-serviceable while the "
        "array is online."
    ),
    novice=(
        "A slot for a plug-in network module, which can be changed "
        "while the array is running. The module in the slot decides how "
        "servers connect to the array. The choices are Fibre Channel at "
        "32 gigabits per second, a network built only for storage, or "
        "Ethernet at 10, 25 or 100 gigabits per second. Both nodes must "
        "have the same modules, so that either node can serve any "
        "server over any route. The orange handle means that the "
        "customer's own staff may replace the module with the array "
        "still in use."
    ),
    expert=(
        "Hot-swap I/O module slot: 32 Gb FC, 10/25 GbE or 100 GbE sets "
        "the front-end personality. Matching modules in both nodes so "
        "either serves any host path. Orange handle: "
        "customer-serviceable online."
    ),
)

_BOARD_DESC = L(
    standard=(
        "Node system board: the PCIe fabric that fans out from the CPU to the "
        "25 dual-ported NVMe drives, the I/O modules, and the embedded module. "
        "Also hosts the node's boot devices, separate from the data drives: a "
        "pair of internal M.2 SATA modules, a 240 GB primary that holds the "
        "operating system and a 120 GB secondary kept for recovery."
    ),
    novice=(
        "This is the node's main circuit board. It carries PCIe, the "
        "high-speed wiring that fans out from the processor to the 25 "
        "drives, the plug-in network modules and the built-in network "
        "card. Each drive has two connections, one to each node. The "
        "board also holds the small drives the node starts up from, "
        "which are kept apart from the drives that hold data. They are "
        "a pair of internal M.2 SATA modules. The first, of 240 GB, "
        "holds the operating system. The second, of 120 GB, is kept for "
        "recovery."
    ),
    expert=(
        "System board: PCIe fan-out from CPU to the 25 dual-ported NVMe "
        "drives, the I/O modules and the embedded module. Boot is on "
        "two internal M.2 SATA modules: 240 GB primary (OS), 120 GB "
        "secondary (recovery)."
    ),
)

_PSU_DESC = L(
    standard=(
        "The node's power supply unit, an 1800 W or 2100 W part depending on "
        "model. Each node has its own hot-swap PSU and the pair is redundant: "
        "feed them from separate power rails and the appliance survives a full "
        "rail outage on the surviving supply."
    ),
    novice=(
        "This is the node's power supply. It is rated at 1800 W or 2100 "
        "W, depending on the model. Each node has a power supply of its "
        "own that can be replaced while the array is running. Either "
        "supply can run the whole appliance. If the two are plugged "
        "into separate electrical circuits, the appliance keeps working "
        "on the remaining supply when one circuit fails completely."
    ),
    expert=(
        "1800 W or 2100 W by model, one hot-swap PSU per node, "
        "redundant as a pair. On separate rails the appliance survives "
        "a full rail outage."
    ),
)


def _node(suffix: str, y0: float) -> list[ChassisRegion]:
    """One controller canister; Node A at y0=1, Node B mirrored at y0=25."""
    up = suffix.upper()
    return [
        ChassisRegion(
            id=f"fans-{suffix}", kind="cooling", label=f"Fans {up}",
            x=10.5, y=y0, w=6, h=20, description=_FAN_DESC,
        ),
        ChassisRegion(
            id=f"bbu-{suffix}", kind="battery", label=f"BBU {up}",
            x=17.5, y=y0, w=9, h=9, description=_BBU_DESC,
        ),
        ChassisRegion(
            id=f"dimm-{suffix}", kind="memory", label="DRAM",
            x=17.5, y=y0 + 10, w=9, h=10, description=_DIMM_DESC,
        ),
        ChassisRegion(
            id=f"cpu-{suffix}", kind="cpu", label=f"Xeon · Node {up}",
            x=27.5, y=y0, w=11, h=12, description=_CPU_DESC,
        ),
        ChassisRegion(
            id=f"embedded-{suffix}", kind="io", label="Embedded module",
            x=39.5, y=y0, w=14, h=9, description=_EMBEDDED_DESC,
            photo=P_NODES,
        ),
        ChassisRegion(
            id=f"mgmt-{suffix}", kind="management", label="Mgmt · service",
            x=39.5, y=y0 + 10, w=14, h=10, description=_MGMT_DESC,
            photo=P_NODES,
        ),
        ChassisRegion(
            id=f"iomod-{suffix}1", kind="io", label="I/O module 0",
            x=55.5, y=y0, w=10, h=9.5, description=_IOMOD_DESC,
            photo=P_IOMOD,
        ),
        ChassisRegion(
            id=f"iomod-{suffix}2", kind="io", label="I/O module 1",
            x=55.5, y=y0 + 10.5, w=10, h=9.5, description=_IOMOD_DESC,
            photo=P_IOMOD,
        ),
        ChassisRegion(
            id=f"board-{suffix}", kind="board", label=f"Node {up} board",
            x=67.5, y=y0, w=16, h=20, description=_BOARD_DESC,
        ),
        ChassisRegion(
            id=f"psu-{suffix}", kind="power", label=f"PSU {up}",
            x=85, y=y0, w=14, h=20, description=_PSU_DESC,
        ),
    ]


# --- Service-view line drawings (frontend/public/lineart) --------------------
# This repo's own drawings, redrawn from two figures of Dell's hardware guide;
# geometry, credit and hotspots all come from ``line_art.py``. A drawing shows
# the outside of the box, so only what is visible there has a hotspot.


def _line_art(fig_id: str, label: str, caption: str) -> LineArt:
    fig = _art.FIGURES[fig_id]
    return LineArt(
        id=fig.id,
        label=label,
        url=f"/{fig.file}",
        caption=caption,
        credit=_art.credit(fig),
        source_label=f"Dell PowerStore Hardware Information Guide ({_art.MANUAL_REVISION})",
        source_url=_art.MANUAL_URL,
        hotspots=[PhotoHotspot(region_id=r, points=pts) for r, pts in _art.hotspots(fig)],
    )


LINE_ART = [
    _line_art(
        "front", "Front, drawn",
        "The front of the base enclosure as a line drawing: 25 drive slots in "
        "one row. Slots 0 to 20 take NVMe SSD or SCM drives; the last four, 21 "
        "to 24, take the NVMe NVRAM drives that hold the write cache. Shown for "
        "the PowerStore 1000 to 9200 models with four NVRAM drives fitted.",
    ),
    _line_art(
        "rear", "Rear, drawn",
        "The rear as a line drawing: node B sits above node A, and node A is "
        "the same canister turned over, so its parts run in the opposite "
        "order. The guide labels the two I/O module slots as a pair; which is "
        "slot 0 follows this twin's photograph, not the figure. The management "
        "and service ports are on the embedded module and are not placed here.",
    ),
]

ANATOMY = ChassisAnatomy(
    id="powerstore",
    name="PowerStore 5200T base enclosure",
    vendor="Dell Technologies",
    form_factor="2U base appliance",
    generation="PowerStore T",
    year=2022,
    width=100,
    height=46,
    overview=L(
        novice=(
            "A storage array is a box whose whole job is to hold data for other "
            "computers. This one has two independent controller units inside, "
            "and both are working at the same time rather than one sitting idle "
            "as a spare. They share the same set of drives, and each drive is "
            "wired to both of them, so if one controller fails the other simply "
            "carries on. Watch the startup sequence and notice that the two "
            "sides come up in step with each other — whenever one lights up, so "
            "does its twin. That symmetry is not decoration; it is what makes "
            "the promise of continuous availability real. There is also a "
            "battery inside, and its job is unusual: if the power fails, it "
            "keeps the write-cache drives powered just long enough for them to "
            "copy what they hold safely into flash, so nothing in flight is "
            "lost."
        ),
        plain=(
            "A 2U all-NVMe array with two active-active controller nodes "
            "sharing one 25-slot, dual-ported drive bay. Both controllers serve "
            "data simultaneously, and each drive is reachable from either, so "
            "losing one node costs capacity to serve rather than access. The "
            "startup sequence shows the pair coming up in lockstep — whenever "
            "one side lights, its twin lights too — which is the visible form "
            "of that guarantee. Writes are acknowledged from a mirrored pair of "
            "NVRAM drives in the shared bay, and battery backup exists to vault that cache to flash "
            "if mains power is lost."
        ),
        standard=(
            "PowerStore is Dell's all-NVMe midrange storage array: a 2U "
            "appliance that serves block storage (Fibre Channel, iSCSI, "
            "NVMe-oF) and file storage (NFS, SMB) from the same box. The "
            "defining design is the pair of controller canisters — Node A and "
            "Node B — two independent x86 computers running PowerStoreOS, a "
            "container-based operating system on embedded Linux. Both nodes are "
            "active at once and every NVMe drive is dual-ported, so either node "
            "can serve any host path; inline deduplication and compression are "
            "always on. Capacity scales up by adding expansion shelves and "
            "scales out by clustering up to four appliances under one "
            "management plane."
        ),
        technical=(
            "2U all-NVMe appliance: dual active-active controller nodes over a "
            "shared 25-slot dual-ported bay. Both nodes serve concurrently; "
            "per-node regions are `-a`/`-b` twins and bring-up is lockstep, "
            "which the engine tests assert. Writes land on a mirrored NVRAM "
            "drive pair in the shared bay before acknowledgement; BBUs exist to vault "
            "cache to flash on AC loss. Phase order is power → boot → drives → "
            "cluster → services → online, with container-based OS boot carrying "
            "the largest dwell."
        ),
        expert=(
            "Dual active-active controllers, shared dual-ported NVMe bay. "
            "Lockstep bring-up asserted on `-a`/`-b` twins. Mirrored NVRAM "
            "write acknowledgement; BBU-backed vault-to-flash on AC loss. OS "
            "container boot holds max dwell."
        ),
    ),
    regions=[
        ChassisRegion(
            id="drive-bay", kind="storage", label="21× NVMe SSD",
            x=0, y=0, w=9, h=37,
            description=L(
                standard=(
                    "The NVMe drive bay and backplane: up to 25 hot-swap 2.5″ "
                    "drives, of which these 21 slots hold capacity SSDs. Every "
                    "drive is dual-ported — "
                    + term(
                        "dual-ported",
                        "it has two independent PCIe connections, one to each "
                        "node",
                    )
                    + " — so both controllers reach "
                    "all storage directly, with no SAS expanders or protocol "
                    "bridges in the path."
                ),
                novice=(
                    "This is the bay at the front that holds the drives, with the "
                    "board behind it that they plug into. It takes up to 25 drives "
                    "of the 2.5-inch size, and any of them can be replaced while "
                    "the array is running. These 21 slots hold the solid-state "
                    "drives that store the data. NVMe is the modern, fast way of "
                    "connecting such drives. Every drive is dual-ported. That means "
                    "it has two separate connections, one to each controller node. "
                    "Both controllers can reach all the storage directly, with no "
                    "extra hardware in between to pass the traffic on or translate "
                    "it."
                ),
                expert=(
                    "NVMe bay and backplane: up to 25 hot-swap 2.5-inch drives, "
                    "these 21 slots for capacity SSDs. Every drive is dual-ported "
                    "over PCIe to both nodes, with no SAS expanders or protocol "
                    "bridges."
                ),
            ),
            photo=P_FRONT,
        ),
        ChassisRegion(
            id="nvram", kind="nvram", label="4× NVMe NVRAM",
            x=0, y=38, w=9, h=8,
            description=L(
                standard=(
                    "The last four drive slots (21 through 24) hold NVMe NVRAM "
                    "devices: small, very-low-latency drives used as the write "
                    "cache, installed as mirrored pairs. The 5200T and 9200T "
                    "carry four, the 1200T and 3200T two, and the 500T none. "
                    "Incoming writes land in NVRAM, mirrored across the pair, "
                    "and are acknowledged to the host immediately — the array "
                    "destages them to the capacity SSDs later. On a power cut "
                    "the node batteries hold these slots up while each drive "
                    "saves its contents to its own flash. This is why write "
                    "latency stays flat even when the SSDs are busy."
                ),
                novice=(
                    "The last four drive slots, numbered 21 to 24, hold NVRAM "
                    "drives. These are small, extremely fast drives that keep their "
                    "contents without power, and they are fitted in mirrored pairs. "
                    "The array uses them as a safe holding place for new writes. "
                    "The 5200T and 9200T have four of them, the 1200T and 3200T "
                    "have two, and the 500T has none. When a server sends data, the "
                    "data is written to both drives of a pair, and the server is "
                    "told straight away that the write is safe. The array moves the "
                    "data on to the large data drives later. If the power is cut, "
                    "the batteries in the nodes keep these slots powered while each "
                    "drive saves what it holds to its own flash memory. This is why "
                    "writes stay just as quick when the data drives are busy."
                ),
                expert=(
                    "Slots 21-24: NVMe NVRAM write cache in mirrored pairs (four on "
                    "5200T/9200T, two on 1200T/3200T, none on 500T). Writes land "
                    "mirrored, are acknowledged immediately and destage later. On "
                    "power loss the node BBUs hold the slots up while each drive "
                    "vaults to its own flash."
                ),
            ),
            photo=P_FRONT,
        ),
        *_node("a", 1),
        ChassisRegion(
            id="interconnect", kind="board", label="Node interconnect",
            x=30, y=22.2, w=40, h=1.6,
            description=L(
                standard=(
                    "The internal link between the two nodes. Heartbeat and "
                    "coordination traffic cross here: each node watches the "
                    "other so the survivor can take over all host paths in "
                    "seconds if its partner fails. It is not the write mirror "
                    "— the protected copy of a write is on the NVRAM drive pair "
                    "in the shared bay, which is why a write survives this link "
                    "and a whole node going quiet."
                ),
                novice=(
                    "This is the link inside the box between the two nodes. Each "
                    "node uses it to send a regular signal, called a heartbeat, "
                    "that says it is still working, and to coordinate with its "
                    "partner. Each node watches the other. If one stops, the one "
                    "that is left takes over all the connections from the servers "
                    "within seconds. This link is not where the second copy of a "
                    "write is kept. The protected copy of every write is on the "
                    "pair of NVRAM drives in the shared bay at the front. That is "
                    "why a write is still safe if this link fails, and if a whole "
                    "node goes silent."
                ),
                expert=(
                    "Internal node-to-node link for heartbeat and coordination; the "
                    "survivor takes over all host paths in seconds. Not the write "
                    "mirror: the protected copy is on the NVRAM pair in the shared "
                    "bay."
                ),
            ),
        ),
        *_node("b", 25),
    ],
    stats=[
        Stat(label="Controller nodes", value="2 per appliance · active/active"),
        Stat(label="Drive slots", value="25× 2.5″ NVMe (21 SSD + 4 NVRAM)"),
        Stat(label="Max effective capacity",
             value="~23.6 PBe per cluster (Dell spec sheet, assumes 5:1)"),
        Stat(label="Protocols", value="FC · iSCSI · NVMe-oF · NFS · SMB"),
        Stat(label="Scale-out", value="Up to 4 appliances per cluster"),
        Stat(label="Data reduction",
             value="Always-on inline · Dell 5:1 guarantee on reducible data"),
        Stat(label="Compute (5200T)",
             value="4 Xeon CPUs · 96 cores · 1,152 GB per appliance"),
        Stat(label="Max power (5200T, full)",
             value="~1.39 kW at 26 °C (Dell spec sheet)"),
    ],
    photo=P_REAR,
    line_art=LINE_ART,
    sources=[
        SourceLink(
            label="Dell PowerStore Gen 2 spec sheet",
            url="https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/dell-powerstore-gen2-spec-sheet.pdf",
        ),
        SourceLink(
            label="Dell PowerStore: Introduction to the Platform (white paper H18149)",
            url="https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h18149-dell-powerstore-platform-introduction.pdf",
        ),
        SourceLink(
            label="Dell press release, May 2024: PowerStore 5:1 data reduction guarantee",
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2024~05~20240521-dell-technologies-bolsters-dell-powerstore-with-storage-performance-resiliency-and-efficiency-advancements.htm",
        ),
        SourceLink(
            label="Dell Future-Proof Program (data reduction guarantee: 5:1 for PowerStore Gen 2)",
            url="https://www.dell.com/en-us/lp/dt/future-proof-program",
        ),
        SourceLink(
            label="Dell PowerStore product page",
            url="https://www.dell.com/en-us/shop/powerstore/sf/power-store",
        ),
    ],
)
