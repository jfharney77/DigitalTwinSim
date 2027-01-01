"""Four XC770 servers side by side, each with a place for the machine and a shelf of bricks.

One brick is 10 GB of one virtual machine's data. The network below has a port
under every server, so a line shows which shelf gives and which one takes.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_SERVER = dict(novice="One of four equal servers, each as tall as two shelves of a rack. A small program on each of them looks after the shelf and talks to the other three. It is "
                      "this program that notices when something is missing and fetches it.",
               standard="One XC770: 2U, two Intel Xeon 6 processors, up to 16 drives. On each runs a Nutanix storage helper, a virtual machine of its own, that serves the local "
                        "drives and fetches from the others.",
               expert="XC770 node, 2U, 2 × Xeon 6, 16 × E3.S, one CVM.")
_SLOT = dict(novice="The place where the virtual machine can run. It is a whole computer made of software, so it can leave one server and go on in another without stopping.",
             standard="Where the virtual machine runs. Moving it copies its memory and leaves its data behind, so the move takes about a minute.",
             expert="VM placement. Live migration moves RAM, not extents.")
_SHELF = dict(novice="The server's own disks, with this one machine's data on them. One brick is ten gigabytes. Yellow bricks are at home with the machine. Blue ones are copies "
                     "on other servers. Bricks that are only outlined have not been opened for a long time.",
              standard="This machine's data on the server's own drives, ten gigabytes to a brick. Yellow lies where the machine runs, blue on another server. An outline is data "
                       "that nobody has opened since the move.",
              expert="Local extents of this vDisk, 10 GB per cell. Yellow local, blue remote replica, outline cold.")
_PORT = dict(novice="The server's plug in the network. A line shows when a brick goes out here or comes in.",
             standard="The server's connection to the network. It is busy when a piece has to come from another server, or when a second copy is written.",
             expert="Node uplink: remote reads and replication.")

REGIONS = [
    region
    for i, s in enumerate("abcd")
    for x in [2 + 25 * i]
    for region in (
        _r(f"server-{s}", "server", f"Server {s.upper()}", (x, 2, 21, 37), _SERVER),
        _r(f"slot-{s}", "slot", "Virtual machine", (x + 1.5, 5.5, 18, 8.5), _SLOT, parent=f"server-{s}"),
        _r(f"shelf-{s}", "shelf", "Its data on this shelf", (x + 1.5, 17, 18, 20.5), _SHELF, parent=f"server-{s}", grid=[10, 10]),
    )
] + [
    _r("network", "network", "Network", (2, 44, 96, 11), dict(
        novice="The cables between the servers. A brick that has to come across them takes longer than one from the machine's own shelf.",
        standard="The network that joins the four servers. Reads that stay inside a server don't touch it, and that is the point of keeping data at home.",
        expert="Cluster network, east-west: replicas and remote reads.")),
    *[_r(f"port-{s}", "port", f"Port of {s.upper()}", (3.5 + 25 * i, 47.5, 18, 6), _PORT, parent="network") for i, s in enumerate("abcd")],
]

ANATOMY = IdeaAnatomy(
    id="xc-core-xc770", name="XC Core XC770", tagline="A server for a cluster that stores its data on its own drives",
    height=57, left_caption="Four servers of one cluster", right_caption="One brick is 10 GB",
    kind_labels={"server": "servers", "slot": "where the machine runs", "shelf": "drives", "network": "network", "port": "network ports"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="The XC770 is a server that is used in groups of three or more, without a separate storage machine. The servers share their disks with the help of software from the "
               "firm Nutanix. The programs run inside virtual machines, which can move from one server to another in a minute. The software keeps a machine's data on the server "
               "where it runs, because that is quickest. When the machine moves, the data stays behind. Each piece follows the first time it is needed. Pieces that nobody "
               "needs never follow.",
        plain="A server for groups that share their disks. A machine's data lies on the server where it runs. When it moves, the data stays, and each piece comes after when it is "
              "first used. What is never used never comes.",
        standard="The XC Core XC770 is a 2U server prepared for Nutanix software. In a cluster of them, what a virtual machine writes lands on its own server's drives, with a second copy "
                 "elsewhere. So it reads at home. When it moves, only its memory goes with it. Data follows piece by piece as it is read, the working part within days or weeks, "
                 "the old part perhaps never.",
        technical="PowerEdge-based Nutanix node, 2 × Xeon 6, up to 245 TB. Writes keep one replica on the VM's node. After a migration, extents are localised on read; replicas "
                  "that already lie on the new node are served locally.",
        expert="XC Core on 17G, BYO Nutanix licence. Data locality: write-local, localise-on-read, cold extents stay remote. Locality restarts after every migration."),
    stats=[Stat(label="Height", value="2U"), Stat(label="Processors", value="2 × Intel Xeon 6"), Stat(label="Drives", value="up to 16 E3.S, 245 TB"),
           Stat(label="Memory slots", value="32"), Stat(label="Cluster", value="one alone, or 3 and up"), Stat(label="Licence", value="XC Core: your choice; XC Plus: included")],
)
