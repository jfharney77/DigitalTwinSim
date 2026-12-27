"""Dell's R760xa thermal rules on the shared ``twinkit.restrictions.Matrix``.

Read on 2026-12-11 from the Installation and Service Manual's web pages
through a fetch tool that summarises them; the matrix page prints a table whose
columns did not survive that reading, so only what its footnotes and visible
cells state is carried: front GPUs of 350 W or less, the 8 x 2.5-inch front
cage, standard fans with the 2U high-performance heat sink, 35 degrees C.
"""

from __future__ import annotations

from twinkit.restrictions import (
    LIQUID,
    NOT_SUPPORTED,
    STD,
    Cell,
    EnvClass,
    Matrix,
)

SOURCE = "R760xa Installation and Service Manual, web edition, read 2026-12-11"

_ENV = "Environmental specifications"
_MATRIX = "Thermal restriction matrix"
_AIR = "Thermal air restrictions"
_CARDS = "Expansion card installation guidelines"

CLASSES = (
    EnvClass("A2", 10, 35, 900, 300, _ENV),
    EnvClass("A3", 5, 40, 900, 175, _ENV),
    EnvClass("A4", 5, 45, 900, 125, _ENV),
)


def _row(a2: str, a3: str, a4: str, table_a2: str = _MATRIX, note: str = "") -> dict[str, Cell]:
    return {
        "A2": Cell(a2, note, table_a2),
        "A3": Cell(a3, note, _AIR),
        "A4": Cell(a4, note, _AIR),
    }


PARTS: dict[str, dict[str, Cell]] = {
    "gpu-dw": _row(STD, NOT_SUPPORTED, NOT_SUPPORTED, note="only the A2 is supported above A2"),
    "gpu-a2-front": _row(STD, STD, STD, note="A2 in front slots"),
    "gpu-rear": _row(STD, NOT_SUPPORTED, NOT_SUPPORTED, _CARDS, "no GPU in a rear slot above A2"),
    "cpu-185": _row(STD, STD, STD),
    "cpu-225": _row(STD, STD, NOT_SUPPORTED, note="processors above 185 W stop at A3"),
    "cpu-330": _row(STD, NOT_SUPPORTED, NOT_SUPPORTED, note="processors above 225 W stop at A2"),
    "cpu-350-liquid": _row(LIQUID, NOT_SUPPORTED, NOT_SUPPORTED,
                           note="Xeon 8470Q and 6458Q need liquid cooling"),
    "dimm-std": _row(STD, STD, STD),
    "dimm-96-2dpc": _row(STD, NOT_SUPPORTED, NOT_SUPPORTED, note="no 96 GB or larger RDIMM above A2"),
    "dimm-96-1dpc": _row(STD, NOT_SUPPORTED, NOT_SUPPORTED, note="no 96 GB or larger RDIMM above A2"),
}

CEILINGS: dict[str, Cell] = {
    "dimm-96-2dpc": Cell("max:30", "96 GB, two per channel, GPU of 250 W or lower", _MATRIX),
    "dimm-96-1dpc": Cell("max:35", "96 GB, one per channel, GPU above 250 W", _MATRIX),
}

RESTRICTIONS = Matrix(
    product="PowerEdge R760xa",
    source=SOURCE,
    classes=CLASSES,
    parts=PARTS,
    ceilings=CEILINGS,
)
