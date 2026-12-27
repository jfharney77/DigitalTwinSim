"""Chassis-anatomy data: one PowerMax node-pair engine and its drive
enclosure, annotated.

Like the GPU app's die anatomies and the PowerStore floorplan, the enclosure
is *data*, not code: regions placed in a normalized coordinate space the
frontend renders as SVG. Geometry is stylized, traced from Dell's PowerMax
2500/8500 spec sheet and product imagery — favor a correct mental model over
exact millimetres (project scope guardrail).

What's drawn: a single **node pair** — the modular building block of a
PowerMax array. Two compute nodes (directors), Node A on top and Node B
below, connected by the InfiniBand Dynamic Fabric down the middle, plus the
48-slot Dynamic Media Enclosure (DME) that holds the NVMe drives at the
front. A PowerMax 2500 is 1–2 of these node pairs; an 8500 scales to 8. Top-
down view: front of the rack (the DME) at x=0, rear (I/O modules and PSUs)
at x=100.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import ChassisAnatomy, ChassisRegion, SourceLink, Stat

# --- Per-node region descriptions (shared A/B text) --------------------------

_FAN_DESC = L(
    standard=(
        "The node's fan pack. Airflow runs front to rear: in over the DME "
        "drives, through the director, out past the power supply. Cooling is per "
        "node, and PowerMax runs its CPUs continuously in turbo, so the fans and "
        "the Adaptive Cooling algorithm work harder at high ambient temperature — "
        "which is why the spec sheet quotes two power figures, one below 26 °C "
        "and a higher one above 35 °C."
    ),
    novice=(
        "The controller's fans. Air moves from front to back: in over the "
        "drives, through the controller and out past the power supply. Each "
        "controller cools itself. PowerMax always runs its processors at their "
        "boosted top speed, so they make a lot of heat, and the fans have to "
        "work harder when the room is warm. That is why Dell's specification "
        "sheet gives two figures for power use, one for a cool room and a "
        "higher one for a hot room."
    ),
    expert=(
        "Per-node fan pack, front-to-rear airflow. CPUs run continuously in "
        "turbo, so fans and Adaptive Cooling work harder at high ambient: "
        "hence two spec-sheet power figures, below 26 °C and above 35 °C."
    ),
)

_VAULT_DESC = L(
    standard=(
        "Vault-to-flash module: an NVMe SED (self-encrypting drive) flash device. "
        "PowerMax's write cache lives in DRAM, which is volatile — on AC loss the "
        "standby power supply keeps the node alive just long enough to 'vault', "
        "copying the entire cache to these flash modules so no acknowledged write "
        "is ever lost. On the next boot the array validates the vault and, if the "
        "shutdown was dirty, restores cache before serving I/O. Two to four "
        "modules per node pair on the 2500; four on the 8500."
    ),
    novice=(
        "A flash module kept for emergencies. PowerMax takes in writes into "
        "working memory, which forgets everything when power is lost. If mains "
        "power fails, a battery keeps the controller alive just long enough to "
        "copy the whole of that memory onto these modules. No write the system "
        "has confirmed is ever lost. At the next start the system checks the "
        "copy and, if the shutdown was not a clean one, puts the memory back "
        "before it serves any requests. The modules scramble what is stored on "
        "them."
    ),
    expert=(
        "NVMe SED vault module. On AC loss the SPS holds the node up while all "
        "of DRAM cache is copied here; next boot validates the vault and "
        "restores cache after a dirty shutdown. 2 to 4 per node pair on the "
        "2500, 4 on the 8500."
    ),
)

_SPS_DESC = L(
    standard=(
        "Standby power supply (SPS): "
        + term("standby power supply", "the battery behind vault-to-flash")
        + ". It is not a UPS — it cannot keep the array serving I/O. Its "
          "single job is to power the node through the seconds it takes to "
          "flush DRAM cache to the vault flash modules when line power "
          "disappears. It self-tests before the array will accept a single "
          "write."
    ),
    novice=(
        "The battery behind the emergency copy of memory. It cannot keep the "
        "storage system working through a power cut, and it is not meant to. "
        "Its one job comes when mains power disappears: it powers the "
        "controller for the few seconds needed to copy its working memory onto "
        "the flash modules. The battery tests itself before the system will "
        "accept even one write."
    ),
    expert=(
        "The battery behind vault-to-flash, not a UPS: it powers the node only "
        "for the seconds of the cache flush. Self-tests before the array "
        "accepts a write."
    ),
)

_CACHE_DESC = L(
    standard=(
        "The node's DRAM — PowerMax calls it 'cache' or global memory. Reads and "
        "writes are served from here at memory speed, metadata lives here, and "
        "every dirty write is mirrored to the partner node over the fabric before "
        "the host is acknowledged. Cache scales from 896 GB to 7.68 TB per node "
        "pair; the amount is what most separates the memory-configuration tiers."
    ),
    novice=(
        "The controller's working memory, which Dell calls cache or global "
        "memory. Reads and writes are answered from here, at the speed of "
        "memory, and the system's own records of where everything is kept live "
        "here too. Every write that has not yet reached the drives is copied "
        "to the partner controller before the server is told it is safe. The "
        "amount of memory is the main thing that separates the cheaper and "
        "dearer versions of the controller."
    ),
    expert=(
        "DRAM cache (global memory): I/O served at memory speed, metadata held "
        "here, dirty writes mirrored to the partner over the fabric before "
        "acknowledgement. 896 GB to 7.68 TB per node pair, the main "
        "differentiator of the memory-configuration tiers."
    ),
)

_CPU_DESC = L(
    standard=(
        "The director's Intel Xeon Scalable processors. Each node is a complete "
        "multi-socket x86 compute complex; PowerMaxOS 10, all data services "
        "(global inline data reduction, SnapVX, SRDF), and the RAID math run "
        "here. Higher memory-configuration tiers ship faster Xeons with more "
        "cores — Dell's spec sheet lists 64 cores per node pair on the base "
        "tiers and up to 112 on the 8500's top tiers."
    ),
    novice=(
        "The controller's processors. Each controller is a complete, powerful "
        "computer in its own right. The storage system's operating software "
        "runs here, with all its features: squeezing data smaller, taking "
        "snapshots, copying to other sites, and the arithmetic that protects "
        "data against a failed drive. The dearer versions have faster "
        "processors with more cores."
    ),
    expert=(
        "Xeon Scalable, multi-socket per node. PowerMaxOS 10, the data "
        "services (reduction, SnapVX, SRDF) and RAID run here. 64 cores per "
        "node pair on base tiers, up to 112 on the 8500's top tiers (Dell)."
    ),
)

_FABRIC_DESC = L(
    standard=(
        "InfiniBand Dynamic Fabric adapter: PowerMax's scale-out interconnect at "
        "100 Gb/s per port. It carries cache mirroring and heartbeat between the "
        "two nodes of this pair and — on the 8500 — connects every node pair to "
        "every other over a dual redundant fabric, so any director can reach any "
        "drive in any DME. This is what lets nodes and capacity grow "
        "independently. The 2500 uses a direct fabric connection; the 8500 a dual "
        "redundant fabric."
    ),
    novice=(
        "The card that joins this controller to PowerMax's fast private "
        "internal network. Over it the two controllers of a pair copy their "
        "memory to each other and check that the other is still alive. On the "
        "larger model the same network joins every pair of controllers to "
        "every other, twice over, so that any controller can reach any drive "
        "in any shelf. This is what allows controllers and storage space to be "
        "added separately. The smaller model uses one direct link in place of "
        "the doubled network."
    ),
    expert=(
        "InfiniBand adapter, 100 Gb/s per port: cache mirroring and heartbeat "
        "within the pair; on the 8500, a dual redundant fabric joining every "
        "node pair, any director to any drive. Direct connection on the 2500."
    ),
)

_IOMOD_DESC = L(
    standard=(
        "Front-end I/O module slot. Field-replaceable cards set which fabrics "
        "hosts connect over: 32/64 Gb Fibre Channel and FC-NVMe, 100/25/10 GbE "
        "for iSCSI and NVMe/TCP, FICON and zHyperlink for IBM mainframe, and SRDF "
        "replication ports. Up to eight modules per node pair (four per node), and "
        "both nodes carry matching modules so every host path exists twice."
    ),
    novice=(
        "A slot for a plug-in card that servers connect to. The card fitted "
        "decides what kind of network the servers use to reach the storage: "
        "Fibre Channel, Ethernet, the special connections an IBM mainframe "
        "needs, or ports for copying data to another site. The cards can be "
        "replaced on site. Both controllers carry the same cards, so every "
        "route a server has to the storage exists twice."
    ),
    expert=(
        "FE I/O slot, field-replaceable: 32/64 Gb FC and FC-NVMe, 100/25/10 "
        "GbE for iSCSI and NVMe/TCP, FICON and zHyperLink, SRDF ports. Up to "
        "eight per node pair, matched across nodes."
    ),
)

_MGMT_DESC = L(
    standard=(
        "Management and control ports. PowerMax is administered from Unisphere for "
        "PowerMax and driven over a REST API; the management network is kept off "
        "the data path. On the array these ports also reach the embedded "
        "management module used for call-home and remote support."
    ),
    novice=(
        "The sockets used to run the system. Administrators work in a program "
        "called Unisphere, and other software can do the same jobs through a "
        "programming interface. The network these sockets are on is kept "
        "separate from the one that carries data. On the real system they also "
        "lead to a built-in module that reports problems to Dell and lets "
        "Dell's support staff connect."
    ),
    expert=(
        "Management ports: Unisphere for PowerMax and REST, off the data path. "
        "Also reach the embedded management module for call-home and remote "
        "support."
    ),
)

_BOARD_DESC = L(
    standard=(
        "The director system board and its slice of the midplane: the PCIe fabric "
        "that fans out from the Xeons to the fabric adapters, the front-end I/O "
        "modules, and the vault flash. The drives themselves are not on this "
        "board — they live in the DME and are reached over the InfiniBand fabric."
    ),
    novice=(
        "The controller's main circuit board, with the wiring that fans out "
        "from the processors to the internal network card, the cards that "
        "servers connect to, and the emergency flash modules. The drives are "
        "not on this board. They are in the separate drive shelf and are "
        "reached over the internal network."
    ),
    expert=(
        "System board and midplane slice: PCIe from the Xeons to the fabric "
        "adapters, FE I/O modules and vault flash. Drives are in the DME, on "
        "the fabric."
    ),
)

_PSU_DESC = L(
    standard=(
        "The node's power supply. Each director has redundant, hot-swap supplies "
        "fed from two power zones; PowerMax racks take single- or three-phase "
        "input (Delta or Wye) and ship with intelligent PDUs that report power, "
        "voltage, current, temperature, and humidity as real-time telemetry."
    ),
    novice=(
        "The controller's power supply. Each controller has more than one, so "
        "one can fail or be replaced while the system runs, and they draw from "
        "two separate supplies of power in the cabinet. The cabinet's power "
        "strips measure power, voltage, current, temperature and humidity and "
        "report them as they happen."
    ),
    expert=(
        "Redundant, hot-swap supplies on two power zones. Single- or "
        "three-phase input (Delta or Wye); intelligent PDUs stream power and "
        "environmental telemetry."
    ),
)


def _node(suffix: str, y0: float) -> list[ChassisRegion]:
    """One director node; Node A at y0=1, Node B mirrored at y0=27."""
    up = suffix.upper()
    return [
        ChassisRegion(
            id=f"fans-{suffix}", kind="cooling", label=f"Fans {up}",
            x=10.5, y=y0, w=6, h=24, description=_FAN_DESC,
        ),
        ChassisRegion(
            id=f"vault-{suffix}", kind="vault", label="Vault flash",
            x=17, y=y0, w=8, h=11, description=_VAULT_DESC,
        ),
        ChassisRegion(
            id=f"sps-{suffix}", kind="battery", label=f"SPS {up}",
            x=17, y=y0 + 12, w=8, h=12, description=_SPS_DESC,
        ),
        ChassisRegion(
            id=f"cache-{suffix}", kind="cache", label="Cache (DRAM)",
            x=26, y=y0, w=9, h=24, description=_CACHE_DESC,
        ),
        ChassisRegion(
            id=f"cpu-{suffix}", kind="cpu", label=f"Xeon · Node {up}",
            x=36, y=y0, w=12, h=24, description=_CPU_DESC,
        ),
        ChassisRegion(
            id=f"fabric-{suffix}", kind="fabric", label="InfiniBand",
            x=49, y=y0, w=10, h=24, description=_FABRIC_DESC,
        ),
        ChassisRegion(
            id=f"iomod-{suffix}1", kind="io", label="FE I/O 0",
            x=60, y=y0, w=11, h=11.5, description=_IOMOD_DESC,
        ),
        ChassisRegion(
            id=f"iomod-{suffix}2", kind="io", label="FE I/O 1",
            x=60, y=y0 + 12.5, w=11, h=11.5, description=_IOMOD_DESC,
        ),
        ChassisRegion(
            id=f"mgmt-{suffix}", kind="management", label="Mgmt",
            x=72, y=y0, w=10, h=11, description=_MGMT_DESC,
        ),
        ChassisRegion(
            id=f"board-{suffix}", kind="board", label=f"Node {up} board",
            x=72, y=y0 + 12, w=10, h=12, description=_BOARD_DESC,
        ),
        ChassisRegion(
            id=f"psu-{suffix}", kind="power", label=f"PSU {up}",
            x=83, y=y0, w=16, h=24, description=_PSU_DESC,
        ),
    ]


ANATOMY = ChassisAnatomy(
    id="powermax",
    name="PowerMax 2500 node pair + DME",
    vendor="Dell Technologies",
    form_factor="3U node-pair engine + 48-slot DME",
    generation="PowerMax (PowerMaxOS 10)",
    year=2022,
    width=100,
    height=52,
    overview=L(
        novice=(
            "This is storage at the scale a bank or an airline runs on, and it "
            "is built differently from a single box. The parts that do the "
            "thinking — called directors — live in one enclosure, and the "
            "drives live in separate enclosures entirely. They are joined by a "
            "very fast dedicated network. That separation is the point: it "
            "means you can add more processing without adding drives, or more "
            "drives without adding processing. Watch the startup order and "
            "notice something that would look wrong on a simpler machine — the "
            "network has to come up *before* the drives do, because here the "
            "drives are reached across it rather than being plugged into the "
            "same board. There is also a step called vaulting, where the "
            "machine can dump everything held in memory to flash if power is "
            "lost."
        ),
        plain=(
            "PowerMax is Dell's flagship end-to-end NVMe scale-out array, built "
            "from node pairs of directors joined by a 100 Gb/s InfiniBand "
            "fabric, with drives in separate Dynamic Media Enclosures reached "
            "over that fabric. Compute and capacity therefore scale "
            "independently. The startup order carries the architecture: the "
            "fabric must come up before the drives, because the drives hang off "
            "it rather than off a director's bus. Vault modules and a standby "
            "power supply exist to flush cache to flash on power loss. Wattages "
            "are at rack scale rather than appliance scale."
        ),
        standard=(
            "PowerMax is Dell's flagship mission-critical storage array: an "
            "end-to-end NVMe scale-out system for the workloads that cannot go "
            "down — large databases, SAP, VMware at scale, and IBM mainframe. It "
            "is built from modular node pairs. Each node pair is two compute nodes "
            "(directors) with their own CPUs, DRAM cache, vault flash, and "
            "front-end connectivity, joined by a 100 Gb/s InfiniBand Dynamic "
            "Fabric. Drives live separately in 48-slot Dynamic Media Enclosures "
            "(DMEs) reached over that same fabric, so compute and capacity scale "
            "independently — add node pairs for performance, add drives one at a "
            "time for capacity. A PowerMax 2500 is 1–2 node pairs; a PowerMax 8500 "
            "scales to 8 node pairs and 18 PBe. PowerMaxOS 10 runs global inline "
            "data reduction (guaranteed 5:1 open systems, 3:1 mainframe), SnapVX "
            "snapshots, SRDF replication, and hardware-rooted cyber resiliency, and "
            "Dell designs it for six-nines availability. This floorplan shows one node pair engine and "
            "one DME."
        ),
        technical=(
            "End-to-end NVMe scale-out: modular node pairs of directors over a "
            "100 Gb/s InfiniBand Dynamic Fabric, with capacity in separate DMEs "
            "reached across that fabric — so compute and capacity scale "
            "independently. Phase order is power → vault → boot → fabric → "
            "drives → pool → services → online, and the engine asserts fabric "
            "precedes drives, which is the architecture stated as an invariant. "
            "Dual-director `-a`/`-b` symmetry holds through power, vault, and "
            "boot. PowerMaxOS boot carries the strictly largest dwell."
        ),
        expert=(
            "Scale-out NVMe: director node pairs over 100 Gb/s IB fabric, "
            "capacity in fabric-attached DMEs, independent compute/capacity "
            "scaling. Fabric-before-drives asserted. `-a`/`-b` director "
            "symmetry through power/vault/boot. Vault-to-flash on SPS. "
            "PowerMaxOS boot holds max dwell."
        ),
    ),
    regions=[
        ChassisRegion(
            id="dme", kind="storage", label="48× NVMe DME",
            x=0, y=0, w=9, h=51,
            description=L(
                standard=(
                    "Dynamic Media Enclosure (DME): the drive shelf, holding up to "
                    "48 dual-ported 2.5″ NVMe flash drives (3.84–30.72 TB TLC; QLC "
                    "on the 2500 only). 'Dual-ported' means each drive has two independent "
                    "channels, so both directors — and, through the fabric, every "
                    "node pair — reach every drive directly, with automatic "
                    "failover if one path fails. The DME is a separate module from "
                    "the compute node pair and attaches over the InfiniBand "
                    "Dynamic Fabric: that separation is what lets capacity grow "
                    "without adding controllers. A PowerMax 2500 holds up to 96 "
                    "drives; an 8500 up to 384."
                ),
                novice=(
                    "The drive shelf, which Dell calls a Dynamic Media "
                    "Enclosure. It holds up to 48 flash drives. Each drive has "
                    "two separate connections. Both controllers, and through "
                    "the internal network every other pair of controllers, can "
                    "reach every drive directly, and if one connection fails "
                    "the other takes over. The shelf is a separate box from "
                    "the controllers and is joined to them by the internal "
                    "network. Because of that separation, storage space can be "
                    "added without adding controllers."
                ),
                expert=(
                    "DME: up to 48 dual-ported 2.5-inch NVMe drives (3.84 to "
                    "30.72 TB TLC; QLC on the 2500 only), reachable by every "
                    "director with path failover. Separate from the node pair "
                    "and attached over the Dynamic Fabric, so capacity grows "
                    "without controllers. 96 drives on a 2500, 384 on an 8500."
                ),
            ),
        ),
        *_node("a", 1),
        ChassisRegion(
            id="fabric-bus", kind="fabric", label="Dynamic Fabric",
            x=26, y=25.2, w=45, h=1.6,
            description=L(
                standard=(
                    "The InfiniBand Dynamic Fabric that ties the pair together — "
                    "and, on the 8500, ties every node pair to every other. Cache "
                    "mirroring and heartbeat cross here at 100 Gb/s per port: each "
                    "dirty write is copied to the partner node before it is "
                    "acknowledged, and each node watches the other so the survivor "
                    "takes over instantly on a failure. Because drives hang off "
                    "this fabric rather than off one node's PCIe bus, any director "
                    "can reach any drive — the architectural reason PowerMax "
                    "scales out instead of up."
                ),
                novice=(
                    "PowerMax's fast private internal network, which joins the "
                    "two controllers of the pair. On the larger model it joins "
                    "every pair to every other. Two things cross it all the "
                    "time. Each write that has not yet reached the drives is "
                    "copied to the partner controller before the server is "
                    "told it is safe. And each controller keeps checking on "
                    "the other, so the survivor takes over at once if one "
                    "fails. The drives are attached to this network and not to "
                    "one controller's own wiring. So any controller can reach "
                    "any drive, and that is why PowerMax can grow by adding "
                    "more controllers side by side."
                ),
                expert=(
                    "The InfiniBand Dynamic Fabric: cache mirroring before "
                    "acknowledgement and heartbeat at 100 Gb/s per port, pair "
                    "to pair on the 8500. Drives hang off the fabric, not one "
                    "node's PCIe bus: any director to any drive, the reason "
                    "PowerMax scales out."
                ),
            ),
        ),
        *_node("b", 27),
    ],
    stats=[
        Stat(label="Building block", value="Node pair · 2 directors · 3U"),
        Stat(label="Scale-out", value="1–2 node pairs (2500) · 1–8 (8500)"),
        Stat(label="Fabric", value="InfiniBand Dynamic Fabric · 100 Gb/s"),
        Stat(label="Cache per node pair", value="896 GB – 7.68 TB DRAM"),
        Stat(label="Drives", value="Up to 96 (2500) / 384 (8500) NVMe"),
        Stat(label="Max effective capacity", value="8 PBe (2500) / 18 PBe (8500)"),
        Stat(label="Data reduction", value="5:1 open · 3:1 mainframe (guaranteed)"),
        Stat(label="Hosts", value="Open systems · IBM mainframe · file"),
    ],
    sources=[
        SourceLink(
            label="Dell PowerMax 2500 & 8500 spec sheet",
            url="https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/powermax-2500-8500-spec-sheet.pdf",
        ),
        SourceLink(
            label="Dell PowerMax product page",
            url="https://www.dell.com/en-us/shop/dell-powermax-nvme-storage/sf/powermax",
        ),
        SourceLink(
            label="Dell PowerMaxOS 10 product guide: data efficiency (data reduction is per storage group)",
            url="https://www.dell.com/support/manuals/en-us/powermax-os-10/esd_p_product_guide_pmax_10_2_magnolia/data-efficiency?guid=guid-dee52522-1cb1-4eb2-b562-2604ad8093ec&lang=en-us",
        ),
    ],
)
