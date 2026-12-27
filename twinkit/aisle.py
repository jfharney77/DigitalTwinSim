"""A contained cold aisle as a pressure and flow balance (DCI-078).

One cold aisle feeds a row of identical servers. Lumped flows, in m³/s:

* ``Q_c`` — supply air the cooling units push into the aisle (given);
* ``Q_s`` — air the servers pull through themselves (unknown);
* ``Q_l`` — net flow through the containment's gaps, positive outward
  (bypass) and negative inward (recirculation) (unknown);
* ``p``   — aisle static pressure relative to the hot side, Pa (unknown).

Mass balance is ``Q_c = Q_s + Q_l``. The three flow laws:

* **Server fans against the aisle.** The row's fans are one fan at speed ω
  (1 = the speed that moves ``Q_nom`` at ``p = 0``). Shut-off pressure is
  ``a ω²`` (fan law); internal resistance plus the fan's droop is ``b Q²``
  with ``b = a / Q_nom²``. So ``a ω² + p = b Q_s²`` and
  ``Q_s = Q_nom · √(ω² + p / a)`` for ``p ≥ −a ω²`` (0 below: stalled).
* **Leakage as an orifice** of area ``A`` and discharge coefficient ``C_d``:
  ``Q_l = sign(p) · C_d A √(2|p| / ρ)``.
* **Supply** ``Q_c`` is a flow source.

``f(p) = Q_s + Q_l − Q_c`` is strictly increasing in ``p`` and changes sign
on ``[−a ω², b Q_c²]``, so there is exactly one root (proof in
``DellPowerEdgeR760Thermal/spec_aisle.md``). It is found by bisection in the
signed root pressure ``u = sign(p) √(|p| / a)``, in which the leak is linear,
so the solve is exact to the last bits of a double even when the root is at
``p = 0``, where ``Q_l(p)`` has an infinite slope.

When the aisle is starved (``p < 0``) the servers breathe ``Q_c`` of supply
air plus ``Q_r = −Q_l`` of their own exhaust, and

    T_in  = T_s + (P / ρ c_p) · (1/Q_c − 1/Q_s)
    T_out = T_s + P / (ρ c_p Q_c)

whatever the servers' own flow. When ``p ≥ 0`` the inlet is ``T_s`` and
``Q_l`` is bypass air.

Pure: no IO, no clock, no randomness. Every square root is taken of a
dimensionless number or of a quantity with even dimensions, and no plain
number is added to a quantity, so the R760 thermal engine can call this with
``twinkit.units.Q`` values in its units check.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

__all__ = [
    "AisleParams",
    "AislePoint",
    "nominal_flow",
    "solve_pressure",
    "residual",
    "point",
    "operating_points",
    "least_operating_point",
    "count_fixed_points",
]

#: Bisection iterations. Halving a bracket of width 2 (in ``u``) 200 times is
#: far past the resolution of a double; the loop stops earlier, when the
#: midpoint can no longer move.
MAX_BISECT = 200


@dataclass(frozen=True)
class AisleParams:
    heat_w: float            # P, the row's heat carried by the server air, W
    supply_c: float          # T_s, °C
    supply_m3s: float        # Q_c, m³/s
    leak_area_m2: float      # A, m²
    design_rise_k: float     # sets Q_nom = P / (ρ c_p ΔT) when nominal_m3s is 0
    shutoff_pa: float        # a, the row's fan shut-off pressure at ω = 1, Pa
    discharge_coeff: float = 0.61
    rho: float = 1.18
    cp: float = 1006.0
    # Q_nom given directly (the R760 twin's way: the row's free-delivery
    # flow at full fan speed). 0 means "derive it from design_rise_k".
    nominal_m3s: float = 0.0


@dataclass(frozen=True)
class AislePoint:
    omega: float
    pressure_pa: float
    server_m3s: float
    leak_m3s: float          # + bypass, − recirculation
    recirc_frac: float       # r = Q_r / Q_s
    inlet_c: float
    exhaust_c: float
    fan_power_rel: float     # ω³


def nominal_flow(heat_w: float, design_rise_k: float, rho: float, cp: float) -> float:
    """``Q_nom = P / (ρ c_p ΔT_nom)``: the flow that carries the heat at the
    design rise."""
    return heat_w / (rho * cp * design_rise_k)


def _q_nom(p: AisleParams) -> float:
    if p.nominal_m3s > 0:
        return p.nominal_m3s
    return nominal_flow(p.heat_w, p.design_rise_k, p.rho, p.cp)


def _leak_coeff(p: AisleParams) -> float:
    """``k`` with ``Q_l = k u``: C_d A √(2 a / ρ). (a/ρ has units m²/s².)"""
    return p.discharge_coeff * p.leak_area_m2 * (2 * p.shutoff_pa / p.rho) ** 0.5


def _server_flow(q_nom: float, omega: float, u: float) -> float:
    """``Q_s = Q_nom √(ω² + u|u|)``, 0 once the fans are stalled."""
    x = omega * omega + u * abs(u)
    if x <= 0:
        return 0 * q_nom
    return q_nom * x ** 0.5


def _solve_u(p: AisleParams, omega: float) -> float:
    q_nom = _q_nom(p)
    k = _leak_coeff(p)
    lo = -omega                       # f(lo) = k·lo − Q_c < 0: stalled, air pours in
    hi = p.supply_m3s / q_nom         # Q_s(hi) ≥ Q_c and Q_l(hi) ≥ 0, so f(hi) ≥ 0
    if hi < lo:                       # only when Q_c is negative, which is not a supply
        hi = lo
    for _ in range(MAX_BISECT):
        mid = (lo + hi) / 2
        if not (lo < mid < hi):
            break
        f = _server_flow(q_nom, omega, mid) + k * mid - p.supply_m3s
        if f > 0:
            hi = mid
        else:
            lo = mid
    # The endpoint with the smaller |f|.
    f_lo = _server_flow(q_nom, omega, lo) + k * lo - p.supply_m3s
    f_hi = _server_flow(q_nom, omega, hi) + k * hi - p.supply_m3s
    return lo if abs(f_lo) <= abs(f_hi) else hi


def solve_pressure(p: AisleParams, omega: float) -> float:
    """The unique aisle pressure (Pa) at fan speed ``omega``."""
    u = _solve_u(p, omega)
    return p.shutoff_pa * u * abs(u)


def residual(p: AisleParams, omega: float, pressure_pa: float) -> float:
    """``Q_s(p) + Q_l(p) − Q_c`` in m³/s, computed from the pressure alone
    with the flow laws as written (no shared code path with the solver)."""
    q_nom = _q_nom(p)
    x = (p.shutoff_pa * omega * omega + pressure_pa) / p.shutoff_pa
    q_s = q_nom * x ** 0.5 if x > 0 else 0 * q_nom
    mag = p.discharge_coeff * p.leak_area_m2 * (2 * abs(pressure_pa) / p.rho) ** 0.5
    q_l = mag if pressure_pa >= 0 else -mag
    return q_s + q_l - p.supply_m3s


def point(p: AisleParams, omega: float) -> AislePoint:
    """The aisle's state at fan speed ``omega``."""
    q_nom = _q_nom(p)
    u = _solve_u(p, omega)
    pressure = p.shutoff_pa * u * abs(u)
    q_s = _server_flow(q_nom, omega, u)
    q_l = p.supply_m3s - q_s          # mass balance closes by construction
    exhaust = p.supply_c + p.heat_w / (p.rho * p.cp * p.supply_m3s)
    if u < 0 and q_s > 0:
        recirc = -q_l / q_s
        inlet = p.supply_c + p.heat_w / (p.rho * p.cp) * (
            1 / p.supply_m3s - 1 / q_s)
    else:
        recirc = 0 * omega
        inlet = p.supply_c
        if q_s > 0:
            exhaust = p.supply_c + p.heat_w / (p.rho * p.cp * q_s)
    return AislePoint(
        omega=omega,
        pressure_pa=pressure,
        server_m3s=q_s,
        leak_m3s=q_l,
        recirc_frac=recirc,
        inlet_c=inlet,
        exhaust_c=exhaust,
        fan_power_rel=omega * omega * omega,
    )


