"""The validation-rules engine: evaluated on every config change, each
rule yielding ok | warning | error with a human-readable explanation and
a source citation. The panel is meant to read like the checklist a
facilities engineer runs before energizing a rack.

Pure module: no FastAPI, no IO — rules are data in, findings out, so the
tests exercise them directly.
"""

from __future__ import annotations

from twinkit import harmonics as hx

from . import battery as bat
from .constants import value as C
from .engine import (
    PHASES,
    battery_capacity_fraction,
    generator_demand_s,
    harmonic_profile,
    make_cell,
    neutral_current,
)
from .models import Scenario, Validation


def validate(scenario: Scenario) -> list[Validation]:
    cfg = scenario.config
    env = scenario.environment
    out: list[Validation] = []

    volts = C("phase_voltage_v")
    pf = C("power_factor")
    rating = float(cfg.breaker_amps)
    continuous = C("breaker_continuous_fraction")

    phase_w = {
        p: sum(ld.power_w for ld in cfg.loads if ld.phase == p) for p in PHASES
    }

    # Rule 1 — the 80% continuous-load rule, per phase.
    hot = {
        p: w for p, w in phase_w.items()
        if w / (volts * pf) > continuous * rating
    }
    over = {p: w for p, w in phase_w.items() if w / (volts * pf) > rating}
    if over:
        names = ", ".join(sorted(over))
        out.append(Validation(
            rule_id="breaker", level="warning",
            message=(
                f"Phase {names} exceeds the breaker rating outright "
                f"({rating:g} A). The simulator will let you energize it — "
                "and will trip the breaker once the thermal curve says so, "
                "taking every load on the phase down with it."
            ),
            source="thermal-magnetic trip curve (simplified I²t) — "
                   "warn, don't block; simulate the consequence",
        ))
    elif hot:
        names = ", ".join(sorted(hot))
        out.append(Validation(
            rule_id="breaker", level="warning",
            message=(
                f"Phase {names} is above {100 * continuous:.0f}% of its "
                f"{rating:g} A breaker. Legal for a moment, not for a "
                "shift: continuous loads must leave 20% headroom."
            ),
            source="NEC 80% continuous-load rule (210.19/210.20)",
        ))
    else:
        out.append(Validation(
            rule_id="breaker", level="ok",
            message=(
                f"Every phase sits at or under {100 * continuous:.0f}% of "
                f"its {rating:g} A breaker — the continuous-load rule holds."
            ),
            source="NEC 80% continuous-load rule (210.19/210.20)",
        ))

    # Rule 2 — phase imbalance.
    total = sum(phase_w.values())
    if total > 0:
        avg = total / 3.0
        imbalance = 100.0 * max(abs(w - avg) for w in phase_w.values()) / avg
        if imbalance > 30:
            out.append(Validation(
                rule_id="imbalance", level="warning",
                message=(
                    f"Phase imbalance is {imbalance:.0f}%. The heaviest "
                    "feed hits its breaker limit while the others idle — "
                    "you bought three phases and are using one."
                ),
                source="estimate — utilities and PDU vendors recommend "
                       "keeping imbalance in the low tens of percent",
            ))
        else:
            out.append(Validation(
                rule_id="imbalance", level="ok",
                message=f"Phase imbalance is {imbalance:.0f}% — acceptably even.",
                source="estimate — utilities and PDU vendors recommend "
                       "keeping imbalance in the low tens of percent",
            ))

    # Rule 3 — battery age vs chemistry.
    frac = battery_capacity_fraction(cfg, env.room_temp_c)
    if frac < 0.8:
        out.append(Validation(
            rule_id="battery-age", level="warning",
            message=(
                f"The fade model puts this battery at {100 * frac:.0f}% of "
                f"nameplate ({cfg.ups_chemistry.upper()}, "
                f"{cfg.ups_age_years:g} years, {env.room_temp_c:g} °C room). "
                "80% is the usual end-of-life line. The front panel will "
                "not know until a self-test runs."
            ),
            source="estimate — 80% capacity is the conventional battery "
                   "end-of-life threshold (IEEE 1188 practice)",
        ))
    else:
        out.append(Validation(
            rule_id="battery-age", level="ok",
            message=(
                f"Battery holds {100 * frac:.0f}% of nameplate under the "
                "fade model — above the 80% end-of-life line."
            ),
            source="estimate — 80% capacity is the conventional battery "
                   "end-of-life threshold (IEEE 1188 practice)",
        ))

    # Rule 4 — hot room advisory for VRLA.
    if cfg.ups_chemistry == "vrla" and env.room_temp_c > C("reference_temp_c") + 5:
        out.append(Validation(
            rule_id="room-temp", level="warning",
            message=(
                f"VRLA at {env.room_temp_c:g} °C: aging roughly doubles per "
                f"+{C('vrla_temp_doubling_c'):g} °C above "
                f"{C('reference_temp_c'):g} °C. A five-year battery in this "
                "room is not a five-year battery."
            ),
            source="VRLA temperature-aging rule of thumb — vendors quote life "
                   "halving per +8 to +10 °C (Schneider Electric/APC FAQ "
                   "FA158934 says 8 °C); applied here as an exact doubling "
                   "per +10 °C — estimate",
        ))

    out.extend(_harmonics_rules(scenario, phase_w))
    out.extend(_battery_rules(scenario, phase_w))
    out.extend(_breaker_rms_rule(scenario))
    return out


