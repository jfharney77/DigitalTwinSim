"""Every model constant in one place, each with units and a source — the
suite's constants discipline (physics_specs/BUILD_PLAN.md): no invented
Dell specs presented as fact. Values confirmed by Dell documentation cite
it; everything else says ``estimate`` and the UI badges readouts derived
from estimates. The appliance table lives here too, same rule.
"""

from __future__ import annotations

from .models import Appliance, CapacityTier, Constant

FAST08 = "https://www.usenix.org/legacy/event/fast08/tech/full_papers/zhu/zhu.pdf"
COMMVAULT_RESTORE = (
    "https://www.dell.com/en-us/infohub/articles/dell-powerprotect-data-domain-all-flash-appliance-with-commvault"
)

CONSTANTS: dict[str, Constant] = {
    # --- Chunking & the store ---------------------------------------------
    "avg_chunk_kb": Constant(
        value=8.0, unit="KiB",
        source="Zhu, Li & Patterson, 'Avoiding the Disk Bottleneck in the Data "
               "Domain Deduplication File System' (USENIX FAST 2008): "
               "variable-length segments of 4–12 KB, ~8 KB average — "
               "https://www.usenix.org/legacy/event/fast08/tech/full_papers/zhu/zhu.pdf "
               "— the mean is used as a modeling estimate",
        estimated=True,
        blurb="Average variable-length segment (chunk) size the chunker emits.",
    ),
    "index_entry_bytes": Constant(
        value=64.0, unit="B/chunk",
        source="Zhu, Li & Patterson (FAST 2008), section 4.2: 'a segment "
               "descriptor size of 64 bytes' — " + FAST08,
        estimated=False,
        blurb="Size of one segment descriptor, in the on-disk index and in "
              "the segment cache.",
    ),
    "metadata_overhead_fraction": Constant(
        value=0.04, unit="fraction",
        source="estimate — container metadata, checksums, filesystem overhead",
        estimated=True,
        blurb="Physical overhead multiplier on stored chunk bytes (1 + this).",
    ),
    "lz_max_ratio": Constant(
        value=2.0, unit="×",
        source="estimate — typical local (lz) compression on low-entropy "
               "business data after dedupe",
        estimated=True,
        blurb="Local compression ratio at entropy 0; falls to 1.0× at entropy 100.",
    ),
    # --- Entropy & the smoke alarm ----------------------------------------
    "encrypted_entropy_pct": Constant(
        value=98.0, unit="%",
        source="ciphertext is computationally indistinguishable from random "
               "— information theory",
        estimated=False,
        blurb="Stream entropy of encrypted data. Compression and dedupe both die here.",
    ),
    "entropy_alarm_delta": Constant(
        value=20.0, unit="points",
        source="estimate — anomaly threshold above the dataset's own baseline",
        estimated=True,
        blurb="Stream entropy this far above baseline trips the smoke alarm.",
    ),
    "entropy_alarm_floor_pct": Constant(
        value=85.0, unit="%",
        source="estimate — absolute entropy that is alarming regardless of baseline",
        estimated=True,
        blurb="Stream entropy above this always trips the alarm.",
    ),
    # --- The fingerprint index: Summary Vector, cache, layout (DCI-053) -----
    "container_mb": Constant(
        value=4.0, unit="MiB",
        source="Zhu, Li & Patterson (FAST 2008), section 4.2: 'a container "
               "size of 4 MB, an average segment size of 8 KB, and a "
               "Ziv-Lempel compression ratio of 2, yield about 1K segments "
               "in a container' — " + FAST08,
        estimated=False,
        blurb="Size of one container. It holds 512 chunks times the local "
              "compression they were written at.",
    ),
    "change_region_kib": Constant(
        value=1024.0, unit="KiB",
        source="estimate — data changes in contiguous runs, not chunk by "
               "chunk; 1 MiB (128 chunks) is the paper's own example of a "
               "unit that reappears whole ('a 1 MB file with a hundred or "
               "more segments', FAST 2008 section 4.2)",
        estimated=True,
        blurb="Size of the contiguous run that changes together. Smaller "
              "runs fragment the store more.",
    ),
    "summary_vector_hashes": Constant(
        value=4.0, unit="hash functions",
        source="Zhu, Li & Patterson (FAST 2008), section 4.1: 'm/n is about "
               "8 for a target goal of n and k around 4 or 5' — " + FAST08,
        estimated=False,
        blurb="Hash functions in the Summary Vector's Bloom filter.",
    ),
    "filter_ram_fraction": Constant(
        value=0.5, unit="fraction",
        source="estimate — the appliance's index RAM is split evenly "
               "between the Summary Vector and the segment cache; Dell "
               "publishes neither size",
        estimated=True,
        blurb="Share of index RAM that is Summary Vector; the rest is the "
              "segment cache.",
    ),
    "hdd_random_iops": Constant(
        value=100.0, unit="reads/s per drive",
        source="estimate — one random read per 10 ms, the figure FAST 2008 "
               "uses ('a disk access which may take 10 msec', section 1); a "
               "7,200 rpm drive's seek plus half a rotation is 12 to 13 ms",
        estimated=True,
        blurb="Random reads one hard drive completes per second.",
    ),
    "ssd_random_iops": Constant(
        value=20000.0, unit="reads/s per drive",
        source="estimate — a low figure for an enterprise SAS or NVMe SSD "
               "under mixed load; any value this size takes the disks out "
               "of the ingest limit, which is the point",
        estimated=True,
        blurb="Random reads one flash drive completes per second.",
    ),
    "hdd_seq_write_mbps": Constant(
        value=200.0, unit="MB/s per drive",
        source="estimate — sustained sequential rate of a 7,200 rpm "
               "nearline drive averaged across the platter",
        estimated=True,
        blurb="Sequential write rate of one hard drive.",
    ),
    "ssd_seq_write_mbps": Constant(
        value=500.0, unit="MB/s per drive",
        source="estimate — sustained sequential write of an enterprise SAS "
               "SSD",
        estimated=True,
        blurb="Sequential write rate of one flash drive.",
    ),
    # --- Restore (TI-091) --------------------------------------------------
    "hdd_seq_read_mbps": Constant(
        value=200.0, unit="MB/s per drive",
        source="estimate — taken equal to the sequential write rate of the "
               "same drive; used only for the modelled restore",
        estimated=True,
        blurb="Sequential read rate of one hard drive, while it transfers a "
              "container.",
    ),
    "ssd_seq_read_mbps": Constant(
        value=500.0, unit="MB/s per drive",
        source="estimate — taken equal to the sequential write rate of the "
               "same drive, which is low for a flash read; used only for the "
               "modelled restore. For scale, a Dell and Commvault test of the "
               "DD9910F reports restores of up to 51 TB/hr under ideal "
               "conditions, below what this model allows that appliance "
               "(read 2026-12-12) — " + COMMVAULT_RESTORE,
        estimated=True,
        blurb="Sequential read rate of one flash drive, while it transfers a "
              "container.",
    ),
    # --- Licensed capacity (DCI-052) ------------------------------------------
    "shelf_lead_time_days": Constant(
        value=21.0, unit="days",
        source="estimate — three weeks from order to a racked expansion "
               "shelf; Dell publishes no lead time",
        estimated=True,
        blurb="How far ahead the planning line looks: if growth reaches "
              "the installed disks sooner than this, a shelf ordered today "
              "arrives late.",
    ),
    "capacity_warn_pct": Constant(
        value=85.0, unit="%",
        source="estimate — common capacity-planning alert threshold",
        estimated=True,
        blurb="Capacity fraction where planning alarms fire.",
    ),
    "capacity_notice_margin_pct": Constant(
        value=20.0, unit="%",
        source="estimate — this simulator's rule for when a capacity curve "
               "has left its trend, set wide enough that a month-end batch "
               "would not trip it; real growth alerts vary by site",
        estimated=True,
        blurb="How far physical must rise above the projected pre-event "
              "trend before the capacity notice is logged.",
    ),
    "capacity_trend_window_days": Constant(
        value=10.0, unit="days",
        source="estimate — trailing window used to fit the pre-event trend",
        estimated=True,
        blurb="Days of history behind the straight line the capacity "
              "notice compares against.",
    ),
}


