"""Pure physics engine for the AI-compute simulator (physics_specs/01).

One engine, three personalities:

* **XE7745** tracks a per-slot GPU temperature vector — each riser
  position inhales air the previous positions have warmed, so the worst
  slot throttles first (positional thermal inequality).
* **XE9680** treats the HGX baseboard as one thermal zone with shared
  fate: all eight GPUs throttle together. Its distinctive dial is
  ``data_feed_pct`` — a starved GPU still burns most of its power while
  producing few tokens.
* **XE9712** swaps the fan wall for a liquid loop: the heat split
  identity (liquid + air = DC, exactly) and ΔT = Q/(ṁ·cp) with water's
  cp are the spec's core physics. The trays hang side by side between a
  supply and a return manifold, so every tray is fed the same supply
  water; pump degradation, CDU supply excursions, and per-tray
  restrictions are timed events.

Purity rule as everywhere: no FastAPI, no IO, no timers, no randomness.
"""

from __future__ import annotations

from twinkit.fancontrol import FanLoop, settling_speed
from twinkit import fluids
from twinkit.fancontrol import central_difference, step as fan_step

from . import fatigue, pace
from .constants import PSU_CERTIFIED_CURVE, PSU_EFFICIENCY_CURVE, WATER_REF_C, value as C
from .models import (
    Environment,
    FatigueCycle,
    FatigueLedger,
    LogEntry,
    Scenario,
    SimState,
    Summary,
    SystemConfig,
    Workload,
)

DT = 1.0
#: Unit carriers for the density table, which takes a plain °C number.
ZERO_C = 0.0
KELVIN = 1.0
WATER_LO_C, WATER_HI_C = fluids.t_range(fluids.WATER)

PSU_COUNT = {"xe7745": 4, "xe9680": 6}



def fan_loop(cfg: SystemConfig) -> FanLoop:
    """The PI fan controller an air-cooled build opts into (DCI-098)."""
    return FanLoop(
        mode=cfg.fan_controller,
        kp=C("fan_kp"),
        lam=C("fan_pi_lambda"),
        kc_fixed=C("fan_pi_kc_fixed"),
        kc_min=C("fan_pi_kc_min"),
        kc_max=C("fan_pi_kc_max"),
        ti_s=C("gpu_tau"),
        dt_s=DT,
    )


def steady_air_c(inlet_c: float, rise_at_full_cooling: float, rpm: float) -> float:
    """An air-cooled part's steady temperature at a held fan speed: the
    tick's ``seat_in + P·R / cool`` with ``cool = 0.35 + 0.65·rpm``."""
    return inlet_c + rise_at_full_cooling / (0.35 + 0.65 * (rpm / 100.0))

def water_density(t_c: float) -> float:
    """kg/L of the loop's water at ``t_c`` °C: the 25 °C constant times the
    shared table's ratio to it, held at the table's ends outside its range."""
    x = min(max((t_c - ZERO_C) / KELVIN, WATER_LO_C), WATER_HI_C)
    return C("water_rho") * (
        fluids.rho(fluids.WATER, x) / fluids.rho(fluids.WATER, WATER_REF_C))


def supply_curve(cfg: SystemConfig) -> list[tuple[float, float]]:
    """The supply's points this build asks for (DCI-275): the twin's earlier
    ones, or the same grade at its certificate."""
    return PSU_CERTIFIED_CURVE if cfg.psu_curve == "certified" else PSU_EFFICIENCY_CURVE


def psu_efficiency(load_fraction: float,
                   curve: list[tuple[float, float]] | None = None) -> float:
    """Piecewise-linear interpolation over the supply's curve: the default
    one, or ``constants.PSU_CERTIFIED_CURVE`` (opt-in, DCI-275)."""
    pts = PSU_EFFICIENCY_CURVE if curve is None else curve
    if load_fraction <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if load_fraction <= x1:
            f = (load_fraction - x0) / (x1 - x0)
            return y0 + f * (y1 - y0)
    return pts[-1][1]


def tray_flows(total: float, n: int, restricted: set[int]) -> list[float]:
    """Each tray's share of the manifold flow. Trays sit in parallel, so
    the pump's flow divides among them: equally when all are clear, while a
    restricted tray keeps only ``restricted_flow_fraction`` of the equal
    share and the clear trays take up what it gives up. With every tray
    restricted there is nobody to take it, so the split is equal again."""
    share = total / n
    k = len(restricted)
    if k == 0 or k == n:
        return [share] * n
    cut = C("restricted_flow_fraction") * share
    rest = (total - k * cut) / (n - k)
    return [cut if p in restricted else rest for p in range(n)]


def gpu_count(cfg: SystemConfig) -> int:
    if cfg.product == "xe7745":
        return cfg.pcie_gpus
    if cfg.product == "xe9680":
        return 8
    return cfg.trays * 4


