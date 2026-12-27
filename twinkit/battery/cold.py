"""A Li-ion pack in the cold: resistance, a constant-power load, self-heating.

Three effects, and nothing else (DCI-218):

* **Resistance** rises as the cells cool, by an Arrhenius factor.
* **Constant-power load.** The machine asks for watts. With terminal voltage
  ``V = Voc - I R`` and ``P = V I`` the current is the stable root
  ``I = (Voc - sqrt(Voc^2 - 4 R P)) / (2 R)``. No real root means collapse.
  The protection cuts off at ``V_cut`` per cell, which binds first while
  ``V_cut > Voc / 2``; so the most a pack can give is
  ``V_cut (Voc - V_cut) / R``.
* **Heat.** One lumped mass: ``m c dT/dt = I^2 R + f P - G (T - Ta)``.

Charging below ``t_charge_min_c`` is refused.

What is left out: the loss of usable capacity from slow diffusion in cold
cells (so the cold results are optimistic), the difference between cells,
and any pack heater.

Pure: no IO, no clock, no randomness. Temperatures in degrees Celsius.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

GAS_CONSTANT = 8.314462618  # J/(mol K)
KELVIN = 273.15
T_REF_C = 25.0

#: Open-circuit volts per cell at state of charge 0, 0.1, ... 1 (an estimate
#: of an NMC curve, not a cited one).
NMC_OCV = (3.00, 3.45, 3.55, 3.62, 3.68, 3.74, 3.82, 3.90, 3.99, 4.08, 4.20)


def mean_ocv(table: tuple[float, ...]) -> float:
    """Mean cell voltage over state of charge (trapezoid on a uniform grid)."""
    return (sum(table) - (table[0] + table[-1]) / 2) / (len(table) - 1)


def capacity_from_wh(energy_wh: float, cells_series: int = 3,
                     table: tuple[float, ...] = NMC_OCV) -> float:
    """Charge capacity whose low-rate energy at 25 C is ``energy_wh``."""
    return energy_wh / (cells_series * mean_ocv(table))


@dataclass(frozen=True)
class PackModel:
    capacity_ah: float
    cells_series: int = 3
    ocv_table: tuple[float, ...] = NMC_OCV
    r25_cell_ohm: float = 0.030
    ea_j_per_mol: float = 35_000.0
    r_fixed_ohm: float = 0.020          # contacts, fuse, protection FETs
    v_cut_cell: float = 3.0
    mass_kg: float = 0.27
    heat_capacity: float = 1000.0       # J/(kg K)
    g_to_ambient: float = 0.30          # W/K, through the chassis
    t_charge_min_c: float = 0.0
    provenance: tuple[tuple[str, str], ...] = field(default=())

    @property
    def v_cut(self) -> float:
        return self.cells_series * self.v_cut_cell

    @property
    def thermal_tau_s(self) -> float:
        return self.mass_kg * self.heat_capacity / self.g_to_ambient

    def with_(self, **changes) -> "PackModel":
        return replace(self, **changes)


@dataclass(frozen=True)
class PackState:
    soc: float
    temp_c: float


@dataclass(frozen=True)
class StepResult:
    current_a: float
    terminal_v: float
    heat_w: float
    delivered_wh: float
    limit: str  # "", "cutoff" or "collapse"


def open_circuit_v(model: PackModel, soc: float) -> float:
    z = min(1.0, max(0.0, soc))
    table = model.ocv_table
    x = z * (len(table) - 1)
    i = min(int(x), len(table) - 2)
    return model.cells_series * (table[i] + (table[i + 1] - table[i]) * (x - i))


def resistance(model: PackModel, temp_c: float) -> float:
    """Pack resistance in ohms at a cell temperature."""
    arrhenius = math.exp(
        model.ea_j_per_mol / GAS_CONSTANT
        * (1.0 / (temp_c + KELVIN) - 1.0 / (T_REF_C + KELVIN))
    )
    return model.cells_series * model.r25_cell_ohm * arrhenius + model.r_fixed_ohm


def current_for(voc: float, r: float, power_w: float) -> float | None:
    """The stable root of ``P = (Voc - I R) I``; None when there is none."""
    disc = voc * voc - 4.0 * r * power_w
    if disc < 0:
        return None
    return (voc - math.sqrt(disc)) / (2.0 * r)


def p_avail(model: PackModel, state: PackState) -> float:
    """The most power the pack can give before the cut-off voltage."""
    voc = open_circuit_v(model, state.soc)
    head = voc - model.v_cut
    if head <= 0:
        return 0.0
    r = resistance(model, state.temp_c)
    if model.v_cut < voc / 2:  # collapse would bind first
        return voc * voc / (4.0 * r)
    return model.v_cut * head / r


def threshold_temp(model: PackModel, power_w: float, soc: float = 1.0) -> float:
    """The coldest cell temperature at which the pack can give ``power_w``."""
    lo, hi = -100.0, 100.0
    if p_avail(model, PackState(soc, hi)) < power_w:
        return float("inf")
    for _ in range(60):
        mid = (lo + hi) / 2
        if p_avail(model, PackState(soc, mid)) < power_w:
            lo = mid
        else:
            hi = mid
    return hi


def cooled(model: PackModel, temp0_c: float, ambient_c: float, seconds: float) -> float:
    """An unloaded pack's temperature after ``seconds`` (closed form)."""
    return ambient_c + (temp0_c - ambient_c) * math.exp(-seconds / model.thermal_tau_s)


