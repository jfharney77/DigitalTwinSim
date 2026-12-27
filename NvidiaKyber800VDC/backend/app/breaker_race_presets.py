"""The breaker's race (DCI-258): the response built from
``app/breaker_race.py`` and the section's prose. Pure.

Whose numbers are whose:

- NVIDIA's (2026 white paper, "800 VDC Architecture: Industry Alignment &
  Execution", PDF text read December 19, 2026): solid-state breakers
  "interrupt current before the fault reaches its maximum value" and isolate
  "within sub-millisecond timeframes"; a 1,250 A solid-state breaker is one of
  two ratings NVIDIA is developing, for native 800 V rack interfaces; a
  moulded-case breaker on a 125 A branch may take up to approximately 20 ms;
  current limiting is required at DC sources, capacitors included. It gives
  no bus capacitance, loop inductance, trip threshold or delay.
- The Open Compute Project's (LVDC white paper v1.1.0, September 2, 2026,
  section 7, PDF text read December 19, 2026): solid-state breakers have a
  breaking time "in the order of microseconds" and are rated by the rate of
  rise they can interrupt, "up to several hundreds A/µs"; mechanical breakers
  take from about 1 ms to a few tens of milliseconds; a simulated bolted short
  on a reference 800 V design rises at about 1 kA/µs to about 92 kA.
- Derived here from the engine: 1,250 A and 18,519 A rated, and the rack
  busbar's 0.165 milliohm.
- Estimates: every other circuit value and every breaker timing.
"""

from __future__ import annotations

import math

from . import breaker_race as b
from .anatomy import BUS_VOLTS, CF_BUS_VOLTS
from .leveling import L
from .models import (
    BreakerRaceResponse,
    FaultProvenance,
    RaceCell,
    RaceInput,
    RaceLowVoltage,
    RaceOpening,
    RaceOtherCircuit,
    RaceRun,
    RaceSample,
    RaceSlow,
    RaceSpread,
    RaceStep,
)

NVIDIA_2026_URL = "https://dam-cdn.nvd.orangelogic.com/AssetLink/7rj0u54stc41tk6s57dbs2p0qdte5874.pdf"
OCP_LVDC_URL = "https://www.opencompute.org/documents/dcf-power-distribution-lvdc-white-paper-version-1-1-0-pdf"

TRIP_AMPS = b.TRIP_MULTIPLE * b.RATED_AMPS
CF_TRIP_AMPS = b.TRIP_MULTIPLE * b.CF_RATED_AMPS

DEFAULT_PRESET = "base"
PRESET_IDS = ("base", "slow-sscb", "mccb", "54v")

# Custom circuits the route accepts.
MIN_CAP_MF, MAX_CAP_MF = 0.1, 100.0
MIN_LOOP_UH, MAX_LOOP_UH = 0.05, 50.0
MIN_DELAY_US, MAX_DELAY_US = 0.0, 1000.0

# Chart samples: logarithmic from 0.1 us to 10 ms.
_T_FIRST, _T_LAST, _T_COUNT = 1e-7, 10e-3, 101
_STEP_COUNT = 40


def _sig(x: float, digits: int = 6) -> float:
    # Below a nano-unit is nothing: a current that has decayed for 20 ms.
    if abs(x) < 1e-9 or not math.isfinite(x):
        return 0.0
    return round(x, digits - 1 - int(math.floor(math.log10(abs(x)))))


def _grid(first: float, last: float, count: int) -> list[float]:
    ratio = last / first
    return [first * ratio ** (k / (count - 1)) for k in range(count)]


def _opening(c: b.Circuit, trip_amps: float, delay_us: float) -> RaceOpening:
    o = b.open_at(c, trip_amps, delay_us * 1e-6)
    assert o is not None  # every circuit offered reaches its trip threshold
    return RaceOpening(
        delay_us=delay_us,
        trip_us=_sig(o.trip_s * 1e6),
        open_us=_sig(o.open_s * 1e6),
        open_amps=_sig(o.open_amps),
        linear_amps=_sig(o.linear_amps),
        inductor_joules=_sig(o.inductor_j),
        cap_released_joules=_sig(o.cap_released_j),
        resistor_joules=_sig(o.resistor_j),
        cap_volts=_sig(o.cap_volts),
        let_through=_sig(o.i2t),
    )


