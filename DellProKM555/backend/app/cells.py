"""The throwaway cells in the Dell Pro 5 Silent Compact Keyboard and Mouse
(KM555), as plain data.

Pure: no FastAPI, no IO, no clock, no randomness.

Whose numbers these are. Dell's US product page (``PRODUCT_PAGE``, read on
``READ_ON``) lists "2 x AAA Batteries for Keyboard" and "1 x AA for Mouse"
in the box. That is all it says about them: it gives no chemistry, no
capacity and no voltage. So the cell *sizes and counts* are Dell's, and every
figure on a :class:`Cell` is the twin's estimate for an ordinary alkaline
cell drained at a low rate.

A primary cell's capacity is not one number. It depends on how fast the cell
is drained and on the voltage at which the device gives up. The figures here
are for drains of well under a milliamp down to 0.8 V a cell, which is the
favourable end; a device that stops at 1.1 V a cell gets less. Self-discharge
on the shelf (a few percent a year for alkaline) is not modelled.

Cells in series keep one cell's milliamp-hours and add their volts.
"""

from __future__ import annotations

from dataclasses import dataclass

PRODUCT_PAGE = "https://www.dell.com/en-us/shop/keyboardsmice/apd/dell-pro-5-silent-compact-keyboard-and-mouse-km555-english-us/05v5m/-"  # noqa: E501 (one literal, so the sources scan sees the whole address)
READ_ON = "2026-12-19"

#: Dell, package contents: "2 x AAA Batteries for Keyboard".
KEYBOARD_CELL_COUNT = 2
#: Dell, package contents: "1 x AA for Mouse".
MOUSE_CELL_COUNT = 1


@dataclass(frozen=True)
class Cell:
    """One primary cell. Every figure is the twin's estimate."""

    name: str
    capacity_mah: float
    v_nominal: float
    v_cutoff: float

    def __post_init__(self) -> None:
        if self.capacity_mah <= 0:
            raise ValueError("capacity must be positive")
        if not 0 < self.v_cutoff < self.v_nominal:
            raise ValueError("cut-off must sit between zero and the nominal voltage")


@dataclass(frozen=True)
class Pack:
    """``count`` identical cells in series."""

    cell: Cell
    count: int

    def __post_init__(self) -> None:
        if self.count < 1:
            raise ValueError("a pack needs at least one cell")

    @property
    def capacity_mah(self) -> float:
        """Series cells carry the same current, so the pack has one cell's
        milliamp-hours however many cells it has."""
        return self.cell.capacity_mah

    @property
    def v_nominal(self) -> float:
        return self.cell.v_nominal * self.count

    @property
    def v_cutoff(self) -> float:
        return self.cell.v_cutoff * self.count

    @property
    def wh(self) -> float:
        """Nominal watt-hours: an upper bound, since the voltage sags."""
        return self.capacity_mah * self.v_nominal / 1000.0


#: Alkaline AAA (LR03) at a low drain to 0.8 V. Estimate.
AAA = Cell(name="alkaline AAA (LR03)", capacity_mah=1100.0, v_nominal=1.5, v_cutoff=0.8)
#: Alkaline AA (LR6) at a low drain to 0.8 V. Estimate.
AA = Cell(name="alkaline AA (LR6)", capacity_mah=2500.0, v_nominal=1.5, v_cutoff=0.8)

KEYBOARD_PACK = Pack(cell=AAA, count=KEYBOARD_CELL_COUNT)
MOUSE_PACK = Pack(cell=AA, count=MOUSE_CELL_COUNT)
