"""The ``thermal`` scenario (DCI-238): traffic stops, then returns, and the
rings are followed through it in this switch and in an air-cooled one.

Pure, under the engine's rules. No part fails. The same functions
(``ring.py``, ``package_thermal.py``, ``lock.py``) are run for both builds;
only the cooler's resistance, its time constant and the supply's swing
differ. The ring numbers ride in ``LightState.thermal``, which no other
trace carries. All of them are the model's and none is NVIDIA's.
"""

from __future__ import annotations

import math

from .engine import (
    CPO_PATH,
    OSAS,
    PLUGGABLE_PATH,
    PORTS,
    cf_lasers,
    electrical_loss_db,
    lasers,
    optics_watts,
    transceivers_in,
)
from .leveling import L
from .lock import all_lanes, lag_kelvin
from .models import LightState, RingSide, RingThermal
from .package_thermal import AIR, LIQUID, Package, asic_watts, band, ramp, risen, swing
from .ring import Ring, flip_kelvin, reach_kelvin

THERMAL = "thermal"
THERMAL_PHASES = [
    "fulltraffic", "trafficstop", "coldsoak", "burst", "hotsoak", "ringledger",
]

#: Seconds after a power step at which the two step phases are read.
LOOK_S = 1
T_FULL, T_STOP, T_COLD, T_BURST, T_HOT, T_LEDGER = 0, 600, 1_500, 2_100, 3_000, 3_600

RING = Ring()


def side(p: Package, kelvin: float, *, full: bool, ramping: bool) -> RingSide:
    rate = ramp(p) if ramping else 0.0
    lag = lag_kelvin(rate)
    s = all_lanes(RING, kelvin, lag)
    return RingSide(
        asic_watts=round(asic_watts() - (0 if full else p.step_watts)),
        kelvin=round(kelvin, 2),
        ramp_k_per_s=round(rate, 2),
        lag_k=round(lag, 4),
        heater_watts=round(s.heater_watts, 2),
        lanes_out_of_range=s.out_of_range,
        lanes_faded=s.faded,
        lanes_flipped=s.flipped,
        worst_penalty_db=(
            None if math.isinf(s.worst_penalty_db) else round(s.worst_penalty_db, 3)
        ),
        ring_lock_margin_k=round(s.flip_margin_k, 2),
    )


def kelvin_at(p: Package, phase: str) -> float:
    """Where the ring is against its set-up temperature, the band's middle."""
    half, edge = swing(p) / 2, band(p) / 2
    return {
        "fulltraffic": half,
        "trafficstop": half - risen(p, LOOK_S),
        "coldsoak": -edge,
        "burst": -edge + risen(p, LOOK_S),
        "hotsoak": edge,
        "ringledger": edge,
    }[phase]


def both(phase: str) -> RingThermal:
    full = phase not in ("trafficstop", "coldsoak")
    ramping = phase in ("trafficstop", "burst")
    return RingThermal(
        liquid=side(LIQUID, kelvin_at(LIQUID, phase), full=full, ramping=ramping),
        air=side(AIR, kelvin_at(AIR, phase), full=full, ramping=ramping),
    )


def _step(step: int, phase: str, label: str, description: str, now: int,
          regions: list[str], cost: int = 1) -> LightState:
    rings = both(phase)
    # A port is four lanes; it is down only if a ring in it has flipped, and
    # the liquid build flips none.
    down = math.ceil(rings.liquid.lanes_flipped / 4)
    return LightState(
        step=step, phase=phase, label=label, description=description,
        active_regions=regions,
        ports_up=PORTS - down, ports_down=down, cf_ports_down=0,
        pluggable_transceivers=transceivers_in(CPO_PATH, PORTS),
        cf_pluggable_transceivers=transceivers_in(PLUGGABLE_PATH, PORTS),
        lasers_lit=lasers(), cf_lasers_lit=cf_lasers(PORTS),
        electrical_loss_db=electrical_loss_db(CPO_PATH),
        cf_electrical_loss_db=electrical_loss_db(PLUGGABLE_PATH),
        optics_watts=optics_watts(CPO_PATH, PORTS),
        cf_optics_watts=optics_watts(PLUGGABLE_PATH, PORTS),
        elapsed_seconds=now, cycle_cost=cost, thermal=rings,
    )


