"""Sound power to sound pressure: distance and the room (DCI-120). Pure.

Sound power (Lw) is what a machine radiates in total. Sound pressure (Lp) is
what arrives at one place, and depends on how far away that place is and on
how much of the sound the room's surfaces hand back. Two textbook formulas
connect them, both in decibels, with Lw in dB (ten times the figure in bels).

Free field, source with directivity factor Q, distance r in metres::

    Lp = Lw + 10 log10( Q / (4 pi r^2) )

In a room with total surface S (m^2) and mean absorption coefficient a, the
room constant is ``R = S a / (1 - a)`` (m^2 sabin) and::

    Lp = Lw + 10 log10( Q / (4 pi r^2) + 4 / R )

The first term in the bracket is the direct sound, the second the reverberant
field, which this model takes to be the same everywhere in the room (a
diffuse field). They are equal at the critical distance
``r_c = sqrt(Q R / (16 pi))``.

Q = 2 is geometry: a source on a hard floor radiates into a half space, so
its power crosses a hemisphere of area 2 pi r^2 and not a sphere of 4 pi r^2.

Source for the room equation and the room constant, opened 2026-12-10: The
Engineering ToolBox, "Propagation of Sound Indoors - the Room Constant",
which prints ``Lp = LN + 10 log(D / (4 pi r^2) + 4 / R)`` and
``R = A / (1 - am)`` with A the room's total absorption in m^2 sabin (A is
``S a`` here). It is a reference page, not an acoustics textbook; no textbook
was opened for this module.

This module is a copy-able unit: it imports only ``math`` and knows nothing
about the T560.
"""

from __future__ import annotations

from math import log10, pi, sqrt

#: Where the room equation and the room constant were read (see above).
ROOM_EQUATION_URL = "https://www.engineeringtoolbox.com/sound-propagation-indoor-d_72.html"
#: Absorption coefficients of common finishes, opened 2026-12-10.
ABSORPTION_URL = "https://www.engineeringtoolbox.com/accoustic-sound-absorption-d_68.html"

#: Directivity factor of a source standing on a reflecting floor (geometry).
Q_ON_FLOOR = 2.0


def direct_term(r_m: float, q: float = Q_ON_FLOOR) -> float:
    """The direct sound's share, per m^2: Q / (4 pi r^2)."""
    if r_m <= 0:
        raise ValueError("distance must be positive")
    return q / (4 * pi * r_m * r_m)


def room_constant(s_m2: float, alpha: float) -> float:
    """Sabine's room constant R = S a / (1 - a), in m^2 sabin."""
    if not 0 < alpha < 1:
        raise ValueError("mean absorption must lie strictly between 0 and 1")
    return s_m2 * alpha / (1 - alpha)


def reverberant_term(s_m2: float, alpha: float) -> float:
    """The reverberant field's share, per m^2: 4 / R."""
    return 4 / room_constant(s_m2, alpha)


def lp_free(lw_db: float, r_m: float, q: float = Q_ON_FLOOR) -> float:
    """Sound pressure level at ``r_m`` with nothing reflecting but the floor."""
    return lw_db + 10 * log10(direct_term(r_m, q))


def lp_reverberant(lw_db: float, s_m2: float, alpha: float) -> float:
    """The level of the reverberant field alone; it has no distance in it."""
    return lw_db + 10 * log10(reverberant_term(s_m2, alpha))


def lp_room(lw_db: float, r_m: float, s_m2: float, alpha: float, q: float = Q_ON_FLOOR) -> float:
    """Sound pressure level at ``r_m`` in a room: direct plus reverberant."""
    return lw_db + 10 * log10(direct_term(r_m, q) + reverberant_term(s_m2, alpha))


def critical_distance(s_m2: float, alpha: float, q: float = Q_ON_FLOOR) -> float:
    """Where the direct and reverberant parts are equal, in metres."""
    return sqrt(q * room_constant(s_m2, alpha) / (16 * pi))


def energy_sum(levels_db: list[float]) -> float:
    """Several sources heard together: their energies add, not their decibels."""
    if not levels_db:
        raise ValueError("no levels to sum")
    return 10 * log10(sum(10 ** (level / 10) for level in levels_db))


def box_surface(length_m: float, width_m: float, height_m: float) -> float:
    """Total surface of a rectangular room: floor, ceiling and four walls."""
    return 2 * (length_m * width_m + length_m * height_m + width_m * height_m)