def seconds_to_cool(model: PackModel, temp0_c: float, ambient_c: float,
                    target_c: float) -> float:
    """How long an unloaded pack takes to fall to ``target_c``."""
    if not ambient_c < target_c < temp0_c:
        return float("inf") if target_c <= ambient_c else 0.0
    return model.thermal_tau_s * math.log((temp0_c - ambient_c) / (target_c - ambient_c))


def step(model: PackModel, state: PackState, power_w: float, ambient_c: float,
         heat_share: float, dt_s: float,
         extra_heat_w: float = 0.0) -> tuple[PackState, StepResult]:
    """One explicit Euler step under a constant-power load.

    At a limit nothing is delivered and nothing is drawn; the pack still cools.
    ``heat_share`` is the share of the load's dissipation that reaches the pack;
    ``extra_heat_w`` is heat reaching it from outside (a pack that is seated
    but not supplying, beside a machine that is running).
    """
    voc = open_circuit_v(model, state.soc)
    r = resistance(model, state.temp_c)
    current = current_for(voc, r, power_w) if power_w > 0 else 0.0
    if current is None:
        limit, current = "collapse", 0.0
    elif power_w > 0 and voc - current * r < model.v_cut:
        limit, current = "cutoff", 0.0
    else:
        limit = ""
    supplying = not limit and power_w > 0
    heat = extra_heat_w + current * current * r + (heat_share * power_w if supplying else 0.0)
    temp = state.temp_c + dt_s * (
        heat - model.g_to_ambient * (state.temp_c - ambient_c)
    ) / (model.mass_kg * model.heat_capacity)
    soc = state.soc - current * dt_s / (model.capacity_ah * 3600.0)
    return PackState(soc, temp), StepResult(
        current_a=current,
        terminal_v=voc - current * r,
        heat_w=heat,
        delivered_wh=power_w * dt_s / 3600.0 if supplying else 0.0,
        limit=limit,
    )


def charge(model: PackModel, state: PackState, power_w: float,
           dt_s: float) -> tuple[PackState, float, str]:
    """Offer charge for ``dt_s``: ``(state, watt-hours accepted, refusal)``."""
    if state.temp_c < model.t_charge_min_c:
        return state, 0.0, "charge refused, pack too cold"
    voc = open_circuit_v(model, state.soc)
    wh = power_w * dt_s / 3600.0
    soc = min(1.0, state.soc + wh / (voc * model.capacity_ah))
    return PackState(soc, state.temp_c), (soc - state.soc) * voc * model.capacity_ah, ""


@dataclass(frozen=True)
class Run:
    hours: float
    delivered_wh: float
    limit: str
    final: PackState


def discharge(model: PackModel, power_w: float, ambient_c: float, heat_share: float = 0.0,
              start_temp_c: float | None = None, soc: float = 1.0,
              dt_s: float = 1.0) -> Run:
    """One pack alone under a constant load until it can no longer give it."""
    state = PackState(soc, ambient_c if start_temp_c is None else start_temp_c)
    seconds = 0.0
    wh = 0.0
    while True:
        after, result = step(model, state, power_w, ambient_c, heat_share, dt_s)
        if result.limit:
            return Run(seconds / 3600.0, wh, result.limit, state)
        state = after
        seconds += dt_s
        wh += result.delivered_wh


def remaining_wh(model: PackModel, soc: float) -> float:
    """Open-circuit energy left in the pack: ``Q S`` times the integral of the
    cell voltage from empty to ``soc``."""
    z = min(1.0, max(0.0, soc))
    table = model.ocv_table
    width = 1.0 / (len(table) - 1)
    area, at = 0.0, 0.0
    for a, b in zip(table, table[1:]):
        part = min(width, z - at)
        if part <= 0:
            break
        area += part * (a + (b - a) * part / width / 2)
        at += width
    return model.capacity_ah * model.cells_series * area
