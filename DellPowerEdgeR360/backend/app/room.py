"""The closet: one air-plus-walls node, warming after its cooling stops.

    C dT/dt = P - UA (T - T_building)

Every constant here is **illustrative**, and the UI says so: Dell publishes
no measured draw for the R360, and nobody measured this closet. The constants
are the DCI-102 spec's worked example: a 3 x 3 x 2.7 m room whose air holds
29.3 kJ/K and whose gypsum walls add an effective 218 kJ/K, 15 W/K of leakage
to a 24 °C building, and 500 W of IT in the room (the server and whatever
shares the closet with it). The lesson does not depend on them: for any load,
a higher ceiling is crossed later, and the closed form says by how much.

Closed form, with the closet starting at the building's temperature ``T0``:

    T(t) = T_b + (P/UA) (1 - exp(-t / tau)),   tau = C / UA
    t(T_lim) = -tau ln(1 - (T_lim - T0) / (P/UA))

``simulate_room`` steps the same equation forward (explicit Euler at
``TICK_S``) so the trace is a simulation and the closed form is its check:
each crossing lands within one tick of the formula (``tests/test_room.py``).

``levers(build)`` asks the other question: what would buy the closet time?
The same node answers it, with one more closed form for the conductance at
which the ceiling is never crossed, ``UA = P / (T_lim - T_b)``, and the
airflow that supplies the part the walls do not, ``Q = (UA - UA_walls) /
(rho c_p)``. The air property is a textbook assumption, not a code figure.

Pure: no I/O, no clock, no randomness.
"""

from __future__ import annotations

import math
from typing import NamedTuple

from twinkit import air

from .leveling import L
from .models import LeverCurve, LeverHold, LeverRow, LeversResponse
from .rules import (
    A3A4_CPU_MAX_W,
    CPU_BY_MODEL,
    DEFAULT_BUILD,
    blocking,
    ceiling_c,
    highest_class,
    outlet_ok,
)
from .rules import Build as RuleBuild

# --- Illustrative constants (DCI-102's worked example; not Dell's) ---------
AIR_J_PER_K = 29_300.0      # 3 x 3 x 2.7 m of air
WALLS_J_PER_K = 218_000.0   # an effective layer of gypsum
C_J_PER_K = AIR_J_PER_K + WALLS_J_PER_K
UA_W_PER_K = 15.0           # leakage to the building
IT_WATTS = 500.0            # everything in the closet, server included
BUILDING_C = 24.0
START_C = 24.0              # the closet was held at the building's temperature
TICK_S = 300                # five minutes
HORIZON_S = 8 * 3600


class Room(NamedTuple):
    c_j_per_k: float = C_J_PER_K
    ua_w_per_k: float = UA_W_PER_K
    it_watts: float = IT_WATTS
    building_c: float = BUILDING_C
    start_c: float = START_C

    @property
    def tau_s(self) -> float:
        return self.c_j_per_k / self.ua_w_per_k

    @property
    def settles_c(self) -> float:
        """Where the closet would end up: T_b + P/UA."""
        return self.building_c + self.it_watts / self.ua_w_per_k

    @property
    def initial_gradient_c_per_h(self) -> float:
        """dT/dt at the moment cooling stops, with T0 = T_b: P / C."""
        return (self.it_watts - self.ua_w_per_k * (self.start_c - self.building_c)) / self.c_j_per_k * 3600


ROOM = Room()


def temp_at(t_s: float, room: Room = ROOM) -> float:
    """The closed form."""
    return room.settles_c + (room.start_c - room.settles_c) * math.exp(-t_s / room.tau_s)


def crossing_s(limit_c: float, room: Room = ROOM) -> float | None:
    """When the closet reaches ``limit_c``; 0 if it starts there or above,
    None if it never gets there."""
    if limit_c <= room.start_c:
        return 0.0
    if limit_c >= room.settles_c:
        return None
    return -room.tau_s * math.log(1 - (limit_c - room.start_c) / (room.settles_c - room.start_c))