def _slow(c: b.Circuit, open_s: float, rated_amps: float = b.RATED_AMPS) -> RaceSlow:
    s = b.slow_open(c, open_s, rated_amps)
    return RaceSlow(
        open_ms=open_s * 1e3,
        peak_amps=_sig(s.peak_amps),
        cap_let_through=_sig(s.cap_i2t),
        rectifier_let_through=_sig(s.rectifier_i2t),
        energy_joules=_sig(s.energy_j),
    )


def _cell(cap_mf: float, loop_uh: float) -> RaceCell:
    c = b.circuit(cap_mf, loop_uh)
    return RaceCell(
        cap_mf=cap_mf,
        loop_uh=loop_uh,
        regime=b.regime(c),
        slope_amps_per_us=_sig(b.slope_amps_per_s(c) * 1e-6),
        z_ohms=_sig(b.z0_ohms(c)),
        damping=_sig(b.zeta(c)),
        peak_amps=_sig(b.peak_amps(c)),
        peak_us=_sig(b.peak_seconds(c) * 1e6),
        stored_joules=_sig(b.stored_joules(c)),
        samples=[
            RaceSample(t=_sig(t), amps=_sig(b.current_amps(t, c)), cap_volts=_sig(b.cap_volts(t, c)))
            for t in _grid(_T_FIRST, _T_LAST, _T_COUNT)
        ],
        sscb=[_opening(c, TRIP_AMPS, d) for d in b.DELAY_CHOICES_US],
        mccb=_slow(c, b.MCCB_OPEN_S),
    )


def _spreads() -> list[RaceSpread]:
    out = []
    for loop_uh in b.LOOP_CHOICES_UH:
        circuits = [b.circuit(cap, loop_uh) for cap in b.CAP_CHOICES_MF]
        peaks = [b.peak_amps(c) for c in circuits]
        for delay_us in b.DELAY_CHOICES_US:
            amps = [b.open_at(c, TRIP_AMPS, delay_us * 1e-6).open_amps for c in circuits]
            out.append(RaceSpread(
                loop_uh=loop_uh,
                delay_us=delay_us,
                least_amps=_sig(min(amps)),
                most_amps=_sig(max(amps)),
                spread_percent=round(100.0 * (max(amps) / min(amps) - 1.0), 3),
                least_peak_amps=_sig(min(peaks)),
                most_peak_amps=_sig(max(peaks)),
            ))
    return out


def _low_voltage() -> RaceLowVoltage:
    c = b.circuit(b.DEFAULT_CAP_MF, b.DEFAULT_LOOP_UH, volts=CF_BUS_VOLTS)
    peak = b.peak_amps(c)
    return RaceLowVoltage(
        volts=CF_BUS_VOLTS,
        rated_amps=_sig(b.CF_RATED_AMPS),
        trip_amps=_sig(CF_TRIP_AMPS),
        peak_amps=_sig(peak),
        peak_us=_sig(b.peak_seconds(c) * 1e6),
        stored_joules=_sig(b.stored_joules(c)),
        peak_share_of_rated=_sig(peak / b.CF_RATED_AMPS),
        energy_share=_sig((CF_BUS_VOLTS / BUS_VOLTS) ** 2),
        reaches_trip=b.trip_seconds(c, CF_TRIP_AMPS) is not None,
    )


def _amps(a: float) -> str:
    return f"{a / 1e3:.1f} kA" if a >= 1e3 else f"{a:.0f} A"


def _steps(c: b.Circuit, end_s: float) -> list[RaceStep]:
    out = []
    for t in _grid(_T_FIRST, end_s, _STEP_COUNT) if end_s > _T_FIRST else [end_s]:
        i = b.current_amps(t, c)
        out.append(RaceStep(
            t=_sig(t),
            amps=_sig(i),
            cap_volts=_sig(b.cap_volts(t, c)),
            energy_to_fault_joules=_sig(c.ohms * b.i2t_balance(t, c)),
            inductor_joules=_sig(0.5 * c.henries * i * i),
        ))
    return out


_PRESET_LABELS = {
    "base": "Solid-state breaker, 2 µs",
    "slow-sscb": "Solid-state breaker, 10 µs",
    "mccb": "Moulded-case breaker, 20 ms",
    "54v": "The same loop at 54 V",
}


