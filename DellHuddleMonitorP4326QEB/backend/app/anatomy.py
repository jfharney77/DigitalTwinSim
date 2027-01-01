"""A meeting room from above, to scale from the screen to the head of the table, and what the far end gets of it.

Blue is the picture, yellow the sound. A chair is green when its person is seen
and close enough to the microphones, orange when seen and too far from them,
and grey when it is empty or cut off.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .engine import CHAIRS, ROOM_M, distance
from .facts import FACTS, PEOPLE
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


#: The screen's face is at x = 42, and 12.5 units of the map are one metre of the room.
FACE, SCALE = 42.0, 12.5


def _chair(id: str, along: float) -> IdeaRegion:
    y, h = {"l": (2, 9), "r": (29, 9), "h": (15, 10)}[id[0]]
    d = distance(id)
    where = "at the head of the table" if id == "head" else f"on the {id[:-2]} side"
    return _r(id, "chair", f"{d:.1f} m", (FACE + SCALE * along - 3.8, y, 7.6, h), dict(
        novice=f"A chair {where}, {d:.1f} metres from the screen in a straight line. Green means that whoever sits here is seen and heard well, orange that they are seen but sit too far from the microphones. A grey one is empty, or its person is not in the picture.",
        standard=f"A chair {where}, {d:.1f} m from the screen. Green is within the microphones' 3 m, orange beyond, grey empty or out of the picture.", expert=f"Seat, {d:.1f} m from the mics."))


REGIONS = [
    _r("picture", "far-end", "What the far end sees", (2, 2, 23, 17), dict(
        novice="The people on the other side of the call look at this picture. Each blue square is one person they can see. The picture doesn't tell them who sits close and who sits far away.",
        standard="Drawn here: the far end's picture, one blue square for each person in it.", expert="Far-end video: heads in frame."), grid=[4, 2]),
    _r("sound", "far-end", "What the far end hears", (2, 21, 23, 17), dict(
        novice="Each green square is a person who sits close enough to the microphones. An orange one is a person who sits farther away than Dell has tested.",
        standard="Drawn here: green for each person within the microphones' 3 m, orange for each one beyond it. How an orange voice comes across isn't stated by Dell.", expert="Far-end audio: talkers in and out of tested range."), grid=[4, 2]),
    _r("zoom", "far-end", "Picture enlarged", (2, 41, 23, 11), dict(
        novice="How much the picture has been made larger, by the program or by hand. The camera can do up to four times.",
        standard="How much of the 4 times digital zoom is in use, by the framing program or by hand. A larger picture is also a narrower one.", expert="Digital zoom factor, up to 4x.")),
    _r("monitor", "monitor", "Monitor", (31, 2, FACE - 31, 36), dict(
        novice="The product: a screen with a picture 43 inches across, seen from above. Everything that a small meeting room needs is built into it.",
        standard="The P4326QEB from above: 42.5 inches, 4K, with camera, microphones and loudspeakers built in.", expert="P4326QEB, 42.5-inch UHD.")),
    _r("camera", "eye", "Camera", (32, 6, 9, 9), dict(
        novice="The camera sees very wide, so that even people right beside the screen are in the picture. It has a small shutter that closes it by hand. Its program finds up to ten people and frames them, but only up to three metres away.",
        standard="8 megapixels, 120 degrees from corner to corner, 4 times digital zoom, a shutter moved by hand. The framing program finds up to 10 people within 3 m.", expert="8 MP, 120° DFOV, 4x digital, group framing for 10 people to 3 m."), parent="monitor"),
    _r("mics", "ear", "Four mics", (32, 25, 9, 9), dict(
        novice="Four microphones beside the camera. They work together to pick up voices from in front of the screen, up to about three metres away. They can't be moved closer to anybody.",
        standard="Four microphones that work as a group, with a program that takes out noise. Dell tested them to 3 m, and its guide calls 1.5 m the best distance.", expert="4-mic beamforming array, tested to 3 m, optimum 1.5 m."), parent="monitor"),
    _r("speakers", "part", "Speakers", (32, 16, 9, 3.8), dict(
        novice="Two loudspeakers, so that the room can hear the others.", standard="Two loudspeakers of 8 W each, facing the room.", expert="2 × 8 W, front-firing."), parent="monitor"),
    _r("usb", "part", "One cable", (32, 20.5, 9, 3.8), dict(
        novice="The one cable to the laptop. It carries picture, sound and network, and charges the laptop too.",
        standard="USB-C with picture, sound, network and up to 100 W for the laptop. Over HDMI alone the microphones don't work.", expert="USB-C, DP Alt Mode, 100 W PD, network."), parent="monitor"),
    _r("table", "table", "The table", (FACE + SCALE * 0.42, 14, SCALE * 3.36, 12), dict(
        novice="A long table, a little over three metres from end to end.", standard="The table, to the scale of the chairs.", expert="Table, about 3.4 m.")),
    *[_chair(i, along) for i, along, _ in CHAIRS],
    _r("camera-reach", "reach", "The camera reaches", (FACE, 41, SCALE * ROOM_M, 5), dict(
        novice="A bar, not a thing in the room. It shows how far the camera sees. That is all the way to the back wall.",
        standard="Drawn here, to the scale of the room. The camera sees to the end of it, and zooming makes its view narrower but not shorter.", expert="Camera coverage along the table."), gauge="right"),
    _r("mic-reach", "reach", "The microphones reach", (FACE, 47.5, SCALE * ROOM_M, 5), dict(
        novice="The second bar ends where Dell's test ended, three metres from the screen. The chairs above it are on the same scale.",
        standard="Drawn here as well: the 3 m to which Dell tested the microphones. Chairs at the side are a little farther away than they look on this bar.", expert="Tested mic range, room scale."), gauge="right"),
]

ANATOMY = IdeaAnatomy(
    id="p4326qeb", name="Dell Pro P 43 Huddle Monitor (P4326QEB)", tagline="A 43-inch monitor for small meeting rooms with camera, microphones and loudspeakers built in",
    height=54.5, left_caption="The people at the other end of the call", right_caption="The room, from above",
    kind_labels={"far-end": "what the far end gets", "monitor": "monitor", "eye": "camera", "ear": "microphones", "part": "other parts", "table": "table", "chair": "chair", "reach": "a distance, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A small meeting room needs a screen, a camera, a microphone and a loudspeaker for calls with people elsewhere. This monitor has all of them inside, and one cable to a laptop is enough. The camera sees the whole room, and its "
               "picture can be made larger, so that people at the back can be seen well. A voice can't be brought closer like that. The microphones were tested to three metres. Someone who sits four metres away is large in the picture, "
               "and nothing in the picture says that they sit too far from the microphones.",
        plain="A meeting-room screen with camera, microphones and loudspeakers built in. The picture can be made larger for people at the back. The microphones were tested to three metres, and a larger picture doesn't change that.",
        standard="The P4326QEB is a 43-inch 4K monitor for small meeting rooms, with camera, four microphones and two loudspeakers built in. The camera sees 120 degrees from corner to corner and enlarges up to 4 times. The microphones were "
                 "tested to 3 m. At a table for eight the camera shows everybody and the microphones can count on five, and enlarging the picture changes the first figure only.",
        technical="42.5-inch UHD, 8 MP camera with 120° DFOV and 4x digital zoom, group framing for 10 people within 3 m, four-microphone array tested to 3 m, 2 × 8 W, one USB-C cable with 100 W. The guide calls 1.5 m the best "
                  "distance to the microphones.",
        expert="All-in-one huddle bar and display. Camera covers the room; mics and framing are good to 3 m."),
    stats=[Stat(label="Screen", value="42.5 inches, 4K"), Stat(label="Camera", value="120 degrees, 4 times zoom"), Stat(label="Microphones", value="4, tested to 3 m"), Stat(label="Framing", value="10 people, up to 3 m"),
           Stat(label="Loudspeakers", value="2 × 8 W"), Stat(label="Cable", value="One USB-C, up to 100 W"), Stat(label="Price", value="$1,149.99")],
)

assert len(CHAIRS) == PEOPLE + 3
