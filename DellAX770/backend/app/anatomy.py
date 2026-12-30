"""Two servers with their drives, the cable between them, and the office that depends on them."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_DRIVES = dict(novice="Eight drives, the parts that keep the data when the power is off. Yellow drives hold the piece of data this story follows. Blue ones hold everything else. Orange is a drive that has died, and a dark one can't be "
                      "reached because its server is off.",
               standard="Eight NVMe drives of 4 TB. Yellow marks the drives that hold the piece the story follows, blue the others, orange a dead one. Dark drives sit in a server that is off.",
               expert="8 × NVMe capacity drives. Yellow: the tracked slab.")
_ROOM = dict(novice="How full the drives of this server are that still work. The rest is room for new copies.",
             standard="Copies on this server's working drives, against the room they have. The free part is what a repair can use.",
             expert="Pool use per node, reserve included.")
_WORK = dict(novice="The programs the office works with. They run on either server and need the data to be there.",
             standard="The virtual machines of the office. They can run on either server for as long as the data can be read.",
             expert="VMs on the node.")

REGIONS = [
    _r("server-a", "server", "Server A", (1.5, 1.5, 38, 38), dict(
        novice="One of the two servers. In this story it is switched off for an update.",
        standard="An AX-770, Dell's server for Azure Local. In this story it goes down for an update.",
        expert="AX-770, node A; taken down for maintenance.")),
    _r("drives-a", "drives", "Eight drives", (3, 5, 35, 16), _DRIVES, parent="server-a", grid=[8, 1]),
    _r("room-a", "room", "Filled with copies", (3, 22.8, 35, 7), _ROOM, parent="server-a", gauge="right"),
    _r("work-a", "work", "The office's programs", (3, 31.5, 35, 6.8), _WORK, parent="server-a"),

    _r("server-b", "server", "Server B", (60.5, 1.5, 38, 38), dict(
        novice="The other server. While A is off, everything depends on this one.",
        standard="The second AX-770. While A is off it does all the work and holds the only copies within reach.",
        expert="AX-770, node B; the survivor.")),
    _r("drives-b", "drives", "Eight drives", (62, 5, 35, 16), _DRIVES, parent="server-b", grid=[8, 1]),
    _r("room-b", "room", "Filled with copies", (62, 22.8, 35, 7), _ROOM, parent="server-b", gauge="right"),
    _r("work-b", "work", "The office's programs", (62, 31.5, 35, 6.8), _WORK, parent="server-b"),

    _r("witness", "net", "Witness", (44.5, 1.5, 11, 9), dict(
        novice="A small third party outside both servers. If they lose sight of each other, it decides which of them goes on. It keeps no data.",
        standard="A small vote kept outside the two servers. With it, one server alone still has a majority. It holds no data.",
        expert="Cluster witness; quorum only.")),
    _r("switch", "net", "Office switch", (44.5, 21, 11, 13), dict(
        novice="The box that joins the servers to the computers in the office.",
        standard="The network switch between the office and the two servers. The cable for copies runs past it, straight from server to server.",
        expert="ToR for client traffic; storage is back to back.")),
    _r("people", "people", "People in the office", (43, 43, 14, 10), dict(
        novice="The people who work with the files. What they notice is what counts in this story.",
        standard="The users. They notice nothing as long as one copy of every piece can be read.",
        expert="Clients.")),
    _r("piece", "count", "The yellow copies", (1.5, 43, 21, 10), dict(
        novice="A count, not a part. Every yellow field is a copy of the yellow piece that can be read right now. A dark field is a copy out of reach.",
        standard="Drawn here, not a part: the copies of the piece the story follows, yellow in reach and dark out of reach.",
        expert="Reachable copies of the tracked slab."), grid=[4, 1]),
    _r("data", "count", "Data the drives can hold", (24.5, 43, 15, 10), dict(
        novice="A count, not a part. This is how much different data fits, after all the copies are paid for. It is the price of having more copies.",
        standard="Drawn here, not a part: the usable space, after copies and free room. 14 TB with four copies and 28 with two.",
        expert="Usable capacity: 14 or 28 TB of 64 raw.")),
    _r("files", "people", "The office's files", (60.5, 43, 38, 10), dict(
        novice="All the documents, pictures and lists of the office. If one piece can't be read, the whole store is shut.",
        standard="The volume with the office's files. If some of its pieces have no copy in reach, all of it goes offline.",
        expert="The volume: online or offline as a whole.")),
]

ANATOMY = IdeaAnatomy(
    id="ax770", name="AX-770 for Azure Local", tagline="Two servers for a small office, and four copies of everything",
    height=54.5, left_caption="Server A, switched off for an update in the story", right_caption="Server B, alone in that hour",
    kind_labels={"server": "servers", "drives": "drives", "room": "how full the drives are", "work": "programs", "net": "network and witness", "people": "the office", "count": "a count, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A small office has two servers that keep the same data, so that one may be switched off. While it is off, the other holds the only copy that can be reached. If a drive breaks in that hour, the office stops. "
               "There is a way to prevent that. Each server can keep everything twice as well, on different drives. Then a server and a drive may be gone at the same time and the work goes on. The price is high: "
               "everything is stored four times, and of four terabytes bought, one is there to use.",
        plain="Two servers that keep every piece of data four times, two copies in each. One server can be off and a drive in the other can die, and the office goes on working. Only a quarter of the space can be used.",
        standard="The AX-770 is Dell's server for Azure Local. Two of them mirror each other. If each also mirrors itself, a server and a drive can be lost at the same time and the files stay open. With 64 TB of drives that "
                 "leaves 14 TB for data. A plain mirror would hold 28 and would stop.",
        technical="Two-node Azure Local with nested two-way mirror: two copies per node on different drives, 25% efficiency, tolerates one node plus one drive. Plain two-way mirror: 50%, one fault at a time.",
        expert="Nested two-way mirror on two nodes: survives node + drive at 25% efficiency."),
    stats=[Stat(label="Servers", value="2, joined directly"), Stat(label="Copies of everything", value="4, two in each"), Stat(label="Bought", value="64 TB"), Stat(label="Usable", value="14 TB, or 28 with two copies"),
           Stat(label="Survives", value="a server and a drive together"), Stat(label="Most in one AX-770", value="245 TB")],
)
