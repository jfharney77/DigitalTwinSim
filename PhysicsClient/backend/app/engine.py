"""Pure physics engine for the client-device simulator (physics_specs/07).

``simulate(scenario)`` returns the deterministic timestepped trace of the
configured Alienware or Pro Max Plus under workload, environment, and
timed events. Same purity rule as every twin: no FastAPI, no IO, no
timers, no randomness — the frontend owns the playback clock.

The identities and mechanics this app exists to teach, all asserted in
``tests/test_engine.py``:

* **Power balance, every tick**: component powers sum to the system
  total, and supply balances demand — adapter DC + battery discharge =
  system power + charge power (the Alienware twin's energy identity,
  carried into the physics suite).
* **PL2 → PL1 burst-then-fade**: on a load step the CPU runs at the burst
  limit for a boost window (τ ≈ 28 s), then settles to the sustained
  limit — the shape that defines laptop benchmarks.
* **The shared thermal budget**: laptop CPU, GPU, and NPU share heat
  pipes; when their demands exceed what the chassis can dissipate, the
  allocator favors the GPU (game-load logic) and clips the CPU.
* **The skin cap**: unlike servers, the chassis touches humans — a slow
  skin zone with a hard cap that overrides fan logic and forces power
  limits down.
* **The battery is just arithmetic**: runtime = Wh × η ÷ W; an
  undersized charger under full load drains the battery while plugged in.
"""

from __future__ import annotations

import math

from twinkit.fancontrol import FanLoop, central_difference, settling_speed
from twinkit.fancontrol import step as fan_step
from twinkit import charge as charge_model

from . import adapter as brick

from .constants import (
    PSU_CLASS_CURVES,
    PSU_EFFICIENCY_CURVE,
    SKIN_EFFUSIVITY,
    posture_rule,
    shell_effusivity,
    value as C,
)
from .models import (
    DeviceConfig,
    Environment,
    LogEntry,
    PlState,
    Scenario,
    SimState,
    Summary,
    Workload,
)

DT = 1.0  # sim timestep, seconds

CPU_FLOOR_W = 8.0  # the allocator never starves the CPU below this
DUST_WINDOW_S = 60  # the dust comparison averages this much of the run
# The units of the plain numbers the shared helpers (twinkit/charge.py,
# app/adapter.py) take and return. Dividing by one strips a unit and
# multiplying puts it back, so the units check follows the hand-over.
ONE_W = 1.0
ONE_WH = 1.0
ONE_K = 1.0
ONE_S = 1.0



def fan_loop(cfg: DeviceConfig) -> FanLoop:
    """The PI fan controller a device opts into (DCI-098)."""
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


def airflow_factor(dust_pct: float) -> float:
    """``a = 1 - dust``: the share of its clean airflow a fan still moves at
    any speed (TI-031). One factor; a real clog also changes the pressure
    curve, which is not modeled."""
    return 1.0 - dust_pct / 100.0


def steady_air_c(
    base_c: float, rise_at_full_cooling: float, rpm: float, airflow: float = 1.0
) -> float:
    """A die's steady temperature at a held fan speed: the tick's
    ``ambient + preheat + P·R / cool`` with ``cool = 0.35 + 0.65·rpm·a``."""
    return base_c + rise_at_full_cooling / (0.35 + 0.65 * (rpm / 100.0) * airflow)

def psu_efficiency(load_fraction: float, psu_class: str | None = None) -> float:
    """Piecewise-linear interpolation over the supply's curve: the tower's by
    default, or an internal supply's 80 PLUS thresholds (DCI-162)."""
    pts = PSU_CLASS_CURVES[psu_class] if psu_class else PSU_EFFICIENCY_CURVE
    if load_fraction <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if load_fraction <= x1:
            f = (load_fraction - x0) / (x1 - x0)
            return y0 + f * (y1 - y0)
    return pts[-1][1]


def fan_noise_dba(speed_fraction: float, room_dba: float) -> float:
    """What a meter reads beside the machine, dB(A) (DCI-064).

    The fan set is one source whose level follows the fan law for sound
    power, ``L_fan = L_max + K·log10(s)`` with ``s`` the speed as a fraction
    of maximum, so halving the speed takes off ``K·log10(2)`` (15.05 dB at
    K = 50). Fan and room are independent sources and add as energy, which
    is why the result never falls below the room. A stopped fan is the room
    alone. First-order: the A-weighting shift as blade-pass frequency moves
    with speed is ignored.
    """
    if speed_fraction <= 0:
        return room_dba
    fan = C("fan_noise_max_dba") + C("fan_noise_k_db") * math.log10(speed_fraction)
    return 10.0 * math.log10(10.0 ** (fan / 10.0) + 10.0 ** (room_dba / 10.0))


def contact_temp_c(
    t_surface: float, t_skin: float, e_surface: float, e_skin: float
) -> float:
    """Interface temperature when skin touches a surface, °C (DCI-105).

    Two semi-infinite bodies brought together settle at once to the mean of
    their temperatures weighted by thermal effusivity, and stay there. It
    holds for a touch of seconds to a few minutes; over a long contact the
    shell's finite thickness and the skin's blood flow take over and the
    interface drifts to the surface temperature.
    """
    return (e_surface * t_surface + e_skin * t_skin) / (e_surface + e_skin)


def desk_budget_w(cfg: DeviceConfig) -> float:
    """The balanced-mode budget on a desk: the chassis's own figure where the
    device states one, otherwise the 16-inch estimate and its GPU tier."""
    if cfg.chassis_budget_w is not None:
        return cfg.chassis_budget_w
    return C("budget_laptop_base_w") + C("budget_per_gpu_tier_w") * cfg.gpu_tgp_w


