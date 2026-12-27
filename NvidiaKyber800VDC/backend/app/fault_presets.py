"""The DC fault page (TI-044): the response built from ``app/fault.py`` and
the page's prose.

Pure. The physics and the constants are in ``app/fault.py``; this file picks
the sample times, lays out the three devices, the two row devices and every
outcome, and writes the captions.

Whose numbers are whose:

- NVIDIA's (2026 white paper, "800 VDC Architecture: Industry Alignment and
  Execution", text read December 12, 2026): a moulded-case breaker on a 125 A
  branch may take up to about 20 ms and then needs a redundant feed or extra
  hold-up time; solid-state breakers can isolate in under a millisecond and
  are the preferred long-term device; moulded-case breakers come first;
  converter current limiting is wanted at DC sources. The October 2025 white
  paper shows a solid-state breaker on each feeder busduct. Neither paper
  gives a loop impedance, a bus capacitance, a converter minimum input or a
  rack hold-up time.
- Estimates: every constant in ``fault.py`` marked ``estimate``.
"""

from __future__ import annotations

import math

from . import fault as f
from .anatomy import BUS_VOLTS, CF_BUS_VOLTS
from .leveling import L
from .models import (
    FaultConstant,
    FaultDevice,
    FaultOutcome,
    FaultProvenance,
    FaultResponse,
    FaultRowDevice,
    FaultSample,
    FaultSelectivity,
)

DEFAULT_DEVICE = "mccb"
DEFAULT_ROW = "delayed"
DEFAULT_RIDE_MS = 10.0
#: Hold-up times the page offers. The twin's choices; no rack's is published.
RIDE_CHOICES_MS = (1.0, 10.0, 30.0)
#: Loop inductances the page offers, in uH.
INDUCTANCE_CHOICES_UH = (0.5, 2.0, 10.0)
MIN_INDUCTANCE_UH = 0.5
MAX_INDUCTANCE_UH = 20.0
MAX_RIDE_MS = 100.0

# Sample times: logarithmic from 0.2 us to 60 ms.
_T_FIRST, _T_LAST, _T_COUNT = 2e-7, 60e-3, 150

_DEVICE_LABELS = {
    "sscb": "Solid-state breaker",
    "fuse": "Fuse",
    "mccb": "Moulded-case breaker (MCCB)",
}
_ROW_LABELS = {
    "delayed": "Delayed mechanical row breaker",
    "solid-state": "Solid-state row breaker",
}


def _sig(x: float, digits: int = 6) -> float:
    """Round to ``digits`` significant figures, so the wire is stable."""
    if x == 0 or not math.isfinite(x):
        return 0.0
    return round(x, digits - 1 - int(math.floor(math.log10(abs(x)))))


def _time(seconds: float) -> str:
    if seconds < 1e-3:
        return f"{seconds * 1e6:.0f} µs"
    return f"{seconds * 1e3:.0f} ms" if seconds >= 0.01 else f"{seconds * 1e3:.2f} ms"


def _amps(amps: float) -> str:
    return f"{amps / 1e3:.1f} kA" if amps >= 1e3 else f"{amps:.0f} A"


def _sample_times(extra: list[float]) -> list[float]:
    ratio = _T_LAST / _T_FIRST
    grid = [_T_FIRST * ratio ** (k / (_T_COUNT - 1)) for k in range(_T_COUNT)]
    return sorted({*grid, *extra})


def _samples(loop: f.Loop, extra: list[float]) -> list[FaultSample]:
    out = []
    for t in _sample_times(extra):
        v = f.bus_volts_at(t, loop)
        out.append(FaultSample(
            t=_sig(t),
            current_amps=_sig(f.current_amps(t, loop)),
            stiff_bus_amps=_sig(f.stiff_bus_amps(t, loop)),
            bus_volts=_sig(v),
            row_volts=_sig(v * f.BRANCH_SHARE.value),
        ))
    return out


