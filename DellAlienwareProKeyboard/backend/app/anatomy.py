"""The keyboard as a tank with two pipes. Not a cut through the real thing."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("battery", "tank", "The battery", (2, 2, 21, 50), dict(
        novice="The battery inside the keyboard, drawn as a tank. The green part is what is left. Dell doesn't say how large it is, so the map shows parts of a hundred.",
        standard="The rechargeable battery, as a tank from 0 to 100%. Its capacity isn't published on the pages read, and the sum doesn't need it.",
        expert="The cell, in percent. Capacity not published."), gauge="up"),
    _r("light-tap", "tap", "Light switch", (33, 9, 17, 17), dict(
        novice="The key that sets how bright the lights are, or turns them off. It has ten steps, and the keyboard comes set to the fifth.",
        standard="Brightness, in ten steps. The keyboard is delivered at step 5, which is half.",
        expert="RGB brightness, 10 levels, default 5.")),
    _r("lamps", "light", "Lamps under the keys", (60, 2, 38, 33.33), dict(
        novice="A small coloured lamp under every key. They have no part in typing. They are there to be seen, and to find a key in the dark.",
        standard="A coloured lamp under each key. The squares stand for them; the real number wasn't read.",
        expert="Per-key RGB LEDs. The number of squares is only a drawing."), grid=[12, 5]),
    _r("radio-tap", "tap", "Kind of radio", (33, 31, 17, 12), dict(
        novice="A switch for the way the keyboard talks to the computer: a quick radio for games, or Bluetooth, which takes less from the battery.",
        standard="The connection: 2.4 GHz with 1,000 reports a second, or Bluetooth.",
        expert="2.4 GHz at 1 kHz, or Bluetooth 5.1.")),
    _r("keys", "work", "Radio and keys", (60, 38, 38, 6.5), dict(
        novice="What a keyboard is for. It notices which key is pressed and sends the letter to the computer.",
        standard="Reading the keys and sending what was typed.",
        expert="Matrix scanning, controller and radio.")),
    _r("clock", "outside", "Hours since it was charged", (27, 46.5, 29, 5.5), dict(
        novice="A clock that counts the hours of use since the cable came off. It isn't a part of the keyboard.",
        standard="Hours of use since the last charge. Drawn here, not a part.",
        expert="Hours in use since charge. Not a part.")),
    _r("hands", "outside", "The hands on the keys", (60, 46.5, 38, 5.5), dict(
        novice="Whoever is typing. When the hands are away for a while, the lights can go out by themselves.",
        standard="The person typing. The keyboard turns its lights off after a while without them. Drawn here, not a part.",
        expert="User activity, which drives the lighting timeout. Not a part.")),
]

ANATOMY = IdeaAnatomy(
    id="aw-pro-kbd", name="Alienware Pro Wireless Gaming Keyboard", tagline="A keyboard without a cable, with a lamp under every key",
    height=54, left_caption="What there is", right_caption="What it is spent on",
    kind_labels={"tank": "battery", "tap": "switches", "light": "lamps", "work": "typing", "outside": "not a part of the keyboard"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a keyboard for people who play games. It has no cable, and a coloured lamp glows under every key. Sending letters to the computer takes very little from its battery. With the lamps off, one charge "
               "lasts 798 hours, which is more than a month without a break. With the lamps as they come out of the box it lasts 72 hours. So nine tenths of the battery goes into the glow and one tenth into typing.",
        plain="A keyboard without a cable, with coloured lamps under the keys. A charge lasts 72 hours with the lamps and 798 hours without them. That means nine tenths of the battery goes into light.",
        standard="The Alienware Pro Wireless is a gaming keyboard with a lamp under each key. Dell states up to 72 hours with the lights as delivered and up to 798 with the lights off, both over 2.4 GHz. In 40 hours radio and "
                 "keys take 5.0% of a charge and the lights 50.6%. So 91% of what is used goes into light. At full brightness it lasts about 30 hours.",
        technical="2.4 GHz at 1,000 reports a second, Bluetooth 5.1 or USB. 72 h at the default 50% brightness against 798 h unlit gives a lighting load ten times that of radio and scanning. 1,800 h over Bluetooth, unlit.",
        expert="RGB at 50% is 91% of the load: 72 h against 798 h. Unlit Bluetooth 1,800 h, full RGB about 30 h."),
    stats=[Stat(label="Lights as delivered", value="up to 72 hours"), Stat(label="Lights off", value="up to 798 hours"), Stat(label="Bluetooth, lights off", value="up to 1,800 hours"),
           Stat(label="Full brightness", value="about 30 hours, in a review"), Stat(label="Reports", value="1,000 a second by radio"), Stat(label="Charging", value="2 to 3 hours, in a review")],
)
