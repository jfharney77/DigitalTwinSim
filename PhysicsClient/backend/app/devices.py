"""The device sheets ``GET /api/devices`` serves (DCI-317, DCI-292, DCI-287, and
DCI-305, DCI-282, DCI-297).

Pure. One row per product; the sheet itself lives in the product's module.
"""

from __future__ import annotations

from . import chargecurve, d16p, gan100, pmp14, pv14, pw7t1
from .sheets import Sheet, as_payload

SHEETS: dict[str, Sheet] = {
    s.id: s for s in (
        d16p.SHEET, pmp14.SHEET, pv14.SHEET,
        chargecurve.SHEET, gan100.SHEET, pw7t1.SHEET,
    )
}


def payload() -> dict[str, object]:
    return {"devices": [as_payload(s) for s in SHEETS.values()]}


def sheet_for_preset(preset_id: str) -> Sheet | None:
    for s in SHEETS.values():
        if preset_id in s.preset_ids:
            return s
    return None
