"""From the processor to the eye, with a corner of the panel under a magnifying glass."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .engine import FIELDS, PATCH
from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("processor", "computer", "Processor", (2, 2, 15, 16), dict(
        novice="The part of the computer that works out what happens in the game. It does this once for every picture and doesn't care how many dots the picture has.",
        standard="Works out each picture before it is drawn. Its share doesn't shrink with the picture, and at 360 pictures a second it has 2.8 ms for each.",
        expert="CPU frame time; resolution-independent.")),
    _r("graphics", "computer", "Graphics card", (23, 2, 15, 16), dict(
        novice="The part that colours in the dots. The bar inside shows how much it draws in a second. Full is 4K at 180 pictures.",
        standard="Draws the dots of the picture. Its bar is the number of dots drawn in a second, measured against 4K at 180 Hz.",
        expert="Pixel rate against 2160p180."), gauge="up"),
    _r("overclock", "setting", "Overclock setting", (2, 23, 15, 13), dict(
        novice="A setting in the monitor's menu, off when it is delivered. Without it the limits are 165 and 330 pictures a second. With it they are 180 and 360.",
        standard="Off by default, with 165 Hz in 4K and 330 Hz in the fast mode. Switched on it goes up to 180 and 360.",
        expert="OSD overclock: 4K180/FHD360; default 165/330.")),
    _r("joystick", "setting", "Joystick under the screen", (23, 23, 15, 13), dict(
        novice="A small stick under the edge of the screen that works the menu. Hold it for two seconds and the screen changes its mode. Close the game first.",
        standard="Hold it for two seconds to change the mode. The guide asks to close the game first.",
        expert="Two-second hold toggles 4K and FHD.")),
    _r("panel", "panel", f"A corner of the panel, {PATCH} by {PATCH} dots", (45, 2, 32, 34), dict(
        novice="A tiny corner of the screen under a strong magnifying glass, 64 of over 8 million dots. A yellow dot shows something of its own. A blue one repeats the yellow dot next to it.",
        standard="64 of the panel's 8,294,400 dots, enlarged. Yellow dots carry a dot of the picture, blue ones repeat it. In life the dots are 0.16 mm apart.",
        expert="8 × 8 px at 0.1554 mm pitch. Yellow unique, blue doubled."), grid=[PATCH, PATCH]),
    _r("eyes", "person", "Your eyes", (84, 2, 14, 16), dict(
        novice="You, in front of the screen. More pictures in a second look smoother, and each new one can bring news of the game a little sooner.",
        standard="What reaches the player: new pictures a second.", expert="Frames per second displayed.")),
    _r("second-computer", "computer", "A second computer", (84, 23, 14, 13), dict(
        novice="Another computer plugged into the same screen, for example the one from work. Its picture can stand beside the first or inside it, in 4K only.",
        standard="A second source beside or inside the first. The monitor allows it in 4K and refuses it in the fast mode.",
        expert="PbP and PiP: 4K mode only.")),
    _r("tenth", "time", f"A tenth of a second, in {FIELDS} fields: a green one brings a new picture", (2, 41, 96, 10), dict(
        novice="Not a part. It is a tenth of a second cut into 36 pieces. In a green piece a new picture appears. In a dark one the last picture simply stays.",
        standard="Drawn here, not a part: a tenth of a second in 36 fields, each as long as a picture at 360 Hz. Green fields start a new picture, dark ones keep the last.",
        expert="100 ms in 1/360 s slots; green is a new frame."), grid=[FIELDS, 1]),
]

ANATOMY = IdeaAnatomy(
    id="aw2725qf", name="Alienware 27 4K Dual-Resolution (AW2725QF)", tagline="A 27-inch gaming monitor that can be two monitors",
    height=53, left_caption="The computer", right_caption="The player",
    kind_labels={"computer": "computers and their parts", "setting": "controls of the monitor", "panel": "the panel, enlarged", "person": "the player", "time": "time, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a 27-inch monitor for games, and it is two monitors in one. In one mode it shows a very sharp picture of over eight million dots, up to 180 times a second. Hold a small stick for two seconds and it "
               "shows a picture with a quarter of the dots, up to 360 times a second. No dot goes dark. Four of them act together as one. The graphics card then has half as much to draw. The processor has as much to do "
               "for each picture as before, and half the time for it.",
        plain="A gaming monitor with two modes. One is very sharp and shows up to 180 pictures a second. The other has a quarter of the dots and shows up to 360. The graphics card has less to do in the second, and the "
              "processor has more.",
        standard="The Alienware AW2725QF is a 4K monitor at up to 180 Hz and, after a two-second press, a 1080p monitor at up to 360 Hz. In the fast mode four dots of the panel show one dot of the picture. That is a quarter of the "
                 "dots twice as often, so half the drawing. A processor that needs 4 ms for each picture still gives only 250 a second.",
        technical="A dual-mode IPS panel: 2160p at 165 Hz, 180 overclocked, or 1080p at 330 Hz, 360 overclocked, by pixel doubling. Half the pixel rate in the fast mode, and half the CPU time per frame.",
        expert="AW2725QF: 2160p180 or 1080p360, 2 × 2 doubling. 1,493 against 746 Mpx/s; CPU budget 5.6 to 2.8 ms."),
    stats=[Stat(label="Sharp mode", value="3840 x 2160, up to 180 Hz"), Stat(label="Fast mode", value="1920 x 1080, up to 360 Hz"), Stat(label="As delivered", value="165 and 330 Hz"),
           Stat(label="Size", value="27 inches, 163 dots to the inch"), Stat(label="Sockets", value="two HDMI 2.1, one DisplayPort 1.4"), Stat(label="Price", value="$499.99")],
)