def _preset_summary(pid: str, r: dict) -> str:
    if pid == "54v":
        return L(
            novice=(
                f"At 54 volts the same capacitors can push at most {_amps(r['peak'])} "
                f"into the short. The bar normally carries {b.CF_RATED_AMPS:,.0f} amps, "
                "so a breaker set to twice that never notices. The short looks "
                "like a small extra load. What happens next depends on the power "
                "supplies feeding the bar, not on the capacitors."
            ),
            plain=(
                f"On the 54 V bus the capacitors' discharge peaks at {_amps(r['peak'])}, "
                f"below the bus's rated {b.CF_RATED_AMPS:,.0f} A. A breaker that "
                "trips at twice rated never sees it. The fault current is whatever "
                "the 54 V supplies deliver at their own limit."
            ),
            standard=(
                f"At 54 V the capacitive peak is {_amps(r['peak'])}, against a rated "
                f"{b.CF_RATED_AMPS:,.0f} A. An overcurrent trip at twice rated "
                f"({_amps(CF_TRIP_AMPS)}) never sees it, so the fault current is "
                "whatever the 54 V shelves deliver at their current limit. A "
                "different protection problem: low energy, a very large normal "
                "current, and a fault that looks like a load."
            ),
            technical=(
                f"54 V: capacitive peak {_amps(r['peak'])} against {b.CF_RATED_AMPS:,.0f} A "
                f"rated; a 2x overcurrent trip ({_amps(CF_TRIP_AMPS)}) is never reached. "
                "Fault current is set by the shelves' current limit."
            ),
            expert=(
                f"54 V: V/Z0 peak {_amps(r['peak'])} < rated {b.CF_RATED_AMPS:,.0f} A; "
                "2x trip not reached; source-limited fault."
            ),
        )
    if pid == "mccb":
        return L(
            novice=(
                f"A breaker with moving contacts needs about {b.MCCB_OPEN_S * 1e3:.0f} "
                "thousandths of a second. The capacitors are empty long before "
                f"that. The current climbs all the way to {_amps(r['peak'])}, and "
                f"all {r['energy']:,.0f} joules that were stored end up as heat in "
                "the wiring and the short."
            ),
            plain=(
                f"A mechanical breaker opening after {b.MCCB_OPEN_S * 1e3:.0f} ms is "
                f"far too late for the capacitors. The current reaches {_amps(r['peak'])} "
                f"and all {r['energy']:,.0f} J goes into the loop. The breaker's job "
                "is then to cut off the rectifier."
            ),
            standard=(
                f"A mechanical breaker that opens at {b.MCCB_OPEN_S * 1e3:.0f} ms sees "
                f"the whole discharge: a {_amps(r['peak'])} peak and all "
                f"{r['energy']:,.0f} J of the capacitors' energy in the loop "
                f"({r['i2t']:,.0f} A²s). What it interrupts is the rectifier's "
                "follow-on current."
            ),
            technical=(
                f"MCCB at {b.MCCB_OPEN_S * 1e3:.0f} ms: full discharge, {_amps(r['peak'])} "
                f"peak, {r['energy']:,.0f} J, I²t {r['i2t']:,.0f} A²s from the "
                "capacitors; it interrupts rectifier follow-on."
            ),
            expert=(
                f"MCCB {b.MCCB_OPEN_S * 1e3:.0f} ms: {_amps(r['peak'])}, CV²/2 = "
                f"{r['energy']:,.0f} J let through."
            ),
        )
    return L(
        novice=(
            f"The breaker notices the current passing {_amps(TRIP_AMPS)} after "
            f"{r['trip_us']:.1f} millionths of a second, and needs {r['delay_us']:g} "
            f"more to cut it off. By then the current is {_amps(r['open'])}, and "
            f"the wiring holds {r['ind']:.1f} joules that the breaker has to "
            "soak up. Left alone the current would have reached "
            f"{_amps(r['peak'])}."
        ),
        plain=(
            f"The breaker trips at {_amps(TRIP_AMPS)} after {r['trip_us']:.1f} µs and "
            f"opens {r['delay_us']:g} µs later at {_amps(r['open'])}. The loop's "
            f"inductance holds {r['ind']:.1f} J for the breaker to absorb. "
            f"Unprotected, the current would have peaked at {_amps(r['peak'])}."
        ),
        standard=(
            f"Trips at {_amps(TRIP_AMPS)} after {r['trip_us']:.1f} µs, opens "
            f"{r['delay_us']:g} µs later at {_amps(r['open'])} with {r['ind']:.1f} J "
            f"in the loop's inductance, against an unprotected peak of "
            f"{_amps(r['peak'])}. The opening current is the trip threshold plus "
            "V/L times the delay."
        ),
        technical=(
            f"Trip {r['trip_us']:.1f} µs, open +{r['delay_us']:g} µs at "
            f"{_amps(r['open'])}; ½LI² = {r['ind']:.1f} J; prospective peak "
            f"{_amps(r['peak'])}."
        ),
        expert=(
            f"I_open {_amps(r['open'])} ≈ I_trip + (V/L)τ; ½LI² {r['ind']:.1f} J."
        ),
    )


