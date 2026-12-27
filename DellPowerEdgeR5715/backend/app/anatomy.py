"""Server-anatomy data: the Dell PowerEdge R5715 as a block map.

A plan view with the front at the LEFT: the twelve drive bays, the fan row,
the RAID controller, the one processor between two banks of DIMM slots, the
PCIe slots, two OCP network slots, the boot card and the power supplies. A
logical drawing, not millimetres; the placement on the map is the twin's.
"""

from __future__ import annotations

from .clocks import (
    DATA_DRIVES,
    DISKS_SEQUENTIAL_MBS,
    DRIVE_MEAN_MBS,
    DRIVE_OUTER_MBS,
    NETWORK_EFFICIENCY,
    clock,
    usable_tb,
)
from .leveling import L
from .models import Build, ServerAnatomy, ServerRegion, SourceLink, Stat
from .product import (
    BAYS_LFF,
    BAYS_SFF,
    CPUS,
    DEPTH_BEZEL_MM,
    DIMM_SLOTS,
    DIMM_SPEED_MTS,
    EXOS_DATASHEET_URL,
    FANS,
    HEIGHT_MM,
    INFOHUB_URL,
    LARGEST,
    LARGEST_DRIVE_TB,
    MAX_MEMORY_TB,
    MAX_WEIGHT_KG,
    PBS_CLIENT_URL,
    PBS_MAINTENANCE_URL,
    PBS_OVERVIEW_URL,
    PBS_REQUIREMENTS_URL,
    PBS_UPLOAD_SOURCE_URL,
    PCIE_SLOTS,
    PERC_GUIDE_URL,
    PRODUCT_URL_IN,
    PRODUCT_URL_US,
    RAW_TB_QUOTED,
    READ_ON,
    SMALLEST,
    STARTING_PRICE_USD,
    TESTED_MEMORY_GB,
    WIDTH_MM,
)

__all__ = ["ANATOMY", "BACKUP_INTRO", "BACKUP_INTRO_TITLE"]

_C = clock(Build())
_CPU_LIST = ", ".join(f"{c.model.removeprefix('EPYC ')} ({c.cores} cores, {c.tdp_w} W)" for c in CPUS)


def _bank(letter: str, y: float, side: str) -> ServerRegion:
    half = DIMM_SLOTS // 2
    return ServerRegion(
        id=f"dimms-{letter}", kind="dimm", label=f"{half} DIMM slots", x=31, y=y, w=27, h=12,
        description=L(
            novice=(
                f"Twelve memory slots {side} the processor, twenty-four in all. Dell's page says the server "
                f"takes up to {MAX_MEMORY_TB} terabytes of memory. The published test used {TESTED_MEMORY_GB} "
                f"gigabytes. Memory plays no part in the three times this twin works out."
            ),
            standard=(
                f"Twelve of the {DIMM_SLOTS} DDR5 RDIMM slots, {side} the processor: {MAX_MEMORY_TB} TB maximum, "
                f"up to {DIMM_SPEED_MTS} MT/s (Dell's Tech Specs). StorageReview's test build had "
                f"{TESTED_MEMORY_GB} GB. The twin's clocks do not depend on memory."
            ),
            expert=f"12 of {DIMM_SLOTS} DDR5 RDIMM, {MAX_MEMORY_TB} TB max, {DIMM_SPEED_MTS} MT/s.",
        ),
    )


