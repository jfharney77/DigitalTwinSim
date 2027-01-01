"""A small cluster drawn as rows: processors, memory, drives, and one column with no drives."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, NODES
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("requests", "queue", "One second of requests, ten to a square", (2, 1.5, 96, 10), dict(
        novice="Not a part. It shows a thousand requests that arrive in one second. Yellow ones are answered from memory, blue ones from drives, and orange ones have to wait.",
        standard="Drawn here, not a part: the 1,000 requests of one second. Yellow from memory, blue from drives, orange waiting.",
        expert="Drawn: 1,000 requests; yellow cache, blue drives, orange queued."), grid=[50, 2]),
    _r("processors", "cpu", "Processors of the four nodes", (2, 15.5, 41, 9), dict(
        novice="The processors of the four ordinary boxes, one square for each. They take requests, find the files and send them out. In this story each manages 150 requests a second.",
        standard="The processors and front ports of the four ordinary nodes, one square for each, good for 150 requests a second apiece in this story.",
        expert="Storage node front ends, 150 requests/s each (illustrative)."), grid=[NODES, 1]),
    _r("node-memory", "memory", "Memory of the four nodes", (2, 28.5, 41, 6), dict(
        novice="The four ordinary boxes have some memory too. It is small beside all the files, so only a few of the repeated requests find something in it.",
        standard="The nodes' own memory. It answers 100 repeated requests a second in this story, 25 for each node.",
        expert="Storage nodes' cache, 25 hits/s each (illustrative).")),
    _r("drives", "drives", "Drives of the four nodes", (2, 38.5, 41, 11.5), dict(
        novice="The drives on which all the files lie, twelve drawn for each box. A blue one is working. Whatever isn't in anybody's memory has to come from here.",
        standard="The data drives, twelve drawn for each node. Together they fetch 600 requests a second in this story. Everything that comes for the first time ends here.",
        expert="Data drives, 4 × 150 requests/s (illustrative). Drive count is schematic."), grid=[16, 3]),
    _r("pa-cpu", "accel", "PA110 processor", (47, 15.5, 22, 9), dict(
        novice="The processor of the new box, with network sockets of its own at the front. People have to be connected to this box to profit from its memory.",
        standard="The PA110's processor and its own front ports. Only those who are connected here are served from its memory. Dell's page doesn't say how many cores it has; the older P100 has 20.",
        expert="PA110 front end. Cache helps directly connected clients only. P100: 20 cores; PA110 figure not found.")),
    _r("shelf", "accel", "PA110 memory", (47, 28.5, 22, 6), dict(
        novice="A lot of memory. Every file that the box has fetched from its neighbours stays here for a while. When it is full, the file that was used longest ago has to go.",
        standard="Everything in it is a copy of what lies on the other nodes' drives, fetched over the network behind the boxes. The oldest unused goes first. The P100 has 384 or 768 GB; the "
                 "PA110's size was not found.",
        expert="All L1, LRU eviction, filled over the back-end network. P100: 384/768 GB."), gauge="right"),
    _r("no-drives", "air", "PA110 drives", (47, 38.5, 22, 11.5), dict(
        novice="Where the other boxes have their drives, this one has nothing for your files. It can't hold a single one of its own.",
        standard="There are none for data. The box adds no room to the cluster and always depends on the others.",
        expert="No data drives; zero added capacity.")),
    _r("cpu-5", "cpu", "Node 5", (73, 15.5, 25, 9), dict(
        novice="An ordinary box that is only bought at the end of the story, for the work at night. It has a processor, memory and drives like the first four.",
        standard="A fifth ordinary node, bought at the end of the story. It brings 150 requests a second and drives.", expert="Fifth storage node, added last.")),
    _r("memory-5", "memory", "Its memory", (73, 28.5, 25, 6), dict(
        novice="The fifth box's own memory. At night it has nothing to give out, because nothing is asked for twice.",
        standard="The fifth node's memory, no larger than that of the other four.", expert="Fifth node cache.")),
    _r("drives-5", "drives", "Its drives", (73, 38.5, 25, 11.5), dict(
        novice="Twelve more drives. They make the work at night faster, and they also bring room that has to be paid for.",
        standard="The fifth node's drives: 150 more requests a second, and more room for files.", expert="+150 requests/s, plus capacity."), grid=[6, 2]),
    _r("room", "gauge", "Room for files", (2, 53, 96, 5.5), dict(
        novice="Not a part. The bar shows how many files the whole cluster could hold. It moves only when a box with drives arrives.",
        standard="Drawn here, not a part: how much the cluster can hold. The PA110 doesn't move it.", expert="Drawn: usable capacity, unchanged by the PA110."), gauge="right"),
]

ANATOMY = IdeaAnatomy(
    id="pa110", name="PowerScale PA110", tagline="A node without drives that makes a storage cluster faster",
    height=60, left_caption="The cluster as it was", right_caption="What can be added",
    kind_labels={"queue": "a count, not a part", "cpu": "ordinary node", "memory": "nodes' own memory", "drives": "drives", "accel": "PA110", "air": "nothing there",
                 "gauge": "a measure, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A storage cluster is a group of boxes that hold a company's files together. Each box has a processor and drives. The PA110 is a box for such a group that has no drives for files. It "
               "takes requests, gets the files from the other boxes and keeps them in its memory for a while. If many people want the same file, it is quick. If everybody wants something else, it "
               "is only another pair of hands in front of the same drives.",
        plain="A box without drives that joins a group of storage boxes. It remembers what was asked for and gives it out again quickly. With files that are read only once it doesn't help much.",
        standard="The PA110 is a one-unit node for a PowerScale cluster, with processor and memory and no data drives. It answers repeated reads from memory and adds no room. Requests that come for the "
                 "first time still wait for the drives of the other nodes. Its own figures aren't published where we could read them; those of the P100 before it are.",
        technical="1U accelerator, successor to P100 and B100. All cached data is fetched from storage nodes and evicted least recently used. Good for repeated reads, single streams and more front "
                  "ports; not for uncached concurrent reads or concurrent streaming writes.",
        expert="Compute and cache, zero capacity. Cached reads yes, uncached concurrency no. P100 test: +13% streaming NFS read on four F900."),
    stats=[Stat(label="Height", value="1U"), Stat(label="Drives for data", value="none"), Stat(label="Added", value="one at a time"), Stat(label="Follows", value="P100 and B100"),
           Stat(label="P100, the one before", value="20 cores, 384 or 768 GB"), Stat(label="Dell's test with a P100", value="about 13% faster"),
           Stat(label="Nodes in a cluster", value="up to 252")],
)
