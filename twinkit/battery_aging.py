"""Capacity fade of a lithium-ion laptop pack: calendar and cycle aging under
a day of mixed use, integrated by the virtual-time method (DCI-063).

Pure (``math`` only), so an engine may import it and the static build can run
it in the browser (the Pyodide bundle carries ``twinkit/``). The derivation
and the list of what the model leaves out are in
``PhysicsClient/MODEL_battery_aging.md``.

The model, in one paragraph. Capacity fade is the sum of a calendar part and
a cycle part, the semi-empirical form of Schmalstieg et al., "A holistic aging
model for Li(NiMnCo)O2 based 18650 lithium-ion batteries", Journal of Power
Sources 257 (2014) 325-334:

    calendar  L_cal = alpha(V, T) * t ** 0.75          t in days
              alpha = (a1 * V - a0) * 1e6 * exp(-E / T)  V in volts, T in kelvin
    cycle     L_cyc = beta(Vm, DOD) * Q ** 0.5           Q in Ah through one reference cell
              beta  = b2 * (Vm - V0) ** 2 + b1 + b3 * DOD
    health    H = 1 - L_cal - L_cyc

Power laws do not add over changing conditions, so a segment of a day
advances the fade, not the time: the fade so far is turned into the time (or
charge) that would have produced it under the segment's stress, the segment
is added, and the law is evaluated again. That is exact under constant
conditions and is the usual cumulative-damage treatment.

**The constants are not checked against the paper.** The paper is behind the
publisher's paywall and no copy was read for this build; the values below are
the ones DCI-063 wrote down from memory, carried as estimates. The model's
*lessons* are tested as inequalities so that a re-fit moves the numbers and not
the conclusions. ``CELL_MODELS`` is keyed by source so a second fit (an LFP
study, say) can be added as data.
"""

from __future__ import annotations

import math
from typing import NamedTuple

T0_K = 273.15
HOURS_PER_DAY = 24.0
DAYS_PER_YEAR = 365.0


class CellModel(NamedTuple):
    key: str
    label: str
    a1: float       # 1/V
    a0: float       # dimensionless
    e_k: float      # activation temperature E/R, kelvin
    z_cal: float    # calendar time exponent
    b2: float       # 1/(V^2 Ah^0.5)
    v0: float       # V, voltage of least cycle wear
    b1: float       # 1/Ah^0.5
    b3: float       # 1/Ah^0.5 per unit DOD
    z_cyc: float    # cycle throughput exponent
    cell_ah: float  # reference cell's nominal capacity
    # SOC (%) -> open-circuit voltage (V), increasing in both.
    ocv: tuple[tuple[float, float], ...]
    source: str
    estimated: bool


#: Illustrative NMC open-circuit voltage table, DCI-063 section 3 (100 % ->
#: 4.20 V ... 20 % -> 3.60 V), with a 0 % point added by this build. Not read
#: from a published OCV curve: an estimate.
OCV_NMC_ILLUSTRATIVE: tuple[tuple[float, float], ...] = (
    (0.0, 3.30),
    (20.0, 3.60),
    (50.0, 3.78),
    (60.0, 3.85),
    (80.0, 4.00),
    (90.0, 4.08),
    (100.0, 4.20),
)

CELL_MODELS: dict[str, CellModel] = {
    "schmalstieg2014-nmc-18650": CellModel(
        key="schmalstieg2014-nmc-18650",
        label="Fitted to one laboratory study of 18650 NMC cells (Schmalstieg et al., 2014)",
        a1=7.543,
        a0=23.75,
        e_k=6976.0,
        z_cal=0.75,
        b2=7.348e-3,
        v0=3.667,
        b1=7.60e-4,
        b3=4.081e-3,
        z_cyc=0.5,
        cell_ah=2.05,
        ocv=OCV_NMC_ILLUSTRATIVE,
        source=(
            "Functional form: Schmalstieg, Kabitz, Ecker and Sauer, J. Power Sources 257 "
            "(2014) 325-334. Constants as written in DCI-063 from memory, NOT checked "
            "against the paper (paywalled; no copy read). OCV table illustrative."
        ),
        estimated=True,
    ),
}

DEFAULT_MODEL = CELL_MODELS["schmalstieg2014-nmc-18650"]


# --- stresses ---------------------------------------------------------------


