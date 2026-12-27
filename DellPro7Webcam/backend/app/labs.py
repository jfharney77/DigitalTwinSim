"""The graded lab for the Pro 7 Webcam twin (docs/LAB_PATTERN.md).

One lab: keep SNR at 15 or above for the whole sunset call without the lamp.
It is graded only on the trace the reader's scenario produces. The spec
(DCI-092) proposed 1080p30 as the answer; the engine says 1080p30 ends the
call at SNR 12.4, so the reference answer steps down to HD at 30 fps for the
last minutes. ``REFERENCE_SOLUTIONS`` / ``GAMING_ATTEMPTS`` stay server-side.

Every threshold here is illustrative, like the sensor behind it.
"""

from __future__ import annotations

from twinkit.labs import Criterion, Lab, LabGoal, LabResult, Objective, grade

from .engine import simulate_scenario, summary
from .leveling import L
from .models import ModeSwitch, Scenario

_EQ = {
    "snr": "SNR = n / √(n + b r²)",
    "exposure": "t_exp ≤ 1 / fps",
    "photons": "n = E·ρ·T/(4N²) · A_pix · b · t_exp · Φ · QE",
    "work": "minutes of call delivered",
}

KEEP_IT_CLEAN = Lab(
    id="keep-snr-above-15",
    title="Keep the picture clean without a lamp",
    difficulty=1,
    goal=LabGoal(
        statement=L(
            standard=(
                "The sunset call starts in 2160p60 and ends at SNR 4.2. Keep SNR at 15 or above "
                "on every minute of the hour without switching the lamp on, and keep as many "
                "output pixels as you can."
            ),
            novice=(
                "The call starts in 4K at 60 frames a second and ends grainy, with a clarity score "
                "of 4.2. Change the camera's settings during the call so the score never drops "
                "below 15, without turning on a lamp. Try to keep the picture as sharp as you can "
                "while you do it."
            ),
            expert="Min SNR ≥ 15 over 60 min, lamp off. Maximise mean output megapixels.",
        ),
        constraints=[
            L(
                standard="The whole hour is delivered: the call is not ended early.",
                novice="The call has to last the full hour; ending it early does not count.",
                expert="60 min delivered.",
            ),
            L(
                standard="The lamp stays off.",
                novice="You may not turn on the desk lamp.",
                expert="Lamp minutes 0.",
            ),
        ],
        delivered_work=L(
            standard="Work is minutes of call delivered, at least 60.",
            novice="The work is the call itself: at least 60 minutes of it.",
            expert="≥ 60 call minutes.",
        ),
    ),
    criteria=[
        Criterion(
            id="whole-call", label="The whole call is delivered",
            metric="callMinutes", op=">=", threshold=60, unit="min",
            guards_work=True, explain_id="work", equation=_EQ["work"],
            why=L(
                standard="Read from the trace's last minute. A call that ends early would pass any SNR line, so it fails here.",
                novice="Counted from the call itself. Hanging up early would dodge the dark part of the evening, so it does not count.",
                expert="Last trace minute ≥ 60.",
            ),
        ),
        Criterion(
            id="no-lamp", label="The lamp stays off",
            metric="lampMinutes", op="<=", threshold=0, unit="min",
            explain_id="photons", equation=_EQ["photons"],
            why=L(
                standard="Light on the face is the obvious fix, and the lab rules it out: the answer has to come from the camera.",
                novice="A lamp would solve it by adding light, which is why it is not allowed here. The fix has to come from the camera's settings.",
                expert="Lamp minutes measured; must be 0.",
            ),
        ),
        Criterion(
            id="snr-15", label="SNR stays at 15 or above",
            metric="minSnr", op=">=", threshold=15, unit="",
            weight=2.0, explain_id="snr", equation=_EQ["snr"],
            why=L(
                standard="The lowest SNR on any minute. Once the exposure is at the frame time, only a lower frame rate or more sensor pixels per output pixel raise it.",
                novice="The worst clarity score of the whole call. When the camera has run out of time to catch light, the only camera fixes are fewer frames a second or a lower resolution that pools several pixels into one.",
                expert="min SNR over trace; t at 1/fps, so fps and b are the levers.",
            ),
        ),
    ],
    objective=Objective(
        label="Mean output megapixels", metric="meanMegapixels",
        direction="maximize", par=4.9, worst=0.92, unit="MP",
        explain_id="exposure", equation=_EQ["exposure"],
    ),
    hints=[
        L(
            standard="Find the minute where 2160p60 first drops below 15. What does halving the frame rate do to the exposure limit?",
            novice="Play the call and find when the score first drops below 15. Then think about what fewer frames a second would give each frame.",
            expert="t limit = 1/fps; SNR ∝ ~√t.",
        ),
        L(
            standard="1080p30 holds SNR 15 down to about 21 lux. The sunset ends at 15 lux. What gives more sensor pixels per output pixel than 1080p?",
            novice="Full HD at 30 is not quite enough for the very end. A lower resolution pools even more sensor pixels into each dot.",
            expert="1080p30 floor ~21 lx; 720p30 b 9 holds to ~10 lx.",
        ),
        L(
            standard="Step down only when you must: 2160p30 until about minute 29, 1080p30 until about 53, then 720p30.",
            novice="Change settings only as late as you can: 4K at 30 until around minute 29, Full HD at 30 until around minute 53, then HD at 30.",
            expert="2160p30 → 1080p30 @~29 → 720p30 @~53.",
        ),
    ],
    start=Scenario().model_dump(by_alias=True),
)

LABS: list[Lab] = [KEEP_IT_CLEAN]
LABS_BY_ID = {lab.id: lab for lab in LABS}

REFERENCE_SOLUTIONS: dict[str, Scenario] = {
    KEEP_IT_CLEAN.id: Scenario(
        mode="2160p30",
        switches=[ModeSwitch(minute=29, mode="1080p30"), ModeSwitch(minute=53, mode="720p30")],
    ),
}

GAMING_ATTEMPTS: dict[str, dict[str, Scenario]] = {
    KEEP_IT_CLEAN.id: {
        "zero-length call": Scenario(call_minutes=0),
        "hang up at dusk": Scenario(mode="2160p30", call_minutes=25),
        "turn the lamp on": Scenario(mode="1080p30", lamp_on_minute=30),
        "the spec's answer, 1080p30 from the start": Scenario(mode="1080p30"),
        "stay in 4K": Scenario(mode="2160p30"),
    },
}


def measure(scenario: Scenario) -> dict[str, float]:
    return summary(simulate_scenario(scenario))


def grade_scenario(lab_id: str, scenario: Scenario) -> LabResult:
    """Run the reader's scenario and grade its trace. Pure and deterministic;
    ``KeyError`` for an unknown lab id (``main.py`` turns it into a 404)."""
    return grade(LABS_BY_ID[lab_id], measure(scenario))
