"""Pure physics engine for the PowerEdge XR rugged-edge simulator.

``simulate(scenario)`` returns the deterministic timestepped trace of the
configured sled under the given workload, environment, and timed events.
Same purity rule as every twin in this repo: no FastAPI, no IO, no timers,
no randomness — the frontend owns the playback clock, and each ``SimState``
is plain data.

This is the R760Thermal engine with the environment unlocked, which is the
whole product story: same causal chain (configuration → load → power →
heat → fan response → feedback), hostile inputs. Three additions carry the
rugged personality:

* **Filter fouling** raises the system's airflow resistance, so the same
  fan rpm moves less air — and the controller answers with more rpm, at
  the cubic power cost. Months of dust become watts.
* **Vibration** taxes spinning drives (head repositioning) and leaves
  SSDs untouched — reported as ``storage_perf_lost_pct``.
* **The feed can sag.** At constant power, current = P/V rises as voltage
  falls; a brownout that idles through at 2 A trips the input limit at
  full load. Deep sags drop the PSUs outright.

A fourth feed, opt-in (TI-042): ``feed="dc48"`` swaps the AC line for a
battery behind a cable. The supply still takes constant power, so its input
voltage is the larger root of V = V_batt - (P / V) R. The supply drops out
when that voltage reaches its minimum; the site's disconnect opens when the
battery's own voltage reaches its setting. Battery watts equal supply input
watts plus I^2 R on every tick. The AC brownout checks do not apply.

Two identities hold by construction and are asserted in the tests, house
style: **power balance every tick** (component powers sum to DC; wall AC =
DC ÷ efficiency at the load point) and **heat balance** (exhaust = inlet +
DC/(ṁ·cp) — the IR7000 identity inside one short-depth box).

The PowerEdge XR7620 (DCI-107) is a third platform on the same chain: two
sockets, six fans, and up to two double-width cards in a rear zone that
inhales the processors' exhaust. Its airflow is one stream front to back, not
the sled's two lanes. Nothing here reads Dell's restriction tables: the
engine computes temperatures, and ``lesson.py`` sets Dell's published ceiling
beside them without claiming the one was derived from the other.

Every tick also reports what the fans would draw for the same airflow
through a clean filter (``fan_power_clean_w``, DCI-071). The airflow model
is linear in rpm with a resistance penalty, not a fan curve meeting a system
curve, so the watts the dust adds are this model's figure, not a measured one.

That linear rule is the default. ``airflow_model="network"`` (DCI-298) swaps
it for fan curves meeting the chassis's resistance (``fanwall.py`` on
``twinkit.fannetwork``): a dead fan lets air run backwards through its
opening, the duct behind it is starved and the other duct gains a little.
With every fan healthy the network moves the linear rule's air.
On the network model ``fan_zoning="zone-first"`` (DCI-298 §5) gives each duct
its own speed and its own integral loop on the part that duct cools.

``environment.rh_pct`` (DCI-288) turns on the site-air read-outs. The engine
does not compute them: ``siteair.py`` adds them to a finished trace, so
nothing in the power or heat arithmetic can read them.
"""

from __future__ import annotations

from twinkit import air as twin_air
from twinkit.fancontrol import FanLoop, central_difference, settling_speed
from twinkit.fancontrol import step as fan_step

from .fanwall import BLANK, EMPTY, FLAP, LIVE, MIN_ZONE_CFM, STOPPED, FanWallModel

from .constants import (
    BATTERY_DISCHARGE_CURVE, PSU_CERTIFIED_CURVE, PSU_EFFICIENCY_CURVE, value as C,
)
from .models import (
    Environment,
    LogEntry,
    Scenario,
    ServerConfig,
    SimState,
    Summary,
    Workload,
)

DT = 1.0  # sim timestep, seconds — fixed; playback pacing is the frontend's
#: Fans count as at their cap from here up (% rpm). The controller clamps at
#: 100, and the state's rpm is rounded to 0.1.
FAN_CEILING_PCT = 99.5
SECONDS_PER_HOUR = 3600.0
# The units of the discharge curve's two columns (the units check reads them).
ONE_VOLT = 1.0
ONE_PCT = 1.0


def supply_curve(cfg: ServerConfig) -> list[tuple[float, float]]:
    """The supply's points this build asks for (DCI-275): the twin's earlier
    ones, or the same grade at its certificate."""
    return PSU_CERTIFIED_CURVE if cfg.psu_curve == "certified" else PSU_EFFICIENCY_CURVE


def psu_efficiency(load_fraction: float,
                   curve: list[tuple[float, float]] | None = None) -> float:
    """Piecewise-linear interpolation over the Titanium-class curve, or
    ``constants.PSU_CERTIFIED_CURVE`` (opt-in, DCI-275)."""
    pts = PSU_EFFICIENCY_CURVE if curve is None else curve
    if load_fraction <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if load_fraction <= x1:
            f = (load_fraction - x0) / (x1 - x0)
            return y0 + f * (y1 - y0)
    return pts[-1][1]


def _interpolate(points: list[tuple[float, float]], x: float) -> float:
    if x <= points[0][0]:
        return points[0][1]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x <= x1:
            return y0 + (x - x0) / (x1 - x0) * (y1 - y0)
    return points[-1][1]


def battery_voltage_v(charge_pct: float) -> float:
    """Voltage at the battery's terminals with this much charge left."""
    return _interpolate(BATTERY_DISCHARGE_CURVE, charge_pct / ONE_PCT) * ONE_VOLT


def battery_charge_pct(volts: float) -> float:
    """The curve read the other way: charge left at this voltage."""
    points = [(v, p) for p, v in BATTERY_DISCHARGE_CURVE]
    return _interpolate(points, volts / ONE_VOLT) * ONE_PCT


def supply_voltage_v(battery_v: float, power_w: float, cable_ohm: float) -> float | None:
    """Input voltage of a constant-power load behind a cable: the larger root
    of V^2 - V_batt V + P R = 0. None when P > V_batt^2 / 4R, where the cable
    cannot deliver that power at any current."""
    disc = battery_v * battery_v - 4.0 * power_w * cable_ohm
    if disc < 0:
        return None
    return (battery_v + disc ** 0.5) / 2.0


def dropout_battery_v(power_w: float, cable_ohm: float, min_v: float) -> float:
    """Battery voltage at which this load pulls the supply's input down to
    ``min_v``: min_v + I R with I = P / min_v. With a cable so long that the
    solution ends above ``min_v``, the voltage at which it ends."""
    if power_w * cable_ohm > min_v * min_v:
        return 2.0 * (power_w * cable_ohm) ** 0.5
    return min_v + (power_w / min_v) * cable_ohm