def _run(
    pid: str,
    label: str,
    c: b.Circuit,
    breaker: str,
    trip_amps: float,
    delay_us: float,
    rated_amps: float,
    leveled_summary: bool,
) -> RaceRun:
    peak, peak_s = b.peak_amps(c), b.peak_seconds(c)
    if breaker == "mccb":
        open_s = b.MCCB_OPEN_S
        slow = b.slow_open(c, open_s, rated_amps)
        facts = {"peak": slow.peak_amps, "energy": slow.energy_j, "i2t": slow.cap_i2t}
        summary = (
            _preset_summary("mccb", facts) if leveled_summary else
            f"Opens at {open_s * 1e3:g} ms, after the discharge: peak {_amps(slow.peak_amps)}, "
            f"{slow.energy_j:,.0f} J into the loop."
        )
        return RaceRun(
            id=pid, label=label, volts=c.volts, cap_mf=c.farads * 1e3,
            loop_uh=c.henries * 1e6, ohms=c.ohms, breaker="mccb",
            trip_amps=_sig(trip_amps), delay_us=open_s * 1e6,
            peak_amps=_sig(peak), peak_us=_sig(peak_s * 1e6),
            open_us=open_s * 1e6, open_amps=_sig(b.current_amps(open_s, c)),
            inductor_joules_at_open=_sig(0.5 * c.henries * b.current_amps(open_s, c) ** 2),
            let_through=_sig(slow.cap_i2t), energy_to_fault_joules=_sig(slow.energy_j),
            steps=_steps(c, min(open_s, _T_LAST)), summary=summary,
        )
    o = b.open_at(c, trip_amps, delay_us * 1e-6)
    if o is None:
        end = _T_LAST
        summary = (
            _preset_summary("54v", {"peak": peak}) if leveled_summary else
            f"The current peaks at {_amps(peak)} and never reaches the "
            f"{_amps(trip_amps)} trip threshold, so this breaker does not open."
        )
        return RaceRun(
            id=pid, label=label, volts=c.volts, cap_mf=c.farads * 1e3,
            loop_uh=c.henries * 1e6, ohms=c.ohms, breaker="sscb",
            trip_amps=_sig(trip_amps), delay_us=delay_us,
            peak_amps=_sig(peak), peak_us=_sig(peak_s * 1e6),
            open_us=None, open_amps=None, inductor_joules_at_open=None,
            let_through=_sig(b.i2t_balance(end, c)),
            energy_to_fault_joules=_sig(c.ohms * b.i2t_balance(end, c)),
            steps=_steps(c, end), summary=summary,
        )
    facts = {
        "trip_us": o.trip_s * 1e6, "delay_us": delay_us, "open": o.open_amps,
        "ind": o.inductor_j, "peak": peak,
    }
    summary = (
        _preset_summary(pid, facts) if leveled_summary else
        f"Trips at {_amps(trip_amps)} after {o.trip_s * 1e6:.1f} µs and opens "
        f"{delay_us:g} µs later at {_amps(o.open_amps)}, with {o.inductor_j:.1f} J "
        f"in the loop's inductance. Unprotected peak {_amps(peak)}."
    )
    return RaceRun(
        id=pid, label=label, volts=c.volts, cap_mf=c.farads * 1e3,
        loop_uh=c.henries * 1e6, ohms=c.ohms, breaker="sscb",
        trip_amps=_sig(trip_amps), delay_us=delay_us,
        peak_amps=_sig(peak), peak_us=_sig(peak_s * 1e6),
        open_us=_sig(o.open_s * 1e6), open_amps=_sig(o.open_amps),
        inductor_joules_at_open=_sig(o.inductor_j),
        let_through=_sig(o.i2t), energy_to_fault_joules=_sig(o.resistor_j),
        steps=_steps(c, o.open_s), summary=summary,
    )


