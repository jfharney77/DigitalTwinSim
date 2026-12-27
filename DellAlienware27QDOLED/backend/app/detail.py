"""The finest detail a moving picture can show. Pure arithmetic (DCI-352).

An OLED panel holds each frame for the whole refresh period. An eye that
follows a moving object keeps moving while the frame stands still, so the
object is smeared across the distance it travels in one frame: speed divided
by the refresh rate. The finest detail left is the larger of that smear and
one pixel.

    finest detail = max(pixel pitch, speed / refresh rate)

What this leaves out, on purpose: the pixel's own response time (0.03 ms grey
to grey on both monitors, by Dell; about 0.12 of a 4K pixel at one screen
width a second, reported as ``gtg_smear_mm`` and not added in), any strobing
or black-frame insertion, and eye movement that does not track the object.

The one-arcminute distance is a **convention** for normal vision (20/20 is a
detail of one arcminute), not a limit on what anybody can see.

Nothing here knows which monitor it is handed: a panel is anything with
``pitch_mm``, ``hz`` and ``pixels``.
"""

from __future__ import annotations

import math

#: One arcminute, in radians.
ARCMINUTE_RAD = math.radians(1 / 60)
#: Speeds are compared after rounding to this many decimal places of a
#: millimetre, so the crossover speed is a tie and not a rounding accident.
_PLACES = 9


def pitch_mm(panel) -> float:
    """One pixel, centre to centre, mm."""
    return panel.pitch_mm


def motion_mm_per_frame(speed_mm_s: float, hz: float) -> float:
    """How far something moving at ``speed_mm_s`` travels while one frame is held."""
    if speed_mm_s < 0 or hz <= 0:
        raise ValueError("speed must not be negative and the refresh rate must be positive")
    return speed_mm_s / hz


def finest_detail_mm(panel, speed_mm_s: float) -> float:
    """The larger of one pixel and the movement during one frame, mm."""
    return max(panel.pitch_mm, motion_mm_per_frame(speed_mm_s, panel.hz))


def limit(panel, speed_mm_s: float) -> str:
    """What sets the detail: ``"pixel"``, ``"motion"``, or ``"both"`` at the
    threshold speed itself, where the two are equal."""
    moved = round(motion_mm_per_frame(speed_mm_s, panel.hz), _PLACES)
    pitch = round(panel.pitch_mm, _PLACES)
    if moved == pitch:
        return "both"
    return "motion" if moved > pitch else "pixel"


def threshold_speed_mm_s(panel) -> float:
    """The speed above which movement, not the pixel, sets the detail:
    pitch x refresh rate."""
    return panel.pitch_mm * panel.hz


def crossover_speed_mm_s(a, b) -> float | None:
    """The speed at which two panels show the same finest detail and swap
    places, or None when one is at least as fine at every speed.

    Below both thresholds each shows its pixel; above both each shows its
    movement per frame. They swap only when the one with the smaller pixel
    also has the lower refresh rate, and they do it where its movement per
    frame equals the other's pixel.
    """
    fine, coarse = (a, b) if a.pitch_mm <= b.pitch_mm else (b, a)
    if fine.pitch_mm == coarse.pitch_mm or fine.hz >= coarse.hz:
        return None
    return coarse.pitch_mm * fine.hz


def winner(a, b, speed_mm_s: float) -> str:
    """``"a"``, ``"b"`` or ``"tie"``: which panel's finest detail is smaller."""
    da = round(finest_detail_mm(a, speed_mm_s), _PLACES)
    db = round(finest_detail_mm(b, speed_mm_s), _PLACES)
    if da == db:
        return "tie"
    return "a" if da < db else "b"


def rule_winner(a, b, speed_mm_s: float) -> str:
    """The same call made the other way: from the crossover speed alone.
    Below it the panel with the smaller pixel wins, above it the other."""
    cross = crossover_speed_mm_s(a, b)
    fine = "a" if a.pitch_mm <= b.pitch_mm else "b"
    other = "b" if fine == "a" else "a"
    if cross is None:
        if a.pitch_mm == b.pitch_mm and a.hz == b.hz:
            return "tie"
        return fine
    v, c = round(speed_mm_s, _PLACES - 3), round(cross, _PLACES - 3)
    if v == c:
        return "tie"
    return fine if v < c else other


def active_pixels_per_s(panel) -> int:
    """Pixels the source must fill each second at the panel's full refresh."""
    return panel.pixels * panel.hz


def arcminute_distance_mm(panel) -> float:
    """The viewing distance at which one pixel spans one arcminute, mm."""
    return panel.pitch_mm / math.tan(ARCMINUTE_RAD)


def gtg_smear_mm(panel, speed_mm_s: float) -> float:
    """Movement during the panel's grey-to-grey time, mm. Reported beside the
    result and **not** added to it."""
    return speed_mm_s * panel.gtg_ms / 1000


def fast_blur_ratio(a, b) -> float:
    """Above both thresholds, a's smear over b's: b's refresh over a's."""
    return b.hz / a.hz