def ocv(soc_pct: float, model: CellModel = DEFAULT_MODEL) -> float:
    """Open-circuit voltage at ``soc_pct``, linear between table points and
    clamped at the ends."""
    pts = model.ocv
    if soc_pct <= pts[0][0]:
        return pts[0][1]
    for (s0, v0), (s1, v1) in zip(pts, pts[1:]):
        if soc_pct <= s1:
            return v0 + (v1 - v0) * (soc_pct - s0) / (s1 - s0)
    return pts[-1][1]


def alpha(v: float, temp_c: float, model: CellModel = DEFAULT_MODEL) -> float:
    """Calendar stress, per day**z_cal. Zero at and below ``a0 / a1`` volts."""
    return max(0.0, model.a1 * v - model.a0) * 1e6 * math.exp(-model.e_k / (temp_c + T0_K))


def beta(v_mean: float, dod: float, model: CellModel = DEFAULT_MODEL) -> float:
    """Cycle stress, per Ah**z_cyc of reference-cell throughput."""
    return model.b2 * (v_mean - model.v0) ** 2 + model.b1 + model.b3 * dod


# --- virtual time -------------------------------------------------------------


def advance_calendar(loss: float, a: float, days: float, model: CellModel = DEFAULT_MODEL) -> float:
    """Calendar fade after ``days`` more at stress ``a``, starting from ``loss``."""
    if a <= 0.0 or days <= 0.0:
        return loss
    t_eq = (loss / a) ** (1.0 / model.z_cal)
    return a * (t_eq + days) ** model.z_cal


def advance_cycle(loss: float, b: float, ah: float, model: CellModel = DEFAULT_MODEL) -> float:
    """Cycle fade after ``ah`` more reference-cell amp-hours at stress ``b``."""
    if b <= 0.0 or ah <= 0.0:
        return loss
    q_eq = (loss / b) ** (1.0 / model.z_cyc)
    return b * (q_eq + ah) ** model.z_cyc


def calendar_closed_form(v: float, temp_c: float, days: float, model: CellModel = DEFAULT_MODEL) -> float:
    return alpha(v, temp_c, model) * days ** model.z_cal


def cycle_closed_form(v_mean: float, dod: float, ah: float, model: CellModel = DEFAULT_MODEL) -> float:
    return beta(v_mean, dod, model) * ah ** model.z_cyc


# --- a day of use ----------------------------------------------------------------


class Segment(NamedTuple):
    """One piece of a representative day, after the charge mode has been
    applied: ``hours`` at ``soc_pct`` (calendar aging at that voltage) and
    ``cycles`` of depth ``dod`` around ``mean_soc_pct`` (cycle aging)."""

    hours: float
    soc_pct: float
    temp_c: float
    cycles: float = 0.0
    dod: float = 0.0
    mean_soc_pct: float = 50.0


class AgeResult(NamedTuple):
    health: float           # 0-1
    calendar_loss: float    # 0-1
    cycle_loss: float       # 0-1
    monthly: list[float]    # health at the end of each 30.4-day month
    years_to_80: float | None


def _day(cal: float, cyc: float, day: list[Segment], model: CellModel) -> tuple[float, float]:
    for s in day:
        if s.hours > 0:
            cal = advance_calendar(cal, alpha(ocv(s.soc_pct, model), s.temp_c, model), s.hours / HOURS_PER_DAY, model)
        if s.cycles > 0 and s.dod > 0:
            ah = s.cycles * s.dod * model.cell_ah
            cyc = advance_cycle(cyc, beta(ocv(s.mean_soc_pct, model), s.dod, model), ah, model)
    return cal, cyc


