"""What Dell's pages offer for the R5715, grouped the way the map is drawn.

Every option is on a page read on 2026-12-19 (product.py names which); the
twin's own estimates are said to be so where they appear. Pure data.
"""

from __future__ import annotations

from .clocks import NETWORK_EFFICIENCY, clock
from .leveling import L
from .models import Build, CatalogCategory, CatalogOption
from .product import BAYS_LFF, BAYS_SFF, CPUS, DIMM_SLOTS, FANS, LARGEST_DRIVE_TB, MAX_MEMORY_TB, RAW_TB_QUOTED

_C = clock(Build())


def _cpu_option(cpu) -> CatalogOption:
    c = clock(Build(processor=cpu.id))
    price = "The selected processor on Dell's US page." if cpu.price_delta_usd == 0 else f"+${cpu.price_delta_usd:,.2f} on Dell's US page."
    return CatalogOption(
        id=cpu.id, name=cpu.model,
        summary=f"{cpu.cores} cores, {cpu.threads} threads, {cpu.tdp_w} W. {price}",
        details=(
            f"{cpu.base_ghz:g} GHz base, {cpu.boost_ghz:g} GHz boost, {cpu.l3_mb} MB of cache, cTDP "
            f"{cpu.ctdp_min_w} to {cpu.ctdp_max_w} W. In the story's build it peaks at {c.cpu_peak_cores:g} of "
            f"{cpu.cores} cores (estimate) and gives {c.ingest_minutes:g} minutes, {c.restore_hours_per_tb:g} "
            f"hours a terabyte and {c.verify_days:g} days."
        ),
    )