def ramp_controller(gain_per_k: float, threshold_c: float, omega_min: float,
                    omega_max: float) -> Callable[[float], float]:
    """``c(T) = clamp(1 + K · max(0, T − threshold), ω_min, ω_max)``: the
    spec's estimated server fan response to inlet temperature."""
    def c(t_in: float) -> float:
        over = t_in - threshold_c
        w = 1 + gain_per_k * (over if over > 0 else 0 * over)
        return min(omega_max, max(omega_min, w))
    return c


def least_operating_point(p: AisleParams, ctrl: Callable[[float], float],
                          omega_min: float, omega_max: float,
                          tol: float = 1e-6, max_iter: int = 200) -> AislePoint:
    """Monotone iteration ``ω ← c(T_in(ω))`` from ``ω_min``. ``Φ`` is
    nondecreasing on ``[ω_min, ω_max]`` (``T_in`` is nondecreasing in ω and
    ``c`` is nondecreasing), so the sequence rises monotonically to the least
    fixed point (Tarski; Kleene iteration for a continuous map)."""
    w = omega_min
    for _ in range(max_iter):
        nxt = min(omega_max, max(omega_min, ctrl(point(p, w).inlet_c)))
        if abs(nxt - w) < tol:
            w = nxt
            break
        w = nxt
    return point(p, w)


def _phi_gap(p: AisleParams, ctrl: Callable[[float], float], w: float,
             omega_min: float, omega_max: float) -> float:
    return min(omega_max, max(omega_min, ctrl(point(p, w).inlet_c))) - w


def operating_points(p: AisleParams, ctrl: Callable[[float], float],
                     omega_min: float, omega_max: float,
                     step: float = 0.0005) -> list[AislePoint]:
    """Every fixed point of ``Φ`` the grid can see, lowest first: each sign
    change of ``Φ(ω) − ω`` between grid points (and each grid point where it
    is exactly 0), refined by bisection. A fixed point at ``ω_min`` or
    ``ω_max`` shows as a zero gap there."""
    n = int(round((omega_max - omega_min) / step))
    grid = [omega_min + (omega_max - omega_min) * i / n for i in range(n + 1)]
    gaps = [_phi_gap(p, ctrl, w, omega_min, omega_max) for w in grid]
    found: list[float] = []
    for i, (w, g) in enumerate(zip(grid, gaps)):
        if g == 0:
            found.append(w)
            continue
        if i + 1 < len(grid) and gaps[i + 1] != 0 and (g > 0) != (gaps[i + 1] > 0):
            lo, hi, g_lo = w, grid[i + 1], g
            for _ in range(MAX_BISECT):
                mid = (lo + hi) / 2
                if not (lo < mid < hi):
                    break
                g_mid = _phi_gap(p, ctrl, mid, omega_min, omega_max)
                if (g_mid > 0) == (g_lo > 0):
                    lo, g_lo = mid, g_mid
                else:
                    hi = mid
            found.append((lo + hi) / 2)
    return [point(p, w) for w in found]


def count_fixed_points(p: AisleParams, ctrl: Callable[[float], float],
                       omega_min: float, omega_max: float,
                       step: float = 0.0005) -> int:
    return len(operating_points(p, ctrl, omega_min, omega_max, step))