def fan_wall_pmax_w(product: str) -> float:
    """Whole fan wall at 100% rpm. The XE9680's 6U high-static wall uses
    far bigger fans than the XE7745's."""
    if product == "xe7745":
        return C("fan_count_7745") * C("fan_pmax_w")
    return C("fan_count_9680") * C("fan_pmax_9680_w")


def gpu_tdp(cfg: SystemConfig) -> float:
    if cfg.product == "xe7745":
        return float(cfg.pcie_gpu_tdp_w)
    if cfg.product == "xe9680":
        # Per-GPU share of the HGX baseboard's own draw rides along.
        return float(cfg.sxm_gpu_tdp_w) + C("hgx_board_per_gpu_w")
    return C("tray_gpu_w")


def max_dc_w(cfg: SystemConfig) -> float:
    """Worst-case draw, for the validation rules."""
    n = gpu_count(cfg)
    if cfg.product == "xe9712":
        it = (
            cfg.trays * (4 * C("tray_gpu_w") + 2 * C("tray_cpu_w") + C("tray_base_w"))
            + C("nvswitch_trays") * C("nvswitch_tray_w")
        )
        # Tray fans for the residual air share ride on top (see simulate()).
        return (it + C("pump_w_max")) / (
            1.0 - C("rack_air_mover_w_per_w") * C("residual_air_fraction")
        )
    fans = fan_wall_pmax_w(cfg.product)
    nics = (cfg.nics if cfg.product == "xe9680" else 2) * C("nic_w")
    return (
        n * gpu_tdp(cfg)
        + 2 * cfg.cpu_tdp_w
        + nics
        + C("dimm_bank_w")
        + C("base_w")
        + fans
    )


def _demand(idle_frac: float, full: float, util: float) -> float:
    idle = idle_frac * full
    return idle + (full - idle) * (util ** C("util_exponent"))


def _steering_optimum(
    cfg: SystemConfig, wl: Workload, env: Environment, powered_on: bool,
) -> dict[str, float | None]:
    """The fan speed and common power cap that maximize tokens per joule at
    steady state (MODEL.md, "Steering optimizer"), for the workload and inlet
    the run ends on. Air-cooled products only: the rack has no fan dial."""
    none: dict[str, float | None] = {
        "best_fan_pct": None, "best_tokens_per_joule": None, "best_pace": None,
        "best_clamp": None, "throughput_free_fan_pct": None,
        "throughput_free_tokens_per_joule": None,
    }
    product = cfg.product
    n = gpu_count(cfg)
    gpu_util = wl.gpu_pct / 100.0
    eff_util = gpu_util * min(1.0, wl.data_feed_pct / 100.0)
    if product == "xe9712" or not powered_on or n == 0 or eff_util <= 0.0:
        return none
    tdp = gpu_tdp(cfg)
    power_util = eff_util + (gpu_util - eff_util) * C("stall_power_fraction")
    demand = _demand(C("gpu_idle_fraction"), tdp, power_util)
    idle_w = C("gpu_idle_fraction") * tdp
    wait_full = idle_w + C("stall_power_fraction") * (demand - idle_w)
    if product == "xe7745":
        r_th = C("gpu_r_th_pcie")
        preheat = (n - 1) * C("positional_preheat_c")
    else:
        r_th = C("gpu_r_th_sxm")
        preheat = C("hgx_preheat_c")
    other = (
        2 * _demand(C("cpu_idle_fraction"), float(cfg.cpu_tdp_w), wl.cpu_pct / 100.0)
        + (cfg.nics if product == "xe9680" else 2) * C("nic_w")
        + C("dimm_bank_w") + C("base_w")
    )
    wall = fan_wall_pmax_w(product)
    # With every GPU at one clock the step is that clock's step stretched by
    # the jitter factor, which depends on the spread and the count only.
    jitter = pace.expected_max([1.0], [n], wl.jitter_pct / 100.0)
    limit, margin = C("gpu_throttle_c"), C("steer_margin_c")

    def point(rpm: float, clamp: float) -> tuple[float, float]:
        t_one = pace.step_time(pace.clock_fraction(clamp, C("dvfs_exponent")), wl.mem_bound_fraction)
        rate = 1.0 / (t_one * jitter)
        gpu = clamp * (demand / jitter + wait_full * (1.0 - 1.0 / jitter))
        dc = n * gpu + other + wall * (rpm / 100.0) ** 3
        return n * C("tokens_per_gpu") * eff_util * rate / dc, rate

    def clamp_at(rpm: float) -> float:
        return pace.sustainable_clamp(
            limit, margin, env.inlet_c, preheat, r_th, demand, rpm, C("clamp_floor"),
        )

    best_rpm, best_j = pace.maximize(lambda r: point(r, clamp_at(r))[0], C("fan_floor_pct"), 100.0)
    best_c = clamp_at(best_rpm)
    top_c = clamp_at(100.0)
    free_rpm = pace.fan_for_clamp(
        top_c, limit, margin, env.inlet_c, preheat, r_th, demand, C("fan_floor_pct"),
    )
    return {
        "best_fan_pct": round(best_rpm, 2),
        "best_tokens_per_joule": round(best_j, 6),
        "best_pace": round(point(best_rpm, best_c)[1], 6),
        "best_clamp": round(best_c, 4),
        "throughput_free_fan_pct": round(free_rpm, 2),
        "throughput_free_tokens_per_joule": round(point(free_rpm, top_c)[0], 6),
    }


