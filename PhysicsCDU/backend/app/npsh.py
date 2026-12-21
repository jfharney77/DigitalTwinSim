"""Suction pressure, NPSH and sub-atmospheric high points (DCI-318). Pure.

A closed coolant loop has no absolute pressure of its own: the expansion tank
sets it, at the one point where the tank joins. This module works out, from
that point, the pressure at the pumps' inlet, how far it stands above the
coolant's vapour pressure (NPSH available), what the pumps need (NPSH3, the
3 % head-drop figure a maker publishes), and the pressure at the top of the
rack. Derivations, proofs and tables: ``spec_npsh.md``. An independent
implementation that shares no code with this file is
``tools/cdu_npsh_tables.py``; ``tests/test_npsh.py`` compares the two.

Plain numbers in and out (kPa, L/min, °C, m), like ``manifold.py`` and
``strainer.py``: the engine crosses the boundary with its unit carriers.

Every pump, tank, vent and membrane figure is an estimate
(``constants.NPSH_CONSTANTS``); the atmosphere, water's vapour pressure, the
coolant's density and the definition of NPSH3 are read from sources.
"""

from __future__ import annotations

import math
from typing import NamedTuple, Optional

from twinkit import air, fluids

from .constants import COOLANT, CONSTANTS, MANIFOLD_CONSTANTS, NPSH_CONSTANTS

G = 9.80665          # m/s², standard gravity
M_WATER = 18.015     # g/mol
M_GLYCOL = 76.09     # g/mol, propylene glycol

#: Saturation pressure of water, kPa, at 10 to 100 °C in 5 K steps: NIST
#: Chemistry WebBook, SRD 69, saturation properties of water (the URL is
#: ``constants._NIST_SATURATION``; data page fetched and read 2026-12-19).
WATER_SATURATION_KPA = (
    (10.0, 1.2282), (15.0, 1.7058), (20.0, 2.3393), (25.0, 3.1699),
    (30.0, 4.2470), (35.0, 5.6290), (40.0, 7.3849), (45.0, 9.5950),
    (50.0, 12.352), (55.0, 15.762), (60.0, 19.946), (65.0, 25.042),
    (70.0, 31.201), (75.0, 38.595), (80.0, 47.414), (85.0, 57.867),
    (90.0, 70.182), (95.0, 84.608), (100.0, 101.42),
)
T_LO, T_HI = WATER_SATURATION_KPA[0][0], WATER_SATURATION_KPA[-1][0]

SUCTION, DISCHARGE = "suction", "discharge"


def _c(name: str) -> float:
    return NPSH_CONSTANTS[name].value


def _nominal_lpm() -> float:
    return CONSTANTS["flow_nominal_lpm"].value


def _clamp_t(t_c: float) -> float:
    return min(max(t_c, T_LO), T_HI)


# --- The fluid ------------------------------------------------------------------

def p_atm_kpa(altitude_m: float) -> float:
    """Standard atmosphere at the site, kPa (``twinkit.air``)."""
    return air.p_atm_kpa(altitude_m)


def p_water_kpa(t_c: float) -> float:
    """Water's vapour pressure, kPa: NIST's rows, ln p linear in 1/T between
    neighbours (under 0.05 % against the rows in between). Clamped to the
    table's 10 to 100 °C."""
    t = _clamp_t(t_c)
    rows = WATER_SATURATION_KPA
    for (t0, p0), (t1, p1) in zip(rows, rows[1:]):
        if t <= t1:
            x0, x1, x = (1.0 / (t0 + 273.15), 1.0 / (t1 + 273.15),
                         1.0 / (t + 273.15))
            w = (x - x0) / (x1 - x0)
            return math.exp(math.log(p0) + w * (math.log(p1) - math.log(p0)))
    return rows[-1][1]


def x_water() -> float:
    """Water's mole fraction in the coolant (glycol and inhibitors counted as
    propylene glycol)."""
    w = _c("water_mass_fraction")
    n_w, n_g = w / M_WATER, (1.0 - w) / M_GLYCOL
    return n_w / (n_w + n_g)


