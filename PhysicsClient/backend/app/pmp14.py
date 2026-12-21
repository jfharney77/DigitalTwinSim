"""Dell Pro Max 14 Premium (MA14250) in PhysicsClient (DCI-292): the figures,
the shell arithmetic and the capped-clock arithmetic.

Pure (AST-checked like the engine). Dell's page prints no GPU wattage for
this chassis and NVIDIA's ranges are not what an OEM configures, so the GPU
power both presets run at is an estimate, the same one on both. The result
that does not depend on it is the ratio: at any equal power below both
cards' clock ceilings, the wider chip is ahead by its core ratio to the
power (1 - 1/a).
"""

from __future__ import annotations

from .constants import value as C
from .pm14 import F as pm14
from .sheets import Fact, Sheet

DELL_URL = "https://www.dell.com/en-us/shop/dell-laptops/spd/dellpromaxpremium14laptopma14250"
NVIDIA_URL = "https://www.nvidia.com/en-gb/products/workstations/professional-laptops/compare/"

_DELL = (
    "dell.com US product page, Dell Pro Max 14 Premium (MA14250), read 2026-12-19 (the buy "
    "button showed a 'technical issue' notice): " + DELL_URL
)
_NVIDIA = (
    "NVIDIA, 'Compare Professional Laptop GPUs' (en-gb), read 2026-12-19; power is 'maximum "
    "possible power consumption including the Dynamic Boost algorithm', and NVIDIA says to ask "
    "the OEM for a system's own figure: " + NVIDIA_URL
)

FACTS: dict[str, Fact] = {
    "cpu_label_w": Fact(45, "W", _DELL + " — '45W' on the Core Ultra 7 265H line", False),
    "battery_wh": Fact(72, "Wh", _DELL + " — '4 cell, 72Whr, Express Charge Capable battery'", False),
    "adapter_base_w": Fact(100, "W", _DELL + " — '100W USB-C AC Adapter' (selected)", False),
    "adapter_large_w": Fact(130, "W", _DELL + " — '130W USB-C AC Adapter', + $20.00; a 105 W one is also listed", False),
    "weight_kg": Fact(1.61, "kg (starting)", _DELL, False),
    "width_mm": Fact(310.60, "mm", _DELL, False),
    "depth_mm": Fact(212.46, "mm", _DELL, False),
    "peak_height_oled_mm": Fact(19.72, "mm", _DELL + " — OLED display option; 20.12 mm with the FHD panel", False),
    "price_usd": Fact(5032.00, "USD", _DELL + " — the configuration shown, integrated graphics", False),
    "rtx1000_price_usd": Fact(680, "USD", _DELL + " — NVIDIA RTX PRO 1000 Blackwell, 8 GB GDDR7, + $680.00", False),
    "rtx2000_price_usd": Fact(980, "USD", _DELL + " — NVIDIA RTX PRO 2000 Blackwell, 8 GB GDDR7, + $980.00", False),
    "rtx1000_cores": Fact(2560, "CUDA cores", _NVIDIA, False),
    "rtx2000_cores": Fact(3328, "CUDA cores", _NVIDIA, False),
    "rtx1000_min_w": Fact(35, "W", _NVIDIA + " — 35-115W", False),
    "rtx2000_min_w": Fact(45, "W", _NVIDIA + " — 45-115W", False),
    "rtx_max_w": Fact(115, "W", _NVIDIA + " — both cards", False),
    "gpu_configured_w": Fact(
        50, "W",
        "estimate: inside NVIDIA's ranges for both cards and the same figure the Pro Max 14 "
        "preset uses, so only the shell and the core count differ; Dell does not publish it",
        True,
    ),
    "cpu_sustained_w": Fact(
        45, "W",
        "estimate: the '45W' dell.com prints on the 265H line, read as a sustained limit",
        True,
    ),
}

NOT_PUBLISHED = [
    "The GPU power Dell configures in this chassis, for either card.",
    "The processor's sustained limit in this chassis.",
    "Which adapter ships with which GPU, and the operating temperature range. Dell's manuals were not read for this build.",
]

