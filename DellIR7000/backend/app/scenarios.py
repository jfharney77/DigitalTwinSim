"""The opt-in failure trace: a branch leaks under bay 3 at full load, and the
rack answers in one of two orders. Pure: no FastAPI, no IO, no timers.

* ``power-first``: bay 3's load goes to zero, the pumps keep its plates
  flushed while they cool, then its valves close.
* ``valve-first``: its valves close with 60 kW still on the plates, which
  heat until the trays trip themselves.

What was read about the real sequence (2026-12-12). A trade-press article
quotes Dell saying the Integrated Rack Controller and OpenManage respond to
power, thermal or hardware issues by isolating the faulty components and
shutting down impacted nodes:
https://www.techtarget.com/searchdatacenter/news/366643254/Dell-AI-Factory-gets-rack-scale-infrastructure-refresh
Excerpts of Dell's cooling spec sheet, seen only in a search result (the
server refused the file), say iDRAC can be set to power a server down on a
leak:
https://www.delltechnologies.com/asset/ja-jp/products/servers/technical-support/smart-cooling-spec-sheet.pdf
Nothing read gives the order of power and valves. The two orders here are the
twin's comparison, not a description of what Dell's hardware does.

Every thermal constant below is an estimate chosen by the twin. Flashing and
two-phase behaviour in a stagnant plate are not modelled.

The books gain a third term here:
``liquid_watts + air_watts + stored_watts == it_load_watts``.
"""

from __future__ import annotations

import math

from twinkit.viz import ChartSpec, Viz

from .engine import BAYS, MANIFOLDS, simulate
from .leveling import L
from .models import LeakState, PageCopy, Scenario, ThermalState

HEALTHY = "healthy"
LEAK = "branch-leak"
POWER_FIRST = "power-first"
VALVE_FIRST = "valve-first"
ORDERS = (POWER_FIRST, VALVE_FIRST)

LEAK_BAY_INDEX = 2  # bay 3, counting from zero
LEAK_BAY = f"coldplate-{BAYS[LEAK_BAY_INDEX]}"

# Estimates, none from a data sheet.
PLATE_CAPACITY_J_PER_K = 26_000  # copper and trapped coolant, one bay
PLATE_MARGIN_K = 25              # from running temperature to tray trip
PLATE_STEADY_C = 55.0            # plate temperature at full load
COOLANT_C = 40.0                 # what an unheated plate with flow settles to
LEAK_L_PER_MIN = 0.5             # leak rate while the branch is pressurised
DETECT_S = 60                    # leak starts -> rope wet
ACT_S = 5                        # rope wet -> first action
COOLDOWN_S = 30                  # power off -> valves close (power-first)


def trip_seconds(plate_watts: float) -> float:
    """Time for an unflowed plate to use its margin: margin x capacity / power."""
    return PLATE_MARGIN_K * PLATE_CAPACITY_J_PER_K / plate_watts


def plate_time_constant_s(plate_watts: float) -> float:
    """Capacity times the plate-to-coolant resistance implied by the steady rise."""
    return PLATE_CAPACITY_J_PER_K * (PLATE_STEADY_C - COOLANT_C) / plate_watts


def _lost(seconds_pressurised: float) -> float:
    return round(LEAK_L_PER_MIN * seconds_pressurised / 60, 2)


