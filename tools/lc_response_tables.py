#!/usr/bin/env python3
"""The liquid-crystal response tables of DCI-313, worked a second way.

    python3 tools/lc_response_tables.py            # the one-constant tables
    python3 tools/lc_response_tables.py --refined  # and the three refinements

Imports nothing from ``twinkit`` or from any twin: the cell's constants are
typed here a second time on purpose, so ``twinkit/tests/test_lcresponse.py``
can compare the two. The methods differ as well:

* ``twinkit/lcresponse.py`` uses finite differences in space, explicit Euler
  in time and a pseudo-time march for steady states.
* This file finds a steady state by **shooting**: the director equation has a
  first integral, so the half gap is one integral over the tilt, and the
  mid-plane tilt is found by bisection. Dynamics use a **sine series**
  (Galerkin, odd modes only, since the profile is symmetric) stepped with
  classical Runge-Kutta.

Model (tilt ``theta`` from the cell normal, negative dielectric anisotropy)::

    gamma1 theta_t = (K theta_z)_z - K' theta_z^2 / 2 + torque
    K = K33 cos^2 + K11 sin^2
    torque = eps0 |d_eps| E^2 sin cos = -dW/dtheta
    uniform field:   W = -(1/2) eps0 |d_eps| E^2 sin^2
    uniform D:       W = -D^2 / (2 eps0 eps_zz),  eps_zz = eps_par + |d_eps| sin^2
    first integral:  K theta_z^2 / 2 - W(theta) = -W(theta_mid)

Every constant is an estimate; nothing printed is a measurement of a monitor.
"""

from __future__ import annotations

import math
import sys

E0 = 8.8541878128e-12

# The cell, typed independently of twinkit (DCI-313's estimates).
CELL = dict(
    gamma1=0.12,        # Pa s
    k33=14e-12,         # N
    k11=14e-12,         # N
    d_eps=4.0,          # |eps_par - eps_perp|
    eps_par=3.6,
    n_o=1.485,
    n_e=1.585,
    d=3.5e-6,           # m
    lam=550e-9,         # m
    pretilt=math.radians(1.5),
    v_max=6.0,
    redistribute=False,
    storage_ratio=1.0,
)
LEVELS = (0, 63, 127, 191, 255)
GAMMA = 2.2

# DCI-313's own figures, for the comparison column.
SPEC_VOLTS = {0: 0.0, 63: 2.035, 127: 2.250, 191: 2.620, 255: 5.929}
SPEC_PLAIN = {
    (0, 63): 100.7, (0, 127): 55.5, (0, 191): 26.3, (0, 255): 2.07,
    (63, 0): 6.67, (63, 127): 46.4, (63, 191): 24.1, (63, 255): 1.95,
    (127, 0): 6.83, (127, 63): 53.1, (127, 191): 20.3, (127, 255): 1.67,
    (191, 0): 7.47, (191, 63): 35.7, (191, 127): 28.4, (191, 255): 1.39,
    (255, 0): 9.57, (255, 63): 29.1, (255, 127): 25.3, (255, 191): 17.6,
}
SPEC_RESIDUAL_120 = {(63, 0): 6.5, (127, 0): 6.8, (191, 0): 8.7, (255, 0): 26.2,
                     (255, 63): 22.7, (255, 127): 5.9}
# (target, reached at 48 Hz, right volts at 48 Hz, 120 Hz table volts)
SPEC_HELD_48 = {
    (0, 63): (4.6, 94.6, 2.89, 4.07), (0, 127): (21.6, 97.3, 3.12, 4.41),
    (0, 191): (53.0, 98.6, 3.34, 4.71), (63, 127): (21.6, 47.8, 2.38, 2.68),
    (127, 191): (53.0, 67.1, 2.67, 2.89), (255, 191): (53.0, 16.7, 2.55, 1.90),
}


def vth(c):
    return math.pi * math.sqrt(c["k33"] / (E0 * c["d_eps"]))


def tau0(c):
    return c["gamma1"] * c["d"] ** 2 / (c["k33"] * math.pi ** 2)


def dn_eff(c, th):
    no, ne = c["n_o"], c["n_e"]
    return no * ne / math.hypot(ne * math.cos(th), no * math.sin(th)) - no


def eps_zz(c, th):
    return c["eps_par"] + c["d_eps"] * math.sin(th) ** 2


def k_of(c, th):
    s = math.sin(th)
    return c["k33"] + (c["k11"] - c["k33"]) * s * s


