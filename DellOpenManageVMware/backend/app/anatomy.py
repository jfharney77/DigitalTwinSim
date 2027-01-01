"""Eight servers side by side, each filled with virtual machines from the bottom up."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, SERVERS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_SERVER = dict(
    novice="One server, drawn as a glass with room for twenty machines. Blue squares are the machines that belong here. Yellow ones are guests from the server that is being updated. Dark squares are "
           "free places.",
    standard="One server of the cluster, with places for 20 virtual machines of equal size. Blue are its own, yellow are guests, and dark is free.",
    expert="Cluster host, 20 VM slots. Blue home, yellow evacuated here, dark free.")
_MARK = dict(
    novice="Says whether the built-in software of the server below is the old version or the new one.",
    standard="The state of the server below: old firmware, being updated, or new.", expert="Firmware compliance of the host below.")

_PITCH = 12.2

REGIONS = [
    _r("program", "program", "Dell's program inside vCenter", (2, 2, 27, 9), dict(
        novice="A page from Dell inside the program with which people look after VMware servers. It knows which server has old firmware, and it works through them one after the other.",
        standard="OpenManage Enterprise Integration for VMware vCenter. It compares each server's firmware with a list of what it should be, and updates a cluster one server at a time.",
        expert="OMEVV: baseline compliance and serial cluster-aware update.")),
    _r("mover", "vmware", "VMware's mover, called DRS", (35, 2, 27, 9), dict(
        novice="A part of VMware and not of Dell's program. It chooses a new place for each machine and moves it there while it runs.",
        standard="VMware's DRS. When a server is to be emptied, it spreads that server's virtual machines over the others.", expert="DRS: evacuation and placement via vMotion.")),
    _r("others", "tally", "How full the others get", (66, 2, 17, 9), dict(
        novice="Drawn here, and not a part of anything. The bar shows how full the servers are that have to carry the work. At the right edge they are quite full.",
        standard="A reading drawn here: the load of the servers that carry the work, on average. Past 100% the job cannot start.", expert="Load on remaining hosts. Over 100% means no evacuation."), gauge="right"),
    _r("machines", "tally", "Machines running", (85, 2, 13, 9), dict(
        novice="A count, not a part: all the machines that are working at this moment. The whole trick is that it never drops.",
        standard="A count drawn here: virtual machines running in the whole cluster. It must be the same before, during and after.", expert="Running VMs, cluster-wide. Must stay constant.")),
    *[_r(f"mark-{i + 1}", "mark", "Firmware", (2 + _PITCH * i, 14, 10.6, 6.5), _MARK) for i in range(SERVERS)],
    *[_r(f"server-{i + 1}", "server", f"Server {i + 1}", (2 + _PITCH * i, 21.5, 10.6, 24), _SERVER, grid=[2, 10]) for i in range(SERVERS)],
    _r("lane", "road", "The network between them, over which machines move", (2, 50.5, 96, 6.5), dict(
        novice="The road the machines take. A machine is only data, so it travels over the network cable from one server to another.",
        standard="The network that VMware uses to move running virtual machines from one server to another.", expert="vMotion network.")),
]

ANATOMY = IdeaAnatomy(
    id="omevv", name="OpenManage Integration for vCenter", tagline="A program that updates a whole cluster of servers while everything on it runs",
    height=59, left_caption="Server 1 goes first", right_caption="Server 8 goes last",
    kind_labels={"program": "Dell's program", "vmware": "VMware's part", "tally": "a count, not a part", "mark": "old or new", "server": "servers", "road": "the network"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A company's programs often run as virtual machines: whole computers that exist only as software, many of them on one server. When the server needs new built-in software it must restart, "
               "and they would all stop. This program from Dell avoids that. It has the machines move to the neighbours, updates the empty server, lets them come back, and goes on to the next. Nobody "
               "notices. But the neighbours need room for one more server's work, and that room has to stand empty all year.",
        plain="A program that puts new firmware on a group of servers, one at a time. The virtual machines on a server move next door first, so nothing stops. It works only if the other servers have "
              "enough free room to take them in.",
        standard="OpenManage Enterprise Integration for VMware vCenter updates the firmware of a cluster one server at a time. VMware moves the virtual machines away first, so none of them stops. "
                 "Eight servers that are 70% full go up to 80% while one is away. At 90% the machines of one server do not fit on the other seven, and the job stops before it has begun.",
        technical="OMEVV runs a serial, cluster-aware firmware update with DRS and maintenance mode, up to 15 clusters in parallel. The load of n equal hosts must stay at or under (n - 1) / n: 87.5% "
                  "for eight, 75% for four, 50% for two. Clusters managed by vSphere Lifecycle Manager are updated by VMware, with Dell's firmware delivered to it.",
        expert="OMEVV 1.10, vSphere 8+, 14G+. Serial evacuate, flash, reboot. Capacity-bound at (n-1)/n. For non-vLCM clusters; HSM for the rest."),
    stats=[Stat(label="Newest version named", value="1.10"), Stat(label="Servers away at once", value="1 in each cluster"), Stat(label="Clusters at once", value="Up to 15"),
           Stat(label="Licence", value="One for each server"), Stat(label="Needs", value="vSphere 8.0 or later"), Stat(label="In the example", value="8 servers, 70% full")],
)
