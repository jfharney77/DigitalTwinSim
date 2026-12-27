"""The validation-rules engine: evaluated on every config change, each
rule yielding ok | warning | error with a human-readable explanation and
a source citation. The panel is meant to read like a miniature of a
storage sizing guide — that is the pedagogical intent.

Pure module: no FastAPI, no IO — rules are data in, findings out.
"""

from __future__ import annotations

from . import queuedepth
from .constants import value as C
from .engine import (
    ReadCache,
    drive_iops,
    group_size,
    queue_depth_of,
    read_cache_active,
    rebuild_mbps,
)
from .models import (
    ArrayConfig,
    MODEL_MAX_DRIVES,
    Scenario,
    Validation,
    WRITE_PENALTY,
)

QD_SOURCE = (
    "estimate — the twin's drive model (twinkit/hdd.py, Exos X20 rpm and "
    "outer rate; seek curve and radii estimated), 4 KiB random reads"
)

RAID_MIN = {"1": 2, "5": 3, "6": 4, "10": 4, "adapt": 12}

# Where the ADAPT and read-cache rules were read (DCI-089, DCI-094).
AG = "Dell PowerVault ME5 Series Administrator's Guide"
AG_RAID = "https://www.dell.com/support/manuals/en-us/powervault-me5084/me5_series_ag/raid-levels?guid=guid-9b165030-450e-494c-ab4e-42639880d166&lang=en-us"
AG_SPARES = "https://www.dell.com/support/manuals/en-us/powervault-me5084/me5_series_ag/spares?guid=guid-e84c3178-af97-46c7-9623-877735b0b24d&lang=en-us"
AG_ADAPT = "https://www.dell.com/support/manuals/en-us/powervault-me5084/me5_series_ag/adapt?guid=guid-8e800f7c-0e67-41fa-aaec-cd2cc976b983&lang=en-us"
AG_CACHE = "https://www.dell.com/support/manuals/en-us/powervault-me5084/me5_series_ag/ssd-read-cache?guid=guid-87bfe075-0eeb-4d0c-a30e-0e98249b5ffb&lang=en-us"
AG_CACHE_GROUPS = "https://www.dell.com/support/manuals/en-us/powervault-me5084/me5_series_ag/read-cache-disk-groups?guid=guid-7661132f-8f28-4b15-bc8e-386695f22784&lang=en-us"
H19551 = "https://www.delltechnologies.com/asset/en-ie/products/storage/technical-support/h19551-dell-powervault-me5-series-storage-system-best-practices-wp.pdf"
SRC_ADAPT_MIN = (
    f"{AG}, 'RAID levels' (read 2026-12-10): ADAPT 'Requires minimum of 12 "
    f"disks', '12–128 total'. {AG_RAID}"
)
SRC_ADAPT_16 = (
    "Dell H19551, 'Dell PowerVault ME5 Series Storage System Best Practices', "
    "as quoted in DCI-089 ('16+2 can only be selected with a minimum of 20 "
    "drives'); not re-read for this build (the PDF answered HTTP 403). The "
    f"arithmetic agrees: an 18-chunk stripe plus two drives of spare space. {H19551}"
)
SRC_ADAPT_SPARES = (
    f"{AG}, 'Spares' (read 2026-12-10): 'ADAPT disk groups do not use global "
    f"spares or dynamic spares' ({AG_SPARES}); 'ADAPT': 'Spare disks are not "
    f"used by ADAPT disk groups' ({AG_ADAPT})"
)
SRC_CACHE = (
    f"{AG}, 'SSD read cache' ({AG_CACHE}) and 'Read-cache disk groups' "
    f"({AG_CACHE_GROUPS}), read 2026-12-10"
)


