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

from twinkit import fluids

from . import hx
from . import manifold as mf
from . import npsh as ns
from . import ridethrough as rt
from . import strainer as st
from .constants import COOLANT, MANIFOLD_CONSTANTS, value as C
from .models import (
    LogEntry,
    Scenario,
    SimState,
    Summary,
)

DT = 1.0  # sim timestep, seconds — fixed; playback pacing is the frontend's

AMBIENT_C = 24.0
MAX_BANKS = 6
MIN_FACILITY_L = 1.0  # litres of stored water below which there is none
SUPPLY_RUNAWAY_C = 95.0
ZERO_C = 0.0  # the datum for heat held in the facility water
#: One kelvin: turns a temperature into the plain number of degrees the
#: coolant table is indexed by.
KELVIN = 1.0
#: The coolant table's own range (Dow's rows, 10 to 120 °C). The engine never
#: reads outside it: the supply sits between 15 °C (the lowest setpoint) and
#: the 95 °C runaway limit, and the clamp below is a guard, not a model.
COOLANT_LO_C, COOLANT_HI_C = fluids.t_range(COOLANT)
#: Unit carriers for the manifold's boundary (DCI-068): ``manifold.py``
#: works in plain SI numbers, so a flow crosses as ``flow / LPM`` and a
#: pressure comes back as ``dp * KPA`` (declared in tests/test_units.py).
LPM = 1.0
KPA = 1.0
MM = 1.0
METRE = 1.0
LITRE = 1.0


def _mc(name: str) -> float:
    return MANIFOLD_CONSTANTS[name].value


def manifold_rig(man) -> mf.Rig:  # type: ignore[no-untyped-def]
    """The fixed part of a scenario's manifold, as plain numbers."""
    return mf.rig(man.layout, man.header_d_mm / MM, man.tap_pitch_m / METRE,
                  man.k_tee, man.header_scale, man.branch_dp_kpa / KPA,
                  _mc("manifold_bank_design_lpm"),
                  _mc("manifold_feed_dp_kpa"),
                  C("flow_nominal_lpm") / LPM,
                  _mc("manifold_pump_ratio"))


def twin_pump_curve(k: int) -> mf.PumpSet:
    """The CDU's pump curve, calibrated on the default manifold with a full
    rack of six clean banks at the design coolant temperature: one pump
    alone gives ``pump_single_flow_lpm`` and ``manifold_pump_ratio``
    reproduces the k^0.65 law at two pumps (``spec_manifold.md``)."""
    from .models import Manifold
    r = manifold_rig(Manifold())
    design = mf.network(r, MAX_BANKS, (C("coolant_design_c") - ZERO_C) / KELVIN,
                        [1.0] * MAX_BANKS)
    return mf.pump_set(r, design, C("pump_single_flow_lpm") / LPM, k)


def pump_flow_lpm(pumps_alive: int, setpoint_lpm: float,
                  reach: float = 1.0) -> tuple[float, float]:
    """(delivered flow L/min, per-pump speed fraction).

    Parallel pumps on a shared system curve add flow sublinearly:
    Q_max(k) = Q_single · k^0.65. The controller runs the pumps at
    whatever speed hits the flow setpoint, clamped at 100%. ``reach`` is what a
    clogged strainer leaves of that maximum (``strainer.flow_factor``).
    """
    if pumps_alive <= 0:
        return 0.0, 0.0
    q_max = C("pump_single_flow_lpm") * pumps_alive ** C("pump_parallel_exponent")
    q_max = q_max * reach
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


def coolant_properties(t_c: float) -> tuple[float, float]:
    """(density kg/L, specific heat kJ/(kg·K)) of the rack coolant at
    ``t_c`` °C, read from the shared table (``twinkit.fluids``, DCI-125).

    Written as the design-point constant times the table's ratio to it, so
    that each figure keeps its unit: ``rho_pg25`` and ``cp_pg25`` are the
    table read at ``coolant_design_c``, and at that temperature the ratio is
    exactly one."""
    t = min(max(t_c, COOLANT_LO_C), COOLANT_HI_C)
    x = (t - ZERO_C) / KELVIN
    x0 = (C("coolant_design_c") - ZERO_C) / KELVIN
    rho = C("rho_pg25") * (fluids.rho(COOLANT, x) / fluids.rho(COOLANT, x0))
    cp = C("cp_pg25") * (fluids.cp(COOLANT, x) / fluids.cp(COOLANT, x0))
    return rho, cp


