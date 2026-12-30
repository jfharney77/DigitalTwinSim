"""Dell Pro 14 Essential (PV14250) in PhysicsClient (DCI-287): the figures,
the charging window and the charge-time arithmetic.

Pure (AST-checked like the engine). Dell's UK page says "This device charges
at 27 - 53W" and sells the configuration without a charger. What the laptop
does under 27 W, and whether 53 W is measured at the port or into the pack,
are not on any page read; the model's choices for both are labelled.
"""

from __future__ import annotations

from twinkit import charge

from .sheets import Fact, Sheet

DELL_UK_URL = "https://www.dell.com/en-gb/shop/laptops/spd/dellproessential14laptoppv14250"
DELL_US_URL = "https://www.dell.com/en-us/shop/dell-laptops/spd/dellproessential14laptoppv14250"
INTEL_URL = "https://www.intel.com/content/www/us/en/products/sku/236795/intel-core-7-processor-150u-12m-cache-up-to-5-40-ghz/specifications.html"

_UK = "dell.com UK product page, Dell Pro 14 Essential (PV14250), read 2026-12-19 (Add to Basket shown): " + DELL_UK_URL
_US = "dell.com US product page, Dell Pro 14 Essential (PV14250), read 2026-12-19: " + DELL_US_URL
_INTEL = (
    "Intel product specifications, Core 7 150U (SKU 236795), read 2026-12-19: Processor Base "
    "Power 15 W, Maximum Turbo Power 55 W, Minimum Assured Power 12 W: " + INTEL_URL
)

FACTS: dict[str, Fact] = {
    "charging_floor_w": Fact(27, "W", _UK + " — 'This device charges at 27 - 53W'", False),
    "charging_ceiling_w": Fact(53, "W", _UK + " — 'This device charges at 27 - 53W'", False),
    "charger": Fact("not included", "", _UK + " — 'Charger not included', 'No AC Adapter'", False),
    "battery_wh": Fact(54, "Wh", _UK + " — '4-Cell, 54Whr (Integrated)'; the US page lists the same", False),
    "cpu_base_w": Fact(15, "W", _INTEL, False),
    "cpu_turbo_w": Fact(55, "W", _INTEL, False),
    "cpu_min_assured_w": Fact(12, "W", _INTEL, False),
    "weight_min_kg": Fact(1.56, "kg (minimum)", _UK + " — 1.56 to 1.65 kg; the US page says 1.54 kg", False),
    "brightness_uk_nits": Fact(400, "nits", _UK, False),
    "brightness_us_nits": Fact(300, "nits", _US, False),
    "price_gbp": Fact(
        1166.05, "GBP",
        _UK + " — Core 7 150U, 16 GB, 512 GB, with VAT (£971.71 without); 'Build your own' starts at £1,022.21",
        False,
    ),
    "price_usd": Fact(1349.00, "USD", _US + " — the configuration shown (Core 5 120U)", False),
    "rest_of_system_w": Fact(5, "W", "estimate: 14-inch panel, memory, storage and board", True),
    "rest_of_system_in_a_burst_w": Fact(10, "W", "estimate: the catalog item's figure for the rest of the laptop during a turbo burst", True),
}

NOT_PUBLISHED = [
    "What the laptop does with a charger under 27 W: nothing at all, or a slow-charger warning and a trickle. The model takes nothing from it.",
    "Whether 53 W is measured at the USB-C port or into the pack. The model treats it as the most the laptop takes at the port.",
    "What the separate power-adapter port on the US page's port list accepts.",
    "The sustained power limit this chassis sets on the processor.",
]

NOTES = [
    "Dell's two country pages disagree on the panel (400 nits in the UK, 300 in the US) and the weight; each figure here names its page.",
    "On 2026-12-19 the US page listed the model at $1,349.00 with a buy button; the catalog item had read it as unavailable five days earlier. Both pages listed only the 54 Wh pack.",
    "The pack takes at most 0.8 of its capacity per hour, 43.2 W on 54 Wh, and tapers above 80 %: the shared charge rule every laptop here follows, fitted to Dell's 'about 80 % in an hour'.",
    "The map drawn for this preset is the simulator's Pro Max interior, the only thin-laptop map it has. This machine has no discrete GPU.",
]


def F(name: str) -> float:
    return float(FACTS[name].value)


def available_w(charger_w: float) -> float:
    """What the laptop takes from a charger: nothing under the floor, no more
    than the ceiling."""
    if charger_w < F("charging_floor_w"):
        return 0.0
    return min(charger_w, F("charging_ceiling_w"))


def charge_w(charger_w: float, system_w: float) -> float:
    """Watts into the pack below the taper: the surplus, up to the pack's
    own charge rate (twinkit/charge.py, express)."""
    ask = charge.requested_power_w(charge.Pack(F("battery_wh")), 0.0, charge.MODES["express"])
    return max(0.0, min(available_w(charger_w) - system_w, ask))


def minutes_to_pct(charger_w: float, system_w: float, start_pct: float = 10.0,
                   end_pct: float = 80.0) -> float | None:
    """Minutes from ``start_pct`` to ``end_pct`` at a steady system draw. Only
    below the taper (80 %), where the rate is constant. None if the pack does
    not gain."""
    if end_pct > charge.MODES["express"].knee_pct:
        raise ValueError("the constant-rate arithmetic stops at the taper")
    w = charge_w(charger_w, system_w)
    if w <= 0:
        return None
    return 60.0 * F("battery_wh") * (end_pct - start_pct) / 100.0 / w


def turbo_battery_w(charger_w: float, rest_w: float | None = None) -> float:
    """What the pack supplies during a full turbo burst: Intel's maximum
    turbo power plus the rest of the laptop, less what the charger gives."""
    rest = F("rest_of_system_in_a_burst_w") if rest_w is None else rest_w
    return max(0.0, F("cpu_turbo_w") + rest - available_w(charger_w))


CHARGERS = (27.0, 30.0, 45.0, 65.0, 100.0)
LOADS = {"idle": 6.0, "office": 9.0, "sustained": 20.0}


def charge_table() -> list[dict[str, object]]:
    rows = []
    for c in CHARGERS:
        row: dict[str, object] = {"chargerW": c, "takenW": available_w(c)}
        for name, w in LOADS.items():
            m = minutes_to_pct(c, w)
            row[name + "Min"] = None if m is None else round(m, 1)
        row["turboBatteryW"] = round(turbo_battery_w(c), 1)
        rows.append(row)
    return rows


SHEET = Sheet(
    id="pro-14-essential",
    name="Dell Pro 14 Essential",
    model="PV14250",
    lesson="Sold without a charger: the laptop takes between 27 and 53 W, whatever the charger is rated.",
    preset_ids=("pv14-30w", "pv14-45w", "pv14-65w", "pv14-100w"),
    scenario_id="charger-in-the-drawer",
    facts=FACTS,
    not_published=NOT_PUBLISHED,
    notes=NOTES,
    tables={
        "chargeTo80": charge_table(),
        "loadsW": LOADS,
        "startPct": 10.0,
        "endPct": 80.0,
        "windowW": [F("charging_floor_w"), F("charging_ceiling_w")],
    },
)