def p_vapour_kpa(t_c: float) -> float:
    """The coolant's vapour pressure, kPa: Raoult's law on the water (the
    glycol's own vapour pressure is two orders smaller and is left out)."""
    return _c("water_activity_gain") * x_water() * p_water_kpa(t_c)


def p_vapour_upper_kpa(t_c: float) -> float:
    """The hard upper bound on it: pure water."""
    return p_water_kpa(t_c)


def rho(t_c: float) -> float:
    """Coolant density, kg/m³, from the shared table."""
    lo, hi = fluids.t_range(COOLANT)
    return fluids.rho(COOLANT, min(max(t_c, lo), hi))


def kpa_per_m(t_c: float) -> float:
    """ρ g, kPa per metre of coolant."""
    return rho(t_c) * G / 1000.0


# --- The tank ---------------------------------------------------------------------

def tank_gauge_kpa(fill_kpa_g: float, gas_l: float, loop_l: float,
                   mean_c: float, altitude_m: float = 0.0,
                   gas_fraction: float = 1.0) -> float:
    """Gauge pressure at the tank's tee with the loop at ``mean_c``.

    The membrane tank's gas is squeezed as the coolant expands (Boyle's law,
    gas at room temperature): ``p = p_fill · V_g / (V_g − ΔV)`` with
    ``ΔV = V_loop (ρ_fill / ρ − 1)`` from the coolant's density table.
    ``gas_fraction`` is the share of the gas charge still in the tank (1 at
    fill, 0 with the charge lost). With no gas left the tee sits at room
    pressure. Capped at the relief valve."""
    p_atm = p_atm_kpa(altitude_m)
    if gas_fraction <= 0.0 or gas_l <= 0.0:
        return 0.0
    dv = loop_l * (rho(_c("tank_fill_c")) / rho(mean_c) - 1.0)
    relief = _c("tank_relief_kpa_g")
    if dv >= gas_l:
        return relief
    p_abs = (fill_kpa_g + p_atm) * gas_fraction * gas_l / (gas_l - dv)
    return min(max(p_abs - p_atm, 0.0), relief)


# --- What is available ---------------------------------------------------------

def suction_loss_kpa(strainer_kpa: float, flow_lpm: float) -> float:
    """Tee to pump inlet with the tank on the suction side: the strainer and
    the suction pipe (∝ flow²)."""
    return strainer_kpa + _c("suction_pipe_dp_kpa") * (flow_lpm / _nominal_lpm()) ** 2


def suction_kpa_abs(p_atm: float, tank_kpa_g: float, location: str,
                    suction_loss: float, pump_head_kpa: float) -> float:
    """Absolute pressure at the pump inlet.

    The tank fixes the pressure only where it joins. On the suction side the
    inlet is the tee less the strainer and suction pipe. On the discharge
    side the tee is the pump's outlet, and the inlet sits a full pump head
    below it."""
    tee = p_atm + tank_kpa_g
    if location == DISCHARGE:
        return tee - pump_head_kpa
    return tee - suction_loss


def npsha_m(p_atm: float, tank_kpa_g: float, suction_loss: float,
            return_c: float) -> float:
    """NPSH available, m of coolant, tank on the suction side:
    ``(p_atm + p_tank − Δp_suction − p_v(T)) / (ρ g)``."""
    return ((p_atm + tank_kpa_g - suction_loss - p_vapour_kpa(return_c))
            / kpa_per_m(return_c))


def npsha_from_suction_m(suction_abs: float, return_c: float) -> float:
    return (suction_abs - p_vapour_kpa(return_c)) / kpa_per_m(return_c)


# --- What the pumps need -------------------------------------------------------

def design_speed() -> float:
    """Speed of three pumps sharing the design flow on the twin's k^0.65 law."""
    q1 = CONSTANTS["pump_single_flow_lpm"].value
    return _nominal_lpm() / (q1 * 3 ** CONSTANTS["pump_parallel_exponent"].value)


