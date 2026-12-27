"""The equations the graded lab tests. Pure data."""

from __future__ import annotations

from .leveling import L
from .models import Explain

EXPLAINS: list[Explain] = [
    Explain(
        id="photons", title="Photons per output pixel",
        equation="n = E·ρ·T/(4N²) · A_pix · b · t_exp · Φ · QE",
        explanation=L(
            standard="Electrons collected per output pixel: the light on the face, reflected, through an f/2.0 lens, onto b sensor pixels for the exposure time. Every factor but E, b and t is fixed by the hardware.",
            novice="How much light one dot of the picture catches. It depends on how bright the face is, the lens, how many sensor pixels feed the dot, and how long each frame collects light. Only the brightness, the resolution and the frame time can change during a call.",
            expert="n ∝ E·b·t; the rest is hardware (illustrative sensor).",
        ),
    ),
    Explain(
        id="exposure", title="The frame time caps the exposure",
        equation="t_exp ≤ 1 / fps",
        explanation=L(
            standard="A frame cannot collect light for longer than it lasts: 16.7 ms at 60 fps, 33.3 ms at 30. Past that, auto exposure adds gain, which brightens the noise with the signal.",
            novice="Each picture can only catch light while it is being taken. At 60 pictures a second that is a sixtieth of a second each. When that is not enough, the camera turns the brightness up, and the grain gets brighter too.",
            expert="t ≤ 1/fps; gain beyond does not change SNR.",
        ),
    ),
    Explain(
        id="snr", title="Signal to noise",
        equation="SNR = n / √(n + b r²)",
        explanation=L(
            standard="Shot noise is √n, so SNR grows as the square root of the light collected. Read noise adds b r² for b pooled pixels. Halving fps buys about √2; four pixels per output pixel buys about 2.",
            novice="Light arrives in random little packets, so a picture made from few packets looks grainy. More packets means a cleaner picture, but slowly: four times the light only doubles the clarity score.",
            expert="SNR ≈ √n; ½ fps → √2, b 4 → 2 (less read noise).",
        ),
    ),
    Explain(
        id="work", title="The call is the work",
        equation="minutes of call delivered",
        explanation=L(
            standard="The camera's job is the call. A run that ends early avoids the dark minutes and is not a solution.",
            novice="The camera is there for the call. Ending the call early skips the dark part, so it does not count as solving anything.",
            expert="Call minutes ≥ 60.",
        ),
    ),
]