def preset_run(pid: str) -> RaceRun:
    base = b.circuit(b.DEFAULT_CAP_MF, b.DEFAULT_LOOP_UH)
    label = _PRESET_LABELS[pid]
    if pid == "base":
        return _run(pid, label, base, "sscb", TRIP_AMPS, b.DEFAULT_DELAY_US, b.RATED_AMPS, True)
    if pid == "slow-sscb":
        return _run(pid, label, base, "sscb", TRIP_AMPS, b.DELAY_CHOICES_US[-1], b.RATED_AMPS, True)
    if pid == "mccb":
        return _run(pid, label, base, "mccb", TRIP_AMPS, 0.0, b.RATED_AMPS, True)
    low = b.circuit(b.DEFAULT_CAP_MF, b.DEFAULT_LOOP_UH, volts=CF_BUS_VOLTS)
    return _run(pid, label, low, "sscb", CF_TRIP_AMPS, b.DEFAULT_DELAY_US, b.CF_RATED_AMPS, True)


def custom_run(cap_mf: float, loop_uh: float, delay_us: float, breaker: str) -> RaceRun:
    """The caller's own circuit. Its summary is not leveled: it is built per
    request, and a per-request registration would grow without bound."""
    c = b.circuit(cap_mf, loop_uh)
    return _run("custom", "Your circuit", c, breaker, TRIP_AMPS, delay_us, b.RATED_AMPS, False)


def _inputs() -> list[RaceInput]:
    return [
        RaceInput(id="volts", label="Bus voltage", value=BUS_VOLTS, unit="V", tag="source",
                  note="NVIDIA's 800 V DC architecture."),
        RaceInput(id="rated", label="Rated current of the rack feed", value=b.RATED_AMPS,
                  unit="A", tag="derived",
                  note="One megawatt at 800 V, from the engine. NVIDIA's 2026 white "
                       "paper names a 1,250 A solid-state breaker as one of the two "
                       "ratings it is developing."),
        RaceInput(id="cap", label="Bus capacitance behind the fault", value=b.DEFAULT_CAP_MF,
                  unit="mF", tag="estimate",
                  note="2, 4 and 8 mF are offered. 4 mF holds 1,280 J at 800 V, near "
                       "the 1,200 J per supply in this twin's catalog. NVIDIA "
                       "publishes no bus capacitance."),
        RaceInput(id="loop", label="Fault-loop inductance", value=b.DEFAULT_LOOP_UH,
                  unit="uH", tag="estimate",
                  note="0.5, 1 and 2 µH are offered: a few metres of busway out and "
                       "back. It sets the rate of rise, 800 A/µs at 1 µH. The Open "
                       "Compute Project's simulated 800 V fault rises at about "
                       "1 kA/µs, and it rates solid-state breakers up to several "
                       "hundred A/µs, so 1 µH is at the hard end for the breaker."),
        RaceInput(id="ohms", label="Fault-loop resistance", value=b.LOOP_OHMS * 1e3,
                  unit="mOhm", tag="estimate",
                  note=f"Of this, {b.BUSBAR_OHMS * 1e3:.3f} mΩ is the rack busbar, "
                       "derived from the engine's loss at rated current. The rest "
                       "(joints, capacitor resistance, the fault) is an estimate."),
        RaceInput(id="trip", label="Trip threshold", value=TRIP_AMPS, unit="A", tag="estimate",
                  note="Twice the rated current."),
        RaceInput(id="delay", label="Solid-state breaker, trip to open", value=b.DEFAULT_DELAY_US,
                  unit="us", tag="estimate",
                  note="1, 2, 5 and 10 µs are offered. The Open Compute Project says "
                       "only that the breaking time is in the order of microseconds, "
                       "and NVIDIA only that it is under a millisecond."),
        RaceInput(id="mccb", label="Moulded-case breaker, time to open",
                  value=b.MCCB_OPEN_S * 1e3, unit="ms", tag="estimate",
                  note="NVIDIA gives up to approximately 20 ms for a moulded-case "
                       "breaker on a 125 A branch. No figure is published for a "
                       "1,250 A rack feed, so using 20 ms here is an estimate."),
        RaceInput(id="rectifier", label="Rectifier current limit while it feeds the fault",
                  value=b.RECTIFIER_LIMIT_MULTIPLE, unit="x rated", tag="estimate",
                  note="NVIDIA asks for current limiting at DC sources and gives no "
                       "figure. The follow-on I²t assumes the limit for the whole "
                       "time the breaker is closed, an upper bound."),
    ]


