"""The PN526 cut open along its length, and under it the three kinds of screen it meets.

The pen's own parts are drawn from left to right as they lie in the barrel. The
signals and the counter of months are drawn here and are not parts.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("pen", "pen", "The pen in hand, cut open along its length", (2, 2, 96, 15.5), dict(
        novice="The pen itself, 14 centimetres long and about as heavy as two sheets of paper. It has no ink. Everything it does is done by the signal from its tip.",
        standard="The pen, 14 cm long and 10 g with its battery. Three different pens lie here in turn; the parts are drawn as in the PN526.",
        expert="Pen body, 140 mm, about 10 g. PN5122W, PN579X and PN526 in turn.")),
    _r("tip", "body", "Tip", (4, 6, 10, 9.5), dict(
        novice="The point that touches the glass. It sends the signal, and the screen notices it a few millimetres before it lands. It wears down, and a spare comes in the box.",
        standard="The replaceable tip, which sends the signal. An AES screen notices it at a height of 5 to 10 mm.",
        expert="Replaceable nib with the transmitter. Hover 5 to 10 mm on AES."), parent="pen"),
    _r("pressure", "body", "Pressure sensor", (16, 6, 12, 9.5), dict(
        novice="Feels how hard the hand presses, in 4,096 steps, so that a line can be thin or thick.",
        standard="Measures the force on the tip in 4,096 steps. The figure travels with the signal.",
        expert="4,096 levels, sent in the pen's data."), parent="pen"),
    _r("signal-board", "board", "Board that makes the signal", (30, 6, 24, 9.5), dict(
        novice="A tiny circuit that decides what kind of signal the pen sends. This is the part in which one pen differs from another.",
        standard="The circuit that makes the signal. The kinds it knows are fixed when the pen is built: two in the older pens of this story, five in the PN526.",
        expert="Protocol engine. PN526: AES 1.0/2.0, WGP, USI 2.0, MPP 2.0."), parent="pen"),
    _r("button-low", "button", "Lower button", (56, 6, 9, 9.5), dict(
        novice="Hold it and the pen rubs out. On an older pen, holding both buttons together changes the kind of signal.",
        standard="Erases while it is held. On the older PN579X both buttons together, for two seconds, change the kind of signal.",
        expert="Erase. On PN579X, both buttons for 2 s toggle AES to MPP."), parent="pen"),
    _r("button-high", "button", "Upper button", (66, 6, 9, 9.5), dict(
        novice="Does what the right button of a mouse does.",
        standard="Opens the menu, like the right button of a mouse.",
        expert="Right-click."), parent="pen"),
    _r("battery", "cell", "Battery, under the cap", (77, 6, 19, 9.5), dict(
        novice="One AAAA battery, thinner than the AAA kind in a remote control. Not every shop has it. The cap at the end of the pen unscrews to change it.",
        standard="One AAAA cell under a screw cap. Dell gives it up to 12 months, and up to 8 with MPP.",
        expert="1 × AAAA. Up to 12 months, 8 on MPP."), parent="pen", gauge="right"),
    _r("sig-aes1", "signal", "AES 1.0", (2, 20, 12.5, 9), dict(
        novice="A kind of signal, from the company Wacom. Many older Dell laptops for business listen for it.",
        standard="Wacom's signal, first version. Drawn here, not a part.",
        expert="Wacom Active Electrostatic 1.0.")),
    _r("sig-aes2", "signal", "AES 2.0", (15.5, 20, 12.5, 9), dict(
        novice="The later version of the same company's signal.",
        standard="Wacom's signal, second version. Drawn here, not a part.",
        expert="Wacom Active Electrostatic 2.0.")),
    _r("sig-mpp", "signal", "MPP 2.0", (32, 20, 24, 9), dict(
        novice="Microsoft's kind of signal. It uses the battery up faster than the others do.",
        standard="Microsoft Pen Protocol. Dell gives the PN526 up to 8 months on it, against 12.",
        expert="Microsoft Pen Protocol 2.0; 8-month battery figure.")),
    _r("sig-usi", "signal", "USI 2.0", (60, 20, 18, 9), dict(
        novice="A kind that several companies agreed on together. Chromebooks use it.",
        standard="Universal Stylus Initiative, a kind agreed on by many makers and used on Chromebooks.",
        expert="Universal Stylus Initiative 2.0.")),
    _r("sig-wgp", "signal", "WGP", (82, 20, 16, 9), dict(
        novice="A fifth kind, also from Wacom. No laptop in this office listens for it, so it goes nowhere here.",
        standard="A further Wacom kind. Dell lists it beside AES; no laptop in this office uses it.",
        expert="WGP, listed by Dell as Wacom's. Unused in this fleet.")),
    *[_r(f"glass-{p}", "glass", f"Listens for {k}", (x, 33.5, w, 7), dict(
        novice=f"The touch layer behind the screen of {n} laptops. It is made to notice one kind of signal, {k}, and nothing else counts as a pen.",
        standard=f"The touch layer of {n} laptops, built to detect {k} and no other kind.",
        expert=f"{k} digitizer, {n} units."))
      for p, k, x, w, n in (("aes", "AES", 2, 26, "twelve"), ("mpp", "MPP", 32, 24, "another twelve"), ("usi", "USI", 60, 18, "six"))],
    _r("laptops-aes", "laptop", "12 laptops", (2, 42, 26, 13), dict(
        novice="The oldest dozen in the office. Green means that the pen writes on them, orange that they notice nothing.",
        standard="Twelve laptops with AES screens. Green: the pen writes. Orange: it is not noticed.",
        expert="12 × AES. Green inks, orange does not."), grid=[6, 2]),
    _r("laptops-mpp", "laptop", "12 laptops", (32, 42, 24, 13), dict(
        novice="A later dozen, bought from another part of the catalog. Their screens listen for Microsoft's kind.",
        standard="Twelve laptops with MPP screens, such as the Inspirons in Dell's support note.",
        expert="12 × MPP, for example Inspiron."), grid=[6, 2]),
    _r("laptops-usi", "laptop", "6 Chromebooks", (60, 42, 18, 13), dict(
        novice="Six small laptops that run Google's system. Their screens listen for USI.",
        standard="Six Chromebooks with USI screens.",
        expert="6 × USI Chromebook."), grid=[3, 2]),
    _r("months", "count", "Months on one battery", (82, 33.5, 16, 21.5), dict(
        novice="Not a part. It counts how long the pens have been in use since their batteries were new. The top is twelve months.",
        standard="A calendar, drawn here and not a part: months since the batteries were new, out of the 12 Dell gives at most.",
        expert="Elapsed months against the 12-month figure. Not hardware."), gauge="up"),
]

ANATOMY = IdeaAnatomy(
    id="pn526", name="Dell Pro Active Pen PN526", tagline="A battery pen that writes on laptop screens of several kinds",
    height=57, left_caption="Tip, and the oldest laptops", right_caption="End cap, and the calendar",
    kind_labels={"pen": "the pen", "body": "tip and sensor", "board": "signal board", "button": "buttons", "cell": "battery", "signal": "kinds of signal",
                 "glass": "listening layer of the screen", "laptop": "laptops", "count": "a calendar, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a pen for writing on a laptop's screen. It has no ink. Its tip sends out a weak signal, and the screen draws a line where it notices that signal. The trouble is that there are "
               "several kinds of signal, and each laptop listens for one. With a pen of another kind nothing happens at all, and the pen looks broken. This pen sends five kinds, so it works on "
               "laptops of different makes and ages. On one of the five its battery runs out sooner.",
        plain="A pen for laptop screens. Each screen listens for one kind of signal, and a pen of the wrong kind does nothing. This one sends five kinds. On one of them the battery lasts eight months "
              "and not twelve.",
        standard="The PN526 is a battery pen for laptops with a pen screen. Such a screen detects one kind of signal and ignores every other, without a message. The pen sends AES 1.0, AES 2.0, WGP, USI 2.0 and "
                 "MPP 2.0, so one model serves a mixed collection of laptops. The price is in the battery: up to 12 months, and up to 8 on MPP.",
        technical="AAAA-powered active pen, 4,096 levels, two buttons, AES 1.0/2.0, WGP, USI 2.0 and MPP 2.0. Digitizers detect a single protocol and fail silently on others. Battery: 12 months, 8 on MPP. No DDPM on USI or MPP.",
        expert="Five-protocol pen for mixed fleets. $39.99. 12 months on AAAA, 8 on MPP."),
    stats=[Stat(label="Kinds of signal", value="AES 1.0, AES 2.0, WGP, USI 2.0, MPP 2.0"), Stat(label="Battery", value="one AAAA, up to 12 months, 8 on MPP"),
           Stat(label="Pressure", value="4,096 steps"), Stat(label="Buttons", value="2"), Stat(label="Systems", value="Windows 10 and 11, ChromeOS"),
           Stat(label="Price", value="$39.99 on 2026-12-30")],
)
