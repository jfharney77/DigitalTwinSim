"""The upper edge of a laptop's screen drawn very large, what may move the shutter, and one day in a strip."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .engine import CELLS
from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("light", "edge", "Camera light", (2, 2, 16, 13), dict(
        novice="A small light beside the camera. It is on while the camera is in use. When a program opens the shutter without your knowing, this light and the sound of the shutter are your only signs.",
        standard="The light that is on while the camera is in use. It says that a program is looking, and not which one.",
        expert="Camera-active LED.")),
    _r("lens", "edge", "Lens", (23, 2, 21, 13), dict(
        novice="The round piece of glass through which the camera sees. Bare means that light can get in. Covered means that nothing can be seen, whatever any program does.",
        standard="The camera's lens. Covered, it can't see, and one doesn't have to trust a program for that.",
        expert="Webcam lens.")),
    _r("shutter", "edge", "Shutter", (50, 2, 22, 13), dict(
        novice="A tiny flap in front of the lens. On this laptop it moves by itself. In the first two cases on this page its place is taken by nothing, and by a slider for a finger.",
        standard="The flap in front of the lens. SafeShutter moves it by itself. The first steps show a laptop without one, and one with a slider for a finger.",
        expert="Actuated privacy shutter; absent or manual in the first two cases.")),
    _r("f9", "hands", "Key F9", (78, 2, 20, 13), dict(
        novice="A key in the top row of the keyboard. It shuts the camera off by a circuit of its own, so no program can overrule it. F4 does the same for the microphone.",
        standard="Shuts the camera off through its own circuit, above every program. F4 does the same for the microphone.",
        expert="Hardware camera kill, overrides software. F4 for the mic.")),
    _r("click", "edge", "Click", (2, 20, 16, 10), dict(
        novice="Not a part, but a sound. When the shutter closes, you can hear it. So you know that it is shut without looking up.",
        standard="A sound and not a part: the shutter clicks when it has closed.",
        expert="Audible shutter confirmation.")),
    _r("call-program", "program", "Program for video calls", (23, 20, 21, 10), dict(
        novice="The program with which you see other people. It takes the camera when a call begins and lets go of it when the call ends. The shutter follows it.",
        standard="A program for video calls, with permission to move the shutter. Its taking and letting go of the camera is what opens and shuts it.",
        expert="Permitted conferencing app; its camera session drives the shutter.")),
    _r("permit", "rule", "Your permission", (50, 20, 22, 10), dict(
        novice="A yes that you gave once. From then on the shutter obeys the program for calls and doesn't ask again. This is where the real decision is made, and it is easy to forget that one made it.",
        standard="The permission that lets a program move the shutter. It is given once and not for each call.",
        expert="One-time consent to sync the shutter with apps.")),
    _r("hand", "hands", "Your hand", (78, 20, 20, 10), dict(
        novice="You. Not a part of the laptop, but the thing that a slider, a strip of tape and the key F9 all depend on.",
        standard="Not a part. A slider, tape and F9 all depend on somebody thinking of them.",
        expert="The user, as the failure mode of manual covers.")),
    _r("wasted", "count", "Lens bare for nothing", (2, 36, 42, 8), dict(
        novice="A count, not a part. The minutes of the day in which the lens is open though no call is running. The full bar would be the whole day of 480 minutes.",
        standard="Drawn here, not a part: the minutes in which the lens is bare and no call is running, out of 480.",
        expert="Idle exposure, min of 480."), gauge="right"),
    _r("other-program", "program", "Another program", (50, 36, 22, 8), dict(
        novice="Some other program that also got your yes at some time. If it turns the camera on, the shutter opens for it, whether you are in a call or not.",
        standard="A second program with permission. The shutter opens for it too, call or no call.",
        expert="Any other permitted camera client.")),
    _r("stranger", "program", "Program without permission", (78, 36, 20, 8), dict(
        novice="A program that never got a yes. Dell says that the shutter only moves with permission. What such a program sees when it turns the camera on isn't described, so no step shows it.",
        standard="A program with no permission. By Dell's text the shutter doesn't move for it. What it then sees wasn't found, so no step shows it.",
        expert="Unpermitted client. Behaviour undocumented; not modelled.")),
    _r("day", "count", "The day from 08:00 to 16:00, five minutes a cell", (2, 49, 96, 10), dict(
        novice="A working day as a strip, from left to right. Each cell is five minutes. Green is covered, yellow is a call with the lens bare, orange is bare for nothing, and blue is a call with a black picture.",
        standard="One working day in cells of five minutes. Green: covered. Yellow: bare in a call. Orange: bare for nothing. Blue: a call with the lens covered.",
        expert="480 min in 5 min slots: covered, in call, idle exposure, blacked-out call."), grid=[CELLS, 1]),
]

ANATOMY = IdeaAnatomy(
    id="safeshutter", name="Dell SafeShutter", tagline="A shutter in front of a laptop's camera that opens and closes by itself",
    height=61, left_caption="The laptop", right_caption="You",
    kind_labels={"edge": "in the screen's edge", "hands": "what a person does", "program": "programs", "rule": "permission", "count": "a count, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A laptop's camera has a lens, and nobody can see whether a bare lens is watching. Many people cover it with tape and forget to put the tape back after a call. This laptop has a tiny shutter that "
               "opens when a video call begins and closes when it ends. On a day with 90 minutes of calls the lens is bare for those 90 minutes and no more, and nobody has to think of it. But it opens for "
               "any program that you once allowed. If you want to be sure, press the key F9: then it stays shut, whatever a program wants.",
        plain="A shutter over a laptop's camera that opens for a video call and closes after it, by itself. Nobody has to remember it. It obeys the programs you allowed. The key F9 keeps it shut against all of them.",
        standard="SafeShutter is a shutter in front of a laptop's camera that follows the programs for video calls: open while one uses the camera, shut when it lets go. On a day with 90 minutes of calls it leaves no "
                 "minute in which the lens is bare for nothing, where a forgotten slider leaves 270. It opens for every program with permission, and it doesn't ask why. F9 shuts it above all of them.",
        technical="An automated camera shutter synchronised with conferencing applications after a one-time consent, with a camera light, a click on closing, and a hardware override on F9. Idle exposure falls to "
                  "zero without user action, except for permitted applications that use the camera outside a call.",
        expert="App-driven webcam shutter with LED and F9 hardware kill. Zero idle exposure by default; trust moves from the user's memory to the app permission."),
    stats=[Stat(label="Opens and closes with", value="programs for video calls, by permission"), Stat(label="Shuts for certain", value="F9, by its own circuit"), Stat(label="Tells you", value="a light and a click"),
           Stat(label="First came with", value="Latitude 9420 and 9520"), Stat(label="Today", value="select models, ask before buying")],
)
