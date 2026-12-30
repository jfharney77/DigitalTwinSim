"""The MDS-9396V drawn as blocks: 96 sockets, and behind them two networks with no door between them.

The colours of the sockets show the network each one is in. On the metal nothing
shows it, because the border is only a number.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


def _room(room: str, x: float, label: str, own: dict[str, str], who: str) -> list[IdeaRegion]:
    return [
        _r(room, "fabric", label, (x, 31, 35, 22), own),
        _r(f"{room}-members", "list", "Members", (x + 1.2, 35, 10.2, 16.8), dict(
            novice=f"The list of everybody who is plugged into {who}. A machine finds its storage by asking this list, and it can't see any other list.",
            standard=f"The name service of {who}: who is logged in here, and nobody else.", expert=f"FCNS database, {room} VSAN."), parent=room),
        _r(f"{room}-rules", "rules", "Rules", (x + 12.4, 35, 10.2, 16.8), dict(
            novice=f"The rules of {who}: which server may talk to which storage. They can be changed without touching the other network.",
            standard=f"The zoning of {who}, kept and changed apart from the other network's.", expert=f"Zone set, {room} VSAN."), parent=room),
        _r(f"{room}-trouble", "alarm", "Trouble", (x + 23.6, 35, 10.2, 16.8), dict(
            novice=f"A counter drawn for this page. It shows how many ports of {who} can feel it when something goes wrong.",
            standard=f"Drawn here, not a part: ports of {who} that can feel the trouble of this step.", expert=f"Exposed ports, {room} VSAN. Not hardware."), parent=room),
    ]


REGIONS = [
    _r("ports", "ports", "96 sockets on the front", (2, 2, 74, 23), dict(
        novice="The sockets on the front, four rows of 24 here. Blue belongs to production, yellow to test, dark is parked, and orange can feel the trouble of the moment. On the real switch they all "
               "look alike.",
        standard="96 ports at up to 64 Gb/s. Blue is production, yellow test, dark parked, orange disturbed. The machine shows none of this, so label the cables.",
        expert="96 × 64G FC by VSAN. Orange: exposed to the current fault."), grid=[24, 4]),
    _r("keyboard", "console", "Keyboard of the storage team", (82, 2, 16, 23), dict(
        novice="Where the border is drawn. Whoever types here can move a socket to the other network without leaving the chair, and can also move the wrong one.",
        standard="The console of the storage team. Moving a port between networks is a command here and no work at the cabinet.", expert="NX-OS CLI: vsan database, interface membership.")),
    *_room("production", 2, "Production's network", dict(
        novice="One of the two networks inside the box. It has its own list, its own rules and its own troubles. It can't tell that there is another.",
        standard="Production's VSAN, with services of its own. Nothing in it can address anything in the other.", expert="Production VSAN.")
        , "production's network"),
    *_room("test", 41, "Test network", dict(
        novice="The other network. The testers may break things here, and production doesn't hear of it. There is no door between the two unless someone buys one.",
        standard="The testers' VSAN. Chosen devices can cross to the other only with a license and a rule.", expert="Test VSAN. IVR licensed separately.")
        , "the test network"),
    _r("brain", "control", "One brain for both", (82, 31, 16, 8), dict(
        novice="The computer that runs the switch, with one program for the whole box. If it stops, both networks stop.",
        standard="The control processor and its one software image, shared by every VSAN.", expert="Supervisor and NX-OS image, common to all VSANs.")),
    _r("supplies", "power", "Two supplies", (82, 41, 16, 5), dict(
        novice="Two power supplies for the whole box. Either one is enough.", standard="Two hot-swap supplies for the whole box, one covering for the other.", expert="1+1 PSUs.")),
    _r("fans", "fan", "One fan tray", (82, 48, 16, 5), dict(
        novice="The fans for the whole box, in one tray that can be changed.", standard="One hot-swap fan tray, shared like the supplies.", expert="Hot-swap fan tray.")),
]

ANATOMY = IdeaAnatomy(
    id="mds9396v", name="Connectrix MDS-9396V", tagline="A 96-port storage switch that can be divided by number",
    height=55, left_caption="Blue: production. Yellow: test. Dark: parked. Orange: can feel the trouble.", right_caption="Shared by both networks",
    kind_labels={"ports": "sockets", "console": "keyboard", "fabric": "networks inside the box", "list": "lists of members", "rules": "rules", "alarm": "a counter, not a part",
                 "control": "the box's brain", "power": "power supplies", "fan": "fans"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a storage switch: a box with 96 sockets through which servers reach the machines that hold their data. Two departments can share it without disturbing each other, because "
               "it can be divided into networks that know nothing of one another. What divides them is a number on each socket. So a socket can change sides without anyone touching a cable. "
               "A wrong number does as much harm as a wrong cable, and if the box stops, all its networks stop.",
        plain="A storage switch with 96 sockets that can be divided into separate networks. A socket changes sides when someone types another number. If the box stops, all of them stop.",
        standard="The Connectrix MDS-9396V is a Fibre Channel switch with up to 96 ports. Each port belongs to one VSAN, a network inside the box with its own members and rules. Trouble in one "
                 "stays there. When production needs eight more ports, eight numbers are typed and no cable moves. A slip at the keyboard is the new wrong cable, and both networks still "
                 "share one box.",
        technical="96 × 64G FC in 2U, 48 ports base and +16 per license. Port-based VSANs with separate fabric services. Re-homing a port is a config change, and disruptive for whatever is logged in on "
                  "it. The chassis stays a common fault domain, so dual fabrics are still needed.",
        expert="2U, 96 × 64G FC, port VSANs. Isolation per VSAN, fate shared per chassis. IVR licensed."),
    stats=[Stat(label="Ports", value="48, up to 96 in steps of 16"), Stat(label="Port speeds", value="8, 16, 32 or 64 Gb/s"), Stat(label="Networks inside", value="up to 256 by an older paper"),
           Stat(label="Power", value="420 W idle, 650 W with 96 optics"), Stat(label="Supplies", value="2, one may fail"), Stat(label="Height", value="2U")],
)
