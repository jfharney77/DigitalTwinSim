"""The flash panel's per-scenario read-out (DCI-023): the dials as the engine
resolved them, their ranges, the reference fill, the alert lines and write
amplification against fill. Pure: built from ``flash.py``, the constants and
the model's own field bounds, so the frontend holds none of these numbers.
"""

from __future__ import annotations

from .constants import value as C
from .engine import (
    default_pe_cycles,
    flash_overprovision,
    flash_pe_cycles,
    wa_at_used_pct,
)
from .flash import live_fraction, write_cost_factor
from .models import FlashCurvePoint, FlashReadout, FlashSettings, Scenario

#: The capacity alert ladder the engine fires, in ascending order.
ALERT_USED_PCT = [80, 90, 95]


def _bounds(field: str) -> tuple[float, float]:
    """The ge/le bounds declared on a ``FlashSettings`` field."""
    lo = hi = None
    for meta in FlashSettings.model_fields[field].metadata:
        lo = getattr(meta, "ge", lo)
        hi = getattr(meta, "le", hi)
    if lo is None or hi is None:
        raise ValueError(f"FlashSettings.{field} has no ge/le bounds")
    return float(lo), float(hi)


def flash_readout(scenario: Scenario) -> FlashReadout:
    op = flash_overprovision(scenario)
    pe = flash_pe_cycles(scenario)
    ref_pct = C("wa_reference_used_pct")
    wa_ref = wa_at_used_pct(ref_pct, op)
    curve = []
    for used in range(0, 101):
        wa = wa_at_used_pct(float(used), op)
        curve.append(FlashCurvePoint(
            used_pct=float(used),
            live_fraction=round(live_fraction(float(used), op), 4),
            write_amplification=round(wa, 4),
            write_cost_factor=round(write_cost_factor(wa, wa_ref), 4),
        ))
    op_lo, op_hi = _bounds("overprovision_pct")
    pe_lo, pe_hi = _bounds("pe_cycles")
    return FlashReadout(
        enabled=scenario.flash is not None,
        flash_pool=scenario.config.drive_class != "hdd",
        overprovision_pct=round(100.0 * op, 4),
        pe_cycles=int(pe),
        default_overprovision_pct=round(100.0 * C("flash_overprovision"), 4),
        default_pe_cycles=int(default_pe_cycles(scenario.config.drive_class)),
        overprovision_pct_range=[op_lo, op_hi],
        pe_cycles_range=[int(pe_lo), int(pe_hi)],
        reference_used_pct=ref_pct,
        wa_reference=round(wa_ref, 4),
        alert_used_pct=list(ALERT_USED_PCT),
        wa_log_thresholds=[C("wa_log_threshold_low"), C("wa_log_threshold_high")],
        curve=curve,
        estimated=["overprovisionPct", "peCycles"],
    )