def validate(scenario: Scenario) -> list[Validation]:
    cfg = scenario.config
    wl = scenario.workload
    out: list[Validation] = []
    group_n = group_size(cfg)
    adapt = cfg.raid_level == "adapt"

    # Rule 1 — the enclosure has a fixed number of slots.
    max_drives = MODEL_MAX_DRIVES[cfg.model]
    if cfg.drive_count > max_drives:
        out.append(Validation(
            rule_id="slots", level="error",
            message=(
                f"The {cfg.model} base enclosure holds {max_drives} drives; "
                f"this build asks for {cfg.drive_count}. (Real arrays add "
                "expansion shelves — this sim models one enclosure.)"
            ),
            source="Dell PowerVault ME5000 spec sheet — ME5012 12 × 3.5-inch, "
                   "ME5024 24 × 2.5-inch bays",
        ))
    else:
        out.append(Validation(
            rule_id="slots", level="ok",
            message=f"{cfg.drive_count} drives fit the {cfg.model}'s "
                    f"{max_drives} slots.",
            source="Dell PowerVault ME5000 spec sheet — ME5012 12 × 3.5-inch, "
                   "ME5024 24 × 2.5-inch bays",
        ))

    # Rule 2 — RAID minimum member counts (and evenness for RAID 10).
    if adapt and cfg.spares > 0:
        out.append(Validation(
            rule_id="raid-members", level="error",
            message=(
                "ADAPT disk groups do not use global spares or dynamic "
                "spares: the spare capacity is built into every drive. Set "
                "hot spares to 0."
            ),
            source=SRC_ADAPT_SPARES,
        ))
    elif adapt and group_n < 12:
        out.append(Validation(
            rule_id="raid-members", level="error",
            message=(
                f"ADAPT requires a minimum of 12 disks; this group has "
                f"{group_n}."
            ),
            source=SRC_ADAPT_MIN,
        ))
    elif adapt and cfg.adapt_width == 16 and group_n < 20:
        out.append(Validation(
            rule_id="raid-members", level="error",
            message=(
                "16+2 can only be selected with a minimum of 20 drives; this "
                f"group has {group_n}. Use 8+2, or add drives."
            ),
            source=SRC_ADAPT_16,
        ))
    elif adapt:
        out.append(Validation(
            rule_id="raid-members", level="ok",
            message=(
                f"ADAPT {cfg.adapt_width}+2 over {group_n} drives is legal: "
                "two drives' worth of spare space is spread over all of them."
            ),
            source=SRC_ADAPT_MIN,
        ))
    elif group_n < RAID_MIN[cfg.raid_level]:
        out.append(Validation(
            rule_id="raid-members", level="error",
            message=(
                f"RAID {cfg.raid_level} needs at least "
                f"{RAID_MIN[cfg.raid_level]} members; after "
                f"{cfg.spares} spare(s) this group has {group_n}."
            ),
            source="RAID arithmetic — member minimums",
        ))
    elif cfg.raid_level in ("1", "10") and group_n % 2 != 0:
        out.append(Validation(
            rule_id="raid-members", level="error",
            message=(
                f"Mirrored RAID {cfg.raid_level} needs an even member "
                f"count; this group has {group_n}. Add a drive or make "
                "one a spare."
            ),
            source="RAID arithmetic — mirrors come in pairs",
        ))
    elif cfg.raid_level == "1" and group_n > 2:
        out.append(Validation(
            rule_id="raid-members", level="error",
            message=(
                f"RAID 1 is a single mirrored pair; {group_n} members "
                "wants RAID 10."
            ),
            source="RAID arithmetic",
        ))
    else:
        out.append(Validation(
            rule_id="raid-members", level="ok",
            message=f"RAID {cfg.raid_level} group of {group_n} is legal.",
            source="RAID arithmetic — member minimums",
        ))

    # Rule 2b — the drive catalog. The sim lets any size ride any drive
    # type (the rebuild arithmetic is the lesson), but says so when the
    # combination is not one Dell sells.
    catalog_note = None
    if cfg.drive_type == "hdd-10k" and cfg.drive_tb > 2:
        catalog_note = (
            f"Dell's ME5 10k SAS drives top out at 2.4 TB; a {cfg.drive_tb} "
            "TB 10k spindle is illustrative, not a part you can order."
        )
    elif cfg.drive_type == "hdd-7.2k" and cfg.model == "ME5024":
        catalog_note = (
            "Dell lists 7.2k NL-SAS for the ME5 as 3.5-inch drives (4–22 "
            "TB); the ME5024's 24 bays are 2.5-inch, so this build is "
            "illustrative. The ME5012 is the 3.5-inch enclosure."
        )
    elif cfg.drive_type == "ssd" and cfg.drive_tb > 8:
        catalog_note = (
            f"Dell's ME5 SSDs top out at 7.68 TB; a {cfg.drive_tb} TB SSD "
            "is illustrative, not a part you can order."
        )
    if catalog_note:
        out.append(Validation(
            rule_id="drive-catalog", level="warning",
            message=catalog_note,
            source="Dell PowerVault ME5000 spec sheet — storage media list",
        ))

    # Rule 3 — big drives on single-parity RAID: the rebuild-window rule.
    if cfg.raid_level == "5" and cfg.drive_tb >= 8:
        hours = cfg.drive_tb * 1000.0 / (rebuild_mbps(cfg.drive_type) * 3.6)
        out.append(Validation(
            rule_id="rebuild-window", level="warning",
            message=(
                f"RAID 5 with {cfg.drive_tb} TB drives: a rebuild takes "
                f"roughly {hours:.0f} hours at best, and the whole window "
                "is one failure from data loss. This is why RAID 6 "
                "replaced RAID 5 as drives grew — run the rebuild "
                "scenario and watch the risk gauge."
            ),
            source="estimate — rebuild rate constant; the window "
                   "arithmetic is exact given it",
        ))

    # Rule 4 — no hot spare on a parity group.
    if cfg.spares == 0 and cfg.raid_level in ("5", "6"):
        out.append(Validation(
            rule_id="spare", level="warning",
            message=(
                "No hot spare: after a failure the group stays degraded "
                "until a human swaps a drive — the rebuild window becomes "
                "the time to notice plus the drive to arrive plus the "
                "rebuild itself."
            ),
            source="sizing practice — spares buy back the human hours",
        ))

    # Rule 4b — the SSD read cache (DCI-094).
    if cfg.read_cache_tb > 0:
        cache_rules: list[tuple[str, str, str]] = []
        if cfg.drive_type == "ssd":
            cache_rules.append((
                "read-cache-flash",
                "error",
                "If a virtual pool contains a flash tier, then read-cache is "
                "not allowed. This pool is SSD, so the cache is left out.",
            ))
        if cfg.read_cache_tb > 4:
            cache_rules.append((
                "read-cache-size",
                "error",
                "Each read-cache disk group has a maximum usable capacity of "
                f"4TB; this build asks for {cfg.read_cache_tb:g} TB.",
            ))
        if cfg.read_cache_groups > 1:
            cache_rules.append((
                "read-cache-groups",
                "error",
                "Only a single read-cache disk group may exist within a pool; "
                f"this build asks for {cfg.read_cache_groups}.",
            ))
        if cfg.drive_count + cfg.read_cache_ssds > max_drives:
            cache_rules.append((
                "read-cache-slots",
                "error",
                f"The read cache's {cfg.read_cache_ssds} SSD"
                f"{'s' if cfg.read_cache_ssds > 1 else ''} need free slots: "
                f"{cfg.drive_count} of the {cfg.model}'s {max_drives} are "
                "already drives. Use fewer drives.",
            ))
        if not cache_rules:
            cache_rules.append((
                "read-cache",
                "ok",
                f"A {cfg.read_cache_tb:g} TB read cache on {cfg.read_cache_ssds} "
                f"SSD{'s' if cfg.read_cache_ssds > 1 else ''} "
                f"({'RAID 0' if cfg.read_cache_ssds > 1 else 'NRAID'}): it "
                "holds copies of hot pages, adds no capacity, and empties on "
                "a controller failover.",
            ))
        for rule_id, level, message in cache_rules:
            out.append(Validation(
                rule_id=rule_id, level=level, message=message,
                source=SRC_CACHE,
            ))

    # Rule 5 — single controller.
    if cfg.controllers == 1:
        out.append(Validation(
            rule_id="controller", level="warning",
            message=(
                "Single controller: no failover partner, and write cache "
                "runs write-through (nowhere to mirror it). One fault "
                "takes the array offline — the sim will demonstrate."
            ),
            source="Dell ME5000 spec sheet — 2U models support single or dual "
                   "controllers; dual is what buys failover",
        ))

    # Rule 6 — offered load vs what the build can carry (warn, don't
    # block; the simulator shows the saturation).
    per_drive = drive_iops(cfg.drive_type)
    qd = queue_depth_of(cfg)
    if qd is not None:
        per_drive = queuedepth.ceiling_iops(qd)
    wp = WRITE_PENALTY[cfg.raid_level]
    budget = max(group_n, 0) * per_drive
    rf = wl.read_pct / 100.0
    # A warm read cache answers its share of reads without a drive (DCI-094).
    hit = 0.0
    if read_cache_active(cfg):
        rc = ReadCache(cfg)
        hit = rc.hit(rc.cap_pages)
    cost_per_iop = rf * (1.0 - hit) + (1.0 - rf) * wp
    capable_kiops = min(
        budget / cost_per_iop / 1000.0 if cost_per_iop else 0.0,
        cfg.controllers * C("ctrl_cap_kiops"),
    )
    if wl.offered_kiops > capable_kiops * 1.02:
        out.append(Validation(
            rule_id="headroom", level="warning",
            message=(
                f"Offered {wl.offered_kiops:g} kIOPS exceeds the ~"
                f"{capable_kiops:.1f} kIOPS this build can serve at a "
                f"{wl.read_pct}/{100 - wl.read_pct} mix (write penalty "
                f"×{wp}). The array will saturate and latency will climb "
                "the queue curve — watch it happen."
            ),
            source="drive-IOPS budget ÷ RAID write penalty — arithmetic "
                   "over estimated drive constants",
        ))
    else:
        out.append(Validation(
            rule_id="headroom", level="ok",
            message=(
                f"Offered load fits: ~{capable_kiops:.1f} kIOPS available "
                f"at this mix, {wl.offered_kiops:g} asked."
            ),
            source="drive-IOPS budget ÷ RAID write penalty",
        ))

    # Rule 7 (DCI-278) — a queue depth has a drive model behind it only on
    # 7.2k drives. Reported only when a depth is set, so every earlier
    # scenario's validation list is unchanged.
    if cfg.queue_depth is not None:
        if qd is None:
            out.append(Validation(
                rule_id="queue-depth", level="warning",
                message=(
                    f"Queue depth {cfg.queue_depth} is ignored: the twin's "
                    "drive model is a 7.2k drive, and this build uses "
                    f"{cfg.drive_type}. The pinned drive constants apply."
                ),
                source=QD_SOURCE,
            ))
        else:
            out.append(Validation(
                rule_id="queue-depth", level="ok",
                message=(
                    f"Queue depth {qd}: each drive serves up to "
                    f"{queuedepth.ceiling_iops(qd):.1f} small random IOPS "
                    f"(the pinned figure is {C('hdd_72k_iops'):g}) and one "
                    f"I/O alone takes {queuedepth.unloaded_ms(qd):.2f} ms "
                    f"(pinned: {C('hdd_72k_latency_ms'):g} ms)."
                ),
                source=QD_SOURCE,
            ))

    return out