def simulate_thermal() -> list[LightState]:
    cold, hot, stop = both("coldsoak"), both("hotsoak"), both("trafficstop")
    shed = round(LIQUID.step_watts)
    reach, flip = reach_kelvin(RING), flip_kelvin(RING)
    optics = list(OSAS)
    return [
        _step(
            0, "fulltraffic", "Full traffic: 576 rings held by their heaters",
            L(
                novice=(
                    "Every lane of light passes a tiny silicon ring that "
                    "switches it on and off. A ring only works at one exact "
                    "colour of light, and that colour shifts when the ring "
                    "warms or cools. So each of the 576 rings has its own "
                    "small heater, and a control that nudges the heater to "
                    "hold the ring in place. The heaters are set near the "
                    "middle of their range. These ring numbers come from a "
                    "model, not from NVIDIA."
                ),
                plain=(
                    "All 144 ports are busy. Each lane has a micro-ring, "
                    "and each ring has a heater and a control loop holding "
                    "it beside the laser's wavelength. The heaters start "
                    "near mid-range. The ring and heat figures here are a "
                    "model's, because NVIDIA publishes none."
                ),
                standard=(
                    "All 576 micro-rings are locked: a heater beside each "
                    "holds its resonance a fixed distance to the red of the "
                    "laser. Each heater was set near the middle of its "
                    "range. The ring, the package and the lock are this "
                    "twin's model, built on a published ring; NVIDIA "
                    "publishes no figure for its own."
                ),
                technical=(
                    "576 rings locked at 0.80 half linewidths, laser on the "
                    "blue side, heaters near mid-range. A literature ring in "
                    "an estimated package; no NVIDIA ring figures exist."
                ),
                expert="576 rings locked blue-side, heaters mid-range. Model, not NVIDIA data.",
            ),
            T_FULL, ["asic", "cooling", *optics],
        ),
        _step(
            1, "trafficstop", f"Traffic stops: {shed} W gone from each ASIC",
            L(
                novice=(
                    "All the data stops at once, as it does between two "
                    "stages of a training job. The switch chip uses less "
                    f"power, about {shed} watts less on this model's guess, "
                    "so everything near it starts to cool. This is the "
                    "dangerous direction. A cooling ring slides toward the "
                    "laser's colour, and if it goes past, it starts sending "
                    "every bit backwards. The control sees it coming and "
                    "turns the heater up. It trails by about a hundredth of "
                    "a degree."
                ),
                plain=(
                    f"Traffic stops and each ASIC sheds about {shed} W. The "
                    "rings start to cool, which moves them toward the laser. "
                    "Past the centre a ring would invert its bits. The "
                    "heaters rise to hold them, trailing by about a "
                    "hundredth of a degree."
                ),
                standard=(
                    f"Every port goes quiet together and each ASIC sheds "
                    f"about {shed} W. Cooling moves a ring toward the laser, "
                    "and past the centre of the notch the slope changes "
                    "sign and the bits invert. This is the steepest ramp, "
                    f"{stop.liquid.ramp_k_per_s:.1f} K/s with liquid, and an "
                    f"assumed 100 Hz lock trails it by "
                    f"{stop.liquid.lag_k:.3f} K. Air is no steeper: its heat "
                    "sink is slower to change."
                ),
                technical=(
                    f"Step of {shed} W per ASIC. Peak ramp "
                    f"{stop.liquid.ramp_k_per_s:.1f} K/s liquid, "
                    f"{stop.air.ramp_k_per_s:.1f} air, mostly the shared path "
                    f"through the package; type-1 lag {stop.liquid.lag_k:.3f} K "
                    "at 100 Hz."
                ),
                expert=(
                    f"-{shed} W step: {stop.liquid.ramp_k_per_s:.1f} K/s, lag "
                    f"{stop.liquid.lag_k:.3f} K."
                ),
            ),
            T_STOP, ["asic", *optics],
        ),
        _step(
            2, "coldsoak", f"Idle and settled: {-cold.liquid.kelvin:.0f} K below set-up",
            L(
                novice=(
                    "The switch has been quiet for a quarter of an hour and "
                    "has settled at its coolest. With liquid the rings are "
                    f"about {-cold.liquid.kelvin:.0f} degrees cooler than "
                    "when they were set up, and the heaters make up the "
                    "difference with room to spare. An air-cooled version "
                    f"would be about {-cold.air.kelvin:.0f} degrees cooler, "
                    "and every heater would already be full on and still not "
                    "warm enough."
                ),
                plain=(
                    "Idle has settled. The rings in this switch are about "
                    f"{-cold.liquid.kelvin:.0f} K below their set-up point "
                    "and the heaters cover it. In the air build they are "
                    f"about {-cold.air.kelvin:.0f} K below, with all "
                    f"{cold.air.lanes_out_of_range} heaters at full power "
                    "and short."
                ),
                standard=(
                    f"The coldest the rings get. With liquid they are "
                    f"{-cold.liquid.kelvin:.1f} K under the set-up point and "
                    f"no heater is at an end of its range. With air they are "
                    f"{-cold.air.kelvin:.1f} K under, and "
                    f"{cold.air.lanes_out_of_range} heaters are at full power "
                    "and still short. The light's own heating takes over "
                    "part of the job: a ring nearer the laser absorbs more "
                    "and warms itself."
                ),
                technical=(
                    f"Band minimum: {cold.liquid.kelvin:.1f} K liquid, "
                    f"{cold.air.kelvin:.1f} air. Air saturates "
                    f"{cold.air.lanes_out_of_range} heaters at maximum; "
                    "blue-side self-heating absorbs most of the remainder."
                ),
                expert=(
                    f"Min {cold.liquid.kelvin:.1f} / {cold.air.kelvin:.1f} K. "
                    f"Air: {cold.air.lanes_out_of_range} saturated high."
                ),
            ),
            T_COLD, ["cooling", *optics], 2,
        ),
        _step(
            3, "burst", "Traffic returns at once: the rings warm",
            L(
                novice=(
                    "The job starts its next stage and every port fills "
                    "again. The chip heats up and the rings slide away from "
                    "the laser's colour. This is the gentler direction: a "
                    "ring that drifts this way sends a weaker signal, not a "
                    "backwards one. The control turns the heaters down to "
                    "make room."
                ),
                plain=(
                    "Every port fills again and the rings warm, moving away "
                    "from the laser. Drift this way weakens the signal "
                    "slowly and never inverts it. The heaters back off."
                ),
                standard=(
                    "An all-reduce starts and every port fills together. The "
                    "rings warm and move away from the laser. That side of "
                    "the notch loses modulation slowly and never changes "
                    "sign. The heaters back off at the same rate they rose, "
                    "with the same small lag."
                ),
                expert="Same ramp, other sign: slow loss, no inversion. Heaters back off.",
            ),
            T_BURST, ["asic", *optics],
        ),
        _step(
            4, "hotsoak", f"Full load on a warm supply: {hot.liquid.kelvin:.0f} K above set-up",
            L(
                novice=(
                    "Now the rings are at their warmest. A heater can add "
                    "heat but it cannot cool, so all it can do is turn down, "
                    "and at zero it has nothing left. In this switch the "
                    "heaters are still well above zero. In an air-cooled "
                    "one all of them would be off, the rings would drift "
                    "free, and each lane would lose part of its signal: up "
                    f"to {hot.air.worst_penalty_db:.2f} decibels on this "
                    "model, which a link can survive."
                ),
                plain=(
                    "The warmest the rings get. A heater can only turn down "
                    "to zero. With liquid there is room left. With air all "
                    f"{hot.air.lanes_out_of_range} heaters are at zero and "
                    "the rings drift, losing up to "
                    f"{hot.air.worst_penalty_db:.2f} dB."
                ),
                standard=(
                    f"The hottest the rings get, {hot.liquid.kelvin:.1f} K "
                    "over set-up with liquid. A heater cannot cool, so below "
                    "0 mW there is nothing to give. Liquid leaves "
                    f"{hot.liquid.heater_watts:.2f} W still in hand across "
                    f"the 576. Air is {hot.air.kelvin:.1f} K over, every "
                    "heater is off, and the rings drift unlocked: up to "
                    f"{hot.air.worst_penalty_db:.2f} dB lost and no lane "
                    "down, at this optical power. With less light the same "
                    "drift costs more."
                ),
                technical=(
                    f"Band maximum: {hot.liquid.kelvin:.1f} K liquid, "
                    f"{hot.air.kelvin:.1f} air. Air saturates every heater at "
                    f"0 mW; unlocked drift costs {hot.air.worst_penalty_db:.2f} "
                    "dB with 11.3 mW in the bus and more with less light."
                ),
                expert=(
                    f"Max {hot.liquid.kelvin:.1f} / {hot.air.kelvin:.1f} K. "
                    f"Air: heaters at 0, {hot.air.worst_penalty_db:.2f} dB."
                ),
            ),
            T_HOT, ["asic", "cooling", *optics], 3,
        ),
        _step(
            5, "ringledger", "What liquid buys: a band the heaters can follow",
            L(
                novice=(
                    "So why liquid? Not to save heater power, which is tiny, "
                    "and not because the control is too slow. On this model "
                    "liquid keeps the rings within a narrow enough range of "
                    "temperature that the heaters never run out. "
                    f"They can cancel about {reach:.0f} degrees. Liquid asks "
                    f"for about {band(LIQUID):.0f} and air for about "
                    f"{band(AIR):.0f}. A stronger heater would change the "
                    "answer, and NVIDIA has not said what its heaters can do."
                ),
                plain=(
                    "On this model liquid is there for the width of the "
                    f"temperature band. The heaters can cancel {reach:.0f} K. "
                    f"Liquid needs {band(LIQUID):.0f} and air "
                    f"{band(AIR):.0f}. Heater power and loop speed are far "
                    "from their limits. NVIDIA's own heater range is not "
                    "published, and a longer one would reverse this."
                ),
                standard=(
                    f"Heater power never mattered and the lock was never "
                    "pressed. The band did: the heaters can cancel "
                    f"{reach:.1f} K, liquid asks for {band(LIQUID):.1f} K and "
                    f"air for {band(AIR):.1f} K. What the lock stands between "
                    f"is {flip:.1f} K of cooling, after which an unlocked "
                    "ring inverts. With a 32 mW heater the air band fits too, "
                    "so on this model the reason rests on a heater range "
                    "NVIDIA does not publish."
                ),
                technical=(
                    f"Reach {reach:.1f} K against bands of {band(LIQUID):.1f} "
                    f"and {band(AIR):.1f} K. Watts under 1% of budget, lag "
                    "under 0.02 K. Reverses with a 32 mW heater; NVIDIA's "
                    "range is unpublished."
                ),
                expert=(
                    f"Reach {reach:.1f} K vs {band(LIQUID):.1f} / "
                    f"{band(AIR):.1f}. Not watts, not lag. Heater range "
                    "unpublished."
                ),
            ),
            T_LEDGER, ["asic", "cooling", *optics], 2,
        ),
    ]
