"""``GET /api/ring-lock``: why liquid, asked of a model (DCI-238).

Pure data built once at import from ``ring.py``, ``package_thermal.py`` and
``lock.py``. NVIDIA gives its reason for liquid in words (the rings shift
with temperature) and publishes no ring, heater, package or lock figure, so
every number here is a model of a ring from the open literature in a package
of estimated resistances, and the prose says so.
"""

from __future__ import annotations

import math

from .engine import CPO_PATH, PORTS, lanes, optics_watts
from .leveling import L
from .lock import (
    LOOP_HZ,
    all_lanes,
    lag_kelvin,
    loop_hz_needed,
    mechanisms,
    settling_to_hz,
)
from .models import (
    CurvePoint,
    HeaterRow,
    MechanismBar,
    RingCase,
    RingConstantRow,
    RingLockResponse,
    RingPowerRow,
    RingSource,
    RingSweepRow,
)
from .package_thermal import AIR, LIQUID, band, ramp, sink_for_band
from .ring import (
    BEST_X,
    Ring,
    bias_offset,
    flip_kelvin,
    heater_mw_for,
    linewidth,
    penalty_at,
    reach_kelvin,
    red_side_power_limit,
    stiffness,
    tolerance_kelvin,
)
from .ring_constants import CONSTANTS, SOURCES

LANES = lanes(PORTS)
BUDGET_W = optics_watts(CPO_PATH, PORTS)

DEFAULT_RING = Ring()
#: (id, label, ring, note).
RINGS: list[tuple[str, str, Ring, str]] = [
    (
        "lateral", "Lateral ring, 256 Gb/s", DEFAULT_RING,
        "The default. A published ring with the 0 to 8 mW heater range its "
        "authors call typical.",
    ),
    (
        "z-shaped", "Z-shaped ring, 200 Gb/s",
        Ring(q=3_700, heater=73, heater_max=32),
        "Another published ring from the same review, at this switch's lane "
        "rate, with a heater shown to 32 mW. Its long reach carries the air "
        "band too.",
    ),
    (
        "textbook", "Textbook ring, Q 5,000",
        Ring(q=5_000, drift=60, heater=250, heater_max=10, bias_x=BEST_X,
             bus_mw=0),
        "Round numbers with no self-heating, biased at the steepest point. "
        "Its 1.26 K to the flip is the smallest of the three. A Q of 5,000 "
        "is a narrow notch for 200 Gb/s on one lane: light leaves it at about "
        "46 GHz, against 62 and 92 GHz for the review's two rings.",
    ),
]

#: Assumed free spectral range for the heater table's last row, in nm. The
#: review gives 11.1 nm for its lateral ring.
FSR_NM = 11.1

_R = DEFAULT_RING
_LIQ, _AIR = band(LIQUID), band(AIR)
_REACH = reach_kelvin(_R)

#: The steepest ramp in the estimates' own ranges: the near path at its
#: strongest and quickest, the cold plate at its strongest and quickest.
WORST_PACKAGE = LIQUID.with_(
    near=CONSTANTS["near_k_per_w"].high, near_tau=CONSTANTS["near_tau_s"].low,
    sink=CONSTANTS["sink_k_per_w_liquid"].high,
    sink_tau=CONSTANTS["sink_tau_s_liquid"].low,
)
_WORST_RAMP = ramp(WORST_PACKAGE)


def _db(x: float) -> float | None:
    return None if math.isinf(x) else round(x, 3)


