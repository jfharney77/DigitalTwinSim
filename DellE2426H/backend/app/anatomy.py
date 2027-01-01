"""The back of the monitor, what is inside it and the screen, drawn as blocks, with twelve points under a glass."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("pc", "client", "Computer", (2, 2, 12, 39), dict(
        novice="Whatever is plugged into the monitor. It may be a new laptop, or a measuring machine from 2008 that has nothing but the blue socket. The word in the block says what it is "
               "showing.",
        standard="The source of the picture, not a part of the monitor. The reading says what is on its screen, which matters for Auto Adjust.",
        expert="Video source. The reading is the displayed content.")),
    _r("displayport", "ports", "DisplayPort", (19, 2, 13, 7), dict(
        novice="A modern socket. Every point of the picture arrives here as a number.",
        standard="A digital input, up to 120 pictures a second. Clock and phase have no effect on it.",
        expert="DP 1.4, FHD at 120 Hz.")),
    _r("hdmi", "ports", "HDMI", (19, 12, 13, 7), dict(
        novice="The socket that televisions have too. It brings numbers, just as DisplayPort does.",
        standard="The other digital input, version 1.4, up to 120 pictures a second here.",
        expert="HDMI 1.4, FHD at 120 Hz.")),
    _r("vga", "ports", "VGA (blue)", (19, 23, 13, 8), dict(
        novice="The old socket with fifteen holes. It brings three waves, for red, green and blue, and a small push at the start of each line. It brings no numbers.",
        standard="The analog input: a voltage for each colour and a pulse at the start of each line. It says nothing about how many points there are. Up to 60 pictures a second.",
        expert="15-pin analog RGB, H and V sync, FHD at 60 Hz.")),
    _r("stand", "mount", "Stand and power", (19, 35, 13, 6), dict(
        novice="The foot and the socket for electricity. The screen tips forwards and backwards on it, and nothing more.",
        standard="A stand that tilts only, and the power socket. The sister model E2426HS has one that goes up and down.",
        expert="Tilt-only stand, VESA 100 mm, internal supply.")),
    _r("clock", "scaler", "Beats in a line", (36, 12, 17, 7), dict(
        novice="The monitor's own clock. It has to tick exactly as often in a line as the computer's did, and nobody tells it how often that was. In the menu it is called Pixel Clock.",
        standard="How many pieces the monitor cuts a line into, pauses included. In the menu it is Pixel Clock, the coarse setting. Right is 2,200.",
        expert="Pixel Clock: total samples per line. Correct value 2,200.")),
    _r("moment", "scaler", "Moment of the cut", (36, 23, 17, 8), dict(
        novice="When exactly the monitor looks at the wave, within each point. In the middle of the flat part is best. In the menu it is called Phase.",
        standard="When within a point the cut comes. In the menu it is Phase, the fine setting. It moves all cuts of a line by the same amount.",
        expert="Phase: sampling offset within the pixel period.")),
    _r("auto", "control", "Auto Adjust", (36, 35, 17, 6), dict(
        novice="A button in the menu. It lets the monitor try different cuts and keep the sharpest. It needs something sharp on the screen to go by.",
        standard="The menu entry that searches for clock, phase and position by itself. It works with the VGA socket only, and it needs edges in the picture.",
        expert="Auto-tune for clock, phase and position; VGA only; content-dependent.")),
    _r("screen", "display", "The screen", (57, 2, 41, 39), dict(
        novice="What you see. Each little block stands for 40 points side by side. Green ones are clean, orange ones are blurred.",
        standard="The panel, 1,920 points across. Every cell is 40 points wide and coloured by what most of them are: green clean, orange blurred.",
        expert="FHD IPS panel. 40 pixels per cell: green clean, orange soft."), grid=[48, 8]),
    _r("glass", "signal", "Twelve points from across one line, under a glass", (2, 45, 96, 13), dict(
        novice="Not a part. It is a magnifying glass over twelve of the 1,920 points. Upper row: what the cable brings, blue where it holds still and dark where it changes. Lower row: the moment of "
               "each cut, yellow if it falls on blue and orange if it falls on dark.",
        standard="Drawn here, not a part. The upper row shows the wave, blue where it has settled and dark where it changes. The lower row marks each cut: yellow on a settled part, orange on a "
                 "change. The twelve are 160 points apart, so a slow drift can be seen.",
        expert="Twelve pixels, 160 apart, in quarter-pixel cells. Top: settled or transition. Bottom: sample instant."), grid=[48, 2]),
]

ANATOMY = IdeaAnatomy(
    id="e2426h", name="Dell Pro 24 Monitor E2426H", tagline="A 24-inch office monitor that still has the old blue socket",
    height=60, left_caption="The computer and its cable", right_caption="What you see",
    kind_labels={"client": "the computer", "ports": "sockets", "mount": "stand and power", "scaler": "settings for the blue socket", "control": "a button in the menu", "display": "the screen",
                 "signal": "a magnifying glass, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="An ordinary office monitor with three sockets for a picture. Two are modern and bring every point as a number. The third is the old blue one, and it brings only a wave. The "
               "monitor has to cut that wave into 1,920 points by itself, without being told where one begins. If its count is wrong by two in 2,200, parts of the picture are blurred, in upright "
               "bands. If it cuts at the wrong moment, everything is. A button in the menu puts it right, as long as there is something sharp on the screen.",
        plain="A 24-inch monitor with two modern sockets and the old blue one. Over the blue cable it has to guess where each of 1,920 points begins. A small mistake blurs parts of the "
              "picture, and Auto Adjust can mend it.",
        standard="The E2426H is a 23.8-inch, 1,920 x 1,080 office monitor with DisplayPort, HDMI and VGA. Over VGA a line arrives as a voltage, and the monitor cuts it into points with its own "
                 "clock. A count that is off by two leaves two upright bands of blur. A wrong moment blurs every point. Auto Adjust searches for both, and needs a picture with edges.",
        technical="FHD IPS, DP 1.4 and HDMI 1.4 at 120 Hz, VGA at 60 Hz. Analog input is sampled at 2,200 clocks a line; clock error of n gives about 0.87 n beat bands across the active area, "
                  "phase error gives uniform softness.",
        expert="23.8-inch FHD with a VGA input. Clock error: bands. Phase error: uniform blur. Auto-tune needs edges."),
    stats=[Stat(label="Screen", value="23.8 inches, 1,920 x 1,080"), Stat(label="Sockets", value="DisplayPort, HDMI, VGA"), Stat(label="Over DisplayPort or HDMI", value="up to 120 pictures a second"),
           Stat(label="Over VGA", value="up to 60 pictures a second"), Stat(label="Beats in a line", value="2,200, of which 1,920 are points"), Stat(label="Brightness", value="300 nits"),
           Stat(label="Stand", value="tilts only")],
)
