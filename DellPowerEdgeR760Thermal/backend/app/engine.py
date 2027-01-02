"""Pure physics engine for the R760 power & thermal simulator.

``simulate(scenario)`` returns the deterministic timestepped trace of the
configured server under the given workload, environment, and timed events
— the causal chain the spec exists to teach: configuration → load → power
→ heat → fan response → feedback. Same purity rule as every twin in this
repo: no FastAPI, no IO, no timers, no randomness — the frontend owns the
playback clock, and each ``SimState`` is plain data.

Two identities hold by construction and are asserted in the tests, in the
house style of the Alienware energy identity and the IR7000 heat balance:

* **Power balance, every tick**: the component powers sum exactly to the
  DC total, and wall AC equals DC ÷ efficiency at the load point. The fan
  feedback loop — fans heat the box they cool — is therefore an asserted
  fact, not a UI claim.
* **Heat balance**: all DC power becomes heat, and at steady state the
  exhaust temperature is inlet + DC ÷ (ṁ·cp) — the IR7000 twin's
  identity, seen from inside one server. During a transient the air
  carries only the heat the parts have released: a cold heatsink soaks
  up watts before it passes them on, so ``air_heat_w`` lags
  ``dc_power_w`` and the exhaust can never be hotter than the silicon
  heating it. (PSU conversion loss, AC − DC, is vented by the
  PSUs' own rear airflow and deliberately kept outside the front-to-back
  path — the spec's §5.1 simplification, stated honestly.)

The model is simplified and legible on purpose (spec §1): serial thermal
zones, first-order thermal masses, and a fan controller. The default fan
law, ``rpm += kp × error`` each tick, was long described as proportional;
it is an integral controller, and its ringing decays at a rate no gain can
change (DCI-098, ``docs/spec_fan_loop.md``). ``ServerConfig.fan_controller``
selects a PI controller from ``twinkit.fancontrol`` instead, opt-in, so the
default trace is the one every earlier lesson was written against. Correct
relationships and orders of magnitude, not CFD.
"""

from __future__ import annotations

from dataclasses import replace
from typing import NamedTuple

from twinkit import air as twin_air
from twinkit import roomthermal as rt
from twinkit.aisle import AisleParams, AislePoint, point as aisle_point
from twinkit.aisle import solve_pressure as aisle_pressure
from twinkit.fancontrol import (
    FanLoop,
    central_difference,
    lag_factor,
    scheduled_gain,
    settling_speed,
)
from twinkit.fancontrol import step as fan_step

from .airfield import AirInputs
from .constants import PSU_EFFICIENCY_CURVE, value as C
from .leveling import L
from .room import (
    ON_UPS,
    SEALED_FLOW_FLOOR,
    build_room,
    lines as room_lines,
    next_line_s,
    outage_plant,
    restart_plant,
)
from .models import (
    AisleSimState,
    CappedAisleSimState,
    CappedSimState,
    CappedSpareAisleSimState,
    CappedSpareSimState,
    ROOM_STATE,
    Environment,
    LogEntry,
    RoomSettings,
    Scenario,
    ServerConfig,
    SimState,
    SpareAisleSimState,
    SpareSimState,
    Summary,
    Workload,
)

DT = 1.0  # sim timestep, seconds — fixed; playback pacing is the frontend's


def psu_efficiency(load_fraction: float) -> float:
    """Piecewise-linear interpolation over the Titanium-class curve."""
    pts = PSU_EFFICIENCY_CURVE
    if load_fraction <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if load_fraction <= x1:
            f = (load_fraction - x0) / (x1 - x0)
            return y0 + f * (y1 - y0)
    return pts[-1][1]


def hot_spare_configured(cfg: ServerConfig) -> bool:
    """Hot spare needs a redundant pair: two supplies in 1+1."""
    return (
        cfg.psu_mode == "hot-spare"
        and cfg.redundancy == "1+1" and cfg.psu_count == 2
    )


def pair_wall_power(dc_w: float, capacity_w: float, *, asleep: bool,
                    sleep_w: float = 0.0) -> float:
    """Wall watts of a healthy 1+1 pair at one DC load. ``asleep`` is hot
    spare with one supply sleeping (the other carries everything and the
    sleeper adds its own draw); otherwise the two share the load."""
    cap = max(capacity_w, 1)
    if asleep:
        return dc_w / psu_efficiency(min(dc_w / cap, 1.2)) + sleep_w
    return dc_w / psu_efficiency(min(dc_w / (2 * cap), 1.2))


def hot_spare_saving_w(dc_w: float, capacity_w: float, sleep_w: float = 0.0) -> float:
    """Wall watts hot spare saves over sharing with the spare asleep.
    Negative when the sleeper's draw is more than the efficiency gain."""
    return (
        pair_wall_power(dc_w, capacity_w, asleep=False)
        - pair_wall_power(dc_w, capacity_w, asleep=True, sleep_w=sleep_w)
    )


def hot_spare_break_even_w(capacity_w: float, sleep_w: float) -> float:
    """The lightest DC load, in whole watts, at which hot spare stops
    costing wall watts once the sleeping supply draws ``sleep_w``: below
    it the sleeper's draw is more than the efficiency gain. 0 when the
    sleeper draws nothing. If no load up to the wake threshold pays, the
    wake threshold is returned: there the spare is awake anyway and the
    two modes are the same. The gross saving is not monotonic on this
    curve (it dips at the curve's 20% knee), so this is a scan from the
    bottom, not a root of one crossing."""
    if sleep_w <= 0:
        return 0.0
    top = int(C("psu_hot_spare_wake_fraction") * capacity_w)
    for dc in range(1, top + 1):
        if hot_spare_saving_w(float(dc), capacity_w, sleep_w) >= 0:
            return float(dc)
    return float(top)


def _cpu_power(cfg: ServerConfig, util: float, boost: bool, clamp: float) -> float:
    """Per spec §4: P = idle + (TDP − idle) × util^1.4, times sockets,
    boosted briefly at full load, clamped by the throttle multiplier."""
    tdp = float(cfg.cpu_tdp_w)
    idle = C("cpu_idle_fraction") * tdp
    p = idle + (tdp - idle) * (util ** C("cpu_util_exponent"))
    if boost and util >= 0.999:
        p = tdp * C("cpu_boost_multiplier")
    return cfg.sockets * p * clamp


def _gpu_power(cfg: ServerConfig, util: float, clamp: float) -> float:
    total = 0.0
    for count, tdp in (
        (cfg.gpus_double_wide, C("gpu_dw_tdp")),
        (cfg.accels_single_wide, C("gpu_sw_tdp")),
    ):
        if count:
            idle = C("gpu_idle_fraction") * tdp
            p = idle + (tdp - idle) * (util ** C("cpu_util_exponent"))
            total += count * p
    return total * clamp


def _idle_powers(cfg: ServerConfig) -> tuple[float, float]:
    """(CPU, GPU) watts at 0% utilization: what a power cap cannot take."""
    cpu = cfg.sockets * C("cpu_idle_fraction") * float(cfg.cpu_tdp_w)
    gpu = C("gpu_idle_fraction") * (
        cfg.gpus_double_wide * C("gpu_dw_tdp")
        + cfg.accels_single_wide * C("gpu_sw_tdp")
    )
    return cpu, gpu


