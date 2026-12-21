"""Charging in pack-relative rates (DCI-305): the sheet for the two presets
that put one 68 Wh pack on the simulator's fixed 90 W rule and on the shared
curve in ``twinkit/charge.py``.

Pure. The curve's two Dell figures are quoted from the DellAlienware twin's
citation of Dell KB 000123069, which could not be re-read on 2026-12-19
(HTTP 403); ``twinkit.charge.MODES`` carries that label.
"""

from __future__ import annotations

from twinkit import charge

from .constants import value as C
from .sheets import Fact, Sheet

PACKS_WH = (45, 54, 68, 72, 90, 96, 97)
AMPLE_W = 1000.0


def _mode_fact(name: str) -> Fact:
    m = charge.MODES[name]
    return Fact(m.cc_c_rate, "C", ("estimate: " if m.estimated and not m.source.startswith("estimate") else "")
                + ("quoted, not re-read: " if not m.estimated else "") + m.source, m.estimated)


FACTS: dict[str, Fact] = {
    "express_rate": _mode_fact("express"),
    "boost_rate": _mode_fact("boost"),
    "standard_rate": _mode_fact("standard"),
    "knee_pct": Fact(charge.MODES["express"].knee_pct, "%", "estimate: where the constant rate hands over to the taper", True),
    "termination_share": Fact(charge.Pack(1).termination_frac, "of the constant rate", "estimate: 3 to 5 % is the usual end-of-charge current", True),
    "fixed_rule_w": Fact(C("charge_rate_max_w"), "W", "estimate: the simulator's older rule, the same watts into any pack", True),
}

NOT_PUBLISHED = [
    "Dell's wording for ExpressCharge and ExpressCharge Boost could not be re-read on 2026-12-19: dell.com/support returned HTTP 403.",
    "Which Dell packs support Boost. The curve is offered for any pack; a product row should name only the modes its page lists.",
    "The pack's temperature. This simulator does not model it, so the curve's 0 to 45 °C window never acts here.",
]

NOTES = [
    "Dell gives both times with the computer off and as typical. With the machine running, the adapter's surplus caps the rate first, as it always has here.",
    "Only the two presets on this sheet use the curve. Every other laptop in the simulator still charges at the fixed 90 W with a linear taper, so their traces are unchanged; moving them is a decision for the owner.",
    "The taper is a straight line in charge level from the full rate at 80 % to 5 % of it at 100 %, which is an exponential fall in time and ends about 47 minutes after the knee. The older taper falls to zero and never finishes.",
]


def pack_table() -> list[dict[str, object]]:
    rows = []
    fixed = C("charge_rate_max_w")
    for wh in PACKS_WH:
        pack = charge.Pack(float(wh))
        rows.append({
            "wh": wh,
            "fixedCRate": round(charge.c_rate_at(wh, fixed), 2),
            "fixedTo80Min": round(charge.fixed_watt_minutes(wh, fixed), 1),
            "expressW": round(charge.requested_power_w(pack, 0.0, charge.MODES["express"]), 1),
            "expressTo80Min": round(charge.time_to_pct(pack, 0, 80, charge.MODES["express"], AMPLE_W), 1),
            "boostTo35Min": round(charge.time_to_pct(pack, 0, 35, charge.MODES["boost"], AMPLE_W), 1),
        })
    return rows


def mode_table() -> list[dict[str, object]]:
    pack = charge.Pack(68.0)
    return [
        {
            "mode": m.name, "ccCRate": m.cc_c_rate, "kneePct": m.knee_pct,
            "to80Min": round(charge.time_to_pct(pack, 0, 80, m, AMPLE_W), 1),
            "to100Min": round(charge.time_to_pct(pack, 0, 100, m, AMPLE_W), 1),
            "estimated": m.estimated,
        }
        for m in charge.MODES.values()
    ]


SHEET = Sheet(
    id="charge-curve",
    name="Charging in pack-relative rates",
    model="twinkit/charge.py",
    lesson="Dell states a charge mode as a time to a level, so the watts must follow the pack: 90 W fills a 68 Wh pack to 80 % in 36 minutes, and the stated hour is 54 W.",
    preset_ids=("charge-express-68wh", "charge-fixed-68wh"),
    scenario_id="an-hour-to-eighty",
    facts=FACTS,
    not_published=NOT_PUBLISHED,
    notes=NOTES,
    tables={
        "chargePacks": pack_table(),
        "chargeModes": mode_table(),
        "chargeTaperTauMin": round(charge.cv_tau_min(charge.Pack(68.0), charge.MODES["express"]), 1),
    },
)
