"""Pure office-day engine for the PowerEdge T560.

``simulate()`` returns the deterministic trace of one working day of a tower
server standing beside a desk: plugged into a wall socket, powered on, idle,
working through office hours, sitting in a room that warms up after the air
conditioning stops, losing one power cord, and settling for the night. Same
purity rule as every other twin in this repo: no FastAPI, no IO, no timers,
no randomness. The frontend owns the playback clock; each ``DayState`` is
plain data. ``cycle_cost`` marks the long stage (office hours) so the UI
dwells on it.

Two ledgers run through the trace, because an office has two things a data
hall does not: an ordinary branch circuit and a person. Amperes at the wall
are computed from the watts on every step. Sound is Dell's declared
A-weighted sound power level for the state, judged against Dell's own five
acoustical categories. The hero counter, ``data_hall_requirements``, is
computed from both on every step: it counts what the build is asking of the
building that an office cannot give (a 200-240 V circuit, a circuit above
15 A, a room nobody sits in, conditioned air). For the build traced here it
is zero throughout, and the functions below show that it is not zero for
every T560: Dell's loudest tested column trips three of the four.

What is sourced and what is not. Sourced, from Dell's PowerEdge T560
Technical Guide (Rev. A04, December 2024): the acoustical-performance table,
the tested configurations, the power supplies with their low-line ratings,
input currents and cords, 1+1 redundancy, and the 10-35 °C operating range.
Sourced, from Dell's PowerEdge T360 Technical Guide (Rev. A03, April 2024):
the five acoustical categories and their sound-power limits, which that
guide states as Dell's general scheme. The twin's own reading, labelled as
such in the copy: which category a T560 column falls in (the T560 guide
assigns none), reading the first column of the acoustics table as the "Near
Desk" configuration (the guide's two tables use different column names and
do not map them), and the 12 A continuous limit of a 15 A circuit (North
American wiring practice, not a Dell figure). Illustrative: every wattage,
fan duty and time of day.
"""

from __future__ import annotations

from twinkit.acoustic_categories import (
    BEYOND_CATEGORIES,
    CATEGORY_LIMITS,
    category_for,
    category_for_pair,
)

from .acoustics import (
    ABSORPTION_URL,
    ROOM_EQUATION_URL,
    box_surface,
    critical_distance,
    energy_sum,
    lp_free,
    lp_reverberant,
    lp_room,
    room_constant,
)
from .leveling import L
from .models import (
    AcousticRow,
    BystanderCheck,
    CategoryLimit,
    DayState,
    EveningBand,
    EveningCase,
    EveningResponse,
    HeatBuild,
    HeatResponse,
    Listener,
    ListenerResponse,
    ListenerStep,
    RoomModel,
    RoomOffset,
    SourceLink,
    SupplyRow,
)
from .room import crossing_c, heat_for_rise, rise, time_constant_hours, time_to_rise
from .thermal import (
    AIR_PROPERTIES_URL,
    FURNITURE_MULTIPLIER,
    air_capacity_j_k,
    hours_to_limit,
    room_capacity_j_k,
    steady_c,
    steady_rise_k,
    temp_after,
    ua_to_hold,
)

FANS = [f"fan-{i}" for i in range(1, 9)]
CPUS = ["cpu-1", "cpu-2"]
DIMMS = ["dimm-a", "dimm-b", "dimm-c", "dimm-d"]
PSUS = ["psu-1", "psu-2"]
ROOM = ["room-intake", "room-exhaust"]
OUTLET = "wall-outlet"

# --- Dell's acoustical categories (T360 Technical Guide, Rev. A03) -----------

#: What each category means, in the twin's words. The names and limits are
#: the shared copy in ``twinkit.acoustic_categories`` (DCI-197).
_MEANINGS = {
    1: "On a desk, around a seated person's head height.",
    2: "On the floor next to a person's feet; must not interfere with thought or a phone call.",
    3: "Labs, schools, open offices, ventilated closets; near nobody in particular.",
    4: "A room of equipment where people work and may need raised voices.",
    5: "People enter only to deploy or service; hearing protection may be expected.",
}

#: LwA,m limits in bels, idle and operating, at 23 +/- 2 °C ambient.
CATEGORIES: list[CategoryLimit] = [
    CategoryLimit(**limit._asdict(), meaning=_MEANINGS[limit.category])
    for limit in CATEGORY_LIMITS
]

#: Dell's two office categories. Category 4 and above is a data hall.
OFFICE_CATEGORIES = frozenset({1, 2})
FIRST_DATA_HALL_CATEGORY = 4


def power_ratio(bels_a: float, bels_b: float) -> float:
    """How many times more sound power ``bels_a`` is than ``bels_b``. A bel
    is a factor of ten in sound power, which is why 0.7 B is a factor of
    five."""
    return 10 ** (bels_a - bels_b)


# --- Dell's T560 acoustical-performance table (Technical Guide, Table 19) ----

# column: (idle B, operating B, idle dB(A), operating dB(A), idle at 28 °C B,
#          maximum loading at 35 °C B)
_ACOUSTICS = {
    "Minimum": (4.3, 4.4, 35, 36, 5.0, 6.2),
    "Basic": (4.4, 4.7, 36, 41, 5.0, 6.4),
    "Mainstream": (4.8, 4.9, 40, 41, 5.1, 7.4),
    "Feature Rich": (4.9, 5.3, 41, 45, 5.3, 6.1),
    "Hilltop": (5.7, 8.6, 43, 72, 6.1, 8.6),
}

#: The column the trace follows. The guide's configuration table calls its
#: first build "Near Desk"; the twin reads the first acoustics column as it.
TRACE_COLUMN = "Minimum"


def acoustic_rows() -> list[AcousticRow]:
    rows = []
    for column, (idle, op, idle_dba, op_dba, warm, hot) in _ACOUSTICS.items():
        cat = category_for_pair(idle, op)
        rows.append(
            AcousticRow(
                column=column, idle_bels=idle, operating_bels=op,
                idle_dba=idle_dba, operating_dba=op_dba,
                warm_idle_bels=warm, hot_max_bels=hot,
                category=cat, office=cat in OFFICE_CATEGORIES,
            )
        )
    return rows


# --- Dell's AC power supplies for the T560 (Technical Guide, Tables 16, 17, 27)

#: A North American office circuit: 120 V, a 15 A breaker, and the wiring
#: practice of loading it to 80% for anything that runs for hours. This is
#: electrical-code practice, not a Dell figure.
OFFICE_VOLTS = 120
CIRCUIT_AMPS = 15.0
CONTINUOUS_AMPS = 12.0
HIGH_LINE_VOLTS = 200

# name: (efficiency, cord, high-line W, low-line W or None, low-line A or None)
_SUPPLIES = {
    "600 W": ("Platinum", "C13", 600, 600, 7.1),
    "700 W HLAC": ("Titanium", "C13", 700, None, None),
    "800 W": ("Platinum", "C13", 800, 800, 9.2),
    "1100 W": ("Titanium", "C13", 1100, 1050, 12.0),
    "1400 W": ("Platinum", "C13", 1400, 1050, 12.0),
    "1800 W HLAC": ("Titanium", "C15", 1800, None, None),
    "2400 W": ("Platinum", "C19", 2400, 1400, 16.0),
    "2800 W HLAC": ("Titanium", "C21", 2800, None, None),
}

#: The supply the traced build carries, two of them.
TRACE_SUPPLY = "600 W"


def low_line_watts(supply: str) -> int | None:
    return _SUPPLIES[supply][3]


def supply_fits_office_outlet(supply: str) -> tuple[bool, str]:
    """Can one of these run from a 120 V, 15 A office socket at its rating?"""
    _, _, high, low, amps = _SUPPLIES[supply]
    if low is None:
        return False, "Runs only at 200-240 V."
    if amps > CONTINUOUS_AMPS:
        return False, (
            f"Draws up to {amps:g} A at 100-120 V, more than a 15 A circuit "
            f"carries, and gives {low} W of its {high} W there."
        )
    if low < high:
        return True, f"Fits, derated from {high} W to {low} W at 100-120 V."
    return True, f"Fits at its full {high} W."


def supply_rows() -> list[SupplyRow]:
    rows = []
    for name, (eff, cord, high, low, amps) in _SUPPLIES.items():
        fits, reason = supply_fits_office_outlet(name)
        rows.append(
            SupplyRow(
                name=name, efficiency=eff, cord=cord, high_line_watts=high,
                low_line_watts=low, low_line_amps=amps,
                office_outlet=fits, reason=reason,
            )
        )
    return rows


# --- the two ledgers ---------------------------------------------------------

#: Illustrative conversion efficiency of the supplies, wall to DC. Platinum
#: units do better than this at half load; a flat figure keeps the ledger
#: readable.
SUPPLY_EFFICIENCY = 0.92

#: Dell's upper limit for continuous operation (ASHRAE class A2).
MAX_ROOM_C = 35


def wall_watts_for(dc_watts: int) -> int:
    return round(dc_watts / SUPPLY_EFFICIENCY)


def wall_amps_for(wall_watts: int, volts: int) -> float:
    """Amperes on the branch circuit. Server supplies correct their power
    factor to nearly one, so watts over volts is close enough here."""
    return round(wall_watts / volts, 2) if volts else 0.0


