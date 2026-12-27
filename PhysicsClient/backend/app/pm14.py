"""Dell Pro Max 14 (MC14250) in PhysicsClient (DCI-157): the facts, the
burst arithmetic, and the counters of the ``pm14-burst`` scenario.

Pure (AST-checked like the engine). Two kinds of number live here and are
kept apart:

* **The vendors' figures and the spec's arithmetic.** Intel lists the Core
  Ultra 7 265H at 28 W base and 115 W maximum turbo; NVIDIA lists the RTX PRO
  500 Blackwell laptop GPU at 35 to 75 W including Dynamic Boost. With about
  15 W for the rest of the system (an estimate) a full burst asks for
  115 + 75 + 15 = 205 W, which is more than either adapter.
* **What the simulator does with the preset.** The engine has one generic
  laptop model: its burst is 1.6 x the sustained limit (an estimate), not
  Intel's 115 W, and its chassis budget is a 16-inch one. So the scenario's
  watts are the engine's, and the arithmetic above is shown beside them, not
  forced into them.
"""

from __future__ import annotations

from typing import NamedTuple

from .constants import CONSTANTS
from .models import DeviceConfig, SimState


class Fact(NamedTuple):
    value: float
    unit: str
    source: str
    estimated: bool


_INTEL = (
    "Intel product specifications, Core Ultra 7 265H (SKU 241750), read 2026-12-10: "
    "Processor Base Power 28 W, Maximum Turbo Power 115 W, Minimum Assured Power 20 W"
)
_NVIDIA = (
    "NVIDIA RTX PRO Laptop GPUs comparison (en-gb), read 2026-12-10: RTX PRO 500 Blackwell, "
    "1,792 CUDA cores, 6 GB, 96-bit, 35-75 W; footnote: maximum possible power including Dynamic Boost"
)
_DELL_US = (
    "dell.com US product page, Dell Pro Max 14 (MC14250) tech specs, read 2026-12-10 (marked "
    "Unavailable): 4 cell 72 Whr battery, 1.79 kg minimum, 313.00 x 227.30 mm, 14.79 / 18.90 mm "
    "front / rear, two Thunderbolt 4 ports with Power Delivery; '45W' on the 265H vPro line; "
    "no adapter wattage on the page"
)
_DCI157_SHEET = (
    "DCI-157's reading of Dell's Pro Max 14 spec sheet (Swedish edition): 100 W and 130 W "
    "USB Type-C adapters. Not re-read for this build: the sheet returned 403"
)

FACTS: dict[str, Fact] = {
    "cpu_base_w": Fact(28, "W", _INTEL, False),
    "cpu_turbo_w": Fact(115, "W", _INTEL, False),
    "gpu_min_w": Fact(35, "W", _NVIDIA, False),
    "gpu_max_w": Fact(75, "W", _NVIDIA, False),
    "battery_wh": Fact(72, "Wh", _DELL_US, False),
    "weight_kg": Fact(1.79, "kg (minimum)", _DELL_US, False),
    "width_mm": Fact(313.0, "mm", _DELL_US, False),
    "depth_mm": Fact(227.3, "mm", _DELL_US, False),
    "adapter_small_w": Fact(100, "W", _DCI157_SHEET, True),
    "adapter_large_w": Fact(130, "W", _DCI157_SHEET, True),
    "rest_w": Fact(15, "W", "estimate: display, memory, storage, board and fans at a burst", True),
    "cpu_sustained_w": Fact(
        45, "W",
        "estimate: the '45W' dell.com prints on the 265H line, read as a configured sustained "
        "limit; Dell does not publish this chassis's limits", True,
    ),
    "gpu_configured_w": Fact(
        50, "W", "estimate: inside NVIDIA's 35-75 W; Dell does not publish the configured value", True,
    ),
}


def F(name: str) -> float:
    return FACTS[name].value


def burst_w(gpu_w: float | None = None) -> float:
    """What the parts can ask for at once: Intel's maximum turbo, the GPU at
    ``gpu_w`` (NVIDIA's top by default) and the rest of the system."""
    return F("cpu_turbo_w") + (F("gpu_max_w") if gpu_w is None else gpu_w) + F("rest_w")


def sustained_w() -> float:
    return F("cpu_sustained_w") + F("gpu_configured_w") + F("rest_w")


def battery_share_w(demand_w: float, adapter_w: float) -> float:
    """What the battery must supply when ``demand_w`` exceeds the adapter."""
    return max(0.0, demand_w - adapter_w)


def charge_headroom_w(demand_w: float, adapter_w: float) -> float:
    return max(0.0, adapter_w - demand_w)


def hours_to_empty(wh: float, draw_w: float) -> float | None:
    return None if draw_w <= 0 else wh / draw_w


class Arithmetic(NamedTuple):
    adapter_w: float
    burst_w: float
    burst_battery_w: float
    burst_band_w: tuple[float, float]   # battery share across NVIDIA's whole GPU range
    sustained_w: float
    sustained_battery_w: float
    sustained_hours_to_empty: float | None
    charge_headroom_w: float


def arithmetic(adapter_w: float) -> Arithmetic:
    b = burst_w()
    s = sustained_w()
    lo = battery_share_w(burst_w(F("gpu_min_w")), adapter_w)
    hi = battery_share_w(burst_w(F("gpu_max_w")), adapter_w)
    sb = battery_share_w(s, adapter_w)
    return Arithmetic(
        adapter_w=adapter_w,
        burst_w=b,
        burst_battery_w=battery_share_w(b, adapter_w),
        burst_band_w=(lo, hi),
        sustained_w=s,
        sustained_battery_w=sb,
        sustained_hours_to_empty=hours_to_empty(F("battery_wh"), sb),
        charge_headroom_w=charge_headroom_w(s, adapter_w),
    )


# --- counters read from an engine trace --------------------------------------


class Counters(NamedTuple):
    adapter_w: float          # what the adapter delivers to the system, DC
    battery_assist_w: float   # what the pack adds
    minutes_to_floor: float | None  # at this assist, until the shutdown floor


def counters(state: SimState, cfg: DeviceConfig) -> Counters:
    """The scenario's three counters on one tick. The adapter's DC output is
    the wall draw times the charger's conversion efficiency, the same term
    the supply identity uses."""
    adapter = state.ac_input_w * state.psu_efficiency
    floor = CONSTANTS["battery_shutdown_pct"].value
    eff = CONSTANTS["discharge_efficiency"].value
    if state.battery_discharge_w <= 0:
        mins = None
    else:
        wh_left = cfg.battery_wh * cfg.battery_health_pct / 100.0 * max(0.0, state.battery_pct - floor) / 100.0
        mins = 60.0 * wh_left * eff / state.battery_discharge_w
    return Counters(round(adapter, 2), round(state.battery_discharge_w, 2),
                    None if mins is None else round(mins, 1))
