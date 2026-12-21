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

TI-046, opt-in (``RackConfig.second_feed``): a second PDU with its own
breakers. A dual-corded load splits evenly between the two and moves whole to
the survivor; a single-corded load goes dark with its PDU. The UPS backs PDU A
only, so a utility failure also takes PDU B. Without the switch every load has
one path, to PDU A, and the trace is what it always was.
"""

from __future__ import annotations

from twinkit import breaker as brk
from twinkit import harmonics as hx

from . import battery as bat
from . import coordination as coord
from . import restart as rst
from .constants import CONSTANTS
from .constants import value as C
from .models import (
    Coordination,
    CoordinationDevice,
    Feed,
    FeedState,
    GeneratorConfig,
    LogEntry,
    Phase,
    RackConfig,
    Restart,
    RestartBreaker,
    RestartOutlet,
    Scenario,
    SimState,
    Summary,
)

DT = 1.0  # sim timestep, seconds — fixed; playback pacing is the frontend's

PHASES: tuple[Phase, ...] = ("A", "B", "C")

RUNTIME_CAP_MIN = 9999.0

FEEDS: tuple[Feed, ...] = ("A", "B")


def split_loads(
    cfg: RackConfig, watts: list[float], phases: list[Phase],
    energised: tuple[Feed, ...], tripped: set[tuple[Feed, Phase]],
) -> list[dict[Feed, float]]:
    """Each slot's watts on each PDU. A slot draws through every cord whose PDU
    is energised and whose breaker is closed, in equal shares (an assumption:
    two identical supplies with hot spare off). No live cord, no power."""
    out: list[dict[Feed, float]] = []
    for load, w, p in zip(cfg.loads, watts, phases):
        if not cfg.second_feed:
            cords: tuple[Feed, ...] = ("A",)
        else:
            cords = FEEDS if load.cords == 2 else (load.feed,)
        up = [f for f in cords if f in energised and (f, p) not in tripped]
        out.append({f: w / len(up) for f in up})
    return out


def failover_watts(
    cfg: RackConfig, watts: list[float], phases: list[Phase], feed: Feed,
) -> dict[Phase, float]:
    """What each phase of one PDU carries when it is the only PDU left: every
    dual-corded load in full, plus its own single-corded loads."""
    return {
        p: sum(
            w for load, w, q in zip(cfg.loads, watts, phases)
            if q == p and (load.cords == 2 or load.feed == feed)
        )
        for p in PHASES
    }


def normal_watts(
    cfg: RackConfig, watts: list[float], phases: list[Phase],
) -> dict[Feed, dict[Phase, float]]:
    """Each PDU's phase watts with every PDU healthy."""
    energised: tuple[Feed, ...] = FEEDS if cfg.second_feed else ("A",)
    shares = split_loads(cfg, watts, phases, energised, set())
    return {
        f: {p: sum(s.get(f, 0.0) for s, q in zip(shares, phases) if q == p)
            for p in PHASES}
        for f in energised
    }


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
    # TI-046: every breaker is a (PDU, phase) pair. One PDU unless second_feed.
    second = cfg.second_feed
    feeds: tuple[Feed, ...] = FEEDS if second else ("A",)
    keys = [(f, p) for f in feeds for p in PHASES]
    failed: set[Feed] = set()
    worst_failover = 0.0
    theta: dict[tuple[Feed, Phase], tuple[float, float]] = {}
    window: dict[tuple[Feed, Phase], list[float]] = {k: [] for k in keys}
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
    tripped: set[tuple[Feed, Phase]] = set()
    trip_heat: dict[tuple[Feed, Phase], float] = {k: 0.0 for k in keys}
    dark_reason = ""
    # DCI-389: nothing below runs without a feed breaker or a ``short`` event.
    # Plain numbers throughout: the fault loop is closed-form (coordination.py).
    branch_dev = coord.Device(cfg.branch_curve, float(cfg.breaker_amps))
    feed_dev = (
        coord.Device(cfg.feed_breaker.curve, float(cfg.feed_breaker.amps))
        if cfg.feed_breaker is not None else None
    )
    prospective_fault = coord.fault_current(
        _plain("phase_voltage_v"), cfg.source_ohm, cfg.whip_length_m, cfg.whip_mm2)
    feed_open: set[Feed] = set()
    fault_on: dict[tuple[Feed, Phase], float] = {}   # a short still being fed
    fault_new: set[tuple[Feed, Phase]] = set()       # arrived this tick
    last_fault: coord.Outcome | None = None
    last_fault_slot: int | None = None
    last_branch_trip: str | None = None

    # DCI-300: nothing below runs unless a load carries a power-on profile.
    # Plain numbers and whole steps (restart.py); only the boot multiplier
    # touches the watts.
    restart_on = bool(rst.starters(cfg))
    i_mag = _plain("breaker_magnetic_multiple") * float(cfg.breaker_amps)
    start_step: dict[int, int] = {}      # slot -> step its outlet switches on
    boot_end: dict[int, int] = {}        # slot -> first step back at steady draw
    delays_used: dict[int, float] = {}
    phases_at_restore: list[Phase] = [ld.phase for ld in cfg.loads]
    restored_at: int | None = None
    inrush_tripped: set[tuple[Feed, Phase]] = set()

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
                if second:
                    log.append(LogEntry(
                        t=t, severity="critical",
                        message="PDU B is not behind the UPS — it is dead "
                                "until the utility returns",
                    ))
            elif ev.action == "utility-restore" and not utility_on:
                utility_on = True
                if not rack_powered and dark_reason == "battery exhausted":
                    rack_powered = True
                    log.append(LogEntry(
                        t=t, severity="info",
                        message="Utility restored — rack repowered from mains",
                    ))
                    if restart_on:
                        # Every supply was dead, so every one charges again.
                        phases_at_restore = list(phase_of)
                        if cfg.restart_plan == "staggered":
                            delays_used = rst.plan(
                                cfg, phases_at_restore, i_mag,
                                _plain("restart_margin"), _plain("restart_gap_s"))
                        else:
                            delays_used = rst.own_delays(cfg)
                        restored_at = t
                        inrush_tripped = set()
                        start_step = {
                            i: step + int(round(d)) for i, d in delays_used.items()}
                        boot_end = {
                            i: start_step[i] + int(round(cfg.loads[i].power_on.boot_s))
                            for i in start_step
                        }
                        last = max(delays_used.values(), default=0.0)
                        log.append(LogEntry(
                            t=t, severity="info",
                            message=(
                                "Restart: outlets switch on in groups, the last "
                                f"{last:g} s after power returned"
                                if last > 0 else
                                "Restart: every outlet switches on together"
                            ),
                        ))
                else:
                    log.append(LogEntry(
                        t=t, severity="info",
                        message="Utility restored — UPS back on pass-through",
                    ))
            elif ev.action == "fail-feed" and second and ev.feed \
                    and ev.feed not in failed:
                failed.add(ev.feed)
                log.append(LogEntry(
                    t=t, severity="critical",
                    message=f"PDU {ev.feed} lost its supply — dual-corded "
                            "servers move to the other PDU; single-corded "
                            f"servers on PDU {ev.feed} are dark",
                ))
            elif ev.action == "restore-feed" and second and ev.feed in failed:
                failed.discard(ev.feed)
                log.append(LogEntry(
                    t=t, severity="info",
                    message=f"PDU {ev.feed} supply restored (a tripped "
                            "breaker stays tripped)",
                ))
            elif ev.action == "short" and ev.index is not None \
                    and 0 <= ev.index < len(cfg.loads):
                ld = cfg.loads[ev.index]
                f_short: Feed = "A"
                if second:
                    f_short = ev.feed or ("A" if ld.cords == 2 else ld.feed)
                k_short = (f_short, phase_of[ev.index])
                live_cord = (
                    rack_powered and f_short not in failed
                    and f_short not in feed_open and k_short not in tripped
                    and (f_short == "A" or utility_on)
                )
                if live_cord:
                    fault_on[k_short] = prospective_fault
                    fault_new.add(k_short)
                    last_fault_slot = ev.index
                    log.append(LogEntry(
                        t=t, severity="critical",
                        message=(
                            f"Short circuit on {ld.label}'s cord: about "
                            f"{prospective_fault:.0f} A through phase "
                            f"{k_short[1]} (estimate: {cfg.source_ohm:g} ohm "
                            f"source, {cfg.whip_length_m:g} m of "
                            f"{cfg.whip_mm2:g} mm2 copper)"
                        ),
                    ))
                else:
                    log.append(LogEntry(
                        t=t, severity="info",
                        message=f"Short on {ld.label}'s cord: the cord is "
                                "already dead, so no current flows",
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
                up_now: tuple[Feed, ...] = tuple(
                    f for f in feeds if f not in failed)
                live_now = sum(
                    s.get("A", 0.0) for s in split_loads(
                        cfg, watts_of, phase_of, up_now, tripped)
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

        gen_state: str | None = None
        gen_share = 0.0
        if gen is not None:
            if utility_on or fail_started_at is None:
                gen_state = "off"
            else:
                gen_state, gen_share = _generator_state(gen, t - fail_started_at)

        # --- Live outlet watts ------------------------------------------
        # PDU A hangs off the UPS; PDU B off the utility (or a generator that
        # has taken the whole load).
        on_mains = utility_on or (well is not None and gen_share >= 1.0)
        energised: tuple[Feed, ...] = tuple(
            f for f in feeds
            if f not in failed and f not in feed_open and rack_powered
            and (f == "A" or on_mains)
        )

        # DCI-300: an outlet not yet switched on draws nothing; a booting
        # server draws its boot multiple. ``now_w`` is ``watts_of`` itself
        # whenever no restart is in progress.
        now_w = watts_of
        if start_step:
            now_w = list(watts_of)
            for i, s0 in start_step.items():
                if step < s0:
                    now_w[i] = watts_of[i] * 0.0
                elif step < boot_end[i]:
                    now_w[i] = watts_of[i] * cfg.loads[i].power_on.boot_multiplier
            # The inrush check, at the instant each group is switched on: the
            # supplies' ceilings added, against the breaker's instant trip.
            due = [i for i, s0 in start_step.items() if s0 == step]
            for f in energised:
                for p in PHASES:
                    k_in = (f, p)
                    if k_in in tripped:
                        continue
                    grp = [i for i in due
                           if phase_of[i] == p and f in rst.cords_of(cfg, i)]
                    peak = rst.coincident_peak(cfg, grp)
                    if peak > i_mag:
                        tripped.add(k_in)
                        inrush_tripped.add(k_in)
                        if breaker is not None:
                            first_trip = t if first_trip is None else first_trip
                        where_in = f"PDU {f} phase {p}" if second else f"Phase {p}"
                        log.append(LogEntry(
                            t=t, severity="critical",
                            message=(
                                f"{where_in} breaker tripped instantly on the "
                                f"restore: {len(grp)} power supplies charging "
                                f"together can draw {peak:.0f} A, over its "
                                f"{i_mag:.0f} A instant trip"
                                + ("" if second else
                                   "; every load on the phase is dark")
                            ),
                        ))
            if all(step >= e for e in boot_end.values()):
                start_step = {}

        def draw() -> tuple[list[float], dict[Feed, dict[Phase, float]]]:
            shares = split_loads(cfg, now_w, phase_of, energised, tripped)
            per_feed = {
                f: {
                    p: sum(s.get(f, 0.0)
                           for s, lp in zip(shares, phase_of) if lp == p)
                    for p in PHASES
                }
                for f in feeds
            }
            return [sum(s.values()) for s in shares], per_feed

        live, feed_w = draw()

        # --- Breakers (thermal-magnetic, simplified I²t) -----------------
        for f, p in keys:
            k = (f, p)
            where = f"PDU {f} phase {p}" if second else f"Phase {p}"
            if k in fault_on:
                # DCI-389: a short on this branch. The magnetic releases answer
                # from their bands; a fault below the branch's band is left to
                # its thermal release, heated by the fault alone.
                i_f = fault_on[k]
                if k in fault_new:
                    fault_new.discard(k)
                    b_trip = coord.trip(branch_dev, i_f)
                    last_branch_trip = b_trip
                    last_fault = (
                        coord.outcome(branch_dev, feed_dev, i_f)
                        if feed_dev is not None else None
                    )
                    if last_fault is not None and last_fault.feed_opens:
                        feed_open.add(f)
                        lo_a, hi_a = coord.band_amps(feed_dev)
                        log.append(LogEntry(
                            t=t, severity="critical",
                            message=(
                                f"PDU {f} feed breaker ({feed_dev.name}) "
                                + ("is sure to trip" if last_fault.feed_trip == "sure"
                                   else "may trip" if last_fault.feed_trip == "may"
                                   else "cannot be relied on to wait")
                                + f" at {i_f:.0f} A (its band is {lo_a:.0f} to "
                                f"{hi_a:.0f} A)"
                                + (": the worse case is played, and it opens"
                                   if last_fault.worst_case else ": it opens")
                                + ". All three phases of the PDU are dark"
                            ),
                        ))
                    elif last_fault is not None:
                        log.append(LogEntry(
                            t=t, severity="info",
                            message=(
                                f"PDU {f} feed breaker ({feed_dev.name}) "
                                f"stays closed: {i_f:.0f} A is below its band, "
                                f"which starts at {last_fault.limit_amps:.0f} A"
                            ),
                        ))
                    if b_trip != "no":
                        tripped.add(k)
                        del fault_on[k]
                        if breaker is not None:
                            first_trip = t if first_trip is None else first_trip
                        log.append(LogEntry(
                            t=t, severity="critical",
                            message=(
                                f"{where} breaker ({branch_dev.name}) tripped "
                                f"instantly on the short ({i_f:.0f} A)"
                                + ("" if second else
                                   "; every load on the phase is dark")
                            ),
                        ))
                        if breaker is not None and k not in theta:
                            theta[k] = brk.equilibrium(breaker, 0.0)
                        continue
                if k in fault_on:
                    if f in feed_open:
                        del fault_on[k]      # the feed cleared it
                    else:
                        x_f = i_f / branch_dev.amps
                        trip_heat[k] += (x_f * x_f - 1.0) * DT
                        if trip_heat[k] >= C("breaker_i2t_threshold"):
                            tripped.add(k)
                            del fault_on[k]
                            if breaker is not None:
                                first_trip = t if first_trip is None else first_trip
                            log.append(LogEntry(
                                t=t, severity="critical",
                                message=(
                                    f"{where} breaker ({branch_dev.name}) "
                                    f"tripped on its thermal release: the "
                                    f"{i_f:.0f} A short is below its magnetic "
                                    "band"
                                ),
                            ))
                    if breaker is not None and k not in theta:
                        theta[k] = brk.equilibrium(breaker, 0.0)
                    if breaker is None or k in tripped or f in feed_open:
                        continue
            if breaker is not None:
                # DCI-113: the two-body release, stepped exactly over the tick.
                amps_now = feed_w[f][p] / (volts * pf)
                x = amps_now / rating_amps
                if k not in theta:
                    pre = cfg.breaker_preload_pct
                    x0 = x if pre is None else pre / 100.0
                    theta[k] = brk.equilibrium(breaker, x0)
                if k in tripped:
                    theta[k] = brk.step(breaker, theta[k], 0.0, 1.0)
                    continue
                if amps_now >= C("breaker_magnetic_multiple") * rating_amps:
                    tripped.add(k)
                    first_trip = t if first_trip is None else first_trip
                    log.append(LogEntry(
                        t=t, severity="critical",
                        message=f"{where} breaker tripped instantly "
                                f"({amps_now:.0f} A on a {rating_amps:.0f} A breaker)",
                    ))
                    continue
                theta[k] = brk.step(breaker, theta[k], x, 1.0)
                if theta[k][0] + theta[k][1] >= breaker.limit:
                    tripped.add(k)
                    first_trip = t if first_trip is None else first_trip
                    log.append(LogEntry(
                        t=t, severity="critical",
                        message=(
                            f"{where} breaker tripped — its thermal release "
                            f"reached the line at {100 * x:.0f}% of rating"
                            + ("" if second else
                               "; every load on the phase is dark")
                        ),
                    ))
                continue
            if k in tripped:
                continue
            amps = feed_w[f][p] / (volts * pf)
            if amps >= C("breaker_magnetic_multiple") * rating_amps:
                tripped.add(k)
                log.append(LogEntry(
                    t=t, severity="critical",
                    message=f"{where} breaker tripped instantly "
                            f"({amps:.0f} A on a {rating_amps:.0f} A breaker)",
                ))
            elif amps > rating_amps:
                overload = amps / rating_amps
                trip_heat[k] += (overload * overload - 1.0) * DT
                if trip_heat[k] >= C("breaker_i2t_threshold"):
                    tripped.add(k)
                    log.append(LogEntry(
                        t=t, severity="critical",
                        message=(
                            f"{where} breaker tripped — sustained "
                            f"{100 * overload:.0f}% of rating"
                            + ("" if second else
                               "; every load on the phase is dark")
                        ),
                    ))
            else:
                trip_heat[k] = max(0.0, trip_heat[k] - DT)

        # Recompute after any trip this tick so the trace never shows
        # watts flowing through an open breaker.
        if feed_open:
            energised = tuple(f for f in energised if f not in feed_open)
        live, feed_w = draw()
        # The UPS carries PDU A; PDU B is wall power that bypasses it.
        ups_w = sum(feed_w["A"].values())
        bypass_w = sum(feed_w["B"].values()) if second else 0.0

        # --- UPS ----------------------------------------------------------
        cell_v: float | None = None
        cell_i: float | None = None
        if well is not None:
            if fail_started_at is not None and runtime_kibam_at_fail is None \
                    and not utility_on and ups_w > 0:
                runtime_linear_at_fail = _runtime_min(remaining_wh, ups_w)
                fwd_s, _ = bat.runtime_forward(
                    cell, well, ups_w / (inverter_eff * cells), DT)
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
                ac_input = ups_w / pass_eff + charge_draw
                inverter_loss = ac_input - charge_draw - ups_w
                cell_v = bat.ocv(cell, well)
                cell_i = 0.0
            else:
                charge_draw = 0.0
                ac_input = gen_share * ups_w / pass_eff
                battery_share = 1.0 - gen_share
                on_battery = rack_powered and ups_w > 0
                if rack_powered and ups_w > 0:
                    battery_out = battery_share * ups_w / inverter_eff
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
                        feed_w = {f: {p: 0.0 for p in PHASES} for f in feeds}
                        ups_w = bypass_w = 0.0
                else:
                    battery_out = 0.0
                    if not rack_powered:
                        well = bat.kibam_step(cell, well, 0.0, DT)
                    cell_i = 0.0
                    cell_v = bat.ocv(cell, well)
                inverter_loss = battery_out + ac_input * pass_eff - ups_w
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
            ac_input = ups_w / pass_eff + charge_draw
            inverter_loss = ac_input - charge_draw - ups_w
        else:
            on_battery = rack_powered and ups_w > 0
            charge_draw = 0.0
            ac_input = 0.0
            if rack_powered:
                battery_out = ups_w / inverter_eff
                remaining_wh -= battery_out * DT / 3600.0
                if ups_w > 0:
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
                    feed_w = {f: {p: 0.0 for p in PHASES} for f in feeds}
                    ups_w = bypass_w = 0.0
            else:
                battery_out = 0.0
            inverter_loss = battery_out - ups_w

        # PDU B's watts come from the wall beside the UPS, not through it.
        ac_input += bypass_w
        pdu_input = ups_w + bypass_w

        # --- Instruments ---------------------------------------------------
        feed_amps = {
            f: {p: feed_w[f][p] / (volts * pf) for p in PHASES} for f in feeds
        }
        # From the unrounded phase amps, so the reported neutral is within
        # its own rounding (0.005 A) of the exact phasor sum.
        neutrals = {
            f: neutral_current(*(feed_amps[f][p] for p in PHASES)) for f in feeds
        }
        # The PDU with the larger neutral is the one the headline readouts
        # describe (with one PDU, that one).
        worst_feed = max(feeds, key=lambda f: neutrals[f])
        neutral = neutrals[worst_feed]
        phase_w = {p: sum(feed_w[f][p] for f in feeds) for p in PHASES}
        amps = {p: phase_w[p] / (volts * pf) for p in PHASES}
        pcts = {
            p: max(100.0 * feed_amps[f][p] / rating_amps for f in feeds)
            for p in PHASES
        }
        extra: dict = {}
        if last_fault_slot is not None:
            extra.update(
                fault_amps=round(prospective_fault, 1),
                fault_slot=last_fault_slot,
                branch_trip=last_branch_trip,
            )
            if last_fault is not None:
                extra.update(feed_trip=last_fault.feed_trip,
                             selective=last_fault.selective)
        if feed_dev is not None:
            extra["feed_open"] = sorted(feed_open)
        if harm is not None:
            shape, cos1, _conflict = harm
            i1 = {p: feed_w[worst_feed][p] / (volts * cos1) for p in PHASES}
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
            thetas: dict[str, float] = {}
            for p in PHASES:
                per: list[tuple[float, float, float, float | None]] = []
                for f in feeds:
                    k = (f, p)
                    window[k].append(feed_amps[f][p])
                    if len(window[k]) > 60:
                        window[k].pop(0)
                    mean = sum(window[k]) / len(window[k])
                    rms = (sum(a * a for a in window[k]) / len(window[k])) ** 0.5
                    if len(window[k]) == 60 or step == steps:
                        line = C("breaker_continuous_fraction") * rating_amps
                        if mean > line:
                            over_mean.add(p)
                        if rms > line:
                            over_rms.add(p)
                    eta = None if k in tripped else brk.trip_eta(
                        breaker, theta[k], feed_amps[f][p] / rating_amps)
                    per.append(((theta[k][0] + theta[k][1]) / breaker.limit,
                                mean, rms, eta))
                thetas[p] = max(x[0] for x in per)
                means[p] = max(x[1] for x in per)
                rmss[p] = max(x[2] for x in per)
                soonest = min((x[3] for x in per if x[3] is not None), default=None)
                etas[p] = None if soonest is None else round(soonest, 1)
            worst_theta = max(worst_theta, max(thetas.values()))
            extra.update(
                breaker_theta={p: round(v, 4) for p, v in thetas.items()},
                trip_eta_s=etas,
                mean_amps_60s={p: round(v, 2) for p, v in means.items()},
                rms_amps_60s={p: round(v, 2) for p, v in rmss.items()},
            )
        if second:
            states: dict[str, FeedState] = {}
            for f in feeds:
                alone = failover_watts(cfg, watts_of, phase_of, f)
                over: dict[str, float] = {}
                for p in PHASES:
                    closed = f in energised and rack_powered \
                        and (f, p) not in tripped
                    pct = 100.0 * alone[p] / (volts * pf) / rating_amps \
                        if closed else 0.0
                    over[p] = round(pct, 1)
                    worst_failover = max(worst_failover, pct)
                states[f] = FeedState(
                    energised=f in energised and rack_powered,
                    input_w=round(sum(feed_w[f].values()), 1),
                    phase_w={p: round(feed_w[f][p], 1) for p in PHASES},
                    phase_amps={p: round(feed_amps[f][p], 2) for p in PHASES},
                    phase_pct={
                        p: round(100.0 * feed_amps[f][p] / rating_amps, 1)
                        for p in PHASES
                    },
                    tripped_phases=sorted(p for g, p in tripped if g == f),
                    neutral_amps=round(neutrals[f], 2),
                    failover_pct=over,
                )
            extra["feeds"] = states
        avg = pdu_input / 3.0
        imbalance = (
            100.0 * max(abs(phase_w[p] - avg) for p in PHASES) / avg
            if avg > 0 else 0.0
        )
        believed_full_wh = (
            effective_wh if self_tested else float(cfg.ups_nameplate_wh)
        )
        charge_fraction = remaining_wh / effective_wh if effective_wh > 0 else 0.0
        predicted_min = _runtime_min(believed_full_wh * charge_fraction, ups_w)
        if well is not None:
            # The forward run the front panel does not do: this state, this
            # load, the same 1 s steps the engine takes, cached along a
            # discharge (each tick is the run's next step).
            if ups_w <= 0.5 or not rack_powered:
                actual_min = RUNTIME_CAP_MIN if rack_powered else 0.0
            else:
                p_cell = ups_w / (inverter_eff * cells)
                key = (round(well.y1, 9), round(well.y2, 9), round(ups_w, 6))
                if on_battery and fwd_cache is not None and fwd_cache[0] == "bat" \
                        and fwd_cache[1] == round(ups_w, 6) and fwd_cache[2] == t - DT:
                    fwd_s = max(0.0, fwd_cache[3] - DT)
                elif not on_battery and fwd_cache is not None and fwd_cache[0] == key:
                    fwd_s = fwd_cache[3]
                else:
                    fwd_s, _ = bat.runtime_forward(
                        cell, well, p_cell, DT if on_battery else 10 * DT)
                fwd_cache = (("bat", round(ups_w, 6), t, fwd_s) if on_battery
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
            actual_min = _runtime_min(remaining_wh, ups_w)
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
            "ups": round(ups_w, 1),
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
            tripped_phases=sorted({p for _, p in tripped}),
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
        tripped_phases=sorted({p for _, p in tripped}),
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
    if second:
        summary.worst_failover_pct = round(worst_failover, 1)
    if breaker is not None:
        summary.worst_breaker_theta = round(worst_theta, 4)
        summary.first_trip_s = first_trip
        summary.mean_over_continuous = sorted(over_mean)
        summary.rms_over_continuous = sorted(over_rms)
    if feed_dev is not None or last_fault_slot is not None:
        b_lo, b_hi = coord.band_amps(branch_dev)
        co = Coordination(
            branch=CoordinationDevice(
                name=branch_dev.name, curve=cfg.branch_curve,
                rating_amps=branch_dev.amps, may_amps=b_lo, sure_amps=b_hi),
            source_ohm=cfg.source_ohm,
            cable_ohm=round(coord.cable_ohm(cfg.whip_length_m, cfg.whip_mm2), 5),
            prospective_fault_amps=round(prospective_fault, 1),
            shorted=last_fault_slot is not None,
        )
        if feed_dev is not None:
            f_lo, f_hi = coord.band_amps(feed_dev)
            co.feed = CoordinationDevice(
                name=feed_dev.name, curve=cfg.feed_breaker.curve,
                rating_amps=feed_dev.amps, may_amps=f_lo, sure_amps=f_hi)
            co.limit_amps = coord.selectivity_limit(feed_dev)
            co.limit_loop_ohm = round(coord.source_ohm_for_limit(
                _plain("phase_voltage_v"), feed_dev), 4)
        if last_fault_slot is not None:
            co.fault_amps = round(prospective_fault, 1)
            co.branch_trip = last_branch_trip
        if last_fault is not None:
            co.feed_trip = last_fault.feed_trip
            co.selective = last_fault.selective
            co.feed_opened = last_fault.feed_opens
            co.worst_case_played = last_fault.worst_case
            co.reason = last_fault.reason
        summary.coordination = co
    if restart_on:
        summary.restart = _restart_report(
            cfg, phases_at_restore, delays_used, i_mag, restored_at, inrush_tripped)
    return trace, log, summary


def _restart_report(
    cfg: RackConfig, phases: list[Phase], delays_used: dict[int, float],
    i_mag: float, restored_at: int | None,
    inrush_tripped: set[tuple[Feed, Phase]],
) -> Restart:
    """DCI-300: the restart as planned (before any restore: from the config's
    own phases) and as it went."""
    margin = _plain("restart_margin")
    gap = _plain("restart_gap_s")
    if restored_at is None:
        delays_used = (
            rst.plan(cfg, phases, i_mag, margin, gap)
            if cfg.restart_plan == "staggered" else rst.own_delays(cfg)
        )
    outlets = [
        RestartOutlet(
            slot=i, label=cfg.loads[i].label, phase=phases[i],
            role=rst.role_of(cfg.loads[i].label), delay_s=d,
            inrush_peak_a=cfg.loads[i].power_on.inrush_peak_a,
        )
        for i, d in sorted(delays_used.items(), key=lambda kv: (kv[1], kv[0]))
    ]
    breakers = []
    for (f, p), by_delay in sorted(rst.groups(cfg, phases, delays_used).items()):
        members = [i for grp in by_delay.values() for i in grp]
        worst = max(by_delay.values(), key=lambda grp: rst.coincident_peak(cfg, grp))
        breakers.append(RestartBreaker(
            feed=f, phase=p, supplies=len(members),
            per_window=rst.supplies_per_window(
                i_mag, max(cfg.loads[i].power_on.inrush_peak_a for i in members),
                margin),
            worst_group=len(worst),
            worst_peak_a=round(rst.coincident_peak(cfg, worst), 1),
            restore_s=max(by_delay),
            tripped=(f, p) in inrush_tripped,
        ))
    boots = [cfg.loads[i].power_on.boot_s for i in delays_used]
    return Restart(
        plan=cfg.restart_plan,
        magnetic_amps=i_mag, margin=margin, gap_s=gap,
        boot_trip_multiple=(
            round(rst.boot_trip_multiple(
                _plain("breaker_i2t_threshold"), max(boots)), 3)
            if cfg.breaker_model == "i2t" and boots and max(boots) > 0 else None
        ),
        outlets=outlets, breakers=breakers,
        restore_s=max(delays_used.values(), default=0.0),
        restored_at_s=restored_at,
        tripped_on_restore=sorted({p for _, p in inrush_tripped}),
    )
