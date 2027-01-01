"""The same data twice: as the servers see it on top, and as it lies on the drives at the bottom.

Yellow is not packed, blue packed once, green packed twice. A square is half a
terabyte in both fields, so the lower field shows how much smaller it has become.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import DATA_TB, FACTS, MOST_OPEN, QUIET_DAYS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("data", "stored", "The data as the servers see it", (2, 2, 74, 18), dict(
        novice="Everything that the servers have stored. Each square is half a terabyte. Yellow is data that is left open, blue is packed once, and green is packed twice. The servers don't notice the difference.",
        standard=f"The {DATA_TB} TB that the servers have stored, half a terabyte to a square. Yellow is not packed, blue packed once, green packed twice.", expert="Host-visible capacity, 0.5 TB a cell. Yellow raw, blue inline, green EDC."), grid=[40, 5]),
    _r("open", "way", "Left open", (2, 25.5, 22.6, 9.5), dict(
        novice="Like the coat for every day on its hanger. This data takes its full room and is there at once. The array picks what is asked for most, and never more than a fifth.",
        standard=f"The busiest data, up to {MOST_OPEN}%, stored without packing so that it isn't unpacked again and again.", expert=f"Activity-based reduction: up to {MOST_OPEN}% kept uncompressed.")),
    _r("once", "way", "Packed once", (27.7, 25.5, 22.6, 9.5), dict(
        novice="Data that is packed at the moment it arrives. A part made for this does it, so that the servers don't have to wait.", standard="Packed as it is written, by a part of its own in each controller. Everything new begins here.",
        expert="Inline compression in hardware. All net new writes land here.")),
    _r("twice", "way", "Packed twice", (53.4, 25.5, 22.6, 9.5), dict(
        novice=f"Like winter clothes pressed flat. What nobody has opened for {QUIET_DAYS} days is taken out in a quiet hour and packed again, with a slower and stronger method.",
        standard=f"Data that has not been touched for {QUIET_DAYS} days, packed a second time in the background with a stronger method.", expert=f"Extended data compression, Def9, after {QUIET_DAYS} idle days.")),
    _r("drives", "drives", "The room it takes on the drives", (2, 40.5, 74, 18), dict(
        novice="The same data as it lies on the drives. The squares are the same size as above, so you can see how much smaller it has become. Dark squares are free.",
        standard="The same data on the drives, on the same scale. Dark squares are room that was saved.", expert="Physical capacity, same scale."), grid=[40, 5]),
    _r("asked", "ledger", "Asked for most", (81, 2, 17, 12.5), dict(
        novice="What the servers want most at this moment. The array learns it by watching. It can't know what will be wanted tomorrow.",
        standard="Drawn here, not a part. The data that the servers ask for most now. The array learns this from their requests.", expert="Current hot set, learned from I/O statistics.")),
    _r("untouched", "ledger", f"{QUIET_DAYS} days untouched", (81, 24, 17, 12.5), dict(
        novice="How much of the data nobody has opened for a month.", standard=f"Drawn here, not a part. Data without a visit for {QUIET_DAYS} days, which may be packed again.", expert="EDC-eligible capacity.")),
    _r("room", "ledger", "Room taken", (81, 46, 17, 12.5), dict(
        novice="How many terabytes of the drives are in use. It is orange when more is used than if everything were packed once.",
        standard="Drawn here, not a part. Terabytes used on the drives. Orange means more than 50 TB, which is what packing everything once would take.", expert="Physical TB in use; orange above the all-inline figure.")),
]

ANATOMY = IdeaAnatomy(
    id="powermax-data-reduction", name="PowerMax Data Reduction", tagline="How a shared storage array decides which data to pack, and how tightly",
    height=60.5, left_caption="Above as the servers see it, below as it lies on the drives", right_caption="What is counted",
    kind_labels={"stored": "what is stored", "way": "a way to keep it", "drives": "on the drives", "ledger": "a count, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Many servers keep their data together in one large cabinet of drives. This one packs the data, so that more fits in, much like clothes pressed into bags. But packed data has to be unpacked each time somebody wants it. So the array leaves the "
               "busiest part open, up to a fifth, and packs the rest. Whatever nobody has opened for thirty days it packs a second time, very tightly. In this way the forgotten data makes room for the busy data. It works as long as people want tomorrow "
               "what they wanted today.",
        plain="Storage that packs data to save room. The busiest fifth stays unpacked so that it is quick. What nobody has touched for thirty days is packed twice. On the day old data is needed, the wrong things are packed the tightest.",
        standard="PowerMax packs new data as it arrives. Up to 20% stays unpacked, the part that is asked for most, because constant unpacking costs time. Data without a visit for 30 days is packed a second time. In this story leaving a fifth open costs "
                 "10 of 50 TB, and the quiet data gives them back. The array decides by what was asked for lately, so a day on which the old data is wanted catches it on the wrong foot.",
        technical="Inline hardware compression for all new writes, up to 20% of the busiest data uncompressed, extended compression with a stronger algorithm after 30 idle days. Deduplication is left out here. Host-encrypted data doesn't reduce.",
        expert="ABR keeps up to 20% raw, inline GZIP for writes, EDC after 30 days. Capacity traded for latency on the hot set."),
    stats=[Stat(label="Left open", value="Up to 20%"), Stat(label="Packed again after", value="30 days without a visit"), Stat(label="New data", value="Always packed as it comes in"),
           Stat(label="Dell's planning figure", value="4 to 1, with equal blocks kept once"), Stat(label="Already encrypted data", value="Can't be made smaller"), Stat(label="Delay when unpacking", value="Dell gives no number")],
)