def data_hall_requirements(
    *,
    supply: str,
    dc_watts: int,
    wall_volts: int,
    wall_amps: float,
    acoustic_category: int,
    room_temp_c: int,
) -> list[str]:
    """What this build, at this moment, needs that an office does not have.

    The hero counter is the length of this list. Each test is on a number
    the trace carries, so a different build or a different room changes the
    answer:

    - the supply does not run at the wall's voltage, or one supply cannot
      carry the load there (the pair is redundant only if one is enough);
    - the draw is more than a 15 A circuit carries continuously;
    - the sound is in one of Dell's two data-center categories or beyond;
    - the room is hotter than the server's continuous operating limit.
    """
    needs: list[str] = []
    if 0 < wall_volts < HIGH_LINE_VOLTS:
        low = low_line_watts(supply)
        if low is None or dc_watts > low:
            needs.append("a 200-240 V circuit")
    if wall_amps > CONTINUOUS_AMPS:
        needs.append("a circuit larger than 15 A")
    if acoustic_category >= FIRST_DATA_HALL_CATEGORY:
        needs.append("a room nobody sits in")
    if room_temp_c > MAX_ROOM_C:
        needs.append("conditioned air below 35 °C")
    return needs


def _state(
    *,
    volts: int,
    standby: int = 0,
    host: int = 0,
    peripheral: int = 0,
    cords: int,
    sound_mode: str,
    bels: float | None = None,
    dba: int | None = None,
    room_temp_c: int,
    **fields,
) -> DayState:
    dc = standby + host + peripheral
    wall = wall_watts_for(dc)
    amps = wall_amps_for(wall, volts)
    if cords == 2:
        a = wall // 2
        b = wall - a
    elif cords == 1:
        a, b = 0, wall
    else:
        a, b = 0, 0
    category = category_for(sound_mode, bels) if bels is not None else 0
    needs = data_hall_requirements(
        supply=TRACE_SUPPLY, dc_watts=dc, wall_volts=volts, wall_amps=amps,
        acoustic_category=category, room_temp_c=room_temp_c,
    )
    return DayState(
        wall_volts=volts,
        standby_watts=standby,
        host_watts=host,
        peripheral_watts=peripheral,
        dc_watts=dc,
        wall_watts=wall,
        supply_a_watts=a,
        supply_b_watts=b,
        room_heat_watts=wall,
        wall_amps=amps,
        circuit_headroom_amps=round(CONTINUOUS_AMPS - amps, 2),
        supplies_carrying=cords,
        room_temp_c=room_temp_c,
        sound_mode=sound_mode,
        sound_bels=bels,
        sound_dba=dba,
        acoustic_category=category,
        data_hall_requirements=len(needs),
        requirements=needs,
        **fields,
    )


