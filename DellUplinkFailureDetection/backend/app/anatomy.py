"""A row of servers under two switches, drawn as blocks. Up on the map is up in the network."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, SERVERS, WAYS_UP
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("world", "outside", "The rest of the network", (2, 2, 96, 8), dict(
        novice="Everything that isn't in this row of servers: the other rows, the offices, the internet. The servers have to reach it to be of use to anybody.",
        standard="Everything beyond the two switches: other racks, offices, the internet.",
        expert="Spine layer and beyond.")),
    _r("way-up-left", "riser", "Left ways up", (2, 14, 37, 8), dict(
        novice="The two thick cables that lead from the left switch to everything else. The servers can't see them. When both are cut, the switch is a room with no way out.",
        standard="The left switch's two cables to the rest of the network. Servers can't tell whether they work.",
        expert="Left leaf's upstream interfaces, two in the uplink-state group.")),
    _r("way-up-right", "riser", "Right ways up", (61, 14, 37, 8), dict(
        novice="The two thick cables that lead from the right switch to everything else. If these are cut as well, there is no way out left.",
        standard="The right switch's two cables to the rest of the network.",
        expert="Right leaf's upstream interfaces.")),
    _r("left-switch", "box", "Left switch, a port for each server", (2, 26, 37, 16), dict(
        novice="A box that passes traffic on. Each cell is one port, a socket with a cable to one server. A coloured cell means that its light is on, and a grey one that it is dark.",
        standard="The first of the two switches. Each of the 40 cells is a port to one server, coloured while its light is on.",
        expert="Left leaf, 40 downstream interfaces."), grid=[10, 4]),
    _r("right-switch", "box", "Right switch, a port for each server", (61, 26, 37, 16), dict(
        novice="The second box, with a cable to the same forty servers. It is there so that the left one may fail. Its cells are blue while their lights are on.",
        standard="The second switch, with a port to each of the same 40 servers. It shares no cable with the first one.",
        expert="Right leaf, 40 downstream interfaces, no inter-switch link here."), grid=[10, 4]),
    _r("function", "rule", "Uplink Failure Detection", (43, 14, 14, 9), dict(
        novice="The rule this page is about. It ties the ports to the servers to the thick cables above: when the last of those is dead, the ports go dark too. Somebody has to switch it on, on each "
               "switch.",
        standard="The rule that ties a switch's ports to its ways up. It has to be set up on each switch: which cables are the ways up, and which ports go dark with them.",
        expert="Uplink-state group, configured per switch.")),
    _r("ports-off", "count", "Good ports turned off", (43, 25, 14, 8.5), dict(
        novice="A count, not a part. It says how many ports have been turned off although nothing is wrong with them. It is what the rule costs.",
        standard="Drawn here, not a part: the ports that work and that the rule has turned off.",
        expert="Count of UFD-disabled downstream ports.")),
    _r("others", "count", "Other servers in reach", (43, 35.5, 14, 8.5), dict(
        novice="A count, not a part. It says how many of the other 39 servers in the row a server can still talk to. Here the two switches share no cable, so they meet only in the network above.",
        standard="Drawn here, not a part: how many of the other 39 servers the worst-placed one can still talk to.",
        expert="East-west reachability within the row.")),
    _r("servers", "machines", "Forty servers with two cables each", (2, 48, 96, 11), dict(
        novice="The computers that do the work. Each cell is one server. Green ones get through, orange ones send into a dead end without knowing it, and grey ones see no light on either cable.",
        standard="Forty servers, one cell each. Green gets through, orange sends into a dead end, grey has no light. Each uses one cable and keeps the other for the day its light goes out.",
        expert="Dual-homed hosts, NIC teaming with link-state failover."), grid=[SERVERS, 1]),
]

ANATOMY = IdeaAnatomy(
    id="uplink-failure-detection", name="PowerSwitch Uplink Failure Detection", tagline="A rule in a network switch that turns off good ports when its own way up is dead",
    height=61, left_caption="First switch", right_caption="Second switch",
    kind_labels={"outside": "the rest of the network", "riser": "thick cables up", "box": "switches", "rule": "the function", "count": "a count, not a part", "machines": "servers"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Forty servers are plugged into two switches, so that one switch may fail. A server changes to its second cable when the light on the first goes out. But if a switch only loses its own "
               "cable to the rest of the network, its lights stay on, and the servers go on sending into a dead end. This rule makes such a switch put out its lights on purpose. That breaks forty good "
               "connections, and because of it every server finds the way that still works. It only helps while there is another way.",
        plain="Servers with two cables change over when a light goes out. A switch that has lost its own way to the network keeps its lights on, so nobody changes. This rule makes it turn them off. It helps "
              "as long as the second switch still has a way out.",
        standard="Uplink Failure Detection ties a switch's ports to the cables that lead up from it. When the last of those is dead, the switch turns off its good ports to the servers. They see the light go "
                 "out and take their other cable. In this row that costs 40 good ports and saves 20 servers from a dead end. If both switches lose their ways up, it costs the servers each other as well.",
        technical="An uplink-state group on OS10 tracks upstream interfaces and disables the downstream ones when all of them are down, so that dual-homed servers fail over instead of sending into a black hole. "
                  "Downstream ports can recover by themselves. With both leaves cut off, it also ends traffic inside the row.",
        expert="OS10 UFD: all upstream down, downstream disabled, NIC teams fail over. Costs east-west when both leaves are isolated; useless for single-homed hosts."),
    stats=[Stat(label="Servers", value=f"{SERVERS}, two cables each"), Stat(label="Ways up", value=f"{WAYS_UP} from each switch"), Stat(label="Turns ports off", value="when the last way up is gone"),
           Stat(label="Turns them on again", value="by itself, if set to"), Stat(label="Runs on", value="switches with SmartFabric OS10")],
)