def _device_note(device: str) -> str:
    if device == "sscb":
        return L(
            novice="A switch made of electronics, with no moving contacts. It "
                   "notices the rush of current and cuts it off in millionths "
                   "of a second. The 10 millionths used here is this twin's "
                   "estimate; NVIDIA says only less than a thousandth of a second.",
            plain="A breaker made of power transistors. It detects the fault "
                  "electronically and opens long before the current reaches its "
                  "peak. The 10 µs is an estimate; NVIDIA says only that these "
                  "clear in under a millisecond.",
            standard="Opens electronically while the current is still climbing. "
                     "10 µs is this twin's estimate; NVIDIA's 2026 white paper "
                     "says sub-millisecond, and calls it the preferred "
                     "long-term device.",
            technical="Electronic trip on the rising edge. 10 µs assumed "
                      "(NVIDIA: sub-millisecond); preferred long-term device.",
            expert="SSCB, 10 µs assumed; NVIDIA: sub-ms.",
        )
    if device == "fuse":
        return L(
            novice="A strip of metal that melts when too much current passes "
                   "through it. How long that takes depends on how fast the "
                   "current climbs. Its rating here is this twin's estimate.",
            plain="A fuse opens after a fixed dose of heat, the current squared "
                  "added up over time. A steeper fault fills the dose sooner. "
                  "The rating is an estimate.",
            standard="Clears when the integral of i squared reaches its rating "
                     "(50,000 A²s, an estimate), so its time depends on the "
                     "loop: a steeper rise melts it sooner.",
            technical="Total-clearing I²t of 5e4 A²s assumed; clearing time "
                      "follows from di/dt.",
            expert="I²t = 5e4 A²s (est.); arcing time folded in.",
        )
    return L(
        novice="The ordinary breaker, with contacts that spring apart. It is "
               "easy to buy and slow: NVIDIA says up to about 20 thousandths "
               "of a second on a small branch like this one.",
        plain="A conventional mechanical breaker. NVIDIA expects it first, and "
              "says it may take up to about 20 ms, so the rack needs a second "
              "feed or enough stored energy to wait.",
        standard="NVIDIA expects it to be the first branch device. Its 2026 "
                 "white paper gives up to about 20 ms at the 125 A branch and "
                 "says that needs feed redundancy or extra hold-up time.",
        technical="Day-1 branch device; up to ~20 ms at 125 A (NVIDIA), hence "
                  "redundant feed or added hold-up.",
        expert="MCCB ≤ ~20 ms (NVIDIA); redundancy or hold-up required.",
    )


def _summary(o: f.Outcome) -> str:
    device = _DEVICE_LABELS[o.device].split(" (")[0].lower()
    cleared = _time(o.clear_seconds)
    ride = f"{o.ride_ms:g} ms"
    if not o.selective:
        branch = _time(f.branch_trip_seconds(o.device, f.loop_for(BUS_VOLTS, _L_UH[0])))
        return L(
            novice=f"Too slow. The {device} on the broken branch needs "
                   f"{branch}, but the bigger breaker that feeds the whole row "
                   f"gives up after {cleared}. It switches off the row, and the "
                   "three healthy racks lose power along with the broken one.",
            plain=f"Not selective. The {device} needs {branch}, the row breaker "
                  f"trips at {cleared}, and the whole row loses its feed. No "
                  "hold-up time saves the healthy racks.",
            standard=f"Non-selective: the {device} needs {branch} and the row "
                     f"breaker opens at {cleared}, taking the feed from all "
                     "three healthy racks on the row.",
            technical=f"Non-selective: branch {branch} > row {cleared}; row "
                      "feeder lost, 3 healthy racks dropped.",
            expert=f"Branch {branch}, row {cleared}: row opens.",
        )
    low = f"{o.below_min_ms:.2f} ms" if o.below_min_ms < 10 else f"{o.below_min_ms:.0f} ms"
    if o.racks_down:
        return L(
            novice=f"Only the broken branch is switched off, after {cleared}. "
                   f"But the healthy racks were short of voltage for {low}, "
                   f"longer than the {ride} they can coast on stored energy, so "
                   "all three stop.",
            plain=f"The branch opens at {cleared} and the row stays on, but the "
                  f"healthy racks were below their minimum voltage for {low}. "
                  f"With {ride} of hold-up they drop out.",
            standard=f"Selective, but too slow: the branch clears at {cleared} "
                     f"and the three healthy racks sit below their minimum for "
                     f"{low}, longer than their {ride} of hold-up.",
            technical=f"Selective; undervoltage {low} > {ride} hold-up, 3 racks "
                      "dropped.",
            expert=f"Selective; UV {low} > {ride}: 3 down.",
        )
    return L(
        novice=f"Only the broken branch is switched off, after {cleared}. The "
               f"healthy racks were short of voltage for {low}, well inside the "
               f"{ride} they can coast on stored energy, so they carry on.",
        plain=f"The branch opens at {cleared} and the row stays on. The healthy "
              f"racks were below their minimum for {low}, within their {ride} "
              "of hold-up, and ride through.",
        standard=f"Selective: the branch clears at {cleared}, the three healthy "
                 f"racks are below their minimum for {low}, and {ride} of "
                 "hold-up carries them through.",
        technical=f"Selective; undervoltage {low} within {ride} hold-up, 0 "
                  "racks dropped.",
        expert=f"Selective; UV {low} < {ride}: row holds.",
    )