ANATOMY = ServerAnatomy(
    id="poweredge-r5715",
    name="Dell PowerEdge R5715",
    vendor="Dell Technologies",
    form_factor="2U one-socket server",
    generation="AMD EPYC 9005, up to 32 cores",
    year=2026,
    width=100,
    height=44,
    regions=[
        ServerRegion(
            id="bays", kind="storage", label="12 x 3.5-inch bays", x=1, y=1, w=18, h=42,
            description=L(
                novice=(
                    f"Twelve hard drives slide in at the front. In the published test each held 20 terabytes "
                    f"and they were set up as RAID 6, which keeps two drives' worth of safety copies, so "
                    f"ten drives' worth, {usable_tb():g} terabytes, is left for data. Inside a hard drive a "
                    f"disk spins and an arm moves across it. Writing in order is quick, about "
                    f"{DISKS_SEQUENTIAL_MBS:,.0f} megabytes a second for the set. Reading pieces scattered "
                    f"all over is slow, because the arm has to travel for each one. Those speeds are this "
                    f"twin's estimates."
                ),
                standard=(
                    f"Up to {BAYS_LFF} x 3.5-inch SAS/SATA drives (or {BAYS_SFF} x 2.5-inch), up to "
                    f"{LARGEST_DRIVE_TB} TB each on Dell's US page: {RAW_TB_QUOTED} TB raw. StorageReview "
                    f"tested twelve 20 TB drives in RAID 6: {usable_tb():g} TB of data capacity. The twin's "
                    f"drive is an estimate: {DRIVE_OUTER_MBS:g} MB/s at the outer edge, {DRIVE_MEAN_MBS:.1f} "
                    f"MB/s averaged over the platter, so {DISKS_SEQUENTIAL_MBS:,.0f} MB/s across "
                    f"{DATA_DRIVES} data drives. Mid and rear bays: none."
                ),
                expert=(
                    f"{BAYS_LFF} x 3.5 in or {BAYS_SFF} x 2.5 in SAS/SATA; tested 12 x 20 TB R6, "
                    f"{usable_tb():g} TB; est. {DISKS_SEQUENTIAL_MBS:,.0f} MB/s sequential."
                ),
            ),
        ),
        ServerRegion(
            id="fans", kind="cooling", label="Fans", x=20.5, y=1, w=4, h=42,
            description=L(
                novice=f"A row of up to {FANS} fans that can be swapped while the server runs. The server is cooled by air only.",
                standard=f"Up to {FANS} hot-plug fans; air cooling only (Dell's Tech Specs).",
                expert=f"{FANS} hot-plug fans, air.",
            ),
        ),
        ServerRegion(
            id="perc", kind="controller", label="PERC", x=25.5, y=1, w=4, h=42,
            description=L(
                novice=(
                    "The RAID controller. It makes twelve drives look like one big one, deals each piece of "
                    "data across them in strips, and adds the two safety copies. How wide those strips are "
                    "decides how many drives one backup chunk touches, and so how many arms must move to "
                    "read it back."
                ),
                standard=(
                    "Internal controllers on Dell's page: PERC H365i and PERC H965i. The controller lays "
                    "RAID 6 strips across the twelve drives; the strip size decides how many drives a 2 MiB "
                    "chunk touches. The twin offers 64 KiB, 256 KiB and 1 MiB as model inputs: Dell's PERC "
                    "guide could not be read."
                ),
                expert="PERC H365i / H965i; R6 strip 64 KiB, 256 KiB, 1 MiB (model inputs).",
            ),
        ),
        _bank("a", 1, "above"),
        ServerRegion(
            id="cpu", kind="cpu", label="EPYC 9005", x=35, y=15, w=19, h=14,
            description=L(
                novice=(
                    f"The one processor. Dell offers four for this server, with 8, 16, 24 or 32 cores. In a "
                    f"backup box it unpacks chunks and works out their fingerprints, and it does that far "
                    f"faster than the drives can supply them. In the story the 8-core chip's busiest moment "
                    f"is taking in the night's backups, with {_C.cpu_peak_cores:g} cores working. During the "
                    f"week-long check only {_C.cpu_busy_cores:g} of a core's worth is in use."
                ),
                standard=(
                    f"One AMD EPYC 9005 socket, four options on Dell's pages: {_CPU_LIST}. In the story the "
                    f"{SMALLEST.model} peaks at {_C.cpu_peak_cores:g} of {SMALLEST.cores} cores during ingest "
                    f"and uses {_C.cpu_busy_cores:g} during verify. The {LARGEST.model} is "
                    f"+${LARGEST.price_delta_usd:,.2f} and changes none of the three times."
                ),
                expert=f"1S EPYC 9005: 9015 / 9135 / 9255 / 9335; peak {_C.cpu_peak_cores:g} of {SMALLEST.cores} cores.",
            ),
        ),
        _bank("b", 31, "below"),
        ServerRegion(
            id="risers", kind="riser", label="PCIe slots", x=62, y=1, w=16, h=14,
            description=L(
                novice=f"Slots for expansion cards: up to {PCIE_SLOTS} full-height ones. Dell lists no graphics card for this server.",
                standard=f"Up to {PCIE_SLOTS} PCIe Gen5 x16 full-height slots (2, 3, 7 and 9). GPU options: N/A.",
                expert=f"{PCIE_SLOTS} x16 Gen5 FH; no GPU.",
            ),
        ),
        ServerRegion(
            id="ocp-1", kind="nic", label="OCP NIC", x=62, y=17, w=16, h=8,
            description=L(
                novice=(
                    f"The slot for the network card the backups arrive on. Dell offers cards of 1, 10 and 25 "
                    f"gigabits. The published test used a 1 gigabit link and said it was the bottleneck. One "
                    f"25 gigabit port carries about {25 * 1000 / 8 * NETWORK_EFFICIENCY:,.0f} megabytes a "
                    f"second by the twin's estimate, more than the drives can write."
                ),
                standard=(
                    f"OCP NIC 3.0 slot 4 (x16 Gen5): 1, 10 and 25 GbE cards on Dell's page. StorageReview's "
                    f"Proxmox run was limited by a 1 GbE connection. The story uses one 25 GbE port at "
                    f"{NETWORK_EFFICIENCY:.0%} of line rate, an estimate."
                ),
                expert="OCP 3.0 slot 4: 1 / 10 / 25 GbE.",
            ),
        ),
        ServerRegion(
            id="ocp-2", kind="nic", label="2nd OCP", x=62, y=27, w=16, h=8,
            description=L(
                novice="A second slot of the same kind, for another network card. It is optional.",
                standard="OCP NIC 3.0 slot 10 (x16 Gen5), optional; the riser configurations on Dell's US page name it \"2nd OCP\".",
                expert="OCP 3.0 slot 10, optional.",
            ),
        ),
        ServerRegion(
            id="boss", kind="boot", label="BOSS-N1", x=62, y=37, w=16, h=6,
            description=L(
                novice="A small card with one or two M.2 drives that hold the operating system, so all twelve big drives are free for backups.",
                standard="Boot Optimised Storage Subsystem (BOSS-N1 DC-MHS), slot 6; the test build booted from BOSS in RAID 1.",
                expert="BOSS-N1 DC-MHS, slot 6.",
            ),
        ),
        ServerRegion(
            id="psus", kind="power", label="PSUs", x=82, y=1, w=17, h=42,
            description=L(
                novice="The power supplies at the back. Dell offers 800 watt and 1,100 watt units, one or two.",
                standard="Hot-plug supplies: 800 W or 1,100 W, Platinum or Titanium; 1+0, 2+0 or 1+1 on Dell's US page.",
                expert="PSU 800 / 1100 W, Platinum or Titanium.",
            ),
        ),
    ],
    stats=[
        Stat(label="Form factor", value=f"2U, one socket; {HEIGHT_MM:.2f} x {WIDTH_MM:.2f} x {DEPTH_BEZEL_MM:.2f} mm with bezel, {MAX_WEIGHT_KG} kg maximum"),
        Stat(label="Processors", value=f"Four AMD EPYC 9005 options: {_CPU_LIST}"),
        Stat(label="Memory", value=f"{DIMM_SLOTS} DDR5 RDIMM slots, {MAX_MEMORY_TB} TB maximum, up to {DIMM_SPEED_MTS} MT/s"),
        Stat(label="Front bays", value=f"Up to {BAYS_LFF} x 3.5-inch or {BAYS_SFF} x 2.5-inch SAS/SATA; {RAW_TB_QUOTED} TB raw (StorageReview)"),
        Stat(label="Tested array", value=f"Twelve 20 TB drives in RAID 6 (StorageReview, on Dell's InfoHub): {usable_tb():g} TB of data capacity"),
        Stat(label="Network", value="Two OCP NIC 3.0 slots, 1, 10 and 25 GbE; 1 GbE dedicated BMC port"),
        Stat(label="Three clocks (estimates)", value=f"Ingest {_C.ingest_minutes:g} minutes, restore {_C.restore_hours_per_tb:g} hours a terabyte, verify {_C.verify_days:g} days"),
        Stat(label="Availability", value=f"dell.com US, {READ_ON}: Starting at ${STARTING_PRICE_USD:,.2f}"),
    ],
    sources=[
        SourceLink(label=f"Dell India product page: PowerEdge R5715, Tech Specs, read {READ_ON}", url=PRODUCT_URL_IN),
        SourceLink(label=f"Dell US product page: PowerEdge R5715 (configurator), read {READ_ON}", url=PRODUCT_URL_US),
        SourceLink(label=f"StorageReview report on Dell InfoHub: R4715 and R5715 for SMB realities, read {READ_ON}", url=INFOHUB_URL),
        SourceLink(label=f"Proxmox Backup Server documentation: Technical Overview (chunk size), read {READ_ON}", url=PBS_OVERVIEW_URL),
        SourceLink(label=f"Proxmox Backup Server documentation: Maintenance (verify threads), read {READ_ON}", url=PBS_MAINTENANCE_URL),
        SourceLink(label=f"Proxmox Backup Server documentation: Backup Client (benchmark sample), read {READ_ON}", url=PBS_CLIENT_URL),
        SourceLink(label=f"Proxmox Backup Server documentation: System Requirements, read {READ_ON}", url=PBS_REQUIREMENTS_URL),
        SourceLink(label=f"Proxmox Backup Server source: upload_chunk.rs (a chunk is checked on upload), read {READ_ON}", url=PBS_UPLOAD_SOURCE_URL),
        SourceLink(label="Seagate Exos X20 datasheet (quoted, not re-read: the outer rate is twinkit.hdd's record of it)", url=EXOS_DATASHEET_URL),
        SourceLink(label="Dell PERC 12 User's Guide (not opened: Dell's support site refuses automated readers)", url=PERC_GUIDE_URL),
    ],
    overview=L(
        novice=(
            "The Dell PowerEdge R5715 is a server about 9 centimetres tall with one processor and room for "
            "twelve large hard drives at the front. A published test used it as a backup box: a place other "
            "computers send copies of their data every night. It is tempting to buy the biggest processor "
            "for such a machine. This twin shows why that buys nothing. A backup box does three jobs. "
            f"Taking in a night's new data is quick, about {_C.ingest_minutes:g} minutes, because the drives "
            f"write it in order. Giving one machine back takes about {_C.restore_hours_per_tb:g} hours for "
            f"each terabyte, and checking everything stored takes about {_C.verify_days:g} days, because "
            "both read pieces scattered all over the drives and every piece costs an arm movement. In all "
            "three the processor is waiting for the drives. The times are this twin's estimates, not Dell's."
        ),
        plain=(
            "A 2U server with one AMD EPYC 9005 processor and twelve 3.5-inch drive bays, tested as a "
            "Proxmox Backup Server target with twelve 20 TB drives in RAID 6. The twin works out three "
            f"times: about {_C.ingest_minutes:g} minutes to take in a night's 1.5 TB, about "
            f"{_C.restore_hours_per_tb:g} hours to restore a terabyte and about {_C.verify_days:g} days to "
            "verify 140 TB. The drives set all three; the 8-core processor is never the limit, so the "
            "32-core option changes none of them. All three times are estimates."
        ),
        standard=(
            "A 2U, one-socket EPYC 9005 server with twelve 3.5-inch SAS/SATA bays, launched in March 2026. "
            "StorageReview, in a report Dell publishes, ran it as a Proxmox Backup Server target with twelve "
            "20 TB drives in RAID 6 and the 8-core EPYC 9015. The twin models three clocks on that array: "
            f"ingest is sequential and takes {_C.ingest_minutes:g} minutes for 1.5 TB; restore and verify "
            f"read chunks in index order and are seek-bound, {_C.restore_hours_per_tb:g} hours a terabyte "
            f"and {_C.verify_days:g} days for 140 TB. No stage is limited by the processor, so the 32-core "
            f"EPYC 9335 (+${LARGEST.price_delta_usd:,.2f}) buys none of the three. Every time is an estimate "
            "resting on a drive model; the one published random-read measurement on this array is well "
            "below that model."
        ),
        technical=(
            "1S 2U EPYC 9005, 12 x 3.5 in SAS/SATA, PERC H365i or H965i. Model: ingest = min(link, 10 x "
            f"{DRIVE_MEAN_MBS:.1f} MB/s) = {_C.ingest_mbs:,.0f} MB/s; restore and verify from twinkit.hdd chunk "
            f"reads ({_C.restore_mbs:g} and {_C.verify_mbs:g} MB/s at 64 KiB strips, 4 and 16 readers); "
            f"processor {_C.cpu_peak_cores:g} of 8 cores at peak. {_C.ingest_minutes:g} min / "
            f"{_C.restore_hours_per_tb:g} h per TB / {_C.verify_days:g} d. cpuBoundStages 0 over all 288 builds."
        ),
        expert="1S 2U EPYC 9005, 12 LFF R6 backup target; ingest sequential, restore and verify seek-bound; CPU never binds.",
    ),
)