_TITLE = "The breaker's race"

_INTRO = L(
    novice=(
        "Everything on this page is an estimate. NVIDIA has not published the "
        "numbers it would take to work this out for Kyber. The bar that feeds "
        "the rack has capacitors on it, parts that store electricity so the "
        "voltage stays steady. If the bar is shorted, they empty into the "
        "short. The current does not jump to its top value at once. The wiring "
        "resists sudden change, so the current climbs like a ramp, and the "
        "ramp's steepness is the voltage divided by a property of the wiring "
        "called inductance. An electronic breaker watches the current, and "
        "when it passes a set level the breaker cuts it off a few millionths "
        "of a second later. So what the breaker has to stop depends on how "
        "steep the ramp is and how quick the breaker is. It does not depend on "
        "how much the capacitors hold, because the breaker never lets them "
        "empty. A breaker with moving contacts is thousands of times slower, "
        "and by the time it opens the capacitors have given up everything."
    ),
    plain=(
        "Every circuit value here is an estimate: NVIDIA publishes none of them "
        "for Kyber. A short next to the rack is fed first by the capacitors on "
        "the 800 V bus. The loop's inductance makes the current rise as a ramp, "
        "at the bus voltage divided by the inductance. A solid-state breaker "
        "trips when the current crosses a threshold and opens a few "
        "microseconds later, so the current it interrupts is the threshold "
        "plus the ramp's slope times that delay. The size of the capacitor "
        "bank does not come into it. A mechanical breaker takes milliseconds, "
        "and by then the capacitors have emptied into the fault."
    ),
    standard=(
        "A bolted short on the 800 V bus next to the rack, and the race the "
        "breaker runs against it. The bus capacitors ring into the fault "
        "through the loop's inductance, and the current rises at V/L. A "
        "solid-state breaker that trips at a threshold and opens a delay later "
        "interrupts about the threshold plus V/L times the delay, and must "
        "absorb half L I squared. Neither depends on the capacitance. A breaker "
        "that takes milliseconds lets all of the capacitors' energy out. Every "
        "circuit value and breaker timing is this twin's estimate; NVIDIA "
        "publishes none for Kyber."
    ),
    technical=(
        "Series RLC discharge into a bolted fault: di/dt = V/L at t = 0, peak "
        "near V/Z0. Trip-and-delay solid-state breaker: I_open ≈ I_trip + "
        "(V/L)τ, E_L = ½LI_open², both independent of C. A millisecond breaker "
        "passes ½CV². All circuit values and timings are estimates."
    ),
    expert=(
        "RLC into a bolted fault. SSCB: I_open ≈ I_trip + (V/L)τ, ½LI² to "
        "absorb, no C in either. MCCB: ½CV² let through. Estimates throughout."
    ),
)

_CAPTION = L(
    novice=(
        "Time runs left to right and each mark is ten times the one before. "
        "The dashed curve is the current if nothing stopped it. The solid line "
        "is the current with the electronic breaker: it follows the same ramp, "
        "crosses the trip level, and is cut off at the dot. The mark at the "
        "far right is where a breaker with moving contacts would open."
    ),
    standard=(
        "Fault current on a logarithmic time axis. Dashed: the unprotected "
        "discharge. Solid: the same current up to the instant the solid-state "
        "breaker opens. The horizontal line is the trip threshold; the "
        "moulded-case breaker's opening time is marked at the right, after "
        "the discharge is over."
    ),
    expert=(
        "Log time. Dashed: prospective current. Solid: to SSCB opening. Line: "
        "I_trip. Right mark: MCCB."
    ),
)