def _harmonics_rules(scenario: Scenario, phase_w: dict[str, float]) -> list[Validation]:
    """DCI-088, only with harmonics on: the neutral as the most loaded
    conductor, and a profile the twin's power factor cannot hold."""
    cfg = scenario.config
    if cfg.harmonics == "off":
        return []
    out: list[Validation] = []
    shape, cos1, conflict = harmonic_profile(cfg.harmonics)
    volts = C("phase_voltage_v")
    pf = C("power_factor")
    i1 = [phase_w[p] / (volts * cos1) for p in PHASES]
    trip_sq = sum(r * r for h, r in shape.items() if h % 3 == 0)
    rest_sq = sum(r * r for h, r in shape.items() if h % 3 != 0)
    n_rms = (neutral_current(*i1) ** 2 * rest_sq + sum(i1) ** 2 * trip_sq) ** 0.5
    phase_rms = max(i1) * (1.0 + hx.thd(shape) ** 2) ** 0.5
    source = ("IEC 61000-3-2 Class D limits as tabulated by Wikipedia "
              "(2005+A1+A2 edition); triplen harmonics add in the neutral")
    if conflict:
        out.append(Validation(
            rule_id="harmonics-pf", level="warning",
            message=(
                f"This harmonic profile carries {100 * hx.thd(shape):.0f}% "
                f"distortion, so its power factor is at most "
                f"{hx.true_pf(shape, 1.0):.2f}, below the twin's {pf:g}. The "
                "phase meters and breakers still use the twin's power factor; "
                "the harmonic readouts use the profile's own currents."
            ),
            source=source,
        ))
    if phase_rms > 0 and n_rms > phase_rms:
        out.append(Validation(
            rule_id="neutral", level="warning",
            message=(
                f"The neutral carries {n_rms:.1f} A RMS, more than the largest "
                f"phase ({phase_rms:.1f} A): it is the most loaded conductor. "
                "No breaker watches the neutral; this is about the wire "
                "heating, so size it for the harmonics."
            ),
            source=source,
        ))
    else:
        out.append(Validation(
            rule_id="neutral", level="ok",
            message=(
                f"The neutral carries {n_rms:.1f} A RMS with harmonics, under "
                f"the largest phase's {phase_rms:.1f} A."
            ),
            source=source,
        ))
    return out


