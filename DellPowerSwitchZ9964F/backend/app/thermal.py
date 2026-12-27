"""How hot the 64 optics run, and what the fans pay (DCI-158).

A thermal model of the air-cooled Z9964F-ON, small enough to solve in closed
form or by bisection. It answers the two questions an operator faces with the
air-cooled model: which way should the switch face, and what does its fan
wall cost?

Symbols: inlet air ``t_in`` (°C); fan speed fraction ``s`` in (0, 1]; volume
flow ``V(s) = V_max s``; fan power ``P_f(s) = P_fmax s^3`` (fan affinity
laws); air heat capacity per volume ``rho_cp``; module power ``P_m``; module
case-to-air resistance ``R(s) = R_1 s^-n`` (n = 0.8, turbulent forced
convection; 0.5 is the laminar bound); case limit ``T_max``.

* **Port-side intake** (ports face the cold aisle): the optics breathe inlet
  air, ``T_c(s) = t_in + P_m R_1 s^-n``. Strictly decreasing in ``s``, so the
  least speed that keeps the case at ``T_max`` is closed form,
  ``s* = (P_m R_1 / (T_max - t_in))^(1/n)``, and the inlet ceiling is
  ``T_max - P_m R_1``.
* **Port-side exhaust** (ports face the hot aisle): the air reaching the
  optics has already taken the ASIC and board heat ``Q_a``, the supply losses
  ``Q_p`` and the fans' own heat, so
  ``T_c(s) = t_in + (Q_a + Q_p) / (rho_cp V_max s) + P_fmax s^2 / (rho_cp V_max)
  + P_m R_1 s^-n``. The sum is convex in ``s`` (each term is), with one
  interior minimiser ``s_min``. When ``s_min > 1`` (the default inputs give
  about 1.88) ``T_c`` falls over the whole fan range and bisection finds the
  least feasible speed uniquely. When ``s_min <= 1`` running the fans faster
  than ``s_min`` makes the optics hotter, and the feasible speeds are an
  interval ``[s_lo, s_hi]``; the controller still picks ``s_lo``.

``fan_speed_for`` returns the least feasible speed, or None above the inlet
ceiling. Every input but Dell's two maximum-power figures and the port count
is an estimate, and each carries a ``source`` string the UI shows. The
liquid-cooled Z9964FL-ON has no fan wall: the comparison with it is fans
only, and its coolant side (pump share at the CDU, facility water) is named,
not modelled.

Pure: arithmetic only, no IO, no clock.
"""

from __future__ import annotations

from dataclasses import dataclass

from .engine import RADIX, SWITCH_MAX_WATTS, switches_needed
from .models import ThermalInput, ThermalResponse, ThermalRow

INTAKE = "intake"    # port-side intake: the ports face the cold aisle
EXHAUST = "exhaust"  # port-side exhaust: the ports face the hot aisle
ORIENTATIONS = (INTAKE, EXHAUST)

#: Dell's maximum power for the liquid-cooled Z9964FL-ON (quick reference guide).
FL_MAX_WATTS = 4_207
#: OSFP224 cages on the front panel (Dell).
MODULES = 64
HOURS_PER_YEAR = 8_760
#: The fabric the fleet figure is for: the twin's two-tier ceiling.
FLEET_ENDPOINTS = 131_072
#: The single inlet bin used for annual energy until climate bins exist.
TYPICAL_INLET_C = 27.0


@dataclass(frozen=True)
class Inputs:
    module_w: float = 25.0          # P_m, one 1.6T module, W
    fan_max_w: float = 800.0        # P_fmax, the fan wall at full speed, W
    psu_loss_fraction: float = 0.05
    vmax_m3_s: float = 0.30         # V_max, about 635 CFM
    rho_cp: float = 1_168.0         # J/(m^3 K), air at 30 °C
    r1_k_per_w: float = 1.0         # R_1, module case to air at full speed
    n: float = 0.8                  # convection exponent
    t_max_c: float = 70.0           # module case limit
    switch_max_w: float = float(SWITCH_MAX_WATTS)

    @property
    def psu_loss_w(self) -> float:
        return self.psu_loss_fraction * self.switch_max_w

    @property
    def asic_board_w(self) -> float:
        """Q_a by difference: the maximum less the fans, the optics and the
        supply losses."""
        return self.switch_max_w - self.fan_max_w - MODULES * self.module_w - self.psu_loss_w

    @property
    def upstream_w(self) -> float:
        return self.asic_board_w + self.psu_loss_w

    @property
    def flow_capacity(self) -> float:
        """rho_cp V_max, W/K at full speed."""
        return self.rho_cp * self.vmax_m3_s


