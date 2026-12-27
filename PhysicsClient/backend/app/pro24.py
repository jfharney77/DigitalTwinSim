"""Dell Pro 24 All-in-One (QC24250) in PhysicsClient (DCI-162): the figures the
two presets rest on, and the ledger arithmetic.

Pure (AST-checked like the engine). Dell's and Intel's figures, the 80 PLUS
thresholds and this model's estimates are kept apart.
"""

from __future__ import annotations

from typing import NamedTuple

from .constants import CONSTANTS, PSU_CLASS_SOURCE


class Fact(NamedTuple):
    value: float
    unit: str
    source: str
    estimated: bool


_RATINGS = (
    "Dell Pro 24 All-in-One QC24250 owner's manual, power ratings (160 W internal supply, "
    "80PLUS Bronze), read 2026-12-11: "
    "https://www.dell.com/support/manuals/en-ie/dell-pro-qc24250-aio/dell-pro-24-aio-low65-qc24250-owners-manual/power-ratings?guid=guid-6a7c038c-fdc3-45bf-bbe9-bc03a27ec594&lang=en-us"
)
_ENVIRONMENT = (
    "Dell Pro 24 All-in-One QC24250 owner's manual, operating and storage environment, read 2026-12-11: "
    "https://www.dell.com/support/manuals/en-ie/dell-pro-qc24250-aio/dell-pro-24-aio-low65-qc24250-owners-manual/operating-and-storage-environment?guid=guid-66716c57-d0fe-4f69-ab0b-1ed03be929ae&lang=en-us"
)
_INTEL = (
    "Intel ARK, Core Ultra 5 235, as read by DCI-162 on 2026-12-09 from a stored copy; "
    "not re-read for this build"
)
_DCI162 = (
    "dell.com product page and Dell's product brochure v2 04/2025, as read by DCI-162 on "
    "2026-12-09; not re-read for this build"
)

FACTS: dict[str, Fact] = {
    "psu_w": Fact(160, "W", _RATINGS, False),
    "operating_min_c": Fact(10, "°C", _ENVIRONMENT, False),
    "operating_max_c": Fact(35, "°C", _ENVIRONMENT, False),
    "cpu_base_w": Fact(65, "W", _INTEL, False),
    "cpu_turbo_w": Fact(121, "W", _INTEL, False),
    "panel_inches": Fact(23.8, "in", _DCI162, False),
    "panel_nits": Fact(250, "nits", _DCI162, False),
    "psu_alternative_w": Fact(240, "W", _DCI162 + " — a 240 W 80PLUS Platinum supply, not paired with a model", False),
    "panel_w": Fact(15, "W", "estimate: the panel at 250 nits", True),
    "platform_w": Fact(15, "W", "estimate: board, memory, SSD, fan and Wi-Fi", True),
}

NOTES = [
    "Dell's owner's manual lists one supply for the QC24250, 160 W 80 PLUS Bronze. The 240 W Platinum preset is a what-if: pairing to confirm.",
    "Both efficiency curves are 80 PLUS thresholds, not measurements of Dell's supplies. " + PSU_CLASS_SOURCE + ".",
    "Dell may set the turbo limits in this chassis below Intel's 65 / 121 W; no page read states them.",
    "The owner's manual lists a USB port with PowerShare but no power figure for it, so USB loads are not modeled.",
]


def burst_dc_w() -> float:
    """The arithmetic the spec pins: turbo, panel and platform."""
    return FACTS["cpu_turbo_w"].value + FACTS["panel_w"].value + FACTS["platform_w"].value


def sustained_dc_w() -> float:
    return FACTS["cpu_base_w"].value + FACTS["panel_w"].value + FACTS["platform_w"].value


def supply_load_fraction(dc_w: float, psu_w: float) -> float:
    return dc_w / psu_w


def platform_model_w() -> float:
    """What the engine's constants add up to for 16 GB and one SSD, fan apart."""
    return (
        CONSTANTS["base_aio_w"].value
        + CONSTANTS["ram_w_per_16gb"].value
        + CONSTANTS["nvme_w_each"].value
    )