def npshr_bep_m() -> float:
    """NPSH3 at best-efficiency flow and full speed, set so that the design
    point (three pumps, a third of the design flow each, at their speed)
    needs ``npshr_design_m``."""
    f = _c("npshr_floor_share")
    n = design_speed()
    x = (_nominal_lpm() / 3.0) / _c("npshr_bep_lpm")
    return _c("npshr_design_m") / (f * n * n + (1.0 - f) * x * x)


def npshr_m(pump_lpm: float, speed: float = 1.0) -> float:
    """NPSH3 of one pump at ``pump_lpm`` and ``speed`` (fraction of full).

    The affinity laws give ``NPSH3(Q, n) = n² g(Q/n)``. With the measured
    shape ``g(x) = N (f + (1 − f) x²)`` (a floor plus a quadratic, fitted to
    a published curve) that is ``N (f n² + (1 − f) (Q/Q_bep)²)``: the floor
    follows speed, the rest follows flow."""
    f = _c("npshr_floor_share")
    x = pump_lpm / _c("npshr_bep_lpm")
    return npshr_bep_m() * (f * speed * speed + (1.0 - f) * x * x)


def npshr_quadratic_m(pump_lpm: float) -> float:
    """The pure Q² law the DCI-318 spec started from: no floor, so it does
    not depend on speed. An upper bound on the growth from the design point;
    the measured curve refuses it as a model (``spec_npsh.md`` section 4)."""
    return _c("npshr_design_m") * (pump_lpm / (_nominal_lpm() / 3.0)) ** 2


def survivor_point(pumps: int, setpoint_lpm: float,
                   reach: float = 1.0) -> tuple[float, float]:
    """(flow per pump L/min, speed) with ``pumps`` running on the twin's
    pump law, the controller holding ``setpoint_lpm`` where it can."""
    if pumps <= 0:
        return 0.0, 0.0
    q_max = (CONSTANTS["pump_single_flow_lpm"].value
             * pumps ** CONSTANTS["pump_parallel_exponent"].value) * reach
    flow = min(setpoint_lpm, q_max)
    return flow / pumps, flow / q_max


# --- One operating point ------------------------------------------------------------

class State(NamedTuple):
    p_atm_kpa: float
    tank_kpa_g: float
    suction_kpa_abs: float
    vapour_kpa: float
    npsha_m: float
    npshr_m: float
    npshr_quadratic_m: float
    ratio: float
    #: NPSH available is below what the pumps need at the flow asked of them.
    cavitating: bool
    #: Below the twin's warning line.
    warning: bool
    #: The most flow the pumps can hold: where need meets what is available.
    choked_lpm: float
    high_point_kpa_abs: float
    high_point_below_room: bool


def choked_flow_lpm(static_kpa: float, k_loss: float, return_c: float,
                    pumps: int, speed: float) -> float:
    """The flow at which NPSH available equals NPSH3 (the break-off model).

    Both sides are quadratic in total flow Q: available is
    ``(static − k_loss Q² − p_v) / ρg`` and the need is
    ``N (f n² + (1 − f)(Q / (k Q_bep))²)``. Their difference falls with Q,
    so the crossing is unique. Zero when even a trickle is short."""
    if pumps <= 0:
        return 0.0
    rg = kpa_per_m(return_c)
    f = _c("npshr_floor_share")
    n_bep = npshr_bep_m()
    top = static_kpa - p_vapour_kpa(return_c) - rg * n_bep * f * speed * speed
    bottom = k_loss + rg * n_bep * (1.0 - f) / (pumps * _c("npshr_bep_lpm")) ** 2
    if top <= 0.0:
        return 0.0
    return math.sqrt(top / bottom)


