"""Dell Pro Max 18 Plus (MB18250) in PhysicsClient (DCI-212): the figures the
two presets rest on, each with where it came from.

Pure (AST-checked like the engine). Vendors' figures, one reviewer's reading
and this model's own rule are kept apart.
"""

from __future__ import annotations

from typing import NamedTuple


class Fact(NamedTuple):
    value: float
    unit: str
    source: str
    estimated: bool


_REQUIREMENTS = (
    "Dell Pro Max 18 Plus MB18250 owner's manual, power adapter requirements, read 2026-12-11: "
    "https://www.dell.com/support/manuals/en-us/dell-pro-max-mb18250-laptop/dell-pro-max-18-plus-mb18250-owners-manual/power-adapter-requirements-of-dell-pro-max-18-plus-mb18250?guid=guid-0c16b42c-281e-49a3-8778-bc65f3ad058a&lang=en-us"
)
_ADAPTERS = (
    "Dell Pro Max 18 Plus MB18250 owner's manual, power adapter specifications, read 2026-12-11: "
    "https://www.dell.com/support/manuals/en-us/dell-pro-max-mb18250-laptop/dell-pro-max-18-plus-mb18250-owners-manual/power-adapter?guid=guid-734fb61c-7d03-4130-b047-91788f27d9bd&lang=en-us"
)
_SHEET = (
    "Dell Pro Max 18 Plus spec sheet (delltechnologies.com) as read by DCI-212 on 2026-12-11; "
    "not re-read for this build: the sheet returned 403"
)
_REVIEW = (
    "StorageReview, Dell Pro Max 18 Plus review (12 September 2025, modified 29 October 2026), "
    "read 2026-12-11: https://www.storagereview.com/review/dell-pro-max-18-plus-blackwell-rtx-pro-5000-performance-to-go"
)

FACTS: dict[str, Fact] = {
    "adapter_default_w": Fact(165, "W", _ADAPTERS, False),
    "adapter_large_w": Fact(280, "W", _ADAPTERS, False),
    "adapter_required_discrete_w": Fact(280, "W", _REQUIREMENTS, False),
    "adapter_minimum_w": Fact(90, "W", _REQUIREMENTS, False),
    "battery_wh": Fact(96, "Wh", _REQUIREMENTS, False),
    "cpu_base_w": Fact(
        55, "W",
        "Intel ARK, Core Ultra 9 285HX, processor base power, as read by DCI-212 on 2026-12-11; "
        "not re-read for this build", False,
    ),
    "gpu_limit_w": Fact(
        175, "W",
        _REVIEW + " — StorageReview's reading of the GPU power limit on one unit, not a Dell figure",
        False,
    ),
    "fan_count": Fact(3, "fans", _SHEET, False),
    "battery_test_hours": Fact(3.65, "h", _REVIEW + " — PCMark battery test, 3 h 39 min", False),
}


def battery_test_average_w() -> float:
    """What 3 h 39 min on 96 Wh averages, W of stored energy."""
    return FACTS["battery_wh"].value / FACTS["battery_test_hours"].value


HYBRID_POWER_SOURCE = (
    "Dell KB 000143915, read 2026-12-11: https://www.dell.com/support/kbdoc/en-us/000143915/ — "
    "Hybrid Power draws up to 5% an hour and is off below 20%, on the Alienware, G and Precision "
    "models it lists; the MB18250 is not among them"
)

NOTES = [
    "Dell's order page (as read by DCI-212 from a stored copy) lists the 165 W adapter as the default and the 280 W one for $10 more; Dell's owner's manual says discrete graphics needs 280 W for optimal performance.",
    "No Dell page read states what the machine does with CPU and GPU power on the smaller adapter. The reserve rule in the simulator is this model's.",
    "The simulator runs this preset on its 16-inch chassis budget, skin model, fan resistance and two-fan map; only the fan count and power limits are the 18-inch's.",
]
