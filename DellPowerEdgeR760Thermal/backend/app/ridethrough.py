"""When the cooling stops (DCI-283): the room this row stands in, as lumps
of heat capacity, and how long each buffer holds the inlets under a line.

Pure, like the engine: it runs the engine and ``twinkit.roomthermal`` and
does arithmetic on the results. ``POST /api/ridethrough`` serves it;
``/api/simulate`` is untouched, and the engine never reads the room.

The row's heat is the engine's own: the wall watts of this server at the
moment the cooling stops, times ``row_servers`` (every wall watt, supply
losses and fan power included, ends up in the room). The room is run three
times, for what was left on the UPS: nothing, the cooling units' fans, or
the fans and the chilled-water pumps.

The servers answer back. As the room warms, their fans speed up and draw
more, they may throttle, and at the inlet limit they power off. So the room
and the engine are run in turn: the room's air becomes timed ``set-inlet``
events, the engine's wall watts become the room's heat, twice over, and the
last change in the air is reported as the residual. The engine is not
changed and the room is not inside its tick.

Derivation, the three independent routes to each number and the deviations
from the catalog spec: ``spec_room_ride_through.md``.
"""

from __future__ import annotations

import math

from twinkit import fluids, roomthermal as rt

from .constants import value as C
from .engine import DT, simulate
from .leveling import L
from .room_constants import ROOM_CONSTANTS, room_value as R
from .models import (
    RideThroughVariant,
    RoomCrossing,
    RoomLine,
    RoomNumbers,
    RoomSensitivity,
    RoomServerResponse,
    RoomSettings,
    Scenario,
    SimEvent,
)

VARIANTS = ("none", "fans", "fans-and-pumps")

#: The room's air must move this far before the engine is told, K.
INLET_EVENT_STEP_K = 0.25
#: Room-then-engine passes after the first constant-heat run: until the air
#: moves less than the tolerance between two, and no more than this many. A
#: power-off moves the heat by the whole row at once, so it takes a pass to
#: find and a pass to confirm.
COUPLING_PASSES = 6
COUPLING_TOLERANCE_K = 0.05
#: The unbroken times are marched at this step for this long at most.
UNBROKEN_DT = 2.0
UNBROKEN_MAX_S = 8 * 3600.0
SWEEP_DT = 5.0
#: The chilled water's properties are read at this temperature, °C: the
#: coldest row ``twinkit.fluids`` has for water, and about where a coil runs.
WATER_AT_C = 10.0

NOTE = L(
    novice=(
        "This is what happens to the room when its cooling plant stops but "
        "the servers keep running. The air in a room holds very little "
        "heat, so on its own it would pass 35 °C in under two minutes. "
        "What buys time is everything else in the room that is as cool as "
        "the air: the metal of the servers and racks, the walls and floor, "
        "and most of all the cold water in the cooling system. The water "
        "only helps if the fans that blow room air across it are still "
        "running, and the water in the pipes only helps if the pumps are "
        "running too. That is the choice: put those fans and pumps on the "
        "battery backup, or accept that the servers overheat while the "
        "chiller restarts. Every size and weight here is a guess about a "
        "room nobody measured, so read the range, not the single figure. "
        "The room is treated as one well-mixed volume, which a real room "
        "is not."
    ),
    standard=(
        "A lumped model of the room: air, server and rack metal, the water "
        "in the coils, the water in the rest of the loop, and the envelope "
        "behind a convective film. The row's heat is this server's wall "
        "power times the row. Coil water counts only while the cooling "
        "units' fans run and loop water only while the pumps run, which is "
        "what putting them on the UPS buys. The servers' response is the "
        "engine's own: the room's air is fed back as inlet temperature, so "
        "fan power rises with it and the inlet limit powers the row off. "
        "Every room constant is an estimate; the range shows what moving "
        "one of them does. One well-mixed air node, containment assumed "
        "intact, no humidity, not CFD."
    ),
    expert=(
        "Five-node lumped room (air, metal, coil water, loop water, "
        "conducting envelope), explicit Euler at 1 s; P = wall W × row. "
        "Gw only with CRAH fans, Gp only with pumps. Coupled to the engine "
        "by set-inlet events, two passes, residual reported. All room "
        "constants estimates; sensitivity is one-at-a-time. Single mixed "
        "air node."
    ),
)