def simulate() -> list[DayState]:
    """One office day, from an unplugged tower to the night, as pure data."""
    idle_b, work_b, idle_dba, work_dba, warm_b, _hot = _ACOUSTICS[TRACE_COLUMN]
    warm_dba = 42  # Dell's LpA,m for the same column, idle at 28 °C
    running = [
        OUTLET, *PSUS, "idrac", *CPUS, *DIMMS, *FANS, *ROOM,
        "drive-bay", "front-perc", "lom-ocp", "boss",
    ]
    return [
        _state(
            step=0,
            phase="off",
            label="Beside a desk, unplugged",
            description=L(
                novice=(
                    "This is a server: a computer built to run all day and "
                    "night for many people at once. Most servers are flat "
                    "boxes that bolt into racks in special rooms with their "
                    "own power and air conditioning. This one is a tower. It "
                    "stands on the floor like a large desktop PC, about as "
                    "tall as the desk's legs, and it is meant for places "
                    "that have no such room. The picture shows it from the "
                    "side with the panel off, front on the left. On the "
                    "right, outside the box, is the one thing it will be "
                    "plugged into: a wall socket. Nothing is plugged in yet."
                ),
                plain=(
                    "The T560 is a tower server: two processors, sixteen "
                    "memory slots and a bay of drives in a case that stands "
                    "on the floor. Seen from the side with the panel off, "
                    "the front is on the left: drives, a wall of fans, the "
                    "board with the processors and memory, then power "
                    "supplies, ports and card slots at the rear. Outside "
                    "the case the drawing shows what it depends on: the "
                    "room's air in front and behind, and one wall socket. "
                    "It is unplugged and every counter reads zero."
                ),
                standard=(
                    "The T560 stands beside a desk with its cords out. It is "
                    "a two-socket tower, 446 mm tall and 200 mm wide, drawn "
                    "from the side with the panel off and the front at the "
                    "left: a drive bay, eight fans in a wall, the board with "
                    "two Xeon Scalable processors and sixteen DDR5 slots, "
                    "and at the rear two power supplies above the management "
                    "port, network ports and six card slots. The drawing "
                    "also shows what a rack server's floorplan never needs "
                    "to: the room. Air comes from it at the front and goes "
                    "back to it at the rear, and power comes from one wall "
                    "socket. The build is the quietest one Dell tested, "
                    "which its guide calls Near Desk: two 125 W processors, "
                    "eight 16 GB modules, four drives and two 600 W "
                    "supplies. Every counter reads zero."
                ),
                technical=(
                    "No AC. T560 side view, front left: 16 x 2.5-inch bay, "
                    "front PERC, eight-fan wall, 2S board with 16 DDR5 "
                    "RDIMM slots, two PSUs top rear, iDRAC9 port, LOM and "
                    "OCP, six PCIe slots, BOSS-N1. Outside the chassis: "
                    "room air and one wall outlet. Build is Dell's Near "
                    "Desk test configuration (2 x 125 W, 8 x 16 GB, 4 x "
                    "SAS, 2 x 600 W). All ledger terms zero."
                ),
                expert="No AC. Near Desk build: 2 x 125 W, 8 DIMMs, 4 drives, 2 x 600 W. All zero.",
            ),
            active_regions=[],
            volts=0,
            cords=0,
            sound_mode="silent",
            room_temp_c=23,
            fan_percent=0,
            elapsed_minutes=0,
        ),
        _state(
            step=1,
            phase="standby",
            label="Plugged into the wall socket: standby power only",
            description=L(
                novice=(
                    "Both power cords go into the wall. The server has two "
                    "power supplies so that it keeps running if one fails, "
                    "and each has its own cord. The cords are the same kind "
                    "a desktop PC or a monitor uses. The supplies notice on "
                    "their own that this is a 120-volt socket and adjust. "
                    "The server is still off, but one small part has woken: "
                    "a management computer called iDRAC9 that lets an "
                    "administrator look after the machine over the network, "
                    "even when the rest is switched off. It uses about as "
                    "much power as a night light (an illustrative figure). "
                    "Nothing was needed from the building except the socket."
                ),
                plain=(
                    "Both cords go into the wall socket. They are ordinary "
                    "C13 cords, the kind a desktop PC uses. The supplies "
                    "sense the voltage themselves, 120 V here, and bring up "
                    "their small standby output. That wakes iDRAC9, the "
                    "server's management controller, which runs whenever "
                    "the cords are in. The main output stays off, so the "
                    "processors, memory, drives and fans draw nothing. "
                    "About 13 W leaves the wall (illustrative), a tenth of "
                    "an ampere."
                ),
                standard=(
                    "Both C13 cords go into the wall. Dell describes the "
                    "supplies as autosensing: they find 120 V, what the "
                    "guide calls low line, and need no switch or setting. "
                    "Each brings up its standby output and iDRAC9 "
                    "(integrated Dell Remote Access Controller), the "
                    "management controller on the system board, boots on "
                    "it. The main rails stay off. The ledgers start here. "
                    "On the DC side, 12 W of standby and nothing else "
                    "(illustrative). On the AC side, about 13 W at the "
                    "wall, shared by the two supplies, which is 0.11 A of "
                    "the 12 A a 15 A circuit carries continuously. The "
                    "main fans are still. Dell prints no sound figure for "
                    "standby on this server, so the twin shows none."
                ),
                technical=(
                    "Two C13 cords to one 120 V/15 A circuit. PSUs "
                    "autosense low line; standby rails up; iDRAC9 boots. "
                    "DC 12 W (standby only), wall ~13 W, 0.11 A of 12 A "
                    "continuous (watts illustrative). Fans 0%. No Dell "
                    "standby LwA for the T560: sound unpublished."
                ),
                expert="Low line sensed, standby only: ~13 W, 0.11 A. iDRAC9 up. Sound unpublished.",
            ),
            active_regions=[OUTLET, *PSUS, "idrac"],
            volts=OFFICE_VOLTS,
            standby=12,
            cords=2,
            sound_mode="unpublished",
            room_temp_c=23,
            fan_percent=0,
            elapsed_minutes=2,
        ),
        _state(
            step=2,
            phase="poweron",
            label="Power button: main rails up, fans start",
            description=L(
                novice=(
                    "Someone presses the power button on the front. The "
                    "power supplies switch on their main output, the two "
                    "processors start, and the eight fans in the middle of "
                    "the case begin to turn. From now on the fans are where "
                    "the sound comes from. They pull the room's air in at "
                    "the front, push it over the hot parts and blow it out "
                    "of the back, into the same room. There is no duct and "
                    "no separate cold and hot side as there would be in a "
                    "server room. The power drawn rises to about what two "
                    "bright old-style light bulbs used (an illustrative "
                    "figure), still a small share of what the socket can "
                    "give."
                ),
                plain=(
                    "The power button is pressed. The supplies' main output "
                    "comes up, the processors come out of reset and the "
                    "eight fans start. Air now moves through the case, "
                    "front to rear, from the room and back to the room. DC "
                    "load is about 162 W, which is about 176 W and 1.5 A "
                    "at the wall (illustrative). Fans run faster for a "
                    "moment at start-up than they will at idle. Dell gives "
                    "no sound figure for start-up, so none is shown."
                ),
                standard=(
                    "The power button is pressed and iDRAC9 lets the main "
                    "rails up. Processors leave reset and the fan wall "
                    "starts. This is the first step on which the room is "
                    "part of the machine: the fans draw office air in "
                    "through the drive bay and return it, warmer, at the "
                    "rear. A rack server exhausts into a hot aisle that "
                    "the building then deals with. A tower in an office "
                    "exhausts into the air it will breathe again. DC load "
                    "is about 162 W; at the wall about 176 W and 1.47 A "
                    "(illustrative), split between the two supplies. Every "
                    "watt of it becomes heat in the room. Sound at "
                    "start-up is not in Dell's table."
                ),
                technical=(
                    "Main 12 V up, CPUs out of reset, eight fans start "
                    "(~40% duty, illustrative). Intake and exhaust are the "
                    "same room: no containment. DC ~162 W, wall ~176 W, "
                    "1.47 A, supplies sharing. roomHeatWatts equals "
                    "wallWatts. Start-up LwA unpublished."
                ),
                expert="Rails up, fans on. ~176 W wall, 1.47 A, all of it room heat. Sound unpublished.",
            ),
            active_regions=[OUTLET, *PSUS, "idrac", *CPUS, *FANS, *ROOM],
            volts=OFFICE_VOLTS,
            standby=12,
            host=90,
            peripheral=60,
            cords=2,
            sound_mode="unpublished",
            room_temp_c=23,
            fan_percent=40,
            elapsed_minutes=3,
        ),
        _state(
            step=3,
            phase="post",
            label="Self-test: memory, drives and cards",
            description=L(
                novice=(
                    "Before it starts its operating system the server "
                    "checks itself. It tunes its eight memory modules one "
                    "by one, which takes a couple of minutes, then finds "
                    "its storage controller, its four drives, its network "
                    "ports and the small module that holds the operating "
                    "system. The six slots for extra cards at the back are "
                    "empty in this build and stay dark in the picture. "
                    "This is the most power the server draws all day in "
                    "this simulation, and it is still under a quarter of "
                    "what the socket may supply (illustrative figures)."
                ),
                plain=(
                    "POST (power-on self-test) runs. The firmware trains "
                    "the eight DDR5 modules, then finds the front PERC "
                    "storage controller, the four SAS drives behind it, "
                    "the network ports and the BOSS boot module. The six "
                    "PCIe slots are empty in this build. Draw peaks for "
                    "the day here: about 252 W DC, 274 W and 2.3 A at the "
                    "wall (illustrative). It takes about three minutes. "
                    "Dell gives no sound figure for this stage."
                ),
                standard=(
                    "POST (power-on self-test) trains the eight fitted "
                    "DDR5 modules and then enumerates devices: the front "
                    "PERC (PowerEdge RAID Controller) and its four SAS "
                    "drives, the two 1 GbE ports on the board and the OCP "
                    "card, and the BOSS-N1 boot module. With half the "
                    "memory slots filled, training is a matter of a couple "
                    "of minutes, not the long stage it is on the R760 "
                    "twin. The PCIe slots stay dark: the Near Desk build "
                    "has no cards in them, and the guide says a 25 GbE "
                    "card or a GPU of 75 W or more raises the sound at "
                    "idle and under load. Draw peaks for the day at about "
                    "252 W DC, 274 W and 2.28 A at the wall (illustrative), "
                    "against 600 W from either supply alone."
                ),
                technical=(
                    "POST: DDR5 training (8 of 16 slots), then front PERC, "
                    "4 x SAS, LOM, OCP, BOSS-N1. PCIe slots empty. Day's "
                    "peak: DC ~252 W, wall ~274 W, 2.28 A of 12 A "
                    "(illustrative); one 600 W supply covers it. ~3 min. "
                    "LwA unpublished for POST."
                ),
                expert="POST, 8 DIMMs. Peak ~274 W wall, 2.28 A. One 600 W PSU covers it. Sound unpublished.",
            ),
            active_regions=[
                OUTLET, *PSUS, "idrac", *CPUS, *DIMMS, *FANS, *ROOM,
                "drive-bay", "front-perc", "lom-ocp", "boss",
            ],
            volts=OFFICE_VOLTS,
            standby=12,
            host=170,
            peripheral=70,
            cords=2,
            sound_mode="unpublished",
            room_temp_c=23,
            fan_percent=35,
            elapsed_minutes=6,
        ),
        _state(
            step=4,
            phase="idle",
            label="Operating system up, idle: 4.3 bels",
            description=L(
                novice=(
                    "The operating system is running and nobody has asked "
                    "the server for anything yet. The fans have slowed "
                    "down. Now there is a number for the sound, and it is "
                    "Dell's own: 4.3 bels of sound power, or 35 decibels "
                    "measured where a person would stand. Dell sorts "
                    "servers into five classes by how loud they may be. "
                    "The quietest class is for a machine that sits on a "
                    "desk near someone's head, and its limit for an idle "
                    "machine is 4.7 bels. This server is under that. The "
                    "loudest two classes are for server rooms. The counter "
                    "called data-hall requirements adds up everything the "
                    "server needs that an office lacks, and it reads zero."
                ),
                plain=(
                    "The operating system is up and the server is idle. "
                    "For this state Dell publishes a sound figure for its "
                    "quietest tested build: a sound power level of 4.3 "
                    "bels, and 35 dB(A) at a bystander's position. Dell "
                    "also publishes five acoustical categories with "
                    "limits. Category 1, a table-top machine in an office, "
                    "allows 4.7 bels at idle, so this figure is inside "
                    "the quietest category. Draw is about 154 W at the "
                    "wall (illustrative), 1.3 A. Data-hall requirements: "
                    "zero."
                ),
                standard=(
                    "The operating system is up and the server idles. "
                    "Sound now has a sourced number. Dell's guide gives "
                    "the quietest tested column an idle sound power level "
                    "(LwA,m) of 4.3 bels and 35 dB(A) at the bystander "
                    "position, at 25 °C or cooler. Sound power is the "
                    "total the machine radiates; the dB(A) figure is what "
                    "reaches one spot nearby. Dell sorts products into "
                    "five acoustical categories by sound power, from "
                    "table-top in an office (idle limit 4.7 bels) to "
                    "unattended data center (7.5). At 4.3 bels this state "
                    "falls in category 1. That placement is the twin's "
                    "arithmetic on two Dell tables: the T560 guide itself "
                    "assigns no category and describes the server as "
                    "appropriate for an attended data center, with lower "
                    "output attainable by configuration. The wall carries "
                    "about 154 W and 1.28 A (illustrative). The counter "
                    "this twin is built around, dataHallRequirements, is "
                    "computed from volts, amperes, category and room "
                    "temperature, and is zero."
                ),
                technical=(
                    "Idle at 23 °C. Dell, quietest column: LwA,m 4.3 B, "
                    "LpA,m 35 dB(A) bystander. Against Dell's category "
                    "limits (idle 4.7 / 5.1 / 5.5 / 6.9 / 7.5 B) that is "
                    "category 1; the placement is the twin's, the T560 "
                    "guide assigns none. DC ~142 W, wall ~154 W, 1.28 A "
                    "(illustrative). dataHallRequirements 0."
                ),
                expert="Idle: 4.3 B, 35 dB(A) (Dell). Category 1 by the twin's arithmetic. 1.28 A. Requirements 0.",
            ),
            active_regions=running,
            volts=OFFICE_VOLTS,
            standby=12,
            host=85,
            peripheral=45,
            cords=2,
            sound_mode="idle",
            bels=idle_b,
            dba=idle_dba,
            room_temp_c=23,
            fan_percent=20,
            elapsed_minutes=10,
        ),
        _state(
            step=5,
            phase="work",
            label="Office hours: working beside a person, nothing asked of the building",
            description=L(
                novice=(
                    "The working day begins and people start using the "
                    "server: opening files, running the accounts program, "
                    "saving their work. This is the long part of the day, "
                    "eight hours, and the playback stays on it longer on "
                    "purpose, because a sound matters more the longer you "
                    "sit beside it. Working, the server makes 4.4 bels, "
                    "barely more than when it was idle, and still inside "
                    "Dell's quietest class. It draws about 285 watts from "
                    "the wall (illustrative), a fifth of what the socket "
                    "may supply for hours on end. All of that power ends "
                    "up as warmth in the room, about as much as three "
                    "people give off. Look at the counter: data-hall "
                    "requirements, zero. No special wiring, no special "
                    "room, no special air."
                ),
                plain=(
                    "Office hours. The server works steadily for eight "
                    "hours, which makes this the longest stage of the day. "
                    "Dell's operating figure for the quietest build is "
                    "4.4 bels and 36 dB(A), measured with the processors "
                    "at half their rated power. That is inside category "
                    "1, whose operating limit is 5.0 bels. The wall "
                    "carries about 285 W and 2.4 A (illustrative), a "
                    "fifth of the 12 A the circuit can carry continuously, "
                    "and one 600 W supply could carry it alone. The room "
                    "receives 285 W of heat. Data-hall requirements: zero."
                ),
                standard=(
                    "Office hours: eight of them, the longest stage in the "
                    "trace, and the one the product exists for. Dell's "
                    "operating figure for the quietest column is 4.4 bels "
                    "and 36 dB(A), taken at 50% of processor TDP (thermal "
                    "design power) or with the drives active. Category 1 "
                    "allows 5.0 bels operating, so by the twin's "
                    "arithmetic the server is still in the table-top "
                    "office class with a person beside it. The electrical "
                    "ledger is as undramatic. About 262 W DC is 285 W at "
                    "the wall (illustrative), 2.38 A at 120 V, leaving "
                    "9.62 A of the 12 A a 15 A circuit carries "
                    "continuously, and well inside the 600 W either "
                    "supply gives at low line. Room heat equals wall "
                    "watts, 285 W, and nothing carries it away but the "
                    "office's own ventilation. So the four tests behind "
                    "dataHallRequirements all pass: the supply runs at "
                    "this voltage, the circuit is large enough, the sound "
                    "is in an office category, and the room is under "
                    "35 °C. The count is zero. That is a property of this "
                    "build, and the tables under the drawing show builds "
                    "of the same server for which it is not."
                ),
                technical=(
                    "Eight hours operating; max cycleCost. Dell, quietest "
                    "column, operating (50% CPU TDP or active drives): "
                    "LwA,m 4.4 B, LpA,m 36 dB(A); category 1 limit 5.0 B. "
                    "DC ~262 W, wall ~285 W, 2.38 A, headroom 9.62 A "
                    "(illustrative watts); one 600 W low-line supply "
                    "suffices. roomHeatWatts 285. dataHallRequirements 0: "
                    "voltage, amperes, category and room temperature all "
                    "inside office limits."
                ),
                expert="8 h operating: 4.4 B, 36 dB(A), category 1. ~285 W, 2.38 A. Requirements 0. Longest stage.",
            ),
            active_regions=running,
            volts=OFFICE_VOLTS,
            standby=12,
            host=190,
            peripheral=60,
            cords=2,
            sound_mode="operating",
            bels=work_b,
            dba=work_dba,
            room_temp_c=23,
            fan_percent=25,
            elapsed_minutes=490,
            cycle_cost=6,
        ),
        _state(
            step=6,
            phase="warm",
            label="The air conditioning stops: idle at 28 °C is louder than working at 23 °C",
            description=L(
                novice=(
                    "At six the building's air conditioning switches off "
                    "for the night and everyone goes home. The server has "
                    "nothing to do, but the room slowly warms to 28 °C. "
                    "Warmer air cools less well, so the fans have to turn "
                    "faster. The result is surprising: doing nothing in a "
                    "warm room, the server makes 5.0 bels, which is about "
                    "four times the sound power it made while working in "
                    "a cool one. It has moved from Dell's quietest class "
                    "to the second, the one for a machine that stands on "
                    "the floor by someone's feet. That is still an office "
                    "class, and the counter still reads zero. The lesson "
                    "is that how loud a server is depends on the room it "
                    "is in as much as on the work it does."
                ),
                plain=(
                    "The air conditioning goes off and the room reaches "
                    "28 °C. The server is idle again, yet louder than it "
                    "was all day: Dell's figure for the quietest build "
                    "idling at 28 °C is 5.0 bels and 42 dB(A), against "
                    "4.4 bels while working at 23 °C. A bel is a factor "
                    "of ten in sound power, so 0.6 of a bel is about four "
                    "times as much. Measured against the idle limits, 5.0 "
                    "bels is past category 1 (4.7) and inside category 2 "
                    "(5.1), floor-standing in an office. The wall carries "
                    "about 165 W (illustrative). Data-hall requirements: "
                    "still zero."
                ),
                standard=(
                    "The building's air conditioning stops and the room "
                    "climbs to 28 °C. Load falls back to idle, and the "
                    "server gets louder. Dell's table has a row for it: "
                    "idle at 28 °C ambient, quietest column, 5.0 bels and "
                    "42 dB(A). That is 0.7 of a bel above the same "
                    "machine idling at 23 °C, five times the sound power, "
                    "and louder than it was under load all day. The fan "
                    "controller is reacting to inlet temperature; the "
                    "guide names ambient above 25 °C first in its list "
                    "of what drives the acoustics. Dell's category limits "
                    "are defined at 23 °C and only ask for the 28 °C "
                    "figure to be reported, so the twin's use of the idle "
                    "limit here is its own reading: 5.0 bels is over "
                    "category 1's 4.7 and inside category 2's 5.1. An "
                    "office category still, and 28 °C is far inside the "
                    "35 °C operating limit, so the count stays at zero. "
                    "The margin, though, has been spent by the room and "
                    "not by the workload. Fans add to the peripheral "
                    "line: about 152 W DC, 165 W at the wall "
                    "(illustrative)."
                ),
                technical=(
                    "Room 28 °C, load idle. Dell, quietest column, idle "
                    "at 28 °C: LwA,m 5.0 B, LpA,m 42 dB(A): +0.7 B over "
                    "idle at 23 °C (5x sound power), +0.6 B over "
                    "operating. By idle limits: category 2 (4.7 < 5.0 <= "
                    "5.1); categories are defined at 23 °C, so this "
                    "placement is the twin's. DC ~152 W, wall ~165 W, "
                    "1.38 A (illustrative). dataHallRequirements 0. The "
                    "28 °C is scripted; the After six panel computes how "
                    "much of it 165 W accounts for."
                ),
                expert="Idle at 28 °C: 5.0 B, 42 dB(A) (Dell), louder than operating at 23 °C. Category 2. Requirements 0.",
            ),
            active_regions=running,
            volts=OFFICE_VOLTS,
            standby=12,
            host=85,
            peripheral=55,
            cords=2,
            sound_mode="idle",
            bels=warm_b,
            dba=warm_dba,
            room_temp_c=28,
            fan_percent=38,
            elapsed_minutes=610,
        ),
        _state(
            step=7,
            phase="cordpull",
            label="A cord is knocked out: one supply carries the server",
            description=L(
                novice=(
                    "The cleaner's vacuum catches one of the two power "
                    "cords and pulls it out of the wall. In a server room "
                    "nobody vacuums around the cables; in an office this "
                    "is an ordinary evening. The server does not notice. "
                    "Its second power supply takes over the whole load at "
                    "once, which is exactly why there are two. The total "
                    "drawn from the wall is the same as a moment ago, now "
                    "all through one cord. In the picture one supply has "
                    "gone dark and everything else is still lit."
                ),
                plain=(
                    "One power cord is pulled out by accident. The T560's "
                    "two supplies are redundant, so the remaining one "
                    "carries the whole load without interruption: about "
                    "165 W at the wall (illustrative), far below the "
                    "600 W it can supply at 120 V. The amperes on the "
                    "circuit do not change, because both cords were on "
                    "the same socket. Sound and room temperature are as "
                    "in the last step. Data-hall requirements: zero."
                ),
                standard=(
                    "A cord is knocked out of the wall, the kind of "
                    "accident an office produces and a locked data hall "
                    "mostly does not. Dell lists the two supplies as 1+1 "
                    "redundant and hot-swappable, so supply B takes the "
                    "whole load and the server carries on. The ledger "
                    "shows the move: supply A's input falls to zero, "
                    "supply B's rises to the full 165 W (illustrative), "
                    "and the sum, the wall watts, does not change. Nor "
                    "do the amperes on the branch circuit, since in this "
                    "office both cords share one socket. That is the "
                    "limit of what two supplies buy here. They cover a "
                    "failed supply or a pulled cord. They do not cover "
                    "the breaker tripping or the building losing power, "
                    "which a data hall answers with two separate feeds "
                    "and an office answers, if at all, with a UPS "
                    "(uninterruptible power supply) under the desk. "
                    "Redundancy holds only because one 600 W supply is "
                    "enough for this build at low line."
                ),
                technical=(
                    "Cord A out. 1+1 redundant, hot-swap: supplyAWatts 0, "
                    "supplyBWatts ~165 (illustrative), wallWatts and "
                    "wallAmps unchanged (both cords on one circuit). "
                    "Covers a PSU or cord fault, not the circuit. Holds "
                    "because DC load is under one supply's 600 W low-line "
                    "rating. Sound as previous step. Requirements 0."
                ),
                expert="Cord A out: B carries ~165 W, wall amps unchanged. 1+1 covers the cord, not the circuit.",
            ),
            active_regions=[r for r in running if r != "psu-1"],
            volts=OFFICE_VOLTS,
            standby=12,
            host=85,
            peripheral=55,
            cords=1,
            sound_mode="idle",
            bels=warm_b,
            dba=warm_dba,
            room_temp_c=28,
            fan_percent=38,
            elapsed_minutes=615,
        ),
        _state(
            step=8,
            phase="settled",
            label="Cord back, room cool: idling into the night",
            description=L(
                novice=(
                    "The cord goes back into the wall and the supply it "
                    "feeds rejoins without anyone switching anything. "
                    "Later the room cools down again, the fans slow, and "
                    "the server returns to the 4.3 bels it made this "
                    "morning. It will sit like this all night, and the "
                    "small management computer will keep watching it. "
                    "Across the whole day the server never needed more "
                    "than a fifth of what one ordinary socket can give, "
                    "never left Dell's two office sound classes, and "
                    "never asked the building for anything else. The "
                    "tables below the picture show why that is not true "
                    "of every server of this model: fit the largest power "
                    "supplies and graphics cards and it needs different "
                    "wiring and a room with nobody in it."
                ),
                plain=(
                    "The cord is plugged back in and the two supplies "
                    "share the load again. Overnight the room returns to "
                    "23 °C and the server idles at Dell's 4.3 bels and "
                    "35 dB(A), category 1. iDRAC9 keeps watching on "
                    "standby power. Over the day the wall never carried "
                    "more than 2.4 A of an available 12 A, the sound "
                    "stayed in categories 1 and 2, and data-hall "
                    "requirements stayed at zero on every step. The "
                    "tables below show other builds of this server for "
                    "which that count is not zero."
                ),
                standard=(
                    "The cord goes back, supply A is recognized and "
                    "shares the load again, and as the room cools to "
                    "23 °C the server settles at 4.3 bels and 35 dB(A): "
                    "category 1, as this morning. iDRAC9 runs on, on the "
                    "standby rail. The day's ledger: at most 2.38 A "
                    "sustained on a circuit good for 12 A, sound between "
                    "4.3 and 5.0 bels and never outside Dell's two office "
                    "categories, a room between 23 and 28 °C, and "
                    "dataHallRequirements zero on every step. What made "
                    "that true was the build. Dell's own tables, shown "
                    "under the drawing, carry the counterexample: the "
                    "loudest tested column reaches 8.6 bels operating, "
                    "above even the unattended-data-center limit of 7.7, "
                    "and the 2400 W supply that a pair of 300 W GPUs "
                    "calls for gives 1400 W at 120 V and draws 16 A "
                    "doing it. The same chassis, with those parts, wants "
                    "a 200-240 V circuit and a room nobody sits in. The "
                    "R760 Thermal twin shows that kind of machine where "
                    "it belongs."
                ),
                technical=(
                    "Cord restored, supplies sharing; room 23 °C; idle "
                    "4.3 B, 35 dB(A), category 1. Day: peak sustained "
                    "2.38 A of 12 A, 4.3-5.0 B (categories 1-2), 23-28 "
                    "°C, dataHallRequirements 0 throughout. Counter-case "
                    "from Dell's tables: loudest column 8.6 B operating "
                    "(> category 5's 7.7), 2400 W PSU derates to 1400 W "
                    "and draws 16 A at low line."
                ),
                expert="Restored. Idle 4.3 B, category 1. Day peak 2.38 A; requirements 0 on every step.",
            ),
            active_regions=running,
            volts=OFFICE_VOLTS,
            standby=12,
            host=85,
            peripheral=45,
            cords=2,
            sound_mode="idle",
            bels=idle_b,
            dba=idle_dba,
            room_temp_c=23,
            fan_percent=20,
            elapsed_minutes=720,
        ),
    ]


