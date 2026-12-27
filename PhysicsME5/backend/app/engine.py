"""Pure physics engine for the PowerVault ME5 storage simulator.

``simulate(scenario)`` returns the deterministic timestepped trace of the
configured array under the given host load and timed events — the causal
chain this sim exists to teach: drives set the I/O budget, RAID sets the
write tax, controllers set the ceiling, and a failure turns time into
risk. Same purity rule as every twin: no FastAPI, no IO, no timers, no
randomness — the frontend owns the playback clock.

Two identities hold by construction and are asserted in the tests, in the
house style (Alienware's energy identity, IR7000's heat balance):

* **IOPS balance, every tick**: backend disk I/O equals served reads ×
  read cost + served writes × write penalty. The RAID write penalty is
  therefore an asserted fact of the ledger, not a label on a chart.
* **Capacity arithmetic**: raw = usable + protection overhead + spares,
  exactly, for every configuration — the raw→usable→effective identity
  the build plan names.

Time: one tick is ``tick_minutes`` sim-minutes, because storage time is
long — a 20 TB spindle rebuild is measured in days, and the simulator has
to be able to show you all of it.

Deliberate simplifications, stated honestly: one disk group (plus global
spares), averaged reconstruct-on-read cost, an M/M/1-shaped latency knee,
a write cache that is one dirty level with no coalescing (TI-141: two
controllers acknowledge writes from mirrored cache until it fills, one
controller writes through; disk I/Os are the same either way) (the SSD
read cache of DCI-094 is ``readcache.py``: Che's approximation over a Zipf
read popularity, opt-in by ``read_cache_tb``), and
RAID 10's second failure always hits the degraded mirror — the unlucky
case, so the lesson is the guarantee, not the coin flip. The risk gauge
is a unitless 0–100 index (hours of exposure × a weight for the
tolerance left), not a probability.
"""

from __future__ import annotations

from . import queuedepth
from .constants import RISK_FACTOR, value as C
from twinkit.durability import group_durability, loss_probability
from .readcache import (
    MIB,
    Bucket,
    che_hit_ratio,
    fill_seconds,
    pages_in,
    warm_cache_pages,
    zipf_buckets,
)
from .models import (
    ADAPT_SPARE_DRIVES,
    AdaptSummary,
    ArrayConfig,
    Durability,
    DurabilityOption,
    FAILURE_TOLERANCE,
    LogEntry,
    ReadCachePoint,
    ReadCacheSummary,
    Scenario,
    SimState,
    Summary,
    WRITE_PENALTY,
    Workload,
)

# Drawn enclosure: 24 slots + 2 controllers + 2 PSUs + 2 cache modules.
SLOT_COUNT = 24


def drive_iops(drive_type: str) -> float:
    return {
        "hdd-7.2k": C("hdd_72k_iops"),
        "hdd-10k": C("hdd_10k_iops"),
        "ssd": C("ssd_iops"),
    }[drive_type]


def drive_latency_ms(drive_type: str) -> float:
    return {
        "hdd-7.2k": C("hdd_72k_latency_ms"),
        "hdd-10k": C("hdd_latency_ms"),
        "ssd": C("ssd_latency_ms"),
    }[drive_type]


def queue_depth_of(cfg: ArrayConfig) -> int | None:
    """The queue depth the engine applies: only a 7.2k array has a drive
    model behind it (``app/queuedepth.py``)."""
    if cfg.queue_depth is None or cfg.drive_type != "hdd-7.2k":
        return None
    return cfg.queue_depth


def rebuild_mbps(drive_type: str) -> float:
    return C("ssd_rebuild_mbps") if drive_type == "ssd" else C("hdd_rebuild_mbps")


def is_adapt(cfg: ArrayConfig) -> bool:
    return cfg.raid_level == "adapt"


def group_size(cfg: ArrayConfig) -> int:
    """Drives in the protection group. ADAPT has no designated spares (Dell:
    "ADAPT disk groups do not use global spares or dynamic spares"), so every
    populated slot is a member; a stray ``spares`` value is a validation
    error and the engine ignores it."""
    return cfg.drive_count if is_adapt(cfg) else cfg.drive_count - cfg.spares


def adapt_rate_mbps(drive_type: str, survivors: int, width: int) -> float:
    """ADAPT's unloaded rebuild rate for the whole group, in MB/s (DCI-089).

    The rebuild constant is read as what one drive gives a rebuild. A
    traditional rebuild is bound by the one spare taking every write, so its
    rate is that constant. In ADAPT each lost chunk costs k reads and one
    write (k + 1 chunk I/Os), spread over every surviving drive:
    R = survivors × b ÷ (k + 1)."""
    return survivors * rebuild_mbps(drive_type) / (width + 1)


def rebuild_gb(cfg: ArrayConfig) -> float:
    """What one rebuild reconstructs: the allocated share of one drive
    (quick rebuild). A full pool, the default, is the whole drive."""
    return cfg.drive_tb * 1000.0 * (cfg.allocated_pct / 100.0)


def unloaded_rebuild_hours(cfg: ArrayConfig, survivors: int | None = None) -> float:
    """The rebuild window with no host load, in hours."""
    if is_adapt(cfg):
        n = group_size(cfg) - 1 if survivors is None else survivors
        rate = adapt_rate_mbps(cfg.drive_type, n, cfg.adapt_width)
    else:
        rate = rebuild_mbps(cfg.drive_type)
    return rebuild_gb(cfg) / (rate * 3.6)