def branch_leak(order: str = POWER_FIRST) -> list[ThermalState]:
    """Five steps: steady, wet rope, first action, bay isolated, carry on."""
    if order not in ORDERS:
        raise ValueError(f"unknown order {order!r}")
    full = simulate()[-1]
    n = len(BAYS)
    bay_load = full.it_load_watts // n
    bay_plate = full.liquid_watts // n
    bay_air = full.air_watts // n
    bay_flow = full.flow_lpm / n
    flow_after = round(full.flow_lpm * (n - 1) / n)
    load_after = full.it_load_watts - bay_load
    liquid_after = full.liquid_watts - bay_plate
    air_after = full.air_watts - bay_air

    all_on = [bay_load] * n
    one_off = [0 if i == LEAK_BAY_INDEX else bay_load for i in range(n)]
    all_flow = [bay_flow] * n
    one_shut = [0.0 if i == LEAK_BAY_INDEX else bay_flow for i in range(n)]

    t0 = full.elapsed_seconds
    t_wet = t0 + DETECT_S
    t_act = t_wet + ACT_S
    bays = [f"coldplate-{b}" for b in BAYS]
    running = ["cdu", "door", "power-shelf", "facility", "sensors", *MANIFOLDS]
    others = [b for b in bays if b != LEAK_BAY]

    def state(step: int, **changes) -> LeakState:
        base = {
            **full.model_dump(),
            "step": step,
            "stored_watts": 0,
            "bay_plate_c": PLATE_STEADY_C,
            "leak_bay": LEAK_BAY,
            "isolated_bays": [],
            "coolant_lost_l": 0.0,
            "bay_load_watts": all_on,
            "bay_flow_lpm": all_flow,
            "cycle_cost": 1,
        }
        return LeakState(**{**base, **changes})

    steady = state(
        0,
        label="Full load, four branches flowing",
        leak_bay=None,
        description=L(
            novice=(
                "The rack is running at full load, 264 kilowatts. Each of its "
                "four bays makes 66 kilowatts of heat: 60 go into liquid "
                "through the metal cooling plates and 6 into the air. The "
                "plates are at about 55 degrees, a figure this example chose."
            ),
            plain=(
                "Steady state at 264 kW. Each bay draws 66 kW, 60 through its "
                "cold plates and 6 through air, with about 99 L/min of coolant. "
                "The plates run at 55 °C (the twin's estimate)."
            ),
            standard=(
                "Steady state at 264 kW and 395 L/min. Each bay carries 66 kW: "
                "60 kW into its cold plates, 6 kW into the air the rear door "
                "catches. The plates sit at 55 °C, an estimate, and hold about "
                "26 kJ per kelvin of heat between their copper and the coolant "
                "inside them, also an estimate."
            ),
            technical=(
                "264 kW, 395 L/min; per bay 60 kW plate + 6 kW air at 98.75 "
                "L/min. Assumed: plate 55 °C, 26 kJ/K copper and coolant per "
                "bay, 25 K margin to tray trip."
            ),
            expert="264 kW. Per bay 60/6 kW. Plate 55 °C, 26 kJ/K, 25 K margin (assumed).",
        ),
    )
    wet = state(
        1,
        phase="leak",
        label="The rope sensor under bay 3 gets wet",
        coolant_lost_l=_lost(DETECT_S),
        elapsed_seconds=t_wet,
        cycle_cost=2,
        active_regions=[*running, *bays],
        description=L(
            novice=(
                "A fitting under bay 3 starts to drip, and the sensing cable in "
                "the tray below gets wet. Nothing else has changed yet. Now "
                "something has to decide what to switch off first: the "
                "electricity to that bay, or the liquid going to it."
            ),
            plain=(
                "The rope sensor under bay 3 wets. Load and flow are still "
                "normal. Two things have to happen, cutting bay 3's power and "
                "closing its valves, and the order matters. The Dell "
                "material that was read does not say which comes first."
            ),
            standard=(
                "The rope sensor in the tray under bay 3 reports wet; the "
                "example leak has run for a minute. Load and flow are still "
                "normal. The bay needs two actions, power off and branch valves "
                "closed. Dell describes leak detection with automated response, "
                "but nothing read says which of the two goes first, so the twin "
                "shows both orders and claims neither is Dell's."
            ),
            technical=(
                "Bay 3 rope wet, 0.5 L lost (assumed 0.5 L/min for 60 s). Load "
                "and flow nominal. Power and valve actions pending; vendor "
                "sequencing not found in anything read."
            ),
            expert="Bay 3 wet. Order of power-off vs valve closure: unpublished as read.",
        ),
    )

    lost_stop_first = _lost(DETECT_S + ACT_S)
    if order == POWER_FIRST:
        tau = plate_time_constant_s(bay_plate)
        cooled = round(
            COOLANT_C + (PLATE_STEADY_C - COOLANT_C) * math.exp(-COOLDOWN_S / tau), 1
        )
        lost_end = _lost(DETECT_S + ACT_S + COOLDOWN_S)
        respond = state(
            2,
            phase="respond",
            label="Bay 3 powered off, pumps still flushing its plates",
            it_load_watts=load_after,
            liquid_watts=full.liquid_watts,
            air_watts=air_after,
            stored_watts=-bay_plate,
            coolant_lost_l=lost_stop_first,
            bay_load_watts=one_off,
            elapsed_seconds=t_act,
            cycle_cost=3,
            active_regions=[*running, *bays],
            description=L(
                novice=(
                    "The electricity to bay 3 is cut first. Its chips stop "
                    "making heat at once, but its metal plates are still warm, "
                    "so the liquid keeps flowing through them and carries that "
                    "stored warmth away. The counter for heat held in the "
                    "plates reads below zero because heat is coming out of them."
                ),
                plain=(
                    "Power goes first. The bay's load drops to zero, and the "
                    "pumps keep coolant moving through its warm plates. At this "
                    "instant the loop still takes 60 kW from them, shown as "
                    "stored heat of minus 60 kW. The drip goes on while they "
                    "cool."
                ),
                standard=(
                    "Power first. Bay 3's load goes to zero, rack load falls to "
                    "198 kW, and the valves stay open. At this instant the warm "
                    "plates still give the coolant 60 kW, so stored heat reads "
                    "minus 60 kW and the liquid figure has not moved. The plate "
                    "temperature can only fall from here. The cost is that the "
                    "branch stays pressurised and keeps leaking."
                ),
                technical=(
                    "Bay 3 load 0, rack 198 kW. Valves open: liquid 240 + air "
                    "18 + stored -60 = 198. Plate time constant 6.5 s from the "
                    "assumed 15 K steady rise over 40 °C coolant."
                ),
                expert="Load off first; stored -60 kW, tau 6.5 s. Branch still leaking.",
            ),
        )
        isolate = state(
            3,
            phase="isolate",
            label="Plates cool, then the bay 3 valves close",
            it_load_watts=load_after,
            liquid_watts=liquid_after,
            air_watts=air_after,
            bay_plate_c=cooled,
            isolated_bays=[LEAK_BAY],
            coolant_lost_l=lost_end,
            bay_load_watts=one_off,
            bay_flow_lpm=one_shut,
            flow_lpm=flow_after,
            elapsed_seconds=t_act + COOLDOWN_S,
            active_regions=["sensors", "cdu", *MANIFOLDS],
            description=L(
                novice=(
                    "Half a minute later the plates are almost down to the "
                    "temperature of the liquid, and only now are the valves to "
                    "bay 3 closed. The drip stops. The plates never got hotter "
                    "than they were while working."
                ),
                plain=(
                    "Thirty seconds on, the plates are at about 40 °C and the "
                    "valves close. The leak stops, having lost more coolant "
                    "than if the valves had closed at once. Flow drops to 296 "
                    "L/min, the share the other three bays need."
                ),
                standard=(
                    "After an assumed 30 s of flushing the plates are at 40.1 "
                    "°C and the branch valves close. Flow falls from 395 to 296 "
                    "L/min, three quarters, the same share as the load. The "
                    "price of this order is coolant on the floor of the tray: "
                    "0.79 L here against 0.54 L if the valves had closed first, "
                    "at the assumed leak rate."
                ),
                technical=(
                    "Valves closed after 30 s, plate 40.1 °C. 296 L/min, 198 kW, "
                    "rise unchanged near 10 K. Lost 0.79 L vs 0.54 L valve-first."
                ),
                expert="Isolated at 40.1 °C. 296 L/min. 0.79 L lost.",
            ),
        )
    else:
        trip = trip_seconds(bay_plate)
        hot = PLATE_STEADY_C + PLATE_MARGIN_K
        rate = bay_plate / PLATE_CAPACITY_J_PER_K
        assert math.isclose(rate * trip, PLATE_MARGIN_K)
        respond = state(
            2,
            phase="respond",
            label="Bay 3 valves closed with 60 kW still on its plates",
            liquid_watts=liquid_after,
            air_watts=full.air_watts,
            stored_watts=bay_plate,
            isolated_bays=[LEAK_BAY],
            coolant_lost_l=lost_stop_first,
            bay_flow_lpm=one_shut,
            flow_lpm=flow_after,
            trip_seconds=round(trip, 1),
            elapsed_seconds=t_act,
            cycle_cost=3,
            active_regions=[*running, *bays],
            description=L(
                novice=(
                    "The valves are closed first, so the drip stops quickly. "
                    "But bay 3 is still switched on and making 60 kilowatts of "
                    "heat in plates that now have no liquid moving through "
                    "them. The heat has nowhere to go but into the metal, which "
                    "warms by more than 2 degrees every second. There are about "
                    "11 seconds before the computers have to shut themselves "
                    "down."
                ),
                plain=(
                    "Valves go first. The leak stops, but the bay still draws "
                    "power, so 60 kW now goes into the stagnant plates: about "
                    "2.3 °C a second. With 25 °C to spare, the trays have about "
                    "11 seconds."
                ),
                standard=(
                    "Valves first. The leak stops and flow drops to 296 L/min, "
                    "but bay 3 is still at full load, so its 60 kW of plate heat "
                    "stays in the metal and trapped coolant, shown as stored "
                    "heat. At the estimated 26 kJ/K that is about 2.3 K a "
                    "second, and the 25 K margin lasts 10.8 s."
                ),
                technical=(
                    "Branch shut under load: 180 + 24 + 60 stored = 264 kW. "
                    "dT/dt = 60 kW / 26 kJ/K = 2.3 K/s; 25 K margin, 10.8 s to "
                    "trip. Boiling in the stagnant plate not modelled."
                ),
                expert="Shut under load: +2.3 K/s, 10.8 s to trip (lumped, single phase).",
            ),
        )
        isolate = state(
            3,
            phase="isolate",
            label="The bay 3 trays trip on temperature",
            it_load_watts=load_after,
            liquid_watts=liquid_after,
            air_watts=air_after,
            bay_plate_c=hot,
            isolated_bays=[LEAK_BAY],
            coolant_lost_l=lost_stop_first,
            bay_load_watts=one_off,
            bay_flow_lpm=one_shut,
            flow_lpm=flow_after,
            trip_seconds=round(trip, 1),
            elapsed_seconds=t_act + round(trip),
            active_regions=["sensors", "cdu", "power-shelf", *MANIFOLDS],
            description=L(
                novice=(
                    "About 11 seconds after the valves closed, the plates are at "
                    "80 degrees and the computers in bay 3 switch themselves off "
                    "to protect the chips. Less liquid was lost, but the "
                    "machines got hot and were stopped abruptly."
                ),
                plain=(
                    "About 11 seconds later the plates reach 80 °C and the trays "
                    "trip. The bay ends up off and isolated, as in the other "
                    "order, but by an emergency stop and with hot plates."
                ),
                standard=(
                    "10.8 s after the valves closed the plates have used their "
                    "25 K and the trays trip themselves. The bay ends where the "
                    "other order leaves it, off and isolated, after a thermal "
                    "trip in place of a planned power-off. It lost 0.54 L of "
                    "coolant, a quarter of a litre less."
                ),
                technical=(
                    "Trip at 80 °C, 10.8 s after closure (assumed threshold). "
                    "Lost 0.54 L. Plate holds 650 kJ above its running temperature."
                ),
                expert="Thermal trip at +10.8 s, plate 80 °C.",
            ),
        )

    end_lost = isolate.coolant_lost_l
    degraded = state(
        4,
        phase="degraded",
        label="Three bays carry on",
        it_load_watts=load_after,
        liquid_watts=liquid_after,
        air_watts=air_after,
        bay_plate_c=isolate.bay_plate_c,
        isolated_bays=[LEAK_BAY],
        coolant_lost_l=end_lost,
        bay_load_watts=one_off,
        bay_flow_lpm=one_shut,
        flow_lpm=flow_after,
        trip_seconds=isolate.trip_seconds,
        elapsed_seconds=isolate.elapsed_seconds + 600,
        active_regions=[*running, *others],
        description=L(
            novice=(
                "Bays 1, 2 and 4 carry on exactly as before, each with the same "
                "heat and the same liquid. The rack now makes 198 kilowatts. Bay "
                "3 waits, switched off and shut out of the loop, for someone to "
                "find the leak."
            ),
            plain=(
                "The other three bays keep their 66 kW and their share of "
                "coolant. The rack runs at 198 kW and 296 L/min until a "
                "technician repairs bay 3."
            ),
            standard=(
                "Bays 1, 2 and 4 are untouched: 66 kW and about 99 L/min each. "
                "The rack runs at 198 kW and 296 L/min, the same 10 K rise, with "
                "the balance exact again and nothing going into storage. This "
                "assumes the CDU turns its pumps down and leaves the other "
                "branches' flow as it was."
            ),
            technical=(
                "198 kW, 296 L/min, per-branch flow held (assumed CDU control). "
                "No flow path through bay 3; its cooling by air is not modelled."
            ),
            expert="3 bays, 198 kW, 296 L/min. Branch flows held (assumed).",
        ),
    )
    return [steady, wet, respond, isolate, degraded]


