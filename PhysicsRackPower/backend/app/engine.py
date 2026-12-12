"""Pure physics engine for the rack PDU & UPS simulator.

``simulate(scenario)`` returns the deterministic timestepped trace of a
rack's power layer: loads on three phase feeds behind per-phase breakers,
all fed by one rack UPS whose battery has honestly aged. Same purity rule
as every twin in this repo: no FastAPI, no IO, no timers, no randomness —
the frontend owns the playback clock, and each ``SimState`` is plain data.

Identities that hold by construction and are asserted in the tests, in
the house style of the Alienware energy identity and the IR7000 heat
balance:

* **Power conservation, every tick**: the live outlet watts sum exactly
  to the per-phase watts, which sum exactly to the PDU input. On utility,
  wall draw = PDU input ÷ pass-through efficiency (+ charger); on
  battery, battery output × inverter efficiency = PDU input.
* **The runtime gap is arithmetic, not drama**: the front panel predicts
  runtime from the battery's *nameplate* watt-hours until a self-test has
  measured the truth; the engine discharges the *faded* watt-hours. The
  ratio between the two runtimes is exactly the capacity fraction the
  fade model computed — the classic outage post-mortem, simulated.

The model is simplified and legible on purpose: a linear fade rate with
an exponential temperature multiplier, an I²t breaker curve, one lumped
load per slot. Correct relationships and orders of magnitude, not an
electrical-engineering tool.
"""

from __future__ import annotations

from twinkit import breaker as brk
from twinkit import harmonics as hx

from . import battery as bat
from .constants import CONSTANTS
from .constants import value as C
from .models import (
    GeneratorConfig,
    LogEntry,
    Phase,
    RackConfig,
    Scenario,
    SimState,
    Summary,
)

DT = 1.0  # sim timestep, seconds — fixed; playback pacing is the frontend's

PHASES: tuple[Phase, ...] = ("A", "B", "C")

RUNTIME_CAP_MIN = 9999.0


def battery_capacity_fraction(cfg: RackConfig, room_temp_c: float) -> float:
    """The fade model: a linear per-year loss whose clock runs faster in a
    hot room. VRLA ages twice as fast per +10 °C above 25 °C; lithium is
    markedly gentler. Floored — a battery below the floor would fail its
    self-test outright."""
    if cfg.ups_chemistry == "vrla":
        rate = C("vrla_fade_per_year")
        doubling = C("vrla_temp_doubling_c")
    else:
        rate = C("lithium_fade_per_year")
        doubling = C("lithium_temp_doubling_c")
    accel = 2.0 ** ((room_temp_c - C("reference_temp_c")) / doubling)
    equivalent_years = cfg.ups_age_years * accel
    return max(C("battery_capacity_floor"), 1.0 - rate * equivalent_years)


def neutral_current(i_a: float, i_b: float, i_c: float) -> float:
    """Fundamental-frequency current in the shared neutral of a wye feed, in
    the same unit as the three phase currents.

    The three phase currents are phasors 120 degrees apart. Every load has
    the same power factor in this model, so each current lags its own voltage
    by the same angle; that common rotation does not change the length of the
    sum, and the angles can be taken as 0, -120 and +120 degrees:

        I_N = |I_A + I_B e^(-j120) + I_C e^(+j120)|
            = sqrt(I_A^2 + I_B^2 + I_C^2 - I_A I_B - I_B I_C - I_C I_A)

    Evaluated as sqrt(((I_A-I_B)^2 + (I_B-I_C)^2 + (I_C-I_A)^2) / 2), which
    is the same polynomial. Written that way the radicand is a sum of squares,
    so it cannot go negative from rounding and three equal currents give
    exactly zero. Derivation and limits: README, "Neutral current".
    """
    d_ab = i_a - i_b
    d_bc = i_b - i_c
    d_ca = i_c - i_a
    return (0.5 * (d_ab * d_ab + d_bc * d_bc + d_ca * d_ca)) ** 0.5


def _plain(name: str) -> float:
    """A constant as a bare number, for the dimensionless harmonic profile and
    the breaker's time constants (the twinkit modules take plain numbers)."""
    return CONSTANTS[name].value