def state(*, flow_lpm: float, speed: float, pumps: int, return_c: float,
          mean_c: float, altitude_m: float, tank_kpa_g: float, location: str,
          strainer_kpa: float, pump_head_kpa: float,
          high_point_m: float) -> State:
    """Everything the trace reports, at the flow the controller asked for.

    ``pumps`` is the number running; with none, or no flow, nothing can
    cavitate and the pump figures are zero, but the high point still has a
    pressure."""
    p_atm = p_atm_kpa(altitude_m)
    vap = p_vapour_kpa(return_c)
    rg_col = kpa_per_m(mean_c)
    tee = p_atm + tank_kpa_g
    running = pumps > 0 and flow_lpm > 0.0
    if not running:
        hp = max(vap, tee - rg_col * high_point_m)
        return State(p_atm, tank_kpa_g, tee, vap,
                     npsha_from_suction_m(tee, return_c), 0.0, 0.0,
                     math.inf, False, False, 0.0, hp, hp < p_atm)
    loss = suction_loss_kpa(strainer_kpa, flow_lpm)
    # Liquid cannot sit below its own vapour pressure: where the arithmetic
    # says it would (a discharge-side tank under a large pump head), the
    # column has broken, the inlet reads the vapour pressure and nothing is
    # available.
    suction = max(vap, suction_kpa_abs(p_atm, tank_kpa_g, location, loss,
                                       pump_head_kpa))
    available = npsha_from_suction_m(suction, return_c)
    need = npshr_m(flow_lpm / pumps, speed)
    ratio = available / need
    k_loss = (pump_head_kpa if location == DISCHARGE else loss) / flow_lpm ** 2
    choked = choked_flow_lpm(tee, k_loss, return_c, pumps, speed)
    # The return manifold's top: the pump inlet plus what the strainer and
    # suction pipe took, less the column. With the tank on the suction side
    # that is the tee less the column, running or stopped.
    hp = max(vap, suction + loss - rg_col * high_point_m)
    return State(p_atm, tank_kpa_g, suction, vap, available, need,
                 npshr_quadratic_m(flow_lpm / pumps), ratio, ratio < 1.0,
                 ratio < _c("npsh_margin_ratio"), choked, hp, hp < p_atm)


def onset_c(p_atm: float, tank_kpa_g: float, suction_loss: float,
            need_m: float, ratio: float = 1.0) -> Optional[float]:
    """Return temperature at which NPSH available falls to ``ratio`` times
    ``need_m`` (tank on the suction side), by bisection over the vapour
    table's range. None when the margin holds to 100 °C or is already lost
    at 10 °C."""
    def margin(t: float) -> float:
        return npsha_m(p_atm, tank_kpa_g, suction_loss, t) - ratio * need_m

    lo, hi = T_LO, T_HI
    if margin(lo) <= 0.0 or margin(hi) > 0.0:
        return None
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if margin(mid) > 0.0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# --- Fittings (local cavitation away from the pump) ---------------------------------

def velocity_head_kpa(flow_lpm: float, bore_mm: float, t_c: float) -> float:
    """½ ρ v² in a round bore, kPa."""
    area = math.pi / 4.0 * (bore_mm / 1000.0) ** 2
    v = flow_lpm / 60000.0 / area
    return 0.5 * rho(t_c) * v * v / 1000.0


def fitting_sigma(p_local_kpa_abs: float, t_c: float, flow_lpm: float,
                  bore_mm: Optional[float] = None) -> float:
    """Cavitation index σ = (p_local − p_v) / (½ ρ v²) at a fitting."""
    q = velocity_head_kpa(flow_lpm, bore_mm or _c("fitting_bore_mm"), t_c)
    if q <= 0.0:
        return math.inf
    return (p_local_kpa_abs - p_vapour_kpa(t_c)) / q


def fitting_first_height_m(suction_loss: float, need_m: float, t_c: float,
                           branch_lpm: float) -> float:
    """Height of a return-side fitting above the tank's tee beyond which it
    cavitates before the pump does (tank on the suction side).

    The pump is at its limit when ``p_suction − p_v = need·ρg``; the fitting
    when ``p_fitting − p_v = σ_i·½ρv²``; and the fitting sits at
    ``p_suction + Δp_suction − ρg·z``. So the fitting goes first when
    ``z > (Δp_suction + need·ρg − σ_i·½ρv²) / ρg``."""
    rg = kpa_per_m(t_c)
    q = velocity_head_kpa(branch_lpm, _c("fitting_bore_mm"), t_c)
    return (suction_loss + need_m * rg - _c("fitting_sigma_incipient") * q) / rg


