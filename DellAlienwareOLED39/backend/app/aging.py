"""How an OLED pixel ages, with compensation that spends drive headroom
(DCI-143). Pure: no IO, no clock, no randomness. Derivation in
``DellAlienwareOLED39/AGING.md``.

The engine's wear ledger counts nit-hours, which is linear in brightness.
This module replaces only the *judgement* of wear; the ledger stays as the
record of light delivered.

The model, per zone, with one state variable D (equivalent damage):

* efficiency at constant drive is a stretched exponential, η = exp(−D^β);
* the stress rate grows with drive as a power law and with temperature as
  an Arrhenius factor: dD/dt = A(T) · (L_drive / L_ref)^n / τ_ref;
* compensation holds the zone's luminance on target by raising its drive to
  1/η, which is itself extra stress, until the drive reaches the headroom
  limit 1 + h at D* = (ln(1 + h))^(1/β);
* after that the drive is pinned, the zone falls behind, and burn-in is
  *visible* once the luminance deficit 1 − (1 + h)·η passes a contrast
  threshold c, at D_v = (ln((1 + h)/(1 − c)))^(1/β).

At constant luminance the compensated life has a closed form,
T(L) = τ_ref · (L_ref / L)^n · ∫₀^{D*} exp(−n·D^β) dD / A(T), so it scales
exactly as L^(−n). τ_ref is calibrated so that T(300 nits, 40 °C) is the
twin's own illustrative budget, 10,000 h: the new model agrees with the old
ledger at that one point and nowhere else.

* without compensation (TI-008: the monitor is never dark and powered long
  enough for the cycle) the drive stays at 1, the deficit is 1 − η from the
  first hour, and the outline is visible at D = (−ln(1 − c))^(1/β), after
  D / k hours.

Every parameter is an estimate; none is a Dell or LG Display figure. The
copy leads with ratios, which do not depend on the calibration point.
Left out: logo detection, dimming of static regions, longer refresh
cycles, and per-primary (colour) aging.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

BOLTZMANN_EV_PER_K = 8.617333262e-5


@dataclass(frozen=True)
class Param:
    """One estimate with its sweep range and where it came from."""

    value: float
    low: float
    high: float
    unit: str
    source: str


@dataclass(frozen=True)
class AgingParams:
    beta: float = 0.6
    n: float = 1.7
    headroom: float = 0.15
    ea_ev: float = 0.4
    t_ref_c: float = 40.0
    l_ref_nits: float = 300.0
    calib_hours: float = 10_000.0
    visible_deficit: float = 0.02
    # Pixel shift turns a HUD edge into a ramp, which is harder to see; it
    # does not slow aging. Modelled as a multiplier on the threshold.
    shift_threshold_factor: float = 1.5
    # Optional extra panel temperature for the bottom row, near the
    # electronics. Zero by default.
    bottom_row_extra_c: float = 0.0


DEFAULT = AgingParams()

#: Every constant, its sweep range and its source. Nothing here is sourced
#: from Dell or LG Display.
PARAMS: dict[str, Param] = {
    "beta": Param(0.6, 0.5, 0.7, "", "estimate; stretched-exponential form widely fitted to OLED lifetime data"),
    "n": Param(1.7, 1.5, 1.9, "", "estimate; 1.5 to 1.9 is the range usually reported for the luminance acceleration exponent"),
    "headroom": Param(0.15, 0.10, 0.20, "fraction of drive", "estimate; no panel maker publishes it"),
    "ea_ev": Param(0.4, 0.3, 0.5, "eV", "estimate; Arrhenius activation energy"),
    "t_ref_c": Param(40.0, 35.0, 45.0, "°C", "estimate; panel temperature while lit"),
    "calib_hours": Param(10_000.0, 10_000.0, 10_000.0, "h at 300 nits", "the twin's own illustrative budget (WEAR_BUDGET_NIT_HOURS / 300), not a vendor figure"),
    "visible_deficit": Param(0.02, 0.01, 0.03, "fraction", "estimate; a HUD edge on mid-grey"),
    "shift_threshold_factor": Param(1.5, 1.0, 2.0, "x threshold", "estimate; pixel shift spreads an edge into a ramp"),
    "bottom_row_extra_c": Param(0.0, 0.0, 5.0, "°C", "estimate; optional, near the electronics"),
}


@dataclass(frozen=True)
class ZoneAge:
    damage: float  # D, dimensionless
    drive: float  # multiplier on the original drive, in [1, 1 + h]
    efficiency: float  # η in (0, 1]
    deficit: float  # fraction of target luminance missing, ≥ 0
    headroom_left: float  # fraction of h not yet spent, in [0, 1]


# --- the pieces -----------------------------------------------------------


def efficiency(damage: float, p: AgingParams = DEFAULT) -> float:
    return math.exp(-(damage ** p.beta)) if damage > 0 else 1.0


def d_limit(p: AgingParams = DEFAULT) -> float:
    """D*: damage at which compensation has spent all its headroom."""
    return math.log(1 + p.headroom) ** (1 / p.beta)


def d_visible(p: AgingParams = DEFAULT, shift: bool = False) -> float:
    """D_v: damage at which the deficit reaches the visibility threshold."""
    c = p.visible_deficit * (p.shift_threshold_factor if shift else 1.0)
    return math.log((1 + p.headroom) / (1 - c)) ** (1 / p.beta)


def d_visible_uncompensated(p: AgingParams = DEFAULT, shift: bool = False) -> float:
    """Damage at which 1 − η reaches the threshold, with compensation never
    run."""
    c = p.visible_deficit * (p.shift_threshold_factor if shift else 1.0)
    return (-math.log1p(-c)) ** (1 / p.beta)


def arrhenius(panel_c: float, p: AgingParams = DEFAULT) -> float:
    """Stress-rate multiplier against the reference temperature (>1 warmer)."""
    t = panel_c + 273.15
    t_ref = p.t_ref_c + 273.15
    return math.exp(p.ea_ev / BOLTZMANN_EV_PER_K * (1 / t_ref - 1 / t))


def _comp_integral(d0: float, d1: float, p: AgingParams = DEFAULT) -> float:
    """∫_{d0}^{d1} exp(−n·D^β) dD by composite Simpson on D = s²: smooth
    enough at 0 for 2,000 intervals to give ~1e-9 relative error."""
    if d1 <= d0:
        return 0.0
    a, b = math.sqrt(d0), math.sqrt(d1)
    m = 2000
    h = (b - a) / m

    def f(s: float) -> float:
        return math.exp(-p.n * (s * s) ** p.beta) * 2 * s if s > 0 else 0.0

    total = f(a) + f(b)
    for i in range(1, m):
        total += (4 if i % 2 else 2) * f(a + i * h)
    return total * h / 3


def tau_ref(p: AgingParams = DEFAULT) -> float:
    """τ_ref (hours) from the calibration: T(L_ref, T_ref) = calib_hours."""
    return p.calib_hours / _comp_integral(0.0, d_limit(p), p)


def _rate_coeff(nits: float, panel_c: float, p: AgingParams, tau: float) -> float:
    """dD/dt at drive 1: A(T)·(L/L_ref)^n / τ_ref, per hour."""
    if nits <= 0:
        return 0.0
    return arrhenius(panel_c, p) * (nits / p.l_ref_nits) ** p.n / tau


def zone_age(damage: float, p: AgingParams = DEFAULT, compensated: bool = True) -> ZoneAge:
    """The zone at ``damage``. With ``compensated=False`` the drive stays at 1
    and the whole loss shows; ``headroom_left`` is then what would be left if
    compensation ran now, because it is the damage that claims the headroom."""
    eta = efficiency(damage, p)
    drive = min(1 / eta, 1 + p.headroom)
    left = max(0.0, (1 + p.headroom - drive) / p.headroom)
    if not compensated:
        # expm1 keeps the deficit above zero for the smallest damage.
        lost = -math.expm1(-(damage ** p.beta)) if damage > 0 else 0.0
        return ZoneAge(damage, 1.0, eta, lost, left)
    # Compensation hides any loss until the drive is pinned.
    deficit = 0.0 if 1 / eta < 1 + p.headroom else max(0.0, 1 - drive * eta)
    return ZoneAge(damage, drive, eta, deficit, left)


def step(
    zone: ZoneAge,
    nits: float,
    hours: float,
    panel_c: float,
    p: AgingParams = DEFAULT,
    tau: float | None = None,
    compensated: bool = True,
) -> ZoneAge:
    """Advance one zone held at ``nits`` (the target) for ``hours``.

    While compensation has headroom, dD/dt = k·exp(n·D^β), integrated by RK4
    with each substep moving D by at most 1% of D*; the substep that crosses
    D* is cut at the crossing. After that the drive is pinned at 1 + h and
    dD/dt = k·(1 + h)^n is constant, so D advances exactly. Without
    compensation dD/dt = k throughout, also exact."""
    t = tau_ref(p) if tau is None else tau
    k = _rate_coeff(nits, panel_c, p, t)
    d = zone.damage
    if k == 0 or hours <= 0:
        return zone_age(d, p, compensated)
    if not compensated:
        return zone_age(d + k * hours, p, compensated)
    ds = d_limit(p)
    remaining = hours

    def f(x: float) -> float:
        return k * math.exp(p.n * max(x, 0.0) ** p.beta)

    while remaining > 0 and d < ds:
        dt = min(remaining, 0.01 * ds / f(d))
        k1 = f(d)
        k2 = f(d + dt * k1 / 2)
        k3 = f(d + dt * k2 / 2)
        k4 = f(d + dt * k3)
        nd = d + dt * (k1 + 2 * k2 + 2 * k3 + k4) / 6
        if nd >= ds:
            # Cut at the crossing (linear in time over one small substep).
            dt = dt * (ds - d) / (nd - d)
            nd = ds
        d = nd
        remaining -= dt
    if remaining > 0:
        d += k * (1 + p.headroom) ** p.n * remaining
    return zone_age(d, p)


# --- closed forms -----------------------------------------------------------


def life_hours(nits: float, panel_c: float | None = None, p: AgingParams = DEFAULT) -> float:
    """Hours at constant ``nits`` until compensation runs out of headroom."""
    tc = p.t_ref_c if panel_c is None else panel_c
    return tau_ref(p) * (p.l_ref_nits / nits) ** p.n * _comp_integral(0.0, d_limit(p), p) / arrhenius(tc, p)


def post_limit_hours(
    nits: float, panel_c: float | None = None, p: AgingParams = DEFAULT, shift: bool = False
) -> float:
    """Hours from the compensation limit until the deficit is visible."""
    tc = p.t_ref_c if panel_c is None else panel_c
    k = _rate_coeff(nits, tc, p, tau_ref(p))
    return (d_visible(p, shift) - d_limit(p)) / (k * (1 + p.headroom) ** p.n)


def hours_to_visible(
    nits: float, panel_c: float | None = None, p: AgingParams = DEFAULT, shift: bool = False
) -> float:
    return life_hours(nits, panel_c, p) + post_limit_hours(nits, panel_c, p, shift)


def uncompensated_hours_to_visible(
    nits: float, panel_c: float | None = None, p: AgingParams = DEFAULT, shift: bool = False
) -> float:
    """Hours at ``nits`` until the outline shows if compensation never runs."""
    tc = p.t_ref_c if panel_c is None else panel_c
    k = _rate_coeff(nits, tc, p, tau_ref(p))
    return d_visible_uncompensated(p, shift) / k


def remaining_life_hours(
    damage: float, nits: float, panel_c: float | None = None, p: AgingParams = DEFAULT
) -> float:
    """Hours at ``nits`` from ``damage`` until the compensation limit (0 if
    already past it)."""
    tc = p.t_ref_c if panel_c is None else panel_c
    ds = d_limit(p)
    if damage >= ds:
        return 0.0
    k = _rate_coeff(nits, tc, p, tau_ref(p))
    return _comp_integral(damage, ds, p) / k


def compensation_cost(p: AgingParams = DEFAULT) -> float:
    """Time to the limit with compensation, over the time to lose the same
    efficiency undriven: the share of life the correction itself spends."""
    ds = d_limit(p)
    return _comp_integral(0.0, ds, p) / ds


def linear_life_hours(nits: float, budget_nit_hours: float) -> float:
    """What the engine's linear nit-hour ledger says."""
    return budget_nit_hours / nits


def tandem_factor(stacks: int = 2, p: AgingParams = DEFAULT) -> float:
    """A tandem emitter makes the same nits with each stack at 1/stacks of
    the current density, so each stack's stress falls by stacks^n."""
    return stacks ** p.n


def with_params(**kw: float) -> AgingParams:
    return replace(DEFAULT, **kw)
