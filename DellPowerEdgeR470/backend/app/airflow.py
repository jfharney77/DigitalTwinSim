"""The illustrative airflow drawing: why a denser front cage costs processor
watts. Fitted to Dell's two standard-fan notes, not measured.

Normalised units throughout. The fan curve is a falling line,
``dp = P0 * (1 - Q / Q0)``; the chassis is a quadratic system curve,
``dp = k * Q**2``. Where they cross is the airflow ``Q``. The processor watts
the air can carry at a fixed temperature rise are taken proportional to
``Q`` (``dT = P / (rho c_p Q)``), ``P = c * Q``.

Three unknowns (the 8 x E3.S cage's ``k``, the 10 x 2.5-inch cage's ``k``,
and ``c``) against two published limits (250 W and 225 W): the 8 x E3.S
``k`` is set to 1 by choice, ``c`` makes it give 250 W, and the 10 x 2.5-inch
``k`` is solved to give 225 W. The fit is exact by construction and teaches
only the shape: more resistance in front, less air past the processor. It
never decides a verdict. Pure.
"""

from __future__ import annotations

import math

P0 = 1.0
Q0 = 1.0
#: Chosen, not measured: the 8 x E3.S cage's system-curve coefficient.
K_E3S8 = 1.0
#: Dell's two standard-fan notes (matrix.NOTE_E3S, matrix.NOTE_SFF10).
FIT_W = {"e3s-8": 250.0, "sff-8": 250.0, "sff-10": 225.0}


def crossing(k: float) -> float:
    """Airflow where the fan line meets k*Q^2: the positive root of
    k Q^2 + (P0/Q0) Q - P0 = 0."""
    a, b, c = k, P0 / Q0, -P0
    if a == 0:
        return Q0
    return (-b + math.sqrt(b * b - 4 * a * c)) / (2 * a)


#: Watts per unit of normalised airflow, fitted to the 250 W note.
C_W = FIT_W["e3s-8"] / crossing(K_E3S8)


def k_for(watts: float) -> float:
    """The system coefficient whose crossing carries ``watts``."""
    q = watts / C_W
    return (P0 * (1 - q / Q0)) / (q * q)


K = {cage: (K_E3S8 if w == FIT_W["e3s-8"] else k_for(w)) for cage, w in FIT_W.items()}


def allowed_w(cage: str) -> float:
    """The fitted watts for a cage with a published note; 0 for the others."""
    if cage not in K:
        return 0.0
    return C_W * crossing(K[cage])


def curve(cage: str, points: int = 21) -> list[tuple[float, float, float]]:
    """(Q, fan dp, system dp) samples for the drawing."""
    k = K[cage]
    return [(q, P0 * (1 - q / Q0), k * q * q) for q in (i / (points - 1) for i in range(points))]