BACKUP_INTRO_TITLE = L(
    novice="Why the biggest processor buys nothing in a backup box",
    plain="In a backup box the disks set the clock",
    standard="Three clocks, all set by the disks",
    technical="Ingest, restore and verify on 12 x 20 TB RAID 6: what binds each",
    expert="R5715 backup target: binding per stage",
)

BACKUP_INTRO = L(
    novice=(
        "Step through one night's backups, one restore and one full check. At each step the twin says how "
        "fast data is moving, what is holding it back, and how many of the processor's cores are busy. Then "
        "change the processor, the network card or the controller's strip size below and see which of the "
        "three times move. Every time here is an estimate built on a model of a hard drive, and one "
        "published measurement on this server suggests real drives may be slower still."
    ),
    plain=(
        "Ten steps: a night's ingest, a 1 TB restore and a full verify. Each names the rate, what limits it "
        "and how many cores are busy. Change the build below to see which times move. All times are "
        "estimates from a drive model."
    ),
    standard=(
        "Ten steps through ingest, restore and verify on StorageReview's tested array. Each carries the "
        "stage's rate, what binds it, and the processor's busy cores; the counter that matters is stages "
        "limited by the processor, which stays 0. Set the processor, link, strip size and verify threads "
        "below. Every time is an estimate."
    ),
    technical=(
        "Ten steps; rate, binding and busy cores per stage; cpuBoundStages pinned at 0. The build panel "
        "reads all 288 builds from GET /api/builds."
    ),
    expert="Ten steps; binding per stage; 288 builds below.",
)
