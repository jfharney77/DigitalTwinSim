"""A desk, two switches, twenty servers and the twenty small computers inside them.

An iDRAC stands in the lower grid at the same place as its server in the upper one.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, SECOND_SWITCH_PORTS, SERVERS, SWITCH_PORTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("ports", "count", "Switch sockets taken", (1, 1, 18, 11), dict(
        novice="Not a part. It counts how many sockets on the network boxes this rack takes up.", standard="Drawn here, not a part: the switch ports that the rack uses, on both switches together.", expert="Total switch ports used.")),
    _r("desk", "desk", "Desk far away", (1, 16, 18, 39), dict(
        novice="A person who looks after the servers from another town. Everything they can do goes through the network.",
        standard="Whoever looks after the rack from a distance. If no iDRAC answers, somebody has to drive there.", expert="Remote admin.")),
    _r("switch", "netbox", "The servers' switch", (27, 1, 23, 35), dict(
        novice="A box with 48 sockets into which the servers' cables go. Yellow sockets are taken by servers, blue ones by iDRACs, and dark ones are free.",
        standard=f"The switch that carries the servers' work, {SWITCH_PORTS} ports. Yellow: servers. Blue: iDRACs with a cable of their own. Dark: free. Orange: cut off.", expert="Top-of-rack switch, 48 ports."), grid=[6, 8]),
    _r("second-switch", "netbox", "Second, small switch", (27, 41, 23, 14), dict(
        novice="Another network box, for the iDRACs alone. When the big one fails, this one doesn't notice.",
        standard=f"A switch of its own for management, {SECOND_SWITCH_PORTS} ports, on a road of its own to the desk.", expert="Out-of-band management switch, 24 ports."), grid=[8, 3]),
    _r("servers", "machines", "20 servers", (59, 1, 22, 24), dict(
        novice="The servers, one square each. Green ones answer, dark ones are switched off, and orange ones are running but can't be reached.",
        standard="The twenty servers. Green: answers. Dark: switched off. Orange: can't be reached.", expert="Hosts, in-band reachability."), grid=[5, 4]),
    _r("idracs", "helper", "The iDRACs inside them", (59, 30, 22, 25), dict(
        novice="The small computers inside the servers, in the same order as above. They are awake all the time. Green ones answer the desk, and orange ones can't be heard.",
        standard="One iDRAC for each server, at the same place as above. They run even when the server is off. Orange means that it runs and can't be reached.", expert="iDRACs, out-of-band reachability."), grid=[5, 4]),
    _r("uses", "setting", "Socket the iDRACs use", (86, 1, 13, 16), dict(
        novice="A setting in each iDRAC. It can use its own socket at the back, or one of the server's.", standard="The setting NIC Selection. Dedicated is the iDRAC's own socket, and LOM1 to LOM4 are the server's.",
        expert="iDRAC NIC Selection.")),
    _r("step-in", "setting", "Another socket that steps in", (86, 20, 13, 16), dict(
        novice="If the server has a second cable, the iDRAC can be told to change over to it when the first one is dead. It helps only if that cable goes to another switch. In this story nobody has set it.",
        standard="Failover Network: another of the server's sockets that takes over when the shared one fails. Nobody has set it in this story. It isn't available together with the iDRAC's own socket.",
        expert="Failover LOM. Unset here; unavailable with Dedicated.")),
    _r("happened", "event", "What has happened", (86, 39, 13, 16), dict(
        novice="Not a part. It says what kind of day it is.", standard="Drawn here, not a part: the trouble of the day.", expert="Event.")),
]

ANATOMY = IdeaAnatomy(
    id="idrac-shared-port", name="iDRAC shared network port", tagline="A server's repair computer on the server's own network cable",
    height=56, left_caption="Whoever looks after the rack", right_caption="The rack, and its settings",
    kind_labels={"count": "a count, not a part", "desk": "the desk", "netbox": "switches", "machines": "servers", "helper": "small computers", "setting": "settings", "event": "the day, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Every Dell server has a second, small computer inside, the iDRAC. When the server is in trouble, you can still talk to the iDRAC from far away, see what is wrong and switch the server on again. For that it "
               "needs a way to the network. It has a socket of its own. It can also use the server's, which saves a cable for every server. On ordinary days you see no difference. On the day when the network box "
               "fails, the server can't be reached, and the iDRAC can't be reached either. It was behind the same door.",
        plain="An iDRAC is the small computer that helps when a server doesn't answer. It can share the server's network socket. That saves a cable and a socket on the switch. When that one cable or its switch fails, "
              "both are gone at the same time.",
        standard="The iDRAC can use its own network socket or share one with its server. In a rack of twenty servers, sharing saves 20 cables and 20 switch ports, and on ordinary days everything answers as before. When "
                 "the switch fails or is set up wrongly, the servers vanish, and the twenty iDRACs that were meant to help vanish with them. Its own socket is the default. It helps fully only when its cable goes to a "
                 "second switch.",
        technical="NIC Selection: Dedicated, or LOM1 to LOM4 over the host's adapter. Shared mode halves the port count and puts out-of-band access into the in-band failure domain. A failover LOM can be named, and a "
                  "separate VLAN is needed for the host to reach its own iDRAC.",
        expert="Shared LOM saves n ports and merges the OOB and in-band failure domains."),
    stats=[Stat(label="Own socket", value="Dedicated, the default on iDRAC10"), Stat(label="Shared socket", value="LOM1 to LOM4, one of the server's"), Stat(label="Saved by sharing", value=f"1 cable and 1 port a server, {SERVERS} here"),
           Stat(label="Can step in", value="another of the server's sockets"), Stat(label="Falls silent with the server off", value="C6520 and C6620, at ports that can't go slow"),
           Stat(label="Licence", value="Basic is enough, on iDRAC8 and iDRAC9")],
)
