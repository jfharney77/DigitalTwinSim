"""The S3225QC on a desk, drawn from above.

The air in front of the screen is a field of 10 cm squares. Its rows begin 0.70 m
from the screen, and the two blocks beside it mark Dell's two ranges at the same scale.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .engine import COLS, ROWS
from .facts import FACTS, SPEAKERS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_SPEAKER = dict(
    novice="One of five small loudspeakers in a row under the screen, behind grey cloth. They don't turn. The sound is aimed by playing a slightly different version of it from "
           "each one.",
    standard="One of five 5 W loudspeakers along the lower edge of the screen. The aim comes from the timing and strength of what each one plays, and nothing moves.",
    expert="5 W driver of a five-element array. Electronic steering only.")
_EAR = dict(
    novice="How much of a sound meant for the left ear reaches this ear, out of 100. Not a part of the monitor. The figures are worked out by this twin and were not measured.",
    standard="Drawn here, not a part: this ear's share of a sound meant for the left ear. The twin's arithmetic, and not a measurement.",
    expert="Share of energy at this ear for a hard-left cue. Modelled.")

#: Six things stand in one row: the five loudspeakers with the sensor after the third.
_SLOT = [18.4 + 8 * i for i in range(6)]
_ROW = [*_SLOT[:3], *_SLOT[4:]]

REGIONS = [
    _r("switch", "setting", "Spatial Audio", (2, 2, 9, 13), dict(
        novice="A setting in the monitor's own menu. Switched off, the monitor plays sound like any other, and the sensor is off too.",
        standard="The Spatial Audio setting in the on-screen menu. When it is off, the position sensor is off as well.",
        expert="OSD setting. Off also disables the position sensor.")),
    _r("monitor", "monitor", "The monitor, from above", (14, 2, 56, 13), dict(
        novice="A 32-inch screen, seen from above, so all you see is its edge. The part that matters here is the strip under the screen.",
        standard="The S3225QC: a 31.6-inch 4K QD-OLED screen, up to 120 Hz, with the loudspeakers and the sensor in a strip under it.",
        expert="31.6-inch 4K QD-OLED, 120 Hz. Drivers and sensor in the lower bezel.")),
    *[_r(f"speaker-{i + 1}", "speaker", f"Speaker {i + 1}", (_ROW[i], 6.5, 7.2, 7), _SPEAKER, parent="monitor") for i in range(SPEAKERS)],
    _r("sensor", "sensor", "Sensor", (_SLOT[3], 6.5, 7.2, 7), dict(
        novice="A small window under the screen that looks for a head and works out where it is. It needs a clear view and some light in the room. It sits in the middle of the "
               "strip; here it is drawn beside the third loudspeaker.",
        standard="It \"senses head position\", in the words of Dell's guide, and wants a well-lit room and a clear view. The shop page lists no webcam, and the guide speaks of a "
                 "lens. What it keeps, neither says.",
        expert="Head-position sensor, centre of the bezel. Dell lists no webcam; the guide mentions a lens. Retention not stated."), parent="monitor"),
    _r("source", "source", "The game or film", (74, 2, 24, 13), dict(
        novice="A laptop, a console or a film. The effect is best when the sound was made with places in it: a voice behind you, a car on the left.",
        standard="Whatever plays. Dell's guide lists Dolby Atmos, 5.1, 7.1 and plain stereo. Sound that carries places gains the most.",
        expert="Source: Atmos, 5.1, 7.1, binaural or stereo.")),
    _r("best", "range", "Best: 0.70 to 1.20 m", (2, 22.9, 9, 16.4), dict(
        novice="Between these two distances from the screen the effect is as good as it gets. It is about an arm's length and a little more.",
        standard="Dell's recommended seat, 0.70 to 1.20 m from the screen, at the scale of the field beside it.",
        expert="Recommended range, 0.70 to 1.20 m.")),
    _r("fading", "range", "Fading to 1.50 m", (2, 40, 9, 9.6), dict(
        novice="Further back than 1.20 metres the effect gets weaker, and at 1.50 metres Dell's range ends.",
        standard="From 1.20 to 1.50 m the effect \"can diminish\". Dell gives no range beyond it.",
        expert="Degrading from 1.20 to 1.50 m; unspecified beyond.")),
    _r("air", "field", "The air in front of the screen, in squares of 10 cm", (14, 20, 56, 33), dict(
        novice="The space where you sit, seen from above. Yellow is the spot the loudspeakers aim at. Green is a head inside it, orange a head where it is fading, and blue a head "
               "that gets no effect.",
        standard="Two metres of width and 0.70 to 1.50 m of depth. Yellow: the spot aimed at. Green: a head in it. Orange: a head in it where it fades. Blue: a head without it.",
        expert="Plan of the listening area, 2.0 × 0.8 m. Yellow target, green hit, orange partial, blue miss."), grid=[COLS, ROWS]),
    _r("you", "head", "What you hear", (74, 20, 24, 15.5), dict(
        novice="Your two ears. The further apart the two bars are, the more the sound seems to be right beside you.",
        standard="Your two ears and their shares. Even bars mean no effect; a tall one and a short one mean a strong effect.",
        expert="Listener 1, tracked.")),
    _r("your-left", "ear", "Left ear", (75.5, 24, 10, 10), _EAR, parent="you", gauge="up"),
    _r("your-right", "ear", "Right ear", (86.5, 24, 10, 10), _EAR, parent="you", gauge="up"),
    _r("friend", "head", "What a friend hears", (74, 37.5, 24, 15.5), dict(
        novice="The ears of somebody sitting beside you. Nobody is there until the last step.",
        standard="A second person's ears, 70 cm to the side. Empty until the last step.",
        expert="Listener 2, untracked.")),
    _r("friend-left", "ear", "Left ear", (75.5, 41.5, 10, 10), _EAR, parent="friend", gauge="up"),
    _r("friend-right", "ear", "Right ear", (86.5, 41.5, 10, 10), _EAR, parent="friend", gauge="up"),
]

ANATOMY = IdeaAnatomy(
    id="s3225qc", name="Dell 32 Plus 4K QD-OLED S3225QC", tagline="A 32-inch monitor whose loudspeakers find your head",
    height=55, left_caption="Dell's ranges, to scale", right_caption="Each ear's share",
    kind_labels={"setting": "a setting", "monitor": "the monitor", "speaker": "loudspeakers", "sensor": "position sensor", "source": "what is playing",
                 "range": "a distance, not a part", "field": "the air where you sit", "head": "a listener", "ear": "an ear's share, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a computer monitor that tries to do what headphones do. In a game, a whisper can seem to be right at your ear. For that, one ear has to hear it and the other "
               "hardly at all, and loudspeakers normally reach both. This monitor has five of them, aimed at one spot the size of a head, and a sensor that finds your head and moves the "
               "spot to it. It is best when you sit about a metre away. It is still one spot, so a friend beside you hears an ordinary monitor.",
        plain="A monitor with five loudspeakers and a sensor. It aims its sound at one head, so that a voice can seem to be beside you, and it follows you when you move. Somebody next to "
              "you doesn't get the effect.",
        standard="The S3225QC steers five loudspeakers so that a sound meant for one ear hardly reaches the other. That holds in a spot the size of a head. A sensor finds the head and "
                 "the spot is moved to it within about a second. Dell advises 0.70 to 1.20 m from the screen. There is one spot, and a second listener gets a good ordinary monitor.",
        technical="Five 5 W drivers, beamforming with crosstalk cancellation, head tracking. Best at 0.70 to 1.20 m, fading to 1.50. One listener. The ear shares shown are modelled at "
                  "10 dB, not measured.",
        expert="5 × 5 W array, head-tracked crosstalk cancellation, one sweet spot, 0.70 to 1.20 m. Modelled at 10 dB."),
    stats=[Stat(label="Loudspeakers", value="5 of 5 W"), Stat(label="Best distance", value="0.70 to 1.20 m"), Stat(label="Fades out", value="1.20 to 1.50 m"),
           Stat(label="Reaction", value="within 1 second, in Dell's test"), Stat(label="Screen", value="31.6 inches, 4K, up to 120 Hz"),
           Stat(label="USB-C", value="up to 90 W to a laptop"), Stat(label="Price", value="$599.99 in late December 2026")],
)