def sink_available_w(cfg: DeviceConfig, charger_w: float) -> float:
    """What the laptop takes from a charger of ``charger_w`` (DCI-287): nothing
    under its floor, no more than its ceiling. With neither set, the rating."""
    if cfg.sink_min_w is not None and charger_w < cfg.sink_min_w:
        return charger_w * 0.0
    if cfg.sink_max_w is not None and charger_w > cfg.sink_max_w:
        return cfg.sink_max_w
    return charger_w


def skin_resistance(cfg: DeviceConfig) -> float:
    """A laptop's skin resistance, K/W (DCI-292): the reference figure, scaled
    by footprint where the shell's area is stated. Thickness is not modeled."""
    if cfg.shell_area_mm2 is None:
        return C("skin_r_th")
    return C("skin_r_th") * (C("skin_area_ref_mm2") / cfg.shell_area_mm2)


def skin_ceiling_w(cfg: DeviceConfig, ambient_c: float) -> float:
    """Internal heat at which the skin sits exactly on its cap, on a desk."""
    return (C("skin_cap_c") - ambient_c) / skin_resistance(cfg)


def capped_clock(cores: float, power_w: float) -> float:
    """The share of its clock ceiling a GPU of ``cores`` holds at ``power_w``
    (DCI-292). Dynamic power goes as cores x clock^a, so at a fixed power a
    wider chip runs each core slower: clock = (P / (N x w))^(1/a), never
    above 1."""
    full = cores * C("gpu_core_full_clock_w")
    if power_w >= full:
        return 1.0
    if power_w <= 0:
        return 0.0
    return (power_w / full) ** (1.0 / C("dvfs_exponent"))


def render_rate_pct(cores: float, power_w: float) -> float:
    """Cores x clock, where gpu_ref_cores at the clock ceiling reads 100."""
    return 100.0 * (cores / C("gpu_ref_cores")) * capped_clock(cores, power_w)


def thermal_budget_w(cfg: DeviceConfig, env: Environment) -> float:
    """Sustained heat the chassis can dissipate — the laptop's shared
    ceiling. Desktops have separate towers of fin per component; modeled
    as unbounded (their limits are the PSU and per-part throttle). An
    all-in-one is treated the same way: its limits are the supply and the
    CPU throttle."""
    if cfg.form_factor != "laptop":
        return 10_000.0
    budget = desk_budget_w(cfg)
    if env.perf_mode == "quiet":
        budget *= C("budget_quiet_factor")
    elif env.perf_mode == "performance":
        budget *= C("budget_perf_factor")
    if env.posture is not None:
        # The posture rule replaces the lap rule (DCI-317); "lap" carries the
        # same factor.
        budget *= posture_rule(env.posture).budget_factor
    elif env.on_lap:
        budget *= C("on_lap_budget_factor")
    if env.dust_pct:
        # What the chassis can shed with the fans flat out: less air through
        # the fins, less heat carried off (TI-031).
        budget *= airflow_factor(env.dust_pct) ** C("dust_budget_exponent")
    return budget


def _demand(idle: float, full: float, util: float) -> float:
    return idle + (full - idle) * (util ** C("cpu_util_exponent"))


def describe_workload(wl: Workload, has_npu: bool, has_gpu: bool) -> str:
    """Name a workload for the event log, so a reader can tell which run
    they are looking at without decoding the power row."""
    if wl.inference or (has_npu and wl.npu_pct > 0):
        note = missing_engine_note(wl, has_npu, has_gpu)
        if has_npu and wl.npu_pct > 0:
            return "local LLM on the NPU"
        if has_gpu and wl.gpu_pct > 0:
            return "local LLM on the GPU" + (f" ({note})" if note else "")
        if wl.cpu_pct > 0:
            return "local LLM on the CPU" + (f" ({note})" if note else "")
    return f"CPU {wl.cpu_pct:g}% · GPU {wl.gpu_pct:g}% · NPU {wl.npu_pct:g}%"


def missing_engine_note(wl: Workload, has_npu: bool, has_gpu: bool) -> str | None:
    """Name the engine an inference workload asked for and did not get.

    The fallback order is NPU → GPU → CPU, and the token readouts carry no
    mark of it, so a reader can record a CPU result as an NPU one. The log
    says so instead; ``validation.py`` warns on the same condition.
    """
    if not wl.inference:
        return None
    if wl.npu_pct > 0 and not has_npu:
        return "no NPU fitted — this run is not an NPU result"
    if wl.gpu_pct > 0 and not has_gpu:
        return "no discrete GPU fitted — this run is not a GPU result"
    return None


def posture_note(cfg: DeviceConfig, env: Environment) -> str:
    """The log line for a change of posture (DCI-317): what it is, what is
    under the person's skin, and the silicon budget it leaves."""
    r = posture_rule(env.posture)
    material = {
        "palmrest": cfg.shell.palm_rest, "bottom": cfg.shell.underside,
    }.get(r.touched_surface, "not-stated")
    surface = {"palmrest": "palm rest", "bottom": "base cover"}.get(r.touched_surface)
    if surface is None:
        touch = "nothing held for long"
    elif material == "not-stated":
        touch = f"{surface} against the skin, material not stated"
    else:
        touch = f"{material} {surface} against the skin"
    air = "intake open" if r.intake_open else "intake covered"
    return (
        f"Posture: {r.label} — {touch}, {air}; silicon budget "
        f"{float(thermal_budget_w(cfg, env)):.1f} W of {float(desk_budget_w(cfg)):.1f} W "
        f"(factor {r.budget_factor:g}, an estimate)"
    )