def harmonic_profile(mode: str) -> tuple[dict[int, float], float, bool]:
    """DCI-088. The phases' current spectrum as ratios to the fundamental, the
    displacement factor cos phi_1, and whether the profile's distortion is more
    than the twin's power factor allows.

    The twin keeps every phase's RMS current at watts / (V x PF), so the
    breakers see what they always saw: cos phi_1 = PF x sqrt(1 + THD^2). A
    profile whose THD needs cos phi_1 above 1 conflicts with PF; it is drawn at
    cos phi_1 = 1 and the conflict is reported."""
    shape = hx.class_d_shape(_plain("phase_voltage_v"), 1.0)
    pf = _plain("power_factor")
    if mode == "pf-consistent":
        shape = hx.scaled(shape, hx.scale_for_pf(shape, pf))
    cos1 = pf * (1.0 + hx.thd(shape) ** 2) ** 0.5
    conflict = cos1 > 1.0 + 1e-12
    return shape, min(1.0, cos1), conflict


def make_breaker() -> brk.Breaker:
    """DCI-113: the two-body release with this twin's constants."""
    return brk.Breaker(
        fast_share=_plain("breaker_fast_share"),
        tau_fast_s=_plain("breaker_tau_fast_s"),
        tau_slow_s=_plain("breaker_tau_slow_s"),
        ultimate=_plain("breaker_ultimate_multiple"),
        magnetic=_plain("breaker_magnetic_multiple"),
    )


def make_cell(cfg: RackConfig, capacity_fraction: float) -> bat.Cell:
    """DCI-093: one cell of the UPS string. Total charge is the nameplate's
    Ah at 2 V a cell, faded; resistance is r_spec / Ah, raised as the pack
    loses capacity."""
    q_nameplate = cfg.ups_nameplate_wh / (C("cell_nominal_v") * C("cells_per_string"))
    r = C("r_spec_ohm_ah") / q_nameplate * (
        1.0 + C("r_aging_slope") * (1.0 - capacity_fraction))
    return bat.Cell(
        q_ah=q_nameplate * capacity_fraction,
        c=C("kibam_c"), k_per_h=C("kibam_k_per_h"),
        e_full=C("ocv_full_v"), e_empty=C("ocv_empty_v"),
        v_cut=C("end_voltage_v"), r_ohm=r,
    )


def generator_plan(gen: GeneratorConfig) -> tuple[float | None, float]:
    """DCI-093: seconds after the utility fails at which the generator is
    ready (None: it locks out), and the seconds at which that is known. A
    first attempt that succeeds is ready after ``start_s``; each failed one
    cranks ``crank_s`` and rests ``rest_s``; a later attempt that succeeds is
    ready at the end of its crank."""
    cycle = gen.crank_s + gen.rest_s
    f = gen.fails_first_attempts
    if f >= gen.attempts:
        return None, gen.attempts * gen.crank_s + (gen.attempts - 1) * gen.rest_s
    ready = gen.start_s if f == 0 else f * cycle + gen.crank_s
    return ready, ready


def generator_demand_s(gen: GeneratorConfig) -> float | None:
    """Seconds of full load the battery must carry: until the generator is
    ready, through the transfer switch, and half the walk-in (the input ramps
    linearly, so the battery carries half the load on average)."""
    ready, _ = generator_plan(gen)
    if ready is None:
        return None
    return ready + gen.ats_transfer_s + gen.walk_in_s / 2.0


def _generator_state(gen: GeneratorConfig, since_s: float) -> tuple[str, float]:
    """(state, share of the load the generator carries) ``since_s`` after the
    utility failed."""
    ready, known = generator_plan(gen)
    if ready is None:
        if since_s >= known:
            return "locked out", 0.0
        ready = known
    if since_s < ready:
        k = since_s % (gen.crank_s + gen.rest_s)
        first = since_s < gen.crank_s and gen.fails_first_attempts == 0
        return ("cranking" if first or k < gen.crank_s else "resting"), 0.0
    t_ats = ready + gen.ats_transfer_s
    if since_s < t_ats:
        return "running", 0.0
    if gen.walk_in_s > 0 and since_s < t_ats + gen.walk_in_s:
        return "transferred", (since_s - t_ats) / gen.walk_in_s
    return "transferred", 1.0


def _runtime_min(available_wh: float, load_w: float) -> float:
    if load_w <= 0.5:
        return RUNTIME_CAP_MIN
    return min(RUNTIME_CAP_MIN, available_wh * C("inverter_efficiency") / load_w * 60.0)