# --- steady states by shooting ------------------------------------------------

def _shoot(c, w, th_mid, n=160):
    """Integrate from the mid-plane (u = 0) to the plate (u = 1) with
    ``theta = th_mid - (th_mid - pretilt) u^2``, which removes the square-root
    singularity. Returns ``(half gap, [(z from mid-plane, theta, dz)])``."""
    tp = c["pretilt"]
    span = th_mid - tp
    w_mid = w(th_mid)
    h = 1.0 / n
    z, cells = 0.0, []
    for i in range(n):
        u = (i + 0.5) * h
        th = th_mid - span * u * u
        gap = w_mid - w(th)                      # > 0 below the mid-plane tilt
        dz = 2 * span * u * math.sqrt(k_of(c, th) / (2 * gap)) * h
        cells.append((z + dz / 2, th, dz))
        z += dz
    return z, cells


def _mid_tilt(c, w):
    """The mid-plane tilt whose profile spans the gap, and that profile."""
    tp = c["pretilt"]
    lo, hi = tp + 1e-9, math.pi / 2 - 1e-9
    for _ in range(36):
        mid = (lo + hi) / 2
        if _shoot(c, w, mid)[0] < c["d"] / 2:
            lo = mid
        else:
            hi = mid
    return _shoot(c, w, (lo + hi) / 2)[1]


def steady_cells(c, volts):
    """The steady profile at ``volts`` as ``[(z from mid-plane, theta, dz)]``."""
    if volts <= 0:
        n = 160
        dz = c["d"] / 2 / n
        return [((i + 0.5) * dz, c["pretilt"], dz) for i in range(n)]
    if not c["redistribute"]:
        e2 = E0 * c["d_eps"] * (volts / c["d"]) ** 2
        return _mid_tilt(c, lambda th: 0.5 * e2 * math.sin(th) ** 2)

    def at(disp):
        cells = _mid_tilt(c, lambda th: -disp * disp / (2 * E0 * eps_zz(c, th)))
        v = disp / E0 * 2 * sum(dz / eps_zz(c, th) for _, th, dz in cells)
        return v, cells

    # Bisect on the displacement: the voltage rises with it.
    lo, hi = 0.0, E0 * (c["eps_par"] + c["d_eps"]) * volts / c["d"] * 1.2
    for _ in range(30):
        mid = (lo + hi) / 2
        if at(mid)[0] < volts:
            lo = mid
        else:
            hi = mid
    return at((lo + hi) / 2)[1]


def cells_retardation(c, cells):
    return 2 * math.pi / c["lam"] * 2 * sum(dn_eff(c, th) * dz for _, th, dz in cells)


def steady_t(c, volts):
    return math.sin(cells_retardation(c, steady_cells(c, volts)) / 2) ** 2


def grey_volts(c):
    """Voltage of each grey level; white is where the retardation is pi."""
    lo, hi = vth(c), c["v_max"]
    if cells_retardation(c, steady_cells(c, hi)) <= math.pi:
        white = hi
    else:
        for _ in range(22):
            mid = (lo + hi) / 2
            if cells_retardation(c, steady_cells(c, mid)) < math.pi:
                lo = mid
            else:
                hi = mid
        white = (lo + hi) / 2
    t_white = steady_t(c, white)
    out = {0: 0.0, 255: white}
    for g in LEVELS[1:-1]:
        want = (g / 255) ** GAMMA * t_white
        lo, hi = 0.0, white
        for _ in range(22):
            mid = (lo + hi) / 2
            if steady_t(c, mid) < want:
                lo = mid
            else:
                hi = mid
        out[g] = (lo + hi) / 2
    return out


# --- dynamics by a sine series ------------------------------------------------

