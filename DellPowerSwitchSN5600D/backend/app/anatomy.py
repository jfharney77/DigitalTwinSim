"""Two racks side by side: four switches with cords, and four on a bar."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, SHELF_SUPPLIES, SWITCHES
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_CORDED = dict(
    novice="An ordinary SN5600: a network switch with 64 very fast sockets, and two power supplies of its own at the back. It weighs 23.5 kilograms.",
    standard="An SN5600: 64 cages of 800 Gb/s, 51.2 Tb/s, four fans and two supplies. 23.5 kg, and 940 W typical with copper cables.",
    expert="SN5600, 2U, 64 × 800G, 1+1 PSUs, 3+1 fans, 23.5 kg.")
_BARRED = dict(
    novice="The same switch without power supplies. A plug at the back goes straight onto the bar. It weighs 18.5 kilograms, five less.",
    standard="An SN5600D: the same 64 cages, chip and four fans, with one plug for the bar where the supplies would be. 18.5 kg, and the same 940 W.",
    expert="SN5600D, 2U, 64 × 800G, 48 V bus bar plug, no PSU, 3+1 fans, 18.5 kg.")
_SUPPLY = dict(
    novice="One of the two power supplies inside this switch. It turns wall power into what the switch can use. One is enough, and the second is there in case.",
    standard="One of the switch's two supplies. Either carries the whole switch, and one can be pulled while the other works.",
    expert="PSU, 1+1, 220 to 240 V.")

#: The left wall is a little taller than the switches, so that its eight cords run straight across.
_Y = [5 + 13 * i for i in range(SWITCHES)]

REGIONS = [
    _r("wall-left", "outlets", "Wall power", (2, 1.2, 7, 57.6), dict(
        novice="The outlets of the room. Every supply on this side has its own cord to one of them, eight cords in all.",
        standard="Outlets of 220 to 240 V. Eight cords go from here, two to a switch, and they can go to different circuits.",
        expert="High-line AC, A and B feeds, eight cords.")),
    *[_r(f"supply-{i + 1}{s}", "own-supply", f"Supply {s.upper()}", (14, _Y[i] + 5.75 * j, 8, 5.25), _SUPPLY) for i in range(SWITCHES) for j, s in enumerate("ab")],
    *[_r(f"corded-{i + 1}", "corded", f"SN5600 no. {i + 1}", (26, _Y[i], 18, 11), _CORDED) for i in range(SWITCHES)],
    *[_r(f"barred-{i + 1}", "barred", f"SN5600D no. {i + 1}", (52, _Y[i], 18, 11), _BARRED) for i in range(SWITCHES)],
    _r("bus-bar", "bar", "The bar", (75, 1.2, 6, 57.6), dict(
        novice="A thick metal rail that runs down the back of the rack. Everything in the rack that is made for it plugs straight on, and all of it lives or dies with the bar.",
        standard="The rack's bus bar, about 48 volts of direct current. Whatever is clipped to it needs no supply of its own. It is one conductor, and so one thing that can fail for everybody.",
        expert="48 V DC bus bar, 40 to 60 V at the switch. Single failure domain.")),
    _r("wall-right", "outlets", "Wall power", (86, 1.2, 12, 7), dict(
        novice="The outlets that feed the shelf. In this rack only the shelf is plugged into the wall.",
        standard="The rack's own feed. It goes to the shelf and to nothing else.",
        expert="AC feed to the shelf.")),
    _r("shelf", "shelf", "Power shelf", (86, 12.2, 12, 22.8), dict(
        novice="One shelf at the back of the rack with six big supplies. They share the work, and any of them can stand in for any other.",
        standard="Dell's 33 kW shelf: six supplies of 5,500 W that feed the bar together. In this story four are enough for everything on the bar, which leaves two to spare.",
        expert="33 kW shelf, 6 × 5.5 kW, load-shared. N = 4 here."), grid=[2, SHELF_SUPPLIES // 2]),
    _r("rest", "rest", "The rest of the rack", (86, 38.4, 12, 20.4), dict(
        novice="Everything else that hangs on the same bar, most of all the servers. The switches share the shelf with them, and share its bad days too.",
        standard="The servers and whatever else is on the bar. 18 kW in this story, a figure of the twin's own. It decides how many supplies in the shelf are spare.",
        expert="Other bus bar load, 18 kW, illustrative.")),
]

ANATOMY = IdeaAnatomy(
    id="sn5600d", name="PowerSwitch SN5600D", tagline="A 64-port 800 Gb/s switch without a power supply",
    height=60, left_caption="SN5600: supplies of its own", right_caption="SN5600D: fed by the rack's bar",
    kind_labels={"outlets": "wall power", "own-supply": "a switch's own supply", "corded": "the switch with supplies", "barred": "the switch without", "bar": "the rack's bar",
                 "shelf": "supplies for the whole rack", "rest": "other machines on the bar"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a very fast network switch with something missing. An ordinary switch has two power supplies, so that one can fail. In some racks that is the same job done twice, because "
               "a shelf at the back already makes the power and a metal bar hands it to every machine. The SN5600D leaves its supplies out and plugs onto the bar. It is five kilograms "
               "lighter, and a broken supply is no longer its problem. But if the bar goes off, every switch on it goes dark in the same moment.",
        plain="A fast network switch with no power supply of its own. It plugs onto a metal bar that feeds the whole rack. Small failures no longer touch it, and one big one takes every switch on "
              "the bar.",
        standard="The PowerSwitch SN5600D is the SN5600 without its two supplies: 64 cages of 800 Gb/s, 940 W typical, and 18.5 kg in place of 23.5. It takes 48 volts from the bar of a rack whose "
                 "shelf of supplies serves everything in it. Supplies can fail in the shelf and no switch notices. When the bar is off, all of them are dark.",
        technical="64 × 800G on a 48 V bus bar, 40 to 60 V, no PSU, 3+1 fans. Pooled spares in the shelf replace 1+1 in every box, and the bar becomes one shared failure domain.",
        expert="SN5600 minus its PSUs: 48 V bus bar, 18.5 kg. Pooled redundancy, single failure domain."),
    stats=[Stat(label="Cages", value="64 × 800 Gb/s"), Stat(label="Speed", value="51.2 Tb/s"), Stat(label="Power supplies", value="none"),
           Stat(label="Takes", value="48 V, from 40 to 60, off a bar"), Stat(label="Power", value="940 W typical with copper cables"),
           Stat(label="Weight", value="18.5 kg; the SN5600 is 23.5 kg"), Stat(label="Fans", value="4, one may fail"), Stat(label="Packet buffer", value="160 MB"),
           Stat(label="Rack", value="19-inch MGX, or 21-inch with a tray")],
)
