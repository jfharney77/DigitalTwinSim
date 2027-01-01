"""The DS-8820B's 56 ports, what hangs on 48 of them, and a ladder of the speeds two optics know.

The ports are drawn sorted by what is plugged in. On a real switch they can be in any order.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_KEY = " A yellow square holds a 128G optic and a blue one a 64G optic."
_COLUMNS = {"storage": (3.2, 13), "64": (17.2, 26), "32": (44.2, 26), "16": (71.2, 13), "spare": (85.2, 11.6)}


def _ports(which: str, label: str, cols: int, novice: str, standard: str, expert: str) -> IdeaRegion:
    x, w = _COLUMNS[which]
    return _r(f"ports-{which}", "ports", label, (x, 5.4, w, 12.4), dict(novice=novice + _KEY, standard=standard + _KEY, expert=expert),
              grid=[cols, 2], parent="front")


def _device(which: str, id: str, kind: str, label: str, desc: dict[str, str]) -> IdeaRegion:
    x, w = _COLUMNS[which]
    return _r(id, kind, label, (x, 25, w, 9.5), desc)


def _rung(i: int, g: int, desc: dict[str, str]) -> IdeaRegion:
    return _r(f"rung-{g}", "ledger", f"{g}G", (2 + 24.5 * i, 45, 22.5, 5.8), desc)


REGIONS = [
    _r("front", "switch", "Front of the switch: 56 ports", (2, 2, 96, 17), dict(
        novice="The front of the switch with its 56 sockets, called ports. They are sorted here by what is plugged in, to make the picture easy to read. On a real switch "
               "they can be in any order.",
        standard="56 ports in one rack unit, 24 of them open when it is bought. They are drawn sorted by what is at the other end of the cable. On a real switch nothing "
                 "on the front shows that.",
        expert="1U, 56 × SFP+. Sorted by attached device for the drawing.")),
    _ports("storage", "To storage", 4, "Eight sockets whose cables lead to the new storage.", "Eight ports to the storage array.", "8 F_Ports, targets."),
    _ports("64", "To servers at 64G", 8, "Sixteen sockets that lead to servers whose cards know 64.", "Sixteen ports to servers with 64G cards.", "16 F_Ports, 64G HBAs."),
    _ports("32", "To servers at 32G", 8, "Sixteen sockets that lead to servers whose cards know 32.", "Sixteen ports to servers with 32G cards.", "16 F_Ports, 32G HBAs."),
    _ports("16", "To the lab", 4, "Eight sockets that lead to the laboratory servers from 2016.", "Eight ports to the laboratory servers from 2016.", "8 F_Ports, 16G HBAs."),
    _ports("spare", "Spare", 4, "Eight sockets that nothing is plugged into yet.", "The last step of eight ports, not yet bought.", "Fourth 8-port POD, unlicensed."),
    _device("storage", "storage", "storage", "New storage", dict(
        novice="A large shared cabinet of drives, bought this month. Its cards know 128, 64 and 32.",
        standard="A new storage array with eight ports of 128G. Everybody's data is here.", expert="128G target ports.")),
    _device("64", "servers-64", "server", "16 servers with 64G cards", dict(
        novice="Sixteen fairly new servers. Their cards know 64, 32 and 16, so both kinds of optic understand them.",
        standard="Servers with 64G cards. Both optics know 64, so these run at full speed with either.", expert="64G HBAs: fine on either optic.")),
    _device("32", "servers-32", "server", "16 servers with 32G cards", dict(
        novice="Sixteen servers a few years old. Their cards know 32 and slower speeds. The newest optic still reaches 32, but no lower.",
        standard="Servers with 32G cards. 32 is the lowest speed of the 128G optic, so these still run.", expert="32G HBAs: the floor of a 128G optic.")),
    _device("16", "servers-16", "server", "8 laboratory servers", dict(
        novice="Eight servers in the laboratory, bought in 2016. The fastest speed their cards know is 16. After a year in this story they are replaced by new ones.",
        standard="Laboratory servers from 2016 with 16G cards. Only the 64G optic reaches down to them. Later in the story new servers with 128G cards stand here.",
        expert="16G HBAs; replaced by 128G hosts in the last steps.")),
    _r("shelf", "storage", "Optics on the shelf", (85.2, 25, 11.6, 9.5), dict(
        novice="A drawer with spare optics. As long as both kinds are in use, both have to be kept here, and somebody has to pick the right one at night.",
        standard="The spare parts. With two kinds of optic in the switch, two kinds have to be in stock.", expert="Spares: one SKU or two.")),
    _r("optic-64", "ledger", "The 64G optic speaks 16, 32 and 64", (2, 39, 71.5, 4.4), dict(
        novice="Drawn here and not a part: the three speeds that the blue optic knows. It covers the oldest servers and can't reach the newest storage.",
        standard="Not a part. The reach of the 64G optic on the ladder of speeds: 16, 32 and 64.", expert="64G SFP+: 64/32/16.")),
    *[_rung(i, g, dict(
        novice=f"A rung on the ladder of speeds, not a part. {g}G means {g} gigabits a second. {why}",
        standard=f"One speed on the ladder, drawn here and not a part. {why}", expert=f"{g}GFC. {why}"))
      for i, (g, why) in enumerate([(16, "Only the 64G optic knows it."), (32, "Both optics know it."), (64, "Both kinds of optic reach it."), (128, "Only the 128G optic knows it.")])],
    _r("optic-128", "ledger", "The 128G optic speaks 32, 64 and 128", (26.5, 52.4, 71.5, 4.4), dict(
        novice="Drawn here and not a part: the three speeds that the yellow optic knows. It covers the newest storage and can't reach down to the oldest servers.",
        standard="Not a part. The reach of the 128G optic on the ladder of speeds: 32, 64 and 128.", expert="128G SFP+: 128/64/32.")),
]

ANATOMY = IdeaAnatomy(
    id="ds8820b", name="Connectrix DS-8820B", tagline="A 1U storage network switch with up to 56 ports of 128 Gb/s",
    height=59, left_caption="Above: the switch and what is plugged in", right_caption="Below: which speeds each optic knows",
    kind_labels={"switch": "the switch", "ports": "ports, each with an optic", "server": "servers", "storage": "storage and spares", "ledger": "speeds, not parts"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a switch for a storage network, the box through which servers reach the shared drives where their data is kept. Such a network lasts longer than anything "
               "plugged into it, so old and new things meet here. Every cable goes into a small part called an optic, and each kind of optic knows three speeds. The "
               "newest knows 128, 64 and 32. A server from 2016 knows 16 at best. Put those two together and no light comes on.",
        plain="A storage switch where machines of four ages meet. Each optic in a socket knows only three speeds. The newest one can't talk to the oldest servers, so the "
              "right optic has to be chosen for each cable.",
        standard="The Connectrix DS-8820B is a 1U Fibre Channel switch with up to 56 ports. The switch itself works at 16, 32, 64 and 128 gigabits a second. An optic knows only "
                 "three of those: 128, 64 and 32 for the newest, or 64, 32 and 16 for the one before. A network with both the newest storage and servers from 2016 needs "
                 "both kinds, each in the right port.",
        technical="56 autosensing ports of 16 to 128G in 1U. 128G optics negotiate 128/64/32 and 64G optics 64/32/16, so 16G initiators need a 64G optic in their port and "
                  "128G targets a 128G one.",
        expert="G820-class, 24 to 56 ports. Optic reach is N to N-2; mixed 16G/128G estates need per-port optics."),
    stats=[Stat(label="Ports", value="24, up to 56"), Stat(label="Speeds of the ports", value="16, 32, 64 and 128 Gb/s"), Stat(label="Speeds of one optic", value="three"),
           Stat(label="Power", value="336 W full at half traffic, 478 W at most"), Stat(label="Height", value="1U")],
)
