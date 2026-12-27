"""Contrast in a lit room (DCI-397). Pure module: arithmetic only.

A monitor's contrast ratio is white over black with the room dark. A lit room
adds the same reflected luminance to both:

    L_r   = R × E × (1/π)                 reflected luminance, cd/m²
    C_seen = (L_w + L_r) / (L_w / C + L_r)

``L_w`` is the white luminance (cd/m²), ``C`` the native contrast, ``E`` the
room's illuminance on the screen (lux) and ``R`` the screen's diffuse
reflectance. The 1/π is the Lambertian relation between illuminance and the
luminance of a perfectly diffusing surface. It covers scattered room light
only: the mirror-like image of a lamp or a window (specular glare) is not in
it.

Every function takes plain numbers and returns plain numbers; the engine
supplies the constants. ``NITS_PER_LUX`` is passed as an argument where the
engine carries units, so the same code runs in the units check.
"""

from __future__ import annotations

import math

#: Reflected luminance of a perfect diffuser, cd/m² per lux: 1/π.
NITS_PER_LUX = 1.0 / math.pi

#: The rooms the table lists, lux. The half-way point is computed, not listed.
TABLE_LUX: tuple[float, ...] = (0.0, 10.0, 300.0, 500.0)


def reflected_nits(lux, reflectance, nits_per_lux=NITS_PER_LUX):
    """Luminance the room adds to every pixel, cd/m²."""
    return reflectance * lux * nits_per_lux


def seen_contrast(white_nits, native_contrast, reflected):
    """White over black once ``reflected`` cd/m² is added to both.

    With nothing reflected the answer is the native contrast whatever the
    brightness; with no light from the panel and some from the room it is 1.
    """
    if not reflected > 0:
        return native_contrast
    return (white_nits + reflected) / (white_nits / native_contrast + reflected)


def ambient_contrast(white_nits, native_contrast, lux, reflectance,
                     nits_per_lux=NITS_PER_LUX):
    """The contrast the viewer sees at ``lux`` in the room."""
    return seen_contrast(white_nits, native_contrast,
                         reflected_nits(lux, reflectance, nits_per_lux))


def advantage(white_nits, native_contrast, other_contrast, lux, reflectance):
    """How many times the contrast of a panel with ``other_contrast`` this
    panel shows in the same room. It is ``native / other`` in the dark and
    tends to 1 as the room brightens."""
    return (ambient_contrast(white_nits, native_contrast, lux, reflectance)
            / ambient_contrast(white_nits, other_contrast, lux, reflectance))


def half_advantage_lux(white_nits, native_contrast, reflectance):
    """Room light at which the panel's advantage over a lower-contrast panel
    has fallen half-way from its dark-room value to 1.

    That is where the reflected luminance equals this panel's own black,
    ``L_w / C``, whatever the other panel's contrast is: setting
    (b₀ + L) / (b + L) = (b₀ + b) / 2b gives L = b.
    """
    return white_nits / native_contrast / (reflectance * NITS_PER_LUX)


def contrast_row(white_nits, native_contrast, other_contrast, lux,
                 reflectance, low, high):
    """One room: this panel, the other panel, the advantage, and this panel
    across the reflectance band (``low`` reflects less, so shows more)."""
    seen = ambient_contrast(white_nits, native_contrast, lux, reflectance)
    other = ambient_contrast(white_nits, other_contrast, lux, reflectance)
    return {
        "lux": round(lux, 1),
        "reflectedNits": round(reflected_nits(lux, reflectance), 4),
        "blackNits": round(white_nits / native_contrast
                           + reflected_nits(lux, reflectance), 4),
        "contrast": round(seen, 1),
        "ordinary": round(other, 1),
        "advantage": round(seen / other, 3),
        "contrastLowReflectance": round(
            ambient_contrast(white_nits, native_contrast, lux, low), 1),
        "contrastHighReflectance": round(
            ambient_contrast(white_nits, native_contrast, lux, high), 1),
    }


def contrast_table(white_nits, native_contrast, other_contrast, reflectance,
                   low, high, rooms=TABLE_LUX):
    """The listed rooms plus the half-way point, in order of room light."""
    half = half_advantage_lux(white_nits, native_contrast, reflectance)
    return [contrast_row(white_nits, native_contrast, other_contrast, lux,
                         reflectance, low, high)
            for lux in sorted(set(rooms) | {half})]


def contrast_curve(white_nits, native_contrast, other_contrast, reflectance,
                   low, high, max_lux=1000, step=10):
    """The same row every ``step`` lux from 0 to ``max_lux``, for the chart."""
    return [contrast_row(white_nits, native_contrast, other_contrast,
                         float(lux), reflectance, low, high)
            for lux in range(0, max_lux + 1, step)]
