"""The panel as one seated person sees it (TI-026).

The regions have equal pixels; from a desk chair they do not look equal. This
module takes the panel's width, its curve radius and the viewing distance and
returns, for any column, where it sits and how large a character drawn there
looks compared with the same character at the centre.

Geometry, in the horizontal plane through the eye and the eye-level row, in
millimetres. The panel's centre is at (0, 0) and the eye at (0, distance),
facing it. A column ``s`` millimetres along the surface from the centre is at
``(R sin(s/R), R (1 - cos(s/R)))`` on a panel of radius R, or ``(s, 0)`` on a
flat one. Then

* azimuth: the angle between the line to the column and the centre line;
* incidence: the angle between that line and the panel's normal there;
* apparent width / centre = distance x cos(incidence) / range;
* apparent height / centre = distance / range.

The figures are for a head facing the centre. Turning the head removes some of
the azimuth and none of the extra range. The contrast an IPS panel loses off
angle is not modelled, and no legibility threshold is claimed: no ergonomics
standard was read.

Pure: no FastAPI, no IO, no clock.
"""

from __future__ import annotations

import math

from .engine import LAYOUTS, PANEL_PPI, split
from .leveling import L
from .monitors import MONITORS, U3225QE, U5226KW

#: The seat the slider starts at. An estimate, not a measurement.
DEFAULT_DISTANCE_MM = 750
MIN_DISTANCE_MM = 500
MAX_DISTANCE_MM = 1200
#: The slider's stops.
DISTANCE_STEP_MM = 50

#: Curve radius, mm; None is flat. 4200R is Dell's figure for the U5226KW. No
#: source read gives a curve for the U3225QE, so the twin draws it flat (an
#: assumption, and labelled as one).
RADIUS_MM: dict[str, float | None] = {U5226KW.id: 4200.0, U3225QE.id: None}

#: Visible width along the surface, mm. The U5226KW's is its pixel count at
#: Dell's 129 ppi; the U3225QE's is the active area in Dell's user's guide
#: (ManualsLib copy, p. 15, read 2026-12-12).
WIDTH_MM: dict[str, float] = {
    U5226KW.id: U5226KW.width_px / PANEL_PPI * 25.4,
    U3225QE.id: 697.31,
}

_SAMPLES = 512  # columns averaged across one region

_NAMES = {
    "1x1": ("whole panel",),
    "2x1": ("left half", "right half"),
    "2x2": ("top left", "top right", "bottom left", "bottom right"),
}


def point(s_mm: float, radius_mm: float | None) -> tuple[float, float]:
    """(across, towards the viewer) of the column ``s_mm`` along the surface."""
    if radius_mm is None:
        return (s_mm, 0.0)
    a = s_mm / radius_mm
    # 2R sin^2(a/2) is R (1 - cos a) without the cancellation at a large R.
    return (radius_mm * math.sin(a), 2.0 * radius_mm * math.sin(a / 2.0) ** 2)


def column(s_mm: float, distance_mm: float, radius_mm: float | None) -> dict[str, float]:
    """One column as the eye sees it. ``s_mm`` is signed, from the centre."""
    if distance_mm <= 0:
        raise ValueError("the viewing distance must be positive")
    if radius_mm is not None and radius_mm <= 0:
        raise ValueError("a curve radius must be positive; use None for flat")
    x, z = point(s_mm, radius_mm)
    dx, dz = -x, distance_mm - z  # column to eye
    rng = math.hypot(dx, dz)
    a = 0.0 if radius_mm is None else s_mm / radius_mm
    normal = (-math.sin(a), math.cos(a))
    # atan2 of cross and dot keeps small angles exact where acos would not.
    dot = dx * normal[0] + dz * normal[1]
    cross = dx * normal[1] - dz * normal[0]
    cos_i = dot / rng
    return {
        "x_mm": x,
        "z_mm": z,
        "azimuth_deg": math.degrees(math.atan2(x, dz)),
        "range_mm": rng,
        "incidence_deg": math.degrees(math.atan2(abs(cross), dot)),
        "width_ratio": distance_mm * cos_i / rng,
        "height_ratio": distance_mm / rng,
    }


def _rounded(c: dict[str, float]) -> dict[str, float]:
    return {
        "x_mm": round(c["x_mm"], 1),
        "z_mm": round(c["z_mm"], 1),
        "azimuth_deg": round(c["azimuth_deg"], 2),
        "range_mm": round(c["range_mm"], 1),
        "incidence_deg": round(c["incidence_deg"], 2),
        "width_ratio": round(c["width_ratio"], 4),
        "height_ratio": round(c["height_ratio"], 4),
    }


def _region(x_px: int, w_px: int, monitor_px: int, width_mm: float,
            distance_mm: float, radius_mm: float | None) -> dict:
    per_px = width_mm / monitor_px
    s0 = x_px * per_px - width_mm / 2.0
    s1 = s0 + w_px * per_px
    step = (s1 - s0) / _SAMPLES
    cols = [column(s0 + (i + 0.5) * step, distance_mm, radius_mm) for i in range(_SAMPLES)]
    # Size falls steadily away from the centre for every seat nearer than the
    # radius, so the worst column is one of the two edges.
    left, right = column(s0, distance_mm, radius_mm), column(s1, distance_mm, radius_mm)
    worst = min((left, right), key=lambda c: c["width_ratio"])
    return {
        "first_column_px": x_px,
        "last_column_px": x_px + w_px - 1,
        "mean_width_ratio": round(sum(c["width_ratio"] for c in cols) / _SAMPLES, 4),
        "mean_height_ratio": round(sum(c["height_ratio"] for c in cols) / _SAMPLES, 4),
        "worst_width_ratio": round(worst["width_ratio"], 4),
        "worst_height_ratio": round(worst["height_ratio"], 4),
        "from_x_mm": round(left["x_mm"], 1),
        "from_z_mm": round(left["z_mm"], 1),
        "to_x_mm": round(right["x_mm"], 1),
        "to_z_mm": round(right["z_mm"], 1),
    }


