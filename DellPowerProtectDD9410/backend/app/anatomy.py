"""The pair of controllers, the shelves both can reach, who sends to them, and the night as a strip."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("waits", "server", "Backups over DD Boost", (2, 2, 21, 11), dict(
        novice="The backup program of most of the servers. It talks to the store in Dell's own way, called Boost. If the store goes silent, it waits and tries again.",
        standard="Backups over DD Boost, Dell's own protocol. The program waits and goes on, if it is set to wait longer than the takeover takes. Here it waits 30 "
                 "minutes.",
        expert="Boost clients, 30 min retry assumed.")),
    _r("stops", "server", "File server over NDMP", (2, 15.5, 21, 11), dict(
        novice="An older file server that sends its backup in its own way, called NDMP. If the store goes silent, the job breaks off and has to be started again by a person.",
        standard="A file server backed up over NDMP. After a break the job has to be started by hand. The same goes for CIFS and for virtual tape.",
        expert="NDMP stream; CIFS and VTL behave alike.")),
    _r("person", "operator", "The person on call", (2, 29, 21, 9), dict(
        novice="Whoever would have to come in or log on. In this story they start at eight. Not a part of the product.",
        standard="The administrator, here at 08:00 in this story. Not a part.", expert="Operator, on site 08:00. Not a component.")),
    _r("first", "controller", "First controller", (35, 2, 25, 14), dict(
        novice="The brain of the store: a server that receives all the backups, throws out what it already has, and writes the rest to the disks.",
        standard="The working node. It takes in every backup, keeps each piece of data once, and owns the shelves.",
        expert="Active node: 2 × 16 cores, 768 GB, owns the filesystem.")),
    _r("second", "controller", "Second controller", (35, 24, 25, 14), dict(
        novice="A second server, the same as the first, that does no work of its own. It receives a copy of each new write and listens for signs of life. "
               "If the first one dies, it takes its place.",
        standard="The standby node, identical to the first. It keeps a copy of the first one's protected memory and serves nobody until it has to.",
        expert="Standby node, mirrored SDPM, heartbeat over two bonded 25 Gb/s ports.")),
    _r("shelves", "storage", "Outside the controllers", (72, 2, 26, 36), dict(
        novice="The shelves with the disks stand outside the controllers, with cables to both. That is why the second one can take over without moving anything.",
        standard="Everything stored is out here, cabled to both nodes. Only one of them owns it at a time.", expert="Shared enclosures, single owner at a time.")),
    _r("cache", "cache", "Cache drives", (74, 6, 22, 11), dict(
        novice="Five fast drives with the lists that say where everything is. In a store with one controller they are inside it. For a pair they have to be out here, in a "
               "shelf of their own, or they would be lost with the first controller.",
        standard="Five 3.84 TB drives with the lookup lists. A single DD9410 has them inside, a pair has them in an outside shelf, the FS240.",
        expert="5 × 3.84 TB SSD: internal on a single node, FS240 shelf for HA."), parent="shelves"),
    _r("disks", "storage", "Disk shelves with the backups", (74, 20, 22, 16), dict(
        novice="The backups themselves, on hard disks. When a controller dies nothing in here is lost. Somebody just has to be able to reach it.",
        standard="The backups, 186 to 748 TB of room. A dead controller does them no harm.", expert="Active tier, 186 to 748 TBu."), parent="shelves"),
    _r("night", "timing", "The night, midnight to 08:00: one square, ten minutes", (2, 42.5, 96, 11), dict(
        novice="Midnight on the left, eight in the morning on the right. Green is a backup that runs, orange is waiting for the second controller, and dark is "
               "nothing at all. Drawn here to count the time; it isn't a part.",
        standard="480 minutes from midnight to 08:00. Green is backing up, orange is waiting, dark is standing still. Not a part.",
        expert="Backup window in ten-minute slots."), grid=[48, 1]),
]

ANATOMY = IdeaAnatomy(
    id="dd9410", name="PowerProtect Data Domain DD9410", tagline="A store for backups, with one controller or two",
    height=55.5, left_caption="Who sends", right_caption="Where it is kept",
    kind_labels={"server": "who sends", "operator": "a person, not a part", "controller": "controllers", "storage": "disks", "cache": "cache drives", "timing": "the night, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A company's servers send their backups to one large store every night. The store is a server, called a controller, with shelves of disks behind it. If "
               "the controller breaks at two in the morning, the rest of that night has no backup. You can buy the store with a second controller. It does nothing on any "
               "normal night. When the first one dies, it takes over in about ten minutes, by itself. Whether that saves the night depends on the backup programs: "
               "some wait for ten minutes and carry on, and some have to be started again by a person.",
        plain="A backup store can be bought with one controller or two. The second does no work until the first one dies, and then takes over in about ten minutes. That "
              "saves the night for backup programs that wait. Those that can't wait stand still until somebody starts them again.",
        standard="The DD9410 is a deduplicating backup store that can be bought with a second controller. The second one receives a copy of every new write and serves "
                 "nobody. When the first one fails, it takes over the shelves in about ten minutes without help. A backup program that waits longer than that loses "
                 "ten minutes. A job over NDMP, CIFS or virtual tape has to be started again by hand, so for it the night is lost all the same.",
        technical="Active-standby HA: identical nodes, SDPM mirrored over 25 GbE RDMA, cache in an external FS240, shared shelves. Failover is automatic and takes about 10 "
                  "minutes. Boost clients resume if their retry window covers it; CIFS, VTL and NDMP need a manual restart.",
        expert="DD9410 HA: ~10 min automatic failover, no acknowledged write lost. Worth it if client timeouts exceed the gap; not for NDMP, CIFS or VTL overnight."),
    stats=[Stat(label="Room for backups", value="186 to 748 TB"), Stat(label="Controllers", value="one, or one working and one waiting"),
           Stat(label="Takeover", value="about 10 minutes, for the family"), Stat(label="Between the two", value="4 ports of 25 Gb/s"),
           Stat(label="Cache drives", value="5 × 3.84 TB, outside in a pair"), Stat(label="Processors", value="2 × 16 cores in each")],
)
