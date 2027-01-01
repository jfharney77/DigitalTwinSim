"""The lamp on the left, the shutters before it, the picture you see, and the account of the light on the right."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("lamp", "glow", "The lamp", (2, 2, 12, 34), dict(
        novice="The one light behind the whole screen. It can be brighter or darker, but only everywhere at once. It is a large part of what a laptop's screen takes from the battery.",
        standard="The backlight, one for the whole screen. Its level is what the control changes.",
        expert="Global backlight, single zone."), gauge="up"),
    _r("shutters", "blind", "The shutters", (19, 2, 26, 34), dict(
        novice="A field of tiny shutters in front of the lamp. A real screen has millions of them, and a hundred are drawn here. Yellow is wide open, blue is half open, and a dark square is shut. Shut ones turn the light to warmth.",
        standard="The liquid crystal layer, drawn as 100 shutters. Yellow is wide open, blue half open, dark is shut. What they hold back turns to warmth.",
        expert="LC layer transmission per pixel: full, half, blocked."), grid=[10, 10]),
    _r("picture", "view", "What you see", (50, 2, 25, 34), dict(
        novice="The same hundred squares as your eye sees them. Yellow stands for white, blue for half as bright, and dark for black. In the film it is a moon over a mountain.",
        standard="The picture as it reaches the eye. Yellow is full white, blue is half as bright, dark is black.",
        expert="Resulting luminance per pixel: backlight times transmission."), grid=[10, 10]),
    _r("light", "account", "Where 100 parts go", (80, 2, 18, 50), dict(
        novice="Not a part. It adds up the light that the lamp could make: what reaches you in yellow, what the shutters swallow in orange, and what was never made in green.",
        standard="Drawn here, not a part: the lamp's 100 parts of light. Yellow arrives, orange is swallowed, green was never made.",
        expert="Light budget: delivered, absorbed, not generated.")),
    _r("control", "steer", "The control", (2, 41, 24, 11), dict(
        novice="The part that turns the lamp down. It gives the lamp as much as the brightest place in the picture needs and no more.",
        standard="Dynamic Backlight Control itself: it sets the lamp to what the brightest place needs.",
        expert="DBC loop, backlight follows peak.")),
    _r("switch", "steer", "The switch", (31, 41, 14, 11), dict(
        novice="Whether the control is on. On the XPS 13 9370 this is in the BIOS. On some older ones it needs a tool from Dell, and on some screens it can't be turned off at all.",
        standard="On the XPS 13 9370 a BIOS setting under Video. On earlier models a tool from Dell's support, and on their FHD screens there is no switch.",
        expert="BIOS toggle (9370), firmware utility (QHD+ on 9350, 9360, 9365), none on FHD.")),
    _r("brightest", "steer", "The brightest place", (50, 41, 25, 11), dict(
        novice="The one thing the control wants to know about the picture. One small white spot counts as much as a whole white page.",
        standard="What the control reads from the picture. A small white spot counts as much as a white page.",
        expert="Peak detector input.")),
]

ANATOMY = IdeaAnatomy(
    id="dynamic-backlight-control", name="Dynamic Backlight Control", tagline="A laptop's lamp that dims itself when the picture is dark",
    height=54, left_caption="Behind the screen", right_caption="Your eye",
    kind_labels={"glow": "the lamp", "blind": "the shutters", "view": "the picture", "account": "a count, not a part", "steer": "what controls the lamp"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A laptop's screen has one lamp behind it and millions of tiny shutters in front. In a dark film most shutters are shut, and the lamp burns for nothing. Dynamic Backlight Control turns the lamp down until it is just bright enough for "
               "the brightest place in the picture, and the picture stays the same. But one small white window needs the whole lamp, and then it has to jump up again. That is why some screens seem to grow darker and brighter by themselves. They aren't "
               "broken. They are saving power.",
        plain="When the picture is dark, the laptop turns down the lamp behind the screen to save power. As soon as something white appears, the lamp has to go up again, and people see the screen change by itself.",
        standard="Dynamic Backlight Control dims a laptop's lamp to what the brightest place in the picture needs. In a dark film half of the light may never be made, and the picture looks the same. Any white needs the whole lamp, so the brightness "
                 "moves when white and black meet. Dell calls that working as designed. On some models it can be switched off in the BIOS.",
        technical="Content-adaptive backlight on a single zone: level follows the peak pixel, and transmission is raised to compensate. No saving with full-white content. Visible pumping on mixed content. BIOS toggle on XPS 13 9370, utility or none "
                  "on earlier models.",
        expert="Peak-driven global dimming with pixel compensation. Saves on dark content only; pumps on mixed."),
    stats=[Stat(label="Described for", value="XPS 13 9350, 9360, 9365, 9370"), Stat(label="Switch", value="BIOS on the 9370"), Stat(label="On FHD screens", value="can't be turned off"),
           Stat(label="Dell's advice", value="leave it on"), Stat(label="How much it saves", value="not stated by Dell"), Stat(label="Relatives", value="Intel DPST, and a Windows 11 setting")],
)