def _bars(r: Ring) -> list[MechanismBar]:
    liq, air = mechanisms(r, LIQUID, BUDGET_W), mechanisms(r, AIR, BUDGET_W)
    full = LANES * r.heater_max / 1000
    tol = tolerance_kelvin(r, 0.5, cooling=True)
    return [
        MechanismBar(
            id="watts", label="Heater watts", unit="W",
            limit=BUDGET_W, limit_label="the optics budget",
            liquid=round(full, 2), air=round(full, 2),
            liquid_share=round(liq.watts, 4), air_share=round(air.watts, 4),
            basis=(
                f"Every one of the {LANES} heaters flat out at "
                f"{r.heater_max:g} mW, against {BUDGET_W} W: the most they "
                "can ever draw, in either build."
            ),
        ),
        MechanismBar(
            id="lag", label="Lock lag", unit="K",
            limit=round(tol, 2), limit_label="0.5 dB lost on the cooling side",
            liquid=round(lag_kelvin(ramp(LIQUID)), 4),
            air=round(lag_kelvin(ramp(AIR)), 4),
            liquid_share=round(liq.lag, 4), air_share=round(air.lag, 4),
            basis=(
                f"How far an assumed {LOOP_HZ:g} Hz loop trails the steepest "
                "ramp after all traffic stops or starts at once."
            ),
        ),
        MechanismBar(
            id="reach", label="Temperature band", unit="K",
            limit=round(reach_kelvin(r), 1), limit_label="the heaters' reach",
            liquid=round(_LIQ, 1), air=round(_AIR, 1),
            liquid_share=round(liq.reach, 4), air_share=round(air.reach, 4),
            basis=(
                "Coldest to hottest the ring gets in service, against the "
                "widest band a 0 mW to full heater can cancel for every "
                "ring, after the spread they were made with."
            ),
        ),
    ]


def _curve(r: Ring) -> list[CurvePoint]:
    cold = r.with_(bus_mw=0)
    return [
        CurvePoint(
            kelvin=k / 2,
            heated=_db(penalty_at(r, k / 2)), unheated=_db(penalty_at(cold, k / 2)),
        )
        for k in range(-32, 33)
    ]


def air_extremes(r: Ring) -> tuple[int, int, int]:
    """Rings out of range, faded and flipped in the air build, at whichever
    end of its band is worse for each."""
    ends = [all_lanes(r, s * _AIR / 2) for s in (-1, 1)]
    return (
        max(e.out_of_range for e in ends),
        max(e.faded for e in ends),
        max(e.flipped for e in ends),
    )


def _case(rid: str, label: str, r: Ring, note: str) -> RingCase:
    out, faded, flipped = air_extremes(r)
    return RingCase(
        id=rid, label=label, note=note,
        linewidth_pm=round(linewidth(r)), bias_pm=round(bias_offset(r)),
        flip_k=round(flip_kelvin(r), 2),
        flip_k_unheated=round(flip_kelvin(r.with_(bus_mw=0)), 2),
        reach_k=round(reach_kelvin(r), 1),
        stiffness=round(stiffness(r, r.bias_x), 2),
        red_side_limit_mw=round(red_side_power_limit(r), 2),
        air_out_of_range=out, air_faded=faded, air_flipped=flipped,
        mechanisms=_bars(r), curve=_curve(r),
    )


def _power_row(bus: float) -> RingPowerRow:
    r = _R.with_(bus_mw=bus)
    out, faded, flipped = air_extremes(r)
    return RingPowerRow(
        bus_mw=bus, flip_k=round(flip_kelvin(r), 2),
        tolerance_cooling_k=round(tolerance_kelvin(r, 0.5, True), 2),
        tolerance_warming_k=round(tolerance_kelvin(r, 0.5, False), 2),
        air_out_of_range=out, air_faded=faded, air_flipped=flipped,
    )


def sweep_row(q: int, drift: int) -> RingSweepRow:
    r = _R.with_(q=q, drift=drift, bus_mw=0, bias_x=BEST_X)
    return RingSweepRow(
        q=q, drift_pm_per_k=drift,
        flip_k_unheated=round(flip_kelvin(r), 2),
        reach_k=round(reach_kelvin(r), 1),
        loop_hz_needed=round(
            loop_hz_needed(_WORST_RAMP, tolerance_kelvin(r, 0.5, True)), 1),
        watts_share=round(mechanisms(r, LIQUID, BUDGET_W).watts, 4),
        liquid_reach_share=round(mechanisms(r, LIQUID, BUDGET_W).reach, 3),
        air_reach_share=round(mechanisms(r, AIR, BUDGET_W).reach, 3),
    )


SWEEP = [sweep_row(q, k) for q in (3_000, 5_000, 8_000) for k in (50, 60, 80)]


