"""Pure AC power-path engine for the Alienware laptop digital twin.

``simulate()`` returns the deterministic trace of what happens inside the
laptop from the moment the AC adapter is plugged in: plug detect, the
1-Wire PSID handshake, the EC's power-budget decision, the Li-ion charge
ramp, boot, workload ramp, and — when demand exceeds the adapter — hybrid
power, where the battery supplements the wall. Same purity rule as the GPU
and R760 engines: no FastAPI, no IO, no timers — the frontend owns the
playback clock, and each ``PowerState`` is plain data the renderer
consumes. ``cycle_cost`` marks the long stages (the handshake, the
constant-current charge bulk) so the UI dwells on them.

Every emitted state satisfies the energy invariant exactly:

    acW + batteryW == systemW + chargeW

(``ac_w`` is derived from the other three, never set independently), and
``acW`` never exceeds the adapter's rated wattage. Wattages and charge
rates are illustrative but anchored to Dell's published figures (280/360 W
adapters, 97 Wh pack, ExpressCharge ~80% in an hour); per the project's
scope guardrails, favor a correct mental model over measured numbers.
"""

from __future__ import annotations

from twinkit import charge as charge_model

from .leveling import L
from .models import (
    AdapterOption,
    ChargeRule,
    ChargeStage,
    Coverage,
    CoverageRow,
    CoverageSweepCell,
    CoverageSweepPoint,
    HybridRow,
    LaptopProfile,
    ProfileCoverage,
    PowerState,
    Scenario,
    Summary,
)

# Fraction of the silicon's max power each AWCC thermal mode allows to be
# sustained (illustrative; the real knobs are fan curves + TCC offsets).
THERMAL_CAP: dict[str, float] = {
    "quiet": 0.45,
    "balanced": 0.65,
    "performance": 0.85,
    "fullSpeed": 1.0,
}

# Baseline fan duty per mode once the OS is up. "Full Speed" is literally
# fans pinned at 100% (Dell's own description of the mode).
FAN_BASE: dict[str, float] = {
    "quiet": 22.0,
    "balanced": 35.0,
    "performance": 60.0,
    "fullSpeed": 100.0,
}

# Workload → (fraction of CPU cap, fraction of GPU cap).
WORKLOAD_FRAC: dict[str, tuple[float, float]] = {
    "idle": (0.0, 0.0),
    "gaming": (0.6, 1.0),  # GPU-bound: GPU pegged, CPU partial
    "fullLoad": (1.0, 1.0),  # synthetic burn: both pegged
}

EC_STANDBY_W = 3.0  # the embedded controller's keep-alive draw
CPU_IDLE_FLOOR_W = 6.0  # a booted OS never truly reaches 0 W on the CPU
# Hard caps the EC applies when the adapter is "Unknown" — it will not
# budget power it cannot verify.
THROTTLED_CPU_W = 25.0
THROTTLED_GPU_W = 10.0
# ExpressCharge constant-current bulk rate [inferred from "~80% in 1 h" on
# a 97 Wh pack]; Standard-charge packs get a gentler rate.
CC_EXPRESS_W = 90.0
CC_STANDARD_W = 60.0
HOLD_BAND_PCT = 94.0  # above this, charging holds off (anti-cycling band)
HYBRID_FLOOR_PCT = 20.0  # below this, hybrid disables and the system throttles
# How long a session the served trace looks ahead for the floor (illustrative).
SESSION_MIN = 120.0
# Machines whose maker caps the two chips together, by profile id, in watts.
# Dell's product page for the Alienware 16 Aurora (AC16250), read 2026-12-19:
# "Up to 115W: Total Performance Power is the combined maximum of TGP and TDP".
# A profile not listed here has no combined cap and behaves as it always did.
COMBINED_CAP_W: dict[str, float] = {
    "aurora-16": 115.0,
    "aurora-16-60wh": 115.0,
}

# ---- the battery clock (DCI-404) ---------------------------------------------
# Estimates, not Dell figures: Dell does not publish the power path's
# efficiency. 95% of the charge watts reach the cells, and the cells give up
# 1/0.95 W for each watt the pack delivers.
ETA_CHARGE = 0.95  # estimate
ETA_DISCHARGE = 0.95  # estimate
# The per-step percent constants below (0.2, 0.02 and 0.03 % per watt, +2 %,
# +3 %) are what ``simulate`` uses with the clock off. Each one implies a step
# length on this pack; the clock's durations are derived from them there.
CLOCK_REF_WH = 97.0  # the m18 R2 pack the durations are derived on
PCT_PER_W_BULK = 0.2
PCT_PER_W_TOPUP = 0.02
PCT_PER_W_HYBRID = 0.03
PRECHARGE_W = 8.0
PRECHARGE_PCT = 2.0
CV_FRAC = 0.35
CV_PCT = 3.0


def _charge_s(pct: float, watts: float) -> float:
    """Seconds for ``watts`` at the charger to add ``pct`` to the reference pack."""
    return round(pct * CLOCK_REF_WH / 100.0 / (ETA_CHARGE * watts) * 3600.0, 1)


def _drain_s(pct: float, watts: float) -> float:
    """Seconds for the reference pack to lose ``pct`` delivering ``watts``."""
    return round(pct * CLOCK_REF_WH / 100.0 * ETA_DISCHARGE / watts * 3600.0, 1)


# Seconds each step stands for when the clock is on, by stage id, plus the two
# running-state lengths. The charge and running lengths are the ones that make
# the energy rule give the same percent as the per-step constant on the 97 Wh
# pack; the short ones before the charge are illustrative.
CLOCK_DT_S: dict[str, float] = {
    "s0-unplugged": 0.0,
    "s1-ac-convert": 1.0,
    "s2-plug-detect": 1.0,
    "s3-psid-handshake": 2.0,
    "s4-power-budget": 1.0,
    "s5-power-path": 1.0,
    "s6-charge-disabled": 1.0,
    "s7-full-hold": 1.0,
    "s6-precharge": _charge_s(PRECHARGE_PCT, PRECHARGE_W),
    "s6-charge-cc-1": _charge_s(PCT_PER_W_BULK, 1.0),
    "s6-charge-cc-2": _charge_s(PCT_PER_W_BULK, 1.0),
    "s6-charge-cv": _charge_s(CV_PCT, CC_EXPRESS_W * CV_FRAC),
    # A running step that charges (or moves nothing), and one on hybrid power.
    "run": _charge_s(PCT_PER_W_TOPUP, 1.0),
    "run-hybrid": _drain_s(PCT_PER_W_HYBRID, 1.0),
}


def clock_delta_pct(
    wh: float, charge_w: float, battery_w: float, dt_s: float
) -> float:
    """The one energy rule: percent the pack moves in ``dt_s`` seconds.

    ``charge_w`` is measured at the charger and ``battery_w`` at the pack's
    terminals (it already includes the EC's standby draw when the pack is the
    only source), so the cells gain eta_c * charge_w and lose battery_w / eta_d.
    """
    cell_w = ETA_CHARGE * charge_w - battery_w / ETA_DISCHARGE
    return 100.0 * cell_w * dt_s / 3600.0 / wh


def hybrid_clock(
    profile: LaptopProfile, battery_w: float, pct: float, eta_d: float = 1.0
) -> tuple[float | None, float | None]:
    """(percent of the pack per hour, minutes from ``pct`` to the floor).

    Both None when the pack is not supplying anything. Assumes a constant draw
    and the pack's rated Wh: no voltage sag, no firmware trimming the GPU early.
    ``eta_d`` is the discharge-path efficiency: 1.0 (no loss) unless the
    battery clock is on, which passes its estimate.
    """
    if battery_w <= 0:
        return None, None
    per_hour = battery_w / eta_d / profile.battery.wh * 100.0
    minutes = max(0.0, pct - HYBRID_FLOOR_PCT) / per_hour * 60.0
    return round(per_hour, 1), round(minutes, 1)


def whole(value: float) -> int:
    """Half-up rounding, as the frontend's Math.round, so both say one number."""
    return int(value + 0.5)


def duration_text(minutes: float) -> str:
    """A countdown as a reader would say it."""
    if minutes < 1:
        return "under a minute"
    if minutes < 120:
        n = round(minutes)
        return f"about {n} minute{'' if n == 1 else 's'}"
    return f"about {minutes / 60.0:.1f} hours"


def full_demand(
    profile: LaptopProfile, adapter: AdapterOption, scenario: Scenario
) -> tuple[float, float]:
    """(CPU W, GPU W) the scenario asks for once the workload is at full."""
    cap_cpu = profile.cpu_max_w * THERMAL_CAP[scenario.thermal_mode]
    cap_gpu = profile.gpu_tgp_w * THERMAL_CAP[scenario.thermal_mode]
    if not adapter.recognized:
        cap_cpu = min(cap_cpu, THROTTLED_CPU_W)
        cap_gpu = min(cap_gpu, THROTTLED_GPU_W)
    frac_cpu, frac_gpu = WORKLOAD_FRAC[scenario.workload]
    cpu_w, gpu_w = max(CPU_IDLE_FLOOR_W, cap_cpu * frac_cpu), cap_gpu * frac_gpu
    cap = COMBINED_CAP_W.get(profile.id)
    if cap is not None and cpu_w + gpu_w > cap:
        # Both chips give way in proportion, the same rule the EC applies at
        # the hybrid floor. How Dell's firmware splits the cut is unpublished.
        scale = cap / (cpu_w + gpu_w)
        cpu_w, gpu_w = cpu_w * scale, gpu_w * scale
    return cpu_w, gpu_w