def value(name: str) -> float:
    """Shorthand the engine uses; keeps call sites terse."""
    return CONSTANTS[name].value


# --- The appliance table -----------------------------------------------------
# Usable capacities are the maxima from Dell's PowerProtect Data Domain
# family spec sheet (© 2026, checked 2026-09): DD3410 8–40 TB, DD9910
# 576 TB–2.1 PB, DD9910F 272 TB–1.1 PB. The ceiling on logical ingest is the
# same sheet's maximum throughput with DD Boost. Index RAM and drive counts
# are modeling estimates unless a source is named.
SPEC_SHEET = (
    "https://www.delltechnologies.com/asset/en-us/products/cyber-resilience/technical-support/dell-powerprotect-data-domain-family-spec-sheet.pdf"
)
DD6410_PAGE = "https://www.dell.com/en-us/shop/ipovw/power-protect-dd6410"
DD6410_INFOHUB = (
    "https://www.dell.com/en-us/infohub/articles/dell-powerprotect-data-domain-dd6410"
)
DD_DATASHEET = (
    "https://www.delltechnologies.com/asset/en-us/products/cyber-resilience/technical-support/dell-powerprotect-data-domain-family-datasheet.pdf"
)

# White paper H04492.1 (March 2026), Table 3, as carried by the InfoHub
# article. Drive counts are the table's 8 TB hard drives: 10 or 20 in the
# head unit, 12 more per ES120 shelf. Usable TBu is the table's own figure
# and is not derived from the raw TB.
DD6410_TIERS = [
    CapacityTier(label="10 × 8 TB", raw_tb=80, active_tbu=40, data_drives=10),
    CapacityTier(label="20 × 8 TB", raw_tb=160, active_tbu=80, data_drives=20),
    CapacityTier(label="20 × 8 TB + 1 ES120", raw_tb=256, active_tbu=120, data_drives=32),
    CapacityTier(label="20 × 8 TB + 2 ES120", raw_tb=352, active_tbu=160, data_drives=44),
    CapacityTier(label="20 × 8 TB + 3 ES120", raw_tb=448, active_tbu=200, data_drives=56),
    CapacityTier(label="20 × 8 TB + 4 ES120", raw_tb=544, active_tbu=256, data_drives=68),
]

