"""A desk from above: a big screen on the left, the laptop in the middle, the door on the right, and the day under it."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("big-screen", "room", "Big screen", (2, 2, 14, 35), dict(
        novice="A second, larger screen, far to the left. Whoever looks at it turns away from the laptop. It is there only from Wednesday on.",
        standard="An outside monitor to the left of the laptop. It stands so far round that whoever reads on it shows the laptop's camera no face.", expert="External monitor, off-axis by more than 90°.")),
    _r("laptop", "laptop", "The laptop", (22, 2, 56, 22), dict(
        novice="The laptop on the desk. Inside it are drawn the two ways in which it guesses whether you are there, and the lock that both of them can shut.",
        standard="A Dell business laptop. Drawn in it are two chains that end at the same lock: keys and clock above, camera and Dell Optimizer below.", expert="Two independent paths to one lock state.")),
    _r("keys", "sense", "Keys and mouse", (24, 6, 15, 7.5), dict(
        novice="The keyboard and the mouse. To Windows, every touch means that somebody is there.", standard="What Windows goes by: when was a key or the mouse last touched?", expert="Input events, idle timer source."),
       parent="laptop"),
    _r("clock", "rule", "Windows' clock", (43.5, 6, 14.5, 7.5), dict(
        novice="Starts counting when the keys fall still. Here it locks after ten minutes, and every company sets its own time.", standard="The lock built into Windows. Ten minutes here, as an example.",
        expert="OS idle lock, 10 min assumed."), parent="laptop"),
    _r("camera", "sense", "The camera", (24, 15, 15, 7.5), dict(
        novice="The camera over the screen, with a sensor that can tell whether a face is in front of it. Not every laptop has one. What it keeps of the pictures is not said on the pages read for this twin.",
        standard="A camera that reports whether it sees a face. The laptop needs a model with this sensor. Dell's pages read here do not say what becomes of the pictures.",
        expert="Vision-based presence sensor, model dependent. Data handling not found."), parent="laptop"),
    _r("optimizer", "rule", "Dell Optimizer", (43.5, 15, 14.5, 7.5), dict(
        novice="The program this page is about. It does much for the laptop, and one of its jobs is called Walk Away Lock: if the camera has seen no face for a minute, it locks.",
        standard="Dell's program for business laptops. Its Walk Away Lock waits 60 seconds after the last face, unless somebody changes the time.", expert="Dell Optimizer WAL, 60 s default."), parent="laptop"),
    _r("lock", "shut", "The lock", (62.5, 6, 13.5, 16.5), dict(
        novice="Open means that anyone can use the laptop. Locked means that it first asks who you are. It obeys whichever of the two chains speaks first.",
        standard="The lock screen. Orange is open with nobody there, green is right, and yellow is locked in front of its owner.", expert="Session lock state."), parent="laptop"),
    _r("chair", "person", "The chair", (24, 29, 34, 8), dict(
        novice="Where the person sits. This block says what is really the case. The laptop never finds out, because it knows only what its keys and its camera tell it.",
        standard="What is really true: somebody works here, reads on the other screen, or has left. The laptop is never told.", expert="Ground truth, not an input.")),
    _r("door", "room", "The door", (84, 2, 14, 35), dict(
        novice="The way to the coffee, and the way in for anybody else.", standard="Where the owner goes in a break, and where others come in.", expert="Exit and threat path.")),
    _r("morning", "day", "Morning: a cell is a minute, a row half an hour", (2, 41.5, 47, 16.5), dict(
        novice="The first four hours of the day. Green is work, and dark is a break with the laptop locked. Orange is open with nobody there, and yellow is locked with somebody there.",
        standard="08:30 to 12:30. Green: at work. Dark: away and locked. Orange: open with nobody there. Yellow: locked with somebody there.", expert="240 min. Green ok, dark ok, orange exposed, yellow false lock."),
       grid=[30, 8]),
    _r("afternoon", "day", "Afternoon: a cell is a minute, a row half an hour", (51, 41.5, 47, 16.5), dict(
        novice="The last four hours, after lunch, in the same colours. Lunch itself is not drawn.", standard="13:30 to 17:30, in the same colours. The lunch hour is left out.", expert="240 min, same key. Lunch excluded."),
       grid=[30, 8]),
]

ANATOMY = IdeaAnatomy(
    id="optimizer", name="Dell Optimizer", tagline="A program on Dell's business laptops that locks them when you walk away",
    height=60, left_caption="Where you may look", right_caption="Where you may go",
    kind_labels={"room": "the room", "laptop": "the laptop", "sense": "what it can notice", "rule": "what it waits for", "shut": "the lock", "person": "what is really true", "day": "the minutes of the day"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Dell Optimizer is a program that comes with many of Dell's laptops for work. It looks after several things, and this page is about one of them. When you get up and leave, an open laptop can be read "
               "by anyone. The program watches through the camera, and a minute after it last saw your face it locks the laptop. That is much better than waiting ten minutes. But seeing no face is not the same as "
               "knowing that you have left. If you turn far to the side, it locks while you sit there.",
        plain="A program on Dell's work laptops. It locks the laptop a minute after the camera last saw your face. That leaves it open for far less time than a clock does, but it also locks when you only turn away.",
        standard="Dell Optimizer is a program on Dell's business laptops. Its Walk Away Lock uses the camera and locks 60 seconds after the last face. On the example day that cuts the time the laptop stands open from 60 "
                 "minutes to 6. It cannot tell an empty chair from a turned head, so a badly placed second screen locks its owner out.",
        technical="Walk Away Lock uses a vision-based presence sensor with a 60 s timeout. False locks come with yaw over about 90°, occlusion, poor light and off-centre faces. Detection stays on with external monitors "
                  "by default and can be disabled for that case.",
        expert="Dell Optimizer WAL: 60 s absence. Exposure down 90% against a 10 min idle lock; false locks off-axis."),
    stats=[Stat(label="Waits", value="60 seconds, unless changed"), Stat(label="Needs", value="A camera with a presence sensor"), Stat(label="Loses a face at", value="A turn of about 90 degrees"),
           Stat(label="With a big screen", value="Stays on, can be switched off"), Stat(label="In the example", value="480 minutes, six breaks")],
)
