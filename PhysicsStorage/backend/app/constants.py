"""Every model constant with units and a source. Storage numbers are the
most benchmark-abused figures in the industry, so the honesty rule works
overtime here: everything below is an ``estimate`` for legibility — the
knee's shape is the lesson, not the absolute IOPS.
"""

from __future__ import annotations

from .models import Constant

CONSTANTS: dict[str, Constant] = {
    # --- Media latency (spec 02's table) ----------------------------------
    "lat_nvme_ms": Constant(
        value=0.1, unit="ms", source="estimate — spec 02 media table",
        estimated=True, blurb="NVMe media service latency.",
    ),
    "lat_ssd_ms": Constant(
        value=0.3, unit="ms", source="estimate — spec 02 media table",
        estimated=True, blurb="SAS/SATA SSD service latency.",
    ),
    "lat_hdd_ms": Constant(
        value=8.0, unit="ms", source="estimate — spec 02 media table",
        estimated=True, blurb="7.2k HDD service latency (seek + rotate).",
    ),
    "cache_hit_lat_ms": Constant(
        value=0.05, unit="ms", source="estimate — DRAM/NVRAM hit",
        estimated=True, blurb="Latency of a cache hit.",
    ),
    # --- Per-unit performance ceilings ------------------------------------
    "iops_per_unit_powerstore_k": Constant(
        value=400, unit="thousand IOPS", source="estimate — spec 02: hundreds of thousands per appliance",
        estimated=True, blurb="Front-end 8K IOPS ceiling per PowerStore appliance.",
    ),
    "iops_per_unit_powermax_k": Constant(
        value=900, unit="thousand IOPS", source="estimate — node-pair-class ceiling",
        estimated=True, blurb="Per-node-pair IOPS ceiling, PowerMax 2500/8500.",
    ),
    "iops_per_node_scaleout_k": Constant(
        value=80, unit="thousand IOPS", source="estimate", estimated=True,
        blurb="Per-node IOPS contribution, PowerScale/ObjectScale class.",
    ),
    "iops_per_node_powerflex_k": Constant(
        value=150, unit="thousand IOPS", source="estimate — SDS node with local NVMe",
        estimated=True, blurb="Per-node IOPS ceiling before the network cap, PowerFlex.",
    ),
    "iops_per_node_lightning_k": Constant(
        value=120, unit="thousand IOPS",
        source="estimate — parallel-FS node, sequential-optimized", estimated=True,
        blurb="Per-node contribution in a Lightning parallel-FS pool.",
    ),
    "coordination_tax_per_node": Constant(
        value=0.02, unit="fraction/node beyond 10",
        source="estimate — spec 02: ~2%/node beyond 10", estimated=True,
        blurb="Scale-out coordination tax on per-node contribution.",
    ),
    "coordination_tax_cap": Constant(
        value=0.35, unit="fraction", source="estimate", estimated=True,
        blurb="Ceiling on the coordination tax.",
    ),
    "gbps_per_iopsk_8k": Constant(
        value=0.0082, unit="GB/s per 1k 8K IOPS",
        source="8 KB × 1000/s = 8 MB/s — arithmetic", estimated=False,
        blurb="Throughput per thousand IOPS at 8 KB blocks (scales with block size).",
    ),
    "small_object_tax": Constant(
        value=0.45, unit="fraction of throughput lost",
        source="estimate — per-object metadata dominates small objects",
        estimated=True,
        blurb="ObjectScale throughput penalty when the object mix is small.",
    ),
    # --- Queueing ----------------------------------------------------------
    "rho_clamp": Constant(
        value=0.98, unit="—", source="M/M/1 divergence guard — modeling choice",
        estimated=False,
        blurb="Utilization clamp in the 1/(1−ρ) latency multiplier.",
    ),
    "p99_multiplier": Constant(
        value=3.0, unit="× mean", source="estimate — heavy-tail proxy",
        estimated=True,
        blurb=(
            "p99 latency as a multiple of the queue-adjusted mean, used "
            "while the tail model is 'fixed' (the default)."
        ),
    ),
    "service_scv_powerstore": Constant(
        value=1.0, unit="—",
        source=(
            "estimate — not sourced; 1 is exponential service, the value at "
            "which the Pollaczek-Khinchine mean is the engine's 1/(1−ρ)"
        ),
        estimated=True,
        blurb="Service-time variability c² (variance ÷ mean², no unit) for the 'pk' tail model, PowerStore.",
    ),
    "service_scv_powermax": Constant(
        value=1.0, unit="—",
        source=(
            "estimate — not sourced; 1 is exponential service, the value at "
            "which the Pollaczek-Khinchine mean is the engine's 1/(1−ρ)"
        ),
        estimated=True,
        blurb="Service-time variability c² (variance ÷ mean², no unit) for the 'pk' tail model, PowerMax.",
    ),
    "service_scv_powerscale": Constant(
        value=1.0, unit="—",
        source=(
            "estimate — not sourced; 1 is exponential service, the value at "
            "which the Pollaczek-Khinchine mean is the engine's 1/(1−ρ)"
        ),
        estimated=True,
        blurb="Service-time variability c² (variance ÷ mean², no unit) for the 'pk' tail model, PowerScale.",
    ),
    "service_scv_objectscale": Constant(
        value=1.0, unit="—",
        source=(
            "estimate — not sourced; 1 is exponential service, the value at "
            "which the Pollaczek-Khinchine mean is the engine's 1/(1−ρ)"
        ),
        estimated=True,
        blurb="Service-time variability c² (variance ÷ mean², no unit) for the 'pk' tail model, ObjectScale.",
    ),
    "service_scv_powerflex": Constant(
        value=1.0, unit="—",
        source=(
            "estimate — not sourced; 1 is exponential service, the value at "
            "which the Pollaczek-Khinchine mean is the engine's 1/(1−ρ)"
        ),
        estimated=True,
        blurb="Service-time variability c² (variance ÷ mean², no unit) for the 'pk' tail model, PowerFlex.",
    ),
    "service_scv_exascale": Constant(
        value=1.0, unit="—",
        source=(
            "estimate — not sourced; 1 is exponential service, the value at "
            "which the Pollaczek-Khinchine mean is the engine's 1/(1−ρ)"
        ),
        estimated=True,
        blurb="Service-time variability c² (variance ÷ mean², no unit) for the 'pk' tail model, Exascale.",
    ),
    # --- Protection overheads ----------------------------------------------
    "ovh_raid5": Constant(
        value=0.125, unit="fraction", source="7+1 RAID 5 — arithmetic",
        estimated=False, blurb="Capacity overhead, RAID 5 (7+1).",
    ),
    "ovh_raid6": Constant(
        value=0.25, unit="fraction", source="6+2 RAID 6 — arithmetic",
        estimated=False, blurb="Capacity overhead, RAID 6 (6+2).",
    ),
    "ovh_mirror": Constant(
        value=0.5, unit="fraction", source="2× mirror — arithmetic",
        estimated=False, blurb="Capacity overhead, mesh mirroring.",
    ),
    "ovh_ec8_2": Constant(
        value=0.2, unit="fraction", source="8+2 erasure coding — arithmetic",
        estimated=False, blurb="Capacity overhead, EC 8+2.",
    ),
    "ovh_ec16_4": Constant(
        value=0.2, unit="fraction", source="16+4 erasure coding — arithmetic",
        estimated=False, blurb="Capacity overhead, EC 16+4 (wider stripe, same rate).",
    ),
    "snapshot_ovh_per_snap_pct": Constant(
        value=0.05, unit="% of used per snapshot per day",
        source="estimate — change-rate dependent", estimated=True,
        blurb="Snapshot capacity growth per retained daily snapshot.",
    ),
    # --- Rebuild ------------------------------------------------------------
    "rebuild_gbps_controller": Constant(
        value=1.2, unit="GB/s", source="estimate — controller array, host I/O competing",
        estimated=True,
        blurb="Rebuild bandwidth for a dual-controller array (PowerStore/PowerMax).",
    ),
    "rebuild_gbps_per_node": Constant(
        value=0.5, unit="GB/s per surviving node",
        source="estimate — cluster-wide rebuild parallelism", estimated=True,
        blurb="Rebuild bandwidth contribution per surviving scale-out node.",
    ),
    "rebuild_gbps_per_node_powerflex": Constant(
        value=2.0, unit="GB/s per surviving node",
        source=(
            "estimate — every node rebuilds a slice at once; Dell's "
            "published PowerFlex rebuild tests show time falling as nodes "
            "are added but state no GB/s figure (https://infohub."
            "delltechnologies.com/en-us/p/grace-under-pressure-powerflex-"
            "rebuild-superpowers/)"
        ),
        estimated=True,
        blurb="PowerFlex's massively parallel rebuild rate per node.",
    ),
    "rebuild_latency_penalty": Constant(
        value=1.6, unit="× latency", source="estimate — rebuild I/O competes",
        estimated=True, blurb="Latency multiplier while a rebuild runs.",
    ),
    # --- Replication --------------------------------------------------------
    "srdf_ms_per_km": Constant(
        value=0.005, unit="ms/km one-way",
        source=(
            "speed of light in fiber ≈ 200 km/ms → ~5 µs/km one way, "
            "~1 ms round trip per 100 km — physics (ITU-T G.652 group "
            "index ≈ 1.47; https://www.m2optics.com/blog/bid/70587/"
            "calculating-optical-fiber-latency)"
        ),
        estimated=False,
        blurb="One-way light latency per km of fiber (×2 for the round trip).",
    ),
    "async_link_gbs": Constant(
        value=2.0, unit="GB/s", source="estimate — WAN replication link",
        estimated=True, blurb="Async SRDF link bandwidth; RPO grows when writes outrun it.",
    ),
    # --- PowerMax personality ----------------------------------------------
    "blip_ms": Constant(
        value=4.0, unit="ms", source="estimate — director failover blip",
        estimated=True,
        blurb="Transient latency added by a PowerMax component failure (decays).",
    ),
    "blip_decay_h": Constant(
        value=2.0, unit="h", source="estimate", estimated=True,
        blurb="Decay constant of the failover blip.",
    ),
    # --- Exascale / AI workload --------------------------------------------
    "checkpoint_period_h": Constant(
        value=6, unit="h", source="estimate — large-model checkpoint cadence",
        estimated=True, blurb="Hours between training checkpoint bursts.",
    ),
    "checkpoint_burst_multiplier": Constant(
        value=6.0, unit="× write demand", source="estimate", estimated=True,
        blurb="Write-demand spike during a checkpoint burst.",
    ),
    # --- Flash write amplification and wear (spec_flash_wear.md) ------------
    "flash_overprovision": Constant(
        value=0.10, unit="fraction of advertised capacity",
        source=(
            "estimate: spare flash beyond advertised capacity, one layer "
            "standing in for the drive's and the array's. Drives are sold "
            "with 0%, 7%, 14% or 28% ("
            "https://en.wikipedia.org/wiki/Write_amplification"
            ", over-provisioning section, read "
            "2026-12-05); 0.10 is a round value inside that range, not any "
            "product's figure"
        ),
        estimated=True,
        blurb="Spare flash the log owns beyond the capacity it advertises.",
    ),
    "flash_pe_cycles": Constant(
        value=3000, unit="program/erase cycles",
        source=(
            "estimate: a round figure for a TLC-class enterprise drive, read "
            "from no datasheet. Consistency check only: 1 drive write a day "
            "for 5 years at 10% over-provisioning and 3000 cycles assumes a "
            "write amplification of 3000 x 1.1 / 1825 = 1.81"
        ),
        estimated=True,
        blurb="Rated program/erase cycles of the flash. Varies widely by drive.",
    ),
    # --- PowerStore 3200Q (DCI-087) --------------------------------------
    # Dell's US product page, read 2026-12-10:
    # https://www.dell.com/en-us/shop/ipovw/powerstore-3200q
    # "Max drives: 93 per appliance, 372 per cluster"; "Up to 5.90 PBe per
    # appliance; up to 23.60 PBe per cluster"; 4 Xeon CPUs, 64 cores, 768 GB.
    # The drive sizes (15.36 and 30.72 TB QLC), the 25-slot base enclosure,
    # the ENS24 shelves and the 5:1 DRR guarantee were in the part of the
    # page the fetch returned only as a summary: they match the spec but are
    # not read verbatim. Dell's blog of 2026-01-13, read the same day:
    # https://www.dell.com/en-us/blog/powerstore-s-latest-release-smarter-denser-and-more-secure/
    # "30TB QLC drives"; "the same ultra-fast NVMe performance,
    # sub-millisecond latency ... as TLC models"; "up to 2PBe of data in
    # just 2U". No endurance, raw-to-usable, IOPS or rebuild figure is
    # published; the twin's are its own estimates.
    "flash_pe_cycles_qlc": Constant(
        value=1710, unit="program/erase cycles",
        source=(
            "estimate (DCI-087): Dell publishes no endurance for the "
            "PowerStore 3200Q's QLC drives. Another maker's enterprise QLC "
            "drive of the same capacity, the Solidigm D5-P5430 30.72 TB, is "
            "rated 'Up to 0.57 DWPD (8K RW)' with a 5-year warranty "
            "("
            "https://www.solidigm.com/products/data-center/d5/p5430.html"
            ", read 2026-12-10). Put through the same rating relation the TLC "
            "figure assumes (10% over-provisioning, write amplification "
            "1.81 at the rating): 3000 x 0.57 = 1710 cycles. A different "
            "vendor's drive, so a proxy, not the 3200Q's figure"
        ),
        estimated=True,
        blurb="Rated program/erase cycles of a QLC drive (four bits per "
              "cell): fewer than TLC.",
    ),
    "wa_reference_used_pct": Constant(
        value=50, unit="% used",
        source=(
            "modeling choice: the per-unit IOPS ceilings above are taken to "
            "be stated at this fill, so write cost is measured relative to it"
        ),
        estimated=False,
        blurb="Fill at which the flash model leaves the ceiling where it was.",
    ),
    "alpha_clamp": Constant(
        value=0.98, unit="live fraction",
        source="divergence guard on 1/(1 - x), as rho_clamp: modeling choice",
        estimated=False,
        blurb="Upper clamp on the live fraction of flash in the write-amplification solve.",
    ),
    "alpha_floor": Constant(
        value=0.05, unit="live fraction",
        source=(
            "modeling choice: below this the write amplification differs "
            "from 1 by less than 3 parts in a billion"
        ),
        estimated=False,
        blurb="Lower clamp on the live fraction of flash.",
    ),
    "wa_log_threshold_low": Constant(
        value=2.0, unit="flash writes per host write",
        source="modeling choice: where the event log first mentions write amplification",
        estimated=False,
        blurb="First write-amplification level that is logged.",
    ),
    "wa_log_threshold_high": Constant(
        value=4.0, unit="flash writes per host write",
        source="modeling choice: second logged write-amplification level",
        estimated=False,
        blurb="Second write-amplification level that is logged.",
    ),
}


def value(name: str) -> float:
    return CONSTANTS[name].value


PROTECTION_OVERHEAD = {
    "raid5": "ovh_raid5",
    "raid6": "ovh_raid6",
    "mirror": "ovh_mirror",
    "ec8+2": "ovh_ec8_2",
    "ec16+4": "ovh_ec16_4",
}

# How many simultaneous failures each protection scheme survives.
PROTECTION_SURVIVES = {
    "raid5": 1,
    "raid6": 2,
    "mirror": 1,
    "ec8+2": 2,
    "ec16+4": 4,
}
