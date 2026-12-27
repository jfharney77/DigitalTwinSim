"""Free-cooling hours (DCI-079): a dry cooler, a chiller trim and a year of
outdoor temperatures in 1 K bins. Pure.

For each bin of outdoor dry-bulb ``T_db`` with ``h`` hours a year:

1. The dry cooler can deliver facility water at ``T_dc = T_db + A_dc``,
   ``A_dc`` its approach at this heat: an estimated design approach scaled by
   load fraction to the power 0.8, a stand-in for its ε-NTU behaviour.
2. The CDU needs facility supply at or below ``T_req``.
3. If ``T_dc ≤ T_req`` the chiller is off. Otherwise, in series trim, the
   dry cooler pre-cools the returning water and the chiller removes the
   fraction ``min(1, (T_dc − T_req)/ΔT_fw)`` of the heat; at 1 the dry
   cooler does nothing useful ("full chiller").
4. Chiller power ``W = Q_ch / COP`` with
   ``COP = η_c · T_evap / (T_cond − T_evap)`` in kelvin,
   ``T_evap = T_req − 2 K``, ``T_cond = T_db + 5 K``, the lift held at no
   less than ``LIFT_FLOOR_K``.
5. Facility water at ``min(T_dc, T_req)`` below the room dew point plus the
   twin's 2 K margin counts as a dew-risk hour.

A bin model answers "how many hours", not "what happens at 14:00": no
thermal mass, no switching, no valve transitions, no freeze protection, no
adiabatic assist (that needs wet-bulb). The climate is either the spec's
synthetic normal distribution or a station from ``climate_bins.py``, one
calendar year of ERA5 reanalysis, not a typical year.
"""

from __future__ import annotations

import math
from typing import NamedTuple, Sequence

from .climate_bins import DATA as CLIMATE
from .constants import ECONOMIZER_CONSTANTS

#: The spec's synthetic climate (not a city): normal, mean 12 °C, σ 8 K.
SYNTHETIC_MEAN_C, SYNTHETIC_SD_K = 12.0, 8.0
#: Chiller evaporator below the required supply, condenser above outdoor air.
EVAP_OFFSET_K, COND_OFFSET_K = 2.0, 5.0
#: The smallest lift the COP formula is allowed (an estimate; it keeps COP
#: finite when outdoor air is barely warmer than the water).
LIFT_FLOOR_K = ECONOMIZER_CONSTANTS["chiller_lift_floor_k"].value
#: Dry-cooler approach scales with load fraction to this power.
APPROACH_LOAD_EXPONENT = 0.8
#: The required-supply sweep of the curve.
CURVE_LO_C, CURVE_HI_C = 10, 45
HOURS_SYNTHETIC = 8760.0


class Bin(NamedTuple):
    t_c: float
    hours: float
    dew_c: float | None = None


class Year(NamedTuple):
    chiller_off_h: float
    trim_h: float
    full_chiller_h: float
    chiller_mwh: float
    dew_risk_h: float
    hours: float


