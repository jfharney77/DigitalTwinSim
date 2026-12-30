"""The screen on the left, the laptop on the right, and the charger that may go into either."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("screen", "screen", "The P1425 screen", (2, 2, 44, 32), dict(
        novice="A 14-inch screen on a small stand, thin enough to carry in a laptop bag. It has no battery and no power supply of its own.",
        standard="The P1425 portable monitor: 14 inches, 1920 x 1200, 0.62 kg with stand and cable. No battery and no power supply.",
        expert="P1425, 14-inch WUXGA, 0.62 kg, bus powered.")),
    _r("panel", "screen", "Panel and light", (4, 6, 12, 26), dict(
        novice="The picture itself and the lamp behind it. This is what uses the power: about 5 watts normally and 7 at full brightness.",
        standard="The panel and its backlight. 5.4 W in normal use, 7 W at most.", expert="Panel and backlight, 5.4 W typical, 7 W max."), parent="screen"),
    _r("power-path", "screen", "Power path", (21, 6, 10, 26), dict(
        novice="The part of the electronics that shares out the power. It keeps what the screen needs and offers the laptop a fixed amount of the rest.",
        standard="It takes what the panel needs and offers the laptop one of four fixed amounts, depending on the charger.",
        expert="PD pass-through: 65, 45, 30 or 7.5 W by adapter class."), parent="screen"),
    _r("port-out", "socket", "Port to the laptop", (36, 6, 8, 11), dict(
        novice="One of the two sockets. The cable to the laptop goes here. The picture comes in through it, and power can go through it in either direction.",
        standard="A USB-C port with picture and power, no USB data. Either of the two can take the laptop.", expert="USB-C, DP Alt Mode, PD, no USB data."), parent="screen"),
    _r("port-in", "socket", "Port for a charger", (36, 21, 8, 11), dict(
        novice="The other socket. A charger can be plugged in here, and then it feeds the screen and, through the screen, the laptop.",
        standard="The second USB-C port, on the other side of the screen. A charger here feeds both machines.", expert="Second USB-C, adapter input."), parent="screen"),
    _r("laptop", "laptop", "The laptop", (56, 2, 42, 32), dict(
        novice="An ordinary thin laptop. It is an example, not a particular model, and it uses 8 watts for office work.",
        standard="An example laptop that uses 8 W and has a 55 Wh battery. Not a particular model.", expert="Example host: 8 W load, 55 Wh.")),
    _r("laptop-port", "socket", "First USB-C port", (58, 6, 8, 11), dict(
        novice="The laptop's socket for the screen's cable.", standard="It sends the picture, and gives power to the screen or takes it from there.",
        expert="Host port, dual role."), parent="laptop"),
    _r("laptop-port-2", "socket", "Second USB-C port", (58, 21, 8, 11), dict(
        novice="A second socket on the laptop. If there is one, the charger can go straight in here. Not every laptop has a second socket that takes a charger.",
        standard="A second port that accepts a charger. Some laptops have none.", expert="Second PD sink port, if fitted."), parent="laptop"),
    _r("laptop-work", "laptop", "Doing its work", (72, 6, 10, 26), dict(
        novice="Everything in the laptop that uses power: the processor, its own screen and the rest.", standard="The laptop's own consumption, 8 W in the example.",
        expert="Host system load."), parent="laptop"),
    _r("laptop-battery", "laptop", "Laptop battery", (87, 6, 9, 26), dict(
        novice="The only battery in the whole picture. A plus means that it is being charged, and a minus means that it is being emptied.",
        standard="The only battery on the table. Plus: what is left over to charge it. Minus: what it has to pay.", expert="Net battery flow, signed."), parent="laptop"),
    _r("left-behind", "tally", "Not passed on", (2, 42, 26, 11), dict(
        novice="A tally, not a part. These are watts that the charger could give and nobody asks for. They are not lost as heat.",
        standard="A tally drawn here: the charger's rating less the two shares. It is not heat, only an offer that is never made.", expert="Unallocated adapter capacity. Not dissipation."), gauge="right"),
    _r("charger", "charger", "Charger", (34, 42, 32, 11), dict(
        novice="The block that goes in the wall socket. None comes with this screen. It can be plugged into the screen or into the laptop, and that choice is what this page is about.",
        standard="Any USB-C charger. None is in the box. It can go into the screen or into the laptop.", expert="USB-C PD adapter, not included.")),
    _r("laptop-share", "tally", "What the laptop can get", (72, 42, 26, 11), dict(
        novice="A tally, not a part. The filled part of the bar is the share of the charger that can reach the laptop.",
        standard="A tally drawn here: the laptop's share of the charger's rating.", expert="Host share of the adapter rating."), gauge="right"),
]

ANATOMY = IdeaAnatomy(
    id="p1425", name="Dell Pro P 14 Portable Monitor (P1425)", tagline="A 14-inch second screen for the bag, with no power of its own",
    height=55, left_caption="The screen", right_caption="The laptop it hangs on",
    kind_labels={"screen": "the screen", "socket": "USB-C sockets", "laptop": "the laptop", "charger": "charger", "tally": "a tally, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a light second screen to carry with a laptop. It is light because the heavy things were left out: it has no battery and no power supply. When there is no socket nearby, it lives on the laptop's battery. At a "
               "desk one charger can feed both, through the screen, and then the laptop gets noticeably less than the charger could give. Plugging the charger into the laptop instead gives it more, if it has a second socket.",
        plain="A light second screen without a battery or a power supply. It runs on the laptop's battery, or on a charger that feeds both. When the charger is plugged into the screen, the laptop gets less than it would directly.",
        standard="The P1425 is a 14-inch portable monitor of 0.62 kg with no battery and no power supply. A charger plugged into it feeds both machines, in fixed steps: from 90 W up to 65 go on to the laptop, from 65 up to 45 and from 45 up to "
                 "30. The step down is always larger than the 7 W the screen can use.",
        technical="Bus-powered 14-inch monitor, 7 W max. USB-C pass-through in fixed classes: 90 W in gives 65 out, 65 gives 45, 45 gives 30, under 30 gives 7.5. The gap exceeds the panel's own draw.",
        expert="7 W max, PD pass-through 65/45/30/7.5 W. The step exceeds the panel load; charge direct for full rate."),
    stats=[Stat(label="Weight", value="0.62 kg with stand and cable"), Stat(label="Picture", value="14 inches, 1920 x 1200, 60 Hz"), Stat(label="Brightness", value="400 nits"),
           Stat(label="Power", value="5.4 W in use, 7 W at most"), Stat(label="Passes on", value="65 W at most"), Stat(label="Sockets", value="2 USB-C, no USB data"), Stat(label="Price in the US", value="$259.99")],
)