def _capped_power(p: float, cap_clamp: float, idle: float) -> float:
    """One part's power under the cap's clamp (TI-104). The cap takes speed,
    never the idle draw: the result stays at or above idle, or at ``p``
    where ``p`` is already below it."""
    if cap_clamp >= 1.0:
        return p
    return max(p * cap_clamp, min(p, idle))


def _drive_power(cfg: ServerConfig, sto: float) -> float:
    active, idle = {
        "12x3.5": (C("hdd_active_w"), C("hdd_idle_w")),
        "24x2.5": (C("ssd_active_w"), C("ssd_idle_w")),
        "16xE3.S": (C("nvme_active_w"), C("nvme_idle_w")),
    }[cfg.chassis]
    return cfg.drives * (idle + (active - idle) * sto)


def _airflow_penalty(cfg: ServerConfig, env: Environment) -> float:
    """Fraction of the fans' free-air flow lost to the chassis' own
    obstructions and a blocked intake."""
    penalty = min(0.15, cfg.drives * C("drive_airflow_penalty"))
    if cfg.dimms >= 32:
        penalty += C("dimm_airflow_penalty")
    penalty += env.blocked_intake_pct / 100.0
    return penalty


def air_density(env: Environment, inlet_c: float | None = None) -> float:
    """kg/m³ of the air the fans move. The constant mode is the figure every
    earlier trace used; the ideal-gas mode (DCI-320) is dry air at the site's
    standard pressure and the temperature breathed: ``inlet_c`` where
    recirculation has warmed it, else the environment's own."""
    if env.air_model == "ideal-gas":
        return twin_air.density(
            env.altitude_m, env.inlet_c if inlet_c is None else inlet_c)
    return C("air_density_sl") * (
        1.0 - C("altitude_density_per_km") * env.altitude_m / 1000.0
    )


def _airflow_kgps(cfg: ServerConfig, env: Environment, rpm_pct: float,
                  alive_fans: int, inlet_c: float | None = None) -> tuple[float, float]:
    """(mass flow kg/s, volumetric CFM) at the current fan state."""
    cfm_per = C("fan_cfm_gold") if cfg.fan_kit == "gold" else C("fan_cfm_std")
    penalty = _airflow_penalty(cfg, env)
    cfm = cfm_per * alive_fans * (rpm_pct / 100.0) * max(0.0, 1.0 - penalty)
    density = air_density(env, inlet_c)
    m_dot = max(cfm, 1.0) * C("cfm_to_m3s") * density  # floor avoids div-by-0
    return m_dot, cfm


class DieSteady(NamedTuple):
    """The zone and die temperatures one tick's powers settle to at a held
    fan speed, with every watt reaching the air at once (the targets the
    thermal masses chase)."""

    m_dot: float
    cfm: float
    front_out: float
    m_b: float
    lane_b_out: float
    r_cpu_eff: float
    t_cpu_ss: float
    t_gpu_ss: float
    n_gpu: int


def die_steady(cfg: ServerConfig, env: Environment, rpm: float, alive_fans: int,
               inlet_c: float, share: float | None, cpu_w: float, dimm_w: float,
               gpu_w: float, io_w: float, drive_w: float) -> DieSteady:
    """Steady CPU and GPU temperatures as a pure function of fan speed, for
    the tick and for the PI controller's plant gain (DCI-098). ``share`` is
    the aisle's flow share (None outside aisle mode)."""
    r_cpu = (
        C("cpu_r_th_hp") if cfg.heatsink == "high-performance" else C("cpu_r_th_std")
    )
    cp = C("air_cp")
    m_dot, cfm = _airflow_kgps(cfg, env, rpm, alive_fans, inlet_c)
    if share is not None:
        # The fans deliver less against a starved aisle, more into
        # a pressurised one.
        m_dot = m_dot * share
        cfm = cfm * share
    # Front zone: drives heat the intake air first.
    front_out = inlet_c + drive_w / (m_dot * cp)
    # Lane split after the fan wall.
    m_a = m_dot * C("lane_a_share")
    m_b = m_dot * (1.0 - C("lane_a_share"))
    lane_a_out = front_out + (cpu_w + dimm_w) / (m_a * cp)
    lane_b_out = front_out + (gpu_w + io_w) / (m_b * cp)
    cpu_air = (front_out + lane_a_out) / 2.0
    # Heatsink convection weakens as airflow falls (R ∝ flow^-n):
    # this is what makes the controller buy temperature with fan
    # watts, and so what closes the fan-power feedback loop.
    # The rated resistance is the best case, reached at the
    # reference airflow; it only degrades below it.
    r_cpu_eff = r_cpu * max(1.0, (
        C("heatsink_ref_cfm") / max(cfm, 1.0)
    ) ** C("heatsink_flow_exponent"))
    t_cpu_ss = cpu_air + (cpu_w / max(cfg.sockets, 1)) * r_cpu_eff
    gpu_air = (front_out + lane_b_out) / 2.0
    n_gpu = cfg.gpus_double_wide + cfg.accels_single_wide
    t_gpu_ss = gpu_air + (gpu_w / max(n_gpu, 1)) * C("gpu_r_th") if n_gpu else gpu_air
    return DieSteady(m_dot, cfm, front_out, m_b, lane_b_out, r_cpu_eff,
                     t_cpu_ss, t_gpu_ss, n_gpu)


def fan_loop(cfg: ServerConfig) -> FanLoop:
    """The fan controller a build runs (DCI-098)."""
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


class LoopTick(NamedTuple):
    """What the fan controller saw and did on one tick (DCI-098): served by
    /api/fanloop, never part of the trace."""

    t: int
    err_k: float
    owner: str        # "cpu" or "gpu": whose error the controller acted on
    g_here: float     # plant gain, K per % rpm, at the fans' speed this tick
    u_settle: float   # % rpm where this tick's steady die meets its target
    g_settle: float   # plant gain there: what the scheduled PI uses
    kc: float         # PI gain used (the integral law's kp in that mode)
    command_pct: float


# --- Contained cold aisle (DCI-078) -----------------------------------------
# In recirculation_mode="aisle" this server stands for a row of identical
# servers fed by one contained cold aisle. Each tick the row's fans run at
# this server's rpm, the row's heat is row_servers times the heat this
# server's air carried on the previous tick, and twinkit.aisle solves the
# aisle pressure. The server then breathes the aisle's mixed inlet and pulls
# the flow its fans deliver against that pressure. The fan controller is
# untouched: it still acts on die temperature, which is how faster fans end
# up breathing more of their own exhaust.


def aisle_supply_m3s(cfg: ServerConfig, env: Environment) -> float:
    """The cooling units' supply: supply_ratio times what the row's fans
    move at full speed in free air (every fan, no impedance)."""
    cfm_per = C("fan_cfm_gold") if cfg.fan_kit == "gold" else C("fan_cfm_std")
    full = env.row_servers * C("fan_count") * cfm_per * C("cfm_to_m3s")
    return env.supply_ratio * full


