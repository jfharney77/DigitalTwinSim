"""Pure engine for the storage-platforms simulator (physics_specs/02).

One tick = one sim-hour. The shared Archetype-B physics:

* **The knee** — service latency (media × cache mix) multiplied by the
  M/M/1-style 1/(1−ρ) queue factor. Every storage lesson in this app is
  somewhere on that curve.
* **Capacity arithmetic** — raw → usable (protection overhead) →
  effective (data reduction), filled over sim-days by the ingest rate,
  inflated by snapshots, alerted at 80/90/95%.
* **Rebuild dynamics** — rebuild time = data ÷ rebuild bandwidth, where
  the bandwidth is a controller's fixed budget (PowerStore/PowerMax) or
  scales with surviving nodes (PowerScale, and dramatically PowerFlex).
  The exposure flag marks the window where one more failure loses data.

Product personalities are parameterizations, not separate engines —
which is the spec's argument for building them in one app.

* **Closed loop** (optional, ``Workload.outstanding > 0``): demand is not a
  dial. The application keeps N requests in flight, and each tick's demand is
  the throughput X that solves ``X = N / R(X)`` with this engine's own
  latency ``R`` (``closedloop.py``), unclamped, so X stays under the ceiling.
  Write bursts and checkpoint stampedes multiply open-loop demand and so do
  nothing here.

* **The tail** (optional, ``Scenario.queue_tail = "pk"``): p99 is read off
  the same queue instead of being 3 × the mean. The service-time variability
  c² is one estimated constant per product, or the scenario's dial; at c² = 1
  the mean is untouched. Arithmetic and derivation in ``tail.py``.

* **Flash write amplification** (optional, ``Scenario.flash``): on a flash
  pool the live fraction of flash sets how many pages the log programs per
  host page, which raises the cost of a write in the knee and wears the
  flash. Off unless the scenario asks, so every earlier scenario keeps its
  numbers. Arithmetic in ``flash.py``, derivation in ``spec_flash_wear.md``.
"""

from __future__ import annotations

from .closedloop import solve_k
from .constants import (
    PROTECTION_OVERHEAD,
    PROTECTION_SURVIVES,
    value as C,
)
from .flash import (
    ceiling_factor,
    endurance,
    host_write_tb_day,
    live_fraction,
    protection_write_multiplier,
    wa_fifo,
    write_cost_factor,
)
from .tail import p_response, queue_factor as pk_queue_factor
from .models import (
    LogEntry,
    Scenario,
    SimState,
    StorageConfig,
    Summary,
    Workload,
)

DT_H = 1.0

# Exascale: how the AI demand splits across the partitioned pools.
POOL_SHARE = {"lightning": 0.60, "file": 0.20, "object": 0.15, "block": 0.05}


def media_latency_ms(cfg: StorageConfig) -> float:
    return {
        "nvme": C("lat_nvme_ms"),
        "ssd": C("lat_ssd_ms"),
        "hdd": C("lat_hdd_ms"),
        # QLC is NVMe to the host: Dell claims "the same ultra-fast NVMe
        # performance, sub-millisecond latency" as its TLC models (DCI-087).
        "qlc": C("lat_nvme_ms"),
    }[cfg.drive_class]


def scaleout_tax(nodes: int) -> float:
    return min(
        C("coordination_tax_cap"),
        C("coordination_tax_per_node") * max(0, nodes - 10),
    )


def network_cap_iops_k(cfg: StorageConfig, nodes: int, block_kb: int) -> float:
    """PowerFlex: aggregate front-end IOPS the node NICs can carry
    (half the wire is spent on mirror writes)."""
    usable_gbs = nodes * cfg.nic_gbps / 8.0 * 0.5
    return usable_gbs * 1e6 / (block_kb * 1.024) / 1000.0


