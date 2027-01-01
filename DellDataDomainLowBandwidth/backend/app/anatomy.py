"""Two backup stores and the line between them, drawn as a pile of pages, two clerks and a pipe."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("pile", "pages", "Tonight's backup", (2, 2, 24, 51), dict(
        novice="All the pages of tonight's backup. Blue ones are in the other house already. Green ones needn't be sent, because comparing leaves only a word of them. Yellow is what goes over the line.",
        standard="1,000 GB in 400 squares of 2.5. Blue: held at the far end. Green: saved by comparing. Yellow: sent over the line.",
        expert="Logical backup, 2.5 GB per cell: deduplicated, delta-saved, sent."), grid=[20, 20]),
    _r("known", "clerk", "Leaves out what is there", (31, 2, 16, 15), dict(
        novice="The first clerk, really a program in the first machine. It asks the other house which pages it has, and takes those out. It is always on.",
        standard="Deduplication. A piece that the far store holds exactly the same is never sent. This is always on.",
        expert="Deduplicated replication by fingerprint.")),
    _r("compare", "clerk", "Compares with a similar page", (31, 21, 16, 15), dict(
        novice="The second clerk. It looks for an old page that is nearly the same, and cuts out only what differs. This is the function that can be turned on and off. It takes work on both sides.",
        standard="Low-bandwidth optimization. Each piece has a short sketch, and a piece with the same sketch is probably similar. Only the difference to it is sent. Finding and reading the old pieces is what takes the time.",
        expert="LBO, delta replication. Sketch match, read the base segment, encode the difference.")),
    _r("dial", "dial", "How much smaller?", (31, 40, 16, 13), dict(
        novice="A dial on the machine. At 2.00 the scraps are half as large as the pages. If it shows less over several weeks, the work isn't worth it.",
        standard="The reading called Low-bw-optim in the machine's history of copies. Dell wants an average of 2.00 or more over several weeks.",
        expert="Low-bw-optim in replication show history; keep it at 2.00 or above.")),
    _r("wire", "line", "The line between the houses", (52, 2, 20, 34), dict(
        novice="A line that somebody rents by its speed. The colour shows how much of it is in use. If it isn't full, it is waiting for the machines.",
        standard="The rented line. Its level shows how much of it is used. When the copy isn't finished and the line isn't full, the machines are the limit.",
        expert="WAN link and its utilisation."), gauge="right"),
    _r("clock", "count", "Time for tonight's copy", (52, 40, 20, 13), dict(
        novice="How long the copy takes, drawn against 24 hours. From evening to morning there are 12.",
        standard="A clock, drawn here. The bar is a whole day, and a night has 12 hours of it.", expert="Elapsed, against 24 h. Window: 12 h."), gauge="right"),
    _r("store", "house", "The second store", (77, 2, 21, 15), dict(
        novice="The other house, where the copy lies in case the first one burns.",
        standard="A second Data Domain store at another place. It keeps every piece once.", expert="Replication destination.")),
    _r("rebuild", "clerk", "Fits the word into the old page", (77, 21, 21, 15), dict(
        novice="On this side somebody takes the old page from the shelf, puts the word in, and has the new page. That is work too, and so both machines need some to spare.",
        standard="The far machine reads its own similar piece and puts the difference into it. Both machines carry the load of comparing.",
        expert="Destination reads the base and decodes the delta.")),
    _r("sign", "advice", "Dell's advice for this line", (77, 40, 21, 13), dict(
        novice="Dell's rule in a few words: below 6 megabits a second turn the comparing on, and above that leave it off.",
        standard="Below 6 Mb/s Dell recommends the function, and above it expects no gain. The figure was written for an older kind of copying, and Dell gives none for today's.",
        expert="Under 6 Mb/s: on. The figure is from the directory and pool replication article.")),
]

ANATOMY = IdeaAnatomy(
    id="datadomain-low-bandwidth", name="Data Domain low-bandwidth optimization", tagline="A setting for a very thin line between two backup stores: only the difference is sent",
    height=55, left_caption="Blue: there already. Green: saved by comparing. Yellow: sent", right_caption="The other building",
    kind_labels={"pages": "the backup", "clerk": "work in the machines", "dial": "a reading", "line": "the rented line", "count": "a clock, not a part", "house": "the second store", "advice": "Dell's rule"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Many firms keep a second copy of their backup in another building. The machines from Dell that do this send only what the other side doesn't have yet. For a small branch on a very thin line even that is too much for one night. "
               "So there is a setting that goes one step further. It looks for an old page that is nearly the same as the new one and sends only the word that changed. That halves the load, and it is work for both machines. On a "
               "fast line they can't keep up with the line, and the clever way becomes the slower one.",
        plain="A setting for two backup machines with a very thin line between them. It sends only the differences to similar old data. On a thin line that saves half the time. On a fast one it takes longer.",
        standard="Low-bandwidth optimization works between two Data Domain stores. After everything known has been left out, it finds a similar stored piece for each new one and sends the difference, which about halves the data. In the example the "
                 "copy takes 11 hours in place of 22 over 5 Mb/s. Over 100 Mb/s it takes 5.6 hours, and without it 1.1. Dell recommends it below 6 Mb/s.",
        technical="Delta compression against similar segments found by sketch, on top of deduplicated replication, set per context. Costs CPU and disk reads on both ends. Below 6 Mb/s, under 96% identical, Low-bw-optim at 2.00 or more.",
        expert="LBO: 2× on top of dedupe for links under 6 Mb/s. Link-bound it wins, machine-bound it loses."),
    stats=[Stat(label="For lines", value="below 6 Mb/s"), Stat(label="Saves", value="about half, on the dial 2.00"), Stat(label="Set", value="for each copy, on or off"), Stat(label="Works with", value="MTree replication, all Data Domain systems"),
           Stat(label="Costs", value="work on both machines"), Stat(label="Hardly worth it", value="where 96% or more is there already")],
)