def age(day: list[Segment], days: int, model: CellModel = DEFAULT_MODEL, horizon_days: int | None = None) -> AgeResult:
    """Apply ``day`` ``days`` times in its listed order (the canonical order;
    see the model note for how much order moves the answer). ``years_to_80``
    keeps going past ``days``, up to ``horizon_days`` (default 20 years), and
    is interpolated within the day the health crosses 0.80."""
    horizon = max(days, horizon_days if horizon_days is not None else int(20 * DAYS_PER_YEAR))
    cal = cyc = 0.0
    monthly: list[float] = []
    month_len = DAYS_PER_YEAR / 12
    next_month = month_len
    result: tuple[float, float] | None = None
    y80: float | None = None
    prev_h = 1.0
    for d in range(1, horizon + 1):
        cal, cyc = _day(cal, cyc, day, model)
        h = 1.0 - cal - cyc
        if d <= days and d >= next_month - 1e-9:
            monthly.append(h)
            next_month += month_len
        if d == days:
            result = (cal, cyc)
        if y80 is None and h <= 0.80:
            frac = (prev_h - 0.80) / (prev_h - h) if prev_h > h else 1.0
            y80 = (d - 1 + frac) / DAYS_PER_YEAR
        if y80 is not None and d >= days:
            break
        prev_h = h
    if result is None:  # days == 0
        result = (0.0, 0.0)
    cal, cyc = result
    return AgeResult(1.0 - cal - cyc, cal, cyc, monthly, y80)


# --- charge modes as segment generators ---------------------------------------------

CHARGE_MODES = ("standard", "express", "primarily-ac", "adaptive", "custom")

#: Dell KB 000123069: Primarily AC Use "limits your battery charge to only 50-80%".
AC_HOLD_RANGE = (50.0, 80.0)
#: Estimates for the approximation of Adaptive (Dell's algorithm is not
#: published): hold at mid charge, top up to full this long before unplugging.
ADAPTIVE_HOLD_PCT = 50.0
ADAPTIVE_TOPUP_H = 1.0


class Use(NamedTuple):
    """A use-level description of one piece of a day, before the charge mode:
    ``hold`` hours sit plugged in at whatever level the mode holds; a
    ``cycle`` is unplugged use: ``cycles`` discharges of depth ``dod`` from
    that level, lasting ``hours``."""

    kind: str           # "hold" or "cycle"
    hours: float
    temp_c: float
    cycles: float = 0.0
    dod: float = 0.0


def charge_target(mode: str, ac_hold_pct: float = 80.0, custom_stop_pct: float | None = None) -> float:
    if mode in ("standard", "express"):
        return 100.0
    if mode == "primarily-ac":
        lo, hi = AC_HOLD_RANGE
        if not lo <= ac_hold_pct <= hi:
            raise ValueError(f"Primarily AC Use holds between {lo:g} and {hi:g}%")
        return ac_hold_pct
    if mode == "adaptive":
        return ADAPTIVE_HOLD_PCT
    if mode == "custom":
        if custom_stop_pct is None:
            raise ValueError("custom mode needs a stop threshold")
        return custom_stop_pct
    raise ValueError(f"unknown charge mode {mode!r}")


def segments(
    uses: list[Use],
    mode: str,
    ac_hold_pct: float = 80.0,
    custom_stop_pct: float | None = None,
) -> list[Segment]:
    """Turn a use-level day into segments under a charge mode.

    Hold time sits at the mode's charge target. Under ``adaptive`` the
    hold just before a cycle ends with ``ADAPTIVE_TOPUP_H``
    hours at 100 %, and the discharge starts from full. A discharge of depth
    ``dod`` from start level ``s`` spends its hours around ``s - 50 dod``; a
    discharge deeper than the start level is refused (``ValueError``), not
    silently cut short.
    ExpressCharge is Standard here: rate effects (plating) are not modelled."""
    target = charge_target(mode, ac_hold_pct, custom_stop_pct)
    out: list[Segment] = []
    for i, u in enumerate(uses):
        if u.kind == "hold":
            before_unplug = any(v.kind == "cycle" for v in uses[i + 1:i + 2])
            if mode == "adaptive" and before_unplug and u.hours > 0:
                top = min(ADAPTIVE_TOPUP_H, u.hours)
                if u.hours - top > 0:
                    out.append(Segment(u.hours - top, target, u.temp_c))
                out.append(Segment(top, 100.0, u.temp_c))
            else:
                out.append(Segment(u.hours, target, u.temp_c))
        elif u.kind == "cycle":
            start = 100.0 if mode == "adaptive" else target
            if u.dod * 100.0 > start + 1e-9:
                raise ValueError(
                    f"this day discharges {100 * u.dod:g}% but the charge mode starts it at "
                    f"{start:g}%: the day cannot be run on this mode"
                )
            mean = start - 50.0 * u.dod
            out.append(Segment(u.hours, mean, u.temp_c, u.cycles, u.dod, mean))
        else:
            raise ValueError(f"unknown use kind {u.kind!r}")
    return out