def _battery_rules(scenario: Scenario, phase_w: dict[str, float]) -> list[Validation]:
    """DCI-093, only with the kinetic battery: lithium has no fitted
    constants, a load above the pack's maximum power collapses it, and the
    generator's demand against the runtime at the config's load."""
    cfg = scenario.config
    if cfg.battery_model != "kibam":
        return []
    if cfg.ups_chemistry != "vrla":
        return [Validation(
            rule_id="battery-model", level="warning",
            message=(
                "The kinetic battery model has constants fitted to a lead-acid "
                "(VRLA) cell only. This lithium pack runs on the linear model."
            ),
            source="DCI-093: lithium needs its own fitted constants",
        )]
    out: list[Validation] = []
    frac = battery_capacity_fraction(cfg, scenario.environment.room_temp_c)
    cell = make_cell(cfg, frac)
    n = C("cells_per_string")
    eta = C("inverter_efficiency")
    st = bat.full(cell, cfg.start_charge_pct / 100.0)
    p_max = bat.max_power_cell(cell, st) * n * eta
    load = sum(phase_w.values())
    src = ("kinetic battery model with series resistance; CSB HR1234W "
           "resistance and constant-current table, other constants estimates")
    if load > p_max:
        out.append(Validation(
            rule_id="battery-power", level="warning",
            message=(
                f"The rack draws {load:.0f} W; this pack can deliver at most "
                f"{p_max:.0f} W (E²/4R) and collapses on transfer."
            ),
            source=src,
        ))
    if cfg.generator is not None and load > 0:
        demand = generator_demand_s(cfg.generator)
        runtime_s, why = bat.runtime_forward(cell, st, load / (eta * n), 1.0)
        if demand is None:
            out.append(Validation(
                rule_id="generator", level="warning",
                message=(
                    "This generator fails every start attempt and locks out; "
                    f"the battery's {runtime_s / 60:.1f} minutes is all the "
                    "rack gets."
                ),
                source="cyclic cranking: 3 x 15 s cranks, 15 s rests "
                       "(UFGS 16263A, after NFPA 110)",
            ))
        else:
            margin = runtime_s - demand
            out.append(Validation(
                rule_id="generator",
                level="ok" if margin >= 0 else "warning",
                message=(
                    f"The battery carries this load for {runtime_s:.0f} s "
                    f"({why or 'no limit'}); the generator needs {demand:.0f} s "
                    f"to take it. Margin {margin:+.0f} s."
                ),
                source="NFPA 110 Type 10 (10 s), cyclic cranking 3 x 15 s "
                       "with 15 s rests; secondary sources, see README",
            ))
    return out


def _breaker_rms_rule(scenario: Scenario) -> list[Validation]:
    """DCI-113, only with the thermal breaker: the 80% rule judged on the
    worst 60-second RMS current, beside the mean a power meter reports. The
    phase watts are replayed from the config and the set-load and move-load
    events, without running the engine."""
    cfg = scenario.config
    if cfg.breaker_model != "thermal":
        return []
    volts_pf = C("phase_voltage_v") * C("power_factor")
    rating = float(cfg.breaker_amps)
    line = C("breaker_continuous_fraction") * rating
    watts = [ld.power_w for ld in cfg.loads]
    phases = [ld.phase for ld in cfg.loads]
    events = sorted(scenario.events, key=lambda e: e.at_s)
    series: dict[str, list[float]] = {p: [] for p in PHASES}
    ei = 0
    for t in range(scenario.duration_s + 1):
        while ei < len(events) and events[ei].at_s <= t:
            ev = events[ei]
            ei += 1
            if ev.index is not None and 0 <= ev.index < len(watts):
                if ev.action == "set-load" and ev.value is not None:
                    watts[ev.index] = max(0.0, float(ev.value))
                elif ev.action == "move-load" and ev.phase:
                    phases[ev.index] = ev.phase
        for p in PHASES:
            series[p].append(
                sum(w for w, q in zip(watts, phases) if q == p) / volts_pf)
    worst_mean = {p: 0.0 for p in PHASES}
    worst_rms = {p: 0.0 for p in PHASES}
    for p in PHASES:
        s = series[p]
        width = min(60, len(s))
        for i in range(width - 1, len(s)):
            win = s[i - width + 1:i + 1]
            worst_mean[p] = max(worst_mean[p], sum(win) / width)
            worst_rms[p] = max(worst_rms[p], (sum(a * a for a in win) / width) ** 0.5)
    p = max(PHASES, key=lambda q: worst_rms[q])
    src = ("the 80% continuous-load rule judged on heating (RMS); a breaker's "
           "thermal release responds to I², not to the mean")
    mean_pct = 100 * worst_mean[p] / rating
    rms_pct = 100 * worst_rms[p] / rating
    return [Validation(
        rule_id="breaker-rms", level="warning" if worst_rms[p] > line else "ok",
        message=(
            f"Phase {p}, worst 60 seconds: a power meter averages "
            f"{mean_pct:.0f}% of the breaker's rating, and the RMS current, "
            f"which is what heats the breaker, is {rms_pct:.0f}%. The "
            f"continuous-load line is {100 * line / rating:.0f}%; judge it on "
            "the RMS."
        ),
        source=src,
    )]