def sink_note(cfg: DeviceConfig, charger_w: float) -> str:
    """The log line for what a charger gives a laptop with a charging window."""
    took = sink_available_w(cfg, charger_w)
    if took <= 0:
        return (
            f"{float(charger_w):g} W charger is under this laptop's {float(cfg.sink_min_w):g} W floor — "
            "the model takes nothing from it; what the real machine does is not published"
        )
    if took < charger_w:
        return f"{float(charger_w):g} W charger: this laptop takes {float(took):g} W of it, its ceiling"
    return f"{float(charger_w):g} W charger: inside this laptop's charging window, all of it is used"


def simulate(scenario: Scenario) -> tuple[list[SimState], list[LogEntry], Summary]:
    cfg = scenario.config
    env = scenario.environment.model_copy()
    wl: Workload = scenario.workload.model_copy()
    events = sorted(scenario.events, key=lambda e: e.at_s)
    laptop = cfg.form_factor == "laptop"
    aio = cfg.form_factor == "aio"

    pl1 = float(cfg.cpu_pl1_w)
    pl2 = float(cfg.cpu_pl2_w) if cfg.cpu_pl2_w is not None else pl1 * C("pl2_multiplier")
    tgp = float(cfg.gpu_tgp_w)
    npu_max = C("npu_max_w") if cfg.npu else 0.0
    if laptop:
        fan_n, fan_pmax, platform_w = C("fan_count_laptop"), C("fan_pmax_laptop_w"), C("base_laptop_w")
    elif aio:
        fan_n, fan_pmax, platform_w = C("fan_count_aio"), C("fan_pmax_aio_w"), C("base_aio_w")
    else:
        fan_n, fan_pmax, platform_w = C("fan_count_desktop"), C("fan_pmax_desktop_w"), C("base_desktop_w")
    fan_n = int(cfg.fan_count if cfg.fan_count is not None else fan_n)
    base_w = (
        platform_w
        + C("ram_w_per_16gb") * cfg.ram_gb / 16.0
        + C("nvme_w_each") * cfg.nvme_count
    )
    if cfg.rest_w is not None:
        # A device that states its own rest-of-system draw.
        base_w = cfg.rest_w
    # A posture run (DCI-317): the scenario names a posture at some point.
    posture_run = env.posture is not None or any(
        e.action == "set-posture" for e in events
    )
    if posture_run and env.posture is None:
        env.posture = "lap" if env.on_lap else "desk"
    if env.posture is not None:
        env.on_lap = env.posture == "lap"
    has_sink = cfg.sink_min_w is not None or cfg.sink_max_w is not None
    # A pack on the shared charge curve (DCI-305), in pack-relative rates.
    curve = (
        charge_model.MODES[cfg.charge_curve]
        if (cfg.charge_curve is not None and laptop) else None
    )
    # A named power brick (DCI-282): its own loss curve and temperature.
    brick_spec = (
        brick.ADAPTERS.get(cfg.adapter_id)
        if (cfg.adapter_id is not None and laptop) else None
    )
    brick_place = cfg.adapter_placement or brick.DEFAULT_PLACEMENT
    t_brick = env.ambient_c
    # A built-in panel is one more load on the same supply (DCI-162).
    has_panel = aio or cfg.panel_w > 0
    reserve_pct = C("battery_shutdown_pct")
    was_capped = False
    capacity_wh = cfg.battery_wh * cfg.battery_health_pct / 100.0
    # What the pack holds today, as the shared helper's plain number.
    pack = charge_model.Pack(float(capacity_wh / ONE_WH))
    room = env.room_dba if env.room_dba is not None else C("room_dba")
    dusty_run = env.dust_pct > 0
    airflow = airflow_factor(env.dust_pct)

    # Mutable machine state.
    powered_on = True
    plugged = env.plugged_in
    charger_w = float(cfg.charger_w)
    energy_wh = capacity_wh * env.start_charge_pct / 100.0 if laptop else 0.0
    # A fixed countdown, re-armed on a load step. Intel's limit is a moving
    # average, so a second burst after a short pause is shorter than the
    # first; twinkit/turbo.py models that. Moving this app onto it is a
    # separate decision (DCI-173).
    boost_left = C("pl2_tau_s")  # a cold start is itself a load step
    skin_clamp = 1.0
    cpu_clamp = 1.0
    gpu_clamp = 1.0
    rpm = C("fan_floor_pct")
    # Fan loop (DCI-098): None runs the default integral law inline.
    loop = None if cfg.fan_controller == "integral" else fan_loop(cfg)
    e_prev: float | None = None
    overcurrent_s = 0.0
    t_cpu = env.ambient_c
    t_gpu = env.ambient_c
    t_skin = env.ambient_c
    shutdown_reason = ""
    was_boosting = False

    trace: list[SimState] = []
    log: list[LogEntry] = []
    if has_sink and laptop:
        log.append(LogEntry(t=0, severity="info", message=sink_note(cfg, charger_w)))
    start_note = missing_engine_note(wl, bool(npu_max), bool(tgp))
    if start_note:
        log.append(LogEntry(
            t=0, severity="warning",
            message="Starting workload: " + start_note
            + ". The token readouts describe the engine that ran.",
        ))
    if dusty_run:
        log.append(LogEntry(
            t=0, severity="warning",
            message=f"Vents and fins carry dust: every fan speed moves {100 * airflow:.0f}% of its clean airflow",
        ))
    ei = 0
    peak_sys = 0.0
    min_batt = 100.0
    throttle_seconds = 0

    steps = int(scenario.duration_s / DT)
    for step in range(steps + 1):
        t = int(step * DT)
        capped = False
        starved = False

        # Apply due events.
        while ei < len(events) and events[ei].at_s <= t:
            ev = events[ei]
            ei += 1
            if ev.action == "set-workload" and ev.workload is not None:
                if ev.workload.cpu_pct > wl.cpu_pct or ev.workload.gpu_pct > wl.gpu_pct:
                    boost_left = C("pl2_tau_s")  # a load step re-arms PL2
                wl = ev.workload.model_copy()
                note = missing_engine_note(wl, bool(npu_max), bool(tgp))
                log.append(LogEntry(
                    t=t, severity="warning" if note else "info",
                    message="Workload changed: "
                    + describe_workload(wl, bool(npu_max), bool(tgp)),
                ))
            elif ev.action == "unplug":
                if plugged:
                    plugged = False
                    log.append(LogEntry(t=t, severity="warning",
                                        message="Unplugged — running on battery"))
            elif ev.action == "plug-in":
                if not plugged:
                    plugged = True
                    log.append(LogEntry(t=t, severity="info",
                                        message="Charger connected"))
            elif ev.action == "set-ambient" and ev.value is not None:
                env.ambient_c = ev.value
                log.append(LogEntry(t=t, severity="info",
                                    message=f"Ambient set to {ev.value:g} °C"))
            elif ev.action == "set-posture" and ev.posture is not None:
                env.posture = ev.posture
                env.on_lap = ev.posture == "lap"
                log.append(LogEntry(
                    t=t,
                    severity="info" if posture_rule(ev.posture).budget_factor >= 1 else "warning",
                    message=posture_note(cfg, env),
                ))
            elif ev.action == "set-on-lap" and ev.value is not None:
                env.on_lap = ev.value >= 1
                if posture_run:
                    env.posture = "lap" if env.on_lap else "desk"
                log.append(LogEntry(
                    t=t, severity="warning" if env.on_lap else "info",
                    message="Moved onto a lap — bottom intake blocked"
                    if env.on_lap else "Back on the desk",
                ))
            elif ev.action == "set-mode" and ev.mode is not None:
                env.perf_mode = ev.mode
                log.append(LogEntry(t=t, severity="info",
                                    message=f"Performance mode: {ev.mode}"))
            elif ev.action == "set-charger" and ev.value is not None:
                charger_w = ev.value
                log.append(LogEntry(t=t, severity="info",
                                    message=f"Charger swapped: {ev.value:g} W"))
                if has_sink and laptop:
                    took = sink_available_w(cfg, charger_w)
                    log.append(LogEntry(
                        t=t, severity="warning" if took <= 0 else "info",
                        message=sink_note(cfg, charger_w),
                    ))
            elif ev.action == "clean-filter" and env.dust_pct > 0:
                env.dust_pct = 0.0
                airflow = 1.0
                log.append(LogEntry(t=t, severity="info",
                                    message="Vents and fins cleaned — airflow restored"))

        # What is left of the PL2 window as this tick starts (DCI-101): the
        # full window on a load step, 0 on the tick PL1 binds.
        boost_at_tick = max(0.0, boost_left)

        # What the laptop takes from the charger (DCI-287); the rating itself
        # where the device states no charging window.
        supply_w = sink_available_w(cfg, charger_w)
        rule = posture_rule(env.posture) if (env.posture is not None and laptop) else None
        # The intake is covered: on a lap, or in a posture that closes it.
        covered = laptop and (env.on_lap or (rule is not None and not rule.intake_open))
        pl1_bound = False

        if powered_on:
            # --- Demands under the current power limits -------------------
            cpu_util = wl.cpu_pct / 100.0
            gpu_util = wl.gpu_pct / 100.0 if tgp else 0.0
            npu_util = wl.npu_pct / 100.0 if npu_max else 0.0

            boosting = boost_left > 0 and (cpu_util >= 0.6 or gpu_util >= 0.6)
            pl_limit = (pl2 if boosting else pl1) * skin_clamp * cpu_clamp
            if boosting:
                boost_left -= DT
            elif was_boosting and boost_left <= 0:
                # The fade is the lesson; say what ended it, since no
                # temperature limit did.
                parts = []
                if cpu_util >= 0.6:
                    parts.append("CPU back to its sustained limit (PL1)")
                if gpu_util >= 0.6:
                    parts.append("GPU back to its sustained limit (TGP)")
                log.append(LogEntry(
                    t=t, severity="info",
                    message="Boost window over — " + ", ".join(parts),
                ))
            was_boosting = boosting
            cpu_idle = C("cpu_idle_fraction") * pl1
            cpu_demand = min(_demand(cpu_idle, pl2, cpu_util), max(pl_limit, cpu_idle))
            pl1_bound = _demand(cpu_idle, pl2, cpu_util) >= pl_limit
            gpu_idle = C("gpu_idle_fraction") * tgp
            gpu_full = tgp * (C("gpu_boost_multiplier") if boosting else 1.0)
            gpu_demand = _demand(gpu_idle, gpu_full, gpu_util) * gpu_clamp * skin_clamp if tgp else 0.0
            npu_demand = (
                C("npu_idle_w") + (npu_max - C("npu_idle_w")) * npu_util
                if npu_max else 0.0
            )

            # --- Shared thermal budget allocator (laptop lesson) ----------
            budget = thermal_budget_w(cfg, env)
            budget_limited = False
            if cpu_demand + gpu_demand + npu_demand > budget:
                budget_limited = True
                npu_w = min(npu_demand, budget)
                remaining = budget - npu_w
                # Dynamic power shift favors the GPU under game load: it
                # takes what it asked for, up to all but the CPU's floor.
                gpu_w = min(gpu_demand, max(0.0, remaining - CPU_FLOOR_W))
                cpu_w = max(min(CPU_FLOOR_W, cpu_demand), remaining - gpu_w)
                cpu_w = min(cpu_w, cpu_demand)
            else:
                cpu_w, gpu_w, npu_w = cpu_demand, gpu_demand, npu_demand

            fan_w = fan_n * fan_pmax * (rpm / 100.0) ** 3
            panel_w = float(cfg.panel_w)
            system_w = cpu_w + gpu_w + npu_w + base_w + fan_w + panel_w

            # --- Empty-pack rule (DCI-212) --------------------------------
            # Plugged in, short, and the pack at the reserve an unplugged
            # machine shuts down at: there is nothing left to borrow, so the
            # silicon is scaled to what the adapter can carry. The rule is
            # this model's, not a vendor's firmware.
            if (
                laptop and plugged and system_w > supply_w
                and 100.0 * energy_wh / capacity_wh <= reserve_pct
            ):
                capped = True
                silicon = cpu_w + gpu_w + npu_w
                headroom = supply_w - (base_w + fan_w)
                # An adapter that cannot even carry the platform: power off.
                starved = headroom < 0
                k = max(0.0, headroom) / silicon if silicon > 0 else 0.0
                cpu_w, gpu_w, npu_w = cpu_w * k, gpu_w * k, npu_w * k
                system_w = cpu_w + gpu_w + npu_w + base_w + fan_w
                if not starved:
                    system_w = min(system_w, supply_w)
                if not was_capped:
                    log.append(LogEntry(
                        t=t, severity="warning",
                        message=(
                            f"Battery at its {reserve_pct:g}% reserve — CPU and GPU "
                            f"cut to fit the {supply_w:g} W adapter"
                        ),
                    ))
            was_capped = capped

            # --- Supply side ---------------------------------------------
            charge_w = 0.0
            batt_out = 0.0
            adapter_dc = 0.0
            eff = 1.0
            if laptop:
                if plugged:
                    if system_w <= supply_w:
                        adapter_dc = system_w
                        surplus = supply_w - system_w
                        if energy_wh < capacity_wh and curve is not None:
                            # The shared rule: a C-rate below the knee, an
                            # exponential taper above it, never more than
                            # the adapter has left.
                            ask = ONE_W * charge_model.requested_power_w(
                                pack, float(100.0 * energy_wh / capacity_wh), curve
                            )
                            charge_w = min(surplus, ask)
                            adapter_dc += charge_w
                        elif energy_wh < capacity_wh:
                            pct = 100.0 * energy_wh / capacity_wh
                            taper = 1.0
                            if pct > C("charge_taper_pct"):
                                taper = max(
                                    0.0,
                                    (100.0 - pct) / (100.0 - C("charge_taper_pct")),
                                )
                            charge_w = min(surplus, C("charge_rate_max_w") * taper)
                            adapter_dc += charge_w
                    else:
                        # Undersized charger: the pack covers the deficit
                        # even though the machine is plugged in.
                        adapter_dc = supply_w
                        batt_out = system_w - supply_w
                else:
                    batt_out = system_w
                eff = C("charger_efficiency") if adapter_dc > 0 else 1.0
                if brick_spec is not None and adapter_dc > 0:
                    # The brick's own curve in place of the flat figure.
                    eff = brick.efficiency(brick_spec, float(adapter_dc / ONE_W))
                ac_w = adapter_dc / eff if adapter_dc > 0 else 0.0
                # Battery bookkeeping.
                if batt_out > 0:
                    energy_wh -= (batt_out / C("discharge_efficiency")) * DT / 3600.0
                if charge_w > 0:
                    energy_wh = min(capacity_wh, energy_wh + charge_w * DT / 3600.0)
                energy_wh = max(0.0, energy_wh)
            else:
                load_frac = system_w / max(cfg.psu_capacity_w, 1)
                eff = psu_efficiency(min(load_frac, 1.2), cfg.psu_class)
                ac_w = system_w / eff
                adapter_dc = system_w
                if system_w > C("psu_trip_fraction") * cfg.psu_capacity_w:
                    overcurrent_s += DT
                    if overcurrent_s >= C("psu_trip_seconds"):
                        powered_on = False
                        shutdown_reason = "PSU overcurrent trip"
                        log.append(LogEntry(
                            t=t, severity="critical",
                            message="Sustained overcurrent — PSU tripped, "
                            + ("all-in-one" if aio else "tower") + " hard-off",
                        ))
                else:
                    overcurrent_s = 0.0

            # --- Thermals -------------------------------------------------
            # Extra internal heat: charge inefficiency + worn-pack IR loss.
            extra_heat = charge_w * C("charge_heat_fraction")
            if batt_out > 0 and cfg.battery_health_pct < 100:
                wear = (100 - cfg.battery_health_pct) / 20.0
                extra_heat += C("battery_health_r_heat_w") * wear * (
                    batt_out / max(system_w, 1.0)
                )
            # An all-in-one's supply is inside the shell, so its losses heat
            # the same case as everything else: the whole wall draw.
            internal_heat = (ac_w if aio else system_w) + extra_heat

            cool = 0.35 + 0.65 * (rpm / 100.0) * airflow    # fan term, less dust
            preheat = 6.0 if covered else 0.0
            if aio:
                # The panel warms the air the CPU's heat sink is given.
                preheat = panel_w * C("aio_panel_preheat_r")
            if laptop:
                r_cpu = C("cpu_r_th")
            else:
                r_cpu = C("cpu_r_th_aio") if aio else C("cpu_r_th_desktop")
            if not laptop:
                r_gpu = C("gpu_r_th_desktop")
            elif cfg.product == "promax":
                r_gpu = C("gpu_r_th_promax")
            else:
                r_gpu = C("gpu_r_th")
            t_cpu_ss = env.ambient_c + preheat + cpu_w * r_cpu / cool
            t_gpu_ss = (
                env.ambient_c + preheat + gpu_w * r_gpu / cool
                if tgp else env.ambient_c
            )
            lap_block = 1.0 - (0.45 if covered else 0.0)
            if laptop:
                r_skin = skin_resistance(cfg)
            else:
                r_skin = C("skin_r_th_aio") if aio else C("skin_r_th_desktop")
            t_skin_ss = env.ambient_c + internal_heat * r_skin / lap_block

            t_cpu += (t_cpu_ss - t_cpu) * DT / C("cpu_tau")
            t_gpu += (t_gpu_ss - t_gpu) * DT / C("gpu_tau")
            t_skin += (t_skin_ss - t_skin) * DT / C("skin_tau")

            # --- Fan controller (with the quiet-mode cap) -----------------
            err = t_cpu - C("cpu_target_c")
            if tgp:
                err = max(err, t_gpu - C("gpu_target_c"))
            ceiling = (
                C("quiet_fan_cap_pct")
                if (env.perf_mode == "quiet" and laptop) else 100.0
            )
            if loop is None:
                # The default law: an integral controller (DCI-098).
                rpm = max(C("fan_floor_pct"), min(ceiling, rpm + C("fan_kp") * err))
            else:
                gpu_owns = bool(tgp) and t_gpu - C("gpu_target_c") > t_cpu - C("cpu_target_c")
                if gpu_owns:
                    rise, target, tau = gpu_w * r_gpu, C("gpu_target_c"), C("gpu_tau")
                else:
                    rise, target, tau = cpu_w * r_cpu, C("cpu_target_c"), C("cpu_tau")
                base_c = env.ambient_c + preheat

                def ss(u: float, _b: float = base_c, _r: float = rise) -> float:
                    return steady_air_c(_b, _r, u, airflow)

                g_hat = 0.0
                if loop.mode == "pi":
                    u_star = settling_speed(ss, target, C("fan_floor_pct"), ceiling)
                    g_hat = central_difference(ss, u_star, C("fan_ghat_delta_pct"))
                if e_prev is None:
                    e_prev = err
                rpm = fan_step(loop, rpm, err, e_prev, g_hat,
                               C("fan_floor_pct"), ceiling, ti_s=tau)
                e_prev = err
            noise = fan_noise_dba(rpm / 100.0, room)

            # --- Skin governor (overrides everything, spec 07) ------------
            # What the cap is compared with. By default the surface itself.
            # In contact mode, on a desk, it is what the hand feels on the
            # palm rest in the first seconds of a touch (DCI-105). On a lap
            # the contact lasts, the interface drifts to the surface
            # temperature, and the two modes are the same number.
            was_skin = skin_clamp < 1.0
            governed = t_skin
            by_feel = False
            if cfg.skin_cap_mode == "contact" and not covered:
                e_palm = shell_effusivity(cfg.shell.palm_rest)
                if e_palm is not None:
                    governed = contact_temp_c(
                        t_skin, C("skin_ref_c"), e_palm, SKIN_EFFUSIVITY
                    )
                    by_feel = True
            if laptop and governed > C("skin_cap_c"):
                skin_clamp = max(0.3, skin_clamp - 0.02)
                if not was_skin:
                    log.append(LogEntry(
                        t=t, severity="warning",
                        message=(
                            "Palm rest feels hotter than the contact cap — power limits reduced"
                            if by_feel else
                            "Skin over the contact cap — power limits reduced"
                        ),
                    ))
            elif skin_clamp < 1.0 and governed < C("skin_cap_c") - 1.5:
                skin_clamp = min(1.0, skin_clamp + 0.01)

            # --- Silicon throttle -----------------------------------------
            if t_cpu > C("cpu_throttle_c"):
                if cpu_clamp >= 1.0:
                    log.append(LogEntry(t=t, severity="warning",
                                        message="CPU throttling engaged"))
                cpu_clamp = max(0.2, cpu_clamp - 0.10)
            elif cpu_clamp < 1.0 and t_cpu < C("cpu_throttle_c") - 4:
                cpu_clamp = min(1.0, cpu_clamp + 0.05)
            if tgp and t_gpu > C("gpu_throttle_c"):
                if gpu_clamp >= 1.0:
                    log.append(LogEntry(t=t, severity="warning",
                                        message="GPU throttling engaged"))
                gpu_clamp = max(0.2, gpu_clamp - 0.10)
            elif gpu_clamp < 1.0 and t_gpu < C("gpu_throttle_c") - 4:
                gpu_clamp = min(1.0, gpu_clamp + 0.05)

            # --- Battery shutdown -----------------------------------------
            batt_pct = 100.0 * energy_wh / capacity_wh if laptop else 100.0
            if laptop and not plugged and batt_pct <= C("battery_shutdown_pct"):
                powered_on = False
                shutdown_reason = "battery exhausted"
                log.append(LogEntry(t=t, severity="critical",
                                    message="Battery exhausted — emergency power-off"))
            if starved:
                powered_on = False
                shutdown_reason = "battery exhausted"
                log.append(LogEntry(
                    t=t, severity="critical",
                    message="Adapter cannot carry the platform and the battery is at its reserve — power-off",
                ))
        else:
            cpu_w = gpu_w = npu_w = fan_w = panel_w = 0.0
            system_w = ac_w = adapter_dc = charge_w = batt_out = 0.0
            eff = 1.0
            noise = room  # nothing turning: the meter reads the room
            rpm = 0.0
            budget_limited = False
            boosting = False
            t_cpu += (env.ambient_c - t_cpu) * DT / C("cpu_tau")
            t_gpu += (env.ambient_c - t_gpu) * DT / C("gpu_tau")
            t_skin += (env.ambient_c - t_skin) * DT / C("skin_tau")
            batt_pct = 100.0 * energy_wh / capacity_wh if laptop else 100.0

        # --- The power brick's own heat (DCI-282) -------------------------
        brick_out = (
            float(adapter_dc / ONE_W) if (brick_spec is not None and powered_on) else 0.0
        )
        if brick_spec is not None:
            # One lump: its loss leaves through the faces left in air.
            rise = ONE_K * brick.surface_rise_k(brick_spec, brick_out, brick_place)
            tau = ONE_S * brick.tau_s(brick_spec, brick_place)
            t_brick += (env.ambient_c + rise - t_brick) * DT / tau
        stage = None
        if curve is not None:
            if charge_w > 0:
                stage = charge_model.stage(float(batt_pct), curve)
            else:
                stage = "done" if float(batt_pct) >= 100.0 else "idle"

        # --- Derived readouts --------------------------------------------
        if not powered_on:
            pl_state: PlState = "idle"
        elif skin_clamp < 1.0:
            pl_state = "skin-limited"
        elif capped:
            pl_state = "adapter-limited"
        elif budget_limited:
            pl_state = "budget-limited"
        elif boosting:
            pl_state = "pl2-boost"
        elif wl.cpu_pct < 5 and wl.gpu_pct < 5 and wl.npu_pct < 5:
            pl_state = "idle"
        else:
            pl_state = "pl1"

        cpu_throttling = cpu_clamp < 1.0
        gpu_throttling = gpu_clamp < 1.0
        governing = None
        if rule is not None:
            # Which limit holds the CPU on this tick (DCI-317).
            if not powered_on:
                governing = "off"
            elif skin_clamp < 1.0:
                governing = "skin-cap"
            elif cpu_throttling:
                governing = "junction"
            elif capped:
                governing = "adapter"
            elif budget_limited:
                governing = "posture-budget" if rule.budget_factor < 1.0 else "chassis-budget"
            elif boosting:
                governing = "turbo"
            elif pl1_bound:
                governing = "base-power"
            else:
                governing = "workload"
        if powered_on and (cpu_throttling or gpu_throttling or skin_clamp < 1.0):
            throttle_seconds += 1

        inferring = wl.inference or (bool(npu_max) and wl.npu_pct > 0)
        fps = (
            C("fps_ref") * ((gpu_w / tgp) ** C("fps_exponent"))
            if (powered_on and tgp and wl.gpu_pct > 0 and not inferring) else 0.0
        )
        active = None
        tokps = tokpj = sys_tokpj = 0.0
        if powered_on and inferring:
            if npu_max and wl.npu_pct > 0:
                active, rate, p = "npu", C("tokps_npu"), npu_w
                full = npu_max
            elif tgp and wl.gpu_pct > 0:
                active, rate, p = "gpu", C("tokps_gpu"), gpu_w
                full = tgp
            elif wl.cpu_pct > 0:
                active, rate, p = "cpu", C("tokps_cpu"), cpu_w
                full = pl1
            else:
                rate = p = full = 0.0
            if active and full > 0:
                tokps = rate * min(1.0, p / full)
                tokpj = tokps / p if p > 0 else 0.0
                # The same tokens against everything the battery feeds —
                # the ratio that decides runtime.
                sys_tokpj = tokps / system_w if system_w > 0 else 0.0

        runtime_min = (
            (energy_wh * C("discharge_efficiency") / batt_out) * 60.0
            if (laptop and batt_out > 1e-6) else 0.0
        )
        peak_sys = max(peak_sys, system_w)
        if laptop:
            min_batt = min(min_batt, batt_pct)

        # What the hand feels on the surface it is on: the underside on a
        # lap, otherwise the palm rest (the tower's side panel).
        on_lap = env.on_lap and laptop
        touched = cfg.shell.underside if on_lap else cfg.shell.palm_rest
        if rule is not None:
            # The posture says which surface is under the skin, if any.
            touched = {
                "palmrest": cfg.shell.palm_rest, "bottom": cfg.shell.underside,
            }.get(rule.touched_surface, "not-stated")
        e_touch = shell_effusivity(touched)
        skin_contact = (
            contact_temp_c(t_skin, C("skin_ref_c"), e_touch, SKIN_EFFUSIVITY)
            if e_touch is not None else None
        )

        # Region temperatures for the device map (ids in anatomy.py).
        off = not powered_on
        amb = env.ambient_c
        common = {
            "cpu": round(t_cpu, 1),
            "gpu": round(t_gpu if tgp else amb, 1),
            # Memory sits beside the CPU: it follows it, but never reads
            # below the air around it.
            "dimm": round(amb if off else max(amb + 3, t_cpu - 20), 1),
            "nvme": round(amb if off else amb + 12, 1),
            "board": round(amb if off else amb + 10, 1),
            "skin": round(t_skin, 1),
        }
        if laptop:
            region_temps = {
                **common,
                "fan-0": round(amb if off else amb + 4, 1),
                "fan-1": round(amb if off else amb + 4, 1),
                "battery": round(
                    amb if off else amb + 6 + (4 if charge_w > 0 else 0), 1
                ),
            }
            if cfg.product == "promax":
                region_temps["npu"] = round(
                    amb if (off or not cfg.npu) else amb + 8 + npu_w * 0.5, 1
                )
        elif aio:
            region_temps = {
                **{k: v for k, v in common.items() if k != "gpu"},
                "fan-0": round(amb if off else amb + 3, 1),
                "psu": round(amb if off else amb + 15, 1),
                "panel": round(amb if off else amb + 10, 1),
            }
        else:
            region_temps = {
                **common,
                **{f"fan-{i}": round(amb if off else amb + 3, 1) for i in range(4)},
                "psu": round(amb if off else amb + 15, 1),
            }

        trace.append(SimState(
            t=t,
            powered_on=powered_on,
            cpu_power_w=round(cpu_w, 1),
            gpu_power_w=round(gpu_w, 1),
            npu_power_w=round(npu_w, 1),
            base_power_w=round(base_w if powered_on else 0.0, 1),
            fan_power_w=round(fan_w, 1),
            system_power_w=round(system_w, 1),
            ac_input_w=round(ac_w, 1),
            battery_discharge_w=round(batt_out, 1),
            charge_w=round(charge_w, 1),
            battery_pct=round(batt_pct, 2),
            runtime_min=round(runtime_min, 1),
            psu_efficiency=round(eff, 4),
            pl_state=pl_state,
            boost_left_s=round(boost_at_tick, 1),
            cpu_temp_c=round(t_cpu, 2),
            gpu_temp_c=round(t_gpu, 2),
            skin_temp_c=round(t_skin, 2),
            skin_contact_c=(
                round(skin_contact, 2) if skin_contact is not None else None
            ),
            skin_contact_long_c=round(t_skin, 2),
            on_lap=on_lap,
            fan_rpm_pct=round(rpm, 1),
            noise_dba=round(noise, 1),
            cpu_throttling=cpu_throttling,
            gpu_throttling=gpu_throttling,
            fps_proxy=round(fps, 1),
            tokens_per_s=round(tokps, 2),
            tokens_per_joule=round(tokpj, 4),
            system_tokens_per_joule=round(sys_tokpj, 4),
            active_engine=active,
            region_temps=region_temps,
            panel_power_w=round(panel_w, 1) if has_panel else None,
            airflow_pct=round(rpm * airflow, 1) if dusty_run else None,
            posture=env.posture if rule is not None else None,
            posture_budget_w=(
                round(thermal_budget_w(cfg, env), 2) if rule is not None else None
            ),
            touched_material=(
                (touched if touched != "not-stated" else None) if rule is not None else None
            ),
            governing_limit=governing,
            gpu_clock_pct=(
                round(100.0 * capped_clock(cfg.gpu_cores, gpu_w), 1)
                if cfg.gpu_cores is not None else None
            ),
            render_rate_pct=(
                round(render_rate_pct(cfg.gpu_cores, gpu_w) if (wl.gpu_pct > 0 and not inferring) else 0.0, 1)
                if cfg.gpu_cores is not None else None
            ),
            adapter_available_w=(
                round(supply_w if plugged else 0.0, 1) if (has_sink and laptop) else None
            ),
            charge_stage=stage,
            adapter_loss_w=(
                round(ONE_W * brick.loss_w(brick_spec, brick_out), 2)
                if brick_spec is not None else None
            ),
            adapter_wall_w=(
                round(ONE_W * brick.wall_w(brick_spec, brick_out), 1)
                if brick_spec is not None else None
            ),
            adapter_surface_c=round(t_brick, 2) if brick_spec is not None else None,
        ))

    minute = int(60 / DT)
    fps_1 = trace[min(minute, len(trace) - 1)].fps_proxy
    fps_15 = trace[min(15 * minute, len(trace) - 1)].fps_proxy
    last = trace[-1]
    summary = Summary(
        peak_system_w=round(peak_sys, 1),
        steady_system_w=last.system_power_w,
        fps_minute_1=fps_1,
        fps_minute_15=fps_15,
        min_battery_pct=round(min_batt, 1),
        throttle_seconds=throttle_seconds,
        shutdown=not last.powered_on,
        shutdown_reason=shutdown_reason,
    )
    if dusty_run:
        summary = summary.model_copy(update=dust_cost(scenario, trace))
    return trace, log, summary


