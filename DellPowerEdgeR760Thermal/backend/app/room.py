"""The room a row of these servers stands in (DCI-283), built from its
settings and the room's estimates. Shared by the engine, which ticks the
room inside a run that has a ``cooling-stop`` event, and by
``POST /api/ridethrough``, which runs it beside the engine.

Pure, like the engine: ``twinkit.roomthermal`` does the physics, this module
only turns ``RoomSettings`` and ``ROOM_CONSTANTS`` into its arguments.
"""

from __future__ import annotations

import math

from twinkit import fluids, roomthermal as rt

from .constants import value as C
from .models import RoomLine, RoomSettings
from .room_constants import room_value as R

#: What a cooling stop leaves on the UPS, by the event's ``index``.
ON_UPS = ("none", "fans", "fans-and-pumps")

#: With the cooling units' fans stopped and no gaps at all, a contained
#: aisle would stall the servers' fans; the engine holds their flow at this
#: share of free air instead. A numerical guard, not a measured figure: it
#: acts only at a leak area of (almost) zero.
SEALED_FLOW_FLOOR = 0.01

#: The chilled water's properties are read at this temperature, °C: the
#: coldest row ``twinkit.fluids`` has for water, and about where a coil runs.
WATER_AT_C = 10.0


def lines() -> list[RoomLine]:
    return [
        RoomLine(id="recommended", label="ASHRAE recommended",
                 temp_c=C("ashrae_a2_recommended_c")),
        RoomLine(id="a1", label="ASHRAE A1 allowable", temp_c=R("room_a1_allowable_c")),
        RoomLine(id="a2", label="ASHRAE A2 allowable", temp_c=C("ashrae_a2_allowable_c")),
        RoomLine(id="shutdown", label="inlet power-off (estimate)",
                 temp_c=C("inlet_shutdown_c")),
    ]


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


def restart_plant(state: rt.State, room: rt.Room, start: rt.State,
                  design_w: float, since_restart_s: float, dt: float) -> rt.Plant:
    """Fans, pumps and a chiller coming back to capacity on a first-order
    ramp, holding the loop at the temperature it had before the stop."""
    available = R("room_chiller_capacity_ratio") * design_w
    back = available * -math.expm1(-since_restart_s / R("room_chiller_ramp_s"))
    hold = rt.chiller_hold_w(state, room, True, start.loop_c, back, dt)
    return rt.Plant(True, True, hold)


def next_line_s(air_prev_c: float, air_c: float, dt: float,
                temps: list[float]) -> float | None:
    """Seconds until the air reaches the next of ``temps`` at the rate it
    rose over the last ``dt``; None while it is not rising or is over all."""
    rate = (air_c - air_prev_c) / dt
    nxt = next((x for x in temps if x > air_c), None)
    if nxt is None or rate <= 1e-6:
        return None
    return (nxt - air_c) / rate