def _phi(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def synthetic_bins(mean_c: float = SYNTHETIC_MEAN_C, sd_k: float = SYNTHETIC_SD_K,
                   hours: float = HOURS_SYNTHETIC) -> list[Bin]:
    """1 K bins centred on whole degrees, ``[c − ½, c + ½)``, out to 7 σ."""
    lo = math.floor(mean_c - 7 * sd_k)
    hi = math.ceil(mean_c + 7 * sd_k)
    return [Bin(float(c), hours * (_phi((c + 0.5 - mean_c) / sd_k)
                                   - _phi((c - 0.5 - mean_c) / sd_k)))
            for c in range(lo, hi + 1)]


def stations() -> list[dict]:
    """The shipped stations, without their bins."""
    return [{k: v for k, v in s.items() if k != "bins"}
            for s in CLIMATE["stations"]]


def station_bins(station: str) -> tuple[list[Bin], str, str, str]:
    """(bins, display name, source, period) for a station id or
    ``"synthetic"``."""
    if station == "synthetic":
        return (synthetic_bins(),
                "Synthetic climate (normal, mean 12 °C, σ 8 K; not a city)",
                "DCI-079 spec's worked example", "a made-up year of 8,760 hours")
    for s in CLIMATE["stations"]:
        if s["id"] == station:
            b = [Bin(float(x["tC"]), float(x["hours"]), x["dewC"])
                 for x in s["bins"]]
            return (b, s["name"],
                    f"{CLIMATE['source']}; {CLIMATE['licence']}",
                    CLIMATE["period"])
    raise ValueError(f"no climate station {station!r}")


def dry_cooler_approach(design_k: float, load_fraction: float) -> float:
    return design_k * max(load_fraction, 0.0) ** APPROACH_LOAD_EXPONENT


def cop(t_req_c: float, t_db_c: float, eta_c: float) -> float:
    t_evap = t_req_c - EVAP_OFFSET_K + 273.15
    lift = max(t_db_c + COND_OFFSET_K + 273.15 - t_evap, LIFT_FLOOR_K)
    return eta_c * t_evap / lift


def year(bins: Sequence[Bin], heat_kw: float, t_req_c: float, approach_k: float,
         rise_k: float, eta_c: float, dew_point_c: float | None = None,
         dew_margin_k: float = 2.0) -> Year:
    off = trim = full = mwh = dew = total = 0.0
    for b in bins:
        total += b.hours
        t_dc = b.t_c + approach_k
        water = min(t_dc, t_req_c)
        if dew_point_c is not None and water < dew_point_c + dew_margin_k:
            dew += b.hours
        if t_dc <= t_req_c:
            off += b.hours
            continue
        frac = min(1.0, (t_dc - t_req_c) / rise_k)
        if frac >= 1.0:
            full += b.hours
        else:
            trim += b.hours
        mwh += b.hours * heat_kw * frac / cop(t_req_c, b.t_c, eta_c) / 1000.0
    return Year(off, trim, full, mwh, dew, total)


def curve(bins: Sequence[Bin], heat_kw: float, approach_k: float, rise_k: float,
          eta_c: float) -> list[tuple[float, float, float]]:
    """(T_req, chiller-off hours, chiller MWh) for T_req = 10 … 45 °C."""
    out = []
    for t in range(CURVE_LO_C, CURVE_HI_C + 1):
        y = year(bins, heat_kw, float(t), approach_k, rise_k, eta_c)
        out.append((float(t), y.chiller_off_h, y.chiller_mwh))
    return out


# --- The summary block -------------------------------------------------------------

def block(scenario, trace, summary):  # type: ignore[no-untyped-def]
    """The ``Summary.economizer`` block for one run, or None if the scenario
    did not ask. Reads the trace's own numbers: the run's mean IT heat, its
    last facility-side rise and, in "derived" mode, the exchanger's
    wide-open approach at the last tick."""
    from . import engine, hx
    from .constants import value as C
    from .models import EconomizerPoint, EconomizerYear

    req = scenario.economizer
    if req is None or not trace:
        return None
    last = trace[-1]
    heat = (req.heat_kw if req.heat_kw is not None
            else sum(s.it_load_kw for s in trace) / len(trace))
    rise = (req.rise_k if req.rise_k is not None
            else (last.fac_dt_c if last.fac_dt_c >= 0.5 else C("fac_design_dt_c")))
    eta = (req.eta_c if req.eta_c is not None
           else ECONOMIZER_CONSTANTS["chiller_carnot_fraction"].value)
    design = (req.approach_k if req.approach_k is not None
              else ECONOMIZER_CONSTANTS["dry_cooler_approach_k"].value)
    approach = dry_cooler_approach(design, heat / C("hx_rated_kw"))
    dew = last.sec_supply_c - last.dew_margin_c
    if req.mode == "derived":
        min_supply = scenario.config.min_supply_c
        for ev in scenario.events:
            if ev.action == "set-min-supply" and ev.value is not None:
                min_supply = ev.value
        target = max(min_supply, dew + C("dew_margin_c"))
        flow = last.sec_flow_lpm
        q = last.it_load_kw
        if flow > 0 and q > 0:
            rho, cp = engine.coolant_properties(last.sec_supply_c)
            c_s = flow / 60.0 * rho * cp
            c_p = engine.facility_design_rate() * last.fac_flow_cap_pct / 100.0
            g = hx.transfer_rate(c_s, c_p,
                                 engine.exchanger_ua(flow, c_p, last.fouling_pct))
            open_approach = q * (1.0 / g - 1.0 / c_s)
        else:
            open_approach = 0.0
        t_req = target - open_approach
    else:
        t_req = last.fac_supply_c
    bins, name, source, period = station_bins(req.station)
    y = year(bins, heat, t_req, approach, rise, eta, dew_point_c=dew,
             dew_margin_k=C("dew_margin_c"))
    return EconomizerYear(
        station=req.station, station_name=name, source=source, period=period,
        hours=round(y.hours, 1), mode=req.mode, t_req_c=round(t_req, 2),
        heat_kw=round(heat, 2), approach_k=round(approach, 2),
        rise_k=round(rise, 2), eta_c=eta,
        chiller_off_h=round(y.chiller_off_h, 1), trim_h=round(y.trim_h, 1),
        full_chiller_h=round(y.full_chiller_h, 1),
        chiller_mwh=round(y.chiller_mwh, 2), dew_risk_h=round(y.dew_risk_h, 1),
        dew_point_c=round(dew, 2),
        warmest_bin_c=max(b.t_c for b in bins if b.hours > 0),
        curve=[EconomizerPoint(t_req_c=t, chiller_off_h=round(h, 1),
                               chiller_mwh=round(m, 2))
               for t, h, m in curve(bins, heat, approach, rise, eta)],
    )