def screen(monitor_id: str, distance_mm: float, radius_mm: float | None) -> dict:
    """One panel shape seen from one seat: the edge, the field and every
    region of every layout the monitor uses."""
    m = MONITORS[monitor_id]
    width = WIDTH_MM[monitor_id]
    edge = column(width / 2.0, distance_mm, radius_mm)
    layouts = []
    for layout, (cols, rows) in LAYOUTS.items():
        # The 32-inch desk never cuts four ways.
        if cols == 0 or (rows > 1 and m is U3225QE):
            continue
        rects = split(cols, rows, m.width_px, m.height_px)
        layouts.append({
            "layout": layout,
            "regions": [
                {"label": name, **_region(x, w, m.width_px, width, distance_mm, radius_mm)}
                for name, (x, _y, w, _h) in zip(_NAMES[layout], rects)
            ],
        })
    return {
        "radius_mm": radius_mm,
        "field_deg": round(2.0 * edge["azimuth_deg"], 2),
        "edge": _rounded(edge),
        "outline": [
            [round(v, 1) for v in point(width * (i / 48.0 - 0.5), radius_mm)] for i in range(49)
        ],
        "layouts": layouts,
    }


def seat(monitor_id: str, distance_mm: float) -> dict:
    radius = RADIUS_MM[monitor_id]
    return {
        "distance_mm": distance_mm,
        "screen": screen(monitor_id, distance_mm, radius),
        # The same width pressed flat; None where the panel is drawn flat already.
        "flat": None if radius is None else screen(monitor_id, distance_mm, None),
    }


def slider_distances() -> range:
    return range(MIN_DISTANCE_MM, MAX_DISTANCE_MM + 1, DISTANCE_STEP_MM)


# --- prose --------------------------------------------------------------------

_INTRO = L(
    standard=(
        "The regions have equal pixels, not equal size to the eye. A column "
        "towards the side is farther away and seen at a slant, so the same "
        "character there covers a smaller angle than at the centre."
    ),
    novice=(
        "Each computer gets the same number of dots, but that does not make "
        "the pieces look the same from your chair. The sides of the screen "
        "are farther from your eyes than the middle, and you see them at a "
        "slant, so a letter near the side looks narrower and a little "
        "shorter than the same letter in the middle."
    ),
    technical=(
        "Equal pixels, unequal subtense: width scales as D cos(i) / r and "
        "height as D / r, relative to the centre column."
    ),
)

_ASSUMPTION = L(
    standard=(
        "The 750 mm seat is an estimate. The figures are for a head facing "
        "the centre, along the row at eye level. Turning your head removes "
        "some of the angle but none of the extra distance. The contrast an "
        "IPS panel loses at an angle is not modelled."
    ),
    novice=(
        "750 mm, about an arm's length, is our guess at where you sit. The "
        "numbers assume you look straight at the middle. If you turn your "
        "head to a side you face it more squarely, but it is still farther "
        "away. We also leave out how colours and contrast fade when a screen "
        "is seen from the side."
    ),
    technical=(
        "Estimate: D = 750 mm. Head fixed on centre, eye-level row, "
        "horizontal plane only; IPS off-axis contrast not modelled."
    ),
)

_SHAPE = {
    U5226KW.id: L(
        standard=(
            "Dell gives the curve as 4200R, the radius of a circle 4.2 m "
            "across the room. It would face you squarely only from that far "
            "away, so at a desk it buys little over a flat panel of the same "
            "width. The flat button shows the difference."
        ),
        novice=(
            "The screen is bent, but only gently: it is part of a circle 4.2 "
            "metres in radius. You would have to sit 4.2 metres back for every "
            "part of it to face you head on. From a desk chair the bend helps "
            "a little. Press the flat button to see how little."
        ),
        technical=(
            "4200R (Dell): zero incidence everywhere only at D = 4200 mm. "
            "Width along the arc is 6144 px at 129 ppi."
        ),
    ),
    U3225QE.id: L(
        standard=(
            "This monitor is drawn flat. That is an assumption: no source "
            "read for this twin states a curve for it. The width, 697.31 mm, "
            "is the active area in Dell's user's guide."
        ),
        novice=(
            "We draw this smaller screen as flat. We did not find a page "
            "saying whether it is bent, so treat that as our assumption. Its "
            "width, about 70 cm, comes from Dell's user guide."
        ),
        technical=(
            "Flat (assumed; no curve stated in any source read). Active width "
            "697.31 mm per Dell's user's guide, p. 15."
        ),
    ),
}


def viewing(monitor_id: str, distance_mm: float = DEFAULT_DISTANCE_MM) -> dict:
    """The whole answer: the asked-for seat, plus every slider stop so a
    static copy of the twin can move the seat without a server."""
    return {
        "monitor": monitor_id,
        "default_distance_mm": DEFAULT_DISTANCE_MM,
        "width_mm": round(WIDTH_MM[monitor_id], 2),
        "radius_is_assumed": monitor_id == U3225QE.id,
        "intro": _INTRO,
        "shape_note": _SHAPE[monitor_id],
        "assumption": _ASSUMPTION,
        "seat": seat(monitor_id, distance_mm),
        "seats": [seat(monitor_id, d) for d in slider_distances()],
    }
