#!/usr/bin/env python3
"""Regenerate the PoE cable-heating tables behind DCI-163.

    python3 tools/poe_tables.py            # both parameter sets

"spec" is the parameter set of the DCI-163 spec's own tables (the whole
6.25 ohm loop as a 60 C figure, d = 7.5 mm, k_eff 0.15, h 8). "twin" is what
DellPowerSwitchE3200 serves: 12.5 ohm built from 90 m of horizontal cable at
65 C (draft Annex 145C), with k_eff fitted to a TSB-184 point. The arithmetic
is twinkit/poe.py; nothing is typed in here.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from twinkit.poe import (  # noqa: E402
    DEFAULT_THERMAL,
    HOT,
    SPEC_TABLES,
    BundleSpec,
    CableModel,
    PortRequest,
    ThermalModel,
    bundle_fixed_point,
    largest_bundle,
    plan,
    port_power,
)

AMBIENTS = (30, 40, 45)
SIZES = (12, 24, 48, 96)
LIMIT_AMBIENTS = (30, 40, 45, 50)
SETS: dict[str, tuple[CableModel, ThermalModel]] = {
    "spec": (SPEC_TABLES, ThermalModel(0.0075, 0.9, 0.15, 8.0)),
    "twin": (HOT, DEFAULT_THERMAL),
}


def rise_and_loss(cable: CableModel, thermal: ThermalModel, ambient: float, n: int) -> tuple[float, float]:
    """Core rise (K) and watts lost per port, n Class 8 cables of 100 m."""
    ports = [(PortRequest(i + 1, 8, 100, "b"), 8) for i in range(n)]
    core = bundle_fixed_point(ports, ambient, n, cable, thermal)
    return core - ambient, port_power(ports[0][0], 8, core, cable).cable_loss_w


def limits(cable: CableModel, thermal: ThermalModel, ambient: float) -> dict[str, int]:
    """Largest bundle under a 60 C rating, and under a 15 K rise."""
    return {
        "class8": largest_bundle(8, ambient, 60, cable, thermal),
        "class6": largest_bundle(6, ambient, 60, cable, thermal),
        "class8_15k": largest_bundle(8, ambient, ambient + 15, cable, thermal),
    }


def full_switch(cable: CableModel, thermal: ThermalModel, ambient: float):
    """48 Class 8 ports of 100 m in one bundle, supplies not the limit."""
    ports = [PortRequest(i + 1, 8, 100, "b") for i in range(48)]
    return plan(ports, [BundleSpec("b", 48, ambient)], 1e9, 60, cable, thermal)


def main() -> int:
    for name, (cable, thermal) in SETS.items():
        print(f"\n{name}: d {thermal.diameter_m * 1000:g} mm, k_eff {thermal.k_eff:g}, h {thermal.h:g}")
        print("Class 8 at 100 m: core rise K / W lost per port")
        print("ambient " + "".join(f"{n:>14}" for n in SIZES))
        for amb in AMBIENTS:
            cells = [rise_and_loss(cable, thermal, amb, n) for n in SIZES]
            print(f"{amb:>7} " + "".join(f"{f'{d:.1f} / {w:.1f}':>14}" for d, w in cells))
        print("Largest bundle: ambient, Class 8 at 60 C, Class 6 at 60 C, Class 8 at 15 K rise")
        for amb in LIMIT_AMBIENTS:
            row = limits(cable, thermal, amb)
            print(f"{amb:>7} {row['class8']:>6} {row['class6']:>6} {row['class8_15k']:>6}")
        p = full_switch(cable, thermal, 50)
        eight = sum(x.granted_class == 8 for x in p.ports)
        print(f"48 ports at 50 C: {eight} Class 8, {48 - eight} below, core {p.bundles[0].core_c:.1f} C")
        core = bundle_fixed_point(
            [(PortRequest(i + 1, 8, 100, "b"), 8) for i in range(48)], 50, 48, cable, thermal
        )
        print(f"48 ports at 50 C, none demoted: core {core:.1f} C")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