CATALOG = [
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb=L(
            novice="Four processors, with 8, 16, 24 or 32 cores. For a backup box the smallest is enough: all four give the same three times.",
            plain="Four EPYC 9005 options from 8 to 32 cores. In the backup story none of them changes a time.",
            standard=f"EPYC 9015, 9135, 9255 and 9335: 8 to 32 cores, 125 to 210 W. The story peaks at {_C.cpu_peak_cores:g} cores, during ingest.",
            technical=f"4 SKUs, 8-32 C, 125-210 W TDP; peak demand {_C.cpu_peak_cores:g} cores (ingest, estimate).",
            expert="9015 / 9135 / 9255 / 9335.",
        ),
        limits="No GPU, DPU or Fibre Channel support (StorageReview's report). One socket.",
        region_ids=["cpu"],
        options=[_cpu_option(c) for c in CPUS],
    ),
    CatalogCategory(
        id="drives",
        name="Front drive bays",
        blurb=L(
            novice="Twelve large hard drives or sixteen small ones. The published test filled the twelve large bays with 20 terabyte drives.",
            plain=f"Up to {BAYS_LFF} x 3.5-inch or {BAYS_SFF} x 2.5-inch SAS/SATA drives. The tested build is twelve 20 TB drives in RAID 6.",
            standard=f"{BAYS_LFF} x 3.5-inch or {BAYS_SFF} x 2.5-inch SAS/SATA; 3.5-inch drives to {LARGEST_DRIVE_TB} TB ({RAW_TB_QUOTED} TB raw). No mid or rear bays.",
            technical=f"{BAYS_LFF} LFF or {BAYS_SFF} SFF SAS/SATA; to {LARGEST_DRIVE_TB} TB 7.2K; {RAW_TB_QUOTED} TB raw.",
            expert=f"{BAYS_LFF} LFF / {BAYS_SFF} SFF.",
        ),
        limits="The twin models only the tested array: twelve 20 TB drives in RAID 6. The 2.5-inch chassis, RAID 10 and 24 TB drives are not modelled.",
        region_ids=["bays"],
        options=[
            CatalogOption(id="hdd-20", name="20 TB 7.2K SAS hard drive, 3.5-inch", summary="The capacity StorageReview tested, twelve of them.",
                          details="Listed on Dell's US page as 12 Gbps, 512e, hot-plug. The page does not name the maker; the twin's transfer rates and seek times are estimates."),
            CatalogOption(id="hdd-24", name="24 TB 7.2K SAS hard drive, 3.5-inch", summary="The largest on Dell's US page.",
                          details=f"Twelve make the {RAW_TB_QUOTED} TB raw that StorageReview quotes. Not modelled."),
            CatalogOption(id="sff-16", name="16 x 2.5-inch SAS/SATA chassis", summary="The other front-bay layout.", details="Listed in Dell's Tech Specs. Not modelled."),
        ],
    ),
    CatalogCategory(
        id="controller",
        name="RAID controller and boot",
        blurb=L(
            novice="The card that makes twelve drives act as one safe store, and the small card the operating system boots from.",
            plain="PERC H365i or H965i for the front drives, and a BOSS-N1 card for boot.",
            standard="Internal controllers PERC H365i and H965i; BOSS-N1 DC-MHS for boot. Strip size is a model input in the twin.",
            technical="PERC H365i / H965i; BOSS-N1 DC-MHS (slot 6, x4 Gen3).",
            expert="H365i / H965i; BOSS-N1.",
        ),
        limits="The report does not say which controller its RAID 6 array used. The PERC guide's strip sizes were not read.",
        region_ids=["perc", "boss"],
        options=[
            CatalogOption(id="h365i", name="PERC H365i", summary="The selected controller on Dell's US page.", details="Adapter, full height."),
            CatalogOption(id="h965i", name="PERC H965i", summary="+$1,682.30 on Dell's US page.", details="Adapter, full height."),
            CatalogOption(id="boss-n1", name="BOSS-N1 with two M.2 drives in RAID 1", summary="The boot device in the tested build.", details="480 GB or 960 GB M.2 on Dell's US page."),
        ],
    ),
    CatalogCategory(
        id="network",
        name="Network",
        blurb=L(
            novice="The network card the backups arrive on. A slow one makes the drives wait; a fast one makes the network wait for the drives.",
            plain="OCP cards at 1, 10 and 25 GbE. Below about 17 GbE the link limits ingest; above it the drives do.",
            standard=f"Two OCP NIC 3.0 slots; 1, 10 and 25 GbE. At {NETWORK_EFFICIENCY:.0%} of line rate one 25 GbE port carries more than the array streams, and one 10 GbE port less.",
            technical="2 x OCP 3.0 (slots 4, 10); 1/10/25 GbE; AIC NIC to 25 GbE.",
            expert="OCP 3.0 x2, to 25 GbE.",
        ),
        limits="Two ports help only when several backup clients send at once; one stream stays on one port.",
        region_ids=["ocp-1", "ocp-2"],
        options=[
            CatalogOption(id="ocp-1g", name="Broadcom 5719 quad-port 1 GbE OCP 3.0", summary="The speed of StorageReview's test link.",
                          details=f"On 1 GbE the twin gives {clock(Build(nic_gbe=1)).ingest_minutes / 60:.2f} hours for the night's ingest (estimate)."),
            CatalogOption(id="ocp-10g", name="Broadcom 57412 dual-port 10 GbE OCP 3.0", summary="The link limits ingest; the drives limit restore.",
                          details=f"{clock(Build(nic_gbe=10)).ingest_minutes:g} minutes for the night's ingest on one port (estimate)."),
            CatalogOption(id="ocp-25g", name="Broadcom 57414 dual-port 25 GbE SFP28 OCP 3.0", summary="The drives limit everything.",
                          details=f"{_C.ingest_minutes:g} minutes for the night's ingest on one port (estimate)."),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb=L(
            novice="Twenty-four memory slots. The backup story does not depend on how many are filled.",
            plain=f"{DIMM_SLOTS} DDR5 RDIMM slots, {MAX_MEMORY_TB} TB maximum. Not part of the three clocks.",
            standard=f"{DIMM_SLOTS} DDR5 RDIMM slots, {MAX_MEMORY_TB} TB maximum, up to 5200 MT/s in the Tech Specs; the US configurator labels its DIMMs 6400 MT/s.",
            technical=f"{DIMM_SLOTS} x DDR5 RDIMM, {MAX_MEMORY_TB} TB; 5200 MT/s (Tech Specs), DIMMs labelled 6400 MT/s.",
            expert=f"{DIMM_SLOTS} RDIMM, {MAX_MEMORY_TB} TB.",
        ),
        limits="Memory for caching chunk indexes is not modelled.",
        region_ids=["dimms-a", "dimms-b"],
        options=[
            CatalogOption(id="dimm-32", name="32 GB RDIMM, 6400 MT/s, dual rank", summary="Twelve make the tested build's 384 GB.", details="Listed on Dell's US page."),
            CatalogOption(id="dimm-64", name="64 GB RDIMM, 6400 MT/s, dual rank", summary="The largest on Dell's US page: 24 make 1.5 TB.", details="Listed on Dell's US page."),
        ],
    ),
    CatalogCategory(
        id="chassis",
        name="Slots, fans and power",
        blurb=L(
            novice="Card slots at the back, a row of fans in the middle and one or two power supplies.",
            plain=f"Up to four PCIe slots, up to {FANS} hot-plug fans and 800 W or 1,100 W supplies.",
            standard=f"Up to four x16 Gen5 full-height slots; up to {FANS} hot-plug fans, air cooled; 800 W or 1,100 W supplies, Platinum or Titanium.",
            technical=f"4 x16 Gen5 FH (slots 2, 3, 7, 9); {FANS} fans; PSU 800 / 1100 W Platinum or Titanium.",
            expert="4 x16 Gen5; PSU 800 / 1100 W.",
        ),
        limits="The twin has no power or thermal model: Dell's per-component power and operating temperatures were not read.",
        region_ids=["risers", "fans", "psus"],
        options=[
            CatalogOption(id="rc2", name="Riser Config 2", summary="Two x16 full-height Gen5 slots and a second OCP slot.", details="Listed on Dell's US page."),
            CatalogOption(id="rc3", name="Riser Config 3", summary="Four x16 full-height Gen5 slots and a second OCP slot.", details="Listed on Dell's US page."),
            CatalogOption(id="psu-800", name="800 W power supply", summary="Platinum or Titanium, single or dual.", details="1+0, 2+0 or 1+1 on Dell's US page."),
            CatalogOption(id="psu-1100", name="1,100 W power supply", summary="Platinum or Titanium, single or dual.", details="1+0 or 1+1 on Dell's US page."),
        ],
    ),
]
