"""Normal storage on the left, the backup store on the right, and the hosts between them.

One square is one machine: green is at home, yellow runs out of the backup, orange is down.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("storage", "home", "Normal storage", (1, 1, 27, 36), dict(
        novice="Where the machines' files normally lie, one square for each machine. Green squares are at home here. Orange means that the storage is dead.",
        standard="The production storage, one square for each machine. Green: at home. Orange: lost with the old storage. Dark: free.",
        expert="Production datastore, one cell per VM."), grid=[8, 10]),
    _r("hosts", "engine-room", "Hosts", (34, 1, 21, 14), dict(
        novice="The large servers on which all the machines run. They don't care where a machine's files lie, as long as they can reach them.",
        standard="The servers that run the virtual machines. They can use files on the normal storage or in the backup store.",
        expert="ESXi hosts, mounting either datastore.")),
    _r("down", "waiting", "Machines that are down", (34, 19, 21, 18), dict(
        novice="The machines that nobody can use at the moment, one orange square for each.",
        standard="Machines that aren't running, one orange square for each.", expert="VMs offline."), grid=[16, 5]),
    _r("each", "count", "Requests a second for each guest", (1, 41, 27, 14), dict(
        novice="A count, not a part. How often each machine in the vault may ask for data every second, if all share alike. A large database wants far more.",
        standard="A count, not a part: Dell's 118,000 requests a second, shared equally by the machines in the store.", expert="118K IOPS over active sessions.")),
    _r("manager", "software", "Backup program", (34, 41, 21, 14), dict(
        novice="The program that makes the copies every night. It also starts machines from them, gives them more days, and moves them out.",
        standard="PowerProtect Data Manager. It starts the machines from their backups, extends their time, and moves or deletes them.",
        expert="PPDM: IA sessions, extend, migrate, delete.")),
    _r("vault", "store", "Data Domain, the backup store", (61, 1, 38, 54), dict(
        novice="A box built to keep many copies in little space. It keeps things very well. It wasn't built for people to work in all day.",
        standard="A Data Domain appliance. It stores backups with repeated pieces kept only once. Running machines is a side job for it.",
        expert="PowerProtect Data Domain, a dedupe appliance.")),
    _r("places", "guest", "64 places for guests", (63, 5, 34, 23), dict(
        novice="The guest room. A yellow square is a machine that is running straight out of its backup. There are 64 places, and leftovers from earlier use take up places too.",
        standard="The machines that can run out of the store at once, 64 at most. Leftovers of earlier starts count toward the limit.",
        expert="Concurrent IA sessions, cap 64."), grid=[16, 4], parent="vault"),
    _r("fast-disks", "disks", "Fast disks", (63, 31, 15.5, 10), dict(
        novice="A few fast disks inside the vault. They make it quick enough for its guests.",
        standard="SSDs inside the store that serve the running machines.", expert="DD SSD tier."), parent="vault"),
    _r("backups", "copies", "Backups", (81.5, 31, 15.5, 10), dict(
        novice="The copies of all eighty machines. While a machine is a guest here, its copy stands in for the very thing it was meant to protect.",
        standard="The nightly backups. As long as machines run from them, they are safety copy and working copy in one.", expert="Backup images, doubling as primary."), parent="vault"),
    _r("calendar", "limit", "Seven days", (63, 44, 34, 10), dict(
        novice="How long the guests may stay. Seven days are given at the start. Someone can add more, and has to think of it.",
        standard="The time a machine may run from the backup: seven days by default. It can be extended by hand.", expert="IA retention, 7 days default, extendable."), grid=[7, 1], parent="vault"),
]

ANATOMY = IdeaAnatomy(
    id="dd-instant-access", name="Data Domain Instant Access", tagline="A way to start lost computers straight out of their backup",
    height=56, left_caption="Where the machines should live", right_caption="Where their copies live",
    kind_labels={"home": "normal storage", "engine-room": "servers that run the machines", "waiting": "machines that are down", "count": "a count, not a part", "software": "backup program",
                 "store": "the backup store", "guest": "places for running machines", "disks": "fast disks", "copies": "backups", "limit": "the time allowed"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="When a company's storage dies, its virtual computers die with it. The copies in the backup store are safe, but copying them back can take a day or more. Instant Access skips the copying. The "
               "computers start from the copies where they lie, and people can work again. The price is easy to forget. There is room for 64 of them, and they may stay for seven days. The copy that was "
               "meant for safety is now the thing they live on. Someone has to move them out in time.",
        plain="Lost virtual computers can run straight out of their backup, without copying anything back first. Up to 64 can do so at once, for seven days unless the time is extended. Then they must be "
              "moved to real storage.",
        standard="Instant Access is a feature of Dell's Data Domain backup stores. It lets servers start virtual machines from their backups with no copying first, up to 64 at once. That turns a day of waiting "
                 "into a short interruption. It is a loan, though. The time is seven days unless someone extends it, the store is slower than real storage for heavy work, and the machines still have to be "
                 "moved out while they run.",
        technical="PowerProtect Data Manager exposes backup images on the Data Domain as a datastore. 64 concurrent VMs and 118,000 IOPS on a DD9910, 7-day default retention, extendable. Exit by Storage vMotion, "
                  "without downtime.",
        expert="PPDM/DD Instant Access: 64 sessions, 118K IOPS (DD9910), 7-day default. RTO in minutes; the restore is finished only after svMotion."),
    stats=[Stat(label="Machines at once", value="up to 64"), Stat(label="Requests a second, all together", value="up to 118,000, on a DD9910"), Stat(label="Time allowed", value="7 days, can be extended"),
           Stat(label="Copied back before the start", value="nothing"), Stat(label="Way out", value="a move while running")],
)
