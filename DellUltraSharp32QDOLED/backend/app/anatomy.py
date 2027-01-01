"""One monitor from the front, and the studio of twelve that it belongs to.

A desk is dark until somebody or something has checked its screen. Green was
checked and is right, orange was checked and is off.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("monitor", "monitor", "Screen 3, seen from the front", (2, 2, 45, 42), dict(
        novice="One of the twelve monitors, drawn large. The lower edge is drawn much thicker than it is, to show what sits in it.",
        standard="One U3226Q from the front. The lower edge is drawn far thicker than it is.", expert="U3226Q, front. Bezel not to scale.")),
    _r("panel", "panel", "The picture: 32 inches, 4K", (3.5, 5.8, 42, 17.5), dict(
        novice="The part you look at. Each dot makes its own light, which gives deep black and strong color. Dots like these change slowly with use.",
        standard="A QD-OLED panel in which each dot gives its own light. That makes for strong colors, and for slow change with use.", expert="31.5-class 4K QD-OLED, 300 nit typical, 1,000 peak."),
       parent="monitor"),
    _r("schedule", "scheduler", "Schedule", (3.5, 26.2, 11, 16.3), dict(
        novice="The clock that decides when to measure: after every 200 hours of use, or every day, week, month or quarter. It can also ask you first.",
        standard="Every 200 hours, or daily, weekly, monthly or quarterly. It starts by itself in standby, or asks first.", expert="Scheduler: 200 h or calendar, standby or prompt."),
       parent="monitor"),
    _r("spot", "sample", "The spot it reads", (17.5, 26.2, 14, 6), dict(
        novice="The one small place on the glass, near the bottom, that the meter can see. It can't tell you anything about the corners.",
        standard="One point near the bottom of the picture. The meter sees this and nothing else of the panel.", expert="Single measurement patch, bottom center."), parent="monitor"),
    _r("meter", "sensor", "The meter", (17.5, 35.5, 14, 7), dict(
        novice="A tiny eye for color that lives in the lower edge. To measure, it swings out in front of the glass. Then it folds away again.",
        standard="A colorimeter in the lower edge. It swings out to measure and folds back in. It needs 20 or 30 minutes to warm up.", expert="Integrated colorimeter, pivoting, 20 or 30 min warm-up."),
       parent="monitor"),
    _r("results", "store", "Results", (34.5, 26.2, 11, 16.3), dict(
        novice="The corrections are kept in the monitor. They stay with it, whichever computer you plug in.", standard="Corrections are stored in the monitor, so they hold for any computer connected "
        "to it.", expert="Calibration stored on board, host-independent."), parent="monitor"),
    _r("studio", "room", "The studio, from above: a square is a screen", (53, 2, 45, 27), dict(
        novice="The room with its twelve desks. A dark square is a screen nobody has checked. Green ones are right, orange ones are off. Drawn here, not a part of the monitor.",
        standard="Twelve desks with a U3226Q on each. Dark means not checked, green right, orange off. Drawn here, not a part.", expert="12 seats. Dark: unverified."), grid=[4, 3]),
    _r("list", "report", "What the studio can say about its screens", (53, 33.5, 45, 10.5), dict(
        novice="The answer you could give a customer who asks whether the colors are right. The bar shows how many of the twelve screens were checked. Drawn here, not a part.",
        standard="What the studio knows in the morning. The bar is the share of screens that were checked. Dell's software can gather this from many monitors.",
        expert="Fleet status, as from Dell Color Management."), gauge="right"),
    _r("person", "operator", "Someone with a hand-held meter", (2, 48, 45, 8), dict(
        novice="The colleague with the hand-held meter from the drawer, an hour for each screen. Not a part of the monitor.",
        standard="A person with a hand-held meter and a laptop, about an hour for each screen in this story. Not a part of the monitor.", expert="Operator with a reference instrument, 1 h per unit.")),
    _r("stand", "mount", "Stand", (53, 48, 21, 8), dict(
        novice="It lifts, tilts and turns the screen, also onto its side. On its side the meter does not work.",
        standard="Height, tilt, swivel and pivot. Upright, the calibration is not supported.", expert="Full-motion stand. No calibration in portrait.")),
    _r("ports", "ports", "Ports and hub", (77, 48, 21, 8), dict(
        novice="The sockets for computers and other things. One cable can carry the picture and data for a laptop.",
        standard="Thunderbolt 4, two HDMI 2.1, DisplayPort 1.4, network and USB.", expert="TB4, 2 × HDMI 2.1, DP 1.4, RJ45, USB hub.")),
]

ANATOMY = IdeaAnatomy(
    id="u3226q", name="UltraSharp 32 4K QD-OLED U3226Q", tagline="A studio monitor that measures its own colors at night",
    height=58, left_caption="One monitor, up close", right_caption="The studio it stands in",
    kind_labels={"monitor": "the monitor", "panel": "picture", "scheduler": "schedule", "sample": "the measured spot", "sensor": "color meter", "store": "stored corrections",
                 "room": "the studio, not a part", "report": "what is known", "operator": "a person, not a part", "mount": "stand", "ports": "ports"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a monitor for people who need exact colors, such as film editors. Every screen changes its colors slowly, and people don't notice. Usually someone has to go "
               "round with a small meter and check them one by one, so it's done too seldom. This monitor has such a meter hidden in its lower edge. At night it swings out, measures "
               "the screen and corrects it. The colors are no better than a careful person would get. But by morning every screen has been checked, and nobody had to think of it.",
        plain="A monitor for color work with a small meter built into its lower edge. It checks and corrects itself at night. The gain is that no screen is forgotten.",
        standard="The UltraSharp U3226Q is a 32-inch 4K monitor with a color meter in its lower edge. On a schedule, in standby, it measures one spot on its panel and corrects itself if it is "
                 "off. The result is no better than careful work by hand. What it saves is the round that nobody makes. It does not work with the screen upright, and the meter itself "
                 "needs an occasional check against a better one.",
        technical="31.5-class 4K QD-OLED with an integrated pivoting colorimeter, 20 to 30 min warm-up, 6 or 30 min calibration, scheduled in standby. Auto Recalibrate acts above Delta E 2000 of 2 and "
                  "stops after three attempts. Single-point measurement, landscape only.",
        expert="Scheduled self-validation and recalibration. Buys coverage across a fleet, not accuracy. Single patch, landscape only."),
    stats=[Stat(label="Price", value="$2,599.99"), Stat(label="Schedule", value="200 hours, or daily to quarterly"), Stat(label="Warm-up", value="20 or 30 minutes"),
           Stat(label="Calibration", value="about 6 or 30 minutes"), Stat(label="Corrects itself", value="above Delta E 2, at most 3 tries"), Stat(label="Upright", value="not supported"),
           Stat(label="Measures", value="one spot at the bottom")],
)