class Modal:
    """Odd sine modes on half the gap, midpoint quadrature, RK4."""

    def __init__(self, c, modes=10, points=24):
        self.c = c
        d = c["d"]
        self.ks = [2 * i + 1 for i in range(modes)]
        self.h = d / 2 / points
        zs = [(j + 0.5) * self.h for j in range(points)]      # from the plate
        self.s = [[math.sin(k * math.pi * z / d) for z in zs] for k in self.ks]
        self.cz = [[k * math.pi / d * math.cos(k * math.pi * z / d) for z in zs] for k in self.ks]
        self.zs = zs
        fastest = max(c["k11"], c["k33"]) * (self.ks[-1] * math.pi / d) ** 2 / c["gamma1"]
        self.dt_max = min(4e-5, 2.0 / fastest)
        self.c_store = c["storage_ratio"] * E0 * c["eps_par"] / d

    def project(self, cells):
        """Coefficients of a shooting profile."""
        c, d, tp = self.c, self.c["d"], self.c["pretilt"]
        return [
            4 / d * sum((th - tp) * math.sin(k * math.pi * (d / 2 - zm) / d) * dz
                        for zm, th, dz in cells)
            for k in self.ks
        ]

    def tilt(self, a):
        tp = self.c["pretilt"]
        n = len(self.zs)
        return [tp + sum(a[m] * self.s[m][j] for m in range(len(a))) for j in range(n)]

    def inv_eps(self, th):
        return 2 * self.h * sum(1 / eps_zz(self.c, t) for t in th)

    def t_of(self, a):
        th = self.tilt(a)
        delta = 2 * math.pi / self.c["lam"] * 2 * self.h * sum(dn_eff(self.c, t) for t in th)
        return math.sin(delta / 2) ** 2

    def rhs(self, a, volts, charge):
        c = self.c
        th = self.tilt(a)
        n = len(th)
        thz = [sum(a[m] * self.cz[m][j] for m in range(len(a))) for j in range(n)]
        if charge is not None or c["redistribute"]:
            inv_i = self.inv_eps(th)
            if charge is not None:
                volts = charge / (E0 / inv_i + self.c_store)
        dk = c["k11"] - c["k33"]
        flux, body = [], []
        for j in range(n):
            s, co = math.sin(th[j]), math.cos(th[j])
            if c["redistribute"]:
                e = volts / (eps_zz(c, th[j]) * inv_i)
            else:
                e = volts / c["d"]
            flux.append((c["k33"] + dk * s * s) * thz[j])
            body.append(E0 * c["d_eps"] * e * e * s * co - dk * s * co * thz[j] ** 2)
        norm = self.h / (c["gamma1"] * c["d"] / 4)
        return [
            norm * sum(body[j] * self.s[m][j] - flux[j] * self.cz[m][j] for j in range(n))
            for m in range(len(a))
        ]

    def run(self, a, drive, hold="voltage", stop=None):
        """``[(seconds, T)]`` through ``drive`` = ``[(volts, seconds)]``."""
        a = list(a)
        t = 0.0
        out = [(0.0, self.t_of(a))]
        for volts, seconds in drive:
            steps = max(1, math.ceil(seconds / self.dt_max - 1e-9))
            dt = seconds / steps
            charge = None
            if hold == "charge":
                charge = volts * (E0 / self.inv_eps(self.tilt(a)) + self.c_store)
            for _ in range(steps):
                k1 = self.rhs(a, volts, charge)
                k2 = self.rhs([x + dt / 2 * y for x, y in zip(a, k1)], volts, charge)
                k3 = self.rhs([x + dt / 2 * y for x, y in zip(a, k2)], volts, charge)
                k4 = self.rhs([x + dt * y for x, y in zip(a, k3)], volts, charge)
                a = [x + dt / 6 * (p + 2 * q + 2 * r + s)
                     for x, p, q, r, s in zip(a, k1, k2, k3, k4)]
                t += dt
                y = self.t_of(a)
                out.append((t, y))
                if stop is not None and stop(y):
                    return a, out
        return a, out


def cross(samples, level, rising):
    for (t0, y0), (t1, y1) in zip(samples, samples[1:]):
        if (rising and y0 < level <= y1) or (not rising and y0 > level >= y1):
            return t0 + (t1 - t0) * (level - y0) / (y1 - y0)
    return None


