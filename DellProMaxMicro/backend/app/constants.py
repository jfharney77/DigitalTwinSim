"""Every number the Pro Max Micro engine uses, with its unit and its source.

``estimated=False`` names the page it was read on and the date;
``estimated=True`` is a labelled illustrative value with the source that
would settle it. ``tests/test_catalog.py`` fails if a constant has no
source. Pure module.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Constant:
    value: float
    unit: str
    source: str
    estimated: bool


DELL = "dell.com/en-us Dell Pro Max Micro Desktop (FCM2250) product page, read 2026-12-10"
INTEL_235 = "intel.com Core Ultra 5 235 specifications page, read 2026-12-10"
NVIDIA_4000_SFF = "nvidia.com RTX PRO 4000 Blackwell SFF Edition product page, read 2026-12-10"

# --- Dell ----------------------------------------------------------------------
ADAPTER_280_W = Constant(280.0, "W", DELL + ' ("280W 7.4mm AC Adapter", the default)', False)
ADAPTER_180_W = Constant(180.0, "W", DELL + ' ("180W 7.4mm, 19.5V AC Adapter", an option)', False)
HEIGHT_MM = Constant(206.0, "mm", DELL, False)
WIDTH_MM = Constant(79.3, "mm", DELL, False)
DEPTH_MM = Constant(178.0, "mm", DELL, False)
GPU_RATED_W = Constant(70.0, "W", DELL + " (RTX PRO 4000 Blackwell SFF Edition (70W)); " + NVIDIA_4000_SFF, False)

# --- Intel ---------------------------------------------------------------------
CPU_PL1_W = Constant(65.0, "W", INTEL_235 + " (processor base power); Dell lists 65W", False)
CPU_PL2_W = Constant(121.0, "W", INTEL_235 + " (maximum turbo power)", False)
CPU_TJ_MAX_C = Constant(105.0, "°C", INTEL_235 + " (max operating temperature)", False)

# --- Estimates -----------------------------------------------------------------
#: How long the processor may hold PL2 before it falls to PL1. Dell's
#: configured value in this chassis is not published.
CPU_TAU_S = Constant(28.0, "s", "estimate; the PL2 window PhysicsClient uses; Dell's setting unpublished", True)
CPU_IDLE_W = Constant(6.0, "W", "illustrative", True)
CPU_VIEWPORT_W = Constant(25.0, "W", "illustrative", True)
GPU_IDLE_W = Constant(12.0, "W", "illustrative", True)
GPU_VIEWPORT_W = Constant(45.0, "W", "illustrative", True)
#: The lowest power limit the twin lets a sharing rule set on the card.
GPU_FLOOR_W = Constant(30.0, "W", "estimate; the card's minimum power limit (nvidia-smi -q would show it)", True)
MEMORY_W = Constant(6.0, "W", "estimate; two DDR5 CSoDIMMs under load", True)
STORAGE_W = Constant(8.0, "W", "estimate; two M.2 NVMe SSDs, one Gen5", True)
PLATFORM_W = Constant(15.0, "W", "estimate; board, fans, NIC, regulators' own loss", True)
PORTS_BASE_W = Constant(5.0, "W", "illustrative; keyboard, mouse, a USB drive", True)
#: Devices charging from the front 20 Gbps Type-C and the PowerShare port.
PORTS_LOADED_W = Constant(27.0, "W", "illustrative; Dell does not publish per-port power for this model", True)
ROOM_C = Constant(25.0, "°C", "illustrative", True)
#: Exhaust temperature rise per card watt: 70 W into about 7 W/K of airflow.
GPU_EXHAUST_K_PER_W = Constant(0.14, "K/W", "estimate; the card's airflow is not published", True)
#: Share of the card's exhaust rise that reaches the processor cooler's inlet.
K_MIX = Constant(0.2, "1", "estimate in the spec's 0 to 0.3 range; a teardown or thermal test would settle it", True)
#: Processor cooler, die to inlet air.
R_CPU_K_PER_W = Constant(0.7, "K/W", "estimate; the cooler is not described on Dell's page", True)
#: Card, die to room air.
R_GPU_K_PER_W = Constant(0.8, "K/W", "estimate", True)
GPU_LIMIT_C = Constant(87.0, "°C", "estimate; a typical GPU slowdown temperature", True)


# --- Turning watts into seconds -------------------------------------------------
#: A chip's work rate is taken as (watts / reference) ** exponent. The low end
#: is voltage and frequency scaling (power about the cube of speed); the high
#: end, speed proportional to watts, is an upper bound. A measured curve for
#: either chip would replace both.
TIME_EXPONENT_LOW = Constant(1.0 / 3.0, "1", "estimate; cube-law voltage and frequency scaling, no measured curve read for either chip", True)
TIME_EXPONENT_HIGH = Constant(1.0, "1", "estimate; upper bound, speed proportional to watts", True)


def volume_l() -> float:
    """206 x 79.3 x 178 mm in litres."""
    return HEIGHT_MM.value * WIDTH_MM.value * DEPTH_MM.value / 1e6


ALL = {name: value for name, value in dict(globals()).items() if isinstance(value, Constant)}