def coverage(
    profile: LaptopProfile, adapter: AdapterOption, cpu_w: float, gpu_w: float
) -> Coverage:
    """Does this adapter cover this draw, and if not, for how long (DCI-342).

    The same sum the trace's running states make: ``idle_w`` for the rest of
    the machine plus the two chips, against the adapter's rating. A shortfall
    comes from the pack, and ``hours_to_floor`` is how long a full pack lasts
    down to ``HYBRID_FLOOR_PCT`` at that constant draw on its rated Wh, with no
    discharge loss, as ``hybrid_clock`` counts it when the battery clock is off.
    """
    system = round(profile.idle_w + cpu_w + gpu_w, 1)
    headroom = round(max(0.0, adapter.watts - system), 1)
    shortfall = round(max(0.0, system - adapter.watts), 1)
    hours = None
    if shortfall > 0:
        usable_wh = (100.0 - HYBRID_FLOOR_PCT) / 100.0 * profile.battery.wh
        hours = round(usable_wh / shortfall, 1)
    return Coverage(
        cpu_w=round(cpu_w, 1),
        gpu_w=round(gpu_w, 1),
        system_w=system,
        headroom_w=headroom,
        shortfall_w=shortfall,
        hours_to_floor=hours,
    )


# Graphics watts the coverage table is swept over (the spec's 50 to 100 W),
# with the processor held at the profile's ``cpu_max_w``.
COVERAGE_SWEEP_GPU_W: tuple[float, ...] = (50.0, 60.0, 65.0, 70.0, 85.0, 100.0)
# The table is read at the mode that lets the chips reach their limits.
COVERAGE_MODE = "fullSpeed"


def coverage_table(profile: LaptopProfile) -> ProfileCoverage:
    """Which adapter covers the machine: one row per recognized adapter.

    Each row has the graphics watts the adapter covers beside the processor at
    ``cpu_max_w``, the two workloads the trace can play at ``COVERAGE_MODE``
    (through ``full_demand``, so the read-out and the trace agree), and what is
    left to charge the pack under the game. ``sweep`` is the same sum over a
    range of graphics watts, for a build whose graphics power is not published.
    """
    cap = COMBINED_CAP_W.get(profile.id)
    cpu_base = profile.cpu_max_w
    # The most graphics power the machine allows beside that processor draw.
    gpu_ceiling = profile.gpu_tgp_w
    if cap is not None:
        gpu_ceiling = min(gpu_ceiling, max(0.0, cap - cpu_base))
    rows: list[CoverageRow] = []
    adapters = [a for a in profile.adapters if a.recognized]
    for adapter in adapters:

        def at(workload: str) -> Coverage:
            scenario = Scenario(
                profile_id=profile.id,
                adapter_id=adapter.id,
                start_battery_pct=100.0,
                thermal_mode=COVERAGE_MODE,
                workload=workload,
            )
            return coverage(profile, adapter, *full_demand(profile, adapter, scenario))

        game = at("gaming")
        spare = max(0.0, adapter.watts - profile.idle_w - cpu_base)
        rows.append(
            CoverageRow(
                adapter_id=adapter.id,
                adapter_name=adapter.name,
                adapter_w=adapter.watts,
                graphics_covered_w=round(min(spare, gpu_ceiling), 1),
                graphics_room_w=round(spare, 1),
                game=game,
                full_load=at("fullLoad"),
                charge_w_game=round(
                    min(_cc_rate(profile, adapter), game.headroom_w), 1
                ),
            )
        )
    sweep = [
        CoverageSweepPoint(
            gpu_w=gpu_w,
            within_limits=gpu_w <= profile.gpu_tgp_w
            and (cap is None or cpu_base + gpu_w <= cap),
            cells=[
                CoverageSweepCell(
                    adapter_id=a.id,
                    shortfall_w=c.shortfall_w,
                    hours_to_floor=c.hours_to_floor,
                )
                for a in adapters
                for c in [coverage(profile, a, cpu_base, gpu_w)]
            ],
        )
        for gpu_w in COVERAGE_SWEEP_GPU_W
    ]
    return ProfileCoverage(
        profile_id=profile.id,
        profile_name=profile.name,
        family=profile.family,
        gpu=profile.gpu,
        rest_w=profile.idle_w,
        cpu_base_w=cpu_base,
        gpu_max_w=profile.gpu_tgp_w,
        gpu_ceiling_w=round(gpu_ceiling, 1),
        combined_cap_w=cap,
        battery_wh=profile.battery.wh,
        floor_pct=HYBRID_FLOOR_PCT,
        thermal_mode=COVERAGE_MODE,
        rows=rows,
        sweep=sweep,
    )


def hybrid_table(profile: LaptopProfile, scenario: Scenario) -> list[HybridRow]:
    """The clock for each of the machine's adapters, from the start level."""
    rows = []
    for adapter in profile.adapters:
        cpu_w, gpu_w = full_demand(profile, adapter, scenario)
        system = round(profile.idle_w + cpu_w + gpu_w, 1)
        battery_w = round(max(0.0, system - adapter.watts), 1)
        per_hour, minutes = hybrid_clock(
            profile, battery_w, scenario.start_battery_pct
        )
        rows.append(
            HybridRow(
                adapter_id=adapter.id,
                adapter_name=adapter.name,
                recognized=adapter.recognized,
                battery_w=battery_w,
                drain_pct_per_hour=per_hour,
                minutes_to_floor=minutes,
            )
        )
    return rows


def _cc_rate(
    profile: LaptopProfile, adapter: AdapterOption, rule: ChargeRule = "fixed"
) -> float:
    """Constant-current charge power the charger IC will ask for.

    On the "shared" rule (DCI-305) it is ``twinkit.charge``'s: 0.8 of the
    pack's capacity per hour on ExpressCharge, 0.5 on a standard charge, so
    the time to 80% does not depend on the pack's size.
    """
    if rule == "shared":
        mode = charge_model.MODES[
            "express" if profile.battery.express_charge else "standard"
        ]
        target = charge_model.requested_power_w(
            charge_model.Pack(profile.battery.wh), 0.0, mode
        )
    else:
        target = CC_EXPRESS_W if profile.battery.express_charge else CC_STANDARD_W
    return max(0.0, min(target, adapter.watts - EC_STANDBY_W))