# --- Solder-wear ledger (DCI-028, MODEL.md section 2) ----------------------

MAX_LISTED_CYCLES = 200


def solder_params(solder: str) -> fatigue.SolderParams:
    """The Norris-Landzberg set the scenario names, against the reference
    cycle (45 K swing, once a day, 85 °C peak)."""
    tag = "sac" if solder == "sac305" else "snpb"
    return fatigue.SolderParams(
        n=C(f"fatigue_{tag}_n"), m=C(f"fatigue_{tag}_m"),
        ea_over_k=C(f"fatigue_{tag}_ea_over_k"),
        ref_dt=C("fatigue_ref_dt"), ref_f=C("fatigue_ref_f"),
        ref_tmax_c=C("fatigue_ref_tmax_c"),
    )


def fatigue_ledger(series: list[float], solder: str, position: str) -> FatigueLedger:
    """Rainflow count and Norris-Landzberg damage for one temperature series
    sampled every ``DT`` seconds, from the end of the cold-start warm-up."""
    params = solder_params(solder)
    gate = C("fatigue_gate_k")
    start = fatigue.warmup_end(series, gate)
    tail = series[start:]
    counted_s = (len(tail) - 1) * DT
    cycles = fatigue.count(tail, gate) if counted_s > 0 else []
    f_day = fatigue.frequency_per_day(cycles, counted_s)
    rows = [
        FatigueCycle(
            range_k=round(c.range_k, 3), mean_c=round(c.mean_c, 3), peak_c=round(c.peak_c, 3),
            weight=c.weight, damage_ref=fatigue.cycle_damage(c, f_day, params),
        )
        for c in cycles
    ]
    total = sum(r.damage_ref for r in rows)
    ranked = sorted(rows, key=lambda r: -r.damage_ref)
    kept, dropped = ranked[:MAX_LISTED_CYCLES], ranked[MAX_LISTED_CYCLES:]
    return FatigueLedger(
        position=position,
        counted_from_s=round(start * DT, 1),
        cycles=[r.model_copy(update={"damage_ref": round(r.damage_ref, 6)}) for r in kept],
        cycles_omitted=len(dropped),
        omitted_damage_ref=round(sum(r.damage_ref for r in dropped), 6),
        full_cycles=round(fatigue.equivalent_cycles(cycles), 3),
        cycles_per_day=round(f_day, 3),
        max_range_k=round(max((c.range_k for c in cycles), default=0.0), 3),
        damage_ref=round(total, 6),
        wear_ref_cycles_per_day=round(total * 86400.0 / counted_s, 6) if counted_s > 0 else 0.0,
        parameter_set=solder,
    )


def fatigue_prefix(series: list[float], solder: str) -> tuple[list[float], list[float], float]:
    """Closed and open damage at every tick (zero through the warm-up), and
    the whole series' wear per day. The last tick's closed plus open is the
    ledger's ``damage_ref``."""
    params = solder_params(solder)
    gate = C("fatigue_gate_k")
    start = fatigue.warmup_end(series, gate)
    tail = series[start:]
    counted_s = (len(tail) - 1) * DT
    if counted_s <= 0:
        zeros = [0.0] * len(series)
        return zeros, list(zeros), 0.0
    f_day = fatigue.frequency_per_day(fatigue.count(tail, gate), counted_s)
    closed, open_ = fatigue.prefix_damage(tail, gate, f_day, params)
    pad = [0.0] * start
    total = closed[-1] + open_[-1]
    return pad + closed, pad + open_, total * 86400.0 / counted_s


def fatigue_ledgers(scenario: Scenario, trace: list[SimState]) -> list[FatigueLedger]:
    """The hottest and the coolest GPU position's ledgers. On the XE9680 the
    two are the same series (all eight GPUs share one temperature)."""
    if not trace:
        return []
    return [
        fatigue_ledger([s.gpu_temp_hot_c for s in trace], scenario.solder, "hot"),
        fatigue_ledger([s.gpu_temp_cool_c for s in trace], scenario.solder, "cool"),
    ]


