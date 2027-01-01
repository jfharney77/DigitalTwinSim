"""Three zones side by side, two servers in each, and one square for every terabyte."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_ZONE = dict(
    novice="One of the separate sites that make up a cloud region. It has its own power, cooling and network, so that trouble in one zone stays there.",
    standard="An availability zone: a separate site in the same cloud region. The software treats everything in it as one group that may fail together.",
    expert="AZ, configured as one fault set.")
_SERVER = dict(
    novice="A rented computer with four drives, thirty terabytes in all. One square is one terabyte. Yellow holds a copy of data, blue is kept empty on purpose, green is a copy that was made "
           "again, and a dark square is free.",
    standard="One rented i3en.12xlarge server with four local drives of 7.5 TB. A square is 1 TB. Yellow: copies. Blue: kept empty. Green: copies made again after the loss. Dark: free.",
    expert="SDS on i3en.12xlarge, 30 TB instance store. 1 TB per cell: yellow used, blue spare, green rebuilt.")

_X = [2, 35.35, 68.7]
_W = 29.3

REGIONS = [
    _r("program", "program", "The program that uses the data", (2, 2, 96, 7), dict(
        novice="A program that handles payments. It sees one big disk and doesn't know which server a piece of its data is on.",
        standard="The application. A small piece of PowerFlex on its servers knows where every block is and asks the right storage server directly.",
        expert="Application hosts with the SDC client; direct I/O to every SDS.")),
    *[r for i, z in enumerate("ABC") for r in (
        _r(f"zone-{z.lower()}", "zone", f"Zone {z}", (_X[i], 14, _W, 28), _ZONE),
        _r(f"server-{z.lower()}1", "server", "Server 1", (_X[i] + 1, 17.6, 13.2, 23.4), _SERVER, parent=f"zone-{z.lower()}", grid=[5, 6]),
        _r(f"server-{z.lower()}2", "server", "Server 2", (_X[i] + 15.1, 17.6, 13.2, 23.4), _SERVER, parent=f"zone-{z.lower()}", grid=[5, 6]))],
    _r("one-block", "count", "Where one piece of the data is, zone by zone", (2, 45, 96, 9), dict(
        novice="A count, not a part. It follows one single piece of the data. The three fields stand under the three zones, and a lit field means that zone has a copy.",
        standard="Drawn here, not a part: one block and the zones where a copy of it can be read. Yellow is a copy from the first day, green one that was made again.",
        expert="Placement of one tracked block across the three fault sets."), grid=[3, 1]),
    _r("kept", "gauge", "Room kept empty for a rebuild", (2, 56, 62.65, 6.5), dict(
        novice="A count, not a part. It shows how much of the blue room is there. When it is used up, a second bad day would find nowhere to put new copies.",
        standard="Drawn here: the spare capacity that is within reach, against one zone's worth of 60 TB.",
        expert="Spare capacity available, of 60 TB."), gauge="right"),
    _r("rebuild", "gauge", "Making the lost copies again", (68.7, 56, 29.3, 6.5), dict(
        novice="A clock, not a part. It says how long it takes to write the lost copies again. The speed was measured by Dell with six servers like these.",
        standard="Drawn here: the time to write 40 TB again at the 5,439 MB/s that Dell measured with four servers left of six.",
        expert="Rebuild time at 5,439 MB/s, four SDS surviving.")),
]

ANATOMY = IdeaAnatomy(
    id="powerflexcloud", name="PowerFlex for Public Cloud", tagline="Block storage spread over three sites of a rented cloud",
    height=64, left_caption="One square is one terabyte", right_caption="Three zones of one cloud region",
    kind_labels={"program": "the program", "zone": "a zone of the cloud", "server": "rented storage servers", "count": "one piece of the data, followed", "gauge": "a count or a clock, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is storage software for people who rent their computers in a cloud. A cloud region is made of several separate sites, called zones. The software spreads the data over three of them and "
               "writes every piece twice, never both times in the same zone. If a whole zone loses power, nothing is lost and the program carries on. Then the software writes the missing copies "
               "again. For that it needs empty space, and the space has to be there before the bad day. So of every three terabytes you rent, only one ends up holding data.",
        plain="Storage software in a rented cloud. It keeps two copies of everything in two different sites. When one site fails, it makes the lost copies again in space that was kept empty. You rent "
              "three terabytes for every one you use.",
        standard="PowerFlex for Public Cloud joins the drives of rented servers in three zones into one pool. Every block has two copies in two zones, so a lost zone costs no data and needs no restore. "
                 "One zone's worth of space, a third, is kept empty so that the second copies can be made again at once. Of 180 TB rented, 60 hold data.",
        technical="Mesh-mirrored SDS on cloud instances, one fault set per AZ, at least six servers. Two copies and spare for one fault set leave a third of raw as usable. 40 TB rebuild in about two "
                  "hours at Dell's measured rate.",
        expert="Three fault sets, two copies, 1/3 spare: 3:1 raw to usable. AZ loss is ridden out, then re-mirrored in place."),
    stats=[Stat(label="Runs on", value="AWS and Microsoft Azure"), Stat(label="Copies of each block", value="2, in two zones"), Stat(label="Servers", value="at least 6 over three zones"),
           Stat(label="Rented here", value="6 × 30 TB = 180 TB"), Stat(label="Data that fits", value="60 TB"), Stat(label="Rebuild", value="5,439 MB/s, measured by Dell"),
           Stat(label="Once called", value="APEX Block Storage for AWS")],
)