def lines() -> list[RoomLine]:
    return [
        RoomLine(id="recommended", label="ASHRAE recommended",
                 temp_c=C("ashrae_a2_recommended_c")),
        RoomLine(id="a1", label="ASHRAE A1 allowable", temp_c=R("room_a1_allowable_c")),
        RoomLine(id="a2", label="ASHRAE A2 allowable", temp_c=C("ashrae_a2_allowable_c")),
        RoomLine(id="shutdown", label="inlet power-off (estimate)",
                 temp_c=C("inlet_shutdown_c")),
    ]


def settings_of(scenario: Scenario) -> RoomSettings:
    return scenario.environment.room or RoomSettings()


def _envelope(kind: str, area_m2: float, film: float) -> rt.Envelope:
    if kind == "none" or area_m2 <= 0:
        return rt.NO_ENVELOPE
    if kind == "fixed":
        return rt.Envelope("fixed", area_m2, film)
    cells = int(R("room_slab_cells"))
    if kind == "gypsum":
        # A thin board: a sixth of the layers keeps each about 2 mm.
        return rt.Envelope("slab", area_m2, film, R("room_gypsum_k"),
                           R("room_gypsum_rho"), R("room_gypsum_c"),
                           R("room_gypsum_thickness_m"), max(1, cells // 6))
    return rt.Envelope("slab", area_m2, film, R("room_concrete_k"),
                       R("room_concrete_rho"), R("room_concrete_c"),
                       R("room_concrete_thickness_m"), cells)


def racks_for(row_servers: int) -> int:
    return max(1, math.ceil(row_servers / C("aisle_row_servers")))


def build_room(settings: RoomSettings, row_servers: int, row_heat_w: float,
               altitude_m: float = 0.0, *, envelope: str | None = None,
               scale: dict[str, float] | None = None) -> rt.Room:
    """The room for these settings. ``scale`` multiplies named estimates
    (the sensitivity sweep); ``envelope`` overrides the settings' kind."""
    k = scale or {}
    density = C("air_density_sl") * (
        1.0 - C("altitude_density_per_km") * altitude_m / 1000.0)
    water = fluids.rho_cp(fluids.WATER, WATER_AT_C) * 1000.0      # J/(m³·K)
    metal = (row_servers * R("room_server_metal_kj_per_k")
             + racks_for(row_servers) * R("room_rack_kj_per_k")) * 1000.0
    heat = max(row_heat_w, 1.0)
    return rt.Room(
        air_j_per_k=density * C("air_cp") * settings.volume_m3 * k.get("volume", 1.0),
        metal_j_per_k=metal * k.get("metal", 1.0),
        metal_w_per_k=row_servers * R("room_server_coupling_w_per_k") * k.get("coupling", 1.0),
        coil_j_per_k=settings.coil_water_l / 1000.0 * water * k.get("coil", 1.0),
        loop_j_per_k=settings.loop_water_m3 * water * k.get("loop", 1.0),
        coil_w_per_k=heat / (R("room_coil_approach_k") * k.get("coil_approach", 1.0)),
        pump_w_per_k=heat / (R("room_loop_approach_k") * k.get("loop_approach", 1.0)),
        envelope=_envelope(envelope or settings.envelope, settings.envelope_m2,
                           R("room_film_w_m2k") * k.get("film", 1.0)),
    )


def outage_plant(on_ups: str) -> rt.Plant:
    return rt.Plant(fans=on_ups != "none", pumps=on_ups == "fans-and-pumps",
                    chiller_w=0.0)


def run_room(room: rt.Room, supply_c: float, heat_w: list[float], on_ups: str,
             stop_at: int, restart_at: int | None, dt: float = DT) -> list[rt.State]:
    """The room's state at each tick of ``heat_w`` (one entry per ``dt``).
    Until the stop the plant removes the heat and the room holds its steady
    state for the heat at the stop; after it, the buffers take it."""
    design = heat_w[min(stop_at, len(heat_w) - 1)]
    start = rt.steady(room, supply_c, design)
    available = R("room_chiller_capacity_ratio") * design
    ramp = R("room_chiller_ramp_s")
    outage = outage_plant(on_ups)
    out: list[rt.State] = []
    state = start
    for i, p in enumerate(heat_w):
        t = i * dt
        out.append(state)
        if t < stop_at:
            continue
        if restart_at is not None and t >= restart_at:
            back = available * -math.expm1(-(t - restart_at) / ramp)
            hold = rt.chiller_hold_w(state, room, True, start.loop_c, back, dt)
            plant = rt.Plant(True, True, hold)
        else:
            plant = outage
        state = rt.step(state, p, plant, room, dt)
    return out


def unbroken_crossings(room: rt.Room, supply_c: float, heat_w: float, on_ups: str,
                       temps: list[float], dt: float = UNBROKEN_DT,
                       max_s: float = UNBROKEN_MAX_S) -> list[float | None]:
    """Seconds from the stop until the air reaches each of ``temps``
    (ascending), with no restart and the heat held. A fixed-sink or absent
    envelope is answered exactly; a slab is marched."""
    plant = outage_plant(on_ups)
    if room.envelope.kind != "slab":
        return [rt.time_to(c - supply_c, room, plant, heat_w, max_s) for c in temps]
    found: list[float | None] = [None] * len(temps)
    state = rt.steady(room, supply_c, heat_w)
    t, i = 0.0, 0
    while i < len(temps) and temps[i] <= state.air_c:
        found[i] = 0.0
        i += 1
    while i < len(temps) and t < max_s:
        nxt = rt.step(state, heat_w, plant, room, dt)
        while i < len(temps) and nxt.air_c >= temps[i]:
            found[i] = t + dt * (temps[i] - state.air_c) / (nxt.air_c - state.air_c)
            i += 1
        state = nxt
        t += dt
    return found


def _inlet_events(air: list[float], stop_at: int) -> list[SimEvent]:
    """The room's air as set-inlet events, one each time it has moved a
    quarter of a kelvin."""
    events: list[SimEvent] = []
    last = air[min(stop_at, len(air) - 1)]
    for t in range(stop_at + 1, len(air)):
        if abs(air[t] - last) >= INLET_EVENT_STEP_K:
            last = air[t]
            events.append(SimEvent(at_s=t, action="set-inlet", value=round(last, 2)))
    return events


def coupled_scenario(scenario: Scenario, air: list[float], stop_at: int) -> Scenario:
    """The scenario with no room and the room's air as its inlet. The
    reader's own set-inlet events after the stop are dropped: from then on
    the room sets the inlet."""
    kept = [e for e in scenario.events
            if not (e.action == "set-inlet" and e.at_s > stop_at)]
    env = scenario.environment.model_copy(update={"room": None})
    return scenario.model_copy(update={
        "environment": env, "events": kept + _inlet_events(air, stop_at),
    })


def _crossings(air: list[float], stop_at: int, temps: list[RoomLine]) -> list[RoomCrossing]:
    out = []
    for line in temps:
        hit: float | None = None
        for t in range(max(stop_at, 1), len(air)):
            if air[t] >= line.temp_c > air[t - 1]:
                hit = (t - 1 - stop_at) + (line.temp_c - air[t - 1]) / (air[t] - air[t - 1])
                break
        if hit is None and air[min(stop_at, len(air) - 1)] >= line.temp_c:
            hit = 0.0
        out.append(RoomCrossing(line=line.id, after_s=None if hit is None else round(hit, 1)))
    return out


def _ride_through(air: list[float], temps: list[RoomLine]) -> list[float | None]:
    out: list[float | None] = [None]
    for t in range(1, len(air)):
        rate = (air[t] - air[t - 1]) / DT
        nxt = next((l.temp_c for l in temps if l.temp_c > air[t]), None)
        if nxt is None or rate <= 1e-6:
            out.append(None)
        else:
            out.append(round((nxt - air[t]) / rate, 1))
    return out


def variant(scenario: Scenario, settings: RoomSettings, on_ups: str,
            base_heat: list[float]) -> tuple[RideThroughVariant, Scenario]:
    """One UPS choice: the room and the engine run in turn."""
    env = scenario.environment
    n = env.row_servers
    stop_at = min(settings.stop_at_s, scenario.duration_s - 1)
    restart_at = (None if settings.restart_after_s is None
                  else stop_at + settings.restart_after_s)
    design = base_heat[stop_at]
    room = build_room(settings, n, design, env.altitude_m)
    temps = lines()

    heat = [design] * len(base_heat)
    states = run_room(room, env.inlet_c, heat, on_ups, stop_at, restart_at)
    air = [s.air_c for s in states]
    residual = 0.0
    trace, summary, played = [], None, scenario
    for _ in range(COUPLING_PASSES):
        played = coupled_scenario(scenario, air, stop_at)
        trace, _, summary = simulate(played)
        heat = [s.ac_power_w * n for s in trace]
        # Up to the stop the plant is in control whatever the heat does.
        heat[:stop_at] = [design] * stop_at
        states = run_room(room, env.inlet_c, heat, on_ups, stop_at, restart_at)
        new_air = [s.air_c for s in states]
        residual = max(abs(a - b) for a, b in zip(new_air, air))
        air = new_air
        if residual < COUPLING_TOLERANCE_K:
            break

    after = trace[stop_at:]
    throttle = next((s.t - stop_at for s in after
                     if s.cpu_throttling or s.gpu_throttling), None)
    off = next((s.t - stop_at for s in after if not s.powered_on), None)
    peak_i = max(range(len(air)), key=lambda i: air[i])
    unbroken = unbroken_crossings(room, env.inlet_c, design, on_ups,
                                  [l.temp_c for l in temps])
    return RideThroughVariant(
        on_ups=on_ups,
        air_c=[round(a, 2) for a in air],
        metal_c=[round(s.metal_c, 2) for s in states],
        coil_water_c=[round(s.coil_c, 2) for s in states],
        loop_water_c=[round(s.loop_c, 2) for s in states],
        row_heat_w=[round(h, 1) for h in heat],
        ride_through_s=_ride_through(air, temps),
        peak_air_c=round(air[peak_i], 2),
        peak_after_s=peak_i - stop_at,
        crossings=_crossings(air, stop_at, temps),
        unbroken=[RoomCrossing(line=l.id, after_s=None if u is None else round(u, 1))
                  for l, u in zip(temps, unbroken)],
        server=RoomServerResponse(
            throttle_after_s=throttle,
            shutdown_after_s=off,
            shutdown_reason=summary.shutdown_reason if off is not None else "",
            peak_fan_rpm_pct=max(s.fan_rpm_pct for s in after),
            peak_row_heat_w=round(max(heat[stop_at:]), 1),
        ),
        coupling_residual_k=round(residual, 3),
    ), played


#: The one-at-a-time sweep: (id, label, low text, high text, low kwargs, high kwargs).
def _sweep_rows() -> list[tuple[str, str, str, str, dict, dict]]:
    def scaled(key: str) -> tuple[dict, dict]:
        return {"scale": {key: 0.5}}, {"scale": {key: 2.0}}

    rows = [
        ("volume", "room air volume", "half", "double", *scaled("volume")),
        ("metal", "server and rack metal", "half", "double", *scaled("metal")),
        ("coupling", "metal-to-air coupling", "half", "double", *scaled("coupling")),
        ("film", "surface film coefficient", "half", "double", *scaled("film")),
        ("envelope", "what is behind the surfaces", "plasterboard",
         "a sink that never warms", {"envelope": "gypsum"}, {"envelope": "fixed"}),
        ("coil", "water in the coils", "half", "double", *scaled("coil")),
        ("loop", "water in the loop", "half", "double", *scaled("loop")),
        ("coil_approach", "air-to-coil-water approach", "half", "double",
         *scaled("coil_approach")),
        ("loop_approach", "coil-to-loop approach", "half", "double",
         *scaled("loop_approach")),
    ]
    return rows


def sensitivity(settings: RoomSettings, row_servers: int, heat_w: float,
                supply_c: float, altitude_m: float, on_ups: str,
                target_c: float) -> list[RoomSensitivity]:
    """Time to ``target_c``, unbroken, with one estimate moved at a time."""
    def t(**kw) -> float | None:
        room = build_room(settings, row_servers, heat_w, altitude_m, **kw)
        got = unbroken_crossings(room, supply_c, heat_w, on_ups, [target_c],
                                 dt=SWEEP_DT)[0]
        return None if got is None else round(got, 1)

    return [RoomSensitivity(id=i, label=label, low=lo_text, high=hi_text,
                            low_s=t(**lo), high_s=t(**hi))
            for i, label, lo_text, hi_text, lo, hi in _sweep_rows()]


def peak_air_c(settings: RoomSettings, row_servers: int, heat_w: float,
               supply_c: float, altitude_m: float, on_ups: str,
               restart_after_s: int, dt: float = DT) -> float:
    """Hottest the air gets through one restart at a held heat: run until
    the air has turned and fallen back under its value at the restart."""
    room = build_room(settings, row_servers, heat_w, altitude_m)
    ticks = int((restart_after_s + 20 * R("room_chiller_ramp_s")) / dt) + 1
    states = run_room(room, supply_c, [heat_w] * ticks, on_ups, 0,
                      restart_after_s, dt)
    return max(s.air_c for s in states)


def min_loop_m3(settings: RoomSettings, row_servers: int, heat_w: float,
                supply_c: float, altitude_m: float, limit_c: float) -> float | None:
    """Smallest loop, to 0.01 m³, that keeps the air under ``limit_c``
    through the settings' restart with fans and pumps on the UPS."""
    if settings.restart_after_s is None:
        return None

    def holds(m3: float) -> bool:
        s = settings.model_copy(update={"loop_water_m3": m3})
        return peak_air_c(s, row_servers, heat_w, supply_c, altitude_m,
                          "fans-and-pumps", settings.restart_after_s) < limit_c

    if holds(0.0):
        return 0.0
    lo, hi = 0.0, 20.0
    if not holds(hi):
        return None
    while hi - lo > 0.005:
        mid = 0.5 * (lo + hi)
        if holds(mid):
            hi = mid
        else:
            lo = mid
    return math.ceil(hi * 100.0 - 1e-9) / 100.0


def numbers(room: rt.Room, row_servers: int, supply_c: float, heat_w: float) -> RoomNumbers:
    start = rt.steady(room, supply_c, heat_w)
    env = room.envelope
    return RoomNumbers(
        racks=racks_for(row_servers),
        air_kj_per_k=round(room.air_j_per_k / 1000.0, 1),
        metal_kj_per_k=round(room.metal_j_per_k / 1000.0, 1),
        metal_w_per_k=round(room.metal_w_per_k, 1),
        coil_kj_per_k=round(room.coil_j_per_k / 1000.0, 1),
        loop_kj_per_k=round(room.loop_j_per_k / 1000.0, 1),
        coil_w_per_k=round(room.coil_w_per_k, 1),
        pump_w_per_k=round(room.pump_w_per_k, 1),
        envelope_w_per_k=round(env.film_w_m2k * env.area_m2, 1),
        coil_water_c=round(start.coil_c, 2),
        loop_water_c=round(start.loop_c, 2),
    )


def compute(scenario: Scenario) -> dict:
    """Everything ``RideThroughResponse`` carries except the note."""
    settings = settings_of(scenario)
    env = scenario.environment
    bare = scenario.model_copy(update={
        "environment": env.model_copy(update={"room": None})})
    base_trace, _, _ = simulate(bare)
    n = env.row_servers
    base_heat = [s.ac_power_w * n for s in base_trace]
    stop_at = min(settings.stop_at_s, scenario.duration_s - 1)
    design = base_heat[stop_at]
    restart_at = (None if settings.restart_after_s is None
                  else stop_at + settings.restart_after_s)

    variants = []
    played = bare
    for on_ups in VARIANTS:
        v, sc = variant(bare, settings, on_ups, base_heat)
        variants.append(v)
        if on_ups == settings.on_ups:
            played = sc

    a2 = C("ashrae_a2_allowable_c")
    sweep = sensitivity(settings, n, design, env.inlet_c, env.altitude_m,
                        settings.on_ups, a2)
    chosen = next(v for v in variants if v.on_ups == settings.on_ups)
    base = next(c.after_s for c in chosen.unbroken if c.line == "a2")
    moved = [x for row in sweep for x in (row.low_s, row.high_s)]
    never = any(x is None for x in moved) or base is None
    reached = [x for x in moved if x is not None] + ([base] if base is not None else [])
    room = build_room(settings, n, design, env.altitude_m)
    return dict(
        scenario=scenario,
        settings=settings,
        row_servers=n,
        server_heat_w=round(design / n, 1),
        row_heat_w=round(design, 1),
        supply_c=env.inlet_c,
        stop_at_s=stop_at,
        restart_at_s=restart_at,
        room=numbers(room, n, env.inlet_c, design),
        lines=lines(),
        variants=variants,
        base_s=base,
        shortest_s=min(reached) if reached else None,
        # None: at least one setting never reaches the line.
        longest_s=None if never else max(reached),
        sensitivity=sweep,
        min_loop_m3=min_loop_m3(settings, n, design, env.inlet_c, env.altitude_m,
                                C("ashrae_a2_recommended_c")),
        coupled_scenario=played,
        constants=dict(ROOM_CONSTANTS),
    )
