"""Every model constant in one place, each with units and a source.

``source`` is honest per the repo's no-invented-specs rule: values taken
from published documentation or plain arithmetic say so; everything else
says ``estimate`` and the UI badges readouts that derive from estimates.
The ME5-specific figures were checked against public sources in
2026-09: enclosure drive counts match Dell's ME5000 spec sheet; the 640K
IOPS ceiling is Dell's launch claim (trade press), not a spec-sheet line,
and the per-controller halving is a modeling choice — so it stays
estimated.
"""

from __future__ import annotations

from .models import Constant

CONSTANTS: dict[str, Constant] = {
    # --- Drive mechanics ---------------------------------------------------
    "hdd_72k_iops": Constant(
        value=80, unit="IOPS/drive",
        source="estimate — classic small-random figure for 7.2k NL-SAS",
        estimated=True,
        blurb="Small-random IOPS one 7.2k HDD sustains: seek + half a "
              "rotation bounds it near 80, and no firmware changes that.",
    ),
    "hdd_10k_iops": Constant(
        value=170, unit="IOPS/drive",
        source="estimate — classic small-random figure for 10k SAS",
        estimated=True,
        blurb="Small-random IOPS one 10k HDD sustains (~150–200 range).",
    ),
    "ssd_iops": Constant(
        value=20000, unit="IOPS/drive",
        source="estimate — conservative sustained mixed-I/O figure for "
               "enterprise SAS SSDs (spec-sheet peaks run far higher)",
        estimated=True,
        blurb="Small-random IOPS one SAS SSD sustains — two orders of "
              "magnitude over any spindle, which is the whole story.",
    ),
    "hdd_latency_ms": Constant(
        value=6.0, unit="ms",
        source="estimate — seek + rotational latency, 10k class",
        estimated=True,
        blurb="Unloaded service time of one HDD I/O.",
    ),
    "hdd_72k_latency_ms": Constant(
        value=10.0, unit="ms",
        source="estimate — seek + rotational latency, 7.2k class",
        estimated=True,
        blurb="Unloaded service time of one 7.2k HDD I/O.",
    ),
    "ssd_latency_ms": Constant(
        value=0.25, unit="ms",
        source="estimate — SAS SSD read service time",
        estimated=True,
        blurb="Unloaded service time of one SSD I/O — no seek to wait for.",
    ),
    # --- Rebuild -----------------------------------------------------------
    "hdd_rebuild_mbps": Constant(
        value=50, unit="MB/s",
        source="estimate — effective RAID rebuild rate onto one spindle "
               "under light host load; the reason 20 TB rebuilds take days",
        estimated=True,
        blurb="Effective rebuild rate to a spare HDD. Sequential-write "
              "spec sheets say ~200 MB/s; real rebuilds share the group "
              "with host I/O and verify as they go.",
    ),
    "ssd_rebuild_mbps": Constant(
        value=200, unit="MB/s",
        source="estimate — SSD rebuild is bounded by group read + verify, "
               "not the target's write speed",
        estimated=True,
        blurb="Effective rebuild rate to a spare SSD.",
    ),
    "rebuild_reserve_frac": Constant(
        value=0.2, unit="fraction of disk budget",
        source="estimate — arrays reserve a slice of I/O for rebuild so "
               "it finishes at all under load",
        estimated=True,
        blurb="Share of the group's disk-I/O budget the rebuild takes "
              "while active; the hosts feel it as lost headroom.",
    ),
    "rebuild_load_derate": Constant(
        value=0.5, unit="fraction at 100% host util",
        source="estimate", estimated=True,
        blurb="How much host load slows the rebuild: rate × (1 − derate × "
              "utilization). Busy arrays rebuild slower — the window grows "
              "exactly when the risk is highest.",
    ),
    # --- Degraded operation --------------------------------------------------
    "degraded_read_cost": Constant(
        value=2.0, unit="disk I/Os per host read",
        source="estimate — averaged reconstruct-on-read cost with one "
               "member missing (reads that hit the dead drive must read "
               "the whole stripe)",
        estimated=True,
        blurb="Average disk I/Os one host read costs while a parity group "
              "runs degraded.",
    ),
    "degraded_latency_ms": Constant(
        value=2.0, unit="ms",
        source="estimate", estimated=True,
        blurb="Added service latency while degraded (reconstruct math and "
              "extra queueing).",
    ),
    # --- Controllers ---------------------------------------------------------
    "ctrl_cap_kiops": Constant(
        value=320, unit="kIOPS/controller",
        source="Dell's launch claim of up to 640K IOPS per array (vendor "
               "claim, reported by TechTarget 2022-02-25: "
               "https://www.techtarget.com/searchstorage/news/252513889/"
               "Performance-capacity-tick-up-with-Dell-PowerVault-ME5) — "
               "halved per controller as a modeling choice; the ME5000 "
               "spec sheet itself lists throughput (12 GB/s read, 10 GB/s "
               "write), not IOPS",
        estimated=True,
        blurb="Front-end ceiling of one controller. Spindles never reach "
              "it; a shelf of SSDs does — which is the teaching point.",
    ),
    "ctrl_overhead_ms": Constant(
        value=0.2, unit="ms",
        source="estimate", estimated=True,
        blurb="Controller pass-through latency (cache lookup, protocol).",
    ),
    "failover_latency_ms": Constant(
        value=0.5, unit="ms",
        source="estimate", estimated=True,
        blurb="Added latency while one controller carries both ports' "
              "traffic after a failover.",
    ),
    # --- Write cache (TI-141) --------------------------------------------------
    "cache_ack_ms": Constant(
        value=0.3, unit="ms",
        source="estimate: Dell publishes no write acknowledgement time for "
               "the ME5",
        estimated=True,
        blurb="How long a write-back write waits: into one controller's "
              "cache, copied to the partner's, answered. No drive is involved.",
    ),
    "write_cache_gb": Constant(
        value=8, unit="GB",
        source="estimate: the room this model gives not-yet-written data; "
               "no Dell figure for the ME5's write-cache share was read",
        estimated=True,
        blurb="How much written data the controllers can hold before it must "
              "reach the drives. When it is full, writes wait for the drives.",
    ),
    "write_rounds_parity": Constant(
        value=2, unit="drive service times per host write",
        source="estimate: a RAID 5, 6 or ADAPT small write reads old data and "
               "parity, then writes the new, one round after the other",
        estimated=True,
        blurb="Rounds of drive work a write-through write waits for on a "
              "parity level: read, then write.",
    ),
    "write_rounds_mirror": Constant(
        value=1, unit="drive service times per host write",
        source="estimate: both mirror copies are written at the same time",
        estimated=True,
        blurb="Rounds of drive work a write-through write waits for on a "
              "mirror: both copies at once.",
    ),
    # --- Queueing ------------------------------------------------------------
    "util_knee_cap": Constant(
        value=0.95, unit="fraction",
        source="M/M/1-style queueing shape — modeling choice",
        estimated=True,
        blurb="Utilization cap in the latency law latency = service ÷ "
              "(1 − util): past the knee, queues, not drives, set latency.",
    ),
    "latency_cap_ms": Constant(
        value=500, unit="ms",
        source="modeling choice — hosts time out long before this",
        estimated=True,
        blurb="Ceiling on reported latency, where the model stops "
              "pretending precision.",
    ),
    # --- Risk gauge ------------------------------------------------------------
    "risk_per_hour": Constant(
        value=0.8, unit="index points/hour",
        source="estimate — illustrative exposure index, not a probability",
        estimated=True,
        blurb="Exposure-index points per hour of remaining rebuild window, "
              "scaled by the RAID level's exposure factor.",
    ),
    # --- Durability model (twinkit/durability.py, MODEL.md) ---------------------------
    "hdd_afr_pct": Constant(
        value=1.57, unit="% of drives per year",
        source="Backblaze Drive Stats for 2024, all drive models, 298,954 "
               "drives: https://www.backblaze.com/blog/backblaze-drive-stats-for-2024/ "
               "(a measured fleet figure for nearline drives in Backblaze's "
               "pods; applying it to an ME5's SAS drives is this model's "
               "choice, so it is carried as an estimate. Seagate's Exos X20 "
               "datasheet rates 0.35%.)",
        estimated=True,
        blurb="Share of spinning drives that fail in a year. Measured fleets "
              "run several times above datasheet ratings, so the model uses "
              "a measured figure.",
    ),
    "ssd_afr_pct": Constant(
        value=0.90, unit="% of drives per year",
        source="Backblaze SSD Edition, 2023 mid-year review, lifetime AFR of "
               "3,144 SSDs: https://www.backblaze.com/blog/ssd-edition-2023-mid-year-drive-stats-review/ "
               "(boot drives in a small fleet, not enterprise SAS SSDs under "
               "array load, so an estimate here)",
        estimated=True,
        blurb="Share of SSDs that fail in a year.",
    ),
    "hdd_ure_bits": Constant(
        value=1e15, unit="bits read per unrecoverable sector",
        source="Seagate Exos X20 datasheet, 'Nonrecoverable Read Errors per "
               "Bits Read: 1 sector per 10E15': https://www.seagate.com/content/dam/seagate/migrated-assets/www-content/datasheets/pdfs/exos-x20-channel-DS2080-2111US-en_US.pdf "
               "(a guaranteed ceiling, not a measured rate; using it as an "
               "estimate of the rate is pessimistic)",
        estimated=True,
        blurb="How many bits a spinning drive reads, at worst, per sector "
              "it cannot read back. A rebuild with no redundancy left has "
              "to read every surviving bit without meeting one.",
    ),
    "ssd_ure_bits": Constant(
        value=1e17, unit="bits read per unrecoverable sector",
        source="estimate: the figure enterprise SSD datasheets commonly "
               "print; no datasheet was read for this value",
        estimated=True,
        blurb="The same ceiling for an enterprise SSD, a hundred times "
              "better than a spinning drive's.",
    ),
    "replacement_delay_h": Constant(
        value=24, unit="hours",
        source="estimate: a next-day part and someone to fit it",
        estimated=True,
        blurb="With no hot spare, how long a failed drive waits for its "
              "replacement before the rebuild can start.",
    ),
    "correlated_failure_factor": Constant(
        value=2.0, unit="multiple of the failure rate",
        source="estimate anchored to Schroeder and Gibson, FAST '07, who "
               "found two replacements within 10 hours about twice as likely "
               "in field data as independent failures predict (four times "
               "within one hour): https://www.usenix.org/legacy/event/fast07/tech/schroeder/schroeder_html/index.html "
               "(cluster-wide data, not a per-group measurement)",
        estimated=True,
        blurb="How much likelier a drive is to fail while the group is "
              "already rebuilding, for the model's correlated figure.",
    ),
    # --- SSD read cache (DCI-094) ------------------------------------------------
    "cache_page_mib": Constant(
        value=4, unit="MiB",
        source="estimate of the caching unit, from Dell KB 000202221, 'PowerVault ME5, ME52: Degradation of "
               "Sequential Write Performance Warning Message When Creating a "
               "Disk Group': 'The controllers allocate virtual volume storage "
               "in 4-MiB pages' "
               "(https://www.dell.com/support/kbdoc/en-gq/000202221/powervault-me5-degradation-of-sequential-write-performance-warning-message-when-creating-a-disk-group). "
               "That the read cache promotes whole virtual pages is this "
               "model's reading; Dell's read-cache pages say only 'hot pages'.",
        estimated=True,
        blurb="The unit the read cache copies: one virtual page. Dell states "
              "the page size; it does not state that the cache works in it.",
    ),
    "read_cache_max_tb": Constant(
        value=4, unit="TB",
        source="Dell PowerVault ME5 Series Administrator's Guide, 'SSD read "
               "cache' (read 2026-12-10): each read-cache disk group has 'a "
               "maximum usable capacity of 4TB'",
        estimated=False,
        blurb="The largest read cache one pool may have.",
    ),
    "cache_promote_mbps": Constant(
        value=200, unit="MB/s",
        source="illustrative estimate: Dell publishes no promotion rule or rate for "
               "the ME5 read cache. A cache that promoted every miss as a "
               "4 MiB page would write GB/s into two SSDs, so a real one must "
               "admit selectively or rate-limit; this budget stands for that.",
        estimated=True,
        blurb="How fast the cache can copy hot pages onto its SSDs. It sets "
              "how long the cache takes to warm up again after a failover.",
    ),
}

# Second-failure exposure factor by RAID level while one drive is out.
# RAID 6 still has parity in hand; the others are one failure from loss.
# Illustrative weighting, not a probability model.
RISK_FACTOR: dict[str, float] = {
    "5": 1.0, "1": 0.5, "10": 0.5, "6": 0.15,
    # ADAPT is dual parity: priced like RAID 6 (DCI-089).
    "adapt": 0.15,
}
RISK_FACTOR_SOURCE = "estimate — illustrative exposure weights"


def value(name: str) -> float:
    """Shorthand the engine uses; keeps call sites terse."""
    return CONSTANTS[name].value
