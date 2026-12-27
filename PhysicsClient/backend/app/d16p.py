"""Dell 16 Plus 2-in-1 (DB06250) in PhysicsClient (DCI-317): the figures, the
posture arithmetic and the first-touch arithmetic.

Pure (AST-checked like the engine). What Dell and Intel print is kept apart
from what this model assumes: Dell publishes no power limit for this machine
in any posture, and no Dell document read for this build says where its vents
are or how far its hinge turns, so every posture row is an estimate.
"""

from __future__ import annotations

from .constants import (
    POSTURE_RULES,
    SHELL_MATERIALS,
    SKIN_EFFUSIVITY,
    effusivity,
    value as C,
)
from .sheets import Fact, Sheet

DELL_URL = "https://www.dell.com/en-us/shop/dell-laptops/spd/dellplus162n1laptopdb06250"
INTEL_URL = "https://www.intel.com/content/www/us/en/products/sku/240960/intel-core-ultra-5-processor-226v-8m-cache-up-to-4-50-ghz/specifications.html"

_DELL = (
    "dell.com US product page, Dell 16 Plus 2-in-1 (DB06250), tech specs, read 2026-12-19 "
    "(Add to Cart shown): " + DELL_URL
)
_INTEL = (
    "Intel product specifications, Core Ultra 5 226V (SKU 240960), read 2026-12-19: "
    "Processor Base Power 17 W, Maximum Turbo Power 37 W, Minimum Assured Power 8 W: " + INTEL_URL
)

FACTS: dict[str, Fact] = {
    "cpu_base_w": Fact(17, "W", _INTEL, False),
    "cpu_turbo_w": Fact(37, "W", _INTEL, False),
    "cpu_min_assured_w": Fact(8, "W", _INTEL, False),
    "battery_wh": Fact(64, "Wh", _DELL + " — '4-Cell 64Whr (Integrated)'", False),
    "weight_kg": Fact(2.05, "kg (starting)", _DELL + " — 'Starting weight : 4.52 lb (2.05 kg)'", False),
    "height_mm": Fact(16.99, "mm", _DELL, False),
    "width_mm": Fact(356.78, "mm", _DELL, False),
    "depth_mm": Fact(250.60, "mm", _DELL, False),
    "price_usd": Fact(1429.99, "USD", _DELL + " — Ultra 5 226V, 16 GB, 512 GB, FHD+ touch", False),
    "base_cover": Fact("aluminium", "", _DELL + " — 'LCD cover / base cover: Aluminium'", False),
    "palm_rest": Fact("plastic", "", _DELL + " — 'Bezel / palmrest cover: Plastic'; the polymer is not named", False),
    "desk_budget_w": Fact(
        17, "W",
        "estimate: Dell is taken to run the 226V at Intel's base power on a desk; Dell publishes no limit",
        True,
    ),
    "rest_of_system_w": Fact(6, "W", "estimate: 16-inch 300-nit touch panel, memory, storage and board", True),
    "adapter_w": Fact(
        65, "W",
        "estimate: the product page read lists no adapter wattage; 65 W is a common USB-C laptop adapter",
        True,
    ),
}

NOT_PUBLISHED = [
    "The adapter's wattage (the product page lists none).",
    "The hinge's range in degrees. The page's spec table does not say 360; only its review summary describes a hinge that moves between laptop and tablet modes.",
    "Where the vents are. No owner's or service manual was read for this build, so the intake is assumed to be on the bottom cover.",
    "Any power limit, in any posture, and any operating temperature.",
]

NOTES = [
    "Every posture factor is this model's estimate. The lap figure (0.70) is the one the simulator has always used; the held-tablet figure (0.55) was chosen for this machine.",
    "The simulator applies the desk budget from the first second, so this preset never shows Intel's 37 W turbo. A real machine would burst above its sustained budget for a short time.",
    "The palm rest is plastic by Dell's page, which does not name the polymer, so the preset leaves that surface's material unstated. The ABS row below is a what-if.",
    "The aluminium row is the pure metal's; a wrought alloy conducts about a third less, which changes the first-touch figure by well under 1 K.",
    "The map drawn for this preset is the simulator's Pro Max interior, the only thin-laptop map it has. This machine has no discrete GPU.",
]


def F(name: str) -> float:
    return float(FACTS[name].value)


def posture_budget_w(posture: str, factor: float | None = None) -> float:
    """Desk budget times the posture's factor (the rule table's by default)."""
    f = POSTURE_RULES[posture].budget_factor if factor is None else factor
    return F("desk_budget_w") * f


def floor_factor() -> float:
    """The posture factor below which the budget asks the processor for less
    than Intel's minimum assured power."""
    return F("cpu_min_assured_w") / F("desk_budget_w")


def surface_at_first_touch_cap(e_surface: float, cap_c: float | None = None,
                               skin_c: float | None = None) -> float:
    """The surface temperature whose first touch reads ``cap_c``: the contact
    formula T = (e_s T_s + e_k T_k) / (e_s + e_k) solved for T_s."""
    cap = C("skin_cap_c") if cap_c is None else cap_c
    skin = C("skin_ref_c") if skin_c is None else skin_c
    return cap + (cap - skin) * SKIN_EFFUSIVITY / e_surface


def material_effusivity(key: str) -> float:
    m = SHELL_MATERIALS[key]
    return effusivity(m.k_w_mk, m.rho_kg_m3, m.c_j_kgk)


def posture_table() -> list[dict[str, object]]:
    rows = []
    for key, r in POSTURE_RULES.items():
        w = posture_budget_w(key)
        rows.append({
            "posture": key,
            "label": r.label,
            "touches": r.touched_surface,
            "intakeOpen": r.intake_open,
            "factor": r.budget_factor,
            "budgetW": round(w, 2),
            "aboveMinAssuredW": round(w - F("cpu_min_assured_w"), 2),
            "estimated": r.estimated,
        })
    return rows


def touch_table() -> list[dict[str, object]]:
    rows = []
    for key in ("aluminium", "abs"):
        e = material_effusivity(key)
        rows.append({
            "material": key,
            "effusivity": round(e),
            "surfaceAtCapC": round(surface_at_first_touch_cap(e), 1),
            "estimated": True,   # the cap and the skin temperature are estimates
        })
    return rows


SHEET = Sheet(
    id="dell-16-plus-2in1",
    name="Dell 16 Plus 2-in-1",
    model="DB06250",
    lesson="The posture, not the processor, sets the sustained watts.",
    preset_ids=("dell-16-plus-2in1",),
    scenario_id="fold-it-back",
    facts=FACTS,
    not_published=NOT_PUBLISHED,
    notes=NOTES,
    tables={
        "postures": posture_table(),
        "firstTouch": touch_table(),
        "floorFactor": round(floor_factor(), 3),
        "skinCapC": C("skin_cap_c"),
        "skinC": C("skin_ref_c"),
    },
)