def simulate(
    profile: LaptopProfile,
    adapter: AdapterOption,
    scenario: Scenario,
    session_min: float | None = None,
    clock: bool = False,
    endurance_min: tuple[float, ...] | None = None,
) -> list[PowerState]:
    """The laptop's journey from unplugged to steady state, as pure data.

    With ``session_min``, a run still on hybrid power at steady state gains one
    more state, the throttled one at the floor, if the pack would get there
    within that many minutes. Without it the trace ends at steady state.

    With ``clock``, every step stands for ``CLOCK_DT_S`` seconds and the
    battery percent moves by ``clock_delta_pct`` alone; each state then carries
    ``dt_s`` and ``elapsed_s``. Without it the percent moves by the per-step
    constants and both fields are None, as they always were.

    With ``endurance_min`` (which needs the clock), a run that goes hybrid at
    peak load holds that load instead of ending: one state at each of those
    minutes of hybrid power, one when the pack reaches the floor, and the
    throttled state after it.
    """
    if endurance_min is not None and not clock:
        raise ValueError("endurance_min needs clock=True")
    states: list[PowerState] = []
    pct = float(scenario.start_battery_pct)
    mode = scenario.thermal_mode
    budget = float(adapter.watts)
    recognized = adapter.recognized
    cc_w = _cc_rate(profile, adapter, scenario.charge_rule)
    eta_d = ETA_DISCHARGE if clock else 1.0
    elapsed_s = 0.0
    # What the EC has granted (DCI-401): nothing until the handshake is over,
    # then the rating, or only the capped draw for a brick it cannot identify.
    grant_w = 0.0
    ceiling_w = 0.0

    def moved(
        legacy: float, *, charge_w: float = 0.0, battery_w: float = 0.0, key: str
    ) -> float:
        """Percent this step adds: the per-step constant, or the energy rule."""
        if not clock:
            return legacy
        return clock_delta_pct(
            profile.battery.wh, charge_w, battery_w, CLOCK_DT_S[key]
        )

    def emit(
        *,
        phase: str,
        stage_id: str,
        label: str,
        description: str,
        active: list[str],
        system_w: float = 0.0,
        charge_w: float = 0.0,
        battery_w: float = 0.0,
        charge_stage: ChargeStage = "idle",
        cpu_w: float = 0.0,
        gpu_w: float = 0.0,
        fan_pct: float = 0.0,
        hybrid: bool = False,
        stalled: bool = False,
        cycle_cost: int = 1,
        dt_key: str | None = None,
        dt_s: float | None = None,
    ) -> None:
        nonlocal elapsed_s
        # Round the independent terms first, then derive acW, so the energy
        # invariant holds exactly on the wire, not just before rounding.
        system_w = round(system_w, 1)
        charge_w = round(charge_w, 1)
        battery_w = round(battery_w, 1)
        ac_w = round(system_w + charge_w - battery_w, 1)
        per_hour, minutes = (
            hybrid_clock(profile, battery_w, round(pct, 1), eta_d)
            if hybrid
            else (None, None)
        )
        if clock:
            if dt_s is None:
                dt_s = CLOCK_DT_S[dt_key or stage_id]
            elapsed_s += dt_s
        states.append(
            PowerState(
                cycle=len(states),
                phase=phase,
                stage_id=stage_id,
                label=label,
                description=description,
                active_regions=active,
                ac_w=ac_w,
                system_w=system_w,
                charge_w=charge_w,
                battery_w=battery_w,
                battery_pct=round(pct, 1),
                charge_stage=charge_stage,
                cpu_w=round(cpu_w, 1),
                gpu_w=round(gpu_w, 1),
                fan_pct=round(min(max(fan_pct, 0.0), 100.0), 1),
                hybrid=hybrid,
                stalled=stalled,
                cycle_cost=cycle_cost,
                drain_pct_per_hour=per_hour,
                minutes_to_floor=minutes,
                dt_s=round(dt_s, 1) if clock else None,
                elapsed_s=round(elapsed_s, 1) if clock else None,
                budget_w=round(grant_w, 1),
                charge_ceiling_w=round(ceiling_w, 1),
            )
        )

    def topup(system_w: float) -> tuple[float, ChargeStage]:
        """Background charging while the system runs, within the AC budget."""
        nonlocal pct
        if not recognized:
            return 0.0, "idle"
        if pct >= HOLD_BAND_PCT:
            return 0.0, "full"  # 94–100% anti-cycling hold band
        headroom = max(0.0, min(cc_w, budget - system_w))
        if headroom <= 0.0:
            return 0.0, "idle"
        pct = min(
            pct + moved(headroom * PCT_PER_W_TOPUP, charge_w=headroom, key="run"),
            HOLD_BAND_PCT,
        )
        return headroom, ("cc" if pct < 80.0 else "cv")

    # ---- off: S0 --------------------------------------------------------
    emit(
        phase="off",
        stage_id="s0-unplugged",
        label="Unplugged",
        description=L(
            novice=(
                "The laptop is switched off and running on its own battery. Inside "
                "it, one small chip never sleeps: the embedded controller, which "
                "looks after power, charging, the fans, and the keyboard. It draws "
                "a couple of watts from the battery pack through the circuitry "
                "that decides where power comes from. Everything else in the "
                "machine is dark."
            ),
            plain=(
                "The laptop is shut down and on its own battery. The embedded "
                "controller — the always-on microcontroller managing power, "
                "charging, fans, and the keyboard — sips a few watts from the pack "
                "through the power-path controller. Everything else is dark."
            ),
            standard=(
                "The laptop is shut down and on its own battery. The EC "
                "(embedded controller) — the always-on microcontroller that "
                "manages power, charging, fans, and the keyboard — sips a few "
                "watts from the pack through the power-path controller. "
                "Everything else is dark."
            ),
            technical=(
                "Shut down, on battery. The EC — always-on microcontroller owning "
                "power, charging, thermal, and keyboard — draws a few watts from "
                "the pack through the power-path controller. All other rails down."
            ),
            expert=(
                "Off, on battery. EC alive on pack power through the power-path "
                "controller; all other rails down."
            ),
        ),
        active=["ec", "battery"],
        system_w=EC_STANDBY_W,
        battery_w=EC_STANDBY_W,
    )

    # ---- detect: S1 + S2 ------------------------------------------------
    # The pack still carries the EC for this step; only the clock counts it.
    pct = max(pct + moved(0.0, battery_w=EC_STANDBY_W, key="s1-ac-convert"), 0.0)
    emit(
        phase="detect",
        stage_id="s1-ac-convert",
        label="Adapter converts AC to 19.5 V",
        description=L(
            novice=(
                f"The {adapter.name} converts the alternating current from the "
                f"wall into a steady {adapter.voltage:g} volts of direct current, "
                f"at up to {adapter.amps:g} amps. The ring of light on the plug "
                "comes on, confirming the brick is producing output before the "
                "laptop is involved at all. The embedded controller is still "
                "running off the battery."
            ),
            plain=(
                f"The {adapter.name} rectifies wall AC into a regulated "
                f"{adapter.voltage:g} V DC at up to {adapter.amps:g} A. The LED "
                "ring on the plug lights, confirming the brick produces output "
                "before the laptop is involved. The EC still runs from the battery."
            ),
            standard=(
                f"The {adapter.name} rectifies wall AC to a regulated "
                f"{adapter.voltage:g} V DC at up to {adapter.amps:g} A. The LED "
                "ring on the plug lights, confirming the brick is producing "
                "output before the laptop is even involved. The EC is still "
                "running from the battery."
            ),
            technical=(
                f"The {adapter.name} rectifies mains AC to a regulated "
                f"{adapter.voltage:g} V DC, {adapter.amps:g} A maximum. Plug LED "
                "confirms output independently of the host. EC remains on pack "
                "power."
            ),
            expert=(
                f"{adapter.name}: AC rectified to {adapter.voltage:g} V DC at "
                f"{adapter.amps:g} A max. Output confirmed host-independently; EC "
                "still on pack."
            ),
        ),
        active=["dc-in"],
        system_w=EC_STANDBY_W,
        battery_w=EC_STANDBY_W,
    )
    emit(
        phase="detect",
        stage_id="s2-plug-detect",
        label="DC-in detect",
        description=L(
            novice=(
                "The plug goes into the socket. The outer sleeve is the ground "
                "connection, the inner sleeve carries the positive voltage, and a "
                "third pin in the very centre carries a single data wire. The "
                "embedded controller senses voltage arriving and immediately "
                "switches its own small draw from the battery over to the "
                "adapter — the first current this laptop takes from the wall."
                if adapter.connector == "barrel"
                else "The USB-C plug goes into the Thunderbolt port. Unlike the "
                "round barrel socket there is no separate identification pin here, "
                "so working out what the charger can do will have to happen "
                "through the USB Power Delivery conversation instead. The "
                "controller senses voltage on the port and shifts its own draw "
                "across to it."
            ),
            plain=(
                "The plug seats in the DC-in jack: outer barrel is ground, inner "
                "barrel is +19.5 V, and a third centre pin carries a 1-Wire data "
                "line. The EC senses voltage on the DC-in rail and immediately "
                "shifts its own few-watt draw from battery to adapter — the first "
                "current the laptop takes from the wall."
                if adapter.connector == "barrel"
                else "The USB-C plug seats in the Thunderbolt port. Unlike the "
                "barrel jack there is no dedicated identification pin, so "
                "identification happens through the USB Power Delivery protocol "
                "itself. The EC senses bus voltage and shifts its own draw to the "
                "port."
            ),
            standard=(
                "The plug seats in the DC-in jack: outer barrel is ground, "
                "inner barrel is +19.5 V, and a third center pin carries a "
                "1-Wire data line. The EC senses voltage on the DC-in rail and "
                "immediately shifts its own few-watt draw from battery to "
                "adapter — the first current the laptop takes from the wall."
                if adapter.connector == "barrel"
                else "The USB-C plug seats in the Thunderbolt port. Unlike the "
                "barrel jack there is no dedicated ID pin; identification will "
                "happen through the USB Power Delivery protocol itself. The EC "
                "senses bus voltage and shifts its own draw to the port."
            ),
            technical=(
                "Plug seated: outer barrel ground, inner +19.5 V, centre pin a "
                "1-Wire data line. The EC detects DC-in and transfers its own draw "
                "from pack to adapter — first current drawn from the wall."
                if adapter.connector == "barrel"
                else "USB-C seated in the Thunderbolt port. No dedicated ID pin, "
                "so identification defers to USB PD negotiation. EC detects bus "
                "voltage and transfers its draw to the port."
            ),
            expert=(
                "DC-in seated; barrel ground/+19.5 V plus a 1-Wire centre pin. EC "
                "transfers its own draw from pack to adapter."
                if adapter.connector == "barrel"
                else "USB-C seated. No ID pin — identification deferred to PD "
                "negotiation. EC transfers draw to the port."
            ),
        ),
        active=["dc-in", "ec"],
        system_w=EC_STANDBY_W,
    )

    # ---- handshake: S3 --------------------------------------------------
    emit(
        phase="handshake",
        stage_id="s3-psid-handshake",
        label=L(
            standard="PSID handshake",
            novice="Reading the adapter's name tag (Dell calls it PSID)",
        )
        if adapter.connector == "barrel"
        else "USB-PD contract",
        description=L(
            novice=(
                "Through that centre pin, the controller reads the adapter's "
                "name tag. Dell calls it the PSID, short for power supply ID. It "
                "is a tiny memory chip inside the brick, powered by the data "
                "wire itself, holding the adapter's family, wattage, voltage "
                "and current, plus a check number that lets the laptop tell "
                "whether it read the tag correctly. Reading it is slow by "
                "computer standards, which is why the laptop's setup screen "
                "(the BIOS) takes a moment before its 'AC Adapter' line fills in."
                if adapter.connector == "barrel"
                else "The laptop and the charger negotiate a contract using USB "
                "Power Delivery: the charger advertises the voltage and current "
                "combinations it supports, and the controller picks the highest on "
                "offer — here 20 volts at 5 amps, so 100 watts. This digital "
                "conversation replaces the identification pin on the round "
                "socket — but it also caps the budget at whatever that standard "
                "can carry."
            ),
            plain=(
                "Over the centre pin the EC reads the adapter's PSID — a tiny "
                "1-Wire memory inside the brick, powered by the data line itself, "
                "encoding adapter family, wattage, voltage and current, protected "
                "by a checksum. The read is slow by silicon standards, which is "
                "why BIOS takes a moment to fill in its 'AC Adapter' field."
                if adapter.connector == "barrel"
                else "The laptop and charger negotiate a USB Power Delivery "
                "contract: the charger advertises its supported voltage and "
                "current pairs, and the EC selects the highest — here 20 V at 5 A "
                "for 100 W. This negotiation replaces the barrel jack's ID pin, "
                "and also caps the budget at what PD can carry."
            ),
            standard=(
                "Over the center pin, the EC reads the adapter's PSID (power "
                "supply ID) — a tiny 1-Wire EEPROM inside the brick, parasite-"
                "powered by the data line itself, encoding adapter family, "
                "wattage, voltage, and current, protected by a CRC. This read "
                "is slow by silicon standards, which is why BIOS takes a "
                "moment before its 'AC Adapter' field fills in."
                if adapter.connector == "barrel"
                else "The laptop and charger negotiate a USB Power Delivery "
                "contract: the charger advertises its supported voltage/current "
                "pairs and the EC picks the highest, here 20 V at 5 A for "
                "100 W. This digital negotiation replaces the barrel jack's "
                "PSID pin — but it also caps the budget at what PD can carry."
            ),
            technical=(
                "EC reads the PSID over the 1-Wire centre pin — a parasite-powered "
                "EEPROM in the brick encoding family, wattage, voltage and "
                "current, CRC-protected. The read is slow enough to be visible as "
                "the delay before BIOS populates its 'AC Adapter' field."
                if adapter.connector == "barrel"
                else "USB PD contract negotiated: the source advertises its PDOs "
                "and the EC selects the highest, 20 V at 5 A for 100 W. Replaces "
                "the barrel ID pin and bounds the budget at what PD can carry."
            ),
            expert=(
                "PSID read over 1-Wire: parasite-powered EEPROM, family/wattage/"
                "voltage/current, CRC-protected. Read latency is the BIOS 'AC "
                "Adapter' field delay."
                if adapter.connector == "barrel"
                else "PD contract negotiated — highest advertised PDO, 20 V/5 A, "
                "100 W. Replaces the ID pin; bounds the budget at PD's ceiling."
            ),
        ),
        active=["dc-in", "ec"],
        system_w=EC_STANDBY_W,
        stalled=True,
        cycle_cost=4,
    )

    # ---- budget: S4 + S5 ------------------------------------------------
    if recognized:
        grant_w, ceiling_w = budget, cc_w
    else:
        # The EC won't budget power it can't verify: only the capped draw.
        grant_w = profile.idle_w + THROTTLED_CPU_W + THROTTLED_GPU_W
        ceiling_w = 0.0  # charging is disabled outright
    if recognized:
        budget_std = (
            f"The CRC checks out: the EC now knows it has a genuine "
            f"{adapter.watts:g} W supply and sets the platform's power "
            "budget accordingly — full charge rate and full CPU/GPU limits "
            "are on the table. BIOS Setup would show this adapter by name "
            "under 'AC Adapter'."
        )
        budget_novice = (
            "The check number matches, so the controller now knows it has a "
            f"genuine {adapter.watts:g} watt adapter, and it plans the "
            "laptop's power around that figure: the battery may charge at "
            "full speed, and the processor and graphics chip may draw their "
            "full limits. The laptop's setup screen (the BIOS) would show "
            "this adapter by name on its 'AC Adapter' line."
        )
        if budget < profile.cpu_max_w + profile.gpu_tgp_w + profile.idle_w:
            budget_std += (
                " The budget is real but modest for this silicon: if CPU "
                "and GPU both hit their limits at once, demand will exceed "
                "the adapter and the battery will have to supplement."
            )
            budget_novice += (
                " That figure is genuine but small for this machine: if the "
                "processor and graphics chip both run flat out at once, they "
                "will ask for more than the adapter can give, and the "
                "battery will have to make up the difference."
            )
    else:
        budget_novice = (
            "The laptop cannot read the name tag. Perhaps the thin centre "
            "pin is bent, or the brick is a replacement with no tag chip "
            "inside. The laptop's setup screen (the BIOS) lists the adapter "
            "as 'Unknown'. The controller still accepts power from it, but "
            "it will not trust the wattage printed on the label: it "
            "switches battery charging off, and it holds the processor and "
            "graphics chip to about "
            f"{THROTTLED_CPU_W + THROTTLED_GPU_W:g} watts between them. "
            "Power it cannot check is power it will not plan around."
        )
        budget_std = (
            "The ID read fails — a damaged center pin or a brick with no "
            "PSID chip. BIOS reports the adapter as 'Unknown'. The EC will "
            "take current from the rail but refuses to trust its rating: "
            "battery charging is disabled and CPU/GPU power limits are "
            f"capped near {THROTTLED_CPU_W + THROTTLED_GPU_W:g} W. Wattage "
            "the platform can't verify is wattage it won't budget for."
        )
    emit(
        phase="budget",
        stage_id="s4-power-budget",
        label=L(
            standard="EC sets the power budget",
            novice="The controller sets the power budget",
        ),
        description=L(standard=budget_std, novice=budget_novice),
        active=["ec", "charger"],
        system_w=EC_STANDBY_W,
    )
    emit(
        phase="budget",
        stage_id="s5-power-path",
        label="Power path switches to AC",
        description=L(
            novice=(
                "The charging chip — the component sitting between the incoming "
                "power, the battery, and the rest of the machine — switches the "
                "laptop's load fully onto the adapter, and if the budget allows, "
                "turns on the stage that pushes power toward the battery. From "
                "this point the battery only discharges when the controller "
                "specifically asks it to."
            ),
            plain=(
                "The charger IC — the power-path controller between the DC-in "
                "rail, the battery, and the system — switches the system load "
                "fully onto the adapter rail and, if the budget allows, enables "
                "its converter stage toward the battery. From here the battery "
                "only discharges when the EC asks it to."
            ),
            standard=(
                "The charger IC — the power-path controller between the DC-in "
                "rail, the battery, and the system — switches the system load "
                "fully onto the adapter rail and, if the budget allows, enables "
                "its buck converter stage toward the battery. From here on the "
                "battery only discharges when the EC asks it to."
            ),
            technical=(
                "The charger IC transfers system load fully to the adapter rail "
                "and, budget permitting, enables the buck stage toward the pack. "
                "Pack discharge becomes EC-directed rather than incidental."
            ),
            expert=(
                "Charger IC moves system load to the adapter rail; buck stage to "
                "the pack enabled if budget allows. Discharge becomes EC-directed."
            ),
        ),
        active=["ec", "charger", "battery"],
        system_w=EC_STANDBY_W,
    )

    # ---- charge: S6 (+S7) -----------------------------------------------
    # The machine charges lid-closed before boot in this trace; the EC and
    # charger are the only consumers, so nearly the whole budget can go to
    # the pack.
    if not recognized:
        emit(
            phase="charge",
            stage_id="s6-charge-disabled",
            label="Charging disabled — unknown adapter",
            description=L(
                novice=(
                    "Because the adapter could not be identified, the controller keeps "
                    "the charging stage switched off altogether. Pushing 90 watts into "
                    "a lithium battery from a supply whose real capability is unknown "
                    "is a fire risk, and the firmware will not take it. Windows will "
                    "later report 'plugged in, not charging'. The battery simply holds "
                    f"where it is, at {pct:.0f}%."
                ),
                plain=(
                    "With the adapter unidentified, the EC keeps the charging stage "
                    "off entirely: pushing 90 W into a lithium pack from a supply of "
                    "unverified capability is a fire risk it will not take. Windows "
                    "will later show 'plugged in, not charging'. The battery holds at "
                    f"{pct:.0f}%."
                ),
                standard=(
                    "With the adapter unidentified, the EC keeps the charging "
                    "stage off entirely: pushing 90 W into a lithium pack from "
                    "a supply of unverified capability is a fire risk it will "
                    "not take. Windows will later show 'plugged in, not "
                    "charging'. The battery simply holds at "
                    f"{pct:.0f}%."
                ),
                technical=(
                    "Adapter unidentified, so the charging stage stays disabled — "
                    "delivering 90 W into a lithium pack from a supply of unverified "
                    "capability is not a risk the firmware accepts. Presents as "
                    f"'plugged in, not charging'. Pack holds at {pct:.0f}%."
                ),
                expert=(
                    "Unidentified adapter: charging stage disabled. 90 W into lithium "
                    "from an unverified source is refused by firmware. Presents as "
                    f"'plugged in, not charging'; pack holds at {pct:.0f}%."
                ),
            ),
            active=["charger", "battery", "ec"],
            system_w=EC_STANDBY_W,
        )
    elif pct >= HOLD_BAND_PCT:
        emit(
            phase="charge",
            stage_id="s7-full-hold",
            label="Full — hold band",
            description=L(
                novice=(
                    "The battery is already in the 94-to-100% holding band, so the "
                    "charger stays off. Dell's firmware will not start charging again "
                    "until the level falls below about 94%, which avoids the shallow "
                    "repeated top-ups that wear lithium cells out early. The status "
                    "light is dark — on mains power with a full battery, that is the "
                    "normal indication rather than a fault."
                ),
                plain=(
                    "The battery is already sitting in the 94-to-100% holding band, so "
                    "the charger stays off. Dell's firmware will not restart charging "
                    "until the level drops below about 94%, which avoids the shallow "
                    "repeated top-ups that wear lithium cells out early. The status "
                    "LED being dark is the normal indication on mains power with a "
                    "full battery, not a fault."
                ),
                standard=(
                    "The pack is already in the 94–100% hold band, so the "
                    "charger stays off: Dell's firmware will not resume "
                    "charging until the battery falls below ~94%, avoiding the "
                    "shallow micro-cycles that age lithium cells. The status "
                    "LED is dark — on AC with a full battery, that is the "
                    "normal indication."
                ),
                technical=(
                    "Pack within the 94–100% hold band, so the charger remains off "
                    "until it falls below ~94%. The hysteresis exists to avoid "
                    "shallow micro-cycling, which is disproportionately hard on "
                    "lithium cells. Dark status LED is nominal here, not a fault."
                ),
                expert=(
                    "In the 94–100% hold band; charger off until <94%. Hysteresis "
                    "avoids micro-cycling. Dark LED is nominal."
                ),
            ),
            active=["charger", "battery"],
            system_w=EC_STANDBY_W,
            charge_stage="full",
        )
    else:
        if pct < 10.0:
            pct = min(
                pct
                + moved(PRECHARGE_PCT, charge_w=PRECHARGE_W, key="s6-precharge"),
                100.0,
            )
            emit(
                phase="charge",
                stage_id="s6-precharge",
                label="Precharge",
                description=L(
                    novice=(
                        "The battery is very low, so the charger begins gently: a trickle "
                        "of a few watts brings the cell voltage up to the point where "
                        "full-rate charging becomes safe. A lithium cell below its minimum "
                        "voltage cannot take a large current without being damaged, so "
                        "this stage is the battery management system being careful rather "
                        "than being slow."
                    ),
                    plain=(
                        "The pack is deeply discharged, so the charger starts gently: a "
                        "trickle of a few watts brings cell voltage up to the point where "
                        "full-rate charging is safe. Li-ion cells below their minimum "
                        "voltage cannot take bulk current without damage — this stage is "
                        "the battery management system being careful."
                    ),
                    standard=(
                        "The pack is deeply discharged, so the charger starts "
                        "gently: a trickle of a few watts brings the cell "
                        "voltage up to the point where full-rate charging is "
                        "safe. Li-ion cells below their minimum voltage cannot "
                        "take bulk current without damage — this stage is the "
                        "battery management system being careful."
                    ),
                    technical=(
                        "Deeply discharged pack, so the charger enters precharge: a "
                        "few-watt trickle raises cell voltage to the bulk-charge "
                        "threshold. Below minimum cell voltage, bulk current is damaging, "
                        "so the BMS gates it."
                    ),
                    expert=(
                        "Precharge: few-watt trickle to the bulk threshold. Bulk current "
                        "below minimum cell voltage is damaging; BMS gates it."
                    ),
                ),
                active=["charger", "battery"],
                system_w=EC_STANDBY_W,
                charge_w=PRECHARGE_W,
                charge_stage="precharge",
                cycle_cost=2,
            )
        for i in (1, 2):
            pct = min(
                pct
                + moved(
                    cc_w * PCT_PER_W_BULK, charge_w=cc_w, key=f"s6-charge-cc-{i}"
                ),
                HOLD_BAND_PCT,
            )
            emit(
                phase="charge",
                stage_id=f"s6-charge-cc-{i}",
                label=f"Constant current · bulk charge ({i}/2)",
                description=L(
                    novice=(
                        f"The main part of the charge: the charger holds a steady "
                        f"{cc_w:.0f} watts into the battery while the cell voltage climbs. "
                        "This is the fast-charge regime — roughly 80% in an hour with the "
                        "computer off, and 0 to 35% in about twenty minutes — and it is the "
                        "part where you actually see the battery percentage moving."
                        if profile.battery.express_charge
                        else f"The main part of the charge, at a steady {cc_w:.0f} watts "
                        "of constant current while the cell voltage climbs."
                    ),
                    plain=(
                        f"The main part of the charge: a constant ~{cc_w:.0f} W flows into "
                        "the pack while cell voltage rises. This is the ExpressCharge "
                        "regime — around 80% in an hour with the computer off, and 0 to 35% "
                        "in roughly twenty minutes — and it is the stretch where the "
                        "battery percentage visibly moves."
                        if profile.battery.express_charge
                        else f"The main part of the charge: a steady ~{cc_w:.0f} W of "
                        "constant current while cell voltage rises."
                    ),
                    standard=(
                        f"The bulk of the charge: the charger holds a constant "
                        f"~{cc_w:.0f} W into the pack while cell voltage rises. "
                        "This is the ExpressCharge regime — roughly 80% in an "
                        "hour with the computer off, 0→35% in about 20 minutes — "
                        "and it is where the battery percentage visibly climbs."
                        if profile.battery.express_charge
                        else f"The bulk of the charge at a steady ~{cc_w:.0f} W "
                        "constant current while cell voltage rises."
                    ),
                    technical=(
                        f"Constant-current bulk phase at ~{cc_w:.0f} W while cell voltage "
                        "rises. ExpressCharge regime — ~80% in an hour powered off, 0→35% "
                        "in ~20 minutes — and the segment where indicated percentage moves "
                        "fastest."
                        if profile.battery.express_charge
                        else f"Constant-current bulk phase at ~{cc_w:.0f} W while cell "
                        "voltage rises."
                    ),
                    expert=(
                        f"CC bulk at ~{cc_w:.0f} W. ExpressCharge: ~80% in 1 h powered off, "
                        "0→35% in ~20 min."
                        if profile.battery.express_charge
                        else f"CC bulk at ~{cc_w:.0f} W."
                    ),
                ),
                active=["charger", "battery"],
                system_w=EC_STANDBY_W,
                charge_w=cc_w,
                charge_stage="cc",
                stalled=True,
                cycle_cost=4,
            )
        pct = min(
            pct + moved(CV_PCT, charge_w=cc_w * CV_FRAC, key="s6-charge-cv"), 99.0
        )
        emit(
            phase="charge",
            stage_id="s6-charge-cv",
            label="Constant voltage · taper",
            description=L(
                novice=(
                    "Near the top of the charge the charger changes strategy: instead "
                    "of holding the power steady it holds the voltage steady, and lets "
                    "the current fall away naturally as the battery fills. This is why "
                    "the last twenty percent always seems to take disproportionately "
                    "long — the current is deliberately tapering off."
                ),
                plain=(
                    "Near the top of the charge the charger changes approach: it holds "
                    "the pack at its maximum cell voltage and allows the current to "
                    "fall away on its own. The final 20% always takes "
                    "disproportionately long, and this taper is the reason."
                ),
                standard=(
                    "Near the top of the charge the charger switches to "
                    "constant voltage: it holds the pack at its maximum cell "
                    "voltage and lets the current taper off naturally. The "
                    "last 20% always takes disproportionately long — this "
                    "taper is why."
                ),
                technical=(
                    "Transition to constant-voltage: the charger clamps at maximum "
                    "cell voltage and current tapers asymptotically. The "
                    "disproportionate duration of the final 20% is this taper, not a "
                    "fault or a throttle."
                ),
                expert=(
                    "CV phase: clamped at max cell voltage, current tapers "
                    "asymptotically. Accounts for the long final 20%."
                ),
            ),
            active=["charger", "battery"],
            system_w=EC_STANDBY_W,
            charge_w=cc_w * CV_FRAC,
            charge_stage="cv",
            cycle_cost=2,
        )

    # ---- boot -----------------------------------------------------------
    rails_w = 40.0
    c_w, c_stage = topup(rails_w)
    emit(
        phase="boot",
        stage_id="boot-rails",
        dt_key="run",
        label="Power button — rails sequence, fans blip",
        description=L(
            novice=(
                "The power button — the alien head — is simply an input to the "
                "embedded controller. It brings the main power rails up in a "
                "strict order: memory first, then the chipset, then the processor "
                "regulators. Both fans blip briefly to full speed. That is a "
                "documented self-test on start-up, working as designed, not a "
                "fault."
            ),
            plain=(
                "The power button (the alien head) is just an input to the EC. "
                "The EC sequences the main rails up in strict order — memory, "
                "chipset, CPU voltage regulators — and both fans blip briefly to "
                "full speed, a documented working-as-designed spin-up self-test, "
                "not a fault."
            ),
            standard=(
                "The power button (the alien head) is just an input to the EC. "
                "The EC sequences the main rails up in strict order — memory, "
                "chipset, CPU voltage regulators — and both fans blip briefly "
                "to full speed, a documented working-as-designed self-test "
                "spin-up, not a fault."
            ),
            technical=(
                "The power button is an EC input like any other. The EC sequences "
                "the main rails in order — memory, chipset, CPU VRs — and both "
                "fans blip to full as a documented spin-up self-test rather than a "
                "fault indication."
            ),
            expert=(
                "Power button is an EC input. Rails sequenced memory → chipset → "
                "CPU VRs; fan blip is a documented spin-up self-test."
            ),
        ),
        active=["ec", "cpu", "fan-left", "fan-right"],
        system_w=rails_w,
        charge_w=c_w,
        charge_stage=c_stage,
        cpu_w=8.0,
        fan_pct=100.0,
    )
    post_w = 48.0
    c_w, c_stage = topup(post_w)
    bios_adapter_field = (
        f"{adapter.watts:g} W" if recognized else "'Unknown'"
    )
    emit(
        phase="boot",
        stage_id="boot-post",
        dt_key="run",
        label="POST",
        description=L(
            novice=(
                "The BIOS runs its start-up self-test on the memory, the display "
                "path, and the storage. If any of it fails, the power light "
                "flashes a red-and-blue code — 2 then 3 means no memory, 3 then 5 "
                "means a power-rail failure — instead of booting. On success the "
                "Alienware logo appears with the prompt to press F2 for setup, "
                f"where the 'AC Adapter' field now reads {bios_adapter_field}."
            ),
            plain=(
                "BIOS runs its power-on self-test across memory, the display path, "
                "and storage. A failure here blinks a red and blue code on the "
                "power LED rather than booting — 2,3 means no memory, 3,5 means a "
                "power-rail failure. On success the Alienware logo appears with "
                "the F2 Setup prompt, and the 'AC Adapter' field there now reads "
                f"{bios_adapter_field}."
            ),
            standard=(
                "BIOS runs its power-on self-test: memory, display path, "
                "storage. If anything fails here, the power LED blinks a "
                "red/blue code (2,3 = no memory; 3,5 = power-rail failure) "
                "instead of booting. On success the Alienware logo appears "
                "with the F2 Setup prompt — where the 'AC Adapter' field now "
                f"reads {bios_adapter_field}."
            ),
            technical=(
                "POST: memory, display path, storage. Failure emits a red/blue "
                "blink code rather than booting — 2,3 for absent memory, 3,5 for a "
                "power-rail fault. On success the logo and F2 prompt appear, with "
                f"the 'AC Adapter' field reading {bios_adapter_field}."
            ),
            expert=(
                "POST over memory, display, storage; failure emits a blink code "
                f"(2,3 no memory; 3,5 rail fault). 'AC Adapter' reads "
                f"{bios_adapter_field}."
            ),
        ),
        active=["cpu", "dimm", "gpu", "ssd", "ec"],
        system_w=post_w,
        charge_w=c_w,
        charge_stage=c_stage,
        cpu_w=12.0,
        fan_pct=40.0,
        cycle_cost=2,
    )
    os_w = 55.0
    c_w, c_stage = topup(os_w)
    emit(
        phase="boot",
        stage_id="boot-os",
        dt_key="run",
        label="OS loads · AWCC restores profile",
        description=L(
            novice=(
                "The operating system loads from the solid-state drive, and the "
                "Alienware Command Center service restores the thermal mode that "
                f"was active ('{mode}'), the lighting, and any overclock settings. "
                "The fans settle onto that mode's curve. The machine is now "
                "running inside the power budget the embedded controller decided "
                "on back at the handshake — which is where this whole story "
                "started."
            ),
            plain=(
                "The operating system loads from the M.2 SSD, and the Alienware "
                "Command Center service restores the active thermal mode "
                f"('{mode}'), the lighting, and any overclock profile. The fans "
                "settle onto that mode's curve. What governs the machine from here "
                "is the power budget the EC fixed back at the handshake."
            ),
            standard=(
                "The OS loads from the M.2 SSD and the Alienware Command "
                "Center service restores the active thermal mode "
                f"('{mode}'), lighting, and any overclock profile. Fans settle "
                "onto that mode's curve. The machine is now governed by the "
                "power budget the EC set back at the handshake."
            ),
            technical=(
                "OS loads from the M.2 SSD; AWCC restores the active thermal mode "
                f"('{mode}'), lighting, and overclock profile, and fans settle "
                "onto that curve. Operation is bounded by the budget the EC fixed "
                "at the handshake."
            ),
            expert=(
                f"OS up from M.2; AWCC restores thermal mode ('{mode}'), lighting, "
                "overclock. Fans to that curve. Bounded by the EC's handshake "
                "budget."
            ),
        ),
        active=["cpu", "dimm", "ssd", "wlan"],
        system_w=os_w,
        charge_w=c_w,
        charge_stage=c_stage,
        cpu_w=15.0,
        fan_pct=FAN_BASE[mode] if mode == "fullSpeed" else 30.0,
    )

    # ---- load + steady ---------------------------------------------------
    cpu_full, gpu_full = full_demand(profile, adapter, scenario)
    rest_w = profile.idle_w  # display, RAM, SSD, WLAN, lighting

    def run_state(cpu_w: float, gpu_w: float) -> dict:
        """Balance one running state against the AC budget.

        Within budget → leftover headroom keeps charging the pack.
        Over budget with charge in the pack → hybrid power: the battery
        supplements the adapter (batteryW > 0, pct falls).
        Over budget below the hybrid floor → the EC throttles CPU/GPU to
        fit the adapter instead, protecting the pack.
        """
        nonlocal pct
        system = rest_w + cpu_w + gpu_w
        battery_w = 0.0
        hybrid = False
        if system > budget:
            if pct > HYBRID_FLOOR_PCT:
                battery_w = system - budget
                hybrid = True
                pct = max(
                    pct
                    + moved(
                        -(battery_w * PCT_PER_W_HYBRID),
                        battery_w=battery_w,
                        key="run-hybrid",
                    ),
                    0.0,
                )
                charge_w, c_stage = 0.0, "idle"
            else:
                scale = max(0.0, (budget - rest_w)) / (cpu_w + gpu_w)
                cpu_w *= scale
                gpu_w *= scale
                system = rest_w + cpu_w + gpu_w
                charge_w, c_stage = 0.0, "idle"
        else:
            charge_w, c_stage = topup(system)
        full_scale = profile.cpu_max_w + profile.gpu_tgp_w + rest_w
        fan = (
            100.0
            if mode == "fullSpeed"
            else FAN_BASE[mode] + 55.0 * system / full_scale
        )
        return dict(
            system_w=system,
            cpu_w=cpu_w,
            gpu_w=gpu_w,
            battery_w=battery_w,
            charge_w=charge_w,
            charge_stage=c_stage,
            hybrid=hybrid,
            fan_pct=fan,
            dt_key="run-hybrid" if hybrid else "run",
        )

    load_regions = ["cpu", "gpu", "vram", "heatpipes", "fan-left", "fan-right"]
    if scenario.workload == "idle":
        ramp_desc = (
            "Desktop idle: single-digit CPU watts, GPU parked. Nearly all "
            "of the adapter's budget is free"
            + (
                ", so any remaining charge deficit is being made up in the "
                "background."
                if recognized
                else ", but the adapter is still 'Unknown', so charging "
                "stays disabled regardless."
            )
        )
        ramp_novice = (
            "The laptop sits at the desktop doing very little: the "
            "processor draws only a few watts and the graphics chip is "
            "resting."
            + (
                " Almost all of the adapter's power is spare, so if the "
                "battery still needs topping up, that happens quietly in "
                "the background."
                if recognized
                else " The adapter is still 'Unknown', so battery charging "
                "stays switched off even with this much power to spare."
            )
        )
    else:
        ramp_desc = (
            "The workload starts and clocks ramp. CPU and GPU climb toward "
            f"the limits the '{mode}' thermal mode allows"
            + (
                " — which the 'Unknown' adapter has pinned to a fraction "
                "of the silicon's capability."
                if not recognized
                else "; the fans follow the heat up their curve."
            )
        )
        ramp_novice = (
            "The program starts, and the processor and graphics chip speed "
            "up. The faster they run, the more power they draw and the more "
            "heat they make. "
            + (
                f"The '{mode}' cooling setting would let them climb a long "
                "way, but the 'Unknown' adapter has already set a much "
                "lower ceiling: about "
                f"{THROTTLED_CPU_W + THROTTLED_GPU_W:g} watts between them, "
                "a fraction of what these chips can use. Watch the CPU and "
                "GPU watt readouts stop well short of their usual figures."
                if not recognized
                else f"They climb toward the limits the '{mode}' cooling "
                "setting allows, and the fans spin faster as the heat rises."
            )
        )
    ramp = run_state(cpu_full * 0.5, gpu_full * 0.5)
    emit(
        phase="load",
        stage_id="s8-load-ramp",
        label="Workload ramps",
        description=L(standard=ramp_desc, novice=ramp_novice),
        active=load_regions,
        **ramp,
    )

    peak = run_state(cpu_full, gpu_full)
    if peak["hybrid"]:
        peak_stage, peak_label = "s9-hybrid", "Hybrid power — battery supplements"
        per_hour, minutes = hybrid_clock(
            profile, round(peak["battery_w"], 1), round(pct, 1), eta_d
        )
        left = (
            "the pack is already at the 20% floor"
            if minutes == 0
            else f"at that rate the pack goes from {pct:.0f}% to the 20% floor "
            f"in {duration_text(minutes)}"
        )
        load_note, load_note_novice = {
            "fullLoad": (
                " That is with CPU and GPU both at their limits, a synthetic "
                "load; games sit lower.",
                " This is a stress test that runs both chips flat out. "
                "Ordinary games ask for less.",
            ),
            "gaming": (
                " The twin's gaming load holds the GPU at its limit and the "
                "CPU at part of its own.",
                " The game here keeps the graphics chip flat out and the "
                "processor partly busy.",
            ),
        }.get(scenario.workload, ("", ""))
        peak_desc = (
            f"Combined demand ({peak['system_w']:.0f} W) exceeds the "
            f"{budget:.0f} W adapter, so instead of throttling, the "
            "battery discharges in parallel with the wall, by design. The "
            f"pack is giving {peak['battery_w']:.0f} W, which on a "
            f"{profile.battery.wh:g} Wh pack is about {whole(per_hour)}% an "
            f"hour: {left}.{load_note} At 20% hybrid power disables and the "
            "system throttles to protect the pack. Dell's support article on "
            "hybrid power, written for older Alienware models, speaks of up "
            "to 5% an hour; the rate here comes from this run's own watts."
        )
        peak_novice = (
            f"Everything running together asks for {peak['system_w']:.0f} "
            f"watts, more than the {budget:.0f} watts the adapter can give. "
            "Rather than slow the chips down, the laptop lets the battery "
            "supply the difference alongside the wall socket. Dell calls "
            "this hybrid power, and it is intended behaviour. The battery "
            f"is giving {peak['battery_w']:.0f} watts, which is about "
            f"{whole(per_hour)}% of its charge every hour: "
            + (
                "it is already down at 20%."
                if minutes == 0
                else f"from {pct:.0f}% it would reach 20% in "
                f"{duration_text(minutes)}."
            )
            + load_note_novice
            + " At 20% the laptop stops doing this and slows the chips down "
            "instead, to protect the battery. Dell's help article about "
            "older Alienware laptops mentions up to 5% an hour; the figure "
            "here is worked out from this laptop's own watts."
        )
        peak_active = load_regions + ["battery", "charger"]
    else:
        peak_stage, peak_label = "s8-load-peak", "Peak load, within budget"
        peak_desc = (
            "Full demand for this thermal mode and workload — "
            f"{peak['cpu_w']:.0f} W CPU + {peak['gpu_w']:.0f} W GPU + "
            f"{rest_w:.0f} W platform — fits inside the adapter's "
            f"{budget:.0f} W budget"
            + (
                ", so the battery never has to help and keeps charging "
                "with the leftover headroom."
                if peak["charge_w"] > 0
                else ". The battery sits untouched."
            )
            if recognized
            else "The 'Unknown' adapter caps hold CPU and GPU far below "
            "their silicon limits — the machine runs, but at a fraction "
            "of its performance, exactly as the KBs describe for an "
            "unidentified supply."
        )
        peak_novice = (
            "This is the most the laptop will ask for with this program and "
            f"cooling setting: {peak['cpu_w']:.0f} watts for the processor, "
            f"{peak['gpu_w']:.0f} watts for the graphics chip and "
            f"{rest_w:.0f} watts for everything else, such as the screen and "
            f"storage. That fits inside the adapter's {budget:.0f} watt "
            "budget"
            + (
                ", so the battery never has to help, and the power left "
                "over keeps charging it."
                if peak["charge_w"] > 0
                else ". The battery is left alone."
            )
            if recognized
            else "This is as hard as the laptop will work on an 'Unknown' "
            "adapter. The CPU and GPU watt readouts sit far below what "
            "those chips can use. The laptop runs, but at a fraction "
            "of its normal speed, and the battery still is not charging. "
            "Dell's own support articles describe exactly this behaviour "
            "for an adapter the laptop cannot identify."
        )
        peak_active = load_regions
    emit(
        phase="load",
        stage_id=peak_stage,
        label=peak_label,
        description=L(standard=peak_desc, novice=peak_novice),
        active=peak_active,
        cycle_cost=3,
        **peak,
    )

    if endurance_min is not None and peak["hybrid"]:
        # Count from the level the peak state shows, so the reader can redo the
        # arithmetic from the screen.
        pct = round(pct, 1)
        start_pct = pct
        pack_w = round(peak["battery_w"], 1)
        wh_to_floor = (start_pct - HYBRID_FLOOR_PCT) / 100.0 * profile.battery.wh
        floor_s = wh_to_floor * ETA_DISCHARGE / pack_w * 3600.0
        ideal_min = wh_to_floor / pack_w * 60.0
        held = {**peak, "dt_key": None}
        cell_w = pack_w / ETA_DISCHARGE
        at_s = 0.0
        for mark in endurance_min:
            if mark * 60.0 >= floor_s:
                break
            pct = start_pct + clock_delta_pct(
                profile.battery.wh, 0.0, pack_w, mark * 60.0
            )
            left = duration_text((floor_s - mark * 60.0) / 60.0)
            emit(
                phase="steady",
                stage_id=f"s10-hybrid-{mark:g}m",
                label=f"Hybrid power, {mark:g} minutes in",
                description=L(
                    standard=(
                        f"Full load held for {mark:g} minutes. The pack has "
                        f"supplied {pack_w:g} W the whole time and is at "
                        f"{pct:.1f}%. Each watt it delivers costs the cells "
                        f"about {cell_w / pack_w:.2f} W, on an estimated "
                        f"{ETA_DISCHARGE:.0%} discharge path, so the cells lose "
                        f"{cell_w:.1f} W. {left[0].upper()}{left[1:]} of hybrid "
                        "power is left before the 20% floor."
                    ),
                    novice=(
                        f"The laptop has now run flat out for {mark:g} minutes. "
                        f"The battery has been adding {pack_w:g} watts to what "
                        f"the adapter gives the whole time, and it is down to "
                        f"{pct:.1f}%. A little of the battery's energy is lost "
                        "as heat on the way out. The twin assumes about 5%, "
                        "which is an estimate and not a Dell figure. At this "
                        f"rate the battery reaches 20% in {left}, and the "
                        "laptop stops borrowing from it there."
                    ),
                ),
                active=load_regions + ["battery", "charger"],
                cycle_cost=2,
                dt_s=mark * 60.0 - at_s,
                **held,
            )
            at_s = mark * 60.0
        pct = HYBRID_FLOOR_PCT
        emit(
            phase="steady",
            stage_id="s10-hybrid-at-floor",
            label=f"Pack reaches 20% after {floor_s / 60.0:.0f} minutes",
            description=L(
                standard=(
                    f"The pack is at the 20% floor {floor_s / 60.0:.0f} minutes "
                    f"after hybrid power began at {start_pct:g}%. That stretch "
                    f"is {wh_to_floor:.1f} Wh of the pack's rated "
                    f"{profile.battery.wh:g} Wh, delivered at {pack_w:g} W "
                    f"through an estimated {ETA_DISCHARGE:.0%} discharge path. "
                    f"With no loss it would have taken {ideal_min:.0f} "
                    "minutes. A hot or aged pack holds less than its rating "
                    "and gets here sooner."
                ),
                novice=(
                    f"The battery is down to 20%, {floor_s / 60.0:.0f} minutes "
                    f"after it started helping at {start_pct:g}%. In that time "
                    f"it gave up {wh_to_floor:.1f} watt-hours of the "
                    f"{profile.battery.wh:g} it is rated to hold. The time "
                    "assumes about 5% is lost on the way out of the battery, "
                    "which is an estimate. With nothing lost it would be "
                    f"{ideal_min:.0f} minutes. A battery that is hot or a few "
                    "years old holds less and gets here sooner."
                ),
            ),
            active=load_regions + ["battery", "charger"],
            cycle_cost=3,
            dt_s=floor_s - at_s,
            **held,
        )
        floored = run_state(cpu_full, gpu_full)
        scale = (floored["cpu_w"] + floored["gpu_w"]) / (cpu_full + gpu_full)
        emit(
            phase="steady",
            stage_id="s11-hybrid-floor",
            label="Pack at 20%: the chips slow down",
            description=L(
                standard=(
                    "Hybrid power is off. The EC trims CPU and GPU by "
                    f"{1.0 - scale:.1%} so the {budget:.0f} W adapter carries "
                    f"everything: {cpu_full:.1f} to {floored['cpu_w']:.1f} W "
                    f"and {gpu_full:.1f} to {floored['gpu_w']:.1f} W, with "
                    f"{rest_w:g} W for the rest of the machine. The pack "
                    "neither drains nor charges. Real firmware may trim the "
                    "GPU before the pack gets this low."
                ),
                novice=(
                    "The laptop has stopped borrowing from the battery. To fit "
                    f"inside the {budget:.0f} watts the adapter can give, it "
                    f"slows both chips by {1.0 - scale:.1%}: the processor "
                    f"from {cpu_full:.1f} to {floored['cpu_w']:.1f} watts and "
                    f"the graphics chip from {gpu_full:.1f} to "
                    f"{floored['gpu_w']:.1f} watts. The other {rest_w:g} watts "
                    "run the screen, memory and storage. The battery now stays "
                    "at 20%. A real laptop may start slowing down sooner than "
                    "this."
                ),
            ),
            active=load_regions + ["battery", "charger"],
            cycle_cost=2,
            **floored,
        )
        return states

    steady = run_state(cpu_full, gpu_full)
    if steady["hybrid"]:
        per_hour, minutes = hybrid_clock(
            profile, round(steady["battery_w"], 1), round(pct, 1), eta_d
        )
        remaining = (
            "nothing is left above the 20% floor"
            if minutes == 0
            else f"{duration_text(minutes)} from {pct:.0f}% to the 20% floor"
        )
        steady_desc = (
            "Thermal and electrical equilibrium, with the battery still "
            "making up the difference between demand and the adapter: "
            f"{steady['battery_w']:.0f} W, about {whole(per_hour)}% of the pack "
            f"an hour, and {remaining}. For a long job the fix is adapter "
            "headroom or a lower thermal mode."
        )
        steady_novice = (
            "Heat and power have settled, with the battery still making up "
            "the gap between what the laptop wants and what the adapter can "
            f"give. It is giving {steady['battery_w']:.0f} watts, about "
            f"{whole(per_hour)}% of its charge every hour, so "
            + (
                "it has nothing left above 20%."
                if minutes == 0
                else f"it has {duration_text(minutes)} before it is down to "
                "20%."
            )
            + " For a long job, use a more powerful adapter or a gentler "
            "cooling setting."
        )
    elif not recognized:
        steady_desc = (
            "Steady state under the 'Unknown'-adapter caps: cool, quiet, "
            "and slow, with charging still disabled. The cure is a brick "
            "the EC can identify — swap the adapter or cable and the PSID "
            "handshake restores the full budget on the next plug-in."
        )
        steady_novice = (
            "The laptop has settled into running on the 'Unknown' adapter's "
            "low ceiling: cool, quiet and slow, with battery charging still "
            "switched off. No setting fixes this. The cure is an adapter "
            "the controller can identify: swap the brick or its cable, and "
            "the next time you plug in, the name-tag read succeeds and the "
            "full power budget comes back."
        )
    else:
        steady_desc = (
            "Thermal and electrical equilibrium: fans hold the "
            f"'{mode}' curve, silicon holds its power limits, and the "
            "adapter covers everything with margin. CPU package "
            "temperatures near 100 °C under load are expected on this "
            "class of machine — the thermal control circuit trims a few "
            "hundred MHz at the limit, by design."
        )
        steady_novice = (
            "Heat and power have settled: the fans hold the speed the "
            f"'{mode}' cooling setting calls for, the processor and "
            "graphics chip hold their power limits, and the adapter covers "
            "everything with room to spare. Processor temperatures close "
            "to 100 °C under load are normal for this kind of laptop. At "
            "that point the chip slows itself very slightly to stay safe, "
            "which is how it was designed to behave."
        )
    emit(
        phase="steady",
        stage_id="s10-steady",
        label="Steady state",
        description=L(standard=steady_desc, novice=steady_novice),
        active=load_regions + (["battery"] if steady["hybrid"] else []),
        cycle_cost=2,
        **steady,
    )

    # ---- the floor, if a session of this length would reach it -----------
    floor_in = states[-1].minutes_to_floor
    if session_min is not None and floor_in is not None and floor_in <= session_min:
        pct = min(pct, HYBRID_FLOOR_PCT)
        floored = run_state(cpu_full, gpu_full)
        # The step covers the whole wait for the floor.
        floored["dt_key"] = None
        after = (
            "With the pack already at the floor"
            if floor_in == 0
            else f"After {duration_text(floor_in)} more at this load"
        )
        emit(
            phase="steady",
            stage_id="s11-hybrid-floor",
            label="Pack at 20%: the chips slow down",
            description=L(
                standard=(
                    f"{after}, the pack is at {pct:.0f}% and hybrid power is "
                    "off. The EC cuts CPU and GPU to what the "
                    f"{budget:.0f} W adapter can carry: {floored['cpu_w']:.0f} "
                    f"W and {floored['gpu_w']:.0f} W. The pack neither drains "
                    "nor charges. The time assumes a constant draw; real "
                    "firmware may trim the GPU earlier."
                ),
                novice=(
                    f"{after}, the battery is down to {pct:.0f}% and the "
                    "laptop stops borrowing from it. It slows the processor "
                    f"to {floored['cpu_w']:.0f} watts and the graphics chip "
                    f"to {floored['gpu_w']:.0f} watts, so that the "
                    f"{budget:.0f} watt adapter can cover everything by "
                    "itself. The battery now stays where it is. The timing is "
                    "an estimate; a real laptop may start slowing down sooner."
                ),
            ),
            active=load_regions + ["battery", "charger"],
            cycle_cost=2,
            dt_s=floor_in * 60.0,
            **floored,
        )

    return states


