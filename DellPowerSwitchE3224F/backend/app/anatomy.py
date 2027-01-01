"""A works site: the main house in the middle, what copper reaches on the left, what only fibre reaches on the right."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("near", "area", "Within 100 m", (2, 2, 21, 50), dict(
        novice="The part of the site that lies close to the main house. An ordinary network cable reaches everything here.", standard="The part of the site that copper reaches from the house.",
        expert="Inside the 100 m copper channel limit.")),
    _r("near-cameras", "camera", "6 near cameras", (3.5, 7, 18, 20), dict(
        novice="Six cameras near the house. One cable brings each of them everything it needs: the way for its pictures and its electricity.",
        standard="Six outposts on copper. Their power comes from the house, so the battery there covers them too. Green means at work.", expert="6 PoE endpoints, UPS-backed through the switch."),
       parent="near", grid=[3, 2]),
    _r("copper", "copper-line", "Copper cable", (3.5, 33, 18, 17), dict(
        novice="The ordinary network cable. It has metal wires inside, and that is why it can carry electricity as well. It works over 100 metres and no further.",
        standard="Twisted-pair cable: data and power in one, up to 100 m.", expert="Cat 6 class cabling, 100 m channel, PoE."), parent="near"),
    _r("house", "area", "Main house", (35, 2, 26, 50), dict(
        novice="The building where all the lines come together. The two switches and the battery stand in its cellar.", standard="The main building with both switches and the battery.", expert="Site MDF.")),
    _r("copper-switch", "copper-box", "Copper switch with power", (36.5, 7, 23, 12), dict(
        novice="A second network box, for copper cables. It sends electricity down each cable together with the data.",
        standard="A sister model from the same series, the E3248P-ON: 48 copper sockets with up to 30 W each. Six are in use here.", expert="E3248P-ON, 48 × 1GbE, 802.3at."), parent="house"),
    _r("battery", "reserve", "Battery in the cellar", (36.5, 23.5, 23, 8), dict(
        novice="A battery that takes over when the electricity fails. It keeps the two boxes running, and through the copper cables the near cameras as well.",
        standard="It backs up both switches, and through the copper switch every camera that is fed from it.", expert="UPS for both switches, and transitively for PoE loads."), parent="house"),
    _r("switch", "fibre-box", "E3224F-ON, for fibre", (36.5, 36, 23, 14), dict(
        novice="The switch this page is about. Each square is a socket for a glass fibre. Fibres can be kilometres long, and they carry light and nothing else.",
        standard="24 sockets of 1 Gb/s for fibre plugs, in a box one rack unit high. It draws 230 W at most and sends none of it down the lines.",
        expert="24 × 1GbE SFP, 4 × SFP+, 2 × QSFP28, 1U, 230 W max, no PoE."), parent="house", grid=[12, 2]),
    _r("far", "area", "Beyond 100 m", (70, 2, 28, 50), dict(
        novice="The gate, the pump house, the far car park and all the other places that an ordinary cable can't reach.", standard="Everything further from the house than copper can go, up to 10 km with Dell's long plug.",
        expert="Beyond copper reach; LX optics to 10 km.")),
    _r("mains", "socket", "Sockets put in on the spot", (71.5, 7, 25, 15), dict(
        novice="A socket on the wall of each far place, put in by an electrician. Until it is there, the camera has a line and stays dark. Each one hangs on its own fuse.",
        standard="Local mains at the far outposts, one square each. Green is live, orange has failed, a dark square is still waiting for the electrician.",
        expert="Local AC per site. No UPS unless one is added there."), parent="far", grid=[6, 3]),
    _r("far-cameras", "camera", "18 far cameras", (71.5, 28, 25, 22), dict(
        novice="Eighteen cameras a long way from the house. Green ones show a picture. Orange ones have a line but no electricity, so they show nothing.",
        standard="18 outposts on fibre. Orange means connected and without power. A camera made for copper cable also needs a small converter there, which wants a socket too.",
        expert="18 fibre endpoints, media converter plus local power each."), parent="far", grid=[6, 3]),
]

ANATOMY = IdeaAnatomy(
    id="e3224f", name="PowerSwitch E3224F-ON", tagline="A 1U network switch with 24 sockets for glass fibre",
    height=54, left_caption="Near the house", right_caption="Far from the house",
    kind_labels={"area": "a part of the site", "camera": "cameras", "copper-line": "a cable", "copper-box": "switch for copper", "reserve": "battery", "fibre-box": "this switch", "socket": "electricity on the spot"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A network switch is the box where all the network cables of a site come together. Usually the cables are copper. They carry data and can carry electricity too, but they end after 100 metres. "
               "This switch takes glass fibres, which can run for kilometres to a gate or a pump house. A fibre carries light, and light can't feed a camera. So every far place gets its line from this switch "
               "and its electricity from somewhere else, and that second part is easily forgotten in the plan.",
        plain="A network switch for glass fibre. It connects places that are kilometres away, which copper cable can't. It can't send electricity along, so every far camera also needs a socket on the spot, and a "
              "battery of its own if it must run when the lights go out.",
        standard="The PowerSwitch E3224F-ON has 24 fibre sockets of 1 Gb/s. With Dell's long plug a line can be 10 km, where copper ends after 100 m. It sends no power. In the example the fibre connects 18 more "
                 "outposts in one summer, and not one more camera runs until the electrician has been there.",
        technical="24 × 1GbE SFP with 4 × SFP+ and 2 × QSFP28 for uplinks, 1U, 230 W at most. LX optics reach 10 km. There is no power over the line, so far endpoints need local mains and local backup.",
        expert="1U, 24 × SFP, no PoE. Fibre extends reach and moves the power domain to the edge."),
    stats=[Stat(label="Fibre sockets", value="24 × 1 Gb/s"), Stat(label="Faster sockets", value="4 × 10 and 2 × 100 Gb/s"), Stat(label="Longest line", value="10 km with Dell's LX plug"),
           Stat(label="Power down the line", value="none"), Stat(label="Draws", value="230 W at most"), Stat(label="Supply", value="1 of 550 W, a second one optional")],
)