def on_a_full_battery(cfg: ServerConfig) -> ServerConfig:
    """The same build on a supply that never runs down: for the settling runs
    that only want the sled's thermal state. AC builds are returned as is."""
    if cfg.feed != "dc48":
        return cfg
    return cfg.model_copy(update={
        "cable_ohm": 0.0, "battery_ah": 1e9, "battery_start_pct": 100.0,
    })


def fouling_fraction(env: Environment) -> float:
    """Airflow resistance added by the filter's accumulated dust."""
    rate = {
        "clean": C("fouling_rate_clean"),
        "moderate": C("fouling_rate_moderate"),
        "heavy": C("fouling_rate_heavy"),
    }[env.dust]
    return min(C("fouling_cap"), env.filter_months * rate)


def storage_perf_lost(cfg: ServerConfig, env: Environment) -> float:
    """Throughput a spinning drive loses to vibration. SSDs lose nothing."""
    if cfg.drive_type != "hdd" or cfg.drives == 0:
        return 0.0
    return {
        "none": 0.0,
        "roadside": C("vib_hdd_roadside_pct"),
        "vehicle": C("vib_hdd_vehicle_pct"),
    }[env.vibration]


def _cpu_power(cfg: ServerConfig, util: float, boost: bool, clamp: float) -> float:
    """P = idle + (TDP − idle) × util^1.4, boosted briefly at full load,
    clamped by the throttle multiplier. XR sleds are single-socket."""
    tdp = float(cfg.cpu_tdp_w)
    idle = C("cpu_idle_fraction") * tdp
    p = idle + (tdp - idle) * (util ** C("cpu_util_exponent"))
    if boost and util >= 0.999:
        p = tdp * C("cpu_boost_multiplier")
    return p * clamp


def _accel_power(cfg: ServerConfig, util: float, clamp: float) -> float:
    if not cfg.accels_single_wide:
        return 0.0
    tdp = C("accel_sw_tdp")
    idle = C("accel_idle_fraction") * tdp
    p = idle + (tdp - idle) * (util ** C("cpu_util_exponent"))
    return cfg.accels_single_wide * p * clamp


def is_xr7620(cfg: ServerConfig) -> bool:
    return cfg.platform == "xr7620"


def double_wide_cards(cfg: ServerConfig) -> int:
    """Double-width cards the engine powers: an XR7620 option only."""
    return cfg.accels_double_wide if is_xr7620(cfg) else 0


def _gpu_power(cfg: ServerConfig, util: float, clamp: float) -> float:
    """Double-width cards, same curve as the single-width ones, at the card
    power in ``xr7620_rules.GPU_WATTS``."""
    n = double_wide_cards(cfg)
    if not n:
        return 0.0
    tdp = C("gpu_w_" + cfg.gpu_model.replace("-", "_"))
    idle = C("accel_idle_fraction") * tdp
    p = idle + (tdp - idle) * (util ** C("cpu_util_exponent"))
    return n * p * clamp


def effective_psu_w(cfg: ServerConfig) -> float:
    """What one supply delivers on the model's 120 V feed. The XR7620's
    1100 W and 1400 W units derate to 1050 W at low line; the other
    platforms keep their modeled rating."""
    if (cfg.feed == "ac" and is_xr7620(cfg)
            and cfg.psu_capacity_w >= C("xr7620_low_line_from_w")):
        return min(cfg.psu_capacity_w, C("xr7620_low_line_psu_w"))
    return cfg.psu_capacity_w


def fan_wall(cfg: ServerConfig) -> tuple[int, float, float]:
    """(fan count, per-fan W at 100% rpm, per-fan CFM at 100% rpm)."""
    if is_xr7620(cfg):
        return int(C("xr7620_fan_count")), C("xr7620_fan_pmax_w"), C("xr7620_fan_cfm")
    return int(C("fan_count")), C("fan_pmax_w"), C("fan_cfm")


def clean_filter_fan_power(rpm_pct: float, alive_fans: int, drive_penalty: float,
                           fouling: float, floor_pct: float, fan_pmax_w: float) -> float:
    """Fan power for the same airflow through a clean filter, in W.

    The controller holds the airflow the heat needs. Airflow goes as
    rpm x (1 - drive penalty - fouling), so without the dust the same air
    needs rpm0 = rpm x (1 - p0 - f) / (1 - p0), never below the fan floor,
    and fan power goes with the cube of rpm."""
    if fouling > 0:
        rpm0 = rpm_pct * (1.0 - drive_penalty - fouling) / (1.0 - drive_penalty)
    else:
        rpm0 = rpm_pct
    return alive_fans * fan_pmax_w * (max(floor_pct, rpm0) / 100.0) ** 3


def _drive_power(cfg: ServerConfig, sto: float) -> float:
    if cfg.drive_type == "hdd":
        active, idle = C("hdd_active_w"), C("hdd_idle_w")
    else:
        active, idle = C("ssd_active_w"), C("ssd_idle_w")
    return cfg.drives * (idle + (active - idle) * sto)


def fan_loop(cfg: ServerConfig) -> FanLoop:
    """The PI fan controller a build opts into (DCI-098)."""
    return FanLoop(
        mode=cfg.fan_controller,
        kp=C("fan_kp"),
        lam=C("fan_pi_lambda"),
        kc_fixed=C("fan_pi_kc_fixed"),
        kc_min=C("fan_pi_kc_min"),
        kc_max=C("fan_pi_kc_max"),
        ti_s=C("cpu_tau"),
        dt_s=DT,
    )