# --- DCI-120: what a person hears at their chair ------------------------------
#
# Everything above judges sound power, which belongs to the machine. This
# section turns it into sound pressure at a chair, which belongs to the room
# and the distance as well. It is served by its own route and adds nothing to
# ``simulate()``: the office-day trace is the same bytes it was.

#: Dell's bystander sound pressure (LpA,m, dB) for the two warm rows of Table
#: 19, by column: (idle at 28 °C, maximum loading at 35 °C). The 25 °C pair is
#: in ``_ACOUSTICS``. Re-read on 2026-12-10 in a reseller-hosted copy of the
#: guide's Rev. A02 (February 2024); Dell's own Rev. A04 returned HTTP 403.
_BYSTANDER_WARM = {
    "Minimum": (42, 59),
    "Basic": (42, 61),
    "Mainstream": (43, 71),
    "Feature Rich": (45, 58),
    "Hilltop": (47, 72),
}

#: Where Table 19 was re-read for this section.
T560_GUIDE_A02_MIRROR_URL = "https://26327232.fs1.hubspotusercontent-eu1.net/hubfs/26327232/Bytestock/Product%20Literature/DELL%2016th%20Generation/poweredge-t560-technical-guide.pdf"  # noqa: E501
T560_GUIDE_URL = "https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-t560-technical-guide.pdf"  # noqa: E501