# --- Air drawn in at a high point with the pumps stopped ----------------------------

class Ingress(NamedTuple):
    #: Litres of air taken in (at the pocket's own pressure) after ``t_s``.
    air_l: float
    #: Seconds until the columns above the tee have drained; None if the
    #: high point is not below room pressure.
    drain_s: Optional[float]
    #: Litres the columns hold above the level where inflow stops.
    column_l: float
    #: Metres of column still pulling at ``t_s``.
    head_left_m: float


def air_ingress(t_s: float, altitude_m: float, tank_kpa_g: float,
                high_point_m: float, mean_c: float,
                vent_area_mm2: Optional[float] = None) -> Ingress:
    """Air through a vent at the top of the rack while the pumps are stopped.

    The top sits ``ρg·u`` below the room, where ``u`` is the height of the
    liquid surface above the level at which the column balances the tee's
    gauge pressure (``u₀ = z − p_tank,g / ρg``). Air comes in through an
    opening as an incompressible orifice flow, ``Q = C_d A √(2 ρ_l g u / ρ_air)``,
    and the surface falls by ``Q / A_riser``. So ``√u`` falls linearly:
    ``√u(t) = √u₀ − c t / (2 A_r)``, ``c = C_d A √(2 ρ_l g / ρ_air)``.
    Incompressible flow overstates the early rate by up to about 15 % at
    these pressure ratios; the volume once drained is the same
    (``spec_npsh.md`` section 8)."""
    rg = kpa_per_m(mean_c)
    u0 = high_point_m - tank_kpa_g / rg
    a_r = _c("riser_area_cm2") / 1.0e4
    if u0 <= 0.0:
        return Ingress(0.0, None, 0.0, 0.0)
    area = (vent_area_mm2 if vent_area_mm2 is not None
            else _c("vent_area_mm2")) / 1.0e6
    rho_air = air.density(altitude_m)
    c = _c("vent_cd") * area * math.sqrt(2.0 * rho(mean_c) * G / rho_air)
    drain = 2.0 * a_r * math.sqrt(u0) / c if c > 0.0 else math.inf
    root = max(math.sqrt(u0) - c * t_s / (2.0 * a_r), 0.0)
    u = root * root
    return Ingress(a_r * (u0 - u) * 1000.0, drain, a_r * u0 * 1000.0, u)


def head_factor_with_gas(gas_fraction: float,
                         bind: Optional[float] = None) -> float:
    """Head a pump still makes with gas at its inlet: a straight line to
    nothing at the air-binding fraction (an estimate, 0.05 to 0.15)."""
    b = bind if bind is not None else _c("gas_bind_fraction")
    return max(0.0, 1.0 - gas_fraction / b)


# --- The precharge as a forecast ------------------------------------------------------

def gas_fraction_after(years: float, loss_per_year: Optional[float] = None) -> float:
    """Share of the gas charge left after ``years`` of permeation:
    first-order loss, ``e^(−λ t)``."""
    lam = (loss_per_year if loss_per_year is not None
           else _c("precharge_loss_per_year"))
    return math.exp(-lam * years)


def years_to_ratio(*, ratio: float, need_m: float, suction_loss: float,
                   return_c: float, mean_c: float, altitude_m: float,
                   fill_kpa_g: float, gas_l: float, loop_l: float,
                   loss_per_year: Optional[float] = None) -> Optional[float]:
    """Years until NPSH available has fallen to ``ratio`` times ``need_m`` as
    the tank's gas permeates away, at fixed temperatures and flow (tank on
    the suction side). None if it never does: with the gas gone the tee sits
    at room pressure, and that may still be enough. Zero if already there.

    The tank's absolute pressure is proportional to the gas left, so the
    answer is ``ln(p₀ / p_need) / λ``."""
    lam = (loss_per_year if loss_per_year is not None
           else _c("precharge_loss_per_year"))
    p_atm = p_atm_kpa(altitude_m)
    # Tee pressure, absolute, at which the margin is exactly ``ratio``.
    need_abs = (ratio * need_m * kpa_per_m(return_c)
                + p_vapour_kpa(return_c) + suction_loss)
    now_abs = p_atm + tank_gauge_kpa(fill_kpa_g, gas_l, loop_l, mean_c,
                                     altitude_m)
    if now_abs <= need_abs:
        return 0.0
    if need_abs <= p_atm:
        return None
    return math.log(now_abs / need_abs) / lam