def adapt_summary(cfg: ArrayConfig) -> AdaptSummary | None:
    if not is_adapt(cfg):
        return None
    survivors = group_size(cfg) - 1
    window = unloaded_rebuild_hours(cfg)
    traditional = rebuild_gb(cfg) / (rebuild_mbps(cfg.drive_type) * 3.6)
    return AdaptSummary(
        width=cfg.adapt_width,
        survivors=survivors,
        per_drive_mbps=rebuild_mbps(cfg.drive_type),
        rate_mbps=round(adapt_rate_mbps(cfg.drive_type, survivors, cfg.adapt_width), 2),
        allocated_pct=cfg.allocated_pct,
        window_hours=round(window, 2),
        traditional_hours=round(traditional, 2),
        speedup=round(traditional / window, 3) if window > 0 else 0.0,
    )


def capacity_ledger(cfg: ArrayConfig) -> tuple[float, float, float, float]:
    """(raw, usable, overhead, spare) in TB — exact, no rounding drift.

    The identity raw == usable + overhead + spare is asserted per tick in
    the tests; keep this function the only place the arithmetic lives.

    ADAPT (DCI-089): spare capacity is two drives' worth spread over every
    drive, and the rest stores k data chunks per k + 2:
    usable = (n·C − 2C) · k ÷ (k + 2).
    """
    raw = float(cfg.drive_count * cfg.drive_tb)
    if is_adapt(cfg):
        spare = float(ADAPT_SPARE_DRIVES * cfg.drive_tb)
        k = cfg.adapt_width
        usable = max(0.0, raw - spare) * k / (k + 2)
        overhead = raw - spare - usable
        return raw, usable, overhead, spare
    spare = float(cfg.spares * cfg.drive_tb)
    group_n = cfg.drive_count - cfg.spares
    if cfg.raid_level in ("1", "10"):
        usable = (group_n // 2) * float(cfg.drive_tb)
    elif cfg.raid_level == "5":
        usable = max(0, group_n - 1) * float(cfg.drive_tb)
    else:  # "6"
        usable = max(0, group_n - 2) * float(cfg.drive_tb)
    overhead = raw - spare - usable
    return raw, usable, overhead, spare


def durability_of(cfg: ArrayConfig) -> Durability | None:
    """The durability read-out for a build: MTTDL and the odds of data loss.

    The inputs are the constants table's failure rate and unreadable-sector
    ceiling for the drive type, and the repair time this engine already
    uses: one drive's capacity at the unloaded rebuild rate, plus the wait
    for a replacement when the build has no hot spare. The arithmetic is
    ``twinkit/durability.py``; the derivation and its limits are ``MODEL.md``.
    """
    ssd = cfg.drive_type == "ssd"
    afr_pct = C("ssd_afr_pct") if ssd else C("hdd_afr_pct")
    bits = C("ssd_ure_bits") if ssd else C("hdd_ure_bits")
    rebuild_h = rebuild_gb(cfg) / (rebuild_mbps(cfg.drive_type) * 3.6)
    waits = cfg.spares == 0
    repair_h = rebuild_h + (C("replacement_delay_h") if waits else 0.0)
    members = group_size(cfg)
    stress = C("correlated_failure_factor")

    def solve(level: str) -> dict[str, float | str] | None:
        if level == "adapt":
            # ADAPT tolerates two failures per stripe: the RAID 6 chain over
            # the whole group, with ADAPT's repair time and no wait for a
            # drive (spare space is already there). Scattered stripes mean a
            # second failure leaves only some stripes critical, and Dell's
            # guide says those are rebuilt first; the chain leaves that out,
            # which is the conservative side (MODEL.md).
            return group_durability(
                raid_level="6", members=members, drive_tb=float(cfg.drive_tb),
                afr=afr_pct / 100.0, bits_per_error=bits,
                repair_hours=unloaded_rebuild_hours(cfg), stress=stress,
            )
        return group_durability(
            raid_level=level, members=members, drive_tb=float(cfg.drive_tb),
            afr=afr_pct / 100.0, bits_per_error=bits, repair_hours=repair_h,
            stress=stress,
        )

    own = solve(cfg.raid_level)
    if own is None:
        return None
    own_repair_h = unloaded_rebuild_hours(cfg) if is_adapt(cfg) else repair_h
    mttdl = float(own["mttdl_years"])
    clean = float(own["mttdl_years_no_ure"])
    n_read = int(own["drives_read"])
    if own["dominant"] == "ure":
        words = (
            f"a rebuild with no redundancy left reads {n_read} "
            f"drive{'s' if n_read != 1 else ''} end to end and meets a "
            "sector it cannot read"
        )
    else:
        words = "one more drive fails before the rebuild finishes"
    options: list[DurabilityOption] = []
    levels = ("5", "6", "10", "adapt") if is_adapt(cfg) else ("5", "6", "10")
    for level in levels:
        other = own if level == cfg.raid_level else solve(level)
        if other is None:
            continue
        _, usable, _, _ = capacity_ledger(cfg.model_copy(update={"raid_level": level}))
        options.append(DurabilityOption(
            raid_level=level,
            usable_tb=usable,
            mttdl_years=float(other["mttdl_years"]),
            mttdl_years_no_ure=float(other["mttdl_years_no_ure"]),
            p_loss_5y=loss_probability(5.0, float(other["mttdl_years"])),
        ))
    return Durability(
        raid_level=cfg.raid_level,
        members=members,
        afr_pct=afr_pct,
        bits_per_error=bits,
        repair_hours=own_repair_h,
        waits_for_drive=waits and not is_adapt(cfg),
        drives_read=n_read,
        p_ure_per_rebuild=float(own["p_ure_per_rebuild"]),
        mttdl_years=mttdl,
        mttdl_years_no_ure=clean,
        mttdl_years_correlated=float(own["mttdl_years_correlated"]),
        correlated_factor=stress,
        p_loss_1y=loss_probability(1.0, mttdl),
        p_loss_5y=loss_probability(5.0, mttdl),
        p_loss_1y_no_ure=loss_probability(1.0, clean),
        p_loss_5y_no_ure=loss_probability(5.0, clean),
        ure_share=float(own["ure_share"]),
        dominant=str(own["dominant"]),
        dominant_text=words,
        alternatives=options,
    )


def mirror_partner(position: int) -> int:
    """The group position that mirrors ``position`` in RAID 1 and RAID 10.

    Members are paired in position order: 0 with 1, 2 with 3, and so on. A
    group is built with position i in slot i, so at build time that is slot
    order; a spare that rebuilds a lost member takes over its position and so
    inherits its partner. This pairing is a modelling convention. Dell does
    not publish the ME5's RAID 10 layout at this level, and nothing here
    should be read as that layout.
    """
    return position ^ 1


def rebuild_read_set(
    raid_level: str, members: list[int], missing: list[int], position: int,
) -> list[int]:
    """Slots a rebuild of ``position`` reads, in slot order.

    ``members[p]`` is the slot holding group position ``p``; ``missing`` lists
    the positions whose data is on no drive (the one being rebuilt included).

    * RAID 5 and 6 recompute the lost member from parity, which takes one
      block from every surviving member of the stripe: the whole group reads.
    * RAID 1 and 10 copy the lost member from its mirror: one drive reads.
    * ADAPT (DCI-089) reads the k surviving chunks of each lost stripe, and
      the stripes are scattered over the whole group, so every survivor
      reads; it writes into spare space on every survivor too.

    An empty answer would mean nothing is left to rebuild from, which is the
    data-loss state; the engine takes the array offline before it gets there.
    """
    gone = set(missing) | {position}
    if raid_level in ("5", "6", "adapt"):
        return sorted(members[p] for p in range(len(members)) if p not in gone)
    partner = mirror_partner(position)
    if partner >= len(members) or partner in gone:
        return []
    return [members[partner]]


def write_cache_step(
    dirty_bytes: float, capacity_bytes: float, net_bytes_per_s: float,
    seconds: float,
) -> tuple[float, float]:
    """One tick of the write cache's dirty level (TI-141).

    ``net_bytes_per_s`` is host writes arriving minus what the drives can
    absorb. Returns the level at the end of the tick and the share of the
    tick for which the cache was full, which is the share of writes that had
    to wait for the drives."""
    if net_bytes_per_s < 0:
        return max(0.0, dirty_bytes + net_bytes_per_s * seconds), 0.0
    if net_bytes_per_s == 0:
        return dirty_bytes, 1.0 if dirty_bytes >= capacity_bytes else 0.0
    added = net_bytes_per_s * seconds
    over = dirty_bytes + added - capacity_bytes
    if over <= 0:
        return dirty_bytes + added, 0.0
    return capacity_bytes, min(1.0, over / added)


def write_rounds(raid_level: str) -> float:
    """Drive service times one write-through write waits for."""
    mirrored = raid_level in ("1", "10")
    return C("write_rounds_mirror" if mirrored else "write_rounds_parity")


def read_cache_active(cfg: ArrayConfig) -> bool:
    """The engine models a read cache whenever one is asked for on a spinning
    pool. Dell does not allow one beside a flash tier, so an SSD pool's
    request is a validation error and the engine leaves the cache out."""
    return cfg.read_cache_tb > 0 and cfg.drive_type != "ssd"


# Where the hit-ratio curve is drawn, as shares of Dell's 4 TB cap (the last
# point is the cap itself).
CACHE_CURVE_SHARES = (0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0)


class ReadCache:
    """The SSD read cache of one build (DCI-094): its pages, the hot
    volume's popularity, and Che's hit ratio at any warmth.

    Hit ratios are memoised by page count, so a warm-up costs one solve per
    tick and a warm cache one solve in all."""

    def __init__(self, cfg: ArrayConfig) -> None:
        self.cfg = cfg
        self.page_mib = C("cache_page_mib")
        self.page_bytes = self.page_mib * MIB
        self.budget_bps = C("cache_promote_mbps") * 1e6
        self.hot_pages = max(1, pages_in(cfg.hot_volume_tb, self.page_mib))
        self.buckets: list[Bucket] = zipf_buckets(self.hot_pages, cfg.read_skew_alpha)
        self.cap_pages = float(min(
            self.hot_pages, max(1, pages_in(cfg.read_cache_tb, self.page_mib)),
        ))
        self._memo: dict[int, float] = {}

    def hit(self, pages: float) -> float:
        key = int(pages)
        if key not in self._memo:
            self._memo[key] = che_hit_ratio(self.buckets, key)[0]
        return self._memo[key]

    def summary(self) -> ReadCacheSummary:
        cap_tb = C("read_cache_max_tb")
        curve = [
            ReadCachePoint(
                cache_tb=round(share * cap_tb, 2),
                hit_ratio=round(self.hit(min(
                    self.hot_pages, pages_in(share * cap_tb, self.page_mib),
                )), 4),
            )
            for share in CACHE_CURVE_SHARES
        ]
        return ReadCacheSummary(
            cache_tb=self.cfg.read_cache_tb,
            alpha=self.cfg.read_skew_alpha,
            hot_volume_tb=self.cfg.hot_volume_tb,
            pages=int(self.cap_pages),
            hot_pages=self.hot_pages,
            hit_ratio=round(self.hit(self.cap_pages), 4),
            fill_hours=round(fill_seconds(
                self.cap_pages, self.budget_bps, self.page_bytes,
            ) / 3600.0, 2),
            page_mib=self.page_mib,
            promote_mbps=C("cache_promote_mbps"),
            curve=curve,
        )


def simulate(scenario: Scenario) -> tuple[list[SimState], list[LogEntry], Summary]:
    cfg = scenario.config
    wl: Workload = scenario.workload.model_copy()
    events = sorted(scenario.events, key=lambda e: e.at_min)

    per_drive = drive_iops(cfg.drive_type)
    base_lat = drive_latency_ms(cfg.drive_type)
    # Queue depth (DCI-278): a 7.2k array with a depth set reads its drive
    # ceiling and its time at the drive from the drive model. Unset, nothing
    # below changes.
    qd = queue_depth_of(cfg)
    if qd is not None:
        per_drive = queuedepth.ceiling_iops(qd)
        base_lat = queuedepth.unloaded_ms(qd)
    wp = WRITE_PENALTY[cfg.raid_level]
    tolerance = FAILURE_TOLERANCE[cfg.raid_level]
    adapt = is_adapt(cfg)
    group_n = group_size(cfg)
    raw_tb, usable_tb, overhead_tb, spare_tb = capacity_ledger(cfg)
    rebuild_total_gb = rebuild_gb(cfg)
    cache = ReadCache(cfg) if read_cache_active(cfg) else None

    # Slot layout: data members first, idle spares last, unpopulated after;
    # a read cache's SSDs take the next free slots.
    slot_state: list[str] = []
    for i in range(SLOT_COUNT):
        if i < group_n:
            slot_state.append("ok")
        elif i < cfg.drive_count:
            slot_state.append("spare")
        elif cache is not None and i < cfg.drive_count + cfg.read_cache_ssds:
            slot_state.append("read-cache")
        else:
            slot_state.append("empty")

    online = True
    data_lost = False
    offline_reason = ""
    ctrl_alive = cfg.controllers
    failures_outstanding = 0
    rebuild_slot: int | None = None
    rebuild_done_gb = 0.0
    rebuild_queue: list[int] = []
    rebuild_hours_total = 0.0
    # Who holds what. ``members[p]`` is the slot holding group position p;
    # ``missing`` is the positions with no drive behind them, oldest first;
    # ``replaces[slot]`` is the position a rebuild target (running or
    # queued) will take over; ``lost_slot[p]`` is where the lost member sat.
    members: list[int] = list(range(group_n))
    missing: list[int] = []
    replaces: dict[int, int] = {}
    lost_slot: dict[int, int] = {}

    # ADAPT (DCI-089). Spare capacity in drives, not yet promised to a
    # rebuild; the lost drives whose rebuild has space promised (oldest
    # first) and the one running; and lost drives still waiting for space.
    spare_space = float(ADAPT_SPARE_DRIVES)
    adapt_queue: list[int] = []
    adapt_active: int | None = None
    adapt_waiting: list[int] = []
    # When the read cache was last emptied (None: warm from the start).
    cache_flushed_at: int | None = None
    # Write cache (TI-141): host data acknowledged but not yet on the drives.
    dirty_bytes = 0.0
    dirty_cap = C("write_cache_gb") * 1e9

    def uncovered() -> list[int]:
        """Missing positions that no rebuild, running or queued, will fill."""
        claimed = set(replaces.values())
        return [p for p in missing if p not in claimed]

    trace: list[SimState] = []
    log: list[LogEntry] = []
    ei = 0
    peak_served = 0.0
    peak_latency = 0.0

    tick = scenario.tick_minutes
    steps = min(int(scenario.duration_min / tick), 4000)

    def start_next_rebuild(t: int) -> None:
        nonlocal rebuild_slot, rebuild_done_gb, adapt_active
        if adapt:
            if adapt_active is None and adapt_queue:
                adapt_active = adapt_queue.pop(0)
                rebuild_done_gb = 0.0
                log.append(LogEntry(
                    t=t, severity="info",
                    message=f"Rebuild of slot {adapt_active + 1}'s data started "
                            "into the spare space on every surviving drive — "
                            f"{rebuild_total_gb / 1000.0:g} TB to reconstruct",
                ))
            return
        if rebuild_slot is None and rebuild_queue:
            rebuild_slot = rebuild_queue.pop(0)
            rebuild_done_gb = 0.0
            slot_state[rebuild_slot] = "rebuilding"
            log.append(LogEntry(
                t=t, severity="info",
                message=f"Rebuild started onto slot {rebuild_slot + 1} — "
                        f"{cfg.drive_tb} TB to reconstruct",
            ))

    for step in range(steps + 1):
        t = step * tick

        # Apply due events.
        while ei < len(events) and events[ei].at_min <= t:
            ev = events[ei]
            ei += 1
            if ev.action == "set-workload" and ev.workload is not None:
                wl = ev.workload.model_copy()
                log.append(LogEntry(t=t, severity="info", message="Workload changed"))
            elif ev.action == "set-offered" and ev.value is not None:
                wl = wl.model_copy(update={"offered_kiops": ev.value})
                log.append(LogEntry(
                    t=t, severity="info",
                    message=f"Offered load set to {ev.value:g} kIOPS",
                ))
            elif ev.action == "fail-drive" and ev.index is not None and adapt:
                i = ev.index
                if 0 <= i < group_n and slot_state[i] == "ok":
                    slot_state[i] = "failed"
                    failures_outstanding += 1
                    if failures_outstanding > tolerance:
                        online = False
                        data_lost = True
                        offline_reason = (
                            "ADAPT lost more members than it can tolerate"
                        )
                        log.append(LogEntry(
                            t=t, severity="critical",
                            message="Drive failure exceeds RAID tolerance — "
                                    "array offline, data loss",
                        ))
                    else:
                        log.append(LogEntry(
                            t=t, severity="warning",
                            message=f"Drive in slot {i + 1} failed — group "
                                    f"degraded ({failures_outstanding}/"
                                    f"{tolerance} tolerated)",
                        ))
                        if spare_space >= 1.0:
                            spare_space -= 1.0
                            adapt_queue.append(i)
                            start_next_rebuild(t)
                        else:
                            adapt_waiting.append(i)
                            log.append(LogEntry(
                                t=t, severity="warning",
                                message="No spare space left — the group "
                                        "stays degraded until a drive is "
                                        "replaced",
                            ))
            elif ev.action == "replace-drive" and ev.index is not None and adapt:
                i = ev.index
                if 0 <= i < group_n and slot_state[i] == "failed" \
                        and not data_lost:
                    # Dell: a disk replaced in the same slot joins the group
                    # automatically. Its capacity returns as spare space.
                    slot_state[i] = "ok"
                    spare_space += 1.0
                    log.append(LogEntry(
                        t=t, severity="info",
                        message=f"Fresh drive inserted in slot {i + 1} — it "
                                "joins the group and adds a drive of spare "
                                "space",
                    ))
                    if adapt_waiting and spare_space >= 1.0:
                        spare_space -= 1.0
                        adapt_queue.append(adapt_waiting.pop(0))
                        start_next_rebuild(t)
            elif ev.action == "fail-drive" and ev.index is not None:
                i = ev.index
                if 0 <= i < SLOT_COUNT and slot_state[i] in ("ok", "rebuilding"):
                    was_rebuilding = slot_state[i] == "rebuilding"
                    slot_state[i] = "failed"
                    if was_rebuilding and rebuild_slot == i:
                        rebuild_slot = None
                        replaces.pop(i, None)
                        log.append(LogEntry(
                            t=t, severity="warning",
                            message=f"Rebuild target in slot {i + 1} failed — "
                                    "rebuild abandoned",
                        ))
                        # A rebuild that was waiting its turn starts now.
                        start_next_rebuild(t)
                    else:
                        failures_outstanding += 1
                        if i in members:
                            position = members.index(i)
                            missing.append(position)
                            lost_slot[position] = i
                        if failures_outstanding > tolerance:
                            online = False
                            data_lost = True
                            offline_reason = (
                                f"RAID {cfg.raid_level} lost more members than "
                                "it can tolerate"
                            )
                            extra = (
                                " (RAID 10 could survive a lucky second failure; "
                                "the model takes the unlucky mirror)"
                                if cfg.raid_level == "10" and tolerance == 1 else ""
                            )
                            log.append(LogEntry(
                                t=t, severity="critical",
                                message="Drive failure exceeds RAID tolerance — "
                                        f"array offline, data loss{extra}",
                            ))
                        else:
                            severity = "warning"
                            log.append(LogEntry(
                                t=t, severity=severity,
                                message=f"Drive in slot {i + 1} failed — group "
                                        f"degraded ({failures_outstanding}/"
                                        f"{tolerance} tolerated)",
                            ))
                            # Claim an idle spare, if any.
                            spare_idx = next(
                                (j for j, s in enumerate(slot_state) if s == "spare"),
                                None,
                            )
                            open_positions = uncovered()
                            if spare_idx is not None and open_positions:
                                slot_state[spare_idx] = "queued"
                                replaces[spare_idx] = open_positions[0]
                                rebuild_queue.append(spare_idx)
                                start_next_rebuild(t)
                            else:
                                log.append(LogEntry(
                                    t=t, severity="warning",
                                    message="No hot spare available — the group "
                                            "stays degraded until a drive is "
                                            "replaced",
                                ))
            elif ev.action == "replace-drive" and ev.index is not None:
                i = ev.index
                if 0 <= i < SLOT_COUNT and slot_state[i] == "failed" \
                        and not data_lost:
                    open_positions = uncovered()
                    if open_positions:
                        # Rebuild in place when this slot's own member is the
                        # one still waiting; otherwise the oldest that is.
                        here = [p for p in open_positions if lost_slot.get(p) == i]
                        slot_state[i] = "queued"
                        replaces[i] = (here or open_positions)[0]
                        rebuild_queue.append(i)
                        start_next_rebuild(t)
                        log.append(LogEntry(
                            t=t, severity="info",
                            message=f"Fresh drive inserted in slot {i + 1}",
                        ))
                    else:
                        # Every missing member already has a rebuild running
                        # or queued (or none is missing), so there is nothing
                        # for this drive to rebuild. Queueing it anyway would
                        # restore one failure twice. It stands by instead.
                        slot_state[i] = "spare"
                        log.append(LogEntry(
                            t=t, severity="info",
                            message=f"Fresh drive inserted in slot {i + 1}: no "
                                    "member is waiting for a drive, so it "
                                    "stands by as a hot spare",
                        ))
            elif ev.action == "fail-controller":
                if ctrl_alive > 0:
                    ctrl_alive -= 1
                    if cache is not None:
                        cache_flushed_at = t
                        log.append(LogEntry(
                            t=t, severity="warning",
                            message="Read cache emptied by the failover — "
                                    "it refills by promotion",
                        ))
                    if ctrl_alive == 0:
                        online = False
                        offline_reason = "both controllers down"
                        log.append(LogEntry(
                            t=t, severity="critical",
                            message="Last controller failed — array offline",
                        ))
                    else:
                        log.append(LogEntry(
                            t=t, severity="warning",
                            message="Controller failed — survivor owns all "
                                    "volumes; write cache drops to "
                                    "write-through (no mirror partner)",
                        ))
            elif ev.action == "restore-controller":
                if ctrl_alive < cfg.controllers:
                    ctrl_alive += 1
                    if cache is not None:
                        cache_flushed_at = t
                        log.append(LogEntry(
                            t=t, severity="info",
                            message="Read cache emptied by the controller "
                                    "restart — it refills by promotion",
                        ))
                    log.append(LogEntry(
                        t=t, severity="info",
                        message="Controller restored — cache mirroring resumes",
                    ))

        degraded = failures_outstanding > 0
        if adapt:
            rebuilding = adapt_active is not None
            serving = sum(1 for j in range(group_n) if slot_state[j] == "ok")
        else:
            rebuilding = rebuild_slot is not None
            serving = group_n - failures_outstanding

        # The read cache: hit ratio at its current warmth (DCI-094).
        if cache is not None:
            if cache_flushed_at is None:
                warm_pages = cache.cap_pages
            else:
                warm_pages = warm_cache_pages(
                    (t - cache_flushed_at) * 60.0, cache.budget_bps,
                    cache.page_bytes, cache.cap_pages,
                )
            hit = cache.hit(warm_pages)
            warm_pct = 100.0 * warm_pages / cache.cap_pages
            promote = cache.budget_bps / 1e6 if warm_pages < cache.cap_pages else 0.0
        else:
            hit = warm_pct = promote = 0.0

        def rebuild_rate(load: float) -> float:
            derate = 1.0 - C("rebuild_load_derate") * min(load, 1.0)
            if adapt:
                return adapt_rate_mbps(
                    cfg.drive_type, serving, cfg.adapt_width,
                ) * derate
            return rebuild_mbps(cfg.drive_type) * derate

        if online and serving > 0:
            budget_total = serving * per_drive
            host_budget = budget_total * (
                1.0 - (C("rebuild_reserve_frac") if rebuilding else 0.0)
            )

            read_cost = (
                C("degraded_read_cost")
                if degraded and cfg.raid_level in ("5", "6", "adapt") else 1.0
            )
            offered = wl.offered_kiops * 1000.0
            rf = wl.read_pct / 100.0
            reads, writes = offered * rf, offered * (1.0 - rf)
            if cache is not None:
                demand_ops = reads * (1.0 - hit) * read_cost + writes * wp
            else:
                demand_ops = reads * read_cost + writes * wp
            disk_scale = min(1.0, host_budget / demand_ops) if demand_ops > 0 else 1.0
            fe_cap = ctrl_alive * C("ctrl_cap_kiops") * 1000.0
            fe_scale = min(1.0, fe_cap / offered) if offered > 0 else 1.0
            scale = min(disk_scale, fe_scale)

            served_r, served_w = reads * scale, writes * scale
            served = served_r + served_w
            if cache is not None:
                cache_reads = served_r * hit
                backend_ops = (served_r - cache_reads) * read_cost + served_w * wp
            else:
                cache_reads = 0.0
                backend_ops = served_r * read_cost + served_w * wp
            host_util = backend_ops / budget_total if budget_total else 0.0
            util = min(
                1.0,
                host_util + (C("rebuild_reserve_frac") if rebuilding else 0.0),
            )
            saturated = scale < 0.999

            # Latency rides whichever queue is deeper: the drives or the
            # controllers' front end (the all-flash lesson).
            fe_util = (served / fe_cap) if fe_cap > 0 else 1.0
            lat_util = max(util, min(fe_util, 1.0))
            if qd is None:
                disk_lat = base_lat / (1.0 - min(lat_util, C("util_knee_cap")))
            else:
                disk_lat = queuedepth.time_at_drive_ms(
                    min(lat_util, C("util_knee_cap")) * per_drive, qd,
                )
            extras = (
                C("ctrl_overhead_ms")
                + (C("failover_latency_ms") if ctrl_alive < cfg.controllers else 0.0)
                + (C("degraded_latency_ms") if degraded else 0.0)
            )
            if cache is not None:
                # A read hit is answered by the SSDs; a miss pays the
                # spindles' queue.
                read_latency = extras + hit * C("ssd_latency_ms") \
                    + (1.0 - hit) * disk_lat
            else:
                read_latency = extras + disk_lat
            read_latency = min(read_latency, C("latency_cap_ms"))

            # Writes (TI-141). Write-through pays the drives, round by round.
            # Write-back, which needs a partner to mirror into, answers from
            # cache until the cache is full. The disk I/Os are the same
            # either way: only the moment the host is told moves.
            through = min(
                extras + write_rounds(cfg.raid_level) * disk_lat,
                C("latency_cap_ms"),
            )
            if ctrl_alive < 2:
                cache_mode = "write-through"
                # The survivor's flush of what was pending is treated as done.
                dirty_bytes = 0.0
                write_latency = through
            else:
                cache_mode = "write-back"
                # What the drives could absorb, in host writes per second:
                # what they are served, plus any budget left unused.
                if demand_ops > host_budget:
                    drain = writes * disk_scale
                else:
                    drain = served_w + max(0.0, host_budget - backend_ops) / wp
                dirty_bytes, full_share = write_cache_step(
                    dirty_bytes, dirty_cap,
                    (writes * fe_scale - drain) * wl.block_kb * 1024.0,
                    tick * 60.0,
                )
                write_latency = (
                    (1.0 - full_share) * C("cache_ack_ms") + full_share * through
                )
            latency = rf * read_latency + (1.0 - rf) * write_latency
            throughput_mbps = served * wl.block_kb / 1024.0  # IOPS × KB → MB/s

            # Rebuild progress: slower on a busy array.
            if rebuilding:
                rate = rebuild_rate(host_util)
                rebuild_done_gb += rate * 60.0 * tick / 1000.0
                rebuild_hours_total += tick / 60.0
                if adapt and rebuild_done_gb >= rebuild_total_gb \
                        and adapt_active is not None:
                    failures_outstanding -= 1
                    log.append(LogEntry(
                        t=t, severity="info",
                        message=f"Rebuild complete — slot {adapt_active + 1}'s "
                                "data now lives in spare space; protection "
                                "restored"
                                if failures_outstanding == 0 else
                                f"Rebuild complete — slot {adapt_active + 1}'s "
                                "data now lives in spare space",
                    ))
                    adapt_active = None
                    start_next_rebuild(t)
                    degraded = failures_outstanding > 0
                    rebuilding = adapt_active is not None
                elif not adapt and rebuild_done_gb >= rebuild_total_gb \
                        and rebuild_slot is not None:
                    slot_state[rebuild_slot] = "ok"
                    failures_outstanding -= 1
                    filled = replaces.pop(rebuild_slot)
                    members[filled] = rebuild_slot
                    missing.remove(filled)
                    log.append(LogEntry(
                        t=t, severity="info",
                        message=f"Rebuild complete — slot {rebuild_slot + 1} "
                                "joined the group; protection restored"
                                if failures_outstanding == 0 else
                                f"Rebuild complete — slot {rebuild_slot + 1} "
                                "joined the group",
                    ))
                    rebuild_slot = None
                    start_next_rebuild(t)
                    degraded = failures_outstanding > 0
                    rebuilding = rebuild_slot is not None
                    serving = group_n - failures_outstanding

            if rebuilding and (rebuild_slot is not None or adapt_active is not None):
                rate = rebuild_rate(host_util)
                gb_left = max(0.0, rebuild_total_gb - rebuild_done_gb)
                hours_left = gb_left / (rate * 3.6) if rate > 0 else 0.0
                rebuild_pct = 100.0 * rebuild_done_gb / rebuild_total_gb
            else:
                hours_left = 0.0
                rebuild_pct = 0.0

            if degraded:
                # The gauge prices the position, not the RAID label: with
                # no tolerance left, a RAID 6 group stands exactly where a
                # degraded RAID 5 group stands.
                remaining = tolerance - failures_outstanding
                factor = RISK_FACTOR[cfg.raid_level]
                if remaining <= 0 and cfg.raid_level in ("6", "adapt"):
                    factor = RISK_FACTOR["5"]
                # Every missing member needs a rebuild running or queued
                # for the exposure to have an end. One that waits for a
                # replacement drive does not decay with the clock.
                queued = len(adapt_queue) if adapt else len(rebuild_queue)
                covered = (1 if rebuilding else 0) + queued
                if covered >= failures_outstanding:
                    full_h = rebuild_total_gb / (rebuild_rate(0.0) * 3.6)
                    exposure_h = hours_left + queued * full_h
                    risk = min(100.0, C("risk_per_hour") * exposure_h * factor)
                else:
                    risk = min(100.0, 100.0 * factor)
            else:
                risk = 0.0
        else:
            served_r = served_w = served = 0.0
            cache_reads = 0.0
            read_latency = None
            write_latency = None
            cache_mode = None
            dirty_bytes = 0.0
            backend_ops = 0.0
            read_cost = 1.0
            util = 0.0
            saturated = False
            latency = 0.0
            throughput_mbps = 0.0
            hours_left = 0.0
            rebuild_pct = 0.0
            risk = 100.0 if data_lost else 0.0
            rebuilding = False

        peak_served = max(peak_served, served / 1000.0)
        peak_latency = max(peak_latency, latency)

        # Region states for the enclosure drawing.
        region_states: dict[str, str] = {}
        for i in range(SLOT_COUNT):
            s = slot_state[i]
            region_states[f"drive-{i}"] = (
                "queued" if s == "queued" else s
            ) if online else ("failed" if s == "failed" else "offline")
        region_states["ctrl-a"] = "ok" if ctrl_alive >= 1 else "failed"
        region_states["ctrl-b"] = (
            "empty" if cfg.controllers < 2
            else ("ok" if ctrl_alive >= 2 else "failed")
        )
        # A cache module lives inside its controller: when the canister is
        # gone the cache is gone with it, not degraded. Only a surviving
        # controller's cache can be in write-through.
        cache_mirrored = ctrl_alive == 2
        surviving = "ok" if cache_mirrored else "write-through"
        region_states["cache-a"] = surviving if ctrl_alive >= 1 else "failed"
        region_states["cache-b"] = (
            "empty" if cfg.controllers < 2
            else (surviving if ctrl_alive >= 2 else "failed")
        )
        region_states["psu-a"] = "ok"
        region_states["psu-b"] = "ok"

        # Where the running rebuild's data comes from and goes to.
        rebuild_target: str | None = None
        rebuild_replaces: str | None = None
        rebuild_reads: list[str] = []
        if online and adapt and rebuilding and adapt_active is not None:
            rebuild_replaces = f"drive-{adapt_active}"
            rebuild_reads = [
                f"drive-{j}" for j in range(group_n) if slot_state[j] == "ok"
            ]
        elif online and rebuilding and rebuild_slot is not None:
            position = replaces[rebuild_slot]
            rebuild_target = f"drive-{rebuild_slot}"
            rebuild_replaces = f"drive-{lost_slot[position]}"
            rebuild_reads = [
                f"drive-{slot}" for slot in rebuild_read_set(
                    cfg.raid_level, members, missing, position,
                )
            ]

        trace.append(SimState(
            t=t,
            online=online,
            offered_kiops=round(wl.offered_kiops, 2),
            served_read_kiops=round(served_r / 1000.0, 3),
            served_write_kiops=round(served_w / 1000.0, 3),
            served_kiops=round(served / 1000.0, 3),
            throughput_mbps=round(throughput_mbps, 1),
            latency_ms=round(latency, 2),
            backend_disk_kiops=round(backend_ops / 1000.0, 3),
            read_cost=round(read_cost, 2),
            write_penalty=wp,
            disk_util_pct=round(100.0 * util, 1),
            saturated=saturated,
            controllers_alive=ctrl_alive,
            drives_serving=serving if online else 0,
            drives_failed=failures_outstanding,
            spares_left=sum(1 for s in slot_state if s == "spare"),
            degraded=degraded and online,
            rebuilding=rebuilding and online,
            rebuild_pct=round(rebuild_pct, 2),
            rebuild_hours_remaining=round(hours_left, 2),
            risk_index=round(risk, 1),
            raw_tb=raw_tb,
            usable_tb=usable_tb,
            overhead_tb=overhead_tb,
            spare_tb=spare_tb,
            region_states=region_states,
            rebuild_target=rebuild_target,
            rebuild_replaces=rebuild_replaces,
            rebuild_reads=rebuild_reads,
            rebuild_distributed=bool(adapt and online and rebuild_replaces),
            spare_space_drives=spare_space if adapt else None,
            cache_hit_ratio=round(hit, 4),
            cache_warm_pct=round(warm_pct, 1),
            cache_promote_mbps=round(promote, 1),
            cache_read_kiops=round(cache_reads / 1000.0, 3),
            read_latency_ms=(
                round(read_latency, 2) if read_latency is not None else None
            ),
            write_latency_ms=(
                round(write_latency, 2) if write_latency is not None else None
            ),
            write_cache_mode=cache_mode,
            cache_dirty_pct=round(100.0 * dirty_bytes / dirty_cap, 1),
        ))

    last = trace[-1]
    summary = Summary(
        peak_served_kiops=round(peak_served, 3),
        peak_latency_ms=round(peak_latency, 2),
        steady_served_kiops=last.served_kiops,
        rebuild_hours_total=round(rebuild_hours_total, 2),
        data_lost=data_lost,
        offline_reason=offline_reason,
        usable_tb=usable_tb,
        durability=durability_of(cfg),
        adapt=adapt_summary(cfg),
        read_cache=cache.summary() if cache is not None else None,
    )
    return trace, log, summary