#: The bystander position is taken as 1 m from the machine. ISO 7779 (which
#: Dell's footnote names) was not opened; 1 m is the distance at which the
#: formula reproduces most of Dell's table, and that fit is the evidence.
BYSTANDER_M = 1.0

#: How far Dell's figure may sit from the formula's and still count as fitting.
CHECK_TOLERANCE_DB = 0.5

#: The cells of Table 19 that do not fit the free-field formula at 1 m, with
#: Dell's figure minus the formula's, to the decibel. These are Dell's printed
#: figures, confirmed on the re-read, not transcription slips. The guide gives
#: no reason for any of them, and the twin does not supply one.
BYSTANDER_EXCEPTIONS: dict[tuple[str, str], int] = {
    ("Basic", "Operating"): 2,
    ("Hilltop", "Idle"): -6,
    ("Hilltop", "Operating"): -6,
    ("Hilltop", "Idle at 28 °C"): -6,
    ("Hilltop", "Maximum loading at 35 °C"): -6,
    ("Minimum", "Maximum loading at 35 °C"): 5,
    ("Basic", "Maximum loading at 35 °C"): 5,
    ("Mainstream", "Maximum loading at 35 °C"): 5,
    ("Feature Rich", "Maximum loading at 35 °C"): 5,
}


def bystander_check() -> list[BystanderCheck]:
    """Every cell of Dell's table: sound power through the free-field formula
    at 1 m, beside the bystander sound pressure Dell printed for it."""
    rows = []
    for column, (idle, op, idle_dba, op_dba, warm, hot) in _ACOUSTICS.items():
        warm_dba, hot_dba = _BYSTANDER_WARM[column]
        for state, bels, dba in (
            ("Idle", idle, idle_dba),
            ("Operating", op, op_dba),
            ("Idle at 28 °C", warm, warm_dba),
            ("Maximum loading at 35 °C", hot, hot_dba),
        ):
            formula = lp_free(bels * 10, BYSTANDER_M)
            rows.append(
                BystanderCheck(
                    column=column, state=state, sound_bels=bels,
                    free_field_dba=round(formula, 1), dell_dba=dba,
                    difference_db=round(dba - formula, 1) + 0.0,  # no -0.0
                    fits=abs(dba - formula) <= CHECK_TOLERANCE_DB,
                )
            )
    return rows


#: The illustrative office: 5 x 4 m, 2.7 m high. Nobody measured it.
ROOM_LENGTH_M = 5.0
ROOM_WIDTH_M = 4.0
ROOM_HEIGHT_M = 2.7

#: Mean absorption coefficients, both illustrative. Bare plasterboard, a wood
#: floor and glass average about 0.06 by the coefficients on the page cited in
#: ``acoustics.ABSORPTION_URL``; 0.15 stands for the same room with desks,
#: chairs, shelves and people in it, which is an estimate. Heavy carpet (0.3
#: to 0.6) and acoustic ceiling tiles (0.4 to 0.8) on those two surfaces bring
#: the average to about 0.3.
ALPHA_HARD = 0.15
ALPHA_TREATED = 0.30

#: Distances the comparison table is printed at, in metres.
TABLE_DISTANCES_M = (1.0, 2.0, 3.0, 5.0)

_ROOMS: dict[str, tuple[str, float | None, str]] = {
    "hard": (
        "Hard office", ALPHA_HARD,
        "Illustrative: 5 x 4 x 2.7 m, plasterboard, glass and a hard floor, "
        "furnished. Mean absorption 0.15 is an estimate.",
    ),
    "treated": (
        "Treated office", ALPHA_TREATED,
        "Illustrative: the same room with carpet and an absorbent ceiling. "
        "Mean absorption 0.30 is an estimate.",
    ),
    "free": (
        "No room", None,
        "Only the floor reflects, as outdoors on a hard surface or in the "
        "test chamber a sound-power figure is measured in.",
    ),
}


def _pressure(lw_db: float, distance_m: float, alpha: float | None) -> float:
    if alpha is None:
        return lp_free(lw_db, distance_m)
    surface = box_surface(ROOM_LENGTH_M, ROOM_WIDTH_M, ROOM_HEIGHT_M)
    return lp_room(lw_db, distance_m, surface, alpha)


def room_model(room_id: str) -> RoomModel:
    name, alpha, basis = _ROOMS[room_id]
    offsets = [
        RoomOffset(distance_m=d, offset_db=round(_pressure(0.0, d, alpha), 1))
        for d in TABLE_DISTANCES_M
    ]
    if alpha is None:
        return RoomModel(id=room_id, name=name, basis=basis, offsets=offsets)
    surface = box_surface(ROOM_LENGTH_M, ROOM_WIDTH_M, ROOM_HEIGHT_M)
    return RoomModel(
        id=room_id, name=name, basis=basis,
        length_m=ROOM_LENGTH_M, width_m=ROOM_WIDTH_M, height_m=ROOM_HEIGHT_M,
        surface_m2=round(surface, 1), absorption=alpha,
        room_constant_m2=round(room_constant(surface, alpha), 1),
        critical_distance_m=round(critical_distance(surface, alpha), 2),
        offsets=offsets,
    )