DEFAULT = Inputs()

#: (field, label, unit, value-from-inputs, estimated, source)
INPUT_TABLE: tuple[tuple[str, str, str, bool, str], ...] = (
    ("switch_max_w", "Maximum power, Z9964F-ON", "W", False,
     "Dell networking quick reference guide"),
    ("fl_max_w", "Maximum power, Z9964FL-ON", "W", False,
     "Dell networking quick reference guide"),
    ("modules", "OSFP224 modules", "", False, "Dell (64 x 1.6T ports)"),
    ("module_w", "Power of one 1.6T module", "W", True,
     "estimate: linear-drive modules about 16 W, retimed up to about 30 W; no "
     "module datasheet could be opened"),
    ("fan_max_w", "Fan wall at full speed", "W", True,
     "estimate, anchored on the 780 W gap between Dell's two maximum figures"),
    ("psu_loss_w", "Power supply losses (5 % of maximum)", "W", True, "estimate"),
    ("asic_board_w", "ASIC and board heat", "W", True,
     "by difference: maximum less fans, optics and supply losses"),
    ("vmax_m3_s", "Airflow at full speed", "m³/s", True,
     "estimate for a 3U fan wall (about 635 CFM); Dell publishes none found"),
    ("r1_k_per_w", "Module case-to-air resistance at full speed", "K/W", True,
     "estimate: a 25 W module's case at 60 °C at 35 °C inlet"),
    ("n", "Convection exponent", "", True,
     "turbulent forced convection 0.8; 0.5 is the laminar bound"),
    ("t_max_c", "Module case limit", "°C", True,
     "typical OSFP module case range 0 to 70 °C; no datasheet could be opened"),
)


# --- the model -------------------------------------------------------------------


def preheat(s: float, inputs: Inputs = DEFAULT) -> float:
    """K the air gains before it reaches the optics with port-side exhaust."""
    return (inputs.upstream_w + inputs.fan_max_w * s ** 3) / (inputs.flow_capacity * s)


def case_temp(s: float, t_in: float, orientation: str, inputs: Inputs = DEFAULT) -> float:
    """Case temperature of the hottest module, °C, at fan speed ``s``."""
    if not 0 < s <= 1:
        raise ValueError(f"fan speed must be in (0, 1], got {s}")
    rise = inputs.module_w * inputs.r1_k_per_w * s ** (-inputs.n)
    if orientation == INTAKE:
        return t_in + rise
    if orientation == EXHAUST:
        return t_in + preheat(s, inputs) + rise
    raise ValueError(f"unknown orientation {orientation!r}")


def case_temp_slope(s: float, orientation: str, inputs: Inputs = DEFAULT) -> float:
    """d T_c / d s."""
    d = -inputs.n * inputs.module_w * inputs.r1_k_per_w * s ** (-inputs.n - 1)
    if orientation == EXHAUST:
        d += -inputs.upstream_w / (inputs.flow_capacity * s * s)
        d += 2 * inputs.fan_max_w * s / inputs.flow_capacity
    return d


def exhaust_minimiser(inputs: Inputs = DEFAULT) -> float:
    """The s > 0 where the exhaust case temperature is least (convex, so the
    slope crosses zero once). May lie above 1."""
    lo, hi = 1e-6, 1.0
    while case_temp_slope(hi, EXHAUST, inputs) < 0:
        hi *= 2
    for _ in range(200):
        mid = (lo + hi) / 2
        if case_temp_slope(mid, EXHAUST, inputs) < 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def intake_speed_closed_form(t_in: float, inputs: Inputs = DEFAULT) -> float | None:
    head = inputs.t_max_c - t_in
    if head <= 0:
        return None
    s = (inputs.module_w * inputs.r1_k_per_w / head) ** (1 / inputs.n)
    return s if s <= 1 else None