#: The inductance ``_summary`` is being written for. Set and read inside one
#: call of :func:`fault_response`; a list so no ``global`` is needed.
_L_UH = [f.LOOP_INDUCTANCE_UH.value]


def _outcome(o: f.Outcome, summary: str) -> FaultOutcome:
    return FaultOutcome(
        device=o.device,
        row=o.row,
        ride_ms=o.ride_ms,
        clear_seconds=_sig(o.clear_seconds),
        cleared_by=o.cleared_by,
        selective=o.selective,
        peak_amps=_sig(o.peak_amps),
        let_through=_sig(o.i2t),
        bus_volts=_sig(o.bus_volts),
        row_volts=_sig(o.row_volts),
        below_minimum_ms=_sig(o.below_min_ms),
        racks_down=o.racks_down,
        summary=summary,
    )


def fault_response(
    device: str = DEFAULT_DEVICE,
    inductance_uh: float = f.LOOP_INDUCTANCE_UH.value,
    ride_ms: float = DEFAULT_RIDE_MS,
    row: str = DEFAULT_ROW,
) -> FaultResponse:
    loop = f.loop_for(BUS_VOLTS, inductance_uh)
    cf = f.loop_for(CF_BUS_VOLTS, inductance_uh)
    _L_UH[0] = inductance_uh

    devices = []
    for d in f.BRANCH_DEVICES:
        t = f.branch_trip_seconds(d, loop)
        v = f.bus_volts_at(t, loop)
        devices.append(FaultDevice(
            id=d,
            label=_DEVICE_LABELS[d],
            trip_seconds=_sig(t),
            peak_amps=_sig(f.peak_through(t, loop)),
            amps_at_trip=_sig(f.current_amps(t, loop)),
            let_through=_sig(f.i2t_a2s(t, loop)),
            bus_volts=_sig(v),
            row_volts=_sig(v * f.BRANCH_SHARE.value),
            estimate=d != "mccb",
            note=_device_note(d),
        ))

    rides = sorted({*RIDE_CHOICES_MS, float(ride_ms)})
    outcomes, selected = [], None
    for d in f.BRANCH_DEVICES:
        for r in f.ROW_DEVICES:
            for ride in rides:
                o = f.clear(d, r, ride, inductance_uh, BUS_VOLTS)
                built = _outcome(o, _summary(o))
                outcomes.append(built)
                if (d, r, ride) == (device, row, float(ride_ms)):
                    selected = built

    marks = [d.trip_seconds for d in devices] + [f.row_trip_seconds(r) for r in f.ROW_DEVICES]
    t_peak = f.peak_seconds(loop)
    empty = f.bus_empty_seconds(loop)

    return FaultResponse(
        device=device,
        row=row,
        ride_ms=float(ride_ms),
        inductance_uh=float(inductance_uh),
        inductance_choices_uh=list(INDUCTANCE_CHOICES_UH),
        ride_choices_ms=list(RIDE_CHOICES_MS),
        bus_volts=BUS_VOLTS,
        min_volts=f.CONVERTER_MIN_VOLTS.value,
        slope_amps_per_us=_sig(f.initial_slope_a_per_s(loop) * 1e-6),
        cf_slope_amps_per_us=_sig(f.initial_slope_a_per_s(cf) * 1e-6),
        cf_bus_volts=CF_BUS_VOLTS,
        prospective_amps=_sig(loop.volts / loop.ohms),
        peak_amps=_sig(f.current_amps(t_peak, loop)),
        peak_seconds=_sig(t_peak),
        bus_empty_seconds=_sig(empty),
        stored_joules=_sig(0.5 * loop.farads * loop.volts**2),
        neighbour_racks=int(f.NEIGHBOUR_RACKS.value),
        samples=_samples(loop, marks),
        devices=devices,
        row_devices=[
            FaultRowDevice(id=r, label=_ROW_LABELS[r], trip_seconds=f.row_trip_seconds(r))
            for r in f.ROW_DEVICES
        ],
        selectivity=[
            FaultSelectivity(
                device=d, row=r,
                selective=f.branch_trip_seconds(d, loop) < f.row_trip_seconds(r),
            )
            for d in f.BRANCH_DEVICES for r in f.ROW_DEVICES
        ],
        outcomes=outcomes,
        selected=selected,
        constants=[FaultConstant(**c._asdict()) for c in f.CONSTANTS],
        intro_title="A short circuit on the 800 V bus",
        intro=L(
            novice="Suppose a metal tool or a broken part joins the two sides "
                   "of the 800 volt supply to one rack. Current rushes in, "
                   "faster every millionth of a second, and the voltage that "
                   "the neighbouring racks share drops at once. Something has "
                   "to cut off the broken branch before the healthy racks run "
                   "out of stored energy. NVIDIA has published no protection "
                   "design for its Kyber rack, so this is a simple calculation "
                   "with assumed values.",
            plain="A short on one rack's 800 V feed makes current climb by "
                  "hundreds of amps every microsecond and pulls down the "
                  "voltage the whole row shares. The race is between the "
                  "breaker and the healthy racks' stored energy. NVIDIA has "
                  "published no protection design for Kyber; this is a "
                  "first-order estimate.",
            standard="Direct current has no zero crossing, so a fault climbs "
                     "until something opens it. Here one rack's branch is "
                     "shorted and three healthy racks share the row. The "
                     "question is how much current each kind of device lets "
                     "through, and whether only the faulty branch opens. "
                     "NVIDIA has published no protection design for Kyber: "
                     "this is a first-order bound on a simple circuit, not a "
                     "protection study.",
            technical="Bolted branch fault on an 800 V bus modelled as a series "
                      "RLC discharge. Compares let-through, row undervoltage "
                      "and grading for three branch devices. No Kyber "
                      "protection design is published; first-order bound only.",
            expert="Bolted fault, RLC discharge, 3 branch × 2 row devices. "
                   "First-order; nothing Kyber-specific published.",
        ),
        caption_current=L(
            novice="Fault current against time. The time axis is stretched so "
                   "that millionths and thousandths of a second both fit. Each "
                   "dot is where one kind of breaker would cut the current. "
                   "The dashed line is what the current would do if the supply "
                   "voltage never dropped. The current dies away once the "
                   "store is empty, because this sum adds no power from the "
                   "supply.",
            plain="Fault current on a logarithmic time axis. Dots mark where "
                  "each branch device opens. The dashed line assumes the bus "
                  "never sags, so it is an upper bound. The solid line falls once "
                  "the capacitors empty, as no supply feed is modelled.",
            standard="Fault current, logarithmic time. The dots are the three "
                     "branch devices' trip points. The dashed curve is "
                     "(V/R)(1 − e^(−tR/L)), which holds only until the bus "
                     "capacitors start to empty. The solid curve then decays, "
                     "because no rectifier current is modelled.",
            technical="i(t), log time, with device trip points. Dashed: "
                      "stiff-bus RL bound; solid: RLC with diode clamp.",
            expert="i(t); dashed stiff-bus RL, solid clamped RLC.",
        ),
        caption_voltage=L(
            novice="Voltage against time. The top line is the energy store "
                   "that feeds the row. The lower line is what the "
                   "neighbouring racks actually see while the short is there. "
                   "Below the marked line their power converters stop working "
                   "and they must rely on what they have stored.",
            plain="The bus voltage and the voltage at the neighbours' tap. The "
                  "tap drops to half the bus the moment the fault starts. Below "
                  "the converter minimum a rack runs only on hold-up.",
            standard="Bus capacitor voltage, and the voltage at the row's tap "
                     "point, which is half of it for as long as the fault is "
                     "on (an assumed split of the loop). Below the converter "
                     "minimum a neighbouring rack is running on hold-up.",
            technical="v_bus and v_tap = 0.5 v_bus (assumed loop split), "
                      "against converter minimum input.",
            expert="v_bus, v_tap, V_min.",
        ),
        selectivity_note=L(
            novice="A good design switches off only the broken branch. That "
                   "works when the branch breaker is quicker than the one "
                   "feeding the row.",
            plain="Selective means the branch opens first and the row stays "
                  "on. If the branch is slower than the row breaker, the row "
                  "opens too.",
            standard="Selective when the branch device clears before the row "
                     "device's trip delay runs out; otherwise the row opens "
                     "too. NVIDIA's October 2025 design puts a solid-state "
                     "breaker on each feeder, and a slower branch breaker "
                     "under it would have to be graded against it.",
            technical="Selective iff branch clearing < row delay. Delays "
                      "assumed; no coordination curves are published.",
            expert="t_branch < t_row; delays assumed.",
        ),
        provenance=[
            FaultProvenance(
                basis="nvidia",
                title="NVIDIA's",
                text="Up to about 20 ms for a moulded-case branch breaker, "
                     "needing a redundant feed or extra hold-up; under a "
                     "millisecond for solid-state breakers; moulded-case "
                     "breakers first and solid-state later; current limiting "
                     "wanted at DC sources. From its 2026 white paper.",
            ),
            FaultProvenance(
                basis="computed",
                title="Computed here",
                text="Current, let-through I²t, voltage sag, time below the "
                     "minimum and selectivity, from a series circuit of "
                     "inductance, resistance and capacitance.",
            ),
            FaultProvenance(
                basis="illustrative",
                title="Estimates",
                text="Loop inductance and resistance, bus capacitance, the tap "
                     "split, converter minimum input, recharge current, fuse "
                     "rating, solid-state and row trip times, hold-up time and "
                     "four racks to a row. No data sheet was opened.",
            ),
        ],
        limits=[
            L(standard="A first-order bound, not a protection study. Arc "
                       "resistance and interruption time are left out.",
              plain="This is a rough bound, not a protection study. Arcs are "
                    "left out."),
            L(standard="The rectifiers add no current and no converter limits "
                       "it. NVIDIA asks for current limiting at DC sources, "
                       "which would lower every figure here.",
              plain="The power source is not modelled feeding the short. "
                    "Current limiting there would lower these numbers."),
            L(standard="A redundant second feed, which NVIDIA names as one "
                       "answer to a slow breaker, is not modelled.",
              plain="A rack with a second feed could survive a slow breaker. "
                    "That is not modelled."),
            L(standard="The 54 V figure is the same loop at 54 V, to compare "
                       "slopes. A real 54 V rack has a different loop.",
              plain="The 54 V number uses the same wiring at the lower voltage, "
                    "only to compare."),
        ],
    )