_LESSON = L(
    novice=(
        "Change the capacitor size and watch the dot: it does not move, while "
        "the dashed peak grows. Change the delay and the dot climbs the ramp. "
        "That is the whole lesson. A fast breaker is racing the ramp, and the "
        "ramp is set by voltage and wiring. A slow breaker has already lost, "
        "and what gets out is everything the capacitors held."
    ),
    plain=(
        "Change the capacitance and the opening current stays where it was, "
        "while the unprotected peak and the stored energy grow. Change the "
        "delay and the opening current moves along the ramp. The fast breaker "
        "races V/L. The slow one lets out everything the capacitors stored."
    ),
    standard=(
        "The breaker's race is against V/L, not against the capacitor. "
        "Quadrupling the capacitance raises the unprotected peak by 65 to 80 "
        "percent and the stored energy fourfold. It moves the solid-state "
        "breaker's opening current by about 0.1 percent at a 2 µs delay, and "
        "by less than 2 percent at 10 µs. The delay is what moves it. A "
        "solid-state breaker turns a kilojoule problem into a problem of a "
        "few joules; a breaker that takes milliseconds does not."
    ),
    technical=(
        "I_open is set by I_trip, V/L and τ. A 4x change in C moves it by "
        "0.12 to 0.15% at τ = 2 µs and under 1.7% at 10 µs (the residual is "
        "the slope's −t²/2LC term during the delay). Peak and ½CV² scale "
        "with C. Millisecond devices pass ½CV²."
    ),
    expert=(
        "I_open ≈ I_trip + (V/L)τ; C enters at second order only. ms devices "
        "pass ½CV²."
    ),
)

_LIMITS = [
    L(standard="Every circuit value is an estimate. NVIDIA publishes no bus "
               "capacitance, loop inductance, trip threshold or breaker timing "
               "for Kyber, and Kyber is announced, not in volume service.",
      plain="The circuit values are estimates. NVIDIA has not published them."),
    L(standard="A bolted short is the worst case. A real fault has an arc, and "
               "the arc's voltage lowers the current.",
      plain="This is the worst case. A real short has an arc, which lowers "
            "the current."),
    L(standard="A real solid-state breaker limits current and clamps the "
               "voltage as it opens. Trip-plus-delay is a floor on what the "
               "device must handle, not a description of one.",
      plain="A real electronic breaker does more than wait and open. This is "
            "the least it has to cope with."),
    L(standard="The rectifier's follow-on current is a single estimate, and "
               "the racks' own input capacitance is left out.",
      plain="The power source feeding the short is one rough estimate."),
    L(standard="This explains a hazard. It is not a procedure. Real protection "
               "design follows the standards and the equipment maker.",
      plain="This explains a hazard and is not a procedure. Real protection "
            "follows the standards and the maker."),
]


def _provenance() -> list[FaultProvenance]:
    return [
        FaultProvenance(
            basis="nvidia",
            title="Published",
            text="NVIDIA's 2026 white paper: solid-state breakers interrupt "
                 "before the fault reaches its maximum and isolate in under a "
                 "millisecond; a 1,250 A solid-state breaker is in development "
                 "for native 800 V rack interfaces; a moulded-case breaker on a "
                 "125 A branch may take up to approximately 20 ms. The Open "
                 "Compute Project's LVDC white paper, version 1.1.0: "
                 "solid-state breaking time in the order of microseconds, "
                 "rated by rate of rise up to several hundred A/µs; a "
                 "simulated 800 V bolted fault rising at about 1 kA/µs to "
                 "about 92 kA. Neither gives Kyber's circuit values.",
        ),
        FaultProvenance(
            basis="computed",
            title="Computed here",
            text="Every current, time, joule and I²t, from the closed-form "
                 "solution of a series circuit of capacitance, inductance and "
                 "resistance. An independent step-by-step integration "
                 "(tools/kyber_breaker_race.py) agrees to better than 0.5%.",
        ),
        FaultProvenance(
            basis="illustrative",
            title="Estimates",
            text="Bus capacitance, loop inductance, loop resistance beyond the "
                 "busbar's own, the trip threshold, the solid-state delay, the "
                 "moulded-case opening time on a 1,250 A feed and the "
                 "rectifier's current limit.",
        ),
    ]


