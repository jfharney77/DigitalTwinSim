"""The ME5284 from above: the space in front of the rack on the left, the two drawers, and the back on the right."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, PER_DRAWER, PER_ROW
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


GRID = [PER_ROW, PER_DRAWER // PER_ROW]
_CTRL = dict(
    novice="One of two small computers at the back of the box. They decide which disk a piece of data goes to. If one breaks, the other does all the work until it is replaced.",
    standard="One of two controllers. Both work at the same time, and either can carry on alone.",
    expert="Controller module, dual-active, 16 GB.")

REGIONS = [
    _r("drawer-out", "outside", "In front of the rack", (2, 2, 31, 20), dict(
        novice="The space in front of the rack. When the upper drawer is pulled out, its 42 disks are here and no longer inside the box. Yellow is a disk that goes on working out in the open.",
        standard="Where the upper drawer is while it is pulled out. The same 42 disks, drawn in yellow while they work in the open.",
        expert="The top drawer in its extended position."), grid=GRID),
    _r("old-disk", "swap", "The dead disk", (2, 26.5, 14.5, 8.5), dict(
        novice="The disk that broke. Once it has been let loose, it needs half a minute to stop turning before it can be lifted out.",
        standard="The failed disk. After it is released it gets 30 seconds to stop turning.", expert="Failed DDIC; 30 s spin-down.")),
    _r("new-disk", "swap", "The new disk", (18.5, 26.5, 14.5, 8.5), dict(
        novice="The disk that takes its place. It must be of the same kind and at least as large. It should lie ready before the drawer is opened.",
        standard="The replacement, of the same type and at least as large. Dell says not to take a disk out before it is there.", expert="Replacement DDIC, same type, ≥ capacity.")),
    _r("data", "count", "The dead disk's data", (2, 38, 31, 8), dict(
        novice="Not a part. It says how the data from the broken disk is doing. The other disks work it out and write it down again, on room they have kept free.",
        standard="Drawn here, not a part: whether the failed disk's data has been written again on the free room of the others. How long that takes depends on the disk and the load, and Dell gives no time.",
        expert="ADAPT rebuild state. Duration not published.")),
    _r("clock", "count", "The drawer has been open for", (2, 49, 31, 8.5), dict(
        novice="A stopwatch, not a part of the box. A drawer may stay open for two minutes. After that the disks may get too hot.",
        standard="Drawn here, not a part: the time since the drawer was opened, against Dell's limit of two minutes.", expert="Drawer-open timer against the 2-minute limit."), gauge="right"),
    _r("top-drawer", "drive", "Upper drawer, inside the box", (42, 2, 31, 20), dict(
        novice="The upper drawer, seen from above, with 42 disks in three rows. When it is pulled out, this place is empty.",
        standard="The upper of the two drawers: 42 disks, three rows of 14, all standing upright. Empty while the drawer is out.", expert="Drawer 0: 3 × 14 DDICs."), grid=GRID),
    _r("bottom-drawer", "drive", "Lower drawer, inside the box", (42, 26, 31, 20), dict(
        novice="The lower drawer, with another 42 disks. It stays shut in this story, and nothing happens to it.",
        standard="The lower drawer with the other 42 disks. It stays shut throughout.", expert="Drawer 1: 3 × 14 DDICs, closed throughout."), grid=GRID),
    _r("fans", "fan", "Fans", (42, 49, 14.5, 8.5), dict(
        novice="Fans that draw air in at the front, over the disks and out at the back. With a drawer pulled out, part of the air takes another way.",
        standard="Fan modules that pull air from front to back. An open drawer breaks that path, which is why its time is limited.", expert="Fan cooling modules, front to back.")),
    _r("power", "psu", "Two power supplies", (58.5, 49, 14.5, 8.5), dict(
        novice="They feed the box, and one can stand in for the other. They need a socket of 200 volts or more, which an ordinary American office doesn't have.",
        standard="Two supplies of 2,200 W that cover for each other, on 200 to 240 V only.", expert="2 × 2,200 W, high line only.")),
    _r("controllers", "controller", "Controllers", (80, 2, 18, 42), dict(
        novice="The back of the box, with its two small computers. Cables lead from here to both drawers.",
        standard="The two controllers at the back, joined to both drawers by cables. The cables of a drawer have to move with it.", expert="Controller pair, cabled to both drawers.")),
    _r("controller-a", "controller", "Controller A", (81.5, 6, 15, 17), _CTRL, parent="controllers"),
    _r("controller-b", "controller", "Controller B", (81.5, 25, 15, 17), _CTRL, parent="controllers"),
    _r("servers", "server", "Servers", (80, 49, 18, 8.5), dict(
        novice="Not a part of the box. These are the computers that keep their data in it.",
        standard="The servers that use the store. They talk to the controllers and never to a disk.", expert="Attached hosts.")),
]

ANATOMY = IdeaAnatomy(
    id="me5284", name="PowerVault ME5284", tagline="A box with 84 disks in two drawers",
    height=59.5, left_caption="In front of the rack", right_caption="The back of the box",
    kind_labels={"outside": "a drawer pulled out", "swap": "the disk that is changed", "count": "counts, not parts", "drive": "drawers of disks", "fan": "fans", "psu": "power supplies", "controller": "controllers",
                 "server": "servers"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This box stores data for the servers of a company. It holds 84 disks, far more than would fit side by side at its front, so they stand in two drawers. When a disk breaks, somebody pulls out the "
               "drawer it is in, and 41 healthy disks come along. They don't stop. Their cables move with them, and they go on working out in the open. The catch is heat. With a drawer out, the air inside "
               "goes the wrong way, and so the drawer has to be shut again within two minutes.",
        plain="Eighty-four disks stand in two drawers. To change one, you pull out 42, and the other 41 keep working on cables that move along. The drawer must be shut within two minutes, or the box may get too hot.",
        standard="The PowerVault ME5284 is a storage box five units high, with 84 disks in two drawers and two controllers. To change a disk, you pull out its drawer, and the 41 others in it go on working. "
                 "Dell allows two minutes, since an open drawer spoils the airflow. In Dell's PowerScale A3100 healthy disks do go off with their drawer, and there the layout of the data makes up for it.",
        technical="5U84, two 42-slot drawers, dual-active controllers, 12 Gb/s SAS. Drives stay online with the drawer extended. Drawer-open limit 2 minutes, of which 30 s is spin-down. ADAPT rebuilds "
                  "without waiting for the new drive.",
        expert="Dense top-loader. I/O survives an open drawer; the thermal budget is 120 s."),
    stats=[Stat(label="Disks", value="84 of 3.5 inches"), Stat(label="Drawers", value="2, with 42 disks each"), Stat(label="A drawer may be open for", value="2 minutes"), Stat(label="Controllers", value="2, both at work"),
           Stat(label="Height", value="5U, 22 cm"), Stat(label="Weight, full", value="up to 135 kg"), Stat(label="Smallest order", value="28 disks"), Stat(label="Power", value="200 to 240 V")],
)
