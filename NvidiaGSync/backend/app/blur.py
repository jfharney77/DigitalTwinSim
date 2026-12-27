"""Motion blur in pixels (DCI-224): how far a moving object smears while one
frame stays lit and the eye follows it.

``blur = speed x time lit``. On a variable-refresh display with the backlight
on continuously, a frame is lit until the next one, so the time lit is the
frame interval. With G-SYNC Pulsar it is the pulse, one ``PULSE_DIVISOR``-th
of the interval. Whether a frame is strobed is ``engine.strobes`` and nothing
else; this module has no Pulsar rule of its own.

The formula is the persistence part only: it ignores the liquid crystal's
response time and the strobe's crosstalk. The 960 pixels a second pan is
**illustrative**. Same purity rule as the engine: no FastAPI, no IO, no
timers, no randomness.
"""

from __future__ import annotations

from .engine import MAX_REFRESH_HZ, PULSAR_MIN_HZ, PULSE_DIVISOR, TICKS_PER_MS, strobes
from .leveling import L
from .models import BlurModel, FrameRecord

#: Illustrative: the speed of the pan the eye follows, pixels a second.
BLUR_SPEED_PX_S = 960


def persistence_ms(interval_ticks: float, strobed: bool) -> float:
    """How long one frame stays lit, milliseconds."""
    ticks = interval_ticks / PULSE_DIVISOR if strobed else interval_ticks
    return ticks / TICKS_PER_MS


def blur_px(interval_ticks: float, strobed: bool, speed_px_s: float = BLUR_SPEED_PX_S) -> float:
    """Pixels of smear for one frame."""
    return speed_px_s * persistence_ms(interval_ticks, strobed) / 1000


def equivalent_hold_hz(interval_ticks: float, strobed: bool) -> float:
    """The continuously lit frame rate that would be exactly as sharp."""
    return 1000 / persistence_ms(interval_ticks, strobed)


def phase_blur(frames: list[FrameRecord]) -> tuple[float, float]:
    """``(mean blur as shown, mean blur of the same frames held)`` for one
    step's frames; zeros when the step has none."""
    if not frames:
        return 0.0, 0.0
    shown = [blur_px(f.variable_interval_ticks, f.strobed) for f in frames]
    held = [blur_px(f.variable_interval_ticks, False) for f in frames]
    return sum(shown) / len(shown), sum(held) / len(held)


def blur_model() -> BlurModel:
    """The strip's copy: the formula, the speed and what it leaves out."""
    floor = 1000 * TICKS_PER_MS / PULSAR_MIN_HZ
    at_floor = blur_px(floor, strobes(int(floor)))
    under_hz = PULSAR_MIN_HZ - 1
    under = blur_px(1000 * TICKS_PER_MS / under_hz, False)
    return BlurModel(
        speed_px_per_s=BLUR_SPEED_PX_S,
        formula="blur in pixels = speed x time the frame stays lit",
        title="Smear on a moving picture, frame by frame",
        note=L(
            novice=(
                "Follow something moving across the screen with your eyes. "
                "While a picture stays lit, your eyes keep moving and the "
                "picture does not, so it smears across them. The longer it "
                "is lit, the longer the smear. Pulsar lights each picture "
                f"for only a quarter of the time. Each bar here is one "
                f"picture's smear for an object moving {BLUR_SPEED_PX_S} "
                "pixels a second, a speed chosen for the lesson. The faint "
                "bar behind it is the same picture left lit the whole time."
            ),
            standard=(
                "Each bar is one frame, as long as its smear at an "
                f"illustrative {BLUR_SPEED_PX_S} pixels a second; the faint "
                "bar behind it is the same frame held for its whole "
                "interval. With a quarter pulse a frame is as sharp as "
                "holding at four times its rate. At the "
                f"{PULSAR_MIN_HZ} fps floor that is {at_floor:.2f} px, what "
                f"holding at the {MAX_REFRESH_HZ} Hz ceiling gives; at "
                f"{under_hz} fps Pulsar is off and the same pan smears "
                f"{under:.1f} px."
            ),
            expert=(
                f"Persistence blur at {BLUR_SPEED_PX_S} px/s (illustrative). "
                f"Strobed = 4x hold equivalent. {PULSAR_MIN_HZ} fps: "
                f"{at_floor:.2f} px; {under_hz} fps: {under:.1f} px."
            ),
        ),
        limits=L(
            novice=(
                "This counts only the time each picture is lit. Real "
                "screens also take a moment to change colour, and flashing "
                "the light can leave a faint second image. Neither is "
                "counted here."
            ),
            standard=(
                "Persistence only: liquid-crystal response time and strobe "
                "crosstalk are ignored, and at quarter-frame pulses the "
                "response time can matter."
            ),
            expert="Ignores LC response and strobe crosstalk.",
        ),
    )