def steady_c(cfg: ServerConfig, env: Environment, rpm: float, alive_fans: int,
             fouling: float, fan_cfm: float | None, inlet_c: float,
             powers: tuple[float, float, float, float, float, float],
             sockets: int, n_gpu: int, owner: str,
             net: FanWallModel | None = None,
             fan_states: tuple[str, ...] = ()) -> float:
    """The steady temperature of ``owner`` ("cpu", "accel" or "gpu") at a
    held fan speed: the tick's own zone arithmetic as a function of rpm, so
    the scheduled PI can differentiate it (DCI-098). With the tick's rpm it
    returns the tick's own target temperature exactly."""
    cpu_w, dimm_w, drive_w, gpu_w, accel_w, io_w = powers
    cp = C("air_cp")
    xr7620 = is_xr7620(cfg)
    if net is None:
        m_dot, _ = _airflow_kgps(cfg, env, rpm, alive_fans, fouling, fan_cfm)
        m_a = m_dot * C("lane_a_share")
        m_b = m_dot * (1.0 - C("lane_a_share"))
    else:
        m_dot, _, _, m_zone, _, _ = _network_air(
            cfg, net, env, fan_states, fouling, rpm,
            C("fan_cfm") if fan_cfm is None else fan_cfm)
        m_a, m_b = m_zone[0], m_zone[1]
    front_out = inlet_c + drive_w / (m_dot * cp)
    if xr7620:
        lane_a_out = front_out + (cpu_w + dimm_w) / (m_dot * cp)
        lane_b_out = lane_a_out + (gpu_w + accel_w + io_w) / (m_dot * cp)
    else:
        lane_a_out = front_out + (cpu_w + dimm_w) / (m_a * cp)
        lane_b_out = front_out + (accel_w + io_w) / (m_b * cp)
    if owner == "gpu":
        return lane_a_out + (gpu_w / n_gpu) * C("gpu_r_th")
    if owner == "accel":
        return lane_b_out + (accel_w / max(cfg.accels_single_wide, 1)) * C("accel_r_th")
    if xr7620:
        if net is not None:
            # The socket behind the weaker duct: half the heat, its own air.
            return (front_out + ((cpu_w + dimm_w) / sockets) / (min(m_a, m_b) * cp)
                    + (cpu_w / sockets) * C("cpu_r_th"))
        return lane_a_out + (cpu_w / sockets) * C("cpu_r_th")
    return lane_a_out + cpu_w * C("cpu_r_th")


def _airflow_kgps(cfg: ServerConfig, env: Environment, rpm_pct: float,
                  alive_fans: int, fouling: float,
                  fan_cfm: float | None = None) -> tuple[float, float]:
    """(mass flow kg/s, volumetric CFM) at the current fan state.

    Fouling folds into the resistance penalty: a dirty filter means the
    same rpm delivers less air, so the controller must buy the deficit
    back at the cubic power price."""
    penalty = min(0.05, cfg.drives * C("drive_airflow_penalty"))
    penalty += fouling
    per_fan = C("fan_cfm") if fan_cfm is None else fan_cfm
    cfm = per_fan * alive_fans * (rpm_pct / 100.0) * max(0.0, 1.0 - penalty)
    density = _air_density(env)
    m_dot = max(cfm, 1.0) * C("cfm_to_m3s") * density  # floor avoids div-by-0
    return m_dot, cfm


def _air_density(env: Environment) -> float:
    """kg/m³. The constant mode is the figure every earlier trace used; the
    ideal-gas mode (DCI-320) is dry air at the site's standard pressure and
    the inlet's own temperature, ``twinkit.air.density``."""
    if env.air_model == "ideal-gas":
        return twin_air.density(env.altitude_m, env.inlet_c)
    return C("air_density_sl") * (
        1.0 - C("altitude_density_per_km") * env.altitude_m / 1000.0
    )


def _network_air(cfg: ServerConfig, net: FanWallModel, env: Environment,
                 fan_states: tuple[str, ...], fouling: float, rpm_pct: float,
                 fan_cfm: float):
    """(mass flow kg/s, total CFM, per-duct CFM, per-duct mass flow kg/s,
    back-flow CFM, the wall's ZoneAir).

    The network model's counterpart of ``_airflow_kgps``. One unit of the
    network's flow is one fan's CFM at 100% rpm less the drive cage's
    penalty, and flows scale with the common fan speed. A duct with no live
    fan carries air backwards. Its parts are cooled by that reverse flow as
    if it were front air, which is generous: in a cabinet it is exhaust."""
    penalty = min(0.05, cfg.drives * C("drive_airflow_penalty"))
    # The share of its clean air the healthy wall keeps behind this filter:
    # the linear rule's own figure, so dust costs the same in both models.
    left = max(0.0, 1.0 - penalty - fouling) / (1.0 - penalty)
    air = net.air(fan_states, float(left))
    unit = fan_cfm * (1.0 - penalty) * (rpm_pct / 100.0)
    cfm = unit * air.total
    zone_cfm = tuple(unit * q for q in air.zones)
    k = C("cfm_to_m3s") * _air_density(env)
    m_dot = max(cfm, 1.0) * k
    m_zone = tuple(max(abs(q), MIN_ZONE_CFM) * k for q in zone_cfm)
    return m_dot, cfm, zone_cfm, m_zone, unit * air.backflow, air


def _zoned_air(cfg: ServerConfig, net: FanWallModel, env: Environment,
               fan_states: tuple[str, ...], fouling: float,
               zone_speeds: tuple[float, ...], fan_cfm: float):
    """``_network_air`` with one speed per duct (zone-first control): the
    same return values, the flows solved at these speeds as they are."""
    penalty = min(0.05, cfg.drives * C("drive_airflow_penalty"))
    left = max(0.0, 1.0 - penalty - fouling) / (1.0 - penalty)
    air = net.air_at(fan_states, float(left), zone_speeds)
    unit = fan_cfm * (1.0 - penalty)
    cfm = unit * air.total
    zone_cfm = tuple(unit * q for q in air.zones)
    k = C("cfm_to_m3s") * _air_density(env)
    m_dot = max(cfm, 1.0) * k
    m_zone = tuple(max(abs(q), MIN_ZONE_CFM) * k for q in zone_cfm)
    return m_dot, cfm, zone_cfm, m_zone, unit * air.backflow, air


