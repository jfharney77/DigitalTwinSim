"""A rack from above: the back at the top, the aisle at the bottom, two servers side by side.

Yellow cables belong to server A, which has the arm, and blue ones to server B.
Orange is a cable that is off, or a part in trouble. Each server has a place in
the rack and one in front of it, because a block can't slide on this map.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import CABLES, FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_STRIP = dict(novice="The sockets for power and network at the back of the rack. The far end of every cable is here.",
              standard="Power strip and network switches, where the cables end. In some racks the arm covers a part of the strip.", expert="PDU and ToR side. CMA may block rear-mount PDUs.")
_AISLE = dict(novice="The floor in front of the rack, where people stand. A server that has been pulled out ends up here, still held by its rails.",
              standard="The aisle in front of the rack. A server on sliding rails comes all the way out to here, with its lid free.", expert="Service position on fully extended rails.")
_SUPPLY = dict(novice="One of the server's two power supplies, the one at the outer edge. It is pulled out at the back. The server can run on the other one alone.",
               standard="The outer of the two supplies. It comes out at the back while the server runs on the other, if nothing hangs in front of it.", expert="Outer hot-swap PSU, rear access.")

REGIONS = [
    _r("strip-a", "sockets", "Sockets at the back", (2, 2, 36, 6), _STRIP),
    _r("cables-a", "arm", "The arm, with 10 cables in it", (2, 13, 36, 12), dict(
        novice="The product. Flat pieces with joints, folded up behind the server. The cables lie inside it. When the server is pulled out, the pieces unfold and hold the cables, so none is torn or squeezed.",
        standard="The cable management arm: a tray and two hinged halves that clip to the rails without tools. Each small square is one cable that lies in it.",
        expert="CMA: tray plus two hinged housings, tool-less on sliding rails."), grid=[CABLES, 1]),
    _r("rack-a", "server", "Server A, in the rack", (2, 30, 26, 12), dict(
        novice="A server with the arm behind it, in its place in the rack.", standard="Server A at home in the rack. When it has been pulled out, only its cables run through here.", expert="Host A, racked position.")),
    _r("supply-a", "psu", "Outer supply", (30, 30, 8, 12), _SUPPLY),
    _r("aisle-a", "aisle", "In front of the rack", (2, 47, 36, 11), _AISLE),
    _r("running", "ledger", "Servers running", (43, 2, 14, 11), dict(
        novice="How many of the two servers are doing their work at this moment.", standard="Drawn here, not a part. Servers that are on right now.", expert="Hosts up.")),
    _r("moves-a", "ledger", "Cable moves at A", (43, 17, 14, 11), dict(
        novice="How often somebody pulled a cable out of server A, or put one back, for this repair.", standard="Drawn here, not a part. Cables pulled or plugged at server A for the job in hand.", expert="Cable touches, host A.")),
    _r("moves-b", "ledger", "Cable moves at B", (43, 32, 14, 11), dict(
        novice="The same count for server B, which has no arm.", standard="Drawn here, not a part. Cables pulled or plugged at server B for the same job.", expert="Cable touches, host B.")),
    _r("pieces", "ledger", "Arm pieces taken off", (43, 47, 14, 11), dict(
        novice="How many pieces of the arm had to come off to reach the part. This is what the arm costs when the work is at the back.",
        standard="Drawn here, not a part. Pieces of the arm that come off to reach something behind it.", expert="CMA disassembly count for rear access.")),
    _r("strip-b", "sockets", "Sockets at the back", (62, 2, 36, 6), _STRIP),
    _r("cables-b", "loose-cables", "10 cables, without an arm", (62, 13, 36, 12), dict(
        novice="The cables of server B. They hang from its back to the sockets, just long enough. They can't follow the server.",
        standard="Server B's cables, tied to the rack and no longer than they need to be. A square turns orange when its cable is off.", expert="Host B cabling, strapped to the rack frame, no service loop."), grid=[CABLES, 1]),
    _r("rack-b", "server", "Server B, in the rack", (62, 30, 26, 12), dict(
        novice="The same server, without an arm.", standard="Server B at home in the rack, on the same rails as A.", expert="Host B, racked position.")),
    _r("supply-b", "psu", "Outer supply", (90, 30, 8, 12), _SUPPLY),
    _r("aisle-b", "aisle", "In front of the rack", (62, 47, 36, 11), _AISLE),
]

ANATOMY = IdeaAnatomy(
    id="cable-management-arm", name="PowerEdge Cable Management Arm", tagline="A folding arm behind a server that carries its cables when it is pulled out",
    height=60, left_caption="Server A, with the arm. Back at the top, aisle at the bottom", right_caption="Server B, without",
    kind_labels={"sockets": "sockets at the back", "arm": "the arm", "server": "server", "psu": "power supply", "aisle": "place in front of the rack", "ledger": "a count, not a part",
                 "loose-cables": "cables without an arm"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Servers lie in a rack like drawers in a cupboard. Many repairs are done under the lid, so the drawer has to come out. The cables at the back hold it. This arm folds up behind the server and carries the "
               "cables. When the server comes out, the arm unfolds and lets them follow, and the server goes on working while it stands open. The arm has one bad side. It sits just where the parts at the back come "
               "out, and then it has to be taken off.",
        plain="A folding arm for the cables behind a server. With it a running server can be pulled out and opened. Without it all the cables have to come off first, and the server has to stop. For work at the back "
              "the arm is in the way.",
        standard="The cable management arm is an optional part for servers on sliding rails. It holds the cables and unfolds as the server is drawn out, so nothing has to be switched off or unplugged to reach the "
                 "lid. Without it, a server with ten cables costs 20 moves of the hand and a stop. In exchange the arm takes up 129 mm behind the server and hangs in front of whatever is changed from the back.",
        technical="Tool-less CMA on sliding rails only, left or right. Service position with all cables attached. R760: 895 mm of rail depth against 766. Conflicts: rear door, rear-mount PDUs, outer PSU on the mounted "
                  "side. Dell's cabling paper recommends the side away from the supplies.",
        expert="CMA: live extension to service position. Costs 129 mm, PDU and door clearance, and rear FRU access on its side."),
    stats=[Stat(label="Price", value="$61.34"), Stat(label="Fits", value="Sliding rails only"), Stat(label="Side", value="Left or right"), Stat(label="Depth behind the server", value="129 mm on an R760"),
           Stat(label="Tools", value="None"), Stat(label="How many cables fit", value="Dell gives no number")],
)
