"""Dell 100W USB-C GaN Ultra Slim Adapter (492-BDNJ) in PhysicsClient
(DCI-282): the sheet the device panel draws. The physics is ``adapter.py``.

Pure. No figure here was read from Dell on the build day: the product page
redirected to the accessories category from the US, UK and Irish addresses
on 2026-12-19. The name, part numbers, price, size, weight and ratings are
quoted from the catalog item and labelled so; everything else is an estimate.
"""

from __future__ import annotations

from . import adapter
from .constants import value as C
from .sheets import Fact, Sheet

DELL_US_URL = "https://www.dell.com/en-us/shop/dell-100w-usb-c-gan-ultra-slim-adapter/apd/492-bdnj/pc-accessories"

SPEC = adapter.ADAPTERS["dell-gan-100w"]
_Q = adapter.QUOTED + " (" + DELL_US_URL + ")"
_Q_PRICE = (
    "quoted, not re-read: the catalog item (DCI-282) read a stored copy of dell.com's US "
    "search page on 2026-12-13; the product page redirected on 2026-12-19 (" + DELL_US_URL + ")"
)

FACTS: dict[str, Fact] = {
    "dell_part": Fact("492-BDNJ (maker part 5YXW8)", "", _Q_PRICE, False),
    "price_usd": Fact(69.99, "USD", _Q_PRICE, False),
    "rated_output_w": Fact(SPEC.rated_w, "W", _Q + " — 5, 9, 15 and 20 V", False),
    "body_cm": Fact("5.5 x 10.2 x 2.2", "cm", _Q, False),
    "weight_kg": Fact(SPEC.mass_kg, "kg", _Q + " — heavy for the size; it may include the cord", False),
    "rated_room_max_c": Fact(SPEC.rated_ambient_max_c, "°C", _Q + " — operating 0 to 40 °C", False),
    "loss_at_100_w": Fact(round(adapter.loss_w(SPEC, 100.0), 2), "W", SPEC.curve_source, True),
    "loss_at_45_w": Fact(round(adapter.loss_w(SPEC, 45.0), 2), "W", SPEC.curve_source, True),
    "no_load_w": Fact(SPEC.no_load_w, "W", "estimate: no standby figure was read", True),
    "film_coefficient": Fact(
        adapter.PLACEMENTS["desk"].h_w_m2k, "W/(m²·K)", adapter.PLACEMENTS["desk"].source, True,
    ),
    "specific_heat": Fact(
        SPEC.specific_heat_j_kgk, "J/(kg·K)", "estimate: potting compound and plastic", True,
    ),
}

NOT_PUBLISHED = [
    "The adapter's efficiency at any load. The curve here is fitted to two assumed points.",
    "The temperature at which the adapter protects itself. The model has none, so a covered brick at full load reads a steady temperature a real one would not be allowed to reach.",
    "Whether the 330 g includes the cord.",
]

NOTES = [
    "The surface temperature is an energy balance on one lump: the brick's loss leaves through the faces left in air. It is a model, not a safety figure, and no touch-temperature limit is quoted.",
    "On a desk the base is treated as insulated; on a cushion the base and one long side are, and the air moves less. Both are estimates.",
    "Every other laptop in this simulator converts at a flat "
    + f"{C('charger_efficiency'):.0%}"
    + ", which reads 111.1 W at the wall for 100 W out; this curve reads 108.7 W.",
    "The map drawn for these presets is the simulator's Pro Max interior; the laptop is the Pro Max 14 preset on its 100 W adapter.",
]


def flat_wall_w(out_w: float) -> float:
    """The wall draw the flat efficiency gives, for comparison."""
    return out_w / C("charger_efficiency")


SHEET = Sheet(
    id="gan-100w-adapter",
    name="Dell 100W USB-C GaN Ultra Slim Adapter",
    model="492-BDNJ",
    lesson="The adapter's heat follows the laptop's work, not the label: a few watts from a small body is a warm brick, and where it lies decides how warm.",
    preset_ids=("pm14-gan-desk", "pm14-gan-cushion"),
    scenario_id="the-bricks-own-heat",
    facts=FACTS,
    not_published=NOT_PUBLISHED,
    notes=NOTES,
    tables={
        "adapterLoss": adapter.loss_table(SPEC),
        "adapterRise": adapter.rise_table(SPEC),
        "adapterAverageEfficiencyPct": round(100.0 * adapter.average_efficiency(SPEC), 1),
        "adapterVolumeCm3": round(adapter.volume_cm3(SPEC), 1),
        "adapterRatedW": SPEC.rated_w,
        "adapterRatedRoomMaxC": SPEC.rated_ambient_max_c,
        "flatWallAt100W": round(flat_wall_w(100.0), 1),
    },
)
