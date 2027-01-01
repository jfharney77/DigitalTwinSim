"""A PERC, three full disks and a fourth, drawn as stripes, and what Windows sees of them."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .engine import STRIPES
from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_DISK = dict(
    novice="One of the disks that belong together. Yellow squares hold pieces of files, blue ones the sums that can replace a lost disk, green ones are free, and dark ones are empty and can't be used yet.",
    standard="A member of the array, 4 TB, drawn as twelve squares of a third of a terabyte. Yellow: files. Blue: protection. Green: free. Dark: empty and out of reach.",
    expert="Array member, 4 TB, 12 cells. Data, parity, free, unusable.")
_NEW = dict(
    novice="The disk that is added. At first it is empty, and the rows of the others don't reach it.",
    standard="The added disk. It gives room only when stripes run over it, and that means laying all of them anew.",
    expert="Added member, 4 TB.")

REGIONS = [
    _r("people", "people", "People who save files", (2, 2, 16, 14), dict(
        novice="Everybody whose files lie on this server. They work on while the disk is added, and they feel it.",
        standard="Users and programs that write to the array. They can go on, and every write takes longer until the work is done.",
        expert="Hosts issuing writes.")),
    _r("card", "raid-card", "PERC, the card in front of the disks", (24, 2, 52, 14), dict(
        novice="A card in the server through which everything goes that is saved. It lays the rows across the disks, and now it has to lay all of them again.",
        standard="Dell's RAID card. It builds the stripes, works out the protection and carries out the expansion on its own.",
        expert="PERC RAID controller. Runs the reconfiguration in firmware.")),
    _r("fast-memory", "fast-store", "Fast memory for writing", (25.5, 5.8, 24, 9), dict(
        novice="Very fast memory on the card. New work goes here first, and so saving is quick. While the disks are being rearranged it isn't used for this.",
        standard="The card's write cache. During an expansion the card switches to writing straight to the disks, for all its arrays.",
        expert="Write-back cache; forced to write-through during OCE."), parent="card"),
    _r("carrier", "carrying", "Carrying the stripes", (52, 5.8, 22.5, 9), dict(
        novice="The part of the card's work that picks up every row and lays it down again. The number says how far it is.",
        standard="The expansion itself: it reads each stripe and writes it across four disks, from the top down.",
        expert="Restripe engine and its watermark."), parent="card"),
    *[_r(f"disk-{i + 1}", "disk", f"Disk {i + 1}", (24 + 13.33 * i, 21, 12, 33), _DISK, grid=[1, STRIPES]) for i in range(3)],
    _r("disk-4", "disk", "New disk", (64, 21, 12, 33), _NEW, grid=[1, STRIPES]),
    _r("repair", "safety", "Repair, if a disk dies", (2, 21, 16, 14), dict(
        novice="If a disk dies and a spare is in the server, the card rebuilds it by itself. During the carrying it doesn't. The repair waits until everything is done.",
        standard="An automatic rebuild onto a spare. Dell's guide says that it won't start until the expansion is complete. So the array spends its slow days with less help than usual.",
        expert="Auto-rebuild and copyback deferred until OCE completes.")),
    _r("clock", "count", "Hours of carrying", (2, 40, 16, 14), dict(
        novice="How long it has been going on. The pace is that of one person who wrote about it, and yours may be quite different.",
        standard="Drawn here to keep the time. It assumes 100 GB an hour, the pace of one user in Dell's forum. Dell gives no figure.",
        expert="Elapsed, at 100 GB/h from one forum report."), gauge="up"),
    _r("windows", "volume", "What Windows sees", (82, 2, 16, 52), dict(
        novice="The room that people have. It doesn't grow when the disk goes in, and not when the carrying is done. Somebody has to tell Windows to use it.",
        standard="The volume in the operating system. It keeps its size until somebody extends it, however large the array has become.",
        expert="OS volume. Extend after the virtual disk has grown."), gauge="up"),
]

ANATOMY = IdeaAnatomy(
    id="perc-capacity-expansion", name="PERC online capacity expansion", tagline="A disk added to a full array while people work, by laying down everything again",
    height=56, left_caption="Yellow: files. Blue: protection. Green: free. Dark: can't be used", right_caption="What the users have of it",
    kind_labels={"people": "users", "raid-card": "RAID card", "fast-store": "write cache", "carrying": "the work itself", "disk": "disks", "safety": "automatic repair", "count": "a clock, not a part", "volume": "volume in Windows"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="In a server several disks work as one, so that a disk may die and nothing is lost. Every file is spread over all of them. If such a group is full, a disk can be added, and nobody has to stop working. But a file that is "
               "spread over three disks doesn't use a fourth. So the card in front of the disks picks up everything and lays it down again over four. That can take days, saving is slow in the meantime, and at the end Windows must "
               "still be told.",
        plain="A disk can be added to a full group of disks without stopping the server. Everything on the group has to be laid down again to use it. That takes long, and saving is slow until it is done.",
        standard="Online capacity expansion adds disks to an array of a PERC card in use. The card rewrites every stripe over the larger number of disks. Until it is finished the write cache is off, an automatic repair would have to wait, "
                 "and no room is won. In the example 8 TB are carried to win 4, in about 80 hours at one user's pace. Then the volume has to be extended.",
        technical="OCE on PERC restripes the whole virtual disk, n − 1 disks of data for each disk added. All virtual disks run write-through, automatic rebuild and copyback are deferred. Not for RAID 50/60 or shared disk groups. Extend the volume last.",
        expert="Full restripe under write-through with deferred rebuilds. 8 TB moved for 4 won; about 80 h at 100 GB/h. Then extend."),
    stats=[Stat(label="Can be done", value="in use, with RAID 0, 1, 5, 6 and 10"), Stat(label="Not with", value="RAID 50 or 60, or arrays that share disks"), Stat(label="Write cache", value="off until it is done"),
           Stat(label="Automatic repair", value="waits until it is done"), Stat(label="In the example", value="8 TB carried to win 4"), Stat(label="How long", value="Dell gives no figure")],
)
