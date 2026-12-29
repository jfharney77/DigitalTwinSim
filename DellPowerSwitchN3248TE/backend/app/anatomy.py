"""Eight N3248TE-ON switches one above the other, seen from behind, with the sockets they serve.

Each row of the socket grid stands beside its switch: 48 sockets to a row. The
eighth cable is drawn as a tag at the left, with its two ends running to the last switch and the first.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, MOST_SWITCHES, SOCKETS, SWITCHES
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_TOP, _PITCH, _TALL = 5.9, 6.6, 4.6
_SWITCH = dict(
    novice="One of the eight switches, a flat box with 48 sockets for desks. Yellow means that it follows the first boss, blue that it follows another one. Grey is out of order. "
           "At its back are two fast ports for the cables that join it to its neighbours.",
    standard="One N3248TE-ON: 48 ports of 1 Gb/s for desks, four of 10 Gb/s, and two of 100 Gb/s at the back for joining. Yellow follows the first boss, blue another.",
    expert="N3248TE-ON, 48 × 1GbE, 4 × SFP+, 2 × QSFP28 stacking.")

REGIONS = [
    _r("eighth-cable", "ringcable", "The eighth cable", (2, 15, 8, 32.6), dict(
        novice="A cable from the last switch back up to the first. While everything works it seems to do nothing. When another cable breaks, it is the way round.",
        standard="The long cable that closes the ring, from switch 8 back to switch 1. It matters only when another cable or a switch in the middle fails.",
        expert="Ring-closing stacking link, unit 8 to unit 1.")),
    *[_r(f"switch-{i}", "stack", f"Switch {i}", (16, round(_TOP + _PITCH * (i - 1), 2), 21, _TALL), _SWITCH) for i in range(1, SWITCHES + 1)],
    _r("sockets", "desk", "384 sockets at the desks", (41, 2, 37, 56.3), dict(
        novice="The sockets in the office, 48 for each switch, each row beside the switch it belongs to. They are coloured by the boss they are under.",
        standard="8 × 48 sockets at the desks, one row to a switch, coloured by who is in charge of that switch.", expert="384 access ports by master."), grid=[SOCKETS, SWITCHES]),
    _r("plate-1", "address", "Address of the first boss", (82, 2, 16, 17), dict(
        novice="The address people type to look after the switches. It leads to whoever is the boss. When both plates are orange, two bosses use the same one.",
        standard="The one address of the pile, held by the switch in charge. Orange on both plates means two switches claim it.", expert="Management IP, held by the stack master.")),
    _r("plate-2", "address", "Address of another boss", (82, 21.6, 16, 17), dict(
        novice="Empty as long as there is one boss. A new boss always takes the old address with it. That is right when the old boss is dead, and trouble when it isn't.",
        standard="A second switch in charge inherits the same address. Harmless when the first is gone, a conflict when it isn't.", expert="Same IP on a new master: failover or conflict.")),
    _r("software", "software", "New software", (82, 41.3, 16, 17), dict(
        novice="A new version of the program that all switches run. It is handed to the boss once, and the boss gives it to all the others.",
        standard="Loaded once, on the switch in charge, which copies it to all. By the N4000 guide the whole pile then restarts together.", expert="Stack-wide image, then a full reload.")),
]

ANATOMY = IdeaAnatomy(
    id="n3248te", name="PowerSwitch N3248TE-ON", tagline="A 48-port office switch that joins with others into one",
    height=60, left_caption="The cabinet, from behind", right_caption="Yellow: under the first boss. Blue: under another boss.",
    kind_labels={"ringcable": "the cable that closes the ring", "stack": "switches", "desk": "sockets", "address": "name plates", "software": "software"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a network switch for an office: a box with 48 sockets that computers and telephones plug into. A bigger office needs several. These can be joined at the "
               "back with short cables, and then they act as one big switch with one name and one boss. Eight of them need seven cables for that. An eighth cable, from the "
               "last back to the first, seems to do nothing. When one of the others breaks, it is what keeps the pile in one piece.",
        plain="An office switch with 48 sockets. Up to twelve can be joined into one, with one name and one boss. A last cable back to the first switch keeps them together when "
              "another cable breaks.",
        standard="The PowerSwitch N3248TE-ON is a switch with 48 ports of 1 Gb/s. Up to twelve join over two fast ports at the back and are then looked after as one. Eight need seven "
                 "cables. If one in the middle fails, that chain falls into two pieces with two bosses and one address. An eighth cable closes the ring, and the same fault "
                 "goes unnoticed.",
        technical="48 × 1GbE, 4 × SFP+, 2 × QSFP28 for stacking, up to 12 units. A daisy chain splits on one link failure and leaves two masters on one IP. A ring survives any "
                  "single link or unit. The N4000 guide has the whole stack reload for new firmware.",
        expert="1U, 48 × 1GbE, 12-unit stack on rear QSFP28. Close the ring: n links for n units. Stack-wide reload on upgrade."),
    stats=[Stat(label="Desk ports", value="48 at 1 Gb/s"), Stat(label="Fast ports", value="4 at 10 Gb/s"), Stat(label="Joining ports", value="2 at 100 Gb/s, on the back"),
           Stat(label="Most in one pile", value=f"{MOST_SWITCHES} switches"), Stat(label="Drawn here", value="8 switches, 384 sockets"), Stat(label="Supply", value="one 550 W, a second is extra")],
)