NOTES = [
    "Only the footprint is modeled. The shell is also 4.93 mm thinner at its peak than the Pro Max 14, which likely costs fan airflow; scaling by area alone probably flatters the thin shell.",
    "In a 22 °C room on a desk neither 14-inch shell reaches the 46 °C skin cap in this model at these watts: the adapter is the nearer limit. The scenario runs in a 35 °C room, where the smaller shell reaches the cap first.",
    "The skin governor steps down while the skin is over the cap and back up only 1.5 K below it, so a clamped machine rests below the ceiling this sheet computes.",
    "The per-core power at the clock ceiling is an estimate (NVIDIA's 115 W over 3,328 cores). It decides where each card stops being held down by its power, not the ratio below that point.",
    "Memory-bound and idle shares of a real render, which would shrink the gap a little further, are not modeled.",
]


def F(name: str) -> float:
    return float(FACTS[name].value)


def footprint_mm2(width_mm: float, depth_mm: float) -> float:
    return width_mm * depth_mm


def area_mm2() -> float:
    return footprint_mm2(F("width_mm"), F("depth_mm"))


def reference_area_mm2() -> float:
    """The Pro Max 14 (MC14250) footprint, from app/pm14.py."""
    return footprint_mm2(pm14("width_mm"), pm14("depth_mm"))


def ceiling_ratio() -> float:
    """This shell's sustained heat at the skin cap over the reference
    shell's, same room and cap: the ratio of the footprints."""
    return area_mm2() / reference_area_mm2()


def capped_lead(cores_a: float, cores_b: float, alpha: float | None = None) -> float:
    """How far ahead a chip of ``cores_a`` is of one of ``cores_b`` at equal
    power, both below their clock ceilings: (Na/Nb)^(1 - 1/a)."""
    a = C("dvfs_exponent") if alpha is None else alpha
    return (cores_a / cores_b) ** (1.0 - 1.0 / a)


def uncapped_lead(cores_a: float, cores_b: float) -> float:
    """The lead when neither is held below the clock ceiling: the core ratio."""
    return cores_a / cores_b


def full_clock_w(cores: float) -> float:
    """The power at which a card of ``cores`` reaches the clock ceiling."""
    return cores * C("gpu_core_full_clock_w")


def dollars_per_point(alpha: float | None = None) -> float:
    """The upgrade's price over the percentage points it buys while capped."""
    lead = capped_lead(F("rtx2000_cores"), F("rtx1000_cores"), alpha)
    return (F("rtx2000_price_usd") - F("rtx1000_price_usd")) / (100.0 * (lead - 1.0))


SHEET = Sheet(
    id="pro-max-14-premium",
    name="Dell Pro Max 14 Premium",
    model="MA14250",
    lesson="When the shell is the limit, a wider GPU buys less than its core count says.",
    preset_ids=("pmp14-1000-130w", "pmp14-2000-130w", "pmp14-2000-100w"),
    scenario_id="same-watts-wider-chip",
    facts=FACTS,
    not_published=NOT_PUBLISHED,
    notes=NOTES,
    tables={
        "areaMm2": round(area_mm2(), 1),
        "referenceAreaMm2": round(reference_area_mm2(), 1),
        "ceilingRatio": round(ceiling_ratio(), 4),
        "cappedLead": round(capped_lead(F("rtx2000_cores"), F("rtx1000_cores")), 3),
        "uncappedLead": round(uncapped_lead(F("rtx2000_cores"), F("rtx1000_cores")), 3),
        "leadBand": [
            {"alpha": a, "lead": round(capped_lead(F("rtx2000_cores"), F("rtx1000_cores"), a), 3)}
            for a in (2.0, 2.5, 3.0)
        ],
        "fullClockW": {
            "rtx1000": round(full_clock_w(F("rtx1000_cores")), 1),
            "rtx2000": round(full_clock_w(F("rtx2000_cores")), 1),
        },
        "upgradeUsd": F("rtx2000_price_usd") - F("rtx1000_price_usd"),
    },
)