def simulate(scenario: Scenario) -> tuple[list[SimState], list[LogEntry], Summary]:
    cfg = scenario.config
    env = scenario.environment
    events = sorted(scenario.events, key=lambda e: e.at_s)

    volts = C("phase_voltage_v")
    pf = C("power_factor")
    rating_amps = float(cfg.breaker_amps)
    inverter_eff = C("inverter_efficiency")
    pass_eff = C("ups_pass_efficiency")

    # Battery truth vs battery belief.
    capacity_fraction = battery_capacity_fraction(cfg, env.room_temp_c)
    effective_wh = cfg.ups_nameplate_wh * capacity_fraction
    remaining_wh = effective_wh * cfg.start_charge_pct / 100.0

    # DCI-088 / 093 / 113: the opt-in physics. Each is None when off, and
    # every line below that reads it is skipped, so the default trace is the
    # trace this engine always produced.
    harm = harmonic_profile(cfg.harmonics) if cfg.harmonics != "off" else None
    breaker = make_breaker() if cfg.breaker_model == "thermal" else None
    theta: dict[Phase, tuple[float, float]] = {}
    window: dict[Phase, list[float]] = {p: [] for p in PHASES}
    first_trip: int | None = None
    worst_theta = 0.0
    over_mean: set[Phase] = set()
    over_rms: set[Phase] = set()
    # Lithium has no fitted KiBaM constants (DCI-093 forbids reusing lead's),
    # so a lithium pack keeps the linear model and the validation says so.
    kibam = cfg.battery_model == "kibam" and cfg.ups_chemistry == "vrla"
    cell = make_cell(cfg, capacity_fraction) if kibam else None
    cells = C("cells_per_string")
    well = bat.full(cell, cfg.start_charge_pct / 100.0) if cell else None
    end_reason = ""
    fwd_cache: tuple | None = None
    runtime_linear_at_fail: float | None = None
    runtime_kibam_at_fail: float | None = None
    gen = cfg.generator

    # Mutable machine state.
    phase_of: list[Phase] = [ld.phase for ld in cfg.loads]
    watts_of: list[float] = [float(ld.power_w) for ld in cfg.loads]
    utility_on = True
    rack_powered = True
    self_tested = False
    tripped: set[Phase] = set()
    trip_heat: dict[Phase, float] = {p: 0.0 for p in PHASES}
    dark_reason = ""

    trace: list[SimState] = []
    log: list[LogEntry] = []
    ei = 0
    peak_input = 0.0
    worst_imbalance = 0.0
    predicted_at_failure = 0.0
    fail_started_at: int | None = None
    battery_seconds = 0.0

    steps = int(scenario.duration_s / DT)
    for step in range(steps + 1):
        t = int(step * DT)

        # Apply due events.
        while ei < len(events) and events[ei].at_s <= t:
            ev = events[ei]
            ei += 1
            if ev.action == "utility-fail" and utility_on:
                utility_on = False
                if fail_started_at is None:
                    fail_started_at = t
                log.append(LogEntry(
                    t=t, severity="critical",
                    message="Utility power lost — UPS on battery",
                ))
            elif ev.action == "utility-restore" and not utility_on:
                utility_on = True
                if not rack_powered and dark_reason == "battery exhausted":
                    rack_powered = True
                    log.append(LogEntry(
                        t=t, severity="info",
                        message="Utility restored — rack repowered from mains",
                    ))
                else:
                    log.append(LogEntry(
                        t=t, severity="info",
                        message="Utility restored — UPS back on pass-through",
                    ))
            elif ev.action == "move-load" and ev.index is not None and ev.phase:
                if 0 <= ev.index < len(phase_of) and phase_of[ev.index] != ev.phase:
                    old = phase_of[ev.index]
                    phase_of[ev.index] = ev.phase
                    log.append(LogEntry(
                        t=t, severity="info",
                        message=(
                            f"{cfg.loads[ev.index].label} moved from phase "
                            f"{old} to phase {ev.phase}"
                        ),
                    ))
            elif ev.action == "set-load" and ev.index is not None and ev.value is not None:
                if 0 <= ev.index < len(watts_of):
                    watts_of[ev.index] = max(0.0, float(ev.value))
                    log.append(LogEntry(
                        t=t, severity="info",
                        message=(
                            f"{cfg.loads[ev.index].label} load set to "
                            f"{ev.value:g} W"
                        ),
                    ))
            elif ev.action == "self-test" and utility_on and rack_powered:
                self_tested = True
                # A brief transfer to battery costs a sliver of charge.
                live_now = sum(
                    w for w, p in zip(watts_of, phase_of) if p not in tripped
                )
                if well is not None:
                    well, _, _, _ = bat.tick(
                        cell, well, live_now / (inverter_eff * cells),
                        C("self_test_seconds"))
                    remaining_wh = effective_wh * (well.y1 + well.y2) / cell.q_ah
                else:
                    remaining_wh = max(
                        0.0,
                        remaining_wh
                        - (live_now / inverter_eff) * C("self_test_seconds") / 3600.0,
                    )
                pct = 100.0 * capacity_fraction
                severity = "warning" if capacity_fraction < 0.8 else "info"
                log.append(LogEntry(
                    t=t, severity=severity,
                    message=(
                        f"UPS self-test: battery holds {pct:.0f}% of "
                        "nameplate capacity — runtime prediction corrected"
                    ),
                ))

        # --- Live outlet watts ------------------------------------------
        live: list[float] = []
        for w, p in zip(watts_of, phase_of):
            if not rack_powered or p in tripped:
                live.append(0.0)
            else:
                live.append(w)

        phase_w = {
            p: sum(w for w, lp in zip(live, phase_of) if lp == p)
            for p in PHASES
        }
        pdu_input = sum(phase_w.values())

        # --- Breakers (thermal-magnetic, simplified I²t) -----------------
        for p in PHASES:
            if breaker is not None:
                # DCI-113: the two-body release, stepped exactly over the tick.
                amps_now = phase_w[p] / (volts * pf)
                x = amps_now / rating_amps
                if p not in theta:
                    pre = cfg.breaker_preload_pct
                    x0 = x if pre is None else pre / 100.0
                    theta[p] = brk.equilibrium(breaker, x0)
                if p in tripped:
                    theta[p] = brk.step(breaker, theta[p], 0.0, 1.0)
                    continue
                if amps_now >= C("breaker_magnetic_multiple") * rating_amps:
                    tripped.add(p)
                    first_trip = t if first_trip is None else first_trip
                    log.append(LogEntry(
                        t=t, severity="critical",
                        message=f"Phase {p} breaker tripped instantly "
                                f"({amps_now:.0f} A on a {rating_amps:.0f} A breaker)",
                    ))
                    continue
                theta[p] = brk.step(breaker, theta[p], x, 1.0)
                if theta[p][0] + theta[p][1] >= breaker.limit:
                    tripped.add(p)
                    first_trip = t if first_trip is None else first_trip
                    log.append(LogEntry(
                        t=t, severity="critical",
                        message=(
                            f"Phase {p} breaker tripped — its thermal release "
                            f"reached the line at {100 * x:.0f}% of rating; "
                            "every load on the phase is dark"
                        ),
                    ))
                continue
            if p in tripped:
                continue
            amps = phase_w[p] / (volts * pf)
            if amps >= C("breaker_magnetic_multiple") * rating_amps:
                tripped.add(p)
                log.append(LogEntry(
                    t=t, severity="critical",
                    message=f"Phase {p} breaker tripped instantly "
                            f"({amps:.0f} A on a {rating_amps:.0f} A breaker)",
                ))
            elif amps > rating_amps:
                overload = amps / rating_amps
                trip_heat[p] += (overload * overload - 1.0) * DT
                if trip_heat[p] >= C("breaker_i2t_threshold"):
                    tripped.add(p)
                    log.append(LogEntry(
                        t=t, severity="critical",
                        message=(
                            f"Phase {p} breaker tripped — sustained "
                            f"{100 * overload:.0f}% of rating; every load "
                            "on the phase is dark"
                        ),
                    ))
            else:
                trip_heat[p] = max(0.0, trip_heat[p] - DT)

        # Recompute after any trip this tick so the trace never shows
        # watts flowing through an open breaker.
        live = [
            0.0 if (not rack_powered or p in tripped) else w
            for w, p in zip(watts_of, phase_of)
        ]
        phase_w = {
            p: sum(w for w, lp in zip(live, phase_of) if lp == p)
            for p in PHASES
        }
        pdu_input = sum(phase_w.values())

        # --- UPS ----------------------------------------------------------
        gen_state: str | None = None
        gen_share = 0.0
        if gen is not None:
            if utility_on or fail_started_at is None:
                gen_state = "off"
            else:
                gen_state, gen_share = _generator_state(gen, t - fail_started_at)
        cell_v: float | None = None
        cell_i: float | None = None
        if well is not None:
            if fail_started_at is not None and runtime_kibam_at_fail is None \
                    and not utility_on and pdu_input > 0:
                runtime_linear_at_fail = _runtime_min(remaining_wh, pdu_input)
                fwd_s, _ = bat.runtime_forward(
                    cell, well, pdu_input / (inverter_eff * cells), DT)
                runtime_kibam_at_fail = fwd_s / 60.0
            supplied = utility_on or gen_share >= 1.0
            if supplied and not utility_on and not rack_powered \
                    and dark_reason == "battery exhausted" and gen_state == "transferred":
                rack_powered = True
                log.append(LogEntry(
                    t=t, severity="info",
                    message="Generator carrying the load — rack repowered",
                ))
            if supplied:
                # Mains or a fully walked-in generator: pass-through, and the
                # charger refills the available well up to its acceptance limit.
                on_battery = False
                battery_out = 0.0
                charge_draw = 0.0
                if rack_powered and well.y1 < cell.c * cell.q_ah * (1.0 - 1e-9):
                    charge_draw = C("charge_power_w")
                    i_chg = -charge_draw * C("charge_efficiency") / (cells * cell.e_full)
                    well = bat.kibam_step(cell, well, i_chg, DT)
                elif rack_powered:
                    well = bat.kibam_step(cell, well, 0.0, DT)
                ac_input = pdu_input / pass_eff + charge_draw
                inverter_loss = ac_input - charge_draw - pdu_input
                cell_v = bat.ocv(cell, well)
                cell_i = 0.0
            else:
                charge_draw = 0.0
                ac_input = gen_share * pdu_input / pass_eff
                battery_share = 1.0 - gen_share
                on_battery = rack_powered and pdu_input > 0
                if rack_powered and pdu_input > 0:
                    battery_out = battery_share * pdu_input / inverter_eff
                    well, cell_i, cell_v, end_reason = bat.tick(
                        cell, well, battery_out / cells, DT)
                    battery_seconds += DT
                    if end_reason:
                        rack_powered = False
                        on_battery = False
                        dark_reason = "battery exhausted"
                        why = {
                            "empty": "its available charge is spent",
                            "cutoff": f"cell voltage {cell_v:.2f} V fell below "
                                      f"the {cell.v_cut:.2f} V cutoff",
                            "collapse": "no current can deliver the load "
                                        "(above the pack's maximum power)",
                        }[end_reason]
                        log.append(LogEntry(
                            t=t, severity="critical",
                            message=f"Battery stopped — {why}; rack dark",
                        ))
                        battery_out = 0.0
                        ac_input = 0.0
                        live = [0.0] * len(live)
                        phase_w = {p: 0.0 for p in PHASES}
                        pdu_input = 0.0
                else:
                    battery_out = 0.0
                    if not rack_powered:
                        well = bat.kibam_step(cell, well, 0.0, DT)
                    cell_i = 0.0
                    cell_v = bat.ocv(cell, well)
                inverter_loss = battery_out + ac_input * pass_eff - pdu_input
            remaining_wh = effective_wh * (well.y1 + well.y2) / cell.q_ah
        elif utility_on:
            on_battery = False
            battery_out = 0.0
            charge_draw = 0.0
            if rack_powered and remaining_wh < effective_wh - 1e-9:
                charge_draw = C("charge_power_w")
                remaining_wh = min(
                    effective_wh,
                    remaining_wh + charge_draw * C("charge_efficiency") * DT / 3600.0,
                )
            ac_input = pdu_input / pass_eff + charge_draw
            inverter_loss = ac_input - charge_draw - pdu_input
        else:
            on_battery = rack_powered and pdu_input > 0
            charge_draw = 0.0
            ac_input = 0.0
            if rack_powered:
                battery_out = pdu_input / inverter_eff
                remaining_wh -= battery_out * DT / 3600.0
                if pdu_input > 0:
                    battery_seconds += DT
                if remaining_wh <= 0.0:
                    remaining_wh = 0.0
                    rack_powered = False
                    on_battery = False
                    battery_out = 0.0
                    dark_reason = "battery exhausted"
                    log.append(LogEntry(
                        t=t, severity="critical",
                        message="Battery exhausted — rack dark",
                    ))
                    live = [0.0] * len(live)
                    phase_w = {p: 0.0 for p in PHASES}
                    pdu_input = 0.0
            else:
                battery_out = 0.0
            inverter_loss = battery_out - pdu_input

        # --- Instruments ---------------------------------------------------
        amps = {p: phase_w[p] / (volts * pf) for p in PHASES}
        pcts = {p: 100.0 * amps[p] / rating_amps for p in PHASES}
        # From the unrounded phase amps, so the reported neutral is within
        # its own rounding (0.005 A) of the exact phasor sum.
        neutral = neutral_current(amps["A"], amps["B"], amps["C"])
        extra: dict = {}
        if harm is not None:
            shape, cos1, _conflict = harm
            i1 = {p: phase_w[p] / (volts * cos1) for p in PHASES}
            n1 = neutral_current(i1["A"], i1["B"], i1["C"])
            s1 = i1["A"] + i1["B"] + i1["C"]
            trip_sq = sum(r * r for h, r in shape.items() if h % 3 == 0)
            rest_sq = sum(r * r for h, r in shape.items() if h % 3 != 0)
            n_rms = (n1 * n1 * rest_sq + s1 * s1 * trip_sq) ** 0.5
            distortion = hx.thd(shape)
            ph_rms = max(i1.values()) * (1.0 + distortion ** 2) ** 0.5
            extra.update(
                neutral_rms_amps=round(n_rms, 3),
                neutral_fundamental_amps=round(n1, 3),
                neutral_triplen_amps=round(s1 * trip_sq ** 0.5, 3),
                thd_pct=round(100.0 * distortion, 1),
                displacement_pf=round(cos1, 4),
                true_pf=round(hx.true_pf(shape, cos1), 4),
                k_factor=round(hx.k_factor(shape), 2),
                neutral_vs_phase=round(n_rms / ph_rms, 4) if ph_rms > 0 else 0.0,
            )
        if breaker is not None:
            etas: dict[str, float | None] = {}
            means: dict[str, float] = {}
            rmss: dict[str, float] = {}
            for p in PHASES:
                window[p].append(amps[p])
                if len(window[p]) > 60:
                    window[p].pop(0)
                means[p] = sum(window[p]) / len(window[p])
                rmss[p] = (sum(a * a for a in window[p]) / len(window[p])) ** 0.5
                if len(window[p]) == 60 or step == steps:
                    line = C("breaker_continuous_fraction") * rating_amps
                    if means[p] > line:
                        over_mean.add(p)
                    if rmss[p] > line:
                        over_rms.add(p)
                eta = None if p in tripped else brk.trip_eta(
                    breaker, theta[p], amps[p] / rating_amps)
                etas[p] = None if eta is None else round(eta, 1)
            thetas = {p: (theta[p][0] + theta[p][1]) / breaker.limit for p in PHASES}
            worst_theta = max(worst_theta, max(thetas.values()))
            extra.update(
                breaker_theta={p: round(v, 4) for p, v in thetas.items()},
                trip_eta_s=etas,
                mean_amps_60s={p: round(v, 2) for p, v in means.items()},
                rms_amps_60s={p: round(v, 2) for p, v in rmss.items()},
            )
        avg = pdu_input / 3.0
        imbalance = (
            100.0 * max(abs(phase_w[p] - avg) for p in PHASES) / avg
            if avg > 0 else 0.0
        )
        believed_full_wh = (
            effective_wh if self_tested else float(cfg.ups_nameplate_wh)
        )
        charge_fraction = remaining_wh / effective_wh if effective_wh > 0 else 0.0
        predicted_min = _runtime_min(believed_full_wh * charge_fraction, pdu_input)
        if well is not None:
            # The forward run the front panel does not do: this state, this
            # load, the same 1 s steps the engine takes, cached along a
            # discharge (each tick is the run's next step).
            if pdu_input <= 0.5 or not rack_powered:
                actual_min = RUNTIME_CAP_MIN if rack_powered else 0.0
            else:
                p_cell = pdu_input / (inverter_eff * cells)
                key = (round(well.y1, 9), round(well.y2, 9), round(pdu_input, 6))
                if on_battery and fwd_cache is not None and fwd_cache[0] == "bat" \
                        and fwd_cache[1] == round(pdu_input, 6) and fwd_cache[2] == t - DT:
                    fwd_s = max(0.0, fwd_cache[3] - DT)
                elif not on_battery and fwd_cache is not None and fwd_cache[0] == key:
                    fwd_s = fwd_cache[3]
                else:
                    fwd_s, _ = bat.runtime_forward(
                        cell, well, p_cell, DT if on_battery else 10 * DT)
                fwd_cache = (("bat", round(pdu_input, 6), t, fwd_s) if on_battery
                             else (key, None, t, fwd_s))
                actual_min = min(RUNTIME_CAP_MIN, fwd_s / 60.0)
            extra.update(
                cell_voltage=round(cell_v, 3),
                battery_current_a=round(cell_i, 2),
                available_charge_pct=round(100.0 * well.y1 / cell.q_ah, 1),
                bound_charge_pct=round(100.0 * well.y2 / cell.q_ah, 1),
                max_power_w=round(bat.max_power_cell(cell, well) * cells * inverter_eff, 1),
            )
            if end_reason and not rack_powered and trace and trace[-1].rack_powered:
                extra["end_reason"] = end_reason
        else:
            actual_min = _runtime_min(remaining_wh, pdu_input)
        if gen_state is not None:
            extra["generator_state"] = gen_state

        if fail_started_at is not None and predicted_at_failure == 0.0:
            predicted_at_failure = predicted_min

        peak_input = max(peak_input, pdu_input)
        worst_imbalance = max(worst_imbalance, imbalance)

        region_watts = {
            **{f"load-{i + 1}": round(w, 1) for i, w in enumerate(live)},
            "pdu-a": round(phase_w["A"], 1),
            "pdu-b": round(phase_w["B"], 1),
            "pdu-c": round(phase_w["C"], 1),
            "ups": round(pdu_input, 1),
            "battery": round(battery_out, 1),
        }

        trace.append(SimState(
            t=t,
            utility_on=utility_on,
            on_battery=on_battery,
            rack_powered=rack_powered,
            phase_a_w=round(phase_w["A"], 1),
            phase_b_w=round(phase_w["B"], 1),
            phase_c_w=round(phase_w["C"], 1),
            phase_a_amps=round(amps["A"], 2),
            phase_b_amps=round(amps["B"], 2),
            phase_c_amps=round(amps["C"], 2),
            phase_a_pct=round(pcts["A"], 1),
            phase_b_pct=round(pcts["B"], 1),
            phase_c_pct=round(pcts["C"], 1),
            tripped_phases=sorted(tripped),
            imbalance_pct=round(imbalance, 1),
            neutral_amps=round(neutral, 2),
            pdu_input_w=round(pdu_input, 1),
            ac_input_w=round(ac_input, 1),
            battery_output_w=round(battery_out, 1),
            inverter_loss_w=round(inverter_loss, 1),
            charge_draw_w=round(charge_draw, 1),
            charge_pct=round(100.0 * charge_fraction, 1),
            battery_wh_remaining=round(remaining_wh, 1),
            predicted_runtime_min=round(predicted_min, 1),
            actual_runtime_min=round(actual_min, 1),
            self_tested=self_tested,
            region_watts=region_watts,
            **extra,
        ))

    summary = Summary(
        peak_input_w=round(peak_input, 1),
        worst_imbalance_pct=round(worst_imbalance, 1),
        battery_capacity_fraction=round(capacity_fraction, 3),
        predicted_runtime_min_at_failure=round(predicted_at_failure, 1),
        actual_runtime_min_survived=round(battery_seconds / 60.0, 1),
        tripped_phases=sorted(tripped),
        rack_went_dark=not trace[-1].rack_powered,
        dark_reason=dark_reason,
    )
    if well is not None:
        summary.runtime_linear_min = (
            None if runtime_linear_at_fail is None else round(runtime_linear_at_fail, 1))
        summary.runtime_kibam_min = (
            None if runtime_kibam_at_fail is None else round(runtime_kibam_at_fail, 2))
        demand = generator_demand_s(gen) if gen is not None else None
        # A generator that locks out has no demand to meet: the margin is
        # left out, and the trace shows the rack going dark.
        if demand is not None and runtime_kibam_at_fail is not None:
            summary.ride_through_margin_s = round(
                runtime_kibam_at_fail * 60.0 - demand, 1)
    if breaker is not None:
        summary.worst_breaker_theta = round(worst_theta, 4)
        summary.first_trip_s = first_trip
        summary.mean_over_continuous = sorted(over_mean)
        summary.rms_over_continuous = sorted(over_rms)
    return trace, log, summary
