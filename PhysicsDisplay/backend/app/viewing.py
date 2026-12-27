"""Where you sit and what the panel's edge looks like (DCI-312). Pure module.

Two things live here and they are kept apart on purpose.

**Geometry, which is exact.** A screen of width ``W`` bent to a radius ``R``
is an arc. A point at arc length ``s`` from the centre sits at an angle
``θ = s / R`` round that arc, and its surface normal points at the centre of
curvature. For an eye on the axis at distance ``d`` from the screen's centre
the angle between that normal and the line to the eye is

    tan φ = k sin θ / (1 − k cos θ),      k = 1 − d / R

which is 0 everywhere at ``d = R`` (the eye is at the centre of curvature)
and tends to the flat panel's ``tan φ = s / d`` as ``R`` grows. Derivation:
the point is at ``(R sin θ, R(1 − cos θ))``, the eye at ``(0, d)``, the unit
normal is ``(−sin θ, cos θ)``; the cross and dot products of the normal with
the line to the eye are ``(R − d) sin θ`` and ``R − (R − d) cos θ``.

**Contrast against angle, which is an estimate.** ``CR(φ) = CR0 / (1 +
(φ / φh)²)``: the native contrast on axis, half of it at ``φh``. It is a
fit with one free number, not a measurement, and a real panel is not the
same along every direction.

Every function takes plain numbers (lengths in millimetres, angles in
degrees) or dimensionless ratios of them, so the engine's units check can
hand it quantities: only ratios reach the trigonometry.
"""

from __future__ import annotations

import math

#: Seats the geometry table lists, cm (the spec's five, and the radius).
TABLE_SEATS_CM: tuple[float, ...] = (50.0, 60.0, 70.0, 80.0, 100.0, 180.0)
#: Seats the contrast profiles are served for, cm: 30 to 200 in steps of 5.
PROFILE_SEATS_CM: tuple[float, ...] = tuple(float(s) for s in range(30, 201, 5))
#: Columns across the width in a served profile.
PROFILE_COLUMNS = 41


def flat_angle(offset_mm, seat_mm):
    """Angle off the normal, degrees, at ``offset_mm`` from the centre of a
    flat panel seen from ``seat_mm`` in front of its centre."""
    return math.degrees(math.atan(abs(offset_mm / seat_mm)))


def curved_angle(arc_mm, radius_mm, seat_mm):
    """The same on a panel bent to ``radius_mm``, ``arc_mm`` along the
    surface from its centre."""
    theta = arc_mm / radius_mm
    k = 1.0 - seat_mm / radius_mm
    return math.degrees(math.atan(abs(
        k * math.sin(theta) / (1.0 - k * math.cos(theta)))))


def edge_angle(width_mm, radius_mm, seat_mm):
    """Angle off the normal at the screen's left or right edge, degrees.
    ``radius_mm`` of ``None`` means a flat panel."""
    if radius_mm is None:
        return flat_angle(width_mm / 2.0, seat_mm)
    return curved_angle(width_mm / 2.0, radius_mm, seat_mm)


def half_angle(width_mm, radius_mm):
    """Half the angle the arc subtends at its centre of curvature, degrees."""
    return math.degrees(width_mm / 2.0 / radius_mm)


def sagitta(width_mm, radius_mm):
    """How far the edges stand forward of the centre, in ``radius_mm``'s unit."""
    return radius_mm * (1.0 - math.cos(width_mm / 2.0 / radius_mm))


def contrast(phi_deg, cr0, phi_h):
    """Contrast at ``phi_deg`` off the normal: ``cr0`` on axis, half at
    ``phi_h`` degrees. An estimate."""
    return cr0 / (1.0 + (phi_deg / phi_h) ** 2)


def threshold_angle(cr0, phi_h, threshold):
    """The angle, degrees, at which :func:`contrast` has fallen to
    ``threshold``; ``None`` if the panel never reaches it on axis."""
    ratio = cr0 / threshold
    if ratio < 1.0:
        return None
    return phi_h * math.sqrt(ratio - 1.0)


def share_above(width_mm, radius_mm, seat_mm, cr0, phi_h, threshold):
    """Share of the screen's width, 0 to 1, where the contrast is at least
    ``threshold``.

    The angle grows from the centre outward on a flat panel, and on a curved
    one wherever the eye is farther from the screen than about a twentieth
    of the radius, so the share is the reach of the threshold angle over the
    half-width. On the curve that reach solves ``sin(θ ± φ) = sin φ / |k|``
    (plus inside the centre of curvature, minus beyond it); no solution
    means the whole arc is inside the threshold.
    """
    limit = threshold_angle(cr0, phi_h, threshold)
    if limit is None:
        return 0.0
    if limit >= 90.0:
        return 1.0
    phi = math.radians(limit)
    half = width_mm / 2.0
    if radius_mm is None:
        return min(1.0, math.tan(phi) * (seat_mm / half))
    k = 1.0 - seat_mm / radius_mm
    if abs(k) <= math.sin(phi):
        return 1.0
    reach = math.asin(math.sin(phi) / abs(k))
    theta = reach - phi if k > 0 else reach + phi
    return min(1.0, theta / (half / radius_mm))


def contrast_profile(width_mm, radius_mm, seat_mm, cr0, phi_h,
                     columns=PROFILE_COLUMNS):
    """Contrast at ``columns`` evenly spaced points from the left edge to the
    right edge, each rounded to 1:1."""
    out = []
    for i in range(columns):
        offset = width_mm * (i / (columns - 1) - 0.5)
        phi = (flat_angle(offset, seat_mm) if radius_mm is None
               else curved_angle(offset, radius_mm, seat_mm))
        out.append(round(contrast(phi, cr0, phi_h)))
    return out


def seat_row(seat_cm, width_mm, height_mm, radius_mm, cr0, phi_h,
             other_cr0, other_phi_h, threshold):
    """One seat: the edge angle flat and curved, the top edge's angle (the
    curve does nothing vertically), and the edge contrast of this panel and
    of the comparison panel, each flat and curved."""
    seat_mm = seat_cm * 10.0
    flat = edge_angle(width_mm, None, seat_mm)
    curved = edge_angle(width_mm, radius_mm, seat_mm)
    return {
        "seatCm": seat_cm,
        "flatAngleDeg": round(flat, 2),
        "curvedAngleDeg": round(curved, 2),
        "verticalAngleDeg": round(flat_angle(height_mm / 2.0, seat_mm), 2),
        "flatContrast": round(contrast(flat, cr0, phi_h)),
        "curvedContrast": round(contrast(curved, cr0, phi_h)),
        "otherFlatContrast": round(contrast(flat, other_cr0, other_phi_h)),
        "otherCurvedContrast": round(contrast(curved, other_cr0, other_phi_h)),
        "flatShare": round(share_above(width_mm, None, seat_mm, cr0, phi_h,
                                       threshold), 4),
        "curvedShare": round(share_above(width_mm, radius_mm, seat_mm, cr0,
                                         phi_h, threshold), 4),
    }