def gradient_over_c(window_s: float, room: Room = ROOM) -> float:
    """The largest rise in any window of ``window_s`` seconds: the first one,
    because the closet warms fastest at the start."""
    return temp_at(window_s, room) - temp_at(0.0, room)


def simulate_room(room: Room = ROOM, tick_s: int = TICK_S, horizon_s: int = HORIZON_S) -> list[float]:
    """The closet temperature at every tick from 0 to ``horizon_s``, stepped
    with explicit Euler."""
    temps = [room.start_c]
    t = room.start_c
    for _ in range(horizon_s // tick_s):
        t += (room.it_watts - room.ua_w_per_k * (t - room.building_c)) / room.c_j_per_k * tick_s
        temps.append(t)
    return temps


def simulated_crossing_s(limit_c: float, room: Room = ROOM, tick_s: int = TICK_S,
                         horizon_s: int = HORIZON_S) -> int | None:
    """The first tick at which the simulated closet is at or above the limit."""
    for i, t in enumerate(simulate_room(room, tick_s, horizon_s)):
        if t >= limit_c:
            return i * tick_s
    return None


# --- The levers (TI-096) ------------------------------------------------------
#: rho c_p of air near room temperature at sea level, J/(m3 K). Textbook dry
#: air: 1.2041 kg/m3 at 20 °C
#: (https://en.wikipedia.org/wiki/Density_of_air) times about 1,005 J/(kg K),
#: which is 1,210; TI-096's 1,206 is used: twinkit.air's constant-mode
#: density (1.2) times its c_p (1005), so it is named there (DCI-320). An
#: assumption, not a standard.
AIR_J_PER_M3_K = air.CONSTANT_DENSITY * air.CP_AIR  # 1206.0 exactly
CFM_PER_L_PER_S = 2.118880
#: The least load the planner lets the reader leave running. Dell publishes no
#: R360 draw, so this is only the slider's floor, not the server's share.
MIN_IT_WATTS = 100.0
#: The most conductance the planner offers: eight times the walls alone.
MAX_UA_W_PER_K = 120.0
CANNOT_HOLD = "cannot be held by ventilation"

LEAD = L(
    novice=(
        "Three things can buy this closet more time: the warmest air the server is allowed "
        "(which the order form decides), how many watts of equipment stay switched on, and how "
        "easily the heat can get out of the room. Move the sliders to try the last two."
    ),
    standard=(
        "A closet operator has three levers: the build's ceiling, the watts left running, and "
        "how easily the room loses heat. The sliders set the last two."
    ),
    expert="Levers: T_lim (parts), P (load shed), UA (ventilation).",
)
BUILDING_NOTE = L(
    novice=(
        "The open door or fan figures assume the rest of the building stays at 24 °C. If the "
        "building's own cooling has failed too, the air coming in is warm as well and these "
        "figures do not hold."
    ),
    standard=(
        "The door or fan figures assume the building stays at 24 °C, which fails if the "
        "building's cooling failed too."
    ),
    expert="Assumes T_b = 24 °C; void if building cooling is also lost.",
)
SECURITY_NOTE = L(
    novice=(
        "A locked closet door keeps people away from the network equipment. Do not prop it open "
        "as the plan. A fan fitted in the wall, pushing air out, is the lasting way to do this."
    ),
    standard=(
        "The closet door is a security control. A fitted exhaust fan is the durable form of this "
        "lever; a propped door is not."
    ),
    expert="Door is a security control; fit an exhaust fan.",
)
NODE_NOTE = L(
    novice=(
        "The sums treat the closet as if its air were stirred evenly all the time. A real open "
        "doorway swaps air less well than that, so it will help less than shown here."
    ),
    standard=(
        "The model is one well-mixed node. A doorway exchanges air less well than that, so an "
        "open door does less than the conductance suggests."
    ),
    expert="Single well-mixed node; overstates doorway exchange.",
)
ESTIMATE_NOTE = L(
    novice=(
        "Every number about the room is an estimate. The airflow comes from the textbook figure "
        "for how much heat air can carry (1,206 joules per cubic metre per degree at sea level, "
        "less in thin air). This is arithmetic, not ventilation advice or a building rule; ask "
        "someone who knows the local rules before fitting anything."
    ),
    standard=(
        "Room constants are estimated. Airflow uses textbook dry air (rho c_p 1,206 J/(m3 K) at "
        "sea level, scaled by air pressure with altitude). It is arithmetic, not advice or a code "
        "requirement; check local ventilation guidance."
    ),
    expert="Estimated room; rho c_p 1,206 J/(m3 K) x p/p0. Not a code figure, not advice.",
)


def air_j_per_m3_k(altitude_m: float = 0.0) -> float:
    """rho c_p at a site: density follows the standard atmosphere's pressure
    ratio at the same room temperature."""
    return AIR_J_PER_M3_K * (1 - 2.25577e-5 * altitude_m) ** 5.2559


def ua_to_hold(limit_c: float, room: Room = ROOM) -> float | None:
    """The least total conductance at which the closet never passes
    ``limit_c``; None when the building is already that warm, so that no
    amount of its air can hold the ceiling."""
    if limit_c <= room.building_c:
        return None
    ua = math.ceil(room.it_watts / (limit_c - room.building_c) * 1e4) / 1e4
    while room._replace(ua_w_per_k=ua).settles_c > limit_c:  # float rounding
        ua = math.nextafter(ua, math.inf)
    return ua


def airflow_l_per_s(ua_w_per_k: float, altitude_m: float = 0.0, walls: float = UA_W_PER_K) -> float:
    """Building air through the closet that supplies what the walls do not."""
    return max(0.0, ua_w_per_k - walls) / air_j_per_m3_k(altitude_m) * 1000


def swapped(b: RuleBuild) -> tuple[RuleBuild, list[str]]:
    """The build with every part Dell's A3/A4 list refuses swapped out, and
    the swaps in words."""
    refused_parts = blocking(b, "A3")
    words = []
    if "cpu-95" in refused_parts:
        old = CPU_BY_MODEL[b.cpu]
        model = "E-2478" if old.family == "Xeon E" else "6357P"
        words.append(f"an {A3A4_CPU_MAX_W} W Xeon {model} for the {old.tdp_watts} W {old.model}")
        b = b._replace(cpu=model)
    if "slot-boss" in refused_parts:
        words.append("the riser for the BOSS-N1")
        b = b._replace(slot="riser")
    if "gpu-a2" in refused_parts:
        words.append("no A2 GPU")
        b = b._replace(gpu=False)
    if "card-over25" in refused_parts:
        words.append("a Dell-qualified card of 25 W or less")
        b = b._replace(card="dell-le25")
    if "psu-1" in refused_parts:
        words.append("a second power supply")
        b = b._replace(psus=2)
    return b, words


def _seconds_or_forever(limit_c: float, room: Room) -> float:
    s = crossing_s(limit_c, room)
    return math.inf if s is None else s


def _matching_ua(limit_c: float, target_s: float, room: Room) -> float:
    """The conductance at which ventilation alone lasts ``target_s``. The
    crossing time rises with UA, so bisect."""
    low, high = room.ua_w_per_k, ua_to_hold(limit_c, room)
    for _ in range(60):
        mid = (low + high) / 2
        if _seconds_or_forever(limit_c, room._replace(ua_w_per_k=mid)) < target_s:
            low = mid
        else:
            high = mid
    return high


def levers(b: RuleBuild = DEFAULT_BUILD, it_watts: float = IT_WATTS, ua: float = UA_W_PER_K,
           room: Room = ROOM) -> LeversResponse:
    """What buys this build time once the closet's cooling stops: each lever
    alone, the reader's two together, and the conductance that never crosses."""
    base = dict(it_watts=it_watts, ua_w_per_k=ua, walls_ua_w_per_k=room.ua_w_per_k,
                building_c=room.building_c, lead=LEAD, building_note=BUILDING_NOTE,
                security_note=SECURITY_NOTE, node_note=NODE_NOTE, estimate_note=ESTIMATE_NOTE)
    top = highest_class(b)
    if top == "" or not outlet_ok(b):
        return LeversResponse(refused=True, rows=[], holds=[], best_ids=[], **base)
    limit = ceiling_c(b)

    def row(rid: str, label: str, cls: str, t: float, r: Room) -> tuple[LeverRow, float]:
        s = _seconds_or_forever(t, r)
        return LeverRow(id=rid, label=label, class_id=cls, limit_c=round(t, 2), it_watts=r.it_watts,
                        ua_w_per_k=r.ua_w_per_k,
                        hours=None if math.isinf(s) else round(s / 3600, 2)), s

    built, built_s = row("as-built", "As built", top, limit, room)
    rows = [built]
    alone: dict[str, float] = {}
    ceilings = [(top, limit)]
    swap, words = swapped(b)
    swap_s = None
    if words:
        swap_class, swap_limit = highest_class(swap), ceiling_c(swap)
        r, swap_s = row("swap", f"Parts swapped, keeps {swap_class}", swap_class, swap_limit, room)
        rows.append(r)
        alone["swap"] = swap_s
        ceilings.append((swap_class, swap_limit))
    for rid, label, changed in (
        ("shed", f"Only {it_watts:g} W left running", room._replace(it_watts=it_watts)),
        ("ventilate", f"Room loses {ua:g} W/K", room._replace(ua_w_per_k=ua)),
        ("both", "Both sliders together", room._replace(it_watts=it_watts, ua_w_per_k=ua)),
    ):
        r, s = row(rid, label, top, limit, changed)
        rows.append(r)
        if rid != "both":
            alone[rid] = s
    most = max(alone.values())
    best = [k for k, v in alone.items() if v == most] if most > built_s else []

    holds = []
    for cls, t in ceilings:
        need = ua_to_hold(t, room._replace(it_watts=it_watts))
        if need is None:
            holds.append(LeverHold(class_id=cls, limit_c=round(t, 2), ua_w_per_k=None,
                                   airflow_l_per_s=None, airflow_cfm=None, message=CANNOT_HOLD))
            continue
        q = airflow_l_per_s(need, b.altitude_m, room.ua_w_per_k)
        holds.append(LeverHold(
            class_id=cls, limit_c=round(t, 2), ua_w_per_k=need, airflow_l_per_s=round(q, 2),
            airflow_cfm=round(q * CFM_PER_L_PER_S, 1),
            message="" if need > room.ua_w_per_k else "the walls alone hold it",
        ))

    # What ventilation alone must reach, at full load, to equal the part swap.
    match_ua = match_q = None
    if (swap_s is not None and built_s < swap_s < math.inf
            and ua_to_hold(limit, room) is not None):
        m = _matching_ua(limit, swap_s, room)
        match_ua = round(m, 2)
        match_q = round(airflow_l_per_s(m, b.altitude_m, room.ua_w_per_k), 2)

    times = list(range(0, HORIZON_S + 1, TICK_S))
    yours = room._replace(it_watts=it_watts, ua_w_per_k=ua)
    curve = LeverCurve(
        hours=[round(t / 3600, 4) for t in times],
        as_built_c=[round(temp_at(t, room), 2) for t in times],
        yours_c=[round(temp_at(t, yours), 2) for t in times],
    )
    return LeversResponse(refused=False, rows=rows, holds=holds, best_ids=best, swaps=words,
                          match_ua_w_per_k=match_ua, match_airflow_l_per_s=match_q, curve=curve, **base)