LISTENER_NOTES = [
    "Dell's figures here are the sound power on each step, the bystander "
    "sound pressure printed beside it, and the five categories. The level at "
    "the chair, the two parts it is made of and the critical distance are "
    "this twin's arithmetic.",
    "The room is illustrative: an office 5 by 4 m and 2.7 m high, with a mean "
    "absorption of 0.15 as furnished and 0.30 with carpet and an absorbent "
    "ceiling. Neither absorption figure was measured.",
    "The model takes the reflected sound to be the same everywhere in the "
    "room. A small, cluttered office is not like that, so every level at the "
    "chair is given as about, to the decibel.",
    "Dell's categories are limits on sound power. The level at the chair is a "
    "sound pressure, a different quantity, and is not compared with them.",
]

LISTENER_SOURCES = [
    SourceLink(
        label=(
            "Dell: PowerEdge T560 Technical Guide, Rev. A02, February 2024, "
            "reseller-hosted copy, opened 2026-12-10 (Table 19 and its "
            "footnotes: sound power, bystander sound pressure, ISO 7779 and "
            "ISO 9296)"
        ),
        url=T560_GUIDE_A02_MIRROR_URL,
    ),
    SourceLink(
        label=(
            "Dell: PowerEdge T560 Technical Guide, Rev. A04, December 2024 "
            "(not opened for this panel: HTTP 403 on 2026-12-10)"
        ),
        url=T560_GUIDE_URL,
    ),
    SourceLink(
        label=(
            "The Engineering ToolBox: Propagation of Sound Indoors, the Room "
            "Constant, opened 2026-12-10 (the direct-plus-reverberant "
            "equation and the room constant)"
        ),
        url=ROOM_EQUATION_URL,
    ),
    SourceLink(
        label=(
            "The Engineering ToolBox: Sound, Room Absorption Coefficients, "
            "opened 2026-12-10 (coefficients of plasterboard, glass, wood "
            "floor, carpet and acoustic tiles)"
        ),
        url=ABSORPTION_URL,
    ),
]


def listen(listener: Listener | None = None) -> ListenerResponse:
    """The office day as heard from a chair: the trace's sound power on each
    step, carried through distance and the room. Pure; reads ``simulate()``
    and changes nothing in it."""
    listener = listener or Listener()
    _, alpha, _ = _ROOMS[listener.room]
    surface = box_surface(ROOM_LENGTH_M, ROOM_WIDTH_M, ROOM_HEIGHT_M)
    steps = []
    for s in simulate():
        if s.sound_bels is None:
            steps.append(ListenerStep(step=s.step, phase=s.phase, sound_mode=s.sound_mode))
            continue
        # Identical towers side by side: their energies add.
        lw_db = energy_sum([s.sound_bels * 10] * listener.towers)
        direct = lp_free(lw_db, listener.distance_m)
        steps.append(
            ListenerStep(
                step=s.step, phase=s.phase, sound_mode=s.sound_mode,
                sound_bels=s.sound_bels, dell_bystander_dba=s.sound_dba,
                sound_at_listener_dba=round(_pressure(lw_db, listener.distance_m, alpha), 1),
                direct_dba=round(direct, 1),
                reverberant_dba=(
                    None if alpha is None
                    else round(lp_reverberant(lw_db, surface, alpha), 1)
                ),
                table_dba=[
                    [round(_pressure(lw_db, d, a), 1) for d in TABLE_DISTANCES_M]
                    for _, a, _ in _ROOMS.values()
                ],
            )
        )
    return ListenerResponse(
        listener=listener,
        room=room_model(listener.room),
        rooms=[room_model(r) for r in _ROOMS],
        steps=steps,
        step_back_gain_db=round(_pressure(0.0, 1.0, alpha) - _pressure(0.0, 3.0, alpha), 1),
        treatment_gain_db=round(
            _pressure(0.0, listener.distance_m, ALPHA_HARD)
            - _pressure(0.0, listener.distance_m, ALPHA_TREATED),
            1,
        ),
        second_tower_db=round(energy_sum([0.0, 0.0]), 1),
        check=bystander_check(),
        check_tolerance_db=CHECK_TOLERANCE_DB,
        notes=LISTENER_NOTES,
        sources=LISTENER_SOURCES,
    )


# --- TI-119: the office is the heat sink --------------------------------------
#
# The trace's room temperatures are scripted. Here the temperature is an output:
# the wall watts of a build, left on with the air conditioning off, in the same
# illustrative office the listener sits in. Its own route; nothing above reads
# it, so the office-day trace is the same bytes it was.

#: The twin's illustrative DC load for the GPU counter-case.
GPU_LOAD_DC_WATTS = 1600

#: The range of UA the page offers, W/K. Estimates with no source.
UA_LOW, UA_HIGH = 30.0, 100.0
UA_DEFAULT = 50.0
ROOM_START_C = 23.0

#: The temperature the trace scripts for the evening, and the one at which
#: Dell declares its warm idle sound figure.
WARM_ROOM_C = 28

#: Quarter-hour points over half a day.
HEAT_HOURS = tuple(i / 4 for i in range(49))


def _heat_presets() -> list[tuple[str, str, str, float]]:
    """``(id, name, basis, wall watts)``. The quiet figures are the trace's."""
    by_phase = {s.phase: s.wall_watts for s in simulate()}
    idle, work = by_phase["warm"], by_phase["work"]
    return [
        (
            "quiet-idle", "This build, idle",
            L(
                standard="The wall watts of the trace's warm-evening step. Illustrative.",
                novice=(
                    "What the server in this simulation draws from the socket in the "
                    "evening, when nobody is using it. An illustrative figure."
                ),
                expert="Trace warm step, wall W (illustrative).",
            ),
            idle,
        ),
        (
            "quiet-work", "This build, working",
            L(
                standard="The wall watts of the trace's office-hours step. Illustrative.",
                novice=(
                    "What the same server draws from the socket while people are "
                    "using it. An illustrative figure."
                ),
                expert="Trace work step, wall W (illustrative).",
            ),
            work,
        ),
        (
            "two-quiet", "Two quiet towers, idle",
            L(
                standard="Twice the idle build. Illustrative.",
                novice=(
                    "Two of these servers in the same room, both waiting for work. "
                    "Twice the power of one, as an illustrative figure."
                ),
                expert="2x idle wall W.",
            ),
            2 * idle,
        ),
        (
            "gpu", "GPU build under load",
            L(
                standard=(
                    "The twin's 1,600 W DC counter-case through the same supply "
                    "efficiency. Illustrative. It needs a 200-240 V circuit."
                ),
                novice=(
                    "The same case fitted with large graphics cards and working hard: "
                    "1,600 watts inside, a little more at the socket. An illustrative "
                    "figure. It could not run from an ordinary office socket."
                ),
                expert="1,600 W DC / 0.92 (illustrative); 200-240 V.",
            ),
            wall_watts_for(GPU_LOAD_DC_WATTS),
        ),
    ]


def _over_limit(room_c: float) -> bool:
    """The hero counter's own temperature test, fed a computed temperature."""
    return bool(data_hall_requirements(
        supply=TRACE_SUPPLY, dc_watts=0, wall_volts=0, wall_amps=0.0,
        acoustic_category=0, room_temp_c=room_c,
    ))


def _round(value: float | None, places: int = 2) -> float | None:
    return None if value is None else round(value, places)