def analyze(
    profile: LaptopProfile,
    adapter: AdapterOption,
    scenario: Scenario,
    trace: list[PowerState],
) -> Summary:
    """Summary read-out computed from the trace, not recomputed physics."""
    peak_system_w = max(s.system_w for s in trace)
    peak_hybrid_w = max((s.battery_w for s in trace if s.hybrid), default=0.0)
    hybrid_used = any(s.hybrid for s in trace)
    if not adapter.recognized:
        regime = "throttled"
    elif hybrid_used:
        regime = "adapter-limited"
    else:
        regime = "within-budget"

    minutes_to_80 = None
    start = scenario.start_battery_pct
    if adapter.recognized and start < 80.0 and any(s.charge_w > 0 for s in trace):
        cc_w = _cc_rate(profile, adapter, scenario.charge_rule)
        if cc_w > 0:
            pct_per_min = cc_w / profile.battery.wh * 100.0 / 60.0
            minutes_to_80 = round((80.0 - start) / pct_per_min, 1)

    last_hybrid = next((s for s in reversed(trace) if s.hybrid), None)

    notes: list[str] = []
    if adapter.recognized:
        notes.append(
            f"Adapter identified over "
            f"{'the PSID center pin' if adapter.connector == 'barrel' else 'USB-PD negotiation'}"
            f" as a {adapter.watts:g} W supply."
        )
    else:
        notes.append(
            "Adapter reported as 'Unknown' (PSID unreadable): charging "
            "disabled, CPU/GPU power limits capped."
        )
    if hybrid_used:
        notes.append(
            f"Hybrid power engaged: battery supplemented up to "
            f"{peak_hybrid_w:.0f} W beyond the adapter. "
            + (
                "The pack is at the 20% floor."
                if last_hybrid.minutes_to_floor == 0
                else f"At the last hybrid step the pack loses about {whole(last_hybrid.drain_pct_per_hour)}% "
                "an hour while plugged in, "
                f"{duration_text(last_hybrid.minutes_to_floor)} from the 20% floor."
            )
        )
    elif adapter.recognized and peak_system_w < adapter.watts:
        notes.append(
            f"Peak system draw {peak_system_w:.0f} W stayed inside the "
            f"{adapter.watts:g} W budget with "
            f"{adapter.watts - peak_system_w:.0f} W of headroom."
        )
    if minutes_to_80 is not None and profile.battery.express_charge:
        notes.append(
            f"ExpressCharge estimate: ~{minutes_to_80:.0f} min from "
            f"{start:g}% to 80% (illustrative)."
        )
    if scenario.charge_rule == "shared" and minutes_to_80 is not None:
        share = 0.8 if profile.battery.express_charge else 0.5
        notes.append(
            f"Shared charge rule: the bulk charge asks for {share:g} of the "
            f"pack's {profile.battery.wh:g} Wh per hour, not a fixed "
            f"{CC_EXPRESS_W if profile.battery.express_charge else CC_STANDARD_W:g} W."
        )

    return Summary(
        adapter_w=adapter.watts,
        peak_system_w=peak_system_w,
        peak_hybrid_w=peak_hybrid_w,
        hybrid_used=hybrid_used,
        end_battery_pct=trace[-1].battery_pct,
        regime=regime,
        minutes_to_80_pct=minutes_to_80,
        drain_pct_per_hour=last_hybrid.drain_pct_per_hour if last_hybrid else None,
        minutes_to_floor=last_hybrid.minutes_to_floor if last_hybrid else None,
        notes=notes,
    )