def simulate(scenario: Scenario) -> tuple[list[SimState], list[LogEntry], Summary]:
    cfg = scenario.config
    env = scenario.environment.model_copy()
    wl: Workload = scenario.workload.model_copy()
    events = sorted(scenario.events, key=lambda e: e.at_s)

    xr7620 = is_xr7620(cfg)
    n_gpu = double_wide_cards(cfg)
    sockets = 2 if xr7620 else 1
    n_fans, fan_pmax, fan_cfm = fan_wall(cfg)
    psu_w = effective_psu_w(cfg)
    floor = (
        C("fan_floor_accel_pct") if cfg.accels_single_wide or n_gpu
        else C("fan_floor_pct")
    )
    cp = C("air_cp")
    nominal_v = C("psu_input_nominal_v")
    # The battery feed (TI-042). Charge is a percentage of battery_ah.
    on_battery = cfg.feed == "dc48"
    charge_pct = cfg.battery_start_pct
    disconnected = False
    load_w = 0.0  # supply input power of the last tick that ran
    # Fan loop (DCI-098): None runs the default integral law inline.
    loop = None if cfg.fan_controller == "integral" else fan_loop(cfg)
    e_prev: float | None = None
    # The fan wall as a network (DCI-298): None runs the linear rule.
    net = FanWallModel(cfg) if cfg.airflow_model == "network" else None
    fan_states = [LIVE] * n_fans
    zone_air = None
    dead_state = FLAP if cfg.fan_backflow == "flap" else STOPPED
    # Zone-first control (DCI-298 §5): one integral loop and one speed per
    # duct. Only on the network model; every other build runs one speed.
    zoned = net is not None and cfg.fan_zoning == "zone-first"
    zone_rpm: list[float] = [0.0] * (len(net.ids) if net is not None else 0)
    t_sock: list[float] = []

    # Mutable machine state.
    powered_on = True
    alive_fans = n_fans
    dead_fans: set[int] = set()
    alive_psus = cfg.psu_count
    rpm = floor
    zone_rpm = [floor] * len(zone_rpm)
    cpu_clamp = 1.0
    accel_clamp = 1.0
    gpu_clamp = 1.0
    boost_left = C("cpu_boost_seconds")
    overtemp_s = 0
    overcurrent_s = 0
    brownout_s = 0
    sag_v_pct = 100.0
    sag_left = 0.0
    # Thermal-mass temperatures start at ambient — which out here can be
    # well below freezing.
    t_cpu = env.inlet_c
    t_accel = env.inlet_c
    t_gpu = env.inlet_c
    t_drive = env.inlet_c

    if scenario.warm_start:
        # Warm start: the sled has already been running this workload in
        # this environment. Settle a cold run of the opening conditions
        # (no events) and carry its end state in — fan speed, thermal
        # masses, clamps; the turbo-boost window is long spent.
        settled, _, _ = simulate(scenario.model_copy(update={
            "config": on_a_full_battery(cfg),
            "warm_start": False, "events": [],
            "duration_s": int(C("warm_start_settle_seconds")),
        }))
        end = settled[-1]
        if end.powered_on:
            rpm = end.fan_rpm_pct
            t_cpu, t_accel, t_drive = (
                end.cpu_temp_c, end.accel_temp_c, end.drive_temp_c
            )
            cpu_clamp = 1.0 - end.perf_lost_pct / 100.0
            accel_clamp = 1.0 - end.accel_perf_lost_pct / 100.0
            if n_gpu:
                t_gpu = end.gpu_temp_c
                gpu_clamp = 1.0 - end.gpu_perf_lost_pct / 100.0
            boost_left = 0.0
            if zoned and end.zone_rpm_pct:
                zone_rpm = [end.zone_rpm_pct[z] for z in net.ids]
                if xr7620 and end.zone_temp_c:
                    t_sock = [end.zone_temp_c[z] for z in net.ids]
    if zoned and xr7620 and not t_sock:
        t_sock = [t_cpu] * len(net.ids)

    trace: list[SimState] = []
    log: list[LogEntry] = []
    ei = 0
    peak_dc = peak_ac = 0.0
    throttle_seconds = 0
    shutdown_reason = ""

    steps = int(scenario.duration_s / DT)
    for step in range(steps + 1):
        t = int(step * DT)

        # Apply due events.
        while ei < len(events) and events[ei].at_s <= t:
            ev = events[ei]
            ei += 1
            if ev.action == "set-workload" and ev.workload is not None:
                wl = ev.workload.model_copy()
                log.append(LogEntry(t=t, severity="info", message="Workload changed"))
            elif ev.action == "kill-fan" and ev.index is not None:
                # The network model needs a real fan to stop; the linear
                # rule has always taken one out for any index it is handed.
                if (ev.index not in dead_fans and len(dead_fans) < n_fans
                        and (net is None or 0 <= ev.index < n_fans)):
                    dead_fans.add(ev.index)
                    alive_fans -= 1
                    if 0 <= ev.index < n_fans:
                        fan_states[ev.index] = dead_state
                    log.append(LogEntry(
                        t=t, severity="warning",
                        message=f"Fan {ev.index + 1} failed — survivors ramping",
                    ))
            elif ev.action == "restore-fan" and ev.index is not None:
                if ev.index in dead_fans:
                    dead_fans.discard(ev.index)
                    alive_fans += 1
                    if 0 <= ev.index < n_fans:
                        fan_states[ev.index] = LIVE
                    log.append(LogEntry(t=t, severity="info",
                                        message=f"Fan {ev.index + 1} replaced"))
            elif ev.action == "pull-fan" and ev.index is not None:
                # Only a dead fan can be pulled, and only the network model
                # knows the difference between a stopped rotor and a hole.
                if ev.index in dead_fans and 0 <= ev.index < n_fans:
                    if net is None:
                        log.append(LogEntry(
                            t=t, severity="info",
                            message=f"Fan {ev.index + 1} pulled — the linear airflow "
                                    "model counts only the fans turning, so nothing changes",
                        ))
                    elif fan_states[ev.index] != EMPTY:
                        fan_states[ev.index] = EMPTY
                        log.append(LogEntry(
                            t=t, severity="warning",
                            message=f"Fan {ev.index + 1} pulled and its slot left open — "
                                    "more air now runs back through the hole. Leave a "
                                    "dead fan in, or fit a blank",
                        ))
            elif ev.action == "fit-blank" and ev.index is not None:
                if ev.index in dead_fans and 0 <= ev.index < n_fans:
                    if net is None:
                        log.append(LogEntry(
                            t=t, severity="info",
                            message=f"Blank fitted over fan {ev.index + 1} — the linear "
                                    "airflow model counts only the fans turning, so "
                                    "nothing changes",
                        ))
                    elif fan_states[ev.index] != BLANK:
                        fan_states[ev.index] = BLANK
                        log.append(LogEntry(
                            t=t, severity="info",
                            message=f"Blank fitted over fan {ev.index + 1} — the "
                                    "back-flow path is closed",
                        ))
            elif ev.action == "set-humidity" and ev.value is not None:
                if env.rh_pct is not None:
                    env.rh_pct = max(1.0, min(100.0, ev.value))
                    log.append(LogEntry(t=t, severity="info",
                                        message=f"Inlet air now {env.rh_pct:g}% relative humidity"))
            elif ev.action == "kill-psu":
                if alive_psus > 0:
                    alive_psus -= 1
                    if alive_psus == 0:
                        powered_on = False
                        shutdown_reason = "PSU failure with no redundancy"
                        log.append(LogEntry(t=t, severity="critical",
                                            message="PSU failed — no survivor; power lost"))
                    else:
                        log.append(LogEntry(
                            t=t, severity="warning",
                            message="PSU failed — survivor carrying full load",
                        ))
            elif ev.action == "set-inlet" and ev.value is not None:
                env.inlet_c = ev.value
                log.append(LogEntry(t=t, severity="info",
                                    message=f"Ambient air now {ev.value:g} °C"))
            elif ev.action == "set-filter-months" and ev.value is not None:
                env.filter_months = ev.value
                log.append(LogEntry(t=t, severity="info",
                                    message=f"Filter fouling set to {ev.value:g} months"))
            elif ev.action == "clean-filter":
                env.filter_months = 0
                log.append(LogEntry(t=t, severity="info",
                                    message="Filter changed — airflow restored"))
            elif ev.action == "voltage-sag" and on_battery:
                log.append(LogEntry(
                    t=t, severity="info",
                    message="Line sag — this sled runs from the battery, so nothing changes",
                ))
            elif ev.action == "voltage-sag" and ev.value is not None:
                sag_v_pct = ev.value
                sag_left = ev.seconds if ev.seconds is not None else 10.0
                log.append(LogEntry(
                    t=t, severity="warning",
                    message=f"Feed sagging to {ev.value:g}% of nominal "
                            f"for {sag_left:g} s",
                ))

        # The feed this tick.
        if sag_left > 0:
            v_pct = sag_v_pct
            sag_left -= DT
            if sag_left <= 0:
                sag_v_pct = 100.0
                log.append(LogEntry(t=t, severity="info",
                                    message="Feed voltage recovered"))
        else:
            v_pct = 100.0

        inlet_eff = env.inlet_c
        fouling = fouling_fraction(env)
        sto_lost = storage_perf_lost(cfg, env)

        if powered_on and v_pct < C("brownout_deep_cutoff_pct"):
            powered_on = False
            shutdown_reason = "feed sag beyond ride-through"
            log.append(LogEntry(
                t=t, severity="critical",
                message="Deep sag — below PSU ride-through; power lost",
            ))

        # The battery as the tick begins, and the disconnect that watches it.
        batt_v = batt_pct = psu_v = None
        if on_battery:
            batt_pct = charge_pct
            batt_v = battery_voltage_v(charge_pct)
            if not disconnected and batt_v <= C("dc_disconnect_v"):
                disconnected = True
                if powered_on:
                    powered_on = False
                    shutdown_reason = "site low-voltage disconnect opened"
                    log.append(LogEntry(
                        t=t, severity="critical",
                        message=f"Battery at {batt_v:.1f} V — the site's "
                                "low-voltage disconnect opened; power lost",
                    ))
            # With no current there is no drop along the cable.
            psu_v = 0.0 if disconnected else batt_v

        if powered_on:
            # --- Powers -------------------------------------------------
            cpu_util = wl.cpu_pct / 100.0
            boosting = boost_left > 0 and cpu_util >= 0.999
            cpu_w = _cpu_power(cfg, cpu_util, boosting, cpu_clamp)
            if xr7620:
                cpu_w = sockets * cpu_w
            if boosting:
                boost_left -= DT
            accel_w = _accel_power(cfg, wl.accel_pct / 100.0, accel_clamp)
            gpu_w = _gpu_power(cfg, wl.accel_pct / 100.0, gpu_clamp)
            dimm_w = cfg.dimms * (
                C("dimm_idle_w")
                + (C("dimm_active_w") - C("dimm_idle_w")) * wl.mem_pct / 100.0
            )
            drive_w = _drive_power(cfg, wl.storage_pct / 100.0)
            io_w = float(cfg.io_card_w)
            plat_w = C("xr7620_platform_base_w") if xr7620 else C("platform_base_w")
            fan_w = alive_fans * fan_pmax * (rpm / 100.0) ** 3
            # The same airflow through a clean filter (DCI-071): a what-if
            # beside the bill, not a term in it.
            if net is None:
                fan_clean_w = clean_filter_fan_power(
                    rpm, alive_fans, min(0.05, cfg.drives * C("drive_airflow_penalty")),
                    fouling, floor, fan_pmax,
                )
            else:
                penalty0 = min(0.05, cfg.drives * C("drive_airflow_penalty"))
                rpm0 = rpm * net.clean_speed_ratio(
                    tuple(fan_states),
                    float(max(0.0, 1.0 - penalty0 - fouling) / (1.0 - penalty0)))
                fan_clean_w = alive_fans * fan_pmax * (max(floor, rpm0) / 100.0) ** 3
            if zoned:
                # Each live fan at its own duct's speed.
                zsp = tuple(r / 100.0 for r in zone_rpm)
                fsp = net.speeds(zsp)
                fan_w = sum(fan_pmax * fsp[i] ** 3
                            for i in range(n_fans) if fan_states[i] == LIVE)
                penalty0 = min(0.05, cfg.drives * C("drive_airflow_penalty"))
                ratio = net.clean_total_ratio(
                    tuple(fan_states),
                    float(max(0.0, 1.0 - penalty0 - fouling) / (1.0 - penalty0)), zsp)
                fan_clean_w = sum(
                    fan_pmax * (max(floor, 100.0 * fsp[i] * ratio) / 100.0) ** 3
                    for i in range(n_fans) if fan_states[i] == LIVE)
                rpm = max(zone_rpm)
            fan_at_cap = rpm >= FAN_CEILING_PCT
            if zoned:
                # With one speed per duct, "at the cap" is read off the watts:
                # the live fans draw what they would all at the ceiling. In
                # common mode this is the same test as the speed one.
                live_n = sum(1 for st in fan_states if st == LIVE)
                fan_at_cap = fan_w >= live_n * fan_pmax * (FAN_CEILING_PCT / 100.0) ** 3
            dc = cpu_w + accel_w + dimm_w + drive_w + io_w + plat_w + fan_w
            if n_gpu:
                dc = dc + gpu_w

            active_capacity = alive_psus * psu_w
            if cfg.redundancy == "1+1" and alive_psus == 2:
                load_frac = dc / active_capacity
            else:
                load_frac = dc / max(active_capacity, 1)
            eff = psu_efficiency(min(load_frac, 1.2), supply_curve(cfg))
            ac = dc / eff

            # The brownout arithmetic: constant power, falling voltage,
            # rising current — shared across the surviving PSUs, against
            # an input limit sized to their rating.
            if not on_battery:
                input_v = nominal_v * v_pct / 100.0
                input_a = ac / input_v
                input_limit = (
                    alive_psus * psu_w / nominal_v
                    * C("psu_input_margin")
                )
                if input_a > input_limit:
                    brownout_s += DT
                    if brownout_s >= C("brownout_trip_seconds"):
                        powered_on = False
                        shutdown_reason = "input overcurrent during brownout"
                        log.append(LogEntry(
                            t=t, severity="critical",
                            message="Brownout: input current over the PSU limit — tripped",
                        ))
                else:
                    brownout_s = 0
            else:
                v_at_psu = supply_voltage_v(batt_v, ac, cfg.cable_ohm)
                load_w = ac
                if v_at_psu is None:
                    # No operating point: nothing is delivered this tick.
                    powered_on = False
                    shutdown_reason = "cable cannot deliver the load"
                    log.append(LogEntry(
                        t=t, severity="critical",
                        message=f"{ac:.0f} W is more than {cfg.cable_ohm:g} ohm can carry "
                                f"from {batt_v:.1f} V (V^2 / 4R) — power lost",
                    ))
                    cpu_w = accel_w = gpu_w = dimm_w = drive_w = 0.0
                    io_w = plat_w = fan_w = fan_clean_w = 0.0
                    fan_at_cap = False
                    dc = ac = eff = load_frac = input_a = 0.0
                else:
                    psu_v = v_at_psu
                    input_a = ac / psu_v
                    charge_pct = max(0.0, charge_pct - 100.0 * input_a * DT
                                     / (cfg.battery_ah * SECONDS_PER_HOUR))
                    if psu_v <= C("dc_psu_min_v"):
                        powered_on = False
                        shutdown_reason = "supply input below its minimum on battery"
                        log.append(LogEntry(
                            t=t, severity="critical",
                            message=f"Supply input down to {psu_v:.1f} V with the "
                                    f"battery still at {batt_v:.1f} V — PSU dropped out",
                        ))

            # DC-side overcurrent trip: the surviving budget is one PSU in
            # 1+1, all PSUs otherwise.
            trip_budget = (
                psu_w if cfg.redundancy == "1+1"
                else alive_psus * psu_w
            )
            if dc > C("psu_overcurrent_trip_fraction") * trip_budget:
                overcurrent_s += DT
                if overcurrent_s >= C("psu_overcurrent_trip_seconds"):
                    powered_on = False
                    shutdown_reason = "PSU overcurrent trip"
                    log.append(LogEntry(
                        t=t, severity="critical",
                        message="Sustained overcurrent — PSU tripped, sled hard-off",
                    ))
            else:
                overcurrent_s = 0

            # --- Airflow & zone temperatures -----------------------------
            if net is None:
                m_dot, cfm = _airflow_kgps(cfg, env, rpm, alive_fans, fouling,
                                           fan_cfm if xr7620 else None)
                # Lane split after the fan wall.
                m_a = m_dot * C("lane_a_share")
                m_b = m_dot * (1.0 - C("lane_a_share"))
            elif zoned:
                m_dot, cfm, duct_cfm, m_zone, back_cfm, zone_air = _zoned_air(
                    cfg, net, env, tuple(fan_states), fouling,
                    tuple(r / 100.0 for r in zone_rpm), fan_cfm)
                m_a, m_b = m_zone[0], m_zone[1]
            else:
                # Each duct's own air, from the network (DCI-298).
                m_dot, cfm, duct_cfm, m_zone, back_cfm, zone_air = _network_air(
                    cfg, net, env, tuple(fan_states), fouling, rpm, fan_cfm)
                m_a, m_b = m_zone[0], m_zone[1]
            # Front zone: filter, then drives, heat the intake air first.
            front_out = inlet_eff + drive_w / (m_dot * cp)
            if xr7620:
                # One stream, front to back: the processors and memory heat
                # all of it, and the card zone behind them inhales that.
                lane_a_out = front_out + (cpu_w + dimm_w) / (m_dot * cp)
                lane_b_out = lane_a_out + (gpu_w + accel_w + io_w) / (m_dot * cp)
            else:
                lane_a_out = front_out + (cpu_w + dimm_w) / (m_a * cp)
                lane_b_out = front_out + (accel_w + io_w) / (m_b * cp)
            # Whole-box heat balance: everything electrical becomes heat
            # (computed after the thermal masses below — a part that is
            # still warming keeps some of its watts).

            # Component steady-states, approached with first-order lag.
            # The socket inhales at its lane's exit — in a short-depth
            # sled the DIMM bank is immediately upstream of it, so the
            # CPU sees the lane's full preheat (the airflow reality the
            # short chassis makes stark).
            sock_ss: list[float] = []
            if xr7620 and zoned:
                # Each socket behind its own duct, with its own lag.
                sock_ss = [
                    front_out + ((cpu_w + dimm_w) / sockets) / (m_z * cp)
                    + (cpu_w / sockets) * C("cpu_r_th")
                    for m_z in m_zone
                ]
                t_cpu_ss = max(sock_ss)
            elif xr7620 and net is not None:
                # Two sockets side by side, each behind its own three fans.
                # The read-out is the socket behind the weaker duct: half
                # the processors' and memory's heat into that duct's air.
                t_cpu_ss = (
                    front_out
                    + ((cpu_w + dimm_w) / sockets) / (min(m_a, m_b) * cp)
                    + (cpu_w / sockets) * C("cpu_r_th")
                )
            elif xr7620:
                t_cpu_ss = lane_a_out + (cpu_w / sockets) * C("cpu_r_th")
            else:
                t_cpu_ss = lane_a_out + cpu_w * C("cpu_r_th")
            # A double-width card inhales the processors' exhaust.
            t_gpu_ss = (
                lane_a_out + (gpu_w / n_gpu) * C("gpu_r_th") if n_gpu else lane_a_out
            )
            n_accel = cfg.accels_single_wide
            t_accel_ss = (
                lane_b_out + (accel_w / max(n_accel, 1)) * C("accel_r_th")
                if n_accel else lane_b_out
            )
            t_drive_ss = inlet_eff + 8.0 + 10.0 * (wl.storage_pct / 100.0)

            t_cpu += (t_cpu_ss - t_cpu) * DT / C("cpu_tau")
            if sock_ss:
                t_sock = [x + (ss_z - x) * DT / C("cpu_tau")
                          for x, ss_z in zip(t_sock, sock_ss)]
                t_cpu = max(t_sock)
            t_accel += (t_accel_ss - t_accel) * DT / C("accel_tau")
            if n_gpu:
                t_gpu += (t_gpu_ss - t_gpu) * DT / C("gpu_tau")
            else:
                t_gpu = lane_a_out
            t_drive += (t_drive_ss - t_drive) * DT / C("drive_tau")

            # Heat the air carries out = DC minus what the two thermal
            # masses are still absorbing. A first-order mass with
            # C = τ/R_th stores (T_ss − T)/R_th watts while it warms and
            # gives them back while it cools; settled, the term is zero
            # and ΔT = DC/(ṁ·cp) exactly. Storage is capped at the
            # part's own power, so air never leaves colder than it came.
            if sock_ss:
                stored = sum(
                    max(-cpu_w / sockets,
                        min(cpu_w / sockets, (ss_z - x) / C("cpu_r_th")))
                    for x, ss_z in zip(t_sock, sock_ss))
            elif xr7620:
                stored = sockets * max(
                    -cpu_w / sockets,
                    min(cpu_w / sockets, (t_cpu_ss - t_cpu) / C("cpu_r_th")),
                )
            else:
                stored = max(-cpu_w, min(cpu_w, (t_cpu_ss - t_cpu) / C("cpu_r_th")))
            if n_gpu:
                stored += n_gpu * max(
                    -gpu_w / n_gpu,
                    min(gpu_w / n_gpu, (t_gpu_ss - t_gpu) / C("gpu_r_th")),
                )
            if n_accel:
                stored += n_accel * max(
                    -accel_w / n_accel,
                    min(accel_w / n_accel,
                        (t_accel_ss - t_accel) / C("accel_r_th")),
                )
            exhaust = inlet_eff + (dc - stored) / (m_dot * cp)

            # --- Fan controller (DCI-098) ---------------------------------
            # The default law adds kp × error every tick: an integral
            # controller, unchanged. A PI (opt-in) acts on the same error.
            err = t_cpu - C("cpu_target_c")
            owner = "cpu"
            if n_accel:
                if t_accel - C("accel_target_c") > err:
                    owner = "accel"
                err = max(err, t_accel - C("accel_target_c"))
            if n_gpu:
                if t_gpu - C("gpu_target_c") > err:
                    owner = "gpu"
                err = max(err, t_gpu - C("gpu_target_c"))
            if zoned:
                # Zone-first: each duct's loop acts on the part it cools, so
                # the survivors next to a dead fan speed up and the healthy
                # duct holds the speed its own part asks for.
                rear = -1e9
                if n_accel:
                    rear = max(rear, t_accel - C("accel_target_c"))
                if n_gpu:
                    rear = max(rear, t_gpu - C("gpu_target_c"))
                if xr7620:
                    zone_err = [max(x - C("cpu_target_c"), rear) for x in t_sock]
                else:
                    zone_err = [t_cpu - C("cpu_target_c"), rear]
                zone_rpm = [max(floor, min(100.0, r + C("fan_kp") * e))
                            for r, e in zip(zone_rpm, zone_err)]
                rpm = max(zone_rpm)
            elif loop is None:
                rpm = max(floor, min(100.0, rpm + C("fan_kp") * err))
            else:
                def ss(u: float, _owner: str = owner) -> float:
                    return steady_c(
                        cfg, env, u, alive_fans, fouling,
                        fan_cfm if xr7620 else None, inlet_eff,
                        (cpu_w, dimm_w, drive_w, gpu_w, accel_w, io_w),
                        sockets, n_gpu, _owner, net, tuple(fan_states),
                    )
                g_hat = 0.0
                if loop.mode == "pi":
                    u_star = settling_speed(ss, C(f"{owner}_target_c"), floor, 100.0)
                    g_hat = central_difference(ss, u_star, C("fan_ghat_delta_pct"))
                if e_prev is None:
                    e_prev = err
                rpm = fan_step(loop, rpm, err, e_prev, g_hat, floor, 100.0,
                               ti_s=C(f"{owner}_tau"))
                e_prev = err

            # --- Protective behaviors -------------------------------------
            was_throttling = cpu_clamp < 1.0
            if t_cpu > C("cpu_throttle_c"):
                cpu_clamp = max(0.1, cpu_clamp - 0.10)
                if not was_throttling:
                    log.append(LogEntry(t=t, severity="warning",
                                        message="CPU throttling engaged"))
            elif cpu_clamp < 1.0 and t_cpu < C("cpu_throttle_c") - 4:
                cpu_clamp = min(1.0, cpu_clamp + 0.05)
                if cpu_clamp >= 1.0:
                    log.append(LogEntry(t=t, severity="info",
                                        message="CPU throttling released"))
            if n_accel and t_accel > C("accel_throttle_c"):
                if accel_clamp >= 1.0:
                    log.append(LogEntry(t=t, severity="warning",
                                        message="Accelerator throttling engaged"))
                accel_clamp = max(0.1, accel_clamp - 0.10)
            elif accel_clamp < 1.0 and t_accel < C("accel_throttle_c") - 4:
                accel_clamp = min(1.0, accel_clamp + 0.05)
                if accel_clamp >= 1.0:
                    log.append(LogEntry(t=t, severity="info",
                                        message="Accelerator throttling released"))

            if n_gpu and t_gpu > C("gpu_throttle_c"):
                if gpu_clamp >= 1.0:
                    log.append(LogEntry(t=t, severity="warning",
                                        message="GPU throttling engaged"))
                gpu_clamp = max(0.1, gpu_clamp - 0.10)
            elif gpu_clamp < 1.0 and t_gpu < C("gpu_throttle_c") - 4:
                gpu_clamp = min(1.0, gpu_clamp + 0.05)
                if gpu_clamp >= 1.0:
                    log.append(LogEntry(t=t, severity="info",
                                        message="GPU throttling released"))

            if t_cpu >= C("cpu_shutdown_c"):
                overtemp_s += DT
                if overtemp_s >= C("shutdown_sustain_seconds"):
                    powered_on = False
                    shutdown_reason = "critical CPU overtemperature"
                    log.append(LogEntry(
                        t=t, severity="critical",
                        message="Critical CPU overtemp — emergency power-off",
                    ))
            else:
                overtemp_s = 0
            if inlet_eff >= C("inlet_shutdown_c") and powered_on:
                powered_on = False
                shutdown_reason = "ambient air over limit"
                log.append(LogEntry(
                    t=t, severity="critical",
                    message="Ambient over limit — emergency power-off",
                ))
        else:
            # Dark sled: no powers, temperatures decay toward ambient.
            cpu_w = accel_w = dimm_w = drive_w = io_w = plat_w = fan_w = 0.0
            gpu_w = fan_clean_w = 0.0
            fan_at_cap = False
            dc = ac = 0.0
            eff = 0.0
            load_frac = 0.0
            cfm = 0.0
            zone_air = None
            input_a = 0.0
            if on_battery:
                psu_v = 0.0 if disconnected else batt_v
            front_out = lane_a_out = lane_b_out = inlet_eff
            exhaust = inlet_eff
            t_cpu += (inlet_eff - t_cpu) * DT / C("cpu_tau")
            t_accel += (inlet_eff - t_accel) * DT / C("accel_tau")
            if n_gpu:
                t_gpu += (inlet_eff - t_gpu) * DT / C("gpu_tau")
            else:
                t_gpu = inlet_eff
            t_drive += (inlet_eff - t_drive) * DT / C("drive_tau")
            rpm = 0.0
            if t_sock:
                t_sock = [x + (inlet_eff - x) * DT / C("cpu_tau") for x in t_sock]
            zone_rpm = [0.0] * len(zone_rpm)

        cpu_throttling = cpu_clamp < 1.0
        if cpu_throttling or accel_clamp < 1.0 or gpu_clamp < 1.0:
            throttle_seconds += 1
        peak_dc = max(peak_dc, dc)
        peak_ac = max(peak_ac, ac)

        # Region temperatures for the chassis coloring (ids from anatomy.py).
        fan_air = inlet_eff + 1.0 if powered_on else inlet_eff
        region_temps = {
            "filter": round(inlet_eff, 1),
            "backplane": round(t_drive, 1),
            **{f"fan-{i}": round(inlet_eff if i in dead_fans else fan_air, 1)
               for i in range(n_fans)},
            "dimm-a": round(t_cpu - 25 if powered_on else inlet_eff, 1),
            "cpu1": round(t_cpu, 1),
            "dimm-b": round(t_cpu - 25 if powered_on else inlet_eff, 1),
            "accel-riser": round(t_accel, 1),
            "ocp": round(lane_b_out, 1),
            "bmc": round(front_out + 6 if powered_on else inlet_eff, 1),
            "psu-a": round(exhaust, 1),
            "psu-b": round(exhaust if cfg.psu_count == 2 else inlet_eff, 1),
        }
        if xr7620:
            # The XR7620 map draws a second socket and two card bays.
            region_temps["cpu2"] = round(t_cpu, 1)
            if t_sock:
                region_temps["cpu1"] = round(t_sock[0], 1)
                region_temps["cpu2"] = round(t_sock[1], 1)
            region_temps["gpu-1"] = round(t_gpu if n_gpu >= 1 else lane_a_out, 1)
            region_temps["gpu-2"] = round(t_gpu if n_gpu >= 2 else lane_a_out, 1)

        cable_w = None
        if on_battery:
            v_pct = 100.0 * psu_v / C("dc_nominal_v")
            cable_w = input_a * input_a * cfg.cable_ohm

        # Network airflow read-outs (DCI-298); absent on the linear model.
        zone_cfm = backflow_cfm = shortfall_pct = None
        if net is not None:
            if zone_air is not None:
                zone_cfm = {zid: round(q, 1) for zid, q in zip(net.ids, duct_cfm)}
                backflow_cfm = round(back_cfm, 1)
                shortfall_pct = round(zone_air.shortfall_pct, 1)
            else:
                zone_cfm = {zid: 0.0 for zid in net.ids}
                backflow_cfm = shortfall_pct = 0.0
        zone_rpm_out = zone_temp_out = None
        if zoned:
            zone_rpm_out = {z: round(r, 1) for z, r in zip(net.ids, zone_rpm)}
            temps = t_sock if xr7620 else [t_cpu, t_accel]
            zone_temp_out = {z: round(x, 2) for z, x in zip(net.ids, temps)}

        trace.append(SimState(
            t=t,
            powered_on=powered_on,
            cpu_power_w=round(cpu_w, 1),
            accel_power_w=round(accel_w, 1),
            dimm_power_w=round(dimm_w, 1),
            drive_power_w=round(drive_w, 1),
            io_power_w=round(io_w, 1),
            platform_power_w=round(plat_w, 1),
            fan_power_w=round(fan_w, 1),
            gpu_power_w=round(gpu_w, 1),
            dc_power_w=round(dc, 1),
            ac_power_w=round(ac, 1),
            psu_efficiency=round(eff, 4),
            psu_load_pct=round(100 * load_frac, 1),
            alive_psus=alive_psus,
            input_v_pct=round(v_pct, 1),
            input_current_a=round(input_a, 2),
            fan_rpm_pct=round(rpm, 1),
            alive_fans=alive_fans,
            airflow_cfm=round(cfm, 1),
            fouling_pct=round(100 * fouling, 1),
            fan_power_clean_w=round(fan_clean_w, 1),
            fan_ceiling=fan_at_cap,
            inlet_effective_c=round(inlet_eff, 2),
            cpu_temp_c=round(t_cpu, 2),
            accel_temp_c=round(t_accel, 2),
            gpu_temp_c=round(t_gpu, 2),
            drive_temp_c=round(t_drive, 2),
            exhaust_c=round(exhaust, 2),
            delta_t_c=round(exhaust - inlet_eff, 2),
            cpu_throttling=cpu_throttling,
            accel_throttling=accel_clamp < 1.0,
            perf_lost_pct=round(100 * (1 - cpu_clamp), 0),
            accel_perf_lost_pct=round(100 * (1 - accel_clamp), 0),
            gpu_throttling=gpu_clamp < 1.0,
            gpu_perf_lost_pct=round(100 * (1 - gpu_clamp), 0),
            storage_perf_lost_pct=round(sto_lost, 0),
            region_temps=region_temps,
            input_voltage_v=None if psu_v is None else round(psu_v, 3),
            battery_voltage_v=None if batt_v is None else round(batt_v, 3),
            battery_pct=None if batt_pct is None else round(batt_pct, 3),
            cable_loss_w=None if cable_w is None else round(cable_w, 2),
            zone_cfm=zone_cfm,
            backflow_cfm=backflow_cfm,
            near_zone_shortfall_pct=shortfall_pct,
            zone_rpm_pct=zone_rpm_out,
            zone_temp_c=zone_temp_out,
        ))

    last = trace[-1]
    stranded: dict[str, float] = {}
    if on_battery:
        disconnect_v = C("dc_disconnect_v")
        min_v = C("dc_psu_min_v")
        drop_v = dropout_battery_v(load_w, cfg.cable_ohm, min_v)
        stranded = {
            "battery_dropout_v": round(drop_v, 2),
            "disconnect_v": disconnect_v,
            "supply_min_v": min_v,
            "stranded_pct": round(max(
                0.0, battery_charge_pct(drop_v) - battery_charge_pct(disconnect_v)
            ), 2),
        }
    summary = Summary(
        peak_dc_w=round(peak_dc, 1),
        peak_ac_w=round(peak_ac, 1),
        steady_dc_w=last.dc_power_w,
        steady_cpu_temp_c=last.cpu_temp_c,
        throttle_seconds=throttle_seconds,
        shutdown=not last.powered_on,
        shutdown_reason=shutdown_reason,
        **stranded,
    )
    return trace, log, summary