def fan_speed_for(t_in: float, orientation: str, inputs: Inputs = DEFAULT) -> float | None:
    """The least fan speed in (0, 1] that keeps every module at or under its
    case limit, or None when no speed does (above the inlet ceiling)."""
    top = 1.0
    if orientation == EXHAUST:
        top = min(1.0, exhaust_minimiser(inputs))
    if case_temp(top, t_in, orientation, inputs) > inputs.t_max_c:
        return None
    lo, hi = 1e-9, top  # T_c falls on (0, top]: bisect for the crossing
    for _ in range(200):
        mid = (lo + hi) / 2
        if case_temp(mid, t_in, orientation, inputs) > inputs.t_max_c:
            lo = mid
        else:
            hi = mid
    return hi


def fan_watts(s: float, inputs: Inputs = DEFAULT) -> float:
    return inputs.fan_max_w * s ** 3


def inlet_ceiling(orientation: str, inputs: Inputs = DEFAULT) -> float:
    """The highest inlet temperature any fan speed can serve."""
    if orientation == INTAKE:
        return inputs.t_max_c - inputs.module_w * inputs.r1_k_per_w
    s = min(1.0, exhaust_minimiser(inputs))
    return inputs.t_max_c - (case_temp(s, 0.0, EXHAUST, inputs))


def annual_fan_kwh(bins: list[tuple[float, float]], orientation: str,
                   inputs: Inputs = DEFAULT) -> float | None:
    """Sum over (inlet °C, hours) bins of the fan power at the least speed.
    None if any bin is above the ceiling."""
    total = 0.0
    for t_in, hours in bins:
        s = fan_speed_for(t_in, orientation, inputs)
        if s is None:
            return None
        total += fan_watts(s, inputs) * hours / 1000
    return total


# --- served ------------------------------------------------------------------------


def row(t_in: float, inputs: Inputs = DEFAULT) -> ThermalRow:
    out = {"t_in": t_in}
    for o in ORIENTATIONS:
        s = fan_speed_for(t_in, o, inputs)
        out[f"{o}_speed"] = None if s is None else round(s, 3)
        out[f"{o}_fan_w"] = None if s is None else round(fan_watts(s, inputs))
        out[f"{o}_case_c"] = None if s is None else round(case_temp(s, t_in, o, inputs), 1)
    s = out["exhaust_speed"]
    out["exhaust_preheat_k"] = None if s is None else round(preheat(s, inputs), 1)
    return ThermalRow(**out)


def _value(field: str, inputs: Inputs) -> float:
    if field == "fl_max_w":
        return FL_MAX_WATTS
    if field == "modules":
        return MODULES
    return round(getattr(inputs, field), 3)


def thermal(inputs: Inputs = DEFAULT) -> ThermalResponse:
    rows = [row(float(t), inputs) for t in range(15, 51)]
    typical = row(TYPICAL_INLET_C, inputs)
    gap_w = typical.exhaust_fan_w - typical.intake_fan_w
    fleet = switches_needed(RADIX, 2, FLEET_ENDPOINTS)
    return ThermalResponse(
        inputs=[ThermalInput(id=f, label=lab, unit=u, value=_value(f, inputs),
                             estimated=est, source=src)
                for f, lab, u, est, src in INPUT_TABLE],
        rows=rows,
        intake_ceiling_c=round(inlet_ceiling(INTAKE, inputs), 1),
        exhaust_ceiling_c=round(inlet_ceiling(EXHAUST, inputs), 1),
        exhaust_minimiser=round(exhaust_minimiser(inputs), 2),
        typical_inlet_c=TYPICAL_INLET_C,
        fl_gap_w=SWITCH_MAX_WATTS - FL_MAX_WATTS,
        fleet_switches=fleet,
        fleet_endpoints=FLEET_ENDPOINTS,
        fleet_orientation_mwh_year=round(fleet * gap_w * HOURS_PER_YEAR / 1e6, 1),
        note=(
            "Fans only. Every input except Dell's two maximum-power figures and "
            "the port count is an estimate; the orientation result comes from the "
            "preheat and holds across them, the absolute watts do not. The "
            "liquid-cooled FL has no fan wall, and what its coolant side costs "
            "(pump share at the CDU, facility water) is not modelled."
        ),
    )


__all__ = ["DEFAULT", "EXHAUST", "INTAKE", "Inputs", "case_temp", "fan_speed_for",
           "inlet_ceiling", "annual_fan_kwh", "thermal", "exhaust_minimiser"]