def loop_heat_capacity(t_c: float) -> float:
    """kJ/K of everything that must warm for the supply to warm: the coolant
    inventory at ``t_c`` °C and the exchanger's plate pack."""
    rho, cp = coolant_properties(t_c)
    return (C("loop_volume_l") * rho * cp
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


def facility_heat_capacity(volume_l: float) -> float:
    """kJ/K of the facility water that keeps circulating after the chillers
    stop."""
    return volume_l * C("rho_water") * C("cp_water")


def bank_plate_capacity() -> float:
    """kJ/K of one bank's cold plates and silicon, the only thing a bank has
    left when the coolant stops: the chip time constant over the plate
    resistance."""
    return C("tau_chip_s") / C("r_chip_k_per_kw")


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

    cp_w = C("cp_water")
    rho_w = C("rho_water")
    c_p_design = facility_design_rate()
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

    # Ride-through state (DCI-108). Nothing here is touched, and nothing the
    # trace reports changes, until a chiller-trip or utility-loss event.
    outage = False            # the chillers are stopped right now
    outage_seen = False       # an outage has happened in this run
    outage_at = 0
    restart_at = 0.0          # when the plant is expected back
    cdu_pumps_dark = False
    fac_pumps_dark = False
    c_fac = facility_heat_capacity(env.facility_volume_l)
    # Under a litre is no stored water. Without this a vanishing volume
    # divides to an infinite facility temperature.
    if env.facility_volume_l < MIN_FACILITY_L:
        c_fac = 0.0 * c_fac
    rho_c_w = rho_w * cp_w    # kJ/(L·K)
    fac_c = float(env.facility_supply_c)   # mixed volume's temperature
    layers: list[list[float]] = []         # stratified: [litres, °C], outlet first
    fresh_l = 0.0             # litres not yet through the exchanger once
    flat_cap: float | None = None
    solve_flat = False
    rated_c = C("c7000_max_facility_c")
    work_s = 0.0
    first_ride: float | None = None
    first_rated: float | None = None
    target_at: int | None = None
    limit_at: int | None = None
    trip_at: int | None = None
    announce = False

    # The manifold (DCI-068). None: one stream, every line below that reads
    # it is skipped, and the trace is the trace from before it existed.
    man = (scenario.manifold if scenario.manifold is not None
           and scenario.manifold.enabled else None)
    branch_factor = [1.0] * MAX_BANKS
    chips = [chip] * MAX_BANKS
    man_rig: mf.Rig | None = None
    man_start: tuple[float, ...] | None = None
    orifices: list[float] | None = None
    pump_curve: mf.PumpSet | None = None
    if man is not None:
        branch_factor = [float(x) for x in man.branch_factor]
        man_rig = manifold_rig(man)
        if man.closure == "curve":
            pump_curve = twin_pump_curve(cfg.pumps)
        if man.balance:
            n0 = cfg.tray_groups
            clean = mf.network(man_rig, n0, (supply - ZERO_C) / KELVIN,
                               [1.0] * n0)
            q_bank = cfg.flow_setpoint_lpm / LPM * mf.LPM / n0
            orifices, _ = mf.orifices_for_equal_split(clean, q_bank)
            orifices = orifices + [0.0] * (MAX_BANKS - n0)

    # The strainer (TI-045). Off: no line below that reads it changes a
    # number, and the trace carries no pressure fields.
    strainer_on = (scenario.strainer is not None
                   or any(e.action in ("set-strainer", "load-strainer",
                                       "clean-strainer") for e in events))
    clog = (float(scenario.strainer.multiplier)
            if scenario.strainer is not None else 1.0)
    due_logged = False
    short_logged = False

    # Loop pressure (DCI-318). Off: every line below that reads it is
    # skipped, and the trace is the trace from before it existed.
    lp = scenario.loop_pressure
    charge_lost = bool(lp.charge_lost) if lp is not None else False
    # Plain numbers for npsh.py, which works in kPa, L, m and °C.
    lp_alt = lp.site_altitude_m / METRE if lp is not None else 0.0
    lp_fill = lp.tank_fill_kpa_g / KPA if lp is not None else 0.0
    lp_gas = lp.tank_gas_l / LITRE if lp is not None else 0.0
    lp_loop = lp.loop_volume_l / LITRE if lp is not None else 0.0
    lp_top = lp.high_point_m / METRE if lp is not None else 0.0
    ret_prev = supply         # last tick's return: the vapour pressure's
    np_cause = "the return temperature"
    np_state: ns.State | None = None
    np_limited: float | None = None
    np_was_cavitating = False
    np_was_warning = False
    np_was_below_room = False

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
                    np_cause = f"pump {ev.index + 1} failing"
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
            elif ev.action in ("chiller-trip", "utility-loss"):
                estimate = (ev.value if ev.value is not None and ev.value > 0
                            else C("chiller_restart_s"))
                restart_at = t + estimate
                if not outage:
                    outage = True
                    outage_seen = True
                    outage_at = t
                    fac_c = float(env.facility_supply_c)
                    layers = [[float(env.facility_volume_l), fac_c]]
                    fresh_l = float(env.facility_volume_l)
                    work_s = 0.0
                    announce = True
                    what = ("Utility feed lost: the UPS carries the trays, "
                            "the chillers stop" if ev.action == "utility-loss"
                            else "Chillers stopped")
                    log.append(LogEntry(
                        t=t, severity="critical",
                        message=f"{what}. Restart expected in {estimate:g} s",
                    ))
                else:
                    log.append(LogEntry(
                        t=t, severity="info",
                        message=f"Chiller restart now expected in {estimate:g} s",
                    ))
                if ev.action == "utility-loss":
                    if "cdu_pumps" not in env.ups and not cdu_pumps_dark:
                        cdu_pumps_dark = True
                        log.append(LogEntry(
                            t=t, severity="critical",
                            message="CDU pumps are not on the UPS: the "
                                    "coolant has stopped moving",
                        ))
                    if "facility_pumps" not in env.ups and not fac_pumps_dark:
                        fac_pumps_dark = True
                        log.append(LogEntry(
                            t=t, severity="warning",
                            message="Facility pumps are not on the UPS: no "
                                    "facility water reaches the exchanger",
                        ))
            elif ev.action == "chiller-restore":
                if outage:
                    outage = False
                    cdu_pumps_dark = False
                    fac_pumps_dark = False
                    flat_cap = None
                    log.append(LogEntry(
                        t=t, severity="info",
                        message="Chillers back after "
                                f"{t - outage_at} s: facility supply water "
                                f"at {env.facility_supply_c:g} °C again",
                    ))
            elif ev.action == "set-branch-fouling" and ev.index is not None:
                if man is not None and 0 <= ev.index < MAX_BANKS:
                    new = max(1.0, min(100.0, ev.value or 1.0))
                    log.append(LogEntry(
                        t=t, severity="warning" if new > branch_factor[ev.index]
                        else "info",
                        message=f"Bank {ev.index + 1}'s branch now has "
                                f"{new:g}× its clean resistance",
                    ))
                    branch_factor[ev.index] = new
            elif ev.action == "set-strainer" and ev.value is not None:
                new = st.clamp(ev.value)
                log.append(LogEntry(
                    t=t, severity="warning" if new > clog else "info",
                    message=f"Strainer now has {new:g}× its clean resistance",
                ))
                clog = new
                np_cause = "the strainer loading"
            elif ev.action in ("load-strainer", "clean-strainer"):
                new = (st.clamp(ev.value if ev.value is not None else 4.0)
                       if ev.action == "load-strainer" else 1.0)
                log.append(LogEntry(
                    t=t, severity="warning" if new > clog else "info",
                    message=f"Strainer now has {new:g}× its clean resistance",
                ))
                clog = new
                np_cause = "the strainer loading"
            elif ev.action == "lose-tank-charge":
                if lp is not None and not charge_lost:
                    charge_lost = True
                    np_cause = "the tank losing its charge"
                    log.append(LogEntry(
                        t=t, severity="warning",
                        message="Expansion tank has lost its gas charge: "
                                "the loop sits at room pressure where the "
                                "tank joins",
                    ))
            elif ev.action == "restore-tank-charge":
                if lp is not None and charge_lost:
                    charge_lost = False
                    log.append(LogEntry(
                        t=t, severity="info",
                        message="Expansion tank recharged",
                    ))
            if outage:
                # Any change during the outage re-sizes a flat cap.
                solve_flat = True

        # --- Hydraulics ---------------------------------------------------
        pumps_alive = 0 if cdu_pumps_dark else cfg.pumps - len(dead_pumps)
        man_net: mf.Network | None = None
        if man_rig is not None:
            man_net = mf.network(man_rig, sum(present),
                                 (min(max(supply, COOLANT_LO_C), COOLANT_HI_C)
                                  - ZERO_C) / KELVIN,
                                 branch_factor, orifices)
        if (pump_curve is not None and man_net is not None and pumps_alive > 0
                and man_net.k_branch):
            curve = pump_curve._replace(k=pumps_alive)
            if strainer_on:
                curve = curve._replace(k_feed=curve.k_feed * st.feed_factor(clog))
            q_lpm, speed = mf.curve_flow(
                man_net, curve,
                cfg.flow_setpoint_lpm / LPM, man_start)
            flow = q_lpm * LPM
        elif pump_curve is not None and pumps_alive <= 0:
            flow, speed = 0.0 * LPM, 0.0
        else:
            flow, speed = pump_flow_lpm(
                pumps_alive, cfg.flow_setpoint_lpm,
                st.flow_factor(clog, pumps_alive, sum(present))
                if strainer_on else 1.0)
        np_state = None
        np_limited = None
        if lp is not None:
            # Vapour pressure follows the return the pumps are drawing, last
            # tick's; the tank follows the loop's mean temperature.
            ret_n = (ret_prev - ZERO_C) / KELVIN
            mean_n = 0.5 * ((supply - ZERO_C) / KELVIN + ret_n)
            tank_g = (0.0 if charge_lost else ns.tank_gauge_kpa(
                lp_fill, lp_gas, lp_loop, mean_n, lp_alt))
            s_kpa, h_kpa, r_kpa = st.drops(flow / LPM, clog, sum(present))
            np_state = ns.state(
                flow_lpm=flow / LPM, speed=speed, pumps=pumps_alive,
                return_c=ret_n, mean_c=mean_n,
                altitude_m=lp_alt, tank_kpa_g=tank_g,
                location=lp.tank_location, strainer_kpa=s_kpa,
                pump_head_kpa=s_kpa + h_kpa + r_kpa,
                high_point_m=lp_top)
            if np_state.cavitating and np_state.choked_lpm < flow / LPM:
                # A cavitating pump holds only the flow at which what it
                # needs equals what is available (spec_npsh.md section 5).
                np_limited = np_state.choked_lpm
                flow = np_limited * LPM
            if np_state.cavitating and not np_was_cavitating:
                log.append(LogEntry(
                    t=t, severity="critical",
                    message="Pumps cavitating after "
                            f"{np_cause}: {np_state.npsha_m:.1f} m of NPSH "
                            f"available against {np_state.npshr_m:.1f} m "
                            f"needed (ratio {np_state.ratio:.2f}). Flow "
                            f"held to {flow / LPM:.0f} L/min",
                ))
            elif (np_state.warning and not np_state.cavitating
                  and not np_was_warning):
                log.append(LogEntry(
                    t=t, severity="warning",
                    message="Suction margin below "
                            f"{ns.NPSH_CONSTANTS['npsh_margin_ratio'].value:g} "
                            f"after {np_cause}: {np_state.npsha_m:.1f} m of "
                            f"NPSH available against {np_state.npshr_m:.1f} m "
                            f"needed (ratio {np_state.ratio:.2f})",
                ))
            elif np_was_cavitating and not np_state.cavitating:
                log.append(LogEntry(
                    t=t, severity="info",
                    message="Pumps no longer cavitating"))
            if np_state.high_point_below_room and not np_was_below_room:
                log.append(LogEntry(
                    t=t, severity="warning",
                    message="Top of the rack is "
                            f"{np_state.p_atm_kpa - np_state.high_point_kpa_abs:.0f}"
                            " kPa below room pressure: vents and seals there "
                            "draw air in",
                ))
            np_was_cavitating = np_state.cavitating
            np_was_warning = np_state.warning or np_state.cavitating
            np_was_below_room = np_state.high_point_below_room
        if strainer_on:
            due = clog >= st.service_ratio()
            if due and not due_logged:
                log.append(LogEntry(
                    t=t, severity="warning",
                    message="Strainer drop over flow squared has reached "
                            f"{st.service_ratio():g} times its clean value: "
                            "due for service",
                ))
            due_logged = due
            short = (pumps_alive > 0 and speed >= 1.0
                     and flow < cfg.flow_setpoint_lpm - 0.5 * LPM)
            if short and not short_logged:
                log.append(LogEntry(
                    t=t, severity="warning",
                    message="Pumps at 100% speed: the flow can no longer be "
                            "held at its setpoint",
                ))
            short_logged = short
        pump_kw = pumps_alive * C("pump_max_kw") * speed ** 3

        # --- Heat in ---------------------------------------------------------
        online = [i for i in range(MAX_BANKS) if present[i] and not tripped[i]]
        n_present = sum(present)
        dew_floor = env.dew_point_c + dew_margin
        # The coolant's properties this tick, at the inventory's lumped
        # temperature. The model holds the inventory as one well-mixed
        # volume at the supply temperature (module docstring), so the table
        # is read at the supply this tick reports: the one the condensation
        # guard below leaves (MODEL.md section 10).
        t_inventory = min(max(supply, dew_floor), SUPPLY_RUNAWAY_C)
        rho_pg, cp_pg = coolant_properties(t_inventory)
        m_loop = loop_heat_capacity(t_inventory)
        m_dot_sec = flow / 60.0 * rho_pg             # kg/s
        c_s = m_dot_sec * cp_pg                      # kW/K, rack loop
        target_c = max(min_supply, dew_floor)
        r_chip = chip_resistance(flow)

        # --- What the exchanger sees on the facility side ---------------------
        # Normally the plant's supply water, an input. With the chillers
        # stopped it is whatever water is still circulating, and that water
        # warms with every kilowatt it takes.
        circulating = outage and c_fac > 0.0 and not fac_pumps_dark
        if not outage:
            fac_in = env.facility_supply_c
        elif env.tank == "stratified" and circulating:
            fac_in = layers[0][1]
        else:
            fac_in = fac_c
        c_p_avail = c_p_design * flow_cap_pct / 100.0  # kW/K, valve wide open
        if outage and not circulating:
            c_p_avail = 0.0
        g_open = (hx.transfer_rate(c_s, c_p_avail,
                                   exchanger_ua(flow, c_p_avail, fouling_pct))
                  if flow > 0 and c_p_avail > 0 else 0.0)
        # The mixed-volume temperature the closed forms use (a stratified
        # tank's mean).
        fac_mean = fac_c
        if outage and env.tank == "stratified" and circulating:
            fac_mean = ZERO_C + (sum(v * (c - ZERO_C) for v, c in layers)
                                 / env.facility_volume_l)

        # --- Flat cap: sized once at the outage, from the heat budget ---------
        if (outage and solve_flat and cfg.policy == "coordinated"
                and cfg.outage_policy == "flat-cap" and online and flow > 0):
            base = C("group_kw") * (C("group_idle_fraction")
                                    + (1.0 - C("group_idle_fraction")) * util)
            n_on = len(online)
            horizon = max(restart_at - t, 0.0)

            def time_at(p: float, _n: int = n_on, _c_s: float = c_s,
                        _r: float = r_chip, _g: float = g_open,
                        _tf: float = fac_mean, _ts: float = supply,
                        _set: float = target_c) -> float:
                return rt.time_to_supply(
                    rt.supply_limit(p, _c_s, _r, _n, target), p, m_loop,
                    c_fac if _g > 0 else 0.0, _ts, _tf, _set, _c_s, _g)

            if base > 0:
                p_flat, feasible = rt.flat_cap_heat(
                    horizon, n_on * base * C("cap_floor"), n_on * base, time_at)
                flat_cap = p_flat / (n_on * base)
                if feasible:
                    log.append(LogEntry(
                        t=t, severity="warning",
                        message=f"IRC flat cap set to {100.0 * flat_cap:.1f}% "
                                f"({p_flat:.1f} kW): the heat the loop can "
                                f"still store, spread over the {horizon:g} s "
                                "until the chillers are expected back",
                    ))
                else:
                    log.append(LogEntry(
                        t=t, severity="critical",
                        message="IRC flat cap is at its floor "
                                f"({100.0 * flat_cap:.0f}%, {p_flat:.1f} kW) "
                                f"and the heat budget still ends after "
                                f"{time_at(p_flat):.0f} s, before the "
                                f"{horizon:g} s to the expected restart",
                    ))
                cap = flat_cap
        solve_flat = False

        q_it = sum(bank_heat_kw(util, cap) for _ in online)
        if not online:
            q_it = 0.0 * C("group_kw")    # zero kilowatts, not a bare zero

        # --- Condensation guard (instant, and before anything is read) ----
        supply = min(max(supply, dew_floor), SUPPLY_RUNAWAY_C)

        # --- Heat exchanger and the facility valve -------------------------

        def rate_at(c_p: float, _flow: float = flow, _c_s: float = c_s,
                    _foul: float = fouling_pct) -> float:
            return hx.transfer_rate(_c_s, c_p, exchanger_ua(_flow, c_p, _foul))

        if flow > 0 and c_p_avail <= 0.0:
            # Chillers stopped and no facility water circulating: nothing
            # crosses the exchanger, and the coolant keeps every kilowatt.
            sec_ret = supply + q_it / c_s
            c_p, saturated, q_hx = 0.0, False, 0.0
            hx_out = sec_ret
            storage = q_it
            supply_ss = SUPPLY_RUNAWAY_C if q_it > 0 else supply
            next_supply = supply + storage * DT / m_loop
        elif flow > 0:
            sec_ret = supply + q_it / c_s
            drive = sec_ret - fac_in                  # K between the inlets
            g_open = rate_at(c_p_avail)
            # Where the supply settles with the valve wide open, and so the
            # coldest supply this exchanger can hold at this heat.
            approach_open = q_it * (1.0 / g_open - 1.0 / c_s)
            supply_ss = min(max(fac_in + approach_open,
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
            if cdu_pumps_dark:
                # Stopped by the outage: the heat stays in each bank's own
                # plates, and the inventory out in the loop does not warm.
                supply_ss = supply
                next_supply = supply
            else:
                supply_ss = SUPPLY_RUNAWAY_C if q_it > 0 else supply
                tau0 = m_loop / (C("flow_nominal_lpm") / 60.0 * rho_pg * cp_pg)
                next_supply = supply + (supply_ss - supply) * DT / tau0

        ua_now = exchanger_ua(flow, c_p, fouling_pct) if c_p > 0 else 0.0
        c_min = min(c_s, c_p)
        ntu = ua_now / c_min if c_min > 0 else 0.0
        eps = (hx.effectiveness(ntu, c_min / max(c_s, c_p))
               if c_min > 0 else 0.0)
        fac_dt = q_hx / c_p if c_p > 0 else 0.0
        fac_ret = fac_in + fac_dt
        fac_flow_lpm = c_p / cp_w / rho_w * 60.0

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
                t=t, severity="warning" if falls_short or outage else "info",
                message=(
                    "Facility valve wide open. The circulating water, at "
                    f"{fac_in:.1f} °C, is now too warm to hold {target_c:g} °C "
                    "at this heat: from here the coolant supply warms with it"
                    if outage else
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
        if online and m_dot_sec > 0:
            q_bank = q_it / len(online)
            chip_ss = supply + q_it / (2.0 * c_s) + q_bank * r_chip
        elif online:
            chip_ss = SUPPLY_RUNAWAY_C
        else:
            chip_ss = supply if n_present else AMBIENT_C
        chip_now = chip      # the reading the closed forms start from
        man_split: mf.Split | None = None
        bank_ss: list = []
        if man_net is not None and online and m_dot_sec > 0:
            man_split = mf.split(man_net, flow / LPM, man_start,
                                 man_rig.k_design if man_rig else None)
            man_start = man_split.q
            q_bank = q_it / len(online)
            for i in range(MAX_BANKS):
                if i < len(man_split.fractions) and i in online:
                    share = man_split.fractions[i]
                    r_i = chip_resistance(flow * share * n_present)
                    bank_ss.append(supply + q_bank / (2.0 * c_s * share)
                                   + q_bank * r_i)
                else:
                    bank_ss.append(supply)
            chip_ss = max(bank_ss[i] for i in online)
            for i in range(MAX_BANKS):
                chips[i] += (bank_ss[i] - chips[i]) * DT / C("tau_chip_s")
            chip = max(chips[i] for i in online)
            for i in range(MAX_BANKS):
                if not present[i]:
                    # A bank installed later starts where the one-stream
                    # model would put it, so the two agree when ε = 0.
                    chips[i] = chip
        elif online and cdu_pumps_dark:
            # No coolant moving: a bank's heat warms its own plates and
            # silicon and nothing else. The model stops following silicon
            # at the runaway limit.
            chip = min(chip + (q_it / len(online)) * DT / bank_plate_capacity(),
                       SUPPLY_RUNAWAY_C)
        else:
            chip += (chip_ss - chip) * DT / C("tau_chip_s")
        if man is not None and man_split is None:
            chips = [chip] * MAX_BANKS

        # --- Ride-through read-outs (closed forms, not the integration) ------
        ride_s: float | None = None
        rated_s: float | None = None
        fac_stored: float | None = None
        if outage:
            if circulating:
                fac_stored = (
                    sum(v * (c - ZERO_C) for v, c in layers) * rho_c_w
                    if env.tank == "stratified" else c_fac * (fac_c - ZERO_C))
            if online and q_it > 0:
                if flow <= 0:
                    ride = max(target - chip_now, 0.0) * bank_plate_capacity() \
                        / (q_it / len(online))
                    rated = rt.NEVER
                else:
                    ts_max = rt.supply_limit(q_it, c_s, r_chip, len(online),
                                             target)
                    c_f_eff = c_fac if circulating else 0.0
                    lead = 0.0
                    tf_from = fac_mean
                    plug_hot = False
                    if (circulating and env.tank == "stratified"
                            and fresh_l > 0 and c_p > 0 and not saturated):
                        # Approximation for a layered tank: the setpoint
                        # holds until the unused cold water is gone, then
                        # the tank is treated as mixed at its mean.
                        lead = fresh_l * rho_c_w / c_p
                        tf_from = fac_mean + q_hx * lead / c_fac
                        plug_hot = fac_ret >= rated_c
                    ride = lead + rt.time_to_supply(
                        ts_max, q_it, m_loop, c_f_eff, supply, tf_from,
                        target_c, c_s, g_open)
                    if not circulating:
                        rated = rt.NEVER
                    elif fac_in >= rated_c:
                        rated = 0.0
                    else:
                        rated = lead + rt.time_to_facility(
                            rated_c, q_it, m_loop, c_f_eff, supply, tf_from,
                            target_c, c_s, g_open)
                        if env.tank == "stratified":
                            # A layered tank cannot hand out water warmer
                            # than its limit before every cooler layer ahead
                            # of it has left: unused water at the valve's
                            # present flow, the rest at full flow.
                            ahead = 0.0
                            for v, c in layers:
                                if c >= rated_c:
                                    break
                                ahead += v
                            if plug_hot:
                                ahead = min(ahead, fresh_l)
                            slow = min(ahead, fresh_l) if lead > 0 else 0.0
                            wait = (slow * rho_c_w / c_p if slow > 0 else 0.0) \
                                + (ahead - slow) * rho_c_w / c_p_avail
                            if lead > 0 and not plug_hot and ahead >= fresh_l:
                                # What comes back during that first pass is
                                # still under the limit, and has to go round
                                # once more.
                                wait += fresh_l * rho_c_w / c_p_avail
                            rated = max(rated, wait)
                ride_s = None if ride == rt.NEVER else ride
                rated_s = None if rated == rt.NEVER else rated
            if announce:
                announce = False
                first_ride, first_rated = ride_s, rated_s
                if flow <= 0 and ride_s is not None:
                    log.append(LogEntry(
                        t=t, severity="critical",
                        message="Ride-through: with the coolant stopped each "
                                "bank has only its own cold plates. Silicon "
                                f"reaches its {target:g} °C target in "
                                f"{ride_s:.0f} s. No stored water helps: the "
                                "silicon limit ends this ride-through",
                    ))
                elif ride_s is not None and rated_s is None:
                    why = ("the facility pumps are stopped" if fac_pumps_dark
                           else "no facility water is circulating")
                    log.append(LogEntry(
                        t=t, severity="warning",
                        message=f"Ride-through: {why}, so the coolant loop "
                                "is on its own. Silicon reaches its "
                                f"{target:g} °C target in {ride_s:.0f} s "
                                f"({ride_s / 60.0:.1f} min) at this heat. "
                                "The silicon limit ends this ride-through",
                    ))
                elif ride_s is not None and rated_s is not None:
                    first = ("The rated limit ends the ride-through first"
                             if rated_s <= ride_s else
                             "The silicon limit ends the ride-through first")
                    log.append(LogEntry(
                        t=t, severity="warning",
                        message="Ride-through on "
                                f"{env.facility_volume_l / 1000.0:g} m³ of "
                                f"{env.tank} facility water: it passes the "
                                f"CDU's rated {rated_c:g} °C inlet in "
                                f"{rated_s / 60.0:.1f} min; silicon reaches "
                                f"its {target:g} °C target in "
                                f"{ride_s / 60.0:.1f} min at this heat. "
                                f"{first}",
                    ))
            since = t - outage_at
            if limit_at is None and circulating and fac_in >= rated_c:
                limit_at = since
                log.append(LogEntry(
                    t=t, severity="warning",
                    message=f"Facility water at {fac_in:.1f} °C, past the "
                            f"{rated_c:g} °C the CDU is rated for, "
                            f"{since} s after the chillers stopped. Running "
                            "on from here is outside its stated range",
                ))
            reading = chip_now if flow <= 0 else chip_ss
            if target_at is None and online and reading >= target:
                target_at = since
                log.append(LogEntry(
                    t=t, severity="warning",
                    message=f"Silicon is at its {target:g} °C target "
                            f"{since} s after the chillers stopped: the "
                            "stored-heat budget at this power is spent",
                ))
            if trip_at is None and online and chip_now > trip_c:
                trip_at = since

        # --- The facility water warms with what it takes (outage only) -------
        fac_next = fac_c
        if circulating and c_p > 0:
            if env.tank == "stratified":
                drawn = c_p / rho_c_w * DT            # litres through this tick
                if drawn >= env.facility_volume_l:
                    # The whole tank turns over within a tick: it is mixed.
                    layers = [[float(env.facility_volume_l),
                               fac_mean + q_hx * DT / c_fac]]
                else:
                    # Take `drawn` litres off the outlet end and return them
                    # warmed to the far end. The returned layer carries
                    # exactly the heat taken out plus the heat added, so the
                    # tank's stored heat rises by q_hx·DT whatever layers
                    # the draw spanned.
                    need = drawn
                    heat_out = 0.0
                    while need > 1e-12:
                        take = min(need, layers[0][0])
                        heat_out += take * (layers[0][1] - ZERO_C)
                        layers[0][0] -= take
                        need -= take
                        if layers[0][0] <= 1e-12:
                            layers.pop(0)
                    layers.append(
                        [drawn, ZERO_C + heat_out / drawn + q_hx / c_p])
                fresh_l = max(fresh_l - drawn, 0.0)
            else:
                fac_next = fac_c + q_hx * DT / c_fac
        valve_pct = 100.0 * c_p / c_p_design

        # --- IRC policy --------------------------------------------------------
        if cfg.policy == "coordinated" and outage and flat_cap is not None:
            cap = flat_cap
        elif cfg.policy == "coordinated":
            err = chip - target
            if err > 0.25:
                cap = max(C("cap_floor"), cap - C("cap_kp") * err * DT)
            elif err < -0.75 and cap < 1.0:
                cap = min(1.0, cap + C("cap_recover_per_s") * DT)
        else:
            cap = 1.0
        # A bank's own trip is hardware. The coordinated runs of this twin
        # never reached it before ride-through existed, and to keep those
        # traces as they were it is armed under the coordinated policy only
        # once an outage has happened.
        if cfg.policy != "coordinated" or outage_seen:
            for i in online:
                if (chips[i] if man is not None else chip) > trip_c:
                    sustain[i] += DT
                    if sustain[i] >= (C("trip_sustain_base_s")
                                      + C("trip_sustain_step_s") * i):
                        if not any(tripped) and man is not None:
                            log.append(LogEntry(
                                t=t, severity="info",
                                message="Each bank's silicon follows its "
                                        "own branch flow in this run; the "
                                        "trip timers are still staggered "
                                        f"{C('trip_sustain_step_s'):g} s "
                                        "apart for part-to-part spread",
                            ))
                        elif not any(tripped):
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
        work_now: float | None = None
        if outage:
            work_now = work_s
            if online and n_present:
                full = C("group_kw") * (
                    C("group_idle_fraction")
                    + (1.0 - C("group_idle_fraction")) * util)
                work_s += DT * (len(online) / n_present) * rt.clock_fraction(
                    q_it / len(online),
                    C("group_kw") * C("group_idle_fraction"), full)
        trips = sum(tripped)

        region_temps = {
            "facility-plant": round(fac_in, 1),
            "pipe-fac-supply": round(fac_in, 1),
            "pipe-fac-return": round(fac_ret, 1),
            "hx": round((fac_in + fac_ret + sec_ret + hx_out) / 4.0, 1),
            "irc": 28.0,
            **{f"pump-{i}": round(AMBIENT_C if (i in dead_pumps or i >= cfg.pumps)
                                  else sec_ret + 1.0, 1)
               for i in range(3)},
            "pipe-sec-supply": round(supply, 1),
            "pipe-sec-return": round(sec_ret, 1),
            "manifold-supply": round(supply, 1),
            "manifold-return": round(sec_ret, 1),
            **{f"tray-{i}": round(
                (chips[i] if man is not None else chip)
                if (present[i] and not tripped[i])
                else (28.0 if tripped[i] else AMBIENT_C), 1)
               for i in range(MAX_BANKS)},
        }

        man_fields: dict = {}
        if man is not None:
            if man_split is not None:
                fr = list(man_split.fractions) + [0.0] * (MAX_BANKS
                                                         - len(man_split.fractions))
                q_bank = q_it / len(online) if online else 0.0 * q_it
                flows = [flow * fr[i] for i in range(MAX_BANKS)]
                outs = [supply + (q_bank / (c_s * fr[i]) if i in online
                                  else 0.0 * (sec_ret - supply))
                        if fr[i] > 0 else supply for i in range(MAX_BANKS)]
                dp_kpa = man_split.dp_kpa * KPA
                eps_m = man_split.epsilon
            else:
                share = 1.0 / n_present if n_present else 0.0
                flows = [flow * (share if present[i] else 0.0)
                         for i in range(MAX_BANKS)]
                outs = [sec_ret if present[i] else supply
                        for i in range(MAX_BANKS)]
                bank_ss = [chip_ss] * MAX_BANKS
                dp_kpa = 0.0 * KPA
                eps_m = 0.0
            pres = [i for i in range(MAX_BANKS) if present[i]]
            mean_f = (sum(flows[i] for i in pres) / len(pres)) if pres else flow
            spread = (100.0 * (max(flows[i] for i in pres)
                               - min(flows[i] for i in pres)) / mean_f
                      if pres and mean_f > 0 else 0.0)
            man_fields = dict(
                bank_flow_lpm=[round(x, 2) for x in flows],
                bank_outlet_c=[round(x, 2) for x in outs],
                bank_chip_c=[round(chips[i], 2) for i in range(MAX_BANKS)],
                manifold_dp_kpa=round(dp_kpa, 2),
                manifold_hydraulic_w=round(dp_kpa * flow / 60.0, 1),
                manifold_epsilon=round(eps_m, 4),
                worst_bank=(min(pres, key=lambda i: (flows[i], i))
                            if pres else None),
                hottest_bank=(max(online, key=lambda i: (chips[i], -i))
                              if online else None),
                flow_spread_pct=round(spread, 2),
            )
        gauges: dict = {}
        if strainer_on:
            strainer_kpa, hx_kpa, rack_kpa = st.drops(
                flow / LPM, clog, n_present)
            if man_split is not None:
                rack_kpa = man_split.dp_kpa
            gauges = dict(
                strainer_dp_kpa=round(strainer_kpa * KPA, 2),
                hx_dp_kpa=round(hx_kpa * KPA, 2),
                pump_head_kpa=round((strainer_kpa + hx_kpa + rack_kpa) * KPA, 2),
            )
        if np_state is not None:
            running = pumps_alive > 0 and np_state.npshr_m > 0
            gauges.update(
                tank_kpa_g=round(np_state.tank_kpa_g * KPA, 2),
                suction_kpa_abs=round(np_state.suction_kpa_abs * KPA, 2),
                vapour_kpa=round(np_state.vapour_kpa * KPA, 2),
                npsha_m=round(np_state.npsha_m * METRE, 2),
                npshr_m=round(np_state.npshr_m * METRE, 2),
                npshr_quadratic_m=round(np_state.npshr_quadratic_m * METRE, 2),
                npsh_ratio=round(np_state.ratio, 3) if running else None,
                cavitating=np_state.cavitating,
                npsh_limited_lpm=(None if np_limited is None
                                  else round(np_limited * LPM, 1)),
                high_point_kpa_abs=round(
                    np_state.high_point_kpa_abs * KPA, 2),
                high_point_below_room=np_state.high_point_below_room,
                room_kpa_abs=round(np_state.p_atm_kpa * KPA, 2),
            )
        trace.append(SimState(
            **man_fields,
            **gauges,
            t=t,
            it_load_kw=round(q_it, 2),
            heat_removed_kw=round(q_hx, 2),
            storage_kw=round(storage, 2),
            it_to_facility_kw=round(min(q_it, q_hx), 2),
            storage_in_kw=round(max(storage, 0.0), 2),
            storage_out_kw=round(max(-storage, 0.0), 2),
            hx_load_pct=round(100.0 * q_it / C("hx_rated_kw"), 1),
            fac_supply_c=round(fac_in, 2),
            fac_return_c=round(fac_ret, 2),
            fac_flow_lpm=round(fac_flow_lpm, 1),
            sec_supply_c=round(supply, 2),
            sec_return_c=round(sec_ret, 2),
            sec_flow_lpm=round(flow, 1),
            hx_out_c=round(hx_out, 2),
            approach_c=round(hx_out - fac_in, 2),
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
            facility_cooling=not outage,
            facility_pumps_on=not fac_pumps_dark,
            facility_water_c=round(fac_in, 2) if circulating else None,
            facility_stored_kj=(None if fac_stored is None
                                else round(fac_stored, 2)),
            ride_through_s=None if ride_s is None else round(ride_s, 1),
            rated_left_s=None if rated_s is None else round(rated_s, 1),
            heat_budget_kj=(None if ride_s is None
                            else round(q_it * ride_s, 1)),
            work_full_s=None if work_now is None else round(work_now, 2),
            region_temps=region_temps,
        ))
        supply = next_supply
        fac_c = fac_next
        ret_prev = sec_ret

    last = trace[-1]
    summary = Summary(
        peak_it_kw=round(peak_it, 1),
        steady_it_kw=last.it_load_kw,
        peak_chip_c=round(peak_chip, 2),
        min_cap_pct=round(100.0 * min_cap, 1),
        capped_seconds=capped_seconds,
        trips=last.trips,
        delivered_kwh=round(delivered_kwh, 3),
        ride_through_min=(None if first_ride is None
                          else round(first_ride / 60.0, 2)),
        rated_min=(None if first_rated is None
                   else round(first_rated / 60.0, 2)),
        silicon_target_at_s=target_at,
        facility_limit_at_s=limit_at,
        silicon_trip_at_s=trip_at,
        work_full_s=round(work_s, 1) if outage_seen else None,
        tripped=outage_seen and last.trips > 0,
    )
    return trace, log, summary