# --- The spec's cases, for the page and the document ----------------------------------

class Case(NamedTuple):
    id: str
    label: str
    altitude_m: float
    tank_kpa_g: float
    strainer_load: float
    return_c: float
    pumps: int


#: The seven rows of the DCI-318 spec's first table: three pumps installed,
#: the design flow asked for, the tank's gauge pressure as stated.
CASES = (
    Case("design", "Design, sea level", 0.0, 150.0, 1.0, 42.0, 3),
    Case("warm-altitude", "Warm water, 1,600 m", 1600.0, 150.0, 1.0, 55.0, 3),
    Case("charge-lost-clean", "Tank charge lost, 1,600 m, clean strainer",
         1600.0, 0.0, 1.0, 55.0, 3),
    Case("charge-lost-loaded", "Charge lost, 1,600 m, strainer loaded",
         1600.0, 0.0, 4.0, 55.0, 3),
    Case("charge-lost-loaded-pump", "Same, one pump failed",
         1600.0, 0.0, 4.0, 55.0, 2),
    Case("charge-lost-sea-pump", "Charge lost, sea level, loaded, one failed",
         0.0, 0.0, 4.0, 55.0, 2),
    Case("charge-kept-pump", "Charge kept, 1,600 m, loaded, one failed",
         1600.0, 150.0, 4.0, 55.0, 2),
)


class CaseRow(NamedTuple):
    case: Case
    p_atm_kpa: float
    suction_loss_kpa: float
    #: At the design flow, the spec's fixed losses (15 or 45 kPa).
    npsha_m: float
    #: The spec's pump need: Q² from 2.0 m, the survivors at half the design
    #: flow each.
    npshr_spec_m: float
    ratio_spec: float
    #: The twin's: the pump law's flow and speed, the measured shape.
    pump_lpm: float
    speed: float
    npshr_m: float
    ratio: float


def case_row(case: Case) -> CaseRow:
    from .constants import STRAINER_CONSTANTS

    nominal = _nominal_lpm()
    p_atm = p_atm_kpa(case.altitude_m)
    clean = STRAINER_CONSTANTS["strainer_clean_dp_kpa"].value
    loss = suction_loss_kpa(case.strainer_load * clean, nominal)
    available = npsha_m(p_atm, case.tank_kpa_g, loss, case.return_c)
    spec_need = npshr_quadratic_m(nominal / case.pumps)
    q, n = survivor_point(case.pumps, nominal)
    need = npshr_m(q, n)
    return CaseRow(case, p_atm, loss, available, spec_need,
                   available / spec_need, q, n, need, available / need)


def pump_ratio() -> float:
    return MANIFOLD_CONSTANTS["manifold_pump_ratio"].value


# --- Tables for /api/npsh and spec_npsh.md ----------------------------------------

STOP_SECONDS = (30.0, 60.0, 120.0, 300.0)
LOSS_RATES = (0.02, 0.05, 0.10)


def _strainer_clean() -> float:
    from .constants import STRAINER_CONSTANTS

    return STRAINER_CONSTANTS["strainer_clean_dp_kpa"].value


def _r(x: Optional[float], n: int = 2) -> Optional[float]:
    return None if x is None or math.isinf(x) else round(x, n)