SCENARIOS = [
    Scenario(
        id=HEALTHY,
        name="Healthy bring-up",
        summary="The loop goes from dry to full load with no fault.",
    ),
    Scenario(
        id=LEAK,
        name="Branch leak at full load",
        summary=L(
            novice=(
                "A drip under bay 3 while the rack is working, and two ways to "
                "answer it: switch the bay off first, or shut its liquid off "
                "first."
            ),
            standard=(
                "A rope sensor under bay 3 gets wet at 264 kW. Compare cutting "
                "the bay's power first with closing its valves first."
            ),
            expert="Bay 3 leak at 264 kW: power-first vs valve-first.",
        ),
    ),
]

LEAK_VIZ = Viz(
    charts=[
        ChartSpec(fields=["bayPlateC"], unit="°C", labels=["bay 3 cold plate"]),
        ChartSpec(fields=["itLoadWatts", "liquidWatts"], unit="W",
                  labels=["IT load", "heat into the loop from plates"]),
        ChartSpec(fields=["storedWatts"], unit="W", labels=["heat into or out of bay 3's plates"]),
        ChartSpec(fields=["flowLpm"], unit="L/min", labels=["coolant flow"]),
    ],
)

LEAK_PAGE_COPY = PageCopy(
    intro=L(
        novice=(
            "A drip starts under one of the four bays while the rack is working "
            "hard. Two things must be switched off for that bay, its "
            "electricity and its liquid. Try both orders and watch how hot its "
            "plates get."
        ),
        standard=(
            "A branch under bay 3 leaks at full load. The bay has to lose its "
            "power and its coolant, and the order decides whether its plates "
            "cool down or heat up. Both orders are the twin's comparison; "
            "nothing read says which one Dell's controller uses."
        ),
        expert="Bay 3 branch leak at 264 kW. Toggle power-first and valve-first.",
    ),
    hint=L(
        novice=(
            "Bay 3 turns red when its sensor gets wet, and its label says when "
            "it has been shut out of the loop."
        ),
        standard=(
            "Bay 3 is drawn red from the step its rope sensor wets; its label "
            "reads isolated once the branch valves are closed."
        ),
        expert="Red = leaking bay; label shows isolation.",
    ),
    balance_note=L(
        novice=(
            "Heat still never disappears. While the plates warm up or cool "
            "down, some of it is held in their metal: liquid plus air plus held "
            "heat equals what the computers make. All the temperatures and "
            "times here are estimates."
        ),
        standard=(
            "Liquid plus air plus stored equals IT load on every step. Stored "
            "heat is what goes into, or comes out of, bay 3's plates and "
            "trapped coolant. Plate temperature, heat capacity, margin, leak "
            "rate and delays are estimates; boiling in a stagnant plate is not "
            "modelled."
        ),
        expert=(
            "liquid + air + stored == load. Plate node is one lumped mass; all "
            "its constants assumed; no two-phase."
        ),
    ),
    playback_note=L(
        novice="Five steps. Run plays them; Step moves one at a time.",
        standard=(
            "Five steps; playback time is not to scale. The clock in the header "
            "carries the seconds."
        ),
        expert="Five steps, not to scale.",
    ),
)
