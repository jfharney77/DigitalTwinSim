"""A meeting table from above: chairs, a laptop, and the speakerphone on its cable.

Lengths along the table are to scale, 20 units of the map to a meter.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .engine import END, LEASH_M, MID, seat_at
from .facts import FACTS, SEATS_A_SIDE
from .leveling import L

UNITS_PER_M = 20
TABLE_X = 4


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


def _around(meters: float, y: float, w: float, h: float) -> tuple[float, float, float, float]:
    """A box centered at a place along the table."""
    return (round(TABLE_X + UNITS_PER_M * meters - w / 2, 2), y, w, h)


def _seat(side: str, i: int) -> IdeaRegion:
    n = i + 1 + (0 if side == "top" else SEATS_A_SIDE)
    where = "next to the door" if i == 0 else "in the middle" if i == 2 else "at the far end" if i == 4 else "between the end and the middle"
    return _r(f"{side}-{i + 1}", "seat", f"Seat {n}", _around(seat_at(i), 2 if side == "top" else 47, 14, 9.5), dict(
        novice=f"Chair number {n}, {where}. The figure is how far this person's head is from the speakerphone. Green is near, blue is further away, orange is too far.",
        standard=f"Seat {n}, {where}, with its distance to the speakerphone. Green is within 1.5 m, blue within 2.5, orange beyond.",
        expert=f"Seat {n}: distance to the disc. Green ≤ 1.5 m, blue ≤ 2.5 m, orange out."))


REGIONS = [
    *[_seat("top", i) for i in range(SEATS_A_SIDE)],
    _r("table", "table", "The table, 4.6 m long", (4, 14.5, 92, 29.5), dict(
        novice="A long meeting table, seen from above. The door is on the left. Its length is drawn to scale, and so are the places of the chairs.",
        standard="A table of 4.6 by 1.2 m. Lengths along it are to scale. Its depth and the devices on it are drawn larger than they are.",
        expert="4.6 × 1.2 m. Long axis to scale only.")),
    _r("laptop-end", "laptop", "Place at seat 1", _around(END, 18.5, 17, 7.5), dict(
        novice="The place in front of the first chair. If the laptop is here, the speakerphone can't get far from the door.",
        standard="The laptop's place at the end seat, 30 cm from the table's edge.",
        expert="Laptop at seat 1."), parent="table"),
    _r("laptop-mid", "laptop", "Place at seat 3", _around(MID, 18.5, 17, 7.5), dict(
        novice="The place in front of the middle chair. From here the speakerphone reaches both ends of the table.",
        standard="The laptop's place at the middle seat.",
        expert="Laptop at seat 3."), parent="table"),
    _r("disc-end", "disc", "Speakerphone", _around(END + LEASH_M, 31.5, 17, 9.5), dict(
        novice="As far as the speakerphone gets when the laptop sits at the end. It is a flat round thing, as wide as a saucer and as thick as three fingers are wide.",
        standard="Where the SP325 lies on a tight cable from the end seat, 1.19 m along the table. The real one is 12.5 cm across.",
        expert="Disc at 1.19 m, cable taut."), parent="table"),
    _r("disc-mid", "disc", "Speakerphone", _around(MID, 31.5, 17, 9.5), dict(
        novice="The middle of the table. The one with the cable gets here only if the laptop sits in the middle. The wireless one can always lie here.",
        standard="The best place, 2.3 m from either end. Used by the SP325 from the middle seat and by the wireless model from anywhere.",
        expert="Disc at 2.3 m, centered."), parent="table"),
    _r("power", "meter", "Where its power comes from", (66, 23, 27, 13), dict(
        novice="Not a thing on the table. It shows what keeps the speakerphone going: the laptop at the other end of the cable, or a battery that somebody has to charge.",
        standard="Drawn here, not a part. The SP325 is fed by the laptop. The wireless model has a battery, and the bar shows how full it is.",
        expert="Power source: bus or battery. An indicator, not hardware."), gauge="right", parent="table"),
    *[_seat("bottom", i) for i in range(SEATS_A_SIDE)],
]

ANATOMY = IdeaAnatomy(
    id="sp325", name="Dell Pro 3 Wired Speakerphone SP325", tagline="A speakerphone for the meeting table that hangs on the laptop",
    height=58.5, left_caption="The end by the door", right_caption="The far end",
    kind_labels={"seat": "people at the table", "table": "the table", "laptop": "places for the laptop", "disc": "places for the speakerphone", "meter": "a reading, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A speakerphone lies on a meeting table and lets people elsewhere hear everyone in the room. This one has no battery. It gets its power from a laptop, so it is never empty. But its cable is only 75 centimeters long, and it "
               "hears up to 2.5 meters. If the laptop's owner sits at the end of a long table, the speakerphone is at the end too, and the people at the other end are too far away. The cure costs nothing: the person with the laptop sits in the middle.",
        plain="A speakerphone with a short cable and no battery. It is never empty, and it always lies near the laptop. At a long table the laptop has to be in the middle, or the people at one end aren't heard.",
        standard="The Dell Pro 3 Wired Speakerphone SP325 is powered by the laptop through 75 cm of cable and picks up voices up to 2.5 m away. At a table for ten with the laptop at the end seat, two people are 3.0 m away and out of reach. "
                 "With the laptop at the middle seat nobody is. A wireless model can lie anywhere, on the days when somebody has charged it.",
        technical="Bus-powered USB speakerphone, 0.75 m cable, 2.5 m stated pickup. Laptop at seat 1 of 5 puts the disc at 1.19 m and leaves two seats at 3.0 m. At seat 3 the worst case is 1.97 m. With seven a side, no laptop position covers the table.",
        expert="0.75 m tether, 2.5 m pickup, no battery. Coverage is a function of the laptop's seat up to 6 a side."),
    stats=[Stat(label="Cable", value="75 cm, USB-C, adapter for USB-A"), Stat(label="Hears", value="up to 2.5 m, by Dell's sheet"), Stat(label="Battery", value="none"), Stat(label="Microphones", value="4, in all directions"),
           Stat(label="Size", value="125 mm across, 39 mm deep"), Stat(label="Weight", value="about 295 g"), Stat(label="Protection", value="IP64, dust and splashes"), Stat(label="Warranty", value="3 years")],
)