def tables(pump_head_kpa: float, loop_l: float) -> dict:
    """Every table the page and the document show, as plain rows.

    ``pump_head_kpa`` is the twin's own loop loss at the design flow on the
    standard five-bank build (the strainer model's three drops), and
    ``loop_l`` its coolant volume; both are passed in so this module stays
    free of the engine."""
    nominal = _nominal_lpm()
    clean = _strainer_clean()
    cases = []
    for c in CASES:
        row = case_row(c)
        cases.append({
            "id": c.id, "label": c.label, "altitudeM": c.altitude_m,
            "pAtmKpa": _r(row.p_atm_kpa, 1), "tankKpaG": c.tank_kpa_g,
            "suctionLossKpa": _r(row.suction_loss_kpa, 1),
            "returnC": c.return_c, "pumps": c.pumps,
            "npshaM": _r(row.npsha_m), "npshrSpecM": _r(row.npshr_spec_m),
            "ratioSpec": _r(row.ratio_spec), "pumpLpm": _r(row.pump_lpm, 1),
            "speedPct": _r(100.0 * row.speed, 1), "npshrM": _r(row.npshr_m),
            "ratio": _r(row.ratio),
        })

    p1600 = p_atm_kpa(1600.0)
    loaded = suction_loss_kpa(4.0 * clean, nominal)
    cleaned = suction_loss_kpa(clean, nominal)
    q2, n2 = survivor_point(2, nominal)
    onsets = [
        {"label": "Charge lost, 1,600 m, loaded, three pumps: cavitation",
         "ratio": 1.0, "onsetC": _r(onset_c(p1600, 0.0, loaded, 2.0, 1.0), 1)},
        {"label": "Same: the 1.3 line",
         "ratio": 1.3, "onsetC": _r(onset_c(p1600, 0.0, loaded, 2.0, 1.3), 1)},
        {"label": "Charge lost, 1,600 m, clean, three pumps: the 1.3 line",
         "ratio": 1.3, "onsetC": _r(onset_c(p1600, 0.0, cleaned, 2.0, 1.3), 1)},
        {"label": "Charge lost, 1,600 m, loaded, one pump failed "
                  "(4.5 m, flow squared): cavitation",
         "ratio": 1.0,
         "onsetC": _r(onset_c(p1600, 0.0, loaded, npshr_quadratic_m(nominal / 2), 1.0), 1)},
        {"label": "Same on the measured shape (3.7 m): cavitation",
         "ratio": 1.0,
         "onsetC": _r(onset_c(p1600, 0.0, loaded, npshr_m(q2, n2), 1.0), 1)},
    ]

    tank = []
    for gas in (25.0, 12.0):
        for volume in (150.0, loop_l):
            tank.append({
                "gasL": gas, "loopL": volume,
                "gaugeKpa": [_r(tank_gauge_kpa(150.0, gas, volume, t), 1)
                             for t in (32.0, 42.0, 55.0)],
            })

    p0 = p_atm_kpa(0.0)
    placement = [
        {"label": "Suction side, 150 kPa", "location": SUCTION,
         "tankKpaG": 150.0, "headKpa": _r(pump_head_kpa, 1),
         "suctionKpaAbs": _r(suction_kpa_abs(p0, 150.0, SUCTION, cleaned, pump_head_kpa), 1)},
        {"label": "Discharge side, 150 kPa, the twin's own pump head",
         "location": DISCHARGE, "tankKpaG": 150.0,
         "headKpa": _r(pump_head_kpa, 1),
         "suctionKpaAbs": _r(suction_kpa_abs(p0, 150.0, DISCHARGE, cleaned, pump_head_kpa), 1)},
        {"label": "Discharge side, 150 kPa, the spec's 250 kPa head",
         "location": DISCHARGE, "tankKpaG": 150.0, "headKpa": 250.0,
         "suctionKpaAbs": _r(suction_kpa_abs(p0, 150.0, DISCHARGE, cleaned, 250.0) - cleaned, 1)},
        {"label": "Discharge side, 300 kPa, the spec's 250 kPa head",
         "location": DISCHARGE, "tankKpaG": 300.0, "headKpa": 250.0,
         "suctionKpaAbs": _r(suction_kpa_abs(p0, 300.0, DISCHARGE, cleaned, 250.0) - cleaned, 1)},
        {"label": "Discharge side, 50 kPa, the twin's own pump head",
         "location": DISCHARGE, "tankKpaG": 50.0,
         "headKpa": _r(pump_head_kpa, 1),
         "suctionKpaAbs": _r(suction_kpa_abs(p0, 50.0, DISCHARGE, cleaned, pump_head_kpa), 1)},
    ]

    survivors = []
    for installed in (3, 2):
        for alive in range(installed, 0, -1):
            q, n = survivor_point(alive, nominal)
            survivors.append({
                "installed": installed, "running": alive,
                "pumpLpm": _r(q, 1), "speedPct": _r(100.0 * n, 1),
                "npshrM": _r(npshr_m(q, n)),
                "npshrQuadraticM": _r(npshr_quadratic_m(q)),
            })

    rg = kpa_per_m(45.0)
    high = []
    for label, alt, gauge in (("Charged, sea level", 0.0, 150.0),
                              ("Charge lost, sea level", 0.0, 0.0),
                              ("Charge lost, 1,600 m", 1600.0, 0.0)):
        top = p_atm_kpa(alt) + gauge - rg * 2.5
        high.append({"label": label, "topKpaAbs": _r(top, 1),
                     "aboveRoomKpa": _r(top - p_atm_kpa(alt), 1)})

    branch = MANIFOLD_CONSTANTS["manifold_bank_design_lpm"].value
    fittings = [
        {"label": "Clean strainer, design flow",
         "heightM": _r(fitting_first_height_m(cleaned, 2.0, 55.0, branch))},
        {"label": "Strainer at 4×, design flow",
         "heightM": _r(fitting_first_height_m(loaded, 2.0, 55.0, branch))},
        {"label": "Clean strainer, 60 % flow",
         "heightM": _r(fitting_first_height_m(
             suction_loss_kpa(clean * 0.36, 0.6 * nominal),
             npshr_m(0.6 * nominal / 3.0, 0.6 * design_speed()), 55.0,
             0.6 * branch))},
    ]

    ingress = []
    for alt in (0.0, 1600.0):
        for t in STOP_SECONDS:
            got = air_ingress(t, alt, 0.0, 2.5, 45.0)
            frac = got.air_l / loop_l
            ingress.append({
                "altitudeM": alt, "stopS": t, "airL": _r(got.air_l),
                "drainS": _r(got.drain_s, 0), "columnL": _r(got.column_l),
                "loopGasPct": _r(100.0 * frac),
                "headFactor": _r(head_factor_with_gas(frac)),
                "slugS": _r(got.air_l / (nominal / 60.0)),
            })

    forecast = []
    for label, alt, load, ret, need in (
            ("Design, sea level, three pumps", 0.0, 1.0, 42.0, 2.0),
            ("1,600 m, strainer at 4×, 55 °C, three pumps", 1600.0, 4.0, 55.0, 2.0),
            ("Same, one pump failed", 1600.0, 4.0, 55.0, npshr_m(q2, n2))):
        loss = suction_loss_kpa(load * clean, nominal)
        forecast.append({
            "label": label,
            "years": [_r(years_to_ratio(
                ratio=_c("npsh_margin_ratio"), need_m=need, suction_loss=loss,
                return_c=ret, mean_c=ret - 5.0, altitude_m=alt,
                fill_kpa_g=150.0, gas_l=25.0, loop_l=loop_l,
                loss_per_year=lam), 1) for lam in LOSS_RATES],
        })

    return {
        "cases": cases, "onsets": onsets, "tank": tank,
        "placement": placement, "survivors": survivors, "highPoint": high,
        "fittings": fittings, "ingress": ingress, "forecast": forecast,
        "lossRatesPerYear": list(LOSS_RATES),
        "vapour": [{"tC": t, "raoultKpa": _r(p_vapour_kpa(t)),
                    "waterKpa": _r(p_vapour_upper_kpa(t))}
                   for t in (42.0, 55.0, 60.0, 70.0)],
        "xWater": round(x_water(), 4),
        "npshrBepM": round(npshr_bep_m(), 3),
    }
