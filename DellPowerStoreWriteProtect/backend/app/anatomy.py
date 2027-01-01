"""A tank of 100 TB, the doors in front of it, and the collector behind it."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import ALERTS, FACTS, SERVERS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("hungry", "machine", "One server that stores a lot", (2, 2, 16, 14), dict(
        novice="One of the 25 servers. Its data grow much faster than those of the others, and in this story it is the one that uses up the last space. It does nothing forbidden.",
        standard="One of the 25 servers, whose volume grows much faster than the others. It fills the appliance, and the refusal hits all of them.",
        expert="The noisy tenant: one thin volume with runaway growth.")),
    _r("others", "machine", "24 other servers", (2, 19, 16, 33), dict(
        novice="The other 24 servers, one square each. They store a little each day and a little is enough for them. When the box is full, they are refused like everybody else.",
        standard="The other 24 servers, one square each. They write little, and at 100% they are refused all the same.",
        expert="24 hosts with flat growth, hit by the same WPM."), grid=[4, 6]),
    _r("write-doors", "gate", "Who may write", (24, 2, 14, 34), dict(
        novice="One square for each of the 25 volumes. Green means that its server can store something new. Orange means that the box refuses. They change all at once, never one by one.",
        standard="Drawn here, one square for each of the 25 volumes: green can be written to, orange is read-only. They always change together.",
        expert="Volume access state. Read/write or read-only, for the whole appliance at once."), grid=[5, 5]),
    _r("read-door", "gate", "Reading", (24, 40, 14, 12), dict(
        novice="Reading needs no new space. So what has been stored can still be fetched when the box is full.",
        standard="Reading needs no free space, and a read-only volume can still be read.",
        expert="Reads continue: the volumes are read-only, not offline.")),
    _r("tank", "space", "The 100 TB, one square for each", (44, 2, 28, 50), dict(
        novice="All the space of the box, drawn like a tank that fills from the bottom. One square is one terabyte. Yellow is data, blue has been deleted and not yet been collected, and green is free.",
        standard="The space that all volumes share, one square for each terabyte. Yellow is data, blue is deleted and not yet collected, green is free.",
        expert="Physical capacity of the appliance, 1 TB per cell: data, pending reclaim, free."), grid=[10, 10]),
    _r("bell", "watch", "Alerts sent so far", (76, 2, 22, 11), dict(
        novice="The warnings that the box sends to whoever looks after it, at 70, 80 and 90 percent and at each percent from 95 to 99. They change nothing by themselves. Somebody has to act on them.",
        standard="The eight alerts, at 70, 80, 90 and 95 to 99 percent. They only tell. Until the last space is gone, nothing else changes.",
        expert="Capacity alerts at 70/80/90/95 to 99%. Advisory only."), grid=[len(ALERTS), 1]),
    _r("collector", "helper", "Collects deleted space", (76, 17, 9, 17), dict(
        novice="A program inside the box that goes round afterwards and picks up what was deleted. Only then is the space free. It works in the background and takes hours.",
        standard="The background process that turns deleted data into free space. Dell says to wait several hours for it.",
        expert="Background space reclamation, hours to complete.")),
    _r("system-space", "reserve", "Space for its notes", (89, 17, 9, 17), dict(
        novice="A small part of the box that belongs to the box itself. The collector needs some of it to keep track of its work. If this is used up as well, nothing may be deleted, and only new drives or "
               "Dell can help.",
        standard="The space for the system's own data. Collecting uses some of it first. If it has run out too, Dell says not to delete anything, but to add drives or call support.",
        expert="System-data capacity. Consumed up front by reclaim; if exhausted, don't delete, add drives or escalate.")),
    _r("drives", "spare", "Room for more drives", (76, 38, 22, 14), dict(
        novice="Free places for more drives. Adding some is what Dell recommends first, because nothing has to be thrown away for it. They have to be ordered, so it helps to begin early.",
        standard="Places for more drives: the way out that Dell recommends first. Drives have to be bought and delivered, so the early alerts are the time to order.",
        expert="Capacity expansion, Dell's preferred remedy for both user-data and system-data WPM.")),
]

assert SERVERS == 25

ANATOMY = IdeaAnatomy(
    id="powerstore-write-protect", name="PowerStore Write Protect Mode", tagline="What a storage appliance does when its last space is gone",
    height=54, left_caption="Servers", right_caption="What helps to make room",
    kind_labels={"machine": "servers", "gate": "writing and reading", "space": "shared space", "watch": "alerts", "helper": "collector", "reserve": "space of the system itself", "spare": "free drive places"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A PowerStore is a box in which many servers keep their data. They share its space, and each of them is usually promised more than it uses. If the space runs out one day, the box refuses "
               "every new piece of data, from every server, so that nothing is accepted that it can't keep. Reading still works. The way out takes patience: whoever deletes something gets the space back only after "
               "hours, when the box has collected it. This is why the first warning comes at 70 percent.",
        plain="Many servers share the space of one box. When it is full, nobody can store anything, and everything can still be read. Deleting helps only hours later, because the deleted space has to be "
              "collected first.",
        standard="When a PowerStore appliance reaches 100%, it goes into Write Protect Mode: all volumes become read-only, whoever filled it. It lets go once at least 16 GB have been won back. A deleted "
                 "volume counts only when it has been collected, which takes hours and needs some space itself. Dell advises staying below 85% and sends alerts from 70.",
        technical="WPM at 100% physical on the appliance: every write I/O fails, all volumes read-only. Exit at 16 GB reclaimed, then continue to 85% and clear the alert by hand. Reclaim is a background process and "
                  "needs system-data space. With system data exhausted: no deletes, add drives.",
        expert="Appliance-wide read-only at 100%. 16 GB reclaimed to exit, 85% to be done. Reclaim is asynchronous and costs system data first."),
    stats=[Stat(label="Writes stop", value="at 100%, for all volumes"), Stat(label="Writes start again", value="with 16 GB won back"), Stat(label="Dell advises", value="less than 85% used"),
           Stat(label="Alerts", value="70, 80, 90 and 95 to 99%"), Stat(label="Collecting deleted space", value="several hours"), Stat(label="First recommendation", value="add drives")],
)