def simulate(scenario: Scenario) -> tuple[list[SimState], list[LogEntry], Summary]:
    cfg = scenario.config
    env: Environment = scenario.environment.model_copy()
    wl: Workload = scenario.workload.model_copy()
    events = sorted(scenario.events, key=lambda e: e.at_s)

    product = cfg.product
    liquid = product == "xe9712"
    n_gpu = gpu_count(cfg)
    tdp = gpu_tdp(cfg)
    n_cpu = cfg.trays * 2 if liquid else 2
    cpu_tdp = C("tray_cpu_w") if liquid else float(cfg.cpu_tdp_w)
    fan_wall_w = 0.0 if liquid else fan_wall_pmax_w(product)
    nic_n = cfg.nics if product == "xe9680" else (0 if liquid else 2)
    base_w = (
        cfg.trays * C("tray_base_w") + C("nvswitch_trays") * C("nvswitch_tray_w")
        if liquid else C("dimm_bank_w") + C("base_w")
    )

    # Thermal positions: XE7745 = one per riser slot; XE9680 = one shared
    # zone; XE9712 = one per tray.
    n_pos = n_gpu if product == "xe7745" else (1 if product == "xe9680" else cfg.trays)

    powered_on = True
    alive_psus = PSU_COUNT.get(product, 0)
    rpm = C("fan_floor_pct")
    # Fan loop (DCI-098): None runs the default integral law inline.
    loop = None if cfg.fan_controller == "integral" else fan_loop(cfg)
    e_prev: float | None = None
    clamps = [1.0] * max(n_pos, 1)
    t_gpu = [env.inlet_c] * max(n_pos, 1)
    t_cpu = env.inlet_c
    coolant_supply = cfg.coolant_supply_c
    coolant_return = coolant_supply
    # The loop's settled rise, lagged like the return but apart from it, so a
    # supply step moves every tray's inlet without bending the trays' own rise.
    loop_rise = 0.0
    flow_lpm = float(cfg.coolant_flow_lpm)
    pump_degrade = 0.0
    restricted: set[int] = set()
    overcurrent_s = 0.0
    wasted_gpu_hours = 0.0
    shutdown_reason = ""

    trace: list[SimState] = []
    log: list[LogEntry] = []
    ei = 0
    peak_dc = 0.0
    peak_tokens = 0.0
    idle_dc = 0.0
    throttle_seconds = 0
    gpus_per_pos = n_gpu // max(n_pos, 1)
    counts = [gpus_per_pos] * max(n_pos, 1)
    alpha = C("dvfs_exponent")
    step_memo: dict[tuple, tuple[list[float], list[float], float]] = {}
    # Run sums for the pace summary.
    sum_sync = sum_indep = sum_min = 0.0
    sum_pos = [0.0] * max(n_pos, 1)
    pace_ticks = 0
    tokens_total = energy_j = wait_j = 0.0

    steps = int(scenario.duration_s / DT)
    for step in range(steps + 1):
        t = int(step * DT)

        while ei < len(events) and events[ei].at_s <= t:
            ev = events[ei]
            ei += 1
            if ev.action == "set-workload" and ev.workload is not None:
                wl = ev.workload.model_copy()
                log.append(LogEntry(t=t, severity="info", message="Workload changed"))
            elif ev.action == "set-inlet" and ev.value is not None:
                env.inlet_c = ev.value
                log.append(LogEntry(t=t, severity="info",
                                    message=f"Inlet air set to {ev.value:g} °C"))
            elif ev.action == "set-data-feed" and ev.value is not None:
                # The event sets a field the model bounds to 0-100; a value
                # outside it made the utilization negative and the power
                # law complex (tests/regressions/data-feed-below-zero.json).
                wl.data_feed_pct = max(0, min(100, int(ev.value)))
                log.append(LogEntry(
                    t=t, severity="warning" if ev.value < 60 else "info",
                    message=f"Data pipeline delivering {ev.value:g}% of demand",
                ))
            elif ev.action == "set-coolant-supply" and ev.value is not None:
                coolant_supply = ev.value
                log.append(LogEntry(
                    t=t, severity="warning" if ev.value > 35 else "info",
                    message=f"CDU supply temperature now {ev.value:g} °C",
                ))
            elif ev.action == "degrade-pump" and ev.value is not None:
                pump_degrade = min(0.9, max(0.0, ev.value))
                flow_lpm = cfg.coolant_flow_lpm * (1.0 - pump_degrade)
                log.append(LogEntry(
                    t=t, severity="warning",
                    message=f"Pump degraded — flow down {100 * pump_degrade:.0f}%",
                ))
            elif ev.action == "restrict-tray" and ev.index is not None:
                if 0 <= ev.index < n_pos:
                    restricted.add(ev.index)
                    log.append(LogEntry(
                        t=t, severity="warning",
                        message=f"Tray {ev.index + 1} coolant restricted",
                    ))
            elif ev.action == "kill-psu":
                if alive_psus > 0:
                    alive_psus -= 1
                    log.append(LogEntry(
                        t=t, severity="warning",
                        message="PSU failed — survivors carrying the load",
                    ))

        if powered_on:
            gpu_util = wl.gpu_pct / 100.0
            feed = wl.data_feed_pct / 100.0
            eff_util = gpu_util * min(1.0, feed)
            # A starved GPU busy-waits: most of the demanded-but-undelivered
            # utilization still burns power (tokens don't).
            power_util = eff_util + (gpu_util - eff_util) * C("stall_power_fraction")

            sync = wl.parallelism == "sync_training" and n_gpu > 0
            # Pace steering caps every position to the slowest one's power.
            applied = pace.steer(clamps) if sync and wl.pace_steering else clamps
            per_gpu_at = [
                _demand(C("gpu_idle_fraction"), tdp, power_util) * applied[p]
                for p in range(n_pos)
            ]
            # --- Pace (MODEL.md): this tick's clamps as clocks and steps ---
            barrier_w = 0.0
            if n_gpu:
                # The clamps move rarely, so the quadrature is remembered
                # per distinct input within this run.
                key = (tuple(applied), wl.mem_bound_fraction, wl.jitter_pct)
                if key not in step_memo:
                    step_memo[key] = pace.sync_step(
                        applied, counts, alpha, wl.mem_bound_fraction, wl.jitter_pct / 100.0,
                    )
                phis, times, t_step = step_memo[key]
                p_sync = 1.0 / t_step
                p_indep = pace.pace_independent(times, counts)
                slowest = max(range(n_pos), key=lambda p: (times[p], p))
                setter = slowest if times[slowest] > min(times) else None
                if sync:
                    # A GPU that finishes early busy-waits for the barrier at
                    # the same share of its power a starved GPU holds.
                    idle_w = C("gpu_idle_fraction") * tdp
                    waiting = [
                        applied[p] * (idle_w + C("stall_power_fraction") * (
                            _demand(C("gpu_idle_fraction"), tdp, power_util) - idle_w
                        ))
                        for p in range(n_pos)
                    ]
                    per_gpu_at, barrier_w = pace.barrier_power(
                        times, counts, per_gpu_at, waiting, t_step,
                    )
            else:
                phis, times, p_sync, p_indep, setter = [], [], 0.0, 0.0, None
            gpu_w = sum(w * gpus_per_pos for w in per_gpu_at) if n_gpu else 0.0
            cpu_w = n_cpu * _demand(
                C("cpu_idle_fraction"), cpu_tdp, wl.cpu_pct / 100.0
            )
            nic_w = nic_n * C("nic_w")
            pump_w = (
                C("pump_w_max") * (flow_lpm / 240.0) if liquid else 0.0
            )
            if liquid:
                # The rack has no fan wall, but the residual air share is
                # still moved by small tray fans. Their draw is a fixed
                # cost per watt of air-side heat, and it is heat itself,
                # so solve dc = subtotal + k·f·dc in closed form.
                subtotal = gpu_w + cpu_w + nic_w + base_w + pump_w
                dc = subtotal / (
                    1.0 - C("rack_air_mover_w_per_w") * C("residual_air_fraction")
                )
                fan_w = dc - subtotal
            else:
                fan_w = fan_wall_w * (rpm / 100.0) ** 3
                dc = gpu_w + cpu_w + nic_w + base_w + fan_w + pump_w

            # Wall side.
            if liquid:
                eff = 0.97  # busbar shelf conversion, single point
                capacity = cfg.shelf_capacity_kw * 1000.0
            else:
                capacity = alive_psus * cfg.psu_capacity_w
                eff = psu_efficiency(min(dc / max(capacity, 1.0), 1.2), supply_curve(cfg))
            ac = dc / eff if eff else 0.0
            if dc > C("psu_trip_fraction") * capacity:
                overcurrent_s += DT
                if overcurrent_s >= C("psu_trip_seconds"):
                    powered_on = False
                    shutdown_reason = (
                        "power-shelf overcurrent" if liquid else "PSU overcurrent trip"
                    )
                    log.append(LogEntry(
                        t=t, severity="critical",
                        message="Sustained overcurrent — power tripped, system off",
                    ))
            else:
                overcurrent_s = 0.0

            # --- Thermals -------------------------------------------------
            # seat_in[p] is the air (or coolant) position p is cooled by this
            # tick: a local of the loops below, kept so it can be reported.
            seat_in = [env.inlet_c] * max(n_pos, 1)
            if liquid:
                liquid_w = dc * (1.0 - C("residual_air_fraction"))
                air_w = dc - liquid_w
                m_dot = max(flow_lpm, 1.0) / 60.0 * water_density(coolant_supply)  # kg/s
                delta_t = liquid_w / (m_dot * C("water_cp"))
                # The loop's water volume lags the target return temp.
                target_return = coolant_supply + delta_t
                coolant_return += (target_return - coolant_return) * DT / C("coolant_tau")
                loop_rise += (delta_t - loop_rise) * DT / C("coolant_tau")
                # Parallel feeds: every tray takes in the supply water and
                # warms only its own share of the flow. The rack's liquid
                # heat (switch trays and pump included) is split over the
                # compute trays by their power, so the flow-weighted mix of
                # the tray outlets is the rack return.
                flows = tray_flows(m_dot, n_pos, restricted)
                other_w = (dc - gpu_w) / n_pos
                tray_w = [gpus_per_pos * w + other_w for w in per_gpu_at]
                tray_sum = sum(tray_w)
                for p in range(n_pos):
                    # This tray's rise as a multiple of the rack's.
                    ratio = (tray_w[p] / tray_sum) / (flows[p] / m_dot)
                    seat_in[p] = coolant_supply
                    # The cold plate sees the mean of inlet and outlet.
                    local = coolant_supply + loop_rise * ratio / 2.0
                    per_gpu = per_gpu_at[p]
                    t_ss = local + per_gpu * C("gpu_r_th_liquid")
                    t_gpu[p] += (t_ss - t_gpu[p]) * DT / C("gpu_tau")
                t_cpu_ss = coolant_return + 5.0
                t_cpu += (t_cpu_ss - t_cpu) * DT / C("cpu_tau")
            else:
                liquid_w = 0.0
                air_w = dc
                delta_t = 0.0
                coolant_return = coolant_supply
                loop_rise = 0.0
                cool = 0.35 + 0.65 * (rpm / 100.0)
                r_gpu_air = (
                    C("gpu_r_th_pcie") if product == "xe7745" else C("gpu_r_th_sxm")
                )
                for p in range(n_pos):
                    preheat = (
                        p * C("positional_preheat_c") if product == "xe7745" else C("hgx_preheat_c")
                    )
                    per_gpu = per_gpu_at[p]
                    seat_in[p] = env.inlet_c + preheat
                    t_ss = seat_in[p] + per_gpu * r_gpu_air / cool
                    t_gpu[p] += (t_ss - t_gpu[p]) * DT / C("gpu_tau")
                t_cpu_ss = env.inlet_c + (cpu_w / 2) * C("cpu_r_th") / cool
                t_cpu += (t_cpu_ss - t_cpu) * DT / C("cpu_tau")

            # --- Fan controller (air) ------------------------------------
            if not liquid and n_pos:
                err = max(max(t_gpu) - C("gpu_target_c"), t_cpu - C("cpu_target_c"))
                if loop is None:
                    # The default law: an integral controller (DCI-098).
                    rpm = max(C("fan_floor_pct"), min(100.0, rpm + C("fan_kp") * err))
                else:
                    # The part that owns the error, and its steady
                    # temperature as a function of fan speed (the same
                    # expressions as above, with rpm free).
                    hot = max(range(n_pos), key=lambda p: (t_gpu[p], -p))
                    gpu_owns = t_gpu[hot] - C("gpu_target_c") >= t_cpu - C("cpu_target_c")
                    if gpu_owns:
                        rise = per_gpu_at[hot] * r_gpu_air
                        base_c, target, tau = seat_in[hot], C("gpu_target_c"), C("gpu_tau")
                    else:
                        rise = (cpu_w / 2) * C("cpu_r_th")
                        base_c, target, tau = env.inlet_c, C("cpu_target_c"), C("cpu_tau")

                    def ss(u: float, _b: float = base_c, _r: float = rise) -> float:
                        return steady_air_c(_b, _r, u)

                    g_hat = 0.0
                    if loop.mode == "pi":
                        u_star = settling_speed(ss, target, C("fan_floor_pct"), 100.0)
                        g_hat = central_difference(ss, u_star, C("fan_ghat_delta_pct"))
                    if e_prev is None:
                        e_prev = err
                    rpm = fan_step(loop, rpm, err, e_prev, g_hat,
                                   C("fan_floor_pct"), 100.0, ti_s=tau)
                    e_prev = err

            # --- Throttle -------------------------------------------------
            was = sum(1 for c in clamps if c < 1.0)
            if liquid and coolant_return > C("coolant_throttle_c"):
                # Loop-level protection throttles every tray together.
                clamps = [max(C("clamp_floor"), c - 0.05) for c in clamps]
            for p in range(n_pos):
                if t_gpu[p] > C("gpu_throttle_c"):
                    clamps[p] = max(C("clamp_floor"), clamps[p] - 0.10)
                elif clamps[p] < 1.0 and t_gpu[p] < C("gpu_throttle_c") - 4 and (
                    not liquid or coolant_return < C("coolant_throttle_c") - 2
                ):
                    clamps[p] = min(1.0, clamps[p] + 0.05)
            now = sum(1 for c in clamps if c < 1.0)
            if now > was:
                which = (
                    "HGX board (all 8 GPUs together)" if product == "xe9680"
                    else f"{now} of {n_pos} positions"
                )
                log.append(LogEntry(t=t, severity="warning",
                                    message=f"GPU throttling engaged — {which}"))

            if liquid and coolant_return >= C("coolant_trip_c"):
                powered_on = False
                shutdown_reason = "coolant over temperature"
                log.append(LogEntry(
                    t=t, severity="critical",
                    message="Coolant return over limit — rack emergency power-off",
                ))
            if not liquid and alive_psus == 0:
                powered_on = False
                shutdown_reason = "all PSUs lost"
                log.append(LogEntry(t=t, severity="critical",
                                    message="No PSU remaining — power lost"))
        else:
            gpu_w = cpu_w = nic_w = fan_w = pump_w = 0.0
            sync = False
            phis, times, p_sync, p_indep, setter, barrier_w = [], [], 0.0, 0.0, None, 0.0
            dc = ac = 0.0
            eff = 0.0
            eff_util = 0.0
            liquid_w = air_w = 0.0
            delta_t = 0.0
            coolant_return = coolant_supply
            loop_rise = 0.0
            rpm = 0.0
            # Dark: no preheat and no loop rise, only the room or the supply.
            seat_in = [coolant_supply if liquid else env.inlet_c] * max(n_pos, 1)
            for p in range(n_pos):
                t_gpu[p] += (env.inlet_c - t_gpu[p]) * DT / C("gpu_tau")
            t_cpu += (env.inlet_c - t_cpu) * DT / C("cpu_tau")

        # --- Performance ledger ------------------------------------------
        # Independent replicas keep the original ledger: throughput follows
        # the mean power clamp. Synchronous training runs at the pace of the
        # slowest GPU's expected step.
        mean_clamp = p_sync if sync else sum(clamps) / len(clamps)
        tokens = (
            n_gpu * C("tokens_per_gpu") * eff_util * mean_clamp
            if powered_on else 0.0
        )
        demanded = wl.gpu_pct / 100.0 if powered_on else 0.0
        delivered = eff_util * mean_clamp if powered_on else 0.0
        if powered_on and n_gpu:
            pace_ticks += 1
            sum_sync += p_sync
            sum_indep += p_indep
            sum_min += min(1.0 / x for x in times)
            for p in range(n_pos):
                sum_pos[p] += 1.0 / times[p]
        tokens_total += tokens * DT
        energy_j += dc * DT
        wait_j += barrier_w * DT
        wasted_gpu_hours += n_gpu * max(0.0, demanded - delivered) * DT / 3600.0
        it_w = dc - fan_w - pump_w
        overhead = (fan_w + pump_w) / it_w * 100.0 if it_w > 0 else 0.0

        gpus_throttled = (
            sum(gpus_per_pos if product != "xe9680" else 8
                for p in range(n_pos) if clamps[p] < 1.0)
            if powered_on and n_gpu else 0
        )
        if powered_on and gpus_throttled:
            throttle_seconds += 1
        peak_dc = max(peak_dc, dc)
        peak_tokens = max(peak_tokens, tokens)
        if t == 0:
            idle_dc = dc

        amb = env.inlet_c
        off = not powered_on
        if product == "xe7745":
            region_temps = {
                "fanwall": round(amb + 2 if not off else amb, 1),
                "cpu1": round(t_cpu, 1),
                "cpu2": round(t_cpu, 1),
                "dimm": round(amb if off else max(amb, t_cpu - 20), 1),
                "nvme": round(amb if off else amb + 10, 1),
                "psu": round(amb if off else amb + 15, 1),
                "idrac": round(amb if off else amb + 8, 1),
                **{f"gpu-{p}": round(t_gpu[p] if p < n_pos else amb, 1)
                   for p in range(8)},
            }
        elif product == "xe9680":
            region_temps = {
                "nvme": round(amb if off else amb + 10, 1),
                "fanwall": round(amb + 2 if not off else amb, 1),
                "cpu": round(t_cpu, 1),
                "dimm": round(amb if off else max(amb, t_cpu - 20), 1),
                "hgx": round(t_gpu[0], 1),
                "nvswitch": round(amb if off else max(amb, t_gpu[0] - 8), 1),
                "nic": round(amb if off else amb + 18, 1),
                "psu": round(amb if off else amb + 15, 1),
                "idrac": round(amb if off else amb + 8, 1),
            }
        else:
            def tray_temp(i: int) -> float:
                # Each drawn block stands for a quarter of the trays and
                # shows its hottest, so one starved tray is never hidden.
                group = [t_gpu[p] for p in range(n_pos) if p * 4 // n_pos == i]
                return max(group) if group else t_gpu[min(i, n_pos - 1)]
            region_temps = {
                "shelf": round(amb if off else amb + 12, 1),
                "rmc": round(amb if off else amb + 8, 1),
                "nvsw": round(amb if off else coolant_return + 8, 1),
                "cdu": round(coolant_supply, 1),
                "manifold-supply": round(coolant_supply, 1),
                "manifold-return": round(coolant_return, 1),
                **{f"tray-{i}": round(tray_temp(i), 1)
                   for i in range(4)},
            }

        trace.append(SimState(
            t=t,
            powered_on=powered_on,
            cpu_power_w=round(cpu_w, 1),
            gpu_power_w=round(gpu_w, 1),
            nic_power_w=round(nic_w, 1),
            # The tick that trips still drew its base load; only a system
            # that was already dark draws none.
            base_power_w=round(base_w if dc > 0 else 0.0, 1),
            fan_power_w=round(fan_w, 1),
            pump_power_w=round(pump_w, 1),
            dc_power_w=round(dc, 1),
            ac_power_w=round(ac, 1),
            psu_efficiency=round(eff, 4),
            alive_psus=alive_psus,
            gpu_temp_hot_c=round(max(t_gpu), 2) if n_pos else round(amb, 2),
            gpu_temp_cool_c=round(min(t_gpu), 2) if n_pos else round(amb, 2),
            cpu_temp_c=round(t_cpu, 2),
            gpus_throttled=gpus_throttled,
            liquid_watts=round(liquid_w, 1),
            air_watts=round(air_w, 1),
            coolant_supply_c=round(coolant_supply, 2),
            coolant_return_c=round(coolant_return, 2),
            coolant_delta_t_c=round(delta_t, 2),
            flow_lpm=round(flow_lpm if (liquid and powered_on) else 0.0, 1),
            fan_rpm_pct=round(rpm, 1),
            effective_gpu_util_pct=round(100 * eff_util * mean_clamp, 1),
            tokens_per_s=round(tokens, 1),
            gpu_hours_wasted=round(wasted_gpu_hours, 3),
            cooling_overhead_pct=round(overhead, 2),
            region_temps=region_temps,
            pace_sync=round(p_sync, 6),
            pace_independent=round(p_indep, 6),
            pace_setter_position=setter,
            clock_by_position=[round(x, 6) for x in phis],
            pace_by_position=[round(1.0 / x, 6) for x in times],
            barrier_wait_w=round(barrier_w, 1),
            joules_per_token=round(dc / tokens, 4) if tokens > 0 else 0.0,
            seat_inlet_c=[round(seat_in[p], 2) for p in range(n_pos)],
            seat_headroom_c=[
                round(C("gpu_throttle_c") - t_gpu[p], 2) for p in range(n_pos)
            ],
        ))

    # --- Solder-wear ledger (post-processing; MODEL.md section 2) ----------
    # The hottest GPU's series, counted on every prefix so the counter grows
    # during playback. Nothing above reads these fields.
    closed_ref, open_ref, wear_per_day = fatigue_prefix(
        [st.gpu_temp_hot_c for st in trace], scenario.solder,
    )
    for st, c_ref, o_ref in zip(trace, closed_ref, open_ref):
        st.fatigue_closed_ref = round(c_ref, 6)
        st.fatigue_open_ref = round(o_ref, 6)

    last = trace[-1]
    summary = Summary(
        peak_dc_w=round(peak_dc, 1),
        steady_dc_w=last.dc_power_w,
        idle_dc_w=round(idle_dc, 1),
        peak_tokens_per_s=round(peak_tokens, 1),
        gpu_hours_wasted=round(wasted_gpu_hours, 3),
        throttle_seconds=throttle_seconds,
        shutdown=not last.powered_on,
        shutdown_reason=shutdown_reason,
        straggler_loss_pct=round(100.0 * (1.0 - sum_sync / sum_indep), 3) if sum_indep else 0.0,
        limit_cycle_loss_pct=(
            round(100.0 * (1.0 - sum_min / min(sum_pos)), 3) if pace_ticks else 0.0
        ),
        tokens_total=round(tokens_total, 1),
        joules_per_token=round(energy_j / tokens_total, 4) if tokens_total > 0 else 0.0,
        barrier_wait_wh=round(wait_j / 3600.0, 2),
        **_steering_optimum(cfg, wl, env, powered_on),
        wear_ref_cycles_per_day=round(wear_per_day, 6),
    )
    return trace, log, summary