def aisle_params(cfg: ServerConfig, env: Environment, alive_fans: int,
                 server_heat_w: float) -> AisleParams:
    """The row as twinkit.aisle sees it. Q_nom is the row's free-delivery
    flow at 100% rpm with this server's live fans and impedance; the fan
    curve's shut-off is the R760 fan wall's at full speed."""
    cfm_per = C("fan_cfm_gold") if cfg.fan_kit == "gold" else C("fan_cfm_std")
    cfm_full = cfm_per * alive_fans * max(0.0, 1.0 - _airflow_penalty(cfg, env))
    density = air_density(env)
    return AisleParams(
        heat_w=env.row_servers * server_heat_w,
        supply_c=env.inlet_c,
        supply_m3s=aisle_supply_m3s(cfg, env),
        leak_area_m2=env.leak_area_m2,
        design_rise_k=0.0,
        shutoff_pa=C("aisle_fan_shutoff_pa"),
        discharge_coeff=C("aisle_discharge_coeff"),
        rho=density,
        cp=C("air_cp"),
        nominal_m3s=env.row_servers * max(cfm_full, 1.0) * C("cfm_to_m3s"),
    )


def aisle_flow_share(params: AisleParams, pt: AislePoint) -> float:
    """What the servers actually pull, over their free-air flow at this
    speed: below 1 when the aisle is starved, above 1 when it is
    pressurised. sqrt(1 + p / (a ω²))."""
    free = pt.omega * params.nominal_m3s
    if free > 0:
        return pt.server_m3s / free
    return 1.0


def aisle_point_no_supply(params: AisleParams, omega: float) -> AislePoint:
    """The aisle with its cooling units' fans stopped (DCI-283): no supply,
    so every cubic metre the row pulls comes in through the containment's
    gaps, from the room. ``twinkit.aisle`` solves the pressure (``Q_c = 0``
    is inside its bracket); the flows follow from its two laws, and the
    inlet is the room's air (``params.supply_c``). ``aisle.point`` itself
    divides by the supply, so it is not used here. No air is taken to come
    back through the stopped cooling units (estimate: their dampers shut),
    which is the starved end of the range. With no gaps at all the
    fans would stall; the flow is held at ``SEALED_FLOW_FLOOR`` of free air
    instead, a numerical guard and not a figure anyone measured."""
    pressure = aisle_pressure(params, omega)
    x = omega * omega + pressure / params.shutoff_pa
    q_s = params.nominal_m3s * x ** 0.5 if x > 0 else 0.0
    q_s = max(q_s, SEALED_FLOW_FLOOR * omega * params.nominal_m3s)
    exhaust = params.supply_c
    if q_s > 0:
        exhaust = params.supply_c + params.heat_w / (params.rho * params.cp * q_s)
    return AislePoint(
        omega=omega,
        pressure_pa=pressure,
        server_m3s=q_s,
        leak_m3s=-q_s,
        recirc_frac=1.0 if q_s > 0 else 0.0,
        inlet_c=params.supply_c,
        exhaust_c=exhaust,
        fan_power_rel=omega * omega * omega,
    )


def _aisle_at(params: AisleParams, omega: float) -> AislePoint:
    """The aisle point, with or without a supply."""
    if params.supply_m3s > 0:
        return aisle_point(params, omega)
    return aisle_point_no_supply(params, omega)


def aisle_steady_error(cfg: ServerConfig, env: Environment, wl: Workload,
                       alive_fans: int, cpu_clamp: float, gpu_clamp: float,
                       rpm: float) -> float:
    """The fan controller's error (K) once everything has settled at a held
    fan speed ``rpm`` in aisle mode: the steady die temperature minus its
    target, the larger of CPU and GPU. The controller integrates this error,
    so it rests where the error is zero (or at the floor or at 100%). The
    same zone equations as the tick, with every watt released to the air."""
    r_cpu = (
        C("cpu_r_th_hp") if cfg.heatsink == "high-performance" else C("cpu_r_th_std")
    )
    fan_pmax = C("fan_pmax_gold_w") if cfg.fan_kit == "gold" else C("fan_pmax_std_w")
    cp = C("air_cp")
    cpu_w = _cpu_power(cfg, wl.cpu_pct / 100.0, False, cpu_clamp)
    gpu_w = _gpu_power(cfg, wl.gpu_pct / 100.0, gpu_clamp)
    dimm_w = cfg.dimms * (
        C("dimm_idle_w")
        + (C("dimm_active_w") - C("dimm_idle_w")) * wl.mem_pct / 100.0
    )
    drive_w = _drive_power(cfg, wl.storage_pct / 100.0)
    io_w = float(cfg.io_card_w)
    fan_w = alive_fans * fan_pmax * (rpm / 100.0) ** 3
    dc = cpu_w + gpu_w + dimm_w + drive_w + io_w + C("platform_base_w") + fan_w
    params = aisle_params(cfg, env, alive_fans, dc)
    pt = aisle_point(params, rpm / 100.0)
    share = aisle_flow_share(params, pt)
    m_dot, cfm = _airflow_kgps(cfg, env, rpm, alive_fans, pt.inlet_c)
    m_dot = m_dot * share
    cfm = cfm * share
    front_out = pt.inlet_c + drive_w / (m_dot * cp)
    lane_a_out = front_out + (cpu_w + dimm_w) / (m_dot * C("lane_a_share") * cp)
    r_cpu_eff = r_cpu * max(1.0, (
        C("heatsink_ref_cfm") / max(cfm, 1.0)
    ) ** C("heatsink_flow_exponent"))
    t_cpu_ss = (front_out + lane_a_out) / 2.0 + (cpu_w / max(cfg.sockets, 1)) * r_cpu_eff
    err = t_cpu_ss - C("cpu_target_c")
    n_gpu = cfg.gpus_double_wide + cfg.accels_single_wide
    if n_gpu:
        lane_b_out = front_out + (gpu_w + io_w) / (
            m_dot * (1.0 - C("lane_a_share")) * cp)
        t_gpu_ss = (front_out + lane_b_out) / 2.0 + (gpu_w / n_gpu) * C("gpu_r_th")
        err = max(err, t_gpu_ss - C("gpu_target_c"))
    return err


def aisle_stable_speeds(cfg: ServerConfig, env: Environment, wl: Workload,
                        alive_fans: int, cpu_clamp: float, gpu_clamp: float,
                        floor: float) -> list[float]:
    """Every fan speed (% rpm) the controller can rest at for these settings,
    lowest first. The controller adds kp × error each second, so a speed is
    a resting point when the steady error is zero there and falls as the
    speed rises (more fan, cooler: a disturbance decays), or when it is the
    floor with a negative error, or 100% with a positive one. Found on a
    grid of ``aisle_scan_step_pct``; a crossing is placed at the grid point
    after it."""
    step = C("aisle_scan_step_pct")
    n = int(round((100.0 - floor) / step))
    speeds = [floor + (100.0 - floor) * i / n for i in range(n + 1)]
    errs = [
        aisle_steady_error(cfg, env, wl, alive_fans, cpu_clamp, gpu_clamp, r)
        for r in speeds
    ]
    stable: list[float] = []
    if errs[0] <= 0:
        stable.append(speeds[0])
    for i in range(1, len(speeds)):
        if errs[i - 1] > 0 and errs[i] <= 0:
            stable.append(speeds[i])
    if errs[-1] > 0:
        stable.append(speeds[-1])
    return stable


def simulate(scenario: Scenario) -> tuple[list[SimState], list[LogEntry], Summary]:
    trace, log, summary, _, _ = _simulate(scenario)
    return trace, log, summary


