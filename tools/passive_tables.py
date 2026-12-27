#!/usr/bin/env python3
"""Regenerate DCI-213's two tables without the library's Bessel solution.

    python3 tools/passive_tables.py

The fin is solved here by finite differences (4,000 cells), with this file's
own bisection; only the air table and the face correlations are shared with
``twinkit.thermal.passive``. ``twinkit/tests/test_passive.py`` checks that the
two agree. Every input is an estimate except the 182 x 178 mm face.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from twinkit.thermal.passive import Face, h_conv, h_rad  # noqa: E402

AREA = 0.182 * 0.178
PAD = math.sqrt(0.040 * 0.040 / math.pi)
RIM = math.sqrt(AREA / math.pi)
EMISSIVITY, R_INT, TOUCH, T_J = 0.85, 3.0, 48.0, 105.0
SHELLS = {
    "PC/ABS plastic, k 0.2, 2.0 mm": (0.2, 0.0020),
    "steel, k 50, 0.8 mm": (50.0, 0.0008),
    "die-cast aluminium, k 96, 2.0 mm": (96.0, 0.0020),
    "aluminium, k 200, 1.5 mm": (200.0, 0.0015),
}
FACES = {
    "flat": Face(AREA, "up", AREA / (2 * (0.182 + 0.178)), EMISSIVITY),
    "vertical": Face(AREA, "vertical", 0.182, EMISSIVITY),
}


def conductance(h: float, k: float, t: float, cells: int = 4000) -> float:
    """W/K from the pad: d/dr(r k t dθ/dr) = r h θ, θ(pad) = 1, adiabatic rim."""
    dr = (RIM - PAD) / cells
    lower, diag, upper, rhs = ([0.0] * cells for _ in range(4))
    for i in range(cells):  # node i sits at PAD + (i + 1) dr
        r = PAD + (i + 1) * dr
        last = i == cells - 1
        width = dr / 2 if last else dr
        west = k * t * (r - dr / 2) / dr
        east = 0.0 if last else k * t * (r + dr / 2) / dr
        sink = h * (r - (dr / 4 if last else 0.0)) * width
        lower[i], upper[i], diag[i] = -west, -east, west + east + sink
        if i == 0:
            rhs[i], lower[i] = west, 0.0
    for i in range(1, cells):
        f = lower[i] / diag[i - 1]
        diag[i] -= f * upper[i - 1]
        rhs[i] -= f * rhs[i - 1]
    theta = [0.0] * cells
    theta[-1] = rhs[-1] / diag[-1]
    for i in range(cells - 2, -1, -1):
        theta[i] = (rhs[i] - upper[i] * theta[i + 1]) / diag[i]
    fin = 2 * math.pi * k * t * (PAD + dr / 2) * (1.0 - theta[0]) / dr
    fin += 2 * math.pi * h * (PAD + dr / 4) * (dr / 2)  # the half cell at the pad
    return fin + h * math.pi * PAD**2


def efficiency(h: float, k: float, t: float) -> float:
    return conductance(h, k, t) / (h * math.pi * RIM**2)


def solid_g(face: Face, theta: float, room: float, k: float, t: float) -> float:
    eta = 1.0
    while True:
        ts = room + eta * theta
        h = h_conv(face, ts, room) + h_rad(face.emissivity, ts, room)
        new = efficiency(h, k, t)
        if abs(new - eta) < 1e-4:
            return conductance(h, k, t)
        eta = new


def sustained(face: Face, room: float, k: float, t: float) -> tuple[float, float]:
    """Watts at the touch limit and at the junction limit."""
    theta = TOUCH - room
    touch = solid_g(face, theta, room, k, t) * theta
    lo, hi = 1e-6, T_J - room
    while hi - lo > 1e-3:
        mid = (lo + hi) / 2
        if mid + solid_g(face, mid, room, k, t) * mid * R_INT > T_J - room:
            hi = mid
        else:
            lo = mid
    return touch, solid_g(face, lo, room, k, t) * lo


def main() -> None:
    print("Spreading at h = 10 W/m2K")
    for name, (k, t) in SHELLS.items():
        print(f"  {name:<34} 1/m {1000 / math.sqrt(10 / (k * t)):6.1f} mm   "
              f"works at {100 * efficiency(10, k, t):5.1f} %")
    for shell in ("aluminium, k 200, 1.5 mm", "steel, k 50, 0.8 mm"):
        print(f"\n{shell}, R_int {R_INT:g} K/W: sustained W at {TOUCH:g} C touch / {T_J:g} C junction")
        for room in (25, 35):
            for mount, face in FACES.items():
                touch, junction = sustained(face, room, *SHELLS[shell])
                print(f"  {room} C  {mount:<9} {touch:5.2f}   {junction:5.2f}")


if __name__ == "__main__":
    main()
