"""Kubernetes above, three servers in the middle, the array below, and the module that asks downward."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_SERVER = dict(novice="A computer that runs databases, one to a square. Yellow is working, orange is in doubt, and blue has just moved in from another server. It has room for six.",
               standard="A server with room for six databases. Yellow is working, orange is in doubt, blue has moved in.",
               expert="Worker node, six slots. Yellow ready, orange unknown, blue rescheduled.")
_DISKS = dict(novice="Four disks in the array, one for each database. The words under them say which server may use them. If two servers wrote to one disk, the data would be ruined.",
              standard="Four disks in the array, one to a database. The reading says which server is let in.",
              expert="Four volumes. The reading is the set of nodes they are published to.")

REGIONS = [
    _r("kubernetes", "platform", "Kubernetes decides what runs where", (2, 2, 69, 8), dict(
        novice="The program that starts everything on the three servers and listens to hear whether they are still there. If a line below it turns grey, it can't hear that server any more.",
        standard="It places programs on servers and listens for each server. A grey line is a server that no longer answers.",
        expert="Control plane: scheduling and node heartbeats.")),
    _r("person", "person", "The person on call", (78, 2, 19, 8), dict(
        novice="The administrator who looks after the servers. Not a part of the product. The question on every step is whether they have to get up.",
        standard="Drawn here, not a part. Without the module, or when the module stops, this person has to decide.",
        expert="The human in the loop.")),
    *[_r(f"server-{i + 1}", "server", f"Server {i + 1}", (2 + 24 * i, 16, 21, 16.5), _SERVER, grid=[3, 2]) for i in range(3)],
    _r("module", "manager", "Dell's module", (78, 16, 19, 16.5), dict(
        novice="The part this page is about. It watches for servers that have gone silent. Before it moves anything it asks the array below it what that server is doing.",
        standard="The resiliency module of Dell's Container Storage Modules. It finds databases on a silent server, asks the array, cuts the server off, and frees the databases to start elsewhere.",
        expert="CSM for Resiliency (podmon), a sidecar to the CSI driver.")),
    _r("array", "shelf", "The storage array", (2, 38, 96, 16.5), dict(
        novice="One storage box that all three servers share. All data passes through it, so it knows who is writing. That makes it the best witness there is.",
        standard="The shared storage. Every read and write passes through it, so it knows which servers are connected and which are writing.",
        expert="Shared array: PowerStore, PowerScale, PowerFlex, PowerMax or Unity XT.")),
    *[_r(f"disks-{i + 1}", "disk", f"Disks of 4 databases", (3 + 24 * i, 41.5, 19, 12), _DISKS, parent="array", grid=[4, 1]) for i in range(3)],
    _r("record", "record", "Who is writing?", (78, 41.5, 19, 12), dict(
        novice="What the array knows about the servers: which of them are connected, and whether any of them has written something in the last few seconds. Drawn as a block of its own, so that you can see it being asked.",
        standard="The array's knowledge of each server: connected or not, writing or not. Drawn as a block, not a separate part.",
        expert="Host connectivity and recent I/O, as returned by ValidateVolumeHostConnectivity."), parent="array"),
]

ANATOMY = IdeaAnatomy(
    id="csm-resiliency", name="Container Storage Modules", tagline="An add-on for Kubernetes that moves databases off a dead server, once the storage has confirmed that it is dead",
    height=56.5, left_caption="Three servers and their disks", right_caption="Who decides",
    kind_labels={"platform": "Kubernetes", "person": "a person, not a part", "server": "servers", "manager": "Dell's module", "shelf": "the array", "disk": "disks", "record": "what the array knows"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Kubernetes is a program that runs other programs on many servers. When a server stops answering, it starts them somewhere else. It doesn't dare do that with a database, because the silent server may still be alive and "
               "writing to the same disk. So the database is down until a person has looked. Dell's module asks the storage box, which sees every write. If the server really is quiet, the module locks it out and lets the "
               "databases start elsewhere. If it is still writing, the module keeps its hands off.",
        plain="When a server stops answering, Kubernetes won't move its databases, because the server might still be writing to their disks. Dell's module asks the storage box whether it is. If not, it locks the server out "
              "and the databases start on another one. If so, it does nothing.",
        standard="Kubernetes leaves a database on a silent server where it is, because two copies on one disk would ruin the data. Dell's resiliency module asks the storage array, which sees every write. If the server is quiet, the module cuts it "
                 "off and the databases start elsewhere. If it is still writing, the module does nothing, and a person has to look.",
        technical="CSM for Resiliency handles labelled StatefulSet pods on failed nodes: check array connectivity and I/O, unpublish the volumes, force-delete the pods, taint the node. It aborts while I/O continues. "
                  "Exclusive with Kubernetes' non-graceful node shutdown.",
        expert="Array-validated fencing for StatefulSets on NotReady nodes. Aborts on live I/O."),
    stats=[Stat(label="In this example", value="3 servers, 12 databases (illustrative)"), Stat(label="Kubernetes gives a server up after", value="typically 40 seconds"),
           Stat(label="Acts on", value="only what carries its label"), Stat(label="Arrays", value="PowerStore, PowerScale, PowerFlex, PowerMax, Unity XT"),
           Stat(label="Time for the move", value="not given by Dell"), Stat(label="During an array upgrade", value="switch it off")],
)