def _heater_row(label: str, mw: float) -> HeaterRow:
    watts = LANES * mw / 1000
    return HeaterRow(
        label=label, mw_per_ring=round(mw, 2), watts_all_rings=round(watts, 2),
        budget_share=round(watts / BUDGET_W, 4), within_range=mw <= _R.heater_max,
    )


_OUT, _FADED, _FLIPPED = air_extremes(_R)
_WORST_AIR_DB = max(all_lanes(_R, s * _AIR / 2).worst_penalty_db for s in (-1, 1))
_LOW = _power_row(2)
_DARK = _power_row(0)
_Z = RINGS[1][2]
_WORST_HZ = max(row.loop_hz_needed for row in SWEEP)
_FULL_W = LANES * _R.heater_max / 1000
_FULL_Z_W = LANES * _Z.heater_max / 1000

RING_LOCK = RingLockResponse(
    title="Why liquid: what a ring model says",
    summary=L(
        novice=(
            "NVIDIA says this switch is cooled by liquid because its "
            "modulators, tiny rings of silicon, drift when they warm or cool. "
            "It does not say how far or why that is hard to live with. This "
            "panel tests three possible reasons with a model. Does the "
            "power for the little heaters that tune the rings add up? Can "
            "the control that steers those heaters keep up? Or does the "
            "temperature move further than a heater can follow? None of the "
            "numbers is NVIDIA's. The ring comes from a published review and "
            "the cooling figures are guesses you can read below."
        ),
        plain=(
            "NVIDIA's reason for liquid is that micro-ring modulators shift "
            "with temperature. It publishes no figures for them. This panel "
            "puts a ring from a published review into a package with "
            "estimated cooling, and checks three reasons temperature could "
            "be hard: the heaters' power, the speed of the control loop, and "
            "how wide a temperature band a heater can cancel."
        ),
        standard=(
            "NVIDIA's stated reason for liquid is the micro-ring "
            "modulators, which shift with temperature. It publishes no ring, "
            "heater or lock figure. This panel runs a published ring in a "
            "package of estimated thermal resistances and asks which of "
            "three mechanisms is nearest its limit: heater watts, lock lag, "
            "or the temperature band against the heaters' reach. None of the "
            "numbers is NVIDIA's."
        ),
        technical=(
            "A Lorentzian notch with self-heating, a two-path package lag "
            "and a type-1 heater loop with saturation, run for liquid and "
            "for air. Ring constants are from a 2026 review; resistances, "
            "time constants and loop bandwidth are estimates. Nothing here "
            "is an NVIDIA figure."
        ),
        expert=(
            "Lorentzian + self-heating, two-path RC, saturating type-1 loop. "
            "Literature ring, estimated package. Not NVIDIA's numbers."
        ),
    ),
    verdict=L(
        novice=(
            "On these numbers, power is not the reason: all the heaters "
            f"together can draw {_FULL_W:.1f} watts out of {BUDGET_W}. Speed "
            "is not the reason either: the control is far quicker than the "
            "chips can warm up. What runs out is how far a heater can "
            "reach. A heater can add heat but it cannot cool. With liquid "
            f"the rings move through about {_LIQ:.0f} degrees in service, "
            f"well inside the {_REACH:.0f} a heater can cancel. With air "
            f"they would move through about {_AIR:.0f}, and every one of the "
            f"{_OUT} rings would come to the end of its heater. Even then "
            "no ring fails at full light, because the light itself warms "
            "the ring and steadies it. With less light some do. A ring with "
            "a stronger heater would cope with air, so the answer turns on "
            "a part NVIDIA has not described."
        ),
        standard=(
            f"Not watts: {LANES} heaters flat out draw {_FULL_W:.1f} W, "
            f"{_FULL_W / BUDGET_W:.1%} of the {BUDGET_W} W optics budget, and "
            f"{_FULL_Z_W / BUDGET_W:.1%} with the 32 mW heater. Not speed: "
            f"the steepest ramp in the estimates' range needs a {_WORST_HZ:.0f} "
            "Hz loop at worst, and one published lock settles in 200 µs, about "
            "800 Hz (another answers in 60 ms, about 2.7 Hz, and would be "
            "too slow in that corner). What "
            "runs out first is reach. A heater adds heat and cannot remove "
            f"it, so it cancels a band of {_REACH:.1f} K. Liquid holds the "
            f"rings to about {_LIQ:.1f} K and air to about {_AIR:.1f} K, "
            f"where all {_OUT} rings hit an end of their heater. At this "
            f"optical power that costs {_WORST_AIR_DB:.2f} dB and no lane, "
            "because the light's own heating steadies a blue-side ring; at "
            f"2 mW it fades {_LOW.air_faded} lanes, and with no self-heating "
            f"it flips {_DARK.air_flipped}. The conclusion holds only for a "
            "short heater: the 32 mW ring follows the air band whole."
        ),
        expert=(
            f"Watts {_FULL_W / BUDGET_W:.1%}, lag negligible (worst case "
            f"{_WORST_HZ:.0f} Hz), reach binds: {_REACH:.1f} K against "
            f"{_LIQ:.1f} liquid, {_AIR:.1f} air. Air: {_OUT} rings saturated, "
            f"{_WORST_AIR_DB:.2f} dB at 11.3 mW. Reverses with a 32 mW heater."
        ),
    ),
    basis=(
        "A model of a published ring in an estimated package. NVIDIA "
        "publishes no Q, heater, bias, optical power or lock figure for its "
        "modulator."
    ),
    lanes=LANES,
    budget_watts=BUDGET_W,
    liquid_band_k=round(_LIQ, 2),
    air_band_k=round(_AIR, 2),
    liquid_sink_at_reach=round(sink_for_band(LIQUID, _REACH), 4),
    air_sink_at_reach=round(sink_for_band(AIR, _REACH), 4),
    worst_ramp_k_per_s=round(_WORST_RAMP, 1),
    cases=[_case(*row) for row in RINGS],
    power_rows=[_power_row(b) for b in (0, 2, 5, 11.3)],
    sweep=SWEEP,
    heater_rows=[
        _heater_row("10 K swing", heater_mw_for(_R, 10)),
        _heater_row("20 K swing", heater_mw_for(_R, 20)),
        _heater_row("40 K swing", heater_mw_for(_R, 40)),
        _heater_row(
            "a whole free spectral range, 11.1 nm", FSR_NM * 1000 / _R.heater),
    ],
    assumptions=[
        (
            "Warming moves a ring away from the laser and cooling moves it "
            "toward it, because the bias is on the blue side, where the "
            "light's own heating steadies the ring. The dangerous direction "
            "is cooling: traffic stopping, not starting."
        ),
        (
            "The margin to the flip is what the lock stands between, not "
            "something the trace spends: it is how far an unlocked ring "
            "could cool."
        ),
        (
            "The largest swing is every port of an ASIC going from full "
            "traffic to none at once. The share of power that follows "
            "traffic is from a talk about an unnamed chip."
        ),
        (
            "Each ring is set up at the middle of its build's band with its "
            "heater near the middle of its range, the kindest choice for "
            "air. No ring is set up again in service."
        ),
        (
            "NVIDIA's manual lets this switch run on coolant from 17 to "
            f"45 °C. That 28 K is wider than the default ring's {_REACH:.1f} "
            "K, so NVIDIA's rings must reach further than this one or be set "
            "up at the supply they get. Neither is published."
        ),
        (
            "The penalty is the notch's small-signal slope. Pattern effects, "
            "drive chirp, ageing, crosstalk between heaters and the "
            "receiver are left out."
        ),
    ],
    constants=[
        RingConstantRow(
            label=c.label, unit=c.unit, value=c.value, low=c.low, high=c.high,
            estimated=c.estimated, source=c.source, url=c.url,
        )
        for c in CONSTANTS.values()
    ],
    sources=[RingSource(label=a, url=b, settles=c) for a, b, c in SOURCES],
)

#: Two demonstrated locks, as bandwidths: what the needed loop is held to.
DEMONSTRATED_LOOP_HZ = (settling_to_hz(0.060), settling_to_hz(200e-6))