APPLIANCES: dict[str, Appliance] = {
    "dd3410": Appliance(
        id="dd3410",
        name="Data Domain DD3410 (edge/ROBO)",
        usable_tb=40.0,
        index_ram_gb=8.0,
        data_drives=12,
        drive_kind="hdd",
        boost_max_tb_per_hr=20.7,
        blurb="The entry appliance — branch offices and small estates. Same "
              "DDOS filesystem, same dedupe, a dozen hard drives: every "
              "lookup that reaches disk is felt here first.",
        source="usable capacity 8–40 TB (maximum used) and up to 20.7 TB/hr "
               "with DD Boost per Dell PowerProtect Data Domain family spec "
               "sheet — " + SPEC_SHEET + "; index RAM and the count of 12 "
               "data drives are estimates",
        estimated=True,
    ),
    "dd6410": Appliance(
        id="dd6410",
        name="Data Domain DD6410 (mid-range, licensed capacity)",
        usable_tb=256.0,
        index_ram_gb=125.0,
        data_drives=20,
        drive_kind="hdd",
        boost_max_tb_per_hr=66.8,
        blurb="The mid-range 2U appliance. Capacity is sold as a licence in "
              "4 TBu steps, from 12 TBu, on disks installed in six fixed "
              "configurations: the store is full at the licence, and the "
              "installed disks set how far a licence key can raise it.",
        source="Dell product page (read 2026-12-05): usable 12 TB–256 TB, up "
               "to 768 TB with Cloud Tier, logical up to 19.2 PB, 2U, "
               "'4 SSDs 20 HDDs; 800 VA', 760 W — " + DD6410_PAGE + ". Dell "
               "InfoHub article carrying white paper H04492.1, March 2026 "
               "(read 2026-12-05): 12 to 256 TBu Active Tier, up to 512 TBu "
               "Cloud Tier, capacity raised in 4 TBu increments with a "
               "licence, Table 3's six configurations, up to four ES120 "
               "shelves of twelve 8 TB drives, 256 GB of DDR5 as the only "
               "supported memory configuration, two 16-core processors, no "
               "HA and no controller upgrade, 75:1 reduction from Dell "
               "testing — " + DD6410_INFOHUB + ". Family datasheet (cited "
               "by the product page; it refused this reader with HTTP 403 "
               "on 2026-12-05, so its figures are as recorded in DCI-052): "
               "usable 12 TB–256 TB, logical up to 16.6 PB at 'up to 65x "
               "deduplication', Cloud Tier up to 768 TB — " + DD_DATASHEET
               + ". The sources disagree three times and this app picks no "
               "side: logical capacity 19.2 PB (page) against 16.6 PB "
               "(datasheet); Cloud Tier 768 TB (page, datasheet) against "
               "512 TBu (white paper); reduction 75:1 (white paper) against "
               "65x (datasheet). 19.2 PB ÷ 256 TB = 75 and 16.6 PB ÷ 256 TB "
               "≈ 65, so the two logical figures are one capacity at the "
               "two reduction claims. Index RAM is an estimate: FAST 2008's "
               "8 bits per segment at 256 TBu and 2:1 compression is "
               "62.5 GB of Summary Vector, doubled for the cache; the "
               "256 GB installed is not the index figure. The ingest "
               "ceiling of 66.8 TB/hr is an estimate: it appears against "
               "the DD6410 in search summaries of the family spec sheet, "
               "which could not be opened, and no throughput is printed on "
               "the pages that were read",
        estimated=True,
        licence_step_tbu=4.0,
        min_licence_tbu=12.0,
        tiers=DD6410_TIERS,
        default_tier=1,
    ),
    "dd9910": Appliance(
        id="dd9910",
        name="Data Domain DD9910 (disk flagship)",
        usable_tb=2100.0,
        index_ram_gb=192.0,
        data_drives=180,
        drive_kind="hdd",
        boost_max_tb_per_hr=130.0,
        blurb="The datacenter flagship — up to 2.1 PB usable; Dell quotes "
              "up to 158.4 PB logical, a vendor figure that assumes "
              "typically 75:1 data reduction.",
        source="usable capacity 576 TB–2.1 PB (maximum used), logical up to "
               "158.4 PB and up to 130 TB/hr with DD Boost per Dell "
               "PowerProtect Data Domain family spec sheet — " + SPEC_SHEET
               + "; index RAM and the count of 180 data drives (three "
               "60-drive shelves) are estimates",
        estimated=True,
    ),
    "dd-all-flash": Appliance(
        id="dd-all-flash",
        name="Data Domain DD9910F (all-flash, 2025)",
        usable_tb=1100.0,
        index_ram_gb=96.0,
        data_drives=150,
        drive_kind="ssd",
        boost_max_tb_per_hr=130.0,
        blurb="The all-flash appliance, unveiled at Dell Technologies World "
              "in May 2025. Dell's headline claims are about getting data "
              "back out — up to 4x faster restores and 2x faster "
              "replication than its disk-based systems; the spec sheet "
              "lists the same maximum DD Boost ingest as the DD9910.",
        source="usable capacity 272 TB–1.1 PB (maximum used) and up to "
               "130 TB/hr with DD Boost per Dell PowerProtect Data Domain "
               "family spec sheet — " + SPEC_SHEET + "; restore and "
               "replication claims are Dell's own (Dell blog, 20 May 2025 — "
               "https://www.dell.com/en-us/blog/achieving-cyber-resilience-with-dell-powerprotect/); "
               "index RAM and the count of 150 flash drives are estimates",
        estimated=True,
    ),
}
