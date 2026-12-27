"""The traces ``GET /api/order`` can serve.

``baseline`` is the default order. ``psu-fail`` (TI-035) orders the ``edge2``
build, warms the cabinet to 52 °C and fails one supply: the server stays up,
and Dell's single-supply line (50 °C) is now below the cabinet.
"""

from __future__ import annotations

from .leveling import L
from twinkit.viz import Viz

from .models import ScenarioInfo, SupplyRow
from .rules import BUILDS, DEFAULT_CHASSIS, SCENARIO_BUILDS, ceiling, with_one_supply
from .viz import VIZ

BASELINE = "baseline"
PSU_FAIL = "psu-fail"

SCENARIOS = [
    ScenarioInfo(
        id=BASELINE,
        name="The order",
        summary=L(
            novice="The order as planned: nothing breaks.",
            standard="The default order: the inference build, warmed to its line.",
            expert="Default order.",
        ),
    ),
    ScenarioInfo(
        id=PSU_FAIL,
        name="One supply fails",
        summary=L(
            novice=(
                "A warm cabinet, and one of the two power supplies stops. The "
                "server keeps running, but it is now hotter than Dell allows "
                "with one supply."
            ),
            standard=(
                "Edge2 build at 52 °C (illustrative) loses a supply: service "
                "stays up, and the line falls from 55 to 50 °C."
            ),
            expert="PSU loss at 52 °C: redundancy holds, Edge2 does not.",
        ),
    ),
]

INTRO_TITLE = L(
    novice="One power supply stops and the server keeps running",
    standard="Power redundancy survives; thermal margin does not",
    expert="PSU loss: 55 to 50 °C",
)

INTRO = L(
    novice=(
        "This server has two power supplies so that one can stop without the "
        "server stopping. It can. But Dell allows the hottest rooms only with "
        "both supplies working. Watch the cabinet warm to 52 degrees, one "
        "supply fail, and the permitted temperature drop to 50. The server "
        "never goes off. Then see two ways back inside the rules: cool the "
        "cabinet, or replace the supply."
    ),
    standard=(
        "The Edge2 build (Gold 6421N, 4 x 64 GB, a supply pair, no drives, no "
        "GPU) at a 52 °C inlet (illustrative) loses one supply. Dell's matrix "
        "supports a single supply only to 50 °C, so partsRunningAboveTheirLine "
        "goes to 1 while the server stays up. Cooling to 50 °C clears it; "
        "replacing the supply restores 55 °C. This is outside Dell's table, not "
        "a predicted failure, and no iDRAC or firmware response is claimed."
    ),
    expert="edge2 at 52 °C, one PSU out: Edge2 to Edge1. Cool or replace.",
)

#: The shared charts, drawing the line in force beside the ordered one.
SCENARIO_VIZ: Viz = VIZ.model_copy(update={"charts": [
    VIZ.charts[0].model_copy(update={
        "fields": ["ambientC", "ceilingNowC", "ceilingC"],
        "labels": ["cabinet inlet", "the line with the supplies working", "the line as ordered"],
    }),
    *VIZ.charts[1:],
]})


def supply_rows(chassis: str = DEFAULT_CHASSIS) -> list[SupplyRow]:
    """Every build's ceiling with two supplies and with one. All four default
    builds carry the pair."""
    return [
        SupplyRow(
            build_id=b.id, name=b.name, chassis=chassis,
            two_supplies_c=ceiling(b.parts, chassis).limit_c,
            one_supply_c=ceiling(with_one_supply(b.parts), chassis).limit_c,
        )
        for b in (*SCENARIO_BUILDS.values(), *BUILDS.values())
    ]