class Study:
    """Grey voltages, their profiles as mode coefficients, and the tables."""

    def __init__(self, c=None, hold="voltage", refresh_s=1 / 120, **changes):
        self.c = dict(CELL if c is None else c, **changes)
        self.hold, self.refresh_s = hold, refresh_s
        self.modal = Modal(self.c)
        self.volts = grey_volts(self.c)
        self.start, self.t = {}, {}
        for g, v in self.volts.items():
            cells = steady_cells(self.c, v)
            self.start[g] = self.modal.project(cells)
            self.t[g] = math.sin(cells_retardation(self.c, cells) / 2) ** 2
        self.white = self.t[255]

    def _held(self, volts, seconds):
        if self.hold == "voltage":
            return [(volts, seconds)]
        n = max(1, round(seconds / self.refresh_s))
        return [(volts, seconds / n)] * n

    def plain_ms(self, a, b, max_s=1.5):
        ta, tb = self.t[a], self.t[b]
        rising = tb > ta
        edge = ta + 0.9 * (tb - ta)
        _, s = self.modal.run(self.start[a], self._held(self.volts[b], max_s), self.hold,
                              (lambda y: y >= edge) if rising else (lambda y: y <= edge))
        return (cross(s, edge, rising) - cross(s, ta + 0.1 * (tb - ta), rising)) * 1e3

    def end(self, a, volts, frame_s):
        return self.modal.run(self.start[a], [(volts, frame_s)], self.hold)[1][-1][1]

    def od_volts(self, a, b, frame_s):
        want = self.t[b]
        lo, hi = 0.0, self.c["v_max"]
        if self.end(a, lo, frame_s) >= want:
            return lo, False
        if self.end(a, hi, frame_s) <= want:
            return hi, False
        for _ in range(16):
            mid = (lo + hi) / 2
            if self.end(a, mid, frame_s) < want:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2, True

    def residual(self, a, b, frame_s):
        """Percent of the step left after one frame at the overdrive volts."""
        v, _ = self.od_volts(a, b, frame_s)
        return (self.t[b] - self.end(a, v, frame_s)) / (self.t[b] - self.t[a]) * 100

    def held(self, a, b, tuned_s, held_s):
        """Level reached (percent of white) when the ``tuned_s`` voltage is
        held ``held_s``; with both voltages."""
        v, _ = self.od_volts(a, b, tuned_s)
        right, _ = self.od_volts(a, b, held_s)
        return self.end(a, v, held_s) / self.white * 100, v, right


def _pct(mine, spec):
    return f"{(mine / spec - 1) * 100:+6.1f}%" if spec else "      "


def main(argv):
    s = Study()
    c = s.c
    print("One-constant VA cell, estimated constants (not a measurement)")
    print(f"Vth = {vth(c):.4f} V   tau0 = {tau0(c) * 1e3:.3f} ms")
    print("\nGrey voltages (V)          this file   DCI-313")
    for g in LEVELS:
        print(f"  {g:3d}                      {s.volts[g]:7.4f}   {SPEC_VOLTS[g]:7.3f}")
    print("\n10 to 90 % with no overdrive (ms)    this file   DCI-313   difference")
    for (a, b), spec in SPEC_PLAIN.items():
        mine = s.plain_ms(a, b)
        print(f"  {a:3d} -> {b:3d}                        {mine:8.2f}  {spec:8.2f}   {_pct(mine, spec)}")
    f120, f48 = 1 / 120, 1 / 48
    print("\nStep left after one 120 Hz frame of overdrive (%)   this file   DCI-313")
    for (a, b), spec in SPEC_RESIDUAL_120.items():
        print(f"  {a:3d} -> {b:3d}                                        {s.residual(a, b, f120):7.1f}   {spec:7.1f}")
    print("\n120 Hz table held one 48 Hz frame: reached (% of white), volts at 120 and 48 Hz")
    for (a, b), (target, reached, v48, v120) in SPEC_HELD_48.items():
        got, v, right = s.held(a, b, f120, f48)
        print(f"  {a:3d} -> {b:3d}  target {s.t[b] / s.white * 100:5.1f}  reached {got:5.1f} "
              f"(DCI-313 {reached:5.1f})  {v:.2f} V ({v120:.2f})  {right:.2f} V ({v48:.2f})")
    if "--refined" in argv:
        print("\nRefinements, one at a time: 0->63 plain ms, 255->0 plain ms, "
              "0->63 reached at 48 Hz on the 120 Hz voltage")
        rows = [
            ("one constant", {}, "voltage"),
            ("K11 = 13.3 pN, K33 = 15.3 pN", dict(k11=13.3e-12, k33=15.3e-12), "voltage"),
            ("field redistributed", dict(redistribute=True), "voltage"),
            ("charge held, storage 1x", {}, "charge"),
            ("all three", dict(k11=13.3e-12, k33=15.3e-12, redistribute=True), "charge"),
        ]
        for name, changes, hold in rows:
            r = Study(hold=hold, **changes)
            print(f"  {name:30s} {r.plain_ms(0, 63):8.1f} {r.plain_ms(255, 0):7.2f} "
                  f"{r.held(0, 63, f120, f48)[0]:6.1f}   V63 = {r.volts[63]:.4f} V")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
