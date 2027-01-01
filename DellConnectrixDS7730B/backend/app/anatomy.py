"""The DS-7730B's front, and one double optic drawn large below it.

Where the two kinds of hole sit on the real front was not seen on any page, so they
are drawn as two blocks side by side.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, LOT_DOUBLE, LOT_ORDINARY
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


def _lot24(i: int) -> IdeaRegion:
    which = ("first", "second")[i]
    return _r(f"lot-24-{i + 1}", "lot", f"{LOT_ORDINARY} more", (12.75 + 10.75 * i, 28, 9.25, 11), dict(
        novice=f"The {which} lot of 24 links for the ordinary holes. The holes are there already. Paying for the lot makes them work.",
        standard=f"The {which} licence for 24 more ordinary ports.", expert=f"SFP+ POD {i + 1}, 24 ports."))


REGIONS = [
    _r("front", "switch", "Front of the switch: 112 holes for 128 links", (2, 2, 96, 21), dict(
        novice="The front of the switch. Every cable goes in here, so the size of this piece of metal decides how many cables the box can take.",
        standard="The front of the 2U switch. The two kinds of hole are drawn as two blocks; on the real front they may be arranged differently.",
        expert="Port side, 2U. Layout schematic.")),
    _r("ordinary", "ports", "96 ordinary holes", (3.2, 5.6, 65, 16.4), dict(
        novice="Each square is a hole for an ordinary optic with one cable. A yellow square carries data.",
        standard="96 ordinary ports of 64G, one square to a hole. Yellow carries data.", expert="96 × SFP+, 64G."), grid=[24, 4], parent="front"),
    _r("double", "ports", "16 double holes", (70.2, 5.6, 26.6, 16.4), dict(
        novice="Sixteen deeper holes. Two squares side by side are one hole, because each can carry two links. Yellow squares come from ordinary optics and blue ones from "
               "double optics. Orange means that the optic is out.",
        standard="16 deeper ports, each drawn as two squares side by side, one for each link. Yellow is an ordinary optic, blue a double one, orange an optic that has been "
                 "pulled.",
        expert="16 × SFP-DD, 2 × 64G each. Pairs of cells are one cage."), grid=[8, 4], parent="front"),
    _r("lot-first", "lot", "First 48", (2, 28, 9.25, 11), dict(
        novice="The 48 links that come with the switch.", standard="The 48 ports that are open when the switch is bought.", expert="48-port base.")),
    _lot24(0), _lot24(1),
    _r("lot-32", "lot", f"{LOT_DOUBLE} double", (34.25, 28, 9.25, 11), dict(
        novice="The lot for the double holes: 32 links for 16 holes. To use all of them, the double optics are needed.",
        standard="The licence for the 16 double ports, 32 links. It can be bought before the others.", expert="SFP-DD POD, 32 ports.")),
    _r("holes", "ledger", "Holes filled", (2, 43, 25, 11), dict(
        novice="A count, drawn here and not a part. It can never go past 112, however many links there are.",
        standard="Not a part: how many of the 112 holes have an optic in them.", expert="Cage occupancy, 112 max."), gauge="right"),
    _r("power", "power", "Supplies and fans", (29.5, 43, 14, 11), dict(
        novice="Two power supplies and three fans at the back. One supply is enough to run the switch if the other fails.",
        standard="Two supplies that back each other up and three fan units, at the back. At full load the switch draws 969 W.", expert="1+1 PSU, 3 fan FRUs, 969 W max.")),
    _r("other-switch", "server", "The other switch", (48, 28, 9, 26), dict(
        novice="A second switch, separate from this one. Careful owners connect every server to both, so that one can fail.",
        standard="A second switch on a network of its own. A server with a cable to each keeps its storage when one of them is lost.", expert="Second fabric.")),
    _r("server-a", "server", "Server A", (62, 30, 10, 10), dict(
        novice="A server that has a cable in the upper plug. In the last step both of its cables are in this one optic.",
        standard="A server on link 1. In the last step it is on link 2 as well, and has no cable to the other switch.", expert="Host A.")),
    _r("server-b", "server", "Server B", (62, 43, 10, 10), dict(
        novice="A different server, which has nothing to do with server A except that its cable goes into the same part.",
        standard="A server on link 2. It shares an optic with server A and nothing else.", expert="Host B.")),
    _r("optic", "optic", "One double optic", (76, 27, 22, 27), dict(
        novice="One of the sixteen double optics, pulled out and drawn large. It is about as big as a finger. It has two plugs at one end, and it goes into the switch in one piece.",
        standard="One double optic from the front above. Two links work in it independently, and it is one part. It can be changed while the switch runs.",
        expert="64G SFP-DD SWL, 2 × SN, hot-swap.")),
    _r("plug-1", "optic", "Plug 1", (77.5, 31, 9, 9.5), dict(
        novice="The upper plug. Its cable can be pulled out by itself, and the other link stays lit.",
        standard="The first of two small plugs of the SN type. A cable can be taken out without touching the other one.", expert="SN port 1."), parent="optic"),
    _r("plug-2", "optic", "Plug 2", (77.5, 43, 9, 9.5), dict(
        novice="The lower plug, for a cable to anywhere else.", standard="The second small plug. It can lead to a different server.", expert="SN port 2."), parent="optic"),
    _r("body", "optic", "The body", (88, 31, 8.5, 21.5), dict(
        novice="The part that both links share. If it has to be changed, both go dark, whichever of them had failed.",
        standard="The housing and the electronics that both links share. This is what comes out in a repair.", expert="Shared module: the two-link failure domain."), parent="optic"),
]

ANATOMY = IdeaAnatomy(
    id="ds7730b", name="Connectrix DS-7730B", tagline="A 2U storage network switch with 128 links of 64 Gb/s",
    height=56, left_caption="What is paid for, and how full the front is", right_caption="One optic, and where its two cables go",
    kind_labels={"switch": "the switch", "ports": "holes in the front", "lot": "links paid for", "ledger": "a count, not a part", "power": "power and air",
                 "server": "what is connected", "optic": "one double optic"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a switch for a storage network, the box that servers go through to reach their shared drives. It has 112 holes in the front and carries 128 cables. The trick is "
               "in sixteen of the holes. They take a longer part, an optic with two small plugs, so two cables share one hole. That makes room for sixteen more. It also means "
               "that when such a part breaks, two cables go dark and not one, and they may belong to two people who have never heard of each other.",
        plain="A storage switch that gets 128 cables into 112 holes. Sixteen of the holes take a part with two plugs. If that part has to be changed, both of its cables stop working "
              "for as long as it takes.",
        standard="The Connectrix DS-7730B is a 2U Fibre Channel switch. Its front has 96 ordinary holes and 16 that take a double optic with two independent links, so 112 holes carry "
                 "128 links of 64 gigabits a second. The two links of a double optic share one part. When it is changed, both go dark, so it matters who sits beside whom.",
        technical="96 × SFP+ and 16 × SFP-DD give 128 × 64G in 2U, licensed as 48 + 24 + 24 + 32. SFP-DD carries two independent links on SN connectors in one hot-swap module, "
                  "so an optic swap is a two-link event.",
        expert="G730-class, 128 × 64G, 96 SFP+ and 16 SFP-DD. Never put both paths of a host in one SFP-DD."),
    stats=[Stat(label="Holes", value="112: 96 ordinary, 16 double"), Stat(label="Links", value="48, up to 128"), Stat(label="Speed", value="64 Gb/s each"),
           Stat(label="Power", value="969 W at most"), Stat(label="Height", value="2U")],
)