def iops_capacity_k(cfg: StorageConfig, units: int, block_kb: int) -> float:
    p = cfg.product
    if p == "powerstore":
        return units * C("iops_per_unit_powerstore_k")
    if p == "powermax":
        return units * C("iops_per_unit_powermax_k")
    if p in ("powerscale", "objectscale"):
        per = C("iops_per_node_scaleout_k") * (1.0 - scaleout_tax(units))
        cap = units * per
        if p == "objectscale" and cfg.small_objects:
            cap *= 1.0 - C("small_object_tax")
        return cap
    if p == "powerflex":
        node_cap = units * C("iops_per_node_powerflex_k")
        return min(node_cap, network_cap_iops_k(cfg, units, block_kb))
    # Exascale: the sum of its partitioned pools.
    return sum(pool_capacities_k(cfg).values())


def pool_capacities_k(cfg: StorageConfig) -> dict[str, float]:
    return {
        "lightning": cfg.lightning_units * C("iops_per_node_lightning_k"),
        "file": cfg.file_units * C("iops_per_node_scaleout_k")
        * (1.0 - scaleout_tax(cfg.file_units)),
        "object": cfg.object_units * C("iops_per_node_scaleout_k"),
        "block": cfg.block_units * C("iops_per_node_powerflex_k"),
    }


def fill_adjusted_capacity_k(
    cfg: StorageConfig, units: int, block_kb: int, media_factor: float,
) -> float:
    """``iops_capacity_k`` with the flash model's ceiling factor applied to
    what the media limits. On PowerFlex the wire is a separate limit that
    garbage collection does not touch, so the factor scales the node
    ceilings and the network cap stays where it is."""
    if cfg.product == "powerflex":
        node_cap = units * C("iops_per_node_powerflex_k") * media_factor
        return min(node_cap, network_cap_iops_k(cfg, units, block_kb))
    return iops_capacity_k(cfg, units, block_kb) * media_factor


def flash_overprovision(scenario: Scenario) -> float:
    """Spare-flash fraction in force: the scenario's dial or the constant."""
    f = scenario.flash
    if f is not None and f.overprovision_pct is not None:
        return f.overprovision_pct / 100.0
    return C("flash_overprovision")


def flash_pe_cycles(scenario: Scenario) -> float:
    f = scenario.flash
    if f is not None and f.pe_cycles is not None:
        return float(f.pe_cycles)
    return default_pe_cycles(scenario.config.drive_class)


def default_pe_cycles(drive_class: str) -> float:
    """The rated-cycles constant for a drive class: QLC has its own (an
    estimate from another maker's datasheet, DCI-087); every other flash
    class uses the TLC-class figure."""
    return C("flash_pe_cycles_qlc") if drive_class == "qlc" else C("flash_pe_cycles")


def wa_at_used_pct(used_pct: float, overprovision: float) -> float:
    """Write amplification at a fill, with the engine's clamps."""
    return wa_fifo(
        live_fraction(used_pct, overprovision), C("alpha_floor"), C("alpha_clamp"),
    )


def service_scv(scenario: Scenario) -> float:
    """Service-time variability c² in force: the scenario's dial or the
    product's constant."""
    if scenario.service_scv is not None:
        return scenario.service_scv
    return C(f"service_scv_{scenario.config.product}")


def _fmt_hours(h: float) -> str:
    """'0.45 h (27 min)' under an hour, '3.6 h' above — for log lines."""
    if h < 1.0:
        return f"{h:.2f} h ({h * 60:.0f} min)"
    return f"{h:.1f} h"