def room_heat(watts: float | None = None, ua: float = UA_DEFAULT,
              start: float = ROOM_START_C) -> HeatResponse:
    """The office with the air conditioning off, for each preset build and for
    ``watts`` if that is none of them. Pure."""
    presets = _heat_presets()
    quiet = presets[0][3]
    if watts is None:
        watts = quiet
    selected = next((pid for pid, _, _, w in presets if w == watts), "custom")
    if selected == "custom":
        presets.append((
            "custom", "Your figure",
            L(
                standard="The wall watts asked for.",
                novice="The number of watts you asked about, taken from the wall socket.",
                expert="Requested wall W.",
            ),
            watts,
        ))
    volume = ROOM_LENGTH_M * ROOM_WIDTH_M * ROOM_HEIGHT_M
    capacity = room_capacity_j_k(volume)
    builds = []
    for pid, name, basis, w in presets:
        settled = steady_c(w, ua, start)
        builds.append(HeatBuild(
            id=pid, name=name, basis=basis, watts=w,
            steady_c=round(settled, 2),
            rise_k=round(steady_rise_k(w, ua), 2),
            hours_to_warm=_round(hours_to_limit(w, ua, start, capacity, WARM_ROOM_C)),
            hours_to_limit=_round(hours_to_limit(w, ua, start, capacity, MAX_ROOM_C)),
            required_ua=_round(ua_to_hold(w, start, MAX_ROOM_C), 1),
            over_limit=_over_limit(round(settled, 2)),
            times_quiet=round(w / quiet, 1),
            temps_c=[round(temp_after(h, w, ua, start, capacity), 2) for h in HEAT_HOURS],
        ))
    return HeatResponse(
        watts=watts, ua=ua, start_c=start,
        limit_c=MAX_ROOM_C, warm_c=WARM_ROOM_C,
        air_volume_m3=round(volume, 1),
        air_capacity_kj_k=round(air_capacity_j_k(volume) / 1000, 1),
        furniture_multiplier=FURNITURE_MULTIPLIER,
        capacity_kj_k=round(capacity / 1000, 1),
        time_constant_hours=round(capacity / ua / 3600, 2),
        ua_low=UA_LOW, ua_high=UA_HIGH,
        hours=list(HEAT_HOURS),
        selected=selected,
        builds=builds,
        traced_room_c=WARM_ROOM_C,
        traced_ua=_round(ua_to_hold(quiet, start, WARM_ROOM_C), 1),
        title="With the air conditioning off, the office is the heat sink",
        intro=L(
            standard=(
                "The day above writes the evening's 28 °C into the script. Here the "
                "temperature is worked out. Every watt the server takes from the "
                "wall becomes heat in the room, and the room sheds a certain number "
                "of watts for each degree it is warmer than its surroundings, called "
                "UA. The room warms until the two match, so it settles at the "
                "starting temperature plus watts divided by UA."
            ),
            novice=(
                "In the day above, the room warms to 28 degrees because the story "
                "says so. Here the temperature is calculated instead. A server is, "
                "for the room, a heater: every watt it takes from the socket ends "
                "up as warmth. The room loses warmth through walls, windows and "
                "gaps, more of it the warmer the room is than outside. It keeps "
                "warming until it loses heat as fast as the server makes it. The "
                "number of watts it loses for each degree of difference is called "
                "UA. A leaky, well ventilated room has a high one."
            ),
            expert=(
                "One-node room: C dT/dt = P - UA (T - T_start). Settled rise P / UA; "
                "tau = C / UA. Surroundings held at the start temperature."
            ),
        ),
        notes=[
            L(
                standard=(
                    "To stay at or under Dell's 35 °C continuous limit from a 23 °C "
                    "start, a room must shed at least watts divided by 12 for each "
                    "degree. That bound, and the ratio between two builds, hold "
                    "whatever the room is made of."
                ),
                novice=(
                    "Dell says the server may run all the time in a room up to 35 "
                    "degrees. Starting at 23, that leaves 12 degrees to spare, so the "
                    "room has to get rid of at least one twelfth of the server's "
                    "watts for every degree. This rule, and how much hotter one "
                    "server makes the room than another, do not depend on the guesses "
                    "made about the room."
                ),
                expert="UA >= P / 12 from 23 °C. Bound and build ratios are estimate-free.",
            ),
            L(
                standard=(
                    "Estimates, none with a source: UA, offered from 30 to 100 W/K "
                    "because no single building is meant, and the multiplier of 3 "
                    "that lets furniture and walls store heat with the air. The "
                    "server watts are this twin's illustrative figures."
                ),
                novice=(
                    "Several numbers here are educated guesses, not measurements: how "
                    "fast the room loses heat, shown as a range from 30 to 100 because "
                    "rooms differ, and how much the furniture soaks up, counted as "
                    "making the room three times as slow to warm as its air alone. The "
                    "server's watts are illustrative too."
                ),
                expert="Unsourced estimates: UA 30-100 W/K, capacity 3x air. Watts illustrative.",
            ),
            L(
                standard=(
                    "One temperature for the whole room, with no sun, people or open "
                    "doors, and the server drawing the same power throughout. Past "
                    "35 °C the server is outside Dell's operating range and the curve "
                    "only says where that much heat would take the room."
                ),
                novice=(
                    "This is a very simple picture. It treats the room as having one "
                    "temperature everywhere and ignores sunshine, people and open "
                    "doors, and it assumes the server keeps drawing the same power. "
                    "Above 35 degrees the server is hotter than Dell allows, so that "
                    "part of a curve only shows where the heat would lead."
                ),
                expert="Single node, no solar or occupant gain, constant P, no throttling above 35 °C.",
            ),
        ],
        sources=[
            SourceLink(
                label=(
                    "The Engineering ToolBox: Air, Thermophysical Properties, opened "
                    "2026-12-12 (density 1.205 kg/m3 at 20 °C, specific heat 1.006 "
                    "kJ/(kg K) as printed for 0 °C)"
                ),
                url=AIR_PROPERTIES_URL,
            ),
        ],
    )


# --- DCI-379: after six, whose heat is it? ------------------------------------
#
# The trace gives the room two hours to go from 23 to 28 °C. This asks how much
# of that the idle server could do, in the same one-node room, and at what
# temperature its idle sound leaves Dell's category 1. Its own route
# (/api/evening); nothing above reads it.

#: What the room sheds per kelvin, W/K: a closed office losing heat to a
#: corridor and its neighbours only. An estimate with no source, and the low
#: end of the range the heat-sink card offers.
EVENING_UA = UA_LOW

#: The room's heat capacity, kJ/K: its air, and the furniture and wall
#: surfaces that follow the air within hours. An estimate with no source,
#: uncertain by a factor of several, so every time is also given at the two
#: ends of a band.
EVENING_CAPACITY_KJ = 650.0
EVENING_BAND_KJ = (300.0, 650.0, 1200.0)

#: Dell's Table 19 heads its idle and operating rows "@ 25 °C Ambient" (read
#: from the Rev. A02 guide on 2026-12-18), so the cold point of the line is
#: 25 °C, not the trace's 23 °C room. The twin holds the 25 °C figure from 23
#: to 25 °C: Dell prints nothing cooler.
IDLE_DECLARED_AT_C = 25.0


def idle_crossings(column: str = TRACE_COLUMN,
                   cold_c: float = IDLE_DECLARED_AT_C) -> dict[int, float | None]:
    """For each of Dell's categories, the room temperature at which
    ``column``'s idle sound power meets that category's idle limit, on the
    straight line between Dell's two idle points. None where the limit is not
    between them. The line is the twin's reading; Dell gives no curve."""
    idle, _, _, _, warm, _ = _ACOUSTICS[column]
    return {
        limit.category: crossing_c(cold_c, idle, WARM_ROOM_C, warm, limit.idle_max_bels)
        for limit in CATEGORY_LIMITS
    }


