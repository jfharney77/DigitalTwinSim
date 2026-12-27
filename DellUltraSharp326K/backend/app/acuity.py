"""Resolution as an angle: what one pixel subtends at the eye (DCI-272).

For a flat panel seen square-on, a pixel of pitch ``p`` at distance ``D``
subtends::

    theta = 2 * atan(p / 2D)          # radians; about p / D

    arcmin_per_pixel  = theta in degrees * 60
    pixels_per_degree = 1 / (theta in degrees)
    vanish distance   = p / tan(1 arc minute)

The reference line is one arc minute a pixel, 60 pixels per degree, the usual
statement of 20/20 acuity (Wikipedia, "Visual acuity", read 2026-12-19). It is
a convention, not a verdict: eyes differ, contrast matters, and text rendering
gains from density past it.

Pure arithmetic: ``math`` and ``dataclasses`` only.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

#: The reference angle: one arc minute, in radians.
ONE_ARCMIN_RAD = math.radians(1 / 60)
#: The same line as a density.
REFERENCE_PPD = 60.0
MM_PER_INCH = 25.4


def angle_rad(pitch_mm: float, distance_mm: float) -> float:
    """The angle one pixel subtends at the eye."""
    if pitch_mm <= 0 or distance_mm <= 0:
        raise ValueError("pitch and distance must be positive")
    return 2 * math.atan(pitch_mm / (2 * distance_mm))


def arcmin_per_pixel(pitch_mm: float, distance_mm: float) -> float:
    return math.degrees(angle_rad(pitch_mm, distance_mm)) * 60


def pixels_per_degree(pitch_mm: float, distance_mm: float) -> float:
    return 1 / math.degrees(angle_rad(pitch_mm, distance_mm))


def vanish_distance_mm(pitch_mm: float) -> float:
    """Where a pixel subtends exactly one arc minute. Nearer than this a
    20/20 eye can separate neighbouring pixels; farther, it cannot."""
    return pitch_mm / math.tan(ONE_ARCMIN_RAD)


def resolvable(pitch_mm: float, distance_mm: float) -> bool:
    """True while one pixel is wider than one arc minute."""
    return arcmin_per_pixel(pitch_mm, distance_mm) > 1.0


@dataclass(frozen=True)
class Panel:
    id: str
    label: str
    model: str
    width_px: int
    height_px: int
    #: Dell's printed pixel pitch, mm.
    pitch_mm: float
    #: Dell's printed pixels per inch.
    ppi: int

    @property
    def megapixels(self) -> float:
        return self.width_px * self.height_px / 1e6