def _page_note(opening: RaceOpening, peak: float) -> str:
    circuit = (
        f"{b.PAGE_CIRCUIT_MF:g} mF, {b.PAGE_CIRCUIT_UH:g} µH and "
        f"{b.PAGE_CIRCUIT_OHMS * 1e3:g} mΩ"
    )
    return L(
        novice=(
            f"The charts higher up this page use a different guess at the "
            f"wiring: {circuit}, with five times the capacitors. Put the same "
            f"electronic breaker on it and it opens at {_amps(opening.open_amps)}, "
            f"the same as the 2 µH choice here, even though the current left "
            f"alone would reach {_amps(peak)}. Both are estimates, so both are shown."
        ),
        standard=(
            f"The DC fault page above uses its own estimates: {circuit}. The "
            f"same trip-and-delay breaker on that circuit opens at "
            f"{opening.open_us:.2f} µs carrying {_amps(opening.open_amps)}, with "
            f"{opening.inductor_joules:.1f} J in the inductance, against an "
            f"unprotected peak of {_amps(peak)}. Five times the capacitance of "
            "the 4 mF, 2 µH case here, and the same opening current."
        ),
        expert=(
            f"Fault page circuit ({circuit}): I_open {_amps(opening.open_amps)}, "
            f"½LI² {opening.inductor_joules:.1f} J, prospective {_amps(peak)}."
        ),
    )


def _build(run: RaceRun) -> BreakerRaceResponse:
    page = b.circuit(b.PAGE_CIRCUIT_MF, b.PAGE_CIRCUIT_UH, ohms=b.PAGE_CIRCUIT_OHMS)
    page_opening = _opening(page, TRIP_AMPS, b.DEFAULT_DELAY_US)
    return BreakerRaceResponse(
        title=_TITLE,
        intro=_INTRO,
        bus_volts=BUS_VOLTS,
        rated_amps=b.RATED_AMPS,
        trip_amps=TRIP_AMPS,
        cap_choices_mf=list(b.CAP_CHOICES_MF),
        loop_choices_uh=list(b.LOOP_CHOICES_UH),
        delay_choices_us=list(b.DELAY_CHOICES_US),
        default_cap_mf=b.DEFAULT_CAP_MF,
        default_loop_uh=b.DEFAULT_LOOP_UH,
        default_delay_us=b.DEFAULT_DELAY_US,
        mccb_open_ms=b.MCCB_OPEN_S * 1e3,
        cells=_CELLS,
        spreads=_SPREADS,
        low_voltage=_LOW,
        low_voltage_note=_preset_summary("54v", {"peak": _LOW.peak_amps}),
        page_circuit_note=_page_note(page_opening, b.peak_amps(page)),
        page_circuit=RaceOtherCircuit(
            cap_mf=b.PAGE_CIRCUIT_MF,
            loop_uh=b.PAGE_CIRCUIT_UH,
            ohms=b.PAGE_CIRCUIT_OHMS,
            peak_amps=_sig(b.peak_amps(page)),
            peak_us=_sig(b.peak_seconds(page) * 1e6),
            opening=page_opening,
        ),
        presets=list(PRESET_IDS),
        run=run,
        inputs=_inputs(),
        caption=_CAPTION,
        lesson=_LESSON,
        provenance=_provenance(),
        limits=_LIMITS,
    )


_CELLS = [_cell(cap, loop) for cap in b.CAP_CHOICES_MF for loop in b.LOOP_CHOICES_UH]
_SPREADS = _spreads()
_LOW = _low_voltage()
_PRESET_RESPONSES = {pid: _build(preset_run(pid)) for pid in PRESET_IDS}


def race_response(preset: str = DEFAULT_PRESET) -> BreakerRaceResponse:
    return _PRESET_RESPONSES[preset]


def custom_response(cap_mf: float, loop_uh: float, delay_us: float, breaker: str) -> BreakerRaceResponse:
    return _build(custom_run(cap_mf, loop_uh, delay_us, breaker))
