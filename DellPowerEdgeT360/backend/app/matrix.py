"""The T360's thermal restrictions as a ``twinkit.restrictions.Matrix``.

Transcribed from the Dell PowerEdge T360 Technical Guide, Rev. A03, April
2024 (mirrored copy, read 2026-12-11): Tables 38 to 40 for the ASHRAE classes,
Table 46 for heat sink and fan, and the "Thermal air restrictions" list under
it. Under A3 and A4 the guide also limits altitude to 950 m and requires
redundant supplies; those two are notes on the cells, not logic.

Table 46 prints "HSK/FAN type", so "HPR/STD" for a 95 W processor is a
high-performance heat sink with the standard system fan.

Pure data.
"""

from __future__ import annotations

from twinkit.restrictions import NOT_SUPPORTED, STD, Cell, EnvClass, Matrix

SOURCE = "Dell PowerEdge T360 Technical Guide, Rev. A03, April 2024"

_A34 = "Thermal air restrictions (ASHRAE A3/A4)"
_CARD_NOTE = "HPR PCI fan and PCIe shroud required"
_A34_NOTE = "up to 950 m; redundant supplies required"

MATRIX = Matrix(
    product="PowerEdge T360",
    source=SOURCE,
    classes=(
        EnvClass("A2", 10, 35, 900, 300, "Table 38"),
        EnvClass("A3", 5, 40, 900, 175, "Table 39"),
        EnvClass("A4", 5, 45, 900, 125, "Table 40"),
    ),
    parts={
        "cpu-95w": {
            "A2": Cell("heatsink:HPR", "with the standard fan", "Table 46"),
            "A3": Cell("heatsink:HPR", _A34_NOTE, "Table 46"),
            "A4": Cell("heatsink:HPR", _A34_NOTE, "Table 46"),
        },
        "cpu-65w": {
            "A2": Cell(STD, "", "Table 46"),
            "A3": Cell(STD, _A34_NOTE, "Table 46"),
            "A4": Cell(STD, _A34_NOTE, "Table 46"),
        },
        "gpu-a2": {
            "A2": Cell("fan:HPR PCI", _CARD_NOTE, "Table 46 note"),
            "A3": Cell(NOT_SUPPORTED, "A2 GPU is not supported", _A34),
            "A4": Cell(NOT_SUPPORTED, "A2 GPU is not supported", _A34),
        },
    },
    ceilings={},
    fan_tiers=("STD", "HPR PCI"),
)
