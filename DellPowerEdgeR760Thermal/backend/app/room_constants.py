"""The room's constants (DCI-283): a table of its own, served by
``POST /api/ridethrough`` and not by ``/api/constants``, so that answer and
the engine's units check are what they were before the room existed. The
engine reads none of these.

Every figure is an estimate of a room nobody measured, except one ASHRAE
line; the ride-through answer shows the range they give, not one number.
The unit strings are in the syntax the repo's units checker parses; this
file is not one its vocabulary scans.
"""

from __future__ import annotations

from .models import Constant

ROOM_CONSTANTS: dict[str, Constant] = {
    "room_volume_m3": Constant(
        value=72, unit="m^3",
        source="estimate: a 6 × 4 × 3 m contained room for one row",
        estimated=True,
        blurb="Default air volume of the room the row stands in.",
    ),
    "room_envelope_m2": Constant(
        value=108, unit="m²",
        source="estimate: floor, ceiling and four walls of a 6 × 4 × 3 m room",
        estimated=True,
        blurb="Default surface of slab, walls and ceiling the room's air touches.",
    ),
    "room_film_w_m2k": Constant(
        value=4.0, unit="W/(m^2·K)",
        source=(
            "estimate: natural convection on room surfaces, the low end of "
            "the 2 to 10 W/(m²·K) handbooks give for still to stirred air"
        ),
        estimated=True,
        blurb="Film coefficient between the room's air and its surfaces.",
    ),
    "room_server_metal_kj_per_k": Constant(
        value=16.8, unit="kJ/K",
        source=(
            "estimate: a loaded 2U server taken as 28 kg of steel, aluminium "
            "and copper at a blended 600 J/(kg·K)"
        ),
        estimated=True,
        blurb="Heat capacity of one server's metal.",
    ),
    "room_rack_kj_per_k": Constant(
        value=60.0, unit="kJ/K",
        source="estimate: 120 kg of rack steel at 500 J/(kg·K) per twenty servers",
        estimated=True,
        blurb="Heat capacity of the rack steel around each twenty servers.",
    ),
    "room_server_coupling_w_per_k": Constant(
        value=75.0, unit="W/K",
        source=(
            "estimate: what the server's own fans carry between its metal "
            "and the air passing through it; it gives the air and fins a "
            "time constant of about 40 s"
        ),
        estimated=True,
        blurb="Conductance between one server's metal and the room's air.",
    ),
    "room_coil_water_l": Constant(
        value=50.0, unit="L",
        source="estimate: water standing in the cooling units' coils and headers",
        estimated=True,
        blurb="Default chilled water inside the cooling units' coils.",
    ),
    "room_loop_water_m3": Constant(
        value=0.5, unit="m^3",
        source=(
            "estimate: chilled water in the pipes and any buffer tank the "
            "pumps circulate, beyond the coils"
        ),
        estimated=True,
        blurb="Default chilled water in the rest of the loop.",
    ),
    "room_coil_approach_k": Constant(
        value=12.0, unit="K",
        source=(
            "estimate: 22 °C air over a coil whose water averages 10 °C at "
            "the row's full heat; the coil is taken as sized for this row"
        ),
        estimated=True,
        blurb="How far the coil water sits below the room air before the event.",
    ),
    "room_loop_approach_k": Constant(
        value=5.0, unit="K",
        source=(
            "estimate: a 5 K chilled-water temperature rise at the row's "
            "full heat; the pumps are taken as sized for this row"
        ),
        estimated=True,
        blurb="How far the loop water sits below the coil water before the event.",
    ),
    "room_chiller_capacity_ratio": Constant(
        value=1.25, unit="fraction",
        source="estimate: a chiller sized a quarter over the row's heat",
        estimated=True,
        blurb="Chiller capacity over the row's heat at the moment cooling stopped.",
    ),
    "room_chiller_ramp_s": Constant(
        value=60.0, unit="s",
        source=(
            "estimate: time constant of the chiller coming back to capacity "
            "once it restarts; real restarts add minutes of anti-recycle "
            "delay, which belongs in the restart time"
        ),
        estimated=True,
        blurb="First-order time constant of the chiller's return to capacity.",
    ),
    "room_concrete_k": Constant(
        value=1.4, unit="W/(m·K)",
        source="estimate: handbook value for dense structural concrete",
        estimated=True, blurb="Thermal conductivity of a concrete envelope.",
    ),
    "room_concrete_rho": Constant(
        value=2300.0, unit="kg/m³",
        source="estimate: handbook value for dense structural concrete",
        estimated=True, blurb="Density of a concrete envelope.",
    ),
    "room_concrete_c": Constant(
        value=880.0, unit="J/(kg·K)",
        source="estimate: handbook value for dense structural concrete",
        estimated=True, blurb="Specific heat of a concrete envelope.",
    ),
    "room_concrete_thickness_m": Constant(
        value=0.15, unit="m",
        source=(
            "estimate: a 150 mm slab or wall with nothing leaving its far "
            "face; an hour's heat reaches about 50 mm into it"
        ),
        estimated=True, blurb="Depth of concrete behind every surface.",
    ),
    "room_gypsum_k": Constant(
        value=0.17, unit="W/(m·K)",
        source="estimate: handbook value for gypsum plasterboard",
        estimated=True, blurb="Thermal conductivity of a plasterboard envelope.",
    ),
    "room_gypsum_rho": Constant(
        value=800.0, unit="kg/m³",
        source="estimate: handbook value for gypsum plasterboard",
        estimated=True, blurb="Density of a plasterboard envelope.",
    ),
    "room_gypsum_c": Constant(
        value=1090.0, unit="J/(kg·K)",
        source="estimate: handbook value for gypsum plasterboard",
        estimated=True, blurb="Specific heat of a plasterboard envelope.",
    ),
    "room_gypsum_thickness_m": Constant(
        value=0.0125, unit="m",
        source=(
            "estimate: one 12.5 mm board over an insulated cavity, so "
            "nothing leaves its far face"
        ),
        estimated=True, blurb="Depth of plasterboard behind every surface.",
    ),
    "room_slab_cells": Constant(
        value=30, unit="cells",
        source=(
            "estimate: a numerical setting, the layers a concrete envelope "
            "is cut into; the film flux is within 1% of the semi-infinite "
            "solid's for the first hour"
        ),
        estimated=True, blurb="Layers a conducting envelope is cut into.",
    ),
    "room_a1_allowable_c": Constant(
        value=32, unit="°C",
        source=(
            "ASHRAE class A1 allowable upper bound, as the thermal "
            "guidelines are usually tabulated; not re-read for this block"
        ),
        estimated=False,
        blurb="Upper bound of the ASHRAE A1 allowable inlet band.",
    ),
}


def room_value(name: str) -> float:
    return ROOM_CONSTANTS[name].value
