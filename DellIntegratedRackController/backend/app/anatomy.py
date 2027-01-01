"""A water-cooled rack with its controller, the rope on the floor below it, and the console at the right.

The controller is drawn below the servers; in the rack it sits between them.
Outlines were traced by eye on Dell's photo on 2026-12-30.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, LivePicture, Stat, outline, sources_of

from .engine import GRID
from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("pipes", "water", "Pipes to the servers", (2, 2, 14, 21), dict(
        novice="The pipes that bring cool water to every server and take the warm water away. A leak can be at any joint along them.",
        standard="The rack's water pipes, in and out. They carry the heat of all 36 servers.", expert="Rack manifolds, supply and return.")),
    _r("valves", "valve", "Two valves", (2, 28, 14, 14), dict(
        novice="Two taps that a motor can close, one for the water coming in and one for the water going out. Closed, they keep the leak small. They also take the cooling away from every server in the rack.",
        standard="The rack isolation valves. The controller closes them by cable. Closed, they stop the leak and the cooling together.", expert="Rack isolation valves, supply and return, driven by the IRC.")),
    _r("servers", "server", "36 servers, one square for each", (21, 2, 36, 21), dict(
        novice="The computers in the rack. Yellow ones are at work. Green ones have saved their work and switched off. Orange ones were stopped in the middle of a job.",
        standard="36 servers. Yellow is at work, green is shut down in good order, orange was stopped in the middle of its work.", expert="36 DLC nodes. Yellow up, green clean stop, orange unclean stop."), grid=[9, 4]),
    _r("tray", "chassis", "The controller's tray in the rack", (21, 27, 36, 16), dict(
        novice="A flat metal tray that holds the controller and its power. It is one of the places in the rack, like a drawer.",
        standard="The tray that carries the controller. It sits at height 24 of an IR7000 rack and at height 40 of an IR9000, with servers above and below. Here it is drawn below them.",
        expert="Stiffener tray at 24 OU (IR7000) or 40 RU (IR9000).")),
    _r("controller", "controller", "Integrated Rack Controller", (22.5, 30.2, 33, 7), dict(
        novice="The product on this page. A small computer with one job: it listens to the rope and closes the valves. How long it waits before that, somebody else has decided.",
        standard="The Integrated Rack Controller. It reads the rope sensors, runs the clock and closes the valves. From version 1.1 on it can also send the servers an order to switch off.",
        expert="IRC: leak sense in, valve control out, Redfish north. ForceOff or graceful shutdown from 1.1."), parent="tray"),
    _r("power", "power", "Its power part", (22.5, 38.2, 33, 4), dict(
        novice="The part beside the controller that gives it electricity. Dell calls it a power satellite.", standard="The power satellite, which feeds the controller.", expert="Power satellite."), parent="tray"),
    _r("console", "console", "Console", (63, 2, 35, 12), dict(
        novice="A program on another computer that can speak to the controller and to the servers. It can shut the servers down one after another, and it can say \"give me more time\" or \"all are off\".",
        standard="A management program outside the rack. It shuts the servers down and sends the controller two signals: start the count again, or shutdown is complete. Both need Dell's programming interface.",
        expert="Management console. Pet and end watchdog, Redfish only.")),
    _r("clock", "clock", "The clock", (63, 27, 35, 15), dict(
        novice="A countdown inside the controller, drawn here on its own because everything depends on it. It is set to between 0 and 300 seconds. While it runs, nothing is closed.",
        standard="The countdown in the controller, which Dell calls the watchdog timeout: 0 to 300 seconds. It holds the answer back. The bar fills as the time runs.",
        expert="Watchdog timeout, 0 to 300 s. Part of the IRC, drawn apart."), gauge="right"),
    _r("rope", "rope", "Rope along the floor", (2, 48, 96, 9), dict(
        novice="A cable that feels water. It lies where a leak would run to. Blue squares are wet, and there are more of them the longer it drips. The rope itself can't say how much water there is, only that there is some.",
        standard="A rope sensor. It knows wet and dry and nothing in between. The wet part and the liters are drawn and counted here. The controller doesn't know them.",
        expert="Rope leak sensor, binary. Volume is this twin's arithmetic, not a reading."), grid=[GRID, 1]),
]

#: When the picture was last looked at, and its edges on that screen.
PICTURES_SEEN = "2026-12-30"
_F = (222, 0, 1218, 813)

LIVE_PICTURES = [
    LivePicture(
        id="in-its-tray", label="The controller in its tray",
        image_url="https://dl.dell.com/content/guides/public/Html/pe_irc_ism_pub/images/GUID-DAE570AD-1EA3-4E00-8143-650F4E196B19-low.jpg",
        page_url="https://www.dell.com/support/manuals/en-us/integrated-rack-controller/pe_irc_ism_pub/integrated-rack-controller-overview?guid=guid-e7cce43e-3ec7-4db8-9256-ba276cfda1a1&lang=en-us",
        page_label="Integrated Rack Controller overview, Dell Installation and Service Manual",
        width=1436, height=1171, front="angled", credit="Dell Technologies, shown from dell.com",
        caption="The controller in its tray, before it goes into the rack. The valves, the pipes and the servers are elsewhere in the rack and aren't in the photo.",
        hotspots=[outline("controller", (242, 484, 683, 795), _F, 1, "Rack Controller"), outline("tray", (344, 212, 1196, 729), _F, 2, "Rack 21-inch Stiffener"),
                  outline("power", (890, 233, 1148, 392), _F, 3, "Power Satellite")]),
]

ANATOMY = IdeaAnatomy(
    id="irc", name="Integrated Rack Controller", tagline="A small box that decides when a leaking rack loses its water",
    height=59, left_caption="Water side", right_caption="Outside the rack",
    kind_labels={"water": "water pipes", "valve": "valves", "server": "servers", "chassis": "the tray", "controller": "the controller", "power": "its power", "console": "a program elsewhere", "clock": "its clock",
                 "rope": "leak sensor"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS), live_pictures=LIVE_PICTURES,
    overview=L(
        novice="Some computers run so hot that water has to cool them. When a pipe leaks, two wishes get in each other's way. You want the water off, so that the floor stays dry. And you want it on for another minute, so that "
               "the computers can save their work. This box decides between the two with a clock. It feels the water, waits for as long as somebody has set, at most five minutes, and then closes the valves. If "
               "a program tells it that all computers are off, it closes them sooner.",
        plain="A box for water-cooled racks. When it finds a leak it can wait up to five minutes before it shuts the water off, so that the computers can be switched off properly first. The price is some water on the floor.",
        standard="The Integrated Rack Controller watches a water-cooled rack for leaks and closes its valves. A clock of 0 to 300 seconds holds that back. A console can use the time to shut the servers down in good order and "
                 "then report it, and the valves close at once. If nobody reports, they close when the time is up.",
        technical="IRC for IR7000 and IR9000: rope sensors, two isolation valves, watchdog 0 to 300 s, pet and end signals over Redfish. Version 1.1 adds ForceOff or graceful shutdown orders to managed servers.",
        expert="Watchdog-gated valve closure: liters against clean stops."),
    stats=[Stat(label="Clock", value="0 to 300 seconds"), Stat(label="Default answer to a leak", value="closes the rack's valves"), Stat(label="Sensor", value="rope: wet or dry"), Stat(label="Place", value="height 24 in an IR7000"),
           Stat(label="In this story", value="36 servers, 90 s to shut down"), Stat(label="Leak in this story", value="half a liter a minute")],
)
