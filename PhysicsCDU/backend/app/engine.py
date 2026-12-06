"""Pure physics engine for the PowerCool CDU / PowerRack / IRC twin.

``simulate(scenario)`` returns the deterministic timestepped trace of the
loop: facility water in, heat exchanger, pumped rack coolant out to the
tray banks and back — with the Integrated Rack Controller deciding what
happens when the loop can't keep up. Same purity rule as every twin in
this repo: no FastAPI, no IO, no timers, no randomness — the frontend
owns the playback clock, and each ``SimState`` is plain data.

The identities that hold by construction and are asserted in the tests, in
the house style of the IR7000 heat balance:

* **The rack loop carries the IT heat, every tick**: IT heat equals ṁ·cp·ΔT
  on the secondary loop.
* **The facility loop carries it away, less what the coolant is storing**:
  ṁ·cp·ΔT on the primary loop equals the heat crossing the exchanger, and
  IT heat = exchanger heat + ``storage_kw``, where the storage term is the
  loop inventory's heat capacity times the rate its temperature is changing.
  At steady state storage is zero and the three numbers are equal, which is
  what a CDU is for.
* **The exchanger obeys its own rate equation, every tick**: the heat that
  crosses equals UA × the log-mean temperature difference of the four
  temperatures the trace reports.

The heat exchanger is a counterflow effectiveness-NTU model (``hx.py``)
whose conductance depends on both flows and on fouling. A control valve on
the facility side throttles facility water to hold the coolant supply at
max(setpoint, dew point + margin); when the valve is wide open and the supply
still runs warm, the supply floats above the setpoint by the exchanger's
approach. ``PhysicsCDU/MODEL.md`` has the derivation and its limits.

Simplifications, stated honestly: the coolant inventory is one well-mixed
volume downstream of the exchanger (its temperature is the supply
temperature), transport around the loop is instant, the valve controller is
ideal (it takes whatever position puts the supply on target at the next tick,
if any position can), pump heat is not added to the coolant, and the
condensation guard lifts the supply at once without being charged to the
ledger. Correct relationships and orders of magnitude, not CFD.
"""

from __future__ import annotations

from . import hx
from .constants import value as C
from .models import (
    LogEntry,
    Scenario,
    SimState,
    Summary,
)

DT = 1.0  # sim timestep, seconds — fixed; playback pacing is the frontend's

AMBIENT_C = 24.0
MAX_BANKS = 6
SUPPLY_RUNAWAY_C = 95.0


def pump_flow_lpm(pumps_alive: int, setpoint_lpm: float) -> tuple[float, float]:
    """(delivered flow L/min, per-pump speed fraction).

    Parallel pumps on a shared system curve add flow sublinearly:
    Q_max(k) = Q_single · k^0.65. The controller runs the pumps at
    whatever speed hits the flow setpoint, clamped at 100%.
    """
    if pumps_alive <= 0:
        return 0.0, 0.0
    q_max = C("pump_single_flow_lpm") * pumps_alive ** C("pump_parallel_exponent")
    flow = min(setpoint_lpm, q_max)
    speed = flow / q_max
    return flow, speed


def chip_resistance(flow_lpm: float) -> float:
    """Cold-plate resistance (K per kW of bank heat) at this loop flow.

    r = r₀·[f + (1 − f)·(flow₀/flow)^m]: a conduction share f (die, thermal
    interface, plate base) that flow cannot touch, and a convective share
    that follows the coolant's film coefficient in the plate channels.
    """
    r0 = C("r_chip_k_per_kw")
    f = C("r_chip_conduction_fraction")
    if flow_lpm <= 0:
        return r0
    ratio = C("flow_nominal_lpm") / flow_lpm
    return r0 * (f + (1.0 - f) * ratio ** C("r_chip_flow_exponent"))


def loop_heat_capacity() -> float:
    """kJ/K of everything that must warm for the supply to warm: the coolant
    inventory and the exchanger's plate pack."""
    return (C("loop_volume_l") * C("rho_pg25") * C("cp_pg25")
            + C("hx_metal_kg") * C("c_steel"))


def facility_design_rate() -> float:
    """kW/K the facility branch carries with the valve wide open: the rated
    heat at the design temperature rise."""
    return C("hx_rated_kw") / C("fac_design_dt_c")