def dust_cost(scenario: Scenario, dusty: list[SimState]) -> dict[str, float]:
    """What the dust cost, against the same scenario with clean vents: the
    last minute before the first cleaning (or of the run), meter reading and
    silicon watts (TI-031). Fan power is left out of the watts: the dusty
    fan draws more, which would hide what the chips lost."""
    clean, _, _ = simulate(scenario.model_copy(update={
        "environment": scenario.environment.model_copy(update={"dust_pct": 0.0}),
    }))
    cleaned = [e.at_s for e in scenario.events if e.action == "clean-filter"]
    end = max(DT, min(cleaned)) if cleaned else dusty[-1].t + DT
    start = end - DUST_WINDOW_S

    def window(trace: list[SimState]) -> list[SimState]:
        return [s for s in trace if start <= s.t < end]

    def silicon(trace: list[SimState]) -> float:
        rows = window(trace)
        return sum(s.cpu_power_w + s.gpu_power_w + s.npu_power_w for s in rows) / len(rows)

    def meter(trace: list[SimState]) -> float:
        rows = window(trace)
        return sum(s.noise_dba for s in rows) / len(rows)

    return {
        "extra_noise_db": round(meter(dusty) - meter(clean), 1),
        "sustained_lost_w": round(silicon(clean) - silicon(dusty), 1),
    }
