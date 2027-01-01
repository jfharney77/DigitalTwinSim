"""A monitor with its back open: one power supply, two ways out, and a button that ends one of them."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("meter", "count", "Meter in the wall", (2, 2, 20, 13), dict(
        novice="A small meter between the wall and the monitor. It shows how much electricity flows at this moment. It doesn't come with the monitor.",
        standard="Drawn here, not a part: what the monitor draws from the wall, for itself and for whatever it feeds.",
        expert="Wall draw, conversion losses not counted.")),
    _r("button", "control", "Button on the front", (2, 18.5, 20, 10), dict(
        novice="The button with which you turn off the monitor. It puts out the picture. It doesn't say anything to the cable, unless the line in the menu is set that way.",
        standard="The power button. It puts out the picture. What becomes of the cable is decided by the line in the menu.",
        expert="Panel power. Port behavior follows the OSD setting.")),
    _r("menu", "control", "Menu: USB-C charging", (2, 32, 20, 10), dict(
        novice="A line in the menu that you call up on the screen. It says whether the laptop is still charged when the monitor is off. Most people never see it.",
        standard="The line USB-C charging under Personalize, with On in Off Mode and Off in Off Mode. It works only for the time when the monitor is dark. How a new monitor is set isn't in the pages that were read.",
        expert="OSD, Personalize, USB-C Charging: On or Off in Off Mode.")),
    _r("monitor", "case", "The monitor, seen from behind", (29, 2, 44, 40), dict(
        novice="The housing of the monitor. There are two things in it that need electricity: the lamp behind the picture, and the socket for the laptop.",
        standard="The housing. Behind the panel sits one power supply with two ways out.",
        expert="P2724DEB figures.")),
    _r("supply", "inside", "Power supply", (31, 7, 17.5, 33), dict(
        novice="The part that turns electricity from the wall into what the lamp and the laptop need. It is far larger than the lamp alone would need, up to 210 watts.",
        standard="One supply for everything. The guide gives 210 W as the most that the monitor draws, for a picture that needs 26.",
        expert="Internal PSU, 210 W max draw."), parent="monitor"),
    _r("lamp", "inside", "Lamp and picture", (55, 7, 16, 14), dict(
        novice="What you see of a monitor: the picture and the lamp behind it. This is what the button turns off.",
        standard="The panel with its backlight, 26 W while it shows a picture. The button ends this.",
        expert="Panel and backlight, 26 W on."), parent="monitor"),
    _r("socket", "inside", "USB-C socket", (55, 26, 16, 14), dict(
        novice="The socket for the one cable to the laptop. The picture comes in here, and electricity goes out. It can be live while the screen is dark.",
        standard="The USB-C port to the laptop. It takes the picture in and gives power out, also in the dark if the menu line allows it.",
        expert="USB-C upstream with power delivery."), parent="monitor"),
    _r("label", "paper", "On the label", (80, 2, 18, 18), dict(
        novice="The sheet with the numbers. 0.3 watts when it is off is true. It was measured on a monitor with nothing plugged in.",
        standard="0.3 W off, 26 W with a picture, 210 W at most. The first two are for the monitor by itself.",
        expert="Spec sheet: 0.3 / 26 / 210 W.")),
    _r("laptop", "laptop", "Laptop on the cable", (80, 24, 18, 18), dict(
        novice="The laptop that gets its electricity from the monitor. At night it may be shut down, asleep or wide awake, and the monitor doesn't know which.",
        standard="A laptop without a charger of its own. In this story it takes 30 W by day and 15 W if it stays awake at night.",
        expert="Assumed load: 30 W day, 15 W awake at night.")),
    _r("hours", "count", "24 hours, one square each", (2, 46.5, 48, 13), dict(
        novice="One square for each hour from ten in the morning to ten the next morning. Yellow has a picture. Blue is dark, and the cable is live. Grey is dark, and nothing is on the cable.",
        standard="Drawn here, not a part: one cell for each hour. Yellow has a picture, blue is dark with power on the cable, grey is dark without.",
        expert="Hours by state: panel on, port live, all idle."), grid=[24, 1]),
    _r("day", "count", "From the wall in 24 hours", (54, 46.5, 19, 13), dict(
        novice="What the meter has counted after a day and a night. A watt-hour is one watt for one hour.",
        standard="Drawn here, not a part: the day's energy in watt-hours. A full bar is 700.",
        expert="Daily energy, full scale 700 Wh."), gauge="right"),
    _r("battery", "laptop", "Its battery next morning", (80, 46.5, 18, 13), dict(
        novice="How full the laptop's battery is when its owner comes back. In this story it holds 60 watt-hours.",
        standard="The laptop's battery, 60 Wh in this story, as it is found in the morning.",
        expert="60 Wh pack, state in the morning."), gauge="right"),
]

ANATOMY = IdeaAnatomy(
    id="monitor-off", name="USB-C hub monitor", tagline="A monitor that is a power supply as well, and a button for half of it",
    height=61.5, left_caption="The wall", right_caption="The laptop",
    kind_labels={"count": "measured, not a part", "control": "what you can set", "case": "the housing", "inside": "inside the monitor", "paper": "what the guide says", "laptop": "the laptop"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Some monitors have a cable that does everything for a laptop: it takes the picture over and charges the battery at the same time. So there is a large power supply in such a monitor. When you press the button in the evening, "
               "the picture goes out, but the power supply may go on feeding the laptop all night. That is handy if the battery should be full in the morning, and a waste if the laptop is awake for nothing. There is a line in the "
               "monitor's menu for it. But if you turn that off, a laptop that stays awake is empty in the morning.",
        plain="Pressing the button turns off the picture and not always the cable. The monitor can go on charging the laptop all night. A line in its menu decides that. Shutting down the laptop in the evening helps more than either setting.",
        standard="A USB-C hub monitor is a lamp and a power supply in one housing. The P2724DEB uses 0.3 W when it is off, if nothing is plugged in. With a laptop on its cable it can go on feeding that while the screen is dark. A "
                 "menu line turns this off, and then a laptop that stays awake runs its battery flat. What helps is a laptop that really sleeps or is shut down.",
        technical="USB-C power delivery in off mode is an OSD setting, On or Off in Off Mode. It has no effect while the panel is on. With Power Button Sync laptops it is fixed at On on the P2425HE, and the button also puts the laptop to rest. "
                  "P2724DEB: 0.3 W off, 26 W on, 210 W max.",
        expert="Panel off is not port off. Night load is the laptop's; fix its sleep state before touching the OSD setting."),
    stats=[Stat(label="Off, with nothing plugged in", value="0.3 W (P2724DEB)"), Stat(label="With a picture", value="26 W"), Stat(label="At most", value="210 W, all sockets loaded"),
           Stat(label="Charging when off", value="a line in the menu"), Stat(label="Charging while the picture is on", value="can't be turned off"), Stat(label="Laptop power", value="up to 90 W (U2724DE)")],
)