def simulate_loop(scenario: Scenario) -> tuple[list[SimState], Summary, list[LoopTick]]:
    """The trace plus, per powered tick, what the fan controller saw: its
    error, whose error it was, the plant gain ĝ at the current speed and
    the gain it used (DCI-098). The trace is the one ``simulate`` returns."""
    trace, _, summary, _, loop = _simulate(scenario, record_loop=True)
    return trace, summary, loop


def simulate_air(scenario: Scenario) -> tuple[list[SimState], list[AirInputs]]:
    """The trace plus, per tick, what the illustrative air field needs:
    the released heat of each source, the mass flow and the dead fans
    (see airfield.py). The trace is the one ``simulate`` returns."""
    trace, _, _, air, _ = _simulate(scenario)
    return trace, air


def _simulate(
    scenario: Scenario, record_loop: bool = False,
) -> tuple[list[SimState], list[LogEntry], Summary, list[AirInputs], list[LoopTick]]:
    cfg = scenario.config
    env = scenario.environment.model_copy()
    wl: Workload = scenario.workload.model_copy()
    events = sorted(scenario.events, key=lambda e: e.at_s)

    has_dw_gpu = cfg.gpus_double_wide > 0
    floor = C("fan_floor_gpu_pct") if has_dw_gpu else C("fan_floor_pct")
    fan_pmax = C("fan_pmax_gold_w") if cfg.fan_kit == "gold" else C("fan_pmax_std_w")
    cp = C("air_cp")
    # Fan loop (DCI-098): the controller, its optional lags, and its state.
    loop = fan_loop(cfg)
    sensor_lagged = cfg.sensor_lag_s > 0
    fan_lagged = cfg.fan_lag_s > 0
    k_sensor = lag_factor(cfg.sensor_lag_s, DT)
    k_fan = lag_factor(cfg.fan_lag_s, DT)
    g_delta = C("fan_ghat_delta_pct")
    e_prev: float | None = None

    # Mutable machine state.
    powered_on = True
    alive_fans = int(C("fan_count"))
    dead_fans: set[int] = set()
    alive_psus = cfg.psu_count
    # Hot spare (DCI-065): one bit of state, and which supply has failed.
    hot_spare = hot_spare_configured(cfg)
    spare_awake = False
    psu_ids = ("psu-a", "psu-b")
    primary = psu_ids.index(cfg.primary_psu)
    dead_psu = -1
    rpm = floor
    rpm_cmd = floor      # the controller's command; rpm chases it with a fan lag
    cpu_clamp = 1.0
    gpu_clamp = 1.0
    # Power cap (TI-104): a third clamp on CPU and GPU power only.
    cap_w = scenario.power_cap_w
    capped_run = cap_w is not None or any(
        e.action == "set-power-cap" for e in events)
    idle_cpu_w, idle_gpu_w = _idle_powers(cfg)
    cap_clamp = 1.0
    cap_engaged = False
    cap_unmet = False
    cap_room_s = 0.0  # how long the wall has stayed well under the cap
    boost_left = C("cpu_boost_seconds")
    boosting = False
    board_rel = 0.0  # heat the unmetered parts are releasing, W
    overtemp_s = 0
    overcurrent_s = 0
    exhaust_prev = env.inlet_c
    # Contained aisle (DCI-078): the heat this server's air carried last
    # tick, the aisle's last state, and the stable-speed search's memo.
    aisle_mode = env.recirculation_mode == "aisle"
    air_heat_prev = 0.0
    aisle_starved = False
    aisle_bistable = False
    stable_memo: dict[tuple, list[float]] = {}
    # When the cooling stops (DCI-283). Only a run with a cooling-stop event
    # has a room; every other run never touches any of this. Until the stop
    # the plant holds the room at its steady state; from the stop on, the
    # room's air is the supply (env.inlet_c) and the row's wall watts heat it.
    room_run = any(e.action == "cooling-stop" for e in events)
    room_cfg = scenario.environment.room or RoomSettings()
    room_on_ups = room_cfg.on_ups
    cooling = "running"
    room: rt.Room | None = None
    room_state: rt.State | None = None
    room_start: rt.State | None = None
    room_design_w = 0.0
    restart_t = 0
    room_air_prev: float | None = None
    room_temps = [x.temp_c for x in room_lines()] if room_run else []
    # Thermal-mass temperatures start at cold ambient.
    t_cpu = env.inlet_c
    t_gpu = env.inlet_c
    t_drive = env.inlet_c
    # What the controller reads: the die temperature through a sensor lag.
    t_cpu_seen = env.inlet_c
    t_gpu_seen = env.inlet_c

    trace: list[SimState] = []
    loop_log: list[LoopTick] = []
    air: list[AirInputs] = []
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
                if ev.index not in dead_fans and len(dead_fans) < int(C("fan_count")):
                    dead_fans.add(ev.index)
                    alive_fans -= 1
                    log.append(LogEntry(
                        t=t, severity="warning",
                        message=f"Fan {ev.index + 1} failed — survivors ramping",
                    ))
            elif ev.action == "restore-fan" and ev.index is not None:
                if ev.index in dead_fans:
                    dead_fans.discard(ev.index)
                    alive_fans += 1
                    log.append(LogEntry(t=t, severity="info",
                                        message=f"Fan {ev.index + 1} replaced"))
            elif ev.action == "kill-psu":
                if alive_psus > 0:
                    alive_psus -= 1
                    if alive_psus == 0:
                        powered_on = False
                        shutdown_reason = "PSU failure with no redundancy"
                        log.append(LogEntry(t=t, severity="critical",
                                            message="PSU failed — no survivor; power lost"))
                    elif hot_spare and dead_psu < 0:
                        # Hot spare names its supplies: the event's index
                        # picks one, and with none it is the active
                        # (primary) supply, the case that tests the spare.
                        dead_psu = ev.index if ev.index in (0, 1) else primary
                        name = f"PSU {dead_psu + 1}"
                        if spare_awake:
                            msg = f"{name} failed — survivor carrying full load"
                        elif dead_psu == primary:
                            # The sleeper watches the active supply's
                            # output voltage and wakes in the same tick.
                            msg = (f"{name} (active) failed — the sleeping "
                                   "spare woke and took the load")
                        else:
                            msg = (f"{name} (asleep) failed — the active "
                                   "supply carries on with no spare")
                        log.append(LogEntry(t=t, severity="warning", message=msg))
                    else:
                        log.append(LogEntry(
                            t=t, severity="warning",
                            message="PSU failed — survivor carrying full load",
                        ))
            elif ev.action == "set-inlet" and ev.value is not None:
                if room_state is not None:
                    log.append(LogEntry(t=t, severity="info", message=(
                        f"Inlet set to {ev.value:g} °C ignored: the room's "
                        "air is the inlet once the cooling has stopped")))
                else:
                    env.inlet_c = ev.value
                    log.append(LogEntry(t=t, severity="info",
                                        message=f"Inlet air set to {ev.value:g} °C"))
            elif ev.action == "set-recirculation" and ev.value is not None:
                env.recirculation_pct = int(ev.value)
                log.append(LogEntry(t=t, severity="info",
                                    message=f"Recirculation set to {ev.value:g}%"))
            elif ev.action == "set-blocked-intake" and ev.value is not None:
                env.blocked_intake_pct = int(ev.value)
                log.append(LogEntry(t=t, severity="info",
                                    message=f"Intake blockage set to {ev.value:g}%"))
            elif ev.action == "set-power-cap":
                cap_w = ev.value if ev.value and ev.value > 0 else None
                cap_unmet = False
                cap_engaged = False
                cap_room_s = 0.0
                if cap_w is None:
                    cap_clamp = 1.0
                log.append(LogEntry(t=t, severity="info", message=(
                    "Power cap removed" if cap_w is None else
                    f"Power cap set to {cap_w:g} W at the wall")))
            elif ev.action == "set-supply-ratio" and ev.value is not None:
                env.supply_ratio = ev.value
                log.append(LogEntry(t=t, severity="info", message=(
                    f"Cooling-unit supply set to {100 * ev.value:g}% of the "
                    "row's free-air fan flow")))
            elif ev.action == "set-leak-area" and ev.value is not None:
                env.leak_area_m2 = ev.value
                log.append(LogEntry(t=t, severity="info", message=(
                    f"Containment leak area set to {ev.value:g} m²")))
            elif ev.action == "cooling-stop" and cooling != "stopped":
                if ev.index is not None and 0 <= ev.index < len(ON_UPS):
                    room_on_ups = ON_UPS[ev.index]
                cooling = "stopped"
                kept = {"none": "nothing", "fans": "the cooling units' fans",
                        "fans-and-pumps": "the cooling units' fans and the pumps"}[room_on_ups]
                log.append(LogEntry(t=t, severity="warning", message=(
                    f"Cooling plant stopped with {kept} on the UPS: from now "
                    "on the room's air is the inlet (room model, estimates)")))
            elif ev.action == "cooling-start" and cooling == "stopped":
                cooling = "restarted"
                restart_t = t
                log.append(LogEntry(t=t, severity="info", message=(
                    "Cooling plant restarted: fans and pumps on, the chiller "
                    "ramping back to capacity")))

        # The room's air is the supply once the cooling has stopped. With the
        # cooling units' fans stopped too, a contained aisle gets no supply.
        crah_off = False
        if room_state is not None:
            env.inlet_c = room_state.air_c
            crah_off = cooling == "stopped" and room_on_ups == "none"

        if aisle_mode:
            # The aisle balance at this tick's fan speed, carrying the heat
            # the row's air carried last tick. A dark server stands for a
            # dark row: no heat, no fans, and the supply all leaks away.
            a_params = aisle_params(cfg, env, alive_fans,
                                    air_heat_prev if powered_on else 0.0)
            if crah_off:
                # DCI-283: the cooling units' fans have stopped too.
                a_params = replace(a_params, supply_m3s=0.0)
            a_pt = _aisle_at(a_params, (rpm if powered_on else 0.0) / 100.0)
            a_share = aisle_flow_share(a_params, a_pt)
            inlet_eff = a_pt.inlet_c
            now_starved = a_pt.recirc_frac > 0
            if now_starved != aisle_starved and powered_on:
                aisle_starved = now_starved
                log.append(LogEntry(t=t, severity="warning" if now_starved else "info", message=(
                    "Aisle starved: the servers pull more air than the cooling "
                    "units supply, and hot exhaust leaks back into the cold aisle"
                    if now_starved else
                    "Aisle pressurised again: no exhaust reaches the inlets"
                )))
        else:
            # Effective inlet: recirculation mixes yesterday's exhaust back in.
            inlet_eff = env.inlet_c + (env.recirculation_pct / 100.0) * (
                exhaust_prev - env.inlet_c
            )

        if powered_on:
            # --- Powers -------------------------------------------------
            cpu_util = wl.cpu_pct / 100.0
            was_boosting = boosting
            boosting = boost_left > 0 and cpu_util >= 0.999
            cpu_w = _cpu_power(cfg, cpu_util, boosting, cpu_clamp)
            if boosting:
                boost_left -= DT
            elif was_boosting and boost_left <= 0:
                # Logged on the tick CPU power actually steps down, so the
                # entry lines up with the drop the reader sees.
                log.append(LogEntry(
                    t=t, severity="info",
                    message=L(
                        novice=(
                            "The short sprint is over: the processors "
                            "drop back to the steady power they are "
                            "designed to run at all day. This is not the "
                            "processors slowing down to protect "
                            "themselves from heat — that is called "
                            "throttling, and it would show up as a red "
                            "banner in the instruments."
                        ),
                        plain=(
                            "Turbo boost window ended: CPU power settles "
                            "to the steady power the part is rated for "
                            "(its TDP). This is not throttling — a "
                            "throttle raises a red banner in the "
                            "instruments."
                        ),
                        standard=(
                            "Turbo boost window ended: CPU power settles "
                            "to its rated TDP (this is not throttling)"
                        ),
                        expert="Boost window expired; P_cpu → rated TDP (not a throttle).",
                    ),
                ))
            gpu_w = _gpu_power(cfg, wl.gpu_pct / 100.0, gpu_clamp)
            # The cap's clamp multiplies in after the thermal ones. Fans,
            # drives, memory, cards and planar are never touched by it.
            cpu_free_w, gpu_free_w = cpu_w, gpu_w
            cpu_w = _capped_power(cpu_free_w, cap_clamp, idle_cpu_w)
            gpu_w = _capped_power(gpu_free_w, cap_clamp, idle_gpu_w)
            cpu_cap_factor = cpu_w / cpu_free_w if cpu_free_w > 0 else 1.0
            gpu_cap_factor = gpu_w / gpu_free_w if gpu_free_w > 0 else 1.0
            free_w = cpu_free_w + gpu_free_w
            cap_held_pct = (
                100 * (free_w - cpu_w - gpu_w) / free_w if free_w > 0 else 0.0)
            dimm_w = cfg.dimms * (
                C("dimm_idle_w")
                + (C("dimm_active_w") - C("dimm_idle_w")) * wl.mem_pct / 100.0
            )
            drive_w = _drive_power(cfg, wl.storage_pct / 100.0)
            io_w = float(cfg.io_card_w)
            plat_w = C("platform_base_w")
            fan_w = alive_fans * fan_pmax * (rpm / 100.0) ** 3
            dc = cpu_w + gpu_w + dimm_w + drive_w + io_w + plat_w + fan_w

            active_capacity = alive_psus * cfg.psu_capacity_w
            sleep_w = 0.0
            if hot_spare and alive_psus == 2:
                # Dell's two default rules, both on "the load on the
                # active PSU": asleep, that is the whole DC load; awake,
                # each supply carries half. So the spare wakes above 50%
                # of one rating and sleeps again below 40%, and between
                # the two the state depends on where the load came from.
                cap = max(cfg.psu_capacity_w, 1)
                other = f"PSU {2 - primary}"
                if not spare_awake and dc > C("psu_hot_spare_wake_fraction") * cap:
                    spare_awake = True
                    log.append(LogEntry(t=t, severity="info", message=(
                        f"Hot spare: load passed "
                        f"{100 * C('psu_hot_spare_wake_fraction'):.0f}% of one "
                        f"supply's rating — {other} woke and the pair shares the load"
                    )))
                elif spare_awake and dc / 2 < C("psu_hot_spare_sleep_fraction") * cap:
                    spare_awake = False
                    log.append(LogEntry(t=t, severity="info", message=(
                        f"Hot spare: each supply fell below "
                        f"{100 * C('psu_hot_spare_sleep_fraction'):.0f}% of its "
                        f"rating — {other} went back to sleep and "
                        f"PSU {primary + 1} carries the whole load"
                    )))
                if spare_awake:
                    load_frac = dc / (2 * cap)
                else:
                    load_frac = dc / cap
                    sleep_w = cfg.psu_sleep_w
            elif cfg.redundancy == "1+1" and alive_psus == 2:
                # Load shared; efficiency point per PSU at half load.
                load_frac = dc / active_capacity
            else:
                load_frac = dc / max(active_capacity, 1)
            eff = psu_efficiency(min(load_frac, 1.2))
            ac = dc / eff + sleep_w

            # PSU overcurrent trip (spec §3.5): the surviving budget for a
            # trip check is one PSU in 1+1, all PSUs otherwise.
            trip_budget = (
                cfg.psu_capacity_w if cfg.redundancy == "1+1"
                else alive_psus * cfg.psu_capacity_w
            )
            if dc > C("psu_overcurrent_trip_fraction") * trip_budget:
                overcurrent_s += DT
                if overcurrent_s >= C("psu_overcurrent_trip_seconds"):
                    powered_on = False
                    shutdown_reason = "PSU overcurrent trip"
                    log.append(LogEntry(
                        t=t, severity="critical",
                        message="Sustained overcurrent — PSU tripped, server hard-off",
                    ))
            else:
                overcurrent_s = 0

            # --- Airflow & zone temperatures -----------------------------
            # These zone temperatures assume every watt reaches the air at
            # once. They are the targets the thermal masses chase below;
            # the air temperatures the instruments report come after the
            # masses have moved, from the heat actually released.
            ds = die_steady(cfg, env, rpm, alive_fans, inlet_eff,
                            a_share if aisle_mode else None,
                            cpu_w, dimm_w, gpu_w, io_w, drive_w)
            m_dot, cfm, front_out = ds.m_dot, ds.cfm, ds.front_out
            m_b, lane_b_out, r_cpu_eff = ds.m_b, ds.lane_b_out, ds.r_cpu_eff
            t_cpu_ss, t_gpu_ss, n_gpu = ds.t_cpu_ss, ds.t_gpu_ss, ds.n_gpu
            t_drive_ss = inlet_eff + 8.0 + 10.0 * (wl.storage_pct / 100.0)

            t_cpu += (t_cpu_ss - t_cpu) * DT / C("cpu_tau")
            t_gpu += (t_gpu_ss - t_gpu) * DT / C("gpu_tau")
            t_drive += (t_drive_ss - t_drive) * DT / C("drive_tau")

            # --- Heat the air actually receives ---------------------------
            # A thermal mass that is still warming keeps part of its watts.
            # With C = tau / R, the heat stored per second is
            # (T_ss - T) / R, so the heat released is P minus that; it
            # equals P once the part has settled, which is what keeps the
            # steady-state identity exhaust = inlet + DC / (m_dot * cp).
            # A cooling part releases more than it draws. The remaining
            # parts (DIMMs, cards, planar, fan motors) have no temperature
            # readout of their own, so they share one first-order lag with
            # the silicon time constant: their released heat chases their
            # power instead of matching it from the first tick.
            cpu_rel = max(0.0, cpu_w - cfg.sockets * (t_cpu_ss - t_cpu) / r_cpu_eff)
            gpu_rel = (
                max(0.0, gpu_w - n_gpu * (t_gpu_ss - t_gpu) / C("gpu_r_th"))
                if n_gpu else 0.0
            )
            drive_rise_ss = t_drive_ss - inlet_eff
            drive_rel = drive_w * max(0.0, min(
                1.5, (t_drive - inlet_eff) / drive_rise_ss
            ))
            board_w = dimm_w + io_w + plat_w + fan_w
            board_rel += (board_w - board_rel) * DT / C("cpu_tau")
            air_heat = cpu_rel + gpu_rel + drive_rel + board_rel
            front_out = inlet_eff + drive_rel / (m_dot * cp)
            lane_b_out = front_out + (
                gpu_rel + io_w * board_rel / max(board_w, 1e-9)
            ) / (m_b * cp)
            exhaust = inlet_eff + air_heat / (m_dot * cp)
            # Where those released watts sit on the map, for the
            # illustrative air field. The parts sum to air_heat.
            board_frac = board_rel / max(board_w, 1e-9)
            two = cfg.sockets == 2
            air_heat_by_source = {
                "backplane": drive_rel,
                "fans": fan_w * board_frac,
                "dimm-a": dimm_w * board_frac / (2 if two else 1),
                "dimm-b": dimm_w * board_frac / 2 if two else 0.0,
                "cpu1": cpu_rel / (2 if two else 1),
                "cpu2": cpu_rel / 2 if two else 0.0,
                "gpu-riser": gpu_rel,
                "ocp": io_w * board_frac,
                "planar": plat_w * board_frac,
            }

            # --- Fan controller (spec §5.3; DCI-098) ---------------------
            # The default law adds kp × error to the speed every tick: an
            # integral controller. It acts on the larger of the CPU and GPU
            # errors; a PI acts on the same error with the plant gain of
            # whichever part owns it.
            if sensor_lagged:
                t_cpu_seen += (t_cpu - t_cpu_seen) * k_sensor
                t_gpu_seen += (t_gpu - t_gpu_seen) * k_sensor
            else:
                t_cpu_seen = t_cpu
                t_gpu_seen = t_gpu
            err = t_cpu_seen - C("cpu_target_c")
            owner = "cpu"
            if n_gpu:
                err_gpu = t_gpu_seen - C("gpu_target_c")
                if err_gpu > err:
                    owner = "gpu"
                err = max(err, err_gpu)
            # The scheduled PI takes its gain from the plant at the speed
            # where this tick's steady die temperature meets its target
            # (where the loop will settle), not at the current speed: the
            # plant is convex in speed, and a gain read at the floor is
            # far too timid for the move a load step needs. At an
            # equilibrium the two are the same point.
            g_here = g_hat = u_settle = 0.0
            if loop.mode == "pi" or record_loop:
                def die_at(u: float, _gpu: bool = owner == "gpu") -> float:
                    if aisle_mode:
                        pt_u = _aisle_at(a_params, u / 100.0)
                        d = die_steady(cfg, env, u, alive_fans, pt_u.inlet_c,
                                       aisle_flow_share(a_params, pt_u),
                                       cpu_w, dimm_w, gpu_w, io_w, drive_w)
                    else:
                        d = die_steady(cfg, env, u, alive_fans, inlet_eff, None,
                                       cpu_w, dimm_w, gpu_w, io_w, drive_w)
                    return d.t_gpu_ss if _gpu else d.t_cpu_ss
                target = C("gpu_target_c") if owner == "gpu" else C("cpu_target_c")
                u_settle = settling_speed(die_at, target, floor, 100.0)
                g_hat = central_difference(die_at, u_settle, g_delta)
                if record_loop:
                    g_here = central_difference(die_at, rpm, g_delta)
            if e_prev is None:
                e_prev = err
            ti = C("gpu_tau") if owner == "gpu" else C("cpu_tau")
            rpm_cmd = fan_step(loop, rpm_cmd, err, e_prev, g_hat, floor, 100.0, ti_s=ti)
            e_prev = err
            if record_loop:
                kc = loop.kp if loop.mode == "integral" else scheduled_gain(loop, g_hat)
                loop_log.append(LoopTick(
                    t=t, err_k=err, owner=owner, g_here=g_here,
                    u_settle=u_settle, g_settle=g_hat, kc=kc,
                    command_pct=rpm_cmd))
            if fan_lagged:
                rpm += (rpm_cmd - rpm) * k_fan
            else:
                rpm = rpm_cmd

            # --- Protective behaviors (spec §5.5) ------------------------
            was_throttling = cpu_clamp < 1.0
            if t_cpu > C("cpu_throttle_c"):
                cpu_clamp = max(0.1, cpu_clamp - 0.10)
                if not was_throttling:
                    log.append(LogEntry(t=t, severity="warning", message=L(
                        novice=(
                            "The processors are too hot, so the server is "
                            "deliberately slowing them down to keep them "
                            "safe. Work gets done more slowly until they "
                            "cool. This is throttling."
                        ),
                        plain=(
                            "CPU throttling engaged — the processors are "
                            "at their temperature limit and are being cut "
                            "back to stay there."
                        ),
                        standard="CPU throttling engaged",
                        expert="CPU throttle: clamp stepping down.",
                    )))
            elif cpu_clamp < 1.0 and t_cpu < C("cpu_throttle_c") - 4:
                cpu_clamp = min(1.0, cpu_clamp + 0.05)
                if cpu_clamp >= 1.0:
                    log.append(LogEntry(t=t, severity="info", message=L(
                        novice=(
                            "The processors have cooled enough, so the "
                            "server has stopped slowing them down. They "
                            "are back to full speed."
                        ),
                        plain=(
                            "CPU throttling released — the processors "
                            "have cooled and are back to full power."
                        ),
                        standard="CPU throttling released",
                        expert="CPU throttle cleared; clamp = 1.0.",
                    )))
            if n_gpu and t_gpu > C("gpu_throttle_c"):
                if gpu_clamp >= 1.0:
                    log.append(LogEntry(t=t, severity="warning",
                                        message="GPU throttling engaged"))
                gpu_clamp = max(0.1, gpu_clamp - 0.10)
            elif gpu_clamp < 1.0 and t_gpu < C("gpu_throttle_c") - 4:
                gpu_clamp = min(1.0, gpu_clamp + 0.05)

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
                shutdown_reason = "inlet air over limit"
                log.append(LogEntry(
                    t=t, severity="critical",
                    message="Inlet air over limit — emergency power-off",
                ))

            # --- Power cap (TI-104), after the thermal clamps -------------
            # Steps the clamp down while the wall is over the cap. It gives
            # power back only once the wall has stayed a hysteresis band
            # under the cap for a while, longer than the fan loop's ring, so
            # the two controllers cannot keep each other moving. It acts on
            # the next tick's CPU and GPU power.
            cap_unmet_before, cap_unmet = cap_unmet, False
            if cap_w is not None:
                # The clamp value at which every part is down at idle.
                # With nothing that can step down, the clamp stays open.
                lowest = min((
                    min(free, idle) / free
                    for free, idle in ((cpu_free_w, idle_cpu_w),
                                       (gpu_free_w, idle_gpu_w))
                    if free > 0
                ), default=1.0)
                # Once it is holding something back it aims a guard band
                # under the cap, so the fan loop's ripple stays below it. A
                # run that never passes the cap itself is never touched.
                aim_w = cap_w - (C("power_cap_guard_w") if cap_clamp < 1.0 else 0.0)
                if ac < cap_w - C("power_cap_guard_w") - C("power_cap_hysteresis_w"):
                    cap_room_s += DT
                else:
                    cap_room_s = 0
                if ac > aim_w:
                    if cap_clamp > lowest:
                        if not cap_engaged:
                            cap_engaged = True
                            log.append(LogEntry(t=t, severity="warning", message=(
                                f"Power cap: wall power passed {cap_w:g} W, so "
                                f"the {'processors and GPUs are' if gpu_free_w > 0 else 'processors are'} "
                                "being slowed (the fans are not)")))
                        cap_clamp = max(lowest, cap_clamp - C("power_cap_step_down"))
                    elif ac > cap_w:
                        cap_unmet = True
                        if not cap_unmet_before:
                            log.append(LogEntry(t=t, severity="warning", message=(
                                f"Power cap cannot be met: wall power is {ac:.0f} W, "
                                f"{ac - cap_w:.0f} W over the {cap_w:g} W cap, with "
                                "nothing left to take from processors and GPUs")))
                elif cap_clamp < 1.0 and cap_room_s >= C("power_cap_release_s"):
                    cap_clamp = min(1.0, cap_clamp + C("power_cap_step_up"))

            exhaust_prev = exhaust
            air_heat_prev = air_heat
            if aisle_mode and crah_off:
                # The stable-speed search is for an aisle with a supply.
                aisle_bistable = False
            elif aisle_mode:
                # Once the room sets the supply it moves every tick; the
                # search is memoised on a quarter kelvin of it.
                supply_key = (round(env.inlet_c * 4) / 4 if room_state is not None
                              else env.inlet_c)
                key = (wl.cpu_pct, wl.mem_pct, wl.storage_pct, wl.gpu_pct,
                       alive_fans, cpu_clamp * cpu_cap_factor,
                       gpu_clamp * gpu_cap_factor, supply_key,
                       env.supply_ratio, env.leak_area_m2, env.row_servers,
                       env.blocked_intake_pct, env.altitude_m)
                if key not in stable_memo:
                    stable_memo[key] = aisle_stable_speeds(
                        cfg, env, wl, alive_fans, cpu_clamp * cpu_cap_factor,
                        gpu_clamp * gpu_cap_factor, floor)
                bistable_now = len(stable_memo[key]) > 1
                if bistable_now and not aisle_bistable:
                    speeds = ", ".join(f"{v:.0f}%" for v in stable_memo[key])
                    log.append(LogEntry(t=t, severity="info", message=(
                        f"Aisle bistable: with these settings the fans could "
                        f"rest at {speeds} rpm; which one depends on the way here"
                    )))
                aisle_bistable = bistable_now
        else:
            # Dark server: no powers, temperatures decay toward ambient.
            cpu_w = gpu_w = dimm_w = drive_w = io_w = plat_w = fan_w = 0.0
            dc = ac = 0.0
            eff = 0.0
            load_frac = 0.0
            cfm = 0.0
            m_dot = 0.0
            air_heat = 0.0
            air_heat_by_source = {}
            board_rel = 0.0
            boosting = False
            front_out = lane_b_out = inlet_eff
            exhaust = inlet_eff
            t_cpu += (inlet_eff - t_cpu) * DT / C("cpu_tau")
            t_gpu += (inlet_eff - t_gpu) * DT / C("gpu_tau")
            t_drive += (inlet_eff - t_drive) * DT / C("drive_tau")
            rpm = 0.0
            rpm_cmd = 0.0
            exhaust_prev = inlet_eff
            air_heat_prev = 0.0
            aisle_bistable = False
            cap_clamp = 1.0
            cap_engaged = False
            cap_unmet = False
            cap_room_s = 0.0
            cap_held_pct = 0.0

        if room_run:
            # DCI-283. The row's wall watts go into the room. The tick's
            # room fields are the room this tick breathed; then it steps.
            row_w = ac * env.row_servers
            if room_state is None and cooling != "running":
                room_design_w = row_w
                room = build_room(room_cfg, env.row_servers, row_w, env.altitude_m)
                room_state = room_start = rt.steady(room, env.inlet_c, row_w)
            if room_state is None:
                shown = rt.steady(build_room(room_cfg, env.row_servers, row_w,
                                             env.altitude_m), env.inlet_c, row_w)
            else:
                shown = room_state
            ahead = (None if room_air_prev is None
                     else next_line_s(room_air_prev, shown.air_c, DT, room_temps))
            room_air_prev = shown.air_c
            room_extra = dict(
                room_air_c=round(shown.air_c, 2),
                metal_c=round(shown.metal_c, 2),
                coil_water_c=round(shown.coil_c, 2),
                loop_water_c=round(shown.loop_c, 2),
                cooling=cooling,
                cooling_on_ups=room_on_ups,
                ride_through_s=None if ahead is None else round(ahead, 1),
            )
            if room_state is not None:
                plant = (outage_plant(room_on_ups) if cooling == "stopped" else
                         restart_plant(room_state, room, room_start, room_design_w,
                                       t - restart_t, DT))
                room_state = rt.step(room_state, row_w, plant, room, DT)

        cpu_throttling = cpu_clamp < 1.0
        if cpu_throttling or gpu_clamp < 1.0:
            throttle_seconds += 1
        peak_dc = max(peak_dc, dc)
        peak_ac = max(peak_ac, ac)

        # Region temperatures for the chassis coloring (ids from anatomy.py).
        fan_air = inlet_eff + 1.0 if powered_on else inlet_eff
        region_temps = {
            "backplane": round(t_drive, 1),
            **{f"fan-{i}": round(inlet_eff if i in dead_fans else fan_air, 1)
               for i in range(int(C("fan_count")))},
            # DIMMs sit in the CPU lane; never colder than the air reaching them.
            "dimm-a": round(max(front_out, t_cpu - 25) if powered_on else inlet_eff, 1),
            "cpu1": round(t_cpu, 1),
            "cpu2": round(t_cpu if cfg.sockets == 2 else inlet_eff, 1),
            "dimm-b": round(
                (max(front_out, t_cpu - 25) if cfg.sockets == 2 else inlet_eff)
                if powered_on else inlet_eff, 1,
            ),
            "gpu-riser": round(t_gpu, 1),
            "ocp": round(lane_b_out, 1),
            "idrac": round(front_out + 6 if powered_on else inlet_eff, 1),
            "psu-a": round(exhaust, 1),
            "psu-b": round(exhaust if cfg.psu_count == 2 else inlet_eff, 1),
        }

        air.append(AirInputs(
            powered_on=powered_on,
            inlet_c=inlet_eff,
            m_dot=m_dot,
            dead_fans=tuple(sorted(dead_fans)),
            heat_w=air_heat_by_source,
        ))
        if aisle_mode:
            aisle_extra = dict(
                aisle_pressure_pa=round(a_pt.pressure_pa, 2),
                recirc_pct=round(100 * a_pt.recirc_frac, 2),
                recirc_m3s=round(max(0.0, -a_pt.leak_m3s), 4),
                bypass_m3s=round(max(0.0, a_pt.leak_m3s), 4),
                aisle_supply_m3s=round(a_params.supply_m3s, 4),
                aisle_server_m3s=round(a_pt.server_m3s, 4),
                aisle_bistable=aisle_bistable,
            )
        if hot_spare:
            # Per-supply view for the map: [PSU 1, PSU 2].
            if not powered_on:
                statuses = ["failed" if i == dead_psu else "off" for i in (0, 1)]
                loads = [0.0, 0.0]
            elif alive_psus == 2 and not spare_awake:
                statuses = ["active" if i == primary else "asleep" for i in (0, 1)]
                loads = [100 * load_frac if i == primary else 0.0 for i in (0, 1)]
            else:
                statuses = ["failed" if i == dead_psu else "active" for i in (0, 1)]
                loads = [0.0 if i == dead_psu else 100 * load_frac for i in (0, 1)]
            extra = dict(
                spare_awake=statuses.count("asleep") == 0,
                psu_loads_pct=[round(v, 1) for v in loads],
                psu_status=statuses,
            )
            state_cls = SpareSimState
            if aisle_mode:
                extra.update(aisle_extra)
                state_cls = SpareAisleSimState
        elif aisle_mode:
            extra = aisle_extra
            state_cls = AisleSimState
        else:
            extra = {}
            state_cls = SimState
        if capped_run:
            extra = dict(
                extra,
                power_cap_w=cap_w,
                cap_clamp_pct=round(cap_held_pct, 1),
                cap_headroom_w=None if cap_w is None else round(cap_w - ac, 1),
                cap_unmet=cap_unmet,
            )
            state_cls = {
                SimState: CappedSimState,
                SpareSimState: CappedSpareSimState,
                AisleSimState: CappedAisleSimState,
                SpareAisleSimState: CappedSpareAisleSimState,
            }[state_cls]
        if room_run:
            extra = dict(extra, **room_extra)
            state_cls = ROOM_STATE[state_cls]
        trace.append(state_cls(
            **extra,
            t=t,
            powered_on=powered_on,
            cpu_power_w=round(cpu_w, 1),
            gpu_power_w=round(gpu_w, 1),
            dimm_power_w=round(dimm_w, 1),
            drive_power_w=round(drive_w, 1),
            io_power_w=round(io_w, 1),
            platform_power_w=round(plat_w, 1),
            fan_power_w=round(fan_w, 1),
            dc_power_w=round(dc, 1),
            ac_power_w=round(ac, 1),
            psu_efficiency=round(eff, 4),
            psu_load_pct=round(100 * load_frac, 1),
            alive_psus=alive_psus,
            fan_rpm_pct=round(rpm, 1),
            alive_fans=alive_fans,
            airflow_cfm=round(cfm, 1),
            mass_flow_kgps=round(m_dot if powered_on else 0.0, 5),
            air_heat_w=round(air_heat, 1),
            cpu_util_pct=float(wl.cpu_pct),
            cpu_boosting=bool(powered_on and boosting),
            inlet_effective_c=round(inlet_eff, 2),
            cpu_temp_c=round(t_cpu, 2),
            gpu_temp_c=round(t_gpu, 2),
            drive_temp_c=round(t_drive, 2),
            exhaust_c=round(exhaust, 2),
            delta_t_c=round(exhaust - inlet_eff, 2),
            cpu_throttling=cpu_throttling,
            gpu_throttling=gpu_clamp < 1.0,
            perf_lost_pct=round(100 * (1 - cpu_clamp), 0),
            region_temps=region_temps,
        ))

    last = trace[-1]
    summary = Summary(
        peak_dc_w=round(peak_dc, 1),
        peak_ac_w=round(peak_ac, 1),
        steady_dc_w=last.dc_power_w,
        steady_cpu_temp_c=last.cpu_temp_c,
        throttle_seconds=throttle_seconds,
        shutdown=not last.powered_on,
        shutdown_reason=shutdown_reason,
    )
    return trace, log, summary, air, loop_log