def after_six(watts: float | None = None, ua: float = EVENING_UA,
              c: float = EVENING_CAPACITY_KJ) -> EveningResponse:
    """The evening with the air conditioning off: the idle server, the same
    server with a job left running, and ``watts`` if that is neither. ``c`` is
    the room's heat capacity in kJ/K. Pure."""
    by_phase = {s.phase: s for s in simulate()}
    idle_w, work_w = by_phase["warm"].wall_watts, by_phase["work"].wall_watts
    trace_minutes = by_phase["warm"].elapsed_minutes - by_phase["work"].elapsed_minutes
    trace_hours = trace_minutes / 60
    start = ROOM_START_C
    warm_rise = WARM_ROOM_C - start
    idle_bels, _, _, _, warm_bels, _ = _ACOUSTICS[TRACE_COLUMN]
    limit_bels = CATEGORY_LIMITS[0].idle_max_bels
    crossing = idle_crossings()[1]
    from_start = idle_crossings(cold_c=start)[1]
    cross_rise = None if crossing is None else crossing - start

    def to_crossing(w: float, cap_j: float) -> float | None:
        return None if cross_rise is None else time_to_rise(cross_rise, w, ua, cap_j)

    cap_j = c * 1000
    loads = [
        (
            "idle", "Idle, as the trace leaves it",
            L(
                standard="What the trace's evening step draws at the wall, idle. Illustrative.",
                novice=(
                    "What the server in this simulation takes from the socket in the "
                    "evening with nothing to do. An illustrative figure."
                ),
                plain="The trace's evening step: the server on and waiting. Illustrative watts.",
                technical="Trace warm step, wall watts (DC over 0.92). Illustrative.",
                expert="Trace warm step, wall W (illustrative).",
            ),
            float(idle_w),
        ),
        (
            "working", "A job left running",
            L(
                standard="The wall watts of the trace's office-hours step, kept up overnight. Illustrative.",
                novice=(
                    "What the same server takes from the socket while it is busy, if "
                    "somebody leaves it working all night. An illustrative figure."
                ),
                plain="The trace's daytime working draw, carried on after six. Illustrative watts.",
                technical="Trace work step, wall watts (DC over 0.92), held constant. Illustrative.",
                expert="Trace work step, wall W held (illustrative).",
            ),
            float(work_w),
        ),
    ]
    if watts is not None and watts not in (idle_w, work_w):
        loads.append((
            "custom", "Your figure",
            L(
                standard="The wall watts asked for, held all evening.",
                novice="The number of watts you asked about, taken from the wall socket.",
                plain="The watts you entered, at the wall.",
                technical="Requested wall watts, held constant.",
                expert="Requested wall W.",
            ),
            float(watts),
        ))
    cases = []
    for cid, name, basis, w in loads:
        settled = start + w / ua
        cases.append(EveningCase(
            id=cid, name=name, basis=basis, watts=w,
            steady_rise_k=round(w / ua, 2),
            steady_c=round(settled, 2),
            hours_to_crossing=_round(to_crossing(w, cap_j)),
            hours_to_warm=_round(time_to_rise(warm_rise, w, ua, cap_j)),
            temp_at_trace_c=round(start + rise(trace_hours, w, ua, cap_j), 2),
            over_limit=_over_limit(round(settled, 2)),
            temps_c=[round(start + rise(h, w, ua, cap_j), 2) for h in HEAT_HOURS],
        ))

    band = []
    for cap_kj in sorted({*EVENING_BAND_KJ, c}):
        j = cap_kj * 1000
        needed = heat_for_rise(warm_rise, trace_hours, ua, j)
        band.append(EveningBand(
            capacity_kj_k=cap_kj,
            central=cap_kj == c,
            time_constant_hours=round(time_constant_hours(ua, j), 2),
            idle_hours_to_crossing=_round(to_crossing(idle_w, j)),
            idle_hours_to_warm=_round(time_to_rise(warm_rise, idle_w, ua, j)),
            working_hours_to_crossing=_round(to_crossing(work_w, j)),
            working_hours_to_warm=_round(time_to_rise(warm_rise, work_w, ua, j)),
            heat_for_trace_w=round(needed, 1),
            building_share_w=round(max(0.0, needed - idle_w), 1),
            idle_temps_c=[round(start + rise(h, idle_w, ua, j), 2) for h in HEAT_HOURS],
        ))
    central = next(b for b in band if b.central)
    volume = ROOM_LENGTH_M * ROOM_WIDTH_M * ROOM_HEIGHT_M
    return EveningResponse(
        ua=ua, capacity_kj_k=c, start_c=start,
        warm_c=WARM_ROOM_C, limit_c=MAX_ROOM_C,
        trace_minutes=trace_minutes,
        air_volume_m3=round(volume, 1),
        air_capacity_kj_k=round(air_capacity_j_k(volume) / 1000, 1),
        time_constant_hours=central.time_constant_hours,
        column=TRACE_COLUMN,
        cold_point_c=IDLE_DECLARED_AT_C,
        cold_bels=idle_bels, warm_bels=warm_bels,
        category_limit_bels=limit_bels,
        crossing_c=_round(crossing),
        crossing_from_start_c=_round(from_start),
        heat_for_trace_w=central.heat_for_trace_w,
        building_share_w=central.building_share_w,
        server_rise_at_trace_k=round(rise(trace_hours, idle_w, ua, cap_j), 2),
        hours=list(HEAT_HOURS),
        cases=cases,
        band=band,
        title="After six: whose heat warms the room",
        intro=L(
            standard=(
                "The day's trace says the air conditioning stops at six and the "
                "room is at 28 °C two hours later. The server is one of the "
                "things warming it. Here the same one-node room is asked how far "
                "the server's own watts would take it, how long that would take, "
                "and at what temperature its idle sound leaves Dell's quietest "
                "category. What the server cannot account for is the building's "
                "share: sun on the wall, the day's stored warmth, other equipment."
            ),
            novice=(
                "In the day above, the cooling goes off at six and by eight the "
                "room is at 28 degrees. A server is a small heater, so some of "
                "that warming is its own doing. This panel works out how much. "
                "It asks how warm the server could make a closed room by itself, "
                "how many hours that would take, and how warm the room has to "
                "get before the server's fans make it too loud to count as a "
                "desk-side machine. Whatever the server cannot explain has to "
                "come from the building: sunshine on the outside wall, warmth "
                "left in the walls from the day, and other machines."
            ),
            plain=(
                "The cooling stops at six and the trace has the room at 28 °C by "
                "eight. Part of that is the server's own heat. This panel "
                "computes that part: how warm the server alone would make the "
                "room, how long it would take, and the room temperature where "
                "its idle noise passes Dell's limit for a machine on a desk. The "
                "rest of the warming is the building's."
            ),
            technical=(
                "One-node room after the air conditioning stops: rise(t) = "
                "(Q / UA)(1 - exp(-t / tau)), tau = C / UA, surroundings held at "
                "the start temperature. Reported: the idle and working wall "
                "watts' settled rise, the time to the trace's 28 °C and to the "
                "temperature where idle LwA,m meets the category 1 idle limit on "
                "the line between Dell's two idle points, and the steady heat "
                "that would reach 28 °C in the trace's two hours. That heat less "
                "the server's watts is the building's share."
            ),
            expert=(
                "One-node room, tau = C / UA. Server's own rise against the "
                "trace's +5 K in 2 h; category 1 idle crossing by linear "
                "interpolation of Dell's two points; remainder is building gain."
            ),
        ),
        notes=[
            L(
                standard=(
                    "Dell's: the quietest column idles at 4.3 bels at 25 °C and "
                    "5.0 bels at 28 °C, and category 1 allows 4.7 bels at idle. "
                    "The twin's: the straight line between those two points, "
                    "which meets 4.7 bels at 26.7 °C. Dell prints no curve and "
                    "nothing cooler than 25 °C, so the twin keeps 4.3 bels from "
                    "23 to 25 °C. If the 4.3 were placed at 23 °C the line would "
                    "meet 4.7 at 25.9 °C."
                ),
                novice=(
                    "Two numbers here are Dell's: the quietest version of this "
                    "server makes 4.3 bels of sound when idle in a 25 degree "
                    "room and 5.0 bels in a 28 degree room. Dell also says a "
                    "desk-side machine may make no more than 4.7 bels when idle. "
                    "Dell does not say what happens between 25 and 28 degrees. "
                    "This page assumes the sound climbs steadily between the two, "
                    "which puts 4.7 bels at 26.7 degrees. That in-between figure "
                    "is this page's estimate, not Dell's. Had the page started "
                    "the climb at 23 degrees instead, it would say 25.9."
                ),
                plain=(
                    "Dell gives two idle sound figures for the quietest build, "
                    "4.3 bels at 25 °C and 5.0 bels at 28 °C, and a 4.7 bel idle "
                    "limit for category 1. The 26.7 °C crossing is this page's "
                    "own: it joins Dell's two figures with a straight line. Dell "
                    "publishes nothing in between. Starting the line at 23 °C "
                    "would give 25.9 °C."
                ),
                technical=(
                    "Dell, Table 19, quietest column: idle LwA,m 4.3 B at 25 °C "
                    "ambient, 5.0 B at 28 °C; category 1 idle limit 4.7 B. The "
                    "twin interpolates linearly: 25 + 3 (0.4 / 0.7) = 26.71 °C, "
                    "and holds 4.3 B from 23 to 25 °C. With the cold point "
                    "at 23 °C the same line gives 25.86 °C. The fan curve "
                    "against inlet temperature is unpublished."
                ),
                expert=(
                    "Dell: 4.3 B at 25 °C, 5.0 B at 28 °C, category 1 idle limit "
                    "4.7 B. Twin: linear interpolation, 26.71 °C (25.86 °C from a "
                    "23 °C cold point)."
                ),
            ),
            L(
                standard=(
                    "Estimates, none with a source: the room sheds 30 W per degree "
                    "where the slider starts, and stores 650 kJ per degree, "
                    "counting furniture and wall surfaces with the air. The stored heat is the least certain, "
                    "so the table gives every time at 300 and at 1,200 kJ per "
                    "degree too. The heat-sink card above uses a lighter room, "
                    "three times the air alone. The server watts are the trace's "
                    "illustrative figures."
                ),
                novice=(
                    "Two numbers about the room are educated guesses, not "
                    "measurements. One is how fast the room loses heat: 30 watts "
                    "for each degree it is warmer than the rest of the building, "
                    "unless you move the slider. "
                    "The other is how much heat the room soaks up before it warms "
                    "by a degree, counting desks, shelves and the surface of the "
                    "walls as well as the air. The second guess could easily be "
                    "half or double, so the table shows the answers for a lighter "
                    "and a heavier room as well. The card above this one assumes "
                    "a lighter room still. The server's watts are illustrative."
                ),
                plain=(
                    "The room figures are estimates with no source: it loses 30 W "
                    "per degree until the slider is moved, and holds 650 kJ per "
                    "degree, furniture and wall surfaces included. Because the second is uncertain, the "
                    "table repeats the times for 300 and 1,200 kJ per degree. The "
                    "card above assumes a lighter room. Server watts are "
                    "illustrative."
                ),
                technical=(
                    "Unsourced estimates: UA 30 W/K by default (closed office to "
                    "corridor and neighbours), C 650 kJ/K with a 300 to 1,200 kJ/K band. "
                    "The heat-sink card uses C = 3 x the air's heat capacity. "
                    "Wall watts are the trace's illustrative figures, held "
                    "constant."
                ),
                expert="Unsourced: UA 30 W/K default, C 650 kJ/K (300 to 1,200). Watts illustrative.",
            ),
            L(
                standard=(
                    "One temperature for the whole room and constant watts. The "
                    "model has no sun, no people and no heat left in the walls "
                    "from the day, which is why it can name the building's share "
                    "only as one number of watts and not say where they come from."
                ),
                novice=(
                    "This is a simple picture. It gives the whole room one "
                    "temperature and has the server drawing the same power all "
                    "night. It leaves out sunshine, people and the warmth the "
                    "walls kept from the day. So it can say how many watts the "
                    "building must be adding, but not which of those things is "
                    "adding them."
                ),
                plain=(
                    "The model is one temperature for the room and steady watts. "
                    "It has no sun, people or stored warmth, so the building's "
                    "share comes out as a single number of watts with no "
                    "breakdown."
                ),
                technical=(
                    "Single node, constant Q, surroundings fixed at the start "
                    "temperature; no solar, occupant or stored-wall gain. The "
                    "building's share is the residual heat, unattributed."
                ),
                expert="Single node, constant Q, no solar or stored gain; building share is a residual.",
            ),
        ],
        sources=[
            SourceLink(
                label=(
                    "Dell: PowerEdge T560 Technical Guide, Rev. A02, February 2024, "
                    "Table 19, read 2026-12-18 from a reseller's copy (idle 4.3 B "
                    "at 25 °C ambient and 5.0 B at 28 °C, quietest column)"
                ),
                url=T560_GUIDE_A02_MIRROR_URL,
            ),
            SourceLink(
                label=(
                    "The Engineering ToolBox: Air, Thermophysical Properties, opened "
                    "2026-12-12 (the air's share of the room's heat capacity)"
                ),
                url=AIR_PROPERTIES_URL,
            ),
        ],
    )