def exchanger_ua(flow_lpm: float, c_p: float, fouling_pct: float) -> float:
    """UA (kW/K) at this coolant flow, facility capacity rate and fouling.
    Fouling is entered as a percentage of the clean design resistance."""
    ua0 = C("hx_ua0_kw_per_k")
    return hx.conductance(
        ua0,
        flow_lpm / C("flow_nominal_lpm"),
        c_p / facility_design_rate(),
        split=(C("hx_split_secondary"), C("hx_split_primary"),
               C("hx_split_wall")),
        exponent=C("hx_film_exponent"),
        fouling_k_per_kw=fouling_pct / 100.0 / ua0,
    )


def bank_heat_kw(util_frac: float, cap: float) -> float:
    """One tray bank's liquid heat at the given utilization and IRC cap."""
    idle = C("group_idle_fraction")
    return C("group_kw") * (idle + (1.0 - idle) * util_frac) * cap


def simulate(scenario: Scenario) -> tuple[list[SimState], list[LogEntry], Summary]:
    cfg = scenario.config
    env = scenario.environment.model_copy()
    util = scenario.workload.util_pct / 100.0
    min_supply = float(cfg.min_supply_c)
    events = sorted(scenario.events, key=lambda e: e.at_s)

    cp_pg = C("cp_pg25")
    rho_pg = C("rho_pg25")
    cp_w = C("cp_water")
    rho_w = C("rho_water")
    c_p_design = facility_design_rate()
    m_loop = loop_heat_capacity()
    flow_cap_pct = float(env.facility_flow_pct)
    fouling_pct = float(env.hx_fouling_pct)
    dew_margin = C("dew_margin_c")
    target = C("chip_target_c")
    trip_c = C("chip_trip_c")

    # Mutable machine state.
    present = [i < cfg.tray_groups for i in range(MAX_BANKS)]
    tripped = [False] * MAX_BANKS
    sustain = [0.0] * MAX_BANKS
    dead_pumps: set[int] = set()
    cap = 1.0
    floor0 = max(min_supply, env.dew_point_c + dew_margin)
    supply = max(env.facility_supply_c, floor0)
    # Silicon starts idling on the coolant, not at room air: a cold plate
    # cannot hold a chip below the liquid flowing through it.
    chip = supply
    was_capping = False
    floor_was_active = False
    valve_was_saturated = False

    trace: list[SimState] = []
    log: list[LogEntry] = []
    ei = 0
    peak_it = 0.0
    peak_chip = 0.0
    min_cap = 1.0
    capped_seconds = 0
    delivered_kwh = 0.0

    steps = int(scenario.duration_s / DT)
    for step in range(steps + 1):
        t = int(step * DT)

        # Apply due events.
        while ei < len(events) and events[ei].at_s <= t:
            ev = events[ei]
            ei += 1
            if ev.action == "set-util" and ev.value is not None:
                util = max(0.0, min(1.0, ev.value / 100.0))
                log.append(LogEntry(t=t, severity="info",
                                    message=f"Utilization set to {ev.value:g}%"))
            elif ev.action == "set-facility-supply" and ev.value is not None:
                log.append(LogEntry(
                    t=t, severity="warning" if ev.value > env.facility_supply_c
                    else "info",
                    message=f"Facility supply water now {ev.value:g} °C",
                ))
                env.facility_supply_c = ev.value
            elif ev.action == "set-dew-point" and ev.value is not None:
                env.dew_point_c = ev.value
                log.append(LogEntry(t=t, severity="info",
                                    message=f"Room dew point now {ev.value:g} °C"))
            elif ev.action == "set-min-supply" and ev.value is not None:
                min_supply = ev.value
                log.append(LogEntry(
                    t=t, severity="info",
                    message=f"Minimum-supply setpoint now {ev.value:g} °C",
                ))
            elif ev.action == "set-facility-flow-cap" and ev.value is not None:
                new = max(10.0, min(100.0, ev.value))
                log.append(LogEntry(
                    t=t, severity="warning" if new < flow_cap_pct else "info",
                    message="Facility branch can now deliver at most "
                            f"{new:g}% of its design flow",
                ))
                flow_cap_pct = new
            elif ev.action == "set-fouling" and ev.value is not None:
                new = max(0.0, min(400.0, ev.value))
                log.append(LogEntry(
                    t=t, severity="warning" if new > fouling_pct else "info",
                    message="Heat-exchanger fouling now adds "
                            f"{new:g}% to its clean resistance",
                ))
                fouling_pct = new
            elif ev.action == "fail-pump" and ev.index is not None:
                if 0 <= ev.index < cfg.pumps and ev.index not in dead_pumps:
                    dead_pumps.add(ev.index)
                    log.append(LogEntry(
                        t=t, severity="warning",
                        message=f"Pump {ev.index + 1} failed — survivors "
                                "ramping to hold flow",
                    ))
            elif ev.action == "restore-pump" and ev.index is not None:
                if ev.index in dead_pumps:
                    dead_pumps.discard(ev.index)
                    log.append(LogEntry(t=t, severity="info",
                                        message=f"Pump {ev.index + 1} restored"))
            elif ev.action == "add-tray-group":
                for i in range(MAX_BANKS):
                    if not present[i]:
                        present[i] = True
                        tripped[i] = False
                        sustain[i] = 0.0
                        log.append(LogEntry(
                            t=t, severity="info",
                            message=f"Tray bank {i + 1} installed "
                                    f"(+{C('group_kw'):g} kW of load)",
                        ))
                        break
                else:
                    # A click that changes nothing still says why.
                    log.append(LogEntry(
                        t=t, severity="info",
                        message=f"No free slot — all {MAX_BANKS} tray banks "
                                "are already installed",
                    ))
            elif ev.action == "remove-tray-group":
                for i in reversed(range(MAX_BANKS)):
                    if present[i]:
                        present[i] = False
                        log.append(LogEntry(t=t, severity="info",
                                            message=f"Tray bank {i + 1} removed"))
                        break

        # --- Hydraulics ---------------------------------------------------
        pumps_alive = cfg.pumps - len(dead_pumps)
        flow, speed = pump_flow_lpm(pumps_alive, cfg.flow_setpoint_lpm)
        pump_kw = pumps_alive * C("pump_max_kw") * speed ** 3
        m_dot_sec = flow / 60.0 * rho_pg  # kg/s

        # --- Heat in ---------------------------------------------------------
        online = [i for i in range(MAX_BANKS) if present[i] and not tripped[i]]
        n_present = sum(present)
        q_it = sum(bank_heat_kw(util, cap) for _ in online)

        # --- Condensation guard (instant, and before anything is read) ----
        dew_floor = env.dew_point_c + dew_margin
        target_c = max(min_supply, dew_floor)
        supply = min(max(supply, dew_floor), SUPPLY_RUNAWAY_C)

        # --- Heat exchanger and the facility valve -------------------------
        c_s = m_dot_sec * cp_pg                      # kW/K, rack loop
        c_p_avail = c_p_design * flow_cap_pct / 100.0  # kW/K, valve wide open

        def rate_at(c_p: float, _flow: float = flow, _c_s: float = c_s,
                    _foul: float = fouling_pct) -> float:
            return hx.transfer_rate(_c_s, c_p, exchanger_ua(_flow, c_p, _foul))

        if flow > 0:
            sec_ret = supply + q_it / c_s
            drive = sec_ret - env.facility_supply_c   # K between the inlets
            g_open = rate_at(c_p_avail)
            # Where the supply settles with the valve wide open, and so the
            # coldest supply this exchanger can hold at this heat.
            approach_open = q_it * (1.0 / g_open - 1.0 / c_s)
            supply_ss = min(max(env.facility_supply_c + approach_open,
                                target_c), SUPPLY_RUNAWAY_C)
            # Heat the valve wants across the plates: the IT heat, plus
            # whatever puts the inventory on target by the next tick.
            q_want = q_it + m_loop * (supply - target_c) / DT
            if drive <= 0.0 or q_want <= 0.0:
                c_p, saturated, q_hx = 0.0, False, 0.0
            else:
                c_p, saturated = hx.solve_primary(
                    q_want / drive, c_s, c_p_avail, rate_at)
                q_hx = rate_at(c_p) * drive
            hx_out = sec_ret - q_hx / c_s
            storage = q_it - q_hx
            next_supply = supply + storage * DT / m_loop
        else:
            # No coolant moving: nothing reaches the exchanger. The plates
            # and whatever coolant sits in them head for the runaway limit.
            sec_ret = supply
            hx_out = supply
            c_p, saturated, q_hx = 0.0, False, 0.0
            storage = q_it
            supply_ss = SUPPLY_RUNAWAY_C if q_it > 0 else supply
            tau0 = m_loop / (C("flow_nominal_lpm") / 60.0 * rho_pg * cp_pg)
            next_supply = supply + (supply_ss - supply) * DT / tau0

        ua_now = exchanger_ua(flow, c_p, fouling_pct) if c_p > 0 else 0.0
        c_min = min(c_s, c_p)
        ntu = ua_now / c_min if c_min > 0 else 0.0
        eps = (hx.effectiveness(ntu, c_min / max(c_s, c_p))
               if c_min > 0 else 0.0)
        fac_dt = q_hx / c_p if c_p > 0 else 0.0
        fac_ret = env.facility_supply_c + fac_dt
        fac_flow_lpm = c_p / cp_w / rho_w * 60.0
        valve_pct = 100.0 * c_p / c_p_design

        # The valve is "holding" when it is throttled to keep the supply up
        # at the target; the log says which of the two floors it is holding.
        floor_active = flow > 0 and q_it > 0 and not saturated
        if floor_active and not floor_was_active:
            reason = ("condensation guard" if dew_floor >= min_supply
                      else "supply setpoint")
            log.append(LogEntry(
                t=t, severity="info",
                message="Facility valve throttling to hold supply at "
                        f"{target_c:g} °C ({reason})",
            ))
        floor_was_active = floor_active
        if saturated and not valve_was_saturated:
            falls_short = supply_ss > target_c + 0.01
            log.append(LogEntry(
                t=t, severity="warning" if falls_short else "info",
                message=(
                    "Facility valve wide open. The exchanger cannot hold "
                    f"{target_c:g} °C at this heat: supply is heading for "
                    f"{supply_ss:.1f} °C"
                    if falls_short else
                    "Facility valve wide open, pulling the supply down to "
                    f"{target_c:g} °C"
                ),
            ))
        valve_was_saturated = saturated

        # --- Silicon ---------------------------------------------------------
        r_chip = chip_resistance(flow)
        if online and m_dot_sec > 0:
            q_bank = q_it / len(online)
            chip_ss = supply + q_it / (2.0 * c_s) + q_bank * r_chip
        elif online:
            chip_ss = SUPPLY_RUNAWAY_C
        else:
            chip_ss = supply if n_present else AMBIENT_C
        chip += (chip_ss - chip) * DT / C("tau_chip_s")

        # --- IRC policy --------------------------------------------------------
        if cfg.policy == "coordinated":
            err = chip - target
            if err > 0.25:
                cap = max(C("cap_floor"), cap - C("cap_kp") * err * DT)
            elif err < -0.75 and cap < 1.0:
                cap = min(1.0, cap + C("cap_recover_per_s") * DT)
        else:
            cap = 1.0
            for i in online:
                if chip > trip_c:
                    sustain[i] += DT
                    if sustain[i] >= (C("trip_sustain_base_s")
                                      + C("trip_sustain_step_s") * i):
                        if not any(tripped):
                            # Every bank shows the same hottest-silicon
                            # reading, so the order of trips needs saying.
                            log.append(LogEntry(
                                t=t, severity="info",
                                message="Banks share one silicon reading "
                                        "in this model; their trip timers "
                                        "are staggered "
                                        f"{C('trip_sustain_step_s'):g} s "
                                        "apart to stand in for position "
                                        "and part-to-part spread, so bank "
                                        "1 always goes first",
                            ))
                        tripped[i] = True
                        log.append(LogEntry(
                            t=t, severity="critical",
                            message=f"Tray bank {i + 1} hit its own trip "
                                    f"({trip_c:g} °C) and powered off",
                        ))
                else:
                    sustain[i] = 0.0

        capping = cap < 0.999
        if capping and not was_capping:
            log.append(LogEntry(
                t=t, severity="warning",
                message="IRC shedding load — power caps engaged across "
                        "all tray banks",
            ))
        elif was_capping and not capping:
            log.append(LogEntry(t=t, severity="info",
                                message="IRC caps released — margin restored"))
        was_capping = capping

        # --- Bookkeeping ---------------------------------------------------------
        peak_it = max(peak_it, q_it)
        peak_chip = max(peak_chip, chip)
        min_cap = min(min_cap, cap)
        if capping:
            capped_seconds += 1
        delivered_kwh += q_it * DT / 3600.0
        trips = sum(tripped)

        region_temps = {
            "facility-plant": round(env.facility_supply_c, 1),
            "pipe-fac-supply": round(env.facility_supply_c, 1),
            "pipe-fac-return": round(fac_ret, 1),
            "hx": round((env.facility_supply_c + fac_ret + sec_ret + hx_out) / 4.0, 1),
            "irc": 28.0,
            **{f"pump-{i}": round(AMBIENT_C if (i in dead_pumps or i >= cfg.pumps)
                                  else sec_ret + 1.0, 1)
               for i in range(3)},
            "pipe-sec-supply": round(supply, 1),
            "pipe-sec-return": round(sec_ret, 1),
            "manifold-supply": round(supply, 1),
            "manifold-return": round(sec_ret, 1),
            **{f"tray-{i}": round(
                chip if (present[i] and not tripped[i])
                else (28.0 if tripped[i] else AMBIENT_C), 1)
               for i in range(MAX_BANKS)},
        }

        trace.append(SimState(
            t=t,
            it_load_kw=round(q_it, 2),
            heat_removed_kw=round(q_hx, 2),
            storage_kw=round(storage, 2),
            it_to_facility_kw=round(min(q_it, q_hx), 2),
            storage_in_kw=round(max(storage, 0.0), 2),
            storage_out_kw=round(max(-storage, 0.0), 2),
            hx_load_pct=round(100.0 * q_it / C("hx_rated_kw"), 1),
            fac_supply_c=round(env.facility_supply_c, 2),
            fac_return_c=round(fac_ret, 2),
            fac_flow_lpm=round(fac_flow_lpm, 1),
            sec_supply_c=round(supply, 2),
            sec_return_c=round(sec_ret, 2),
            sec_flow_lpm=round(flow, 1),
            hx_out_c=round(hx_out, 2),
            approach_c=round(hx_out - env.facility_supply_c, 2),
            hot_end_gap_c=round(sec_ret - fac_ret, 2),
            fac_dt_c=round(fac_dt, 2),
            fac_valve_pct=round(valve_pct, 1),
            fac_valve_saturated=saturated,
            fac_flow_cap_pct=round(flow_cap_pct, 1),
            fouling_pct=round(fouling_pct, 1),
            ua_kw_per_k=round(ua_now, 3),
            hx_ntu=round(ntu, 3),
            hx_effectiveness=round(eps, 4),
            r_chip_k_per_kw=round(r_chip, 4),
            sec_supply_steady_c=round(supply_ss, 2),
            pump_speed_pct=round(100.0 * speed, 1),
            pumps_alive=pumps_alive,
            pump_power_kw=round(pump_kw, 2),
            groups_present=n_present,
            groups_online=len(online),
            bank_status=[
                ("tripped" if tripped[i] else "online") if present[i] else "absent"
                for i in range(MAX_BANKS)
            ],
            trips=trips,
            cap_pct=round(100.0 * cap, 1),
            capping=capping,
            chip_temp_c=round(chip, 2),
            chip_steady_c=round(chip_ss, 2),
            delivered_kwh=round(delivered_kwh, 3),
            dew_margin_c=round(supply - env.dew_point_c, 2),
            floor_active=floor_active,
            region_temps=region_temps,
        ))
        supply = next_supply

    last = trace[-1]
    summary = Summary(
        peak_it_kw=round(peak_it, 1),
        steady_it_kw=last.it_load_kw,
        peak_chip_c=round(peak_chip, 2),
        min_cap_pct=round(100.0 * min_cap, 1),
        capped_seconds=capped_seconds,
        trips=last.trips,
        delivered_kwh=round(delivered_kwh, 3),
    )
    return trace, log, summary