def simulate(scenario: Scenario) -> tuple[list[SimState], list[LogEntry], Summary]:
    cfg = scenario.config
    wl: Workload = scenario.workload.model_copy()
    events = sorted(scenario.events, key=lambda e: e.at_h)
    p = cfg.product
    controller_array = p in ("powerstore", "powermax")
    survives = PROTECTION_SURVIVES[cfg.protection]

    units = cfg.units
    frontend_factor = 1.0        # PowerStore controller loss halves it
    blip_ms = 0.0                # PowerMax failover blip, decays
    used_data_tb = 0.0           # physical, post-reduction
    snapshot_tb = 0.0
    rebuild_gb_left = 0.0
    rebuild_gb_total = 0.0
    rebuild_elapsed_h = 0.0      # fractional, so a sub-tick rebuild is readable
    last_rebuild_h = 0.0         # duration of the last completed rebuild
    failures_in_window = 0
    async_backlog_gb = 0.0
    rebalance_until_h = -1.0
    burst_until_h = -1.0
    burst_mult = 1.0
    data_survived = True
    online = True

    trace: list[SimState] = []
    log: list[LogEntry] = []
    ei = 0
    peak_lat = 0.0
    min_ratio = 1.0
    hours_saturated = 0
    rebuild_hours = 0.0
    alerted: set[str] = set()

    # Flash write amplification: only when the scenario asks and the pool is
    # flash. An HDD pool overwrites in place: WA 1, no wear.
    flash_on = scenario.flash is not None and cfg.drive_class != "hdd"
    flash_op = flash_overprovision(scenario)
    flash_pe = flash_pe_cycles(scenario)
    wa_ref = wa_at_used_pct(C("wa_reference_used_pct"), flash_op) if flash_on else 1.0
    wa_logged: set[str] = set()
    wear_pct = 0.0

    # The tail model: off ("fixed") unless the scenario asks.
    pk_tail = scenario.queue_tail == "pk"
    scv = service_scv(scenario)

    steps = int(scenario.duration_h / DT_H)
    for step in range(steps + 1):
        t = int(step * DT_H)

        while ei < len(events) and events[ei].at_h <= t:
            ev = events[ei]
            ei += 1
            if ev.action == "set-workload" and ev.workload is not None:
                wl = ev.workload.model_copy()
                log.append(LogEntry(t_h=t, severity="info", message="Workload changed"))
            elif ev.action == "fail-drive":
                rebuild_gb_total = cfg.drive_tb * 1000.0
                rebuild_gb_left = rebuild_gb_total
                rebuild_elapsed_h = 0.0
                failures_in_window += 1
                log.append(LogEntry(
                    t_h=t, severity="warning",
                    message=f"Drive failed ({cfg.drive_tb:g} TB) — rebuild started",
                ))
                if failures_in_window > survives:
                    data_survived = False
                    online = False
                    log.append(LogEntry(
                        t_h=t, severity="critical",
                        message="Failures exceeded the protection level — data loss",
                    ))
            elif ev.action == "fail-controller":
                if p == "powerstore":
                    frontend_factor = 0.5
                    log.append(LogEntry(
                        t_h=t, severity="warning",
                        message="Controller failed — surviving node carries all front-end I/O",
                    ))
                elif p == "powermax":
                    blip_ms += C("blip_ms")
                    log.append(LogEntry(
                        t_h=t, severity="warning",
                        message="Director failed — latency blip, service continues",
                    ))
            elif ev.action == "fail-node":
                if not controller_array and units > 1:
                    units -= 1
                    rebuild_gb_total = cfg.drives_per_unit * cfg.drive_tb * 1000.0
                    rebuild_gb_left = rebuild_gb_total
                    rebuild_elapsed_h = 0.0
                    failures_in_window += 1
                    log.append(LogEntry(
                        t_h=t, severity="warning",
                        message="Node lost — cluster-wide rebuild of its slice began",
                    ))
            elif ev.action == "add-nodes" and ev.value is not None:
                units += int(ev.value)
                rebalance_until_h = t + 2
                log.append(LogEntry(
                    t_h=t, severity="info",
                    message=f"{int(ev.value)} nodes joined — rebalancing",
                ))
            elif ev.action == "attempt-delete":
                if cfg.immutable:
                    log.append(LogEntry(
                        t_h=t, severity="warning",
                        message="DELETE rejected — object lock (WORM) holds the data",
                    ))
                else:
                    used_data_tb *= 0.95
                    log.append(LogEntry(t_h=t, severity="info",
                                        message="Objects deleted — 5% of used capacity freed"))
            elif ev.action == "write-burst" and ev.value is not None:
                burst_mult = ev.value
                burst_until_h = t + 6
                log.append(LogEntry(
                    t_h=t, severity="warning",
                    message=(
                        f"Write burst — write demand ×{ev.value:g} for 6 h"
                        if wl.outstanding == 0 else
                        "Write burst has no effect: the outstanding requests "
                        "set the load, not a demand"
                    ),
                ))

        # --- Demand this hour ---------------------------------------------
        write_frac = 1.0 - wl.read_pct / 100.0
        mult = burst_mult if t <= burst_until_h else 1.0
        # Exascale runs training: automatic checkpoint stampedes.
        if p == "exascale" and t > 0 and t % int(C("checkpoint_period_h")) == 0:
            mult = max(mult, C("checkpoint_burst_multiplier"))
        demand_k = wl.iops_demand_k * (
            wl.read_pct / 100.0 + write_frac * mult
        )
        # Closed loop: the demand is solved for below, once the ceiling and
        # this hour's latency terms are known. Nothing to multiply.
        closed = wl.outstanding > 0
        if closed:
            mult = 1.0
            demand_k = 0.0

        # Flash: this hour's fill sets this hour's write cost. The fill is
        # previewed with the same arithmetic the ledger below uses, so the
        # live fraction in a state is the one its used_pct implies.
        alpha = 0.0
        wa = 1.0
        g = 1.0
        cf = 1.0
        io_write_frac = write_frac
        if flash_on and online:
            usable_now = cfg.units * cfg.drives_per_unit * cfg.drive_tb * (
                1.0 - C(PROTECTION_OVERHEAD[cfg.protection])
            )
            data_now = used_data_tb + wl.ingest_tb_day / 24.0 / wl.reduction_ratio * DT_H
            snap_now = snapshot_tb + (
                data_now
                * (C("snapshot_ovh_per_snap_pct") / 100.0)
                * wl.snapshots_per_day / 24.0 * DT_H
            )
            used_pct_now = (
                100.0 * min(data_now + snap_now, usable_now) / usable_now
                if usable_now else 0.0
            )
            alpha = live_fraction(used_pct_now, flash_op)
            wa = wa_fifo(alpha, C("alpha_floor"), C("alpha_clamp"))
            g = write_cost_factor(wa, wa_ref)
            # The mix the back end sees this hour: a burst is all writes.
            mix = wl.read_pct / 100.0 + write_frac * mult
            io_write_frac = write_frac * mult / mix if mix > 0 else write_frac
            cf = ceiling_factor(io_write_frac, g)

        if online and flash_on:
            cap_k = (
                fill_adjusted_capacity_k(cfg, units, wl.block_kb, cf)
                * frontend_factor
            )
        elif online:
            cap_k = iops_capacity_k(cfg, units, wl.block_kb) * frontend_factor
        if online:
            hit = wl.working_set_fit_pct / 100.0
            service = hit * C("cache_hit_lat_ms") + (1 - hit) * media_latency_ms(cfg)
            if p == "objectscale":
                service += 2.0  # object stack: ms-class floor, and that's fine
            rebuild_factor = 1.0
            if rebuild_gb_left > 0 or t <= rebalance_until_h:
                rebuild_factor = C("rebuild_latency_penalty")
            srdf_ms = 0.0
            srdf_hold_ms = 0.0   # what one write waits; srdf_ms is its mean over the mix
            if p == "powermax" and cfg.srdf == "sync":
                srdf_hold_ms = cfg.distance_km * C("srdf_ms_per_km") * 2.0
                srdf_ms = cfg.distance_km * C("srdf_ms_per_km") * 2.0 * write_frac
            # With nothing to serve (cap 0) there is no loop to solve.
            solved = closed and cap_k > 0
            if solved:
                def latency_at(u: float) -> float:
                    q = (pk_queue_factor(u, scv) if pk_tail and scv != 1.0
                         else 1.0 / (1.0 - u))
                    return service * q * rebuild_factor + srdf_ms + blip_ms

                demand_k = solve_k(wl.outstanding, cap_k, latency_at)
            rho = demand_k / cap_k if cap_k > 0 else 2.0
            # The clamp keeps an over-demanded open loop finite. A closed loop
            # cannot pass the ceiling, so it reads the curve as it is.
            rho_c = rho if solved else min(rho, C("rho_clamp"))
            if pk_tail and scv != 1.0:
                # Pollaczek-Khinchine mean; equal to the line below at c² = 1.
                queue_factor = pk_queue_factor(max(rho_c, 0.0), scv)
                lat = service * queue_factor
            else:
                queue_factor = 1.0 / (1.0 - rho_c)
                lat = service / (1.0 - rho_c)
            if rebuild_factor != 1.0:
                lat *= rebuild_factor
            if p == "powermax" and cfg.srdf == "sync":
                lat += srdf_ms
            lat += blip_ms
            # The milliseconds that are added, not multiplied (DCI-086).
            added_ms = srdf_ms + blip_ms
            if pk_tail:
                # Same three parts as the mean: the rebuild factor scales the
                # queue, only writes wait for the SRDF round trip, and the
                # blip lands on every request this hour.
                p99 = p_response(
                    service, max(rho_c, 0.0), scv,   # a negative burst value can make demand negative
                    scale=rebuild_factor,
                    hold=srdf_hold_ms,
                    hold_fraction=write_frac,
                    shift=blip_ms,
                )
            else:
                p99 = lat * C("p99_multiplier")
            blip_ms *= pow(0.5, DT_H / C("blip_decay_h"))
            delivered_k = min(demand_k, cap_k)
            saturated = demand_k > cap_k
            throughput = delivered_k * C("gbps_per_iopsk_8k") * (wl.block_kb / 8.0)

            # Async RPO.
            rpo_s = 0.0
            if p == "powermax" and cfg.srdf == "async":
                write_gbs = throughput * write_frac
                async_backlog_gb += max(0.0, write_gbs - C("async_link_gbs")) * 3600.0 * DT_H
                async_backlog_gb = max(
                    0.0,
                    async_backlog_gb
                    - max(0.0, C("async_link_gbs") - write_gbs) * 3600.0 * DT_H,
                )
                rpo_s = async_backlog_gb / C("async_link_gbs")

            # Rebuild progress.
            if rebuild_gb_left > 0:
                if controller_array:
                    rate = C("rebuild_gbps_controller")
                elif p == "powerflex" or (p == "exascale" and cfg.block_units):
                    rate = C("rebuild_gbps_per_node_powerflex") * max(units - 1, 1)
                else:
                    rate = C("rebuild_gbps_per_node") * max(units - 1, 1)
                tick_gb = rate * 3600.0 * DT_H
                # The part of this tick the rebuild actually needed: a
                # rebuild shorter than one tick still reports its real length.
                rebuild_elapsed_h += DT_H * min(1.0, rebuild_gb_left / tick_gb)
                rebuild_gb_left = max(0.0, rebuild_gb_left - tick_gb)
                rebuild_hours += DT_H
                if rebuild_gb_left == 0:
                    failures_in_window = max(0, failures_in_window - 1)
                    last_rebuild_h = round(rebuild_elapsed_h, 2)
                    log.append(LogEntry(
                        t_h=t, severity="info",
                        message=(
                            f"Rebuild complete after {_fmt_hours(rebuild_elapsed_h)}"
                            f" at {rate:g} GB/s — protection restored"
                        ),
                    ))

            # Flash wear: delivered writes, through protection, write
            # amplification and data reduction, against the physical flash.
            if flash_on:
                wear = endurance(
                    host_write_tb_day(delivered_k, io_write_frac, wl.block_kb),
                    protection_multiplier=protection_write_multiplier(
                        C(PROTECTION_OVERHEAD[cfg.protection])
                    ),
                    wa=wa,
                    reduction_ratio=wl.reduction_ratio,
                    physical_flash_tb=(
                        cfg.units * cfg.drives_per_unit * cfg.drive_tb
                        * (1.0 + flash_op)
                    ),
                    pe_cycles=flash_pe,
                )
                wear_pct += wear.wear_pct_per_year / (365.0 * 24.0) * DT_H
                for name in ("wa_log_threshold_low", "wa_log_threshold_high"):
                    if wa >= C(name) and name not in wa_logged:
                        wa_logged.add(name)
                        log.append(LogEntry(
                            t_h=t, severity="warning",
                            message=(
                                f"Flash now programs ×{C(name):g} per host write "
                                f"(live fraction {100 * alpha:.0f}%)"
                            ),
                        ))
            else:
                wear = None

            # Capacity fill.
            used_data_tb += wl.ingest_tb_day / 24.0 / wl.reduction_ratio * DT_H
            snapshot_tb += (
                used_data_tb
                * (C("snapshot_ovh_per_snap_pct") / 100.0)
                * wl.snapshots_per_day / 24.0 * DT_H
            )
        else:
            cap_k = 0.0
            rho = 0.0
            hit = 0.0
            lat = 0.0
            p99 = 0.0
            service = 0.0
            queue_factor = 0.0
            rebuild_factor = 0.0
            added_ms = 0.0
            srdf_ms = 0.0
            rpo_s = 0.0
            delivered_k = 0.0
            saturated = False
            throughput = 0.0
            wear = None

        raw = cfg.units * cfg.drives_per_unit * cfg.drive_tb
        ovh = C(PROTECTION_OVERHEAD[cfg.protection])
        usable = raw * (1.0 - ovh)
        effective = usable * wl.reduction_ratio
        used = min(used_data_tb + snapshot_tb, usable)
        used_pct = 100.0 * used / usable if usable else 0.0
        alert = "none"
        for th in ("95", "90", "80"):
            if used_pct >= int(th):
                alert = th
                break
        if alert != "none" and alert not in alerted:
            alerted.add(alert)
            log.append(LogEntry(
                t_h=t, severity="critical" if alert == "95" else "warning",
                message=f"Capacity {alert}% full — expansion or reclamation needed",
            ))

        # Exascale pool view + the GPU-starvation link.
        pool_util: dict[str, float] = {}
        gpu_idle = 0.0
        if p == "exascale":
            caps = pool_capacities_k(cfg)
            if flash_on:
                caps = {name: cap * cf for name, cap in caps.items()}
            for name, share in POOL_SHARE.items():
                pool_demand = demand_k * share
                pool_cap = caps[name]
                pool_util[name] = round(
                    min(100.0 * pool_demand / pool_cap, 200.0) if pool_cap else 200.0, 1
                )
            read_k = demand_k * wl.read_pct / 100.0
            read_delivered = min(read_k, sum(
                min(demand_k * s, caps[n]) for n, s in POOL_SHARE.items()
            ) * wl.read_pct / 100.0)
            gpu_idle = (
                100.0 * (1.0 - read_delivered / read_k) if read_k > 0 else 0.0
            )
        elif online and demand_k > 0:
            gpu_idle = 100.0 * (1.0 - delivered_k / demand_k)

        util_pct = min(100.0 * rho, 200.0)
        rebuilding = rebuild_gb_left > 0
        exposure = rebuilding and failures_in_window >= survives

        # Map coloring (0–100 load) per product.
        if p == "powerstore":
            region_load = {
                "ctrl-a": round(util_pct, 1),
                "ctrl-b": round(0.0 if frontend_factor < 1.0 else util_pct, 1),
                "cache": round(100 * hit, 1),
                "media": round(used_pct, 1),
                "clients": round(min(100.0, util_pct), 1),
            }
        elif p == "powermax":
            region_load = {
                "directors": round(util_pct, 1),
                "gmem": round(100 * hit, 1),
                "media": round(used_pct, 1),
                "srdf": round(100.0 if cfg.srdf != "off" else 0.0, 1),
                "clients": round(min(100.0, util_pct), 1),
            }
        elif p in ("powerscale", "objectscale"):
            region_load = {
                "nodes": round(util_pct, 1),
                "media": round(used_pct, 1),
                "namespace": round(min(100.0, util_pct), 1),
                "network": round(min(100.0, util_pct * 0.7), 1),
                "clients": round(min(100.0, util_pct), 1),
            }
        elif p == "powerflex":
            net_k = network_cap_iops_k(cfg, units, wl.block_kb)
            region_load = {
                "nodes": round(util_pct, 1),
                "network": round(min(200.0, 100.0 * demand_k / net_k) if net_k else 0.0, 1),
                "media": round(used_pct, 1),
                "clients": round(min(100.0, util_pct), 1),
            }
        else:
            region_load = {
                "pool-lightning": pool_util.get("lightning", 0.0),
                "pool-file": pool_util.get("file", 0.0),
                "pool-object": pool_util.get("object", 0.0),
                "pool-block": pool_util.get("block", 0.0),
                "network": round(min(100.0, util_pct * 0.8), 1),
                "clients": round(min(100.0, gpu_idle), 1),
            }

        # One thread against a long link completes under 1k IOPS: the closed
        # loop keeps six places so Little's law survives the rounding.
        iops_dp, ms_dp, gbs_dp = (6, 6, 4) if closed else (1, 3, 2)
        in_flight = closed and online and cap_k > 0

        state = SimState(
            t_h=t,
            online=online,
            raw_tb=round(raw, 1),
            usable_tb=round(usable, 1),
            effective_tb=round(effective, 1),
            used_tb=round(used, 2),
            snapshot_tb=round(snapshot_tb, 2),
            used_pct=round(used_pct, 2),
            reduction_ratio=wl.reduction_ratio,
            capacity_alert=alert,  # type: ignore[arg-type]
            iops_capacity_k=round(cap_k, 1),
            iops_delivered_k=round(delivered_k, iops_dp),
            iops_demand_k=round(demand_k, iops_dp),
            throughput_gbs=round(throughput, gbs_dp),
            latency_ms=round(lat, ms_dp),
            p99_ms=round(p99, ms_dp),
            utilization_pct=round(util_pct, 1),
            cache_hit_pct=round(100 * hit, 1),
            saturated=saturated,
            units_online=units,
            rebuilding=rebuilding,
            rebuild_pct=round(
                100.0 * (1 - rebuild_gb_left / rebuild_gb_total), 1
            ) if rebuild_gb_total and rebuilding else (100.0 if rebuild_gb_total else 0.0),
            rebuild_hours_left=round(
                rebuild_gb_left / (C("rebuild_gbps_controller") * 3600), 2
            ) if (rebuilding and controller_array) else round(
                rebuild_gb_left / (C("rebuild_gbps_per_node") * max(units - 1, 1) * 3600), 2
            ) if rebuilding else 0.0,
            exposure=exposure,
            last_rebuild_h=last_rebuild_h,
            srdf_latency_ms=round(srdf_ms, 3),
            rpo_seconds=round(rpo_s, 1),
            pool_util_pct=pool_util,
            gpu_idle_due_to_data_pct=round(gpu_idle, 1),
            region_load=region_load,
            flash_model=scenario.flash is not None,
            live_fraction=round(alpha, 4),
            write_amplification=round(wa, 4),
            write_cost_factor=round(g, 4),
            ceiling_factor=round(cf, 4),
            host_tb_day=round(wear.host_tb_day, 3) if wear else 0.0,
            flash_tb_day=round(wear.flash_tb_day, 3) if wear else 0.0,
            wear_pct_per_year=round(wear.wear_pct_per_year, 4) if wear else 0.0,
            years_to_rated_wear=(
                round(wear.years_to_rated_wear, 2)
                if wear and wear.years_to_rated_wear is not None else None
            ),
            wear_pct=round(wear_pct, 5),
            service_ms=round(service, 6),
            queue_factor=round(queue_factor, 6),
            rebuild_factor=rebuild_factor,
            added_ms=round(added_ms, 6),
            rho_clamp=C("rho_clamp") if online else 0.0,
            littles_n=round(delivered_k * lat, 6) if in_flight else None,
            past_clamp=in_flight and rho > C("rho_clamp"),
        )
        trace.append(state)

        peak_lat = max(peak_lat, lat)
        if online and demand_k > 0:
            min_ratio = min(min_ratio, delivered_k / demand_k)
        if saturated:
            hours_saturated += 1

    last = trace[-1]
    summary = Summary(
        peak_latency_ms=round(peak_lat, 3),
        steady_latency_ms=last.latency_ms,
        min_delivered_ratio=round(min_ratio, 3),
        hours_saturated=hours_saturated,
        rebuild_hours=round(rebuild_hours, 1),
        final_used_pct=last.used_pct,
        data_survived=data_survived,
        peak_write_amplification=max(s.write_amplification for s in trace),
        min_ceiling_factor=min(s.ceiling_factor for s in trace),
        final_wear_pct=last.wear_pct,
    )
    return trace, log, summary
