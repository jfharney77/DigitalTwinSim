"""A storage node as a small table, a basket under its edge, and disks at the end of a corridor."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("reads", "count", "100 questions", (2, 2, 24, 50), dict(
        novice="One square for each thing that somebody asked for. Yellow was answered from the table, blue from the basket, and orange had to be fetched from a disk.",
        standard="Drawn here, not a part: 100 reads, one square each. Yellow was answered from memory, blue from the flash, orange from a disk.",
        expert="100 reads by tier: L2, L3, HDD."), grid=[10, 10]),
    _r("memory", "table", "The table: memory", (34, 2, 26, 15), dict(
        novice="The machine's memory. Whatever lies here can be had at once. It is small, so something has to go whenever something new comes in. It also forgets everything when the machine restarts.",
        standard="The memory of the node. It answers in about 0.1 ms, holds little, drops what has gone unused for longest, and is empty after a restart.",
        expert="L2 cache in DRAM, LRU, volatile."), gauge="up"),
    _r("sieve", "rule", "The sieve", (34, 21, 26, 9), dict(
        novice="It looks at each thing that falls off the table. Single sheets may fall into the basket, and lists of where things are go first. A long row, such as a film, is turned away.",
        standard="The filter in front of the flash. Notes about files come first, and blocks read by themselves are always kept. Rows of 16 or more blocks aren't.",
        expert="L3 admission filter: metadata preferred, random always, runs of 16 or more blocks never.")),
    _r("flash", "basket", "The basket: flash", (34, 34, 26, 18), dict(
        novice="One or more flash drives inside the machine. They catch what falls off the table. They're a little slower than the table and far faster than a disk, and they keep what they have when the machine restarts. New ones are empty.",
        standard="SmartFlash itself: flash drives in the node that hold what memory has dropped. They answer in about 0.2 ms and keep their contents over a restart. Only copies lie here, so a dead drive costs speed and no data.",
        expert="L3 cache on SSD: eviction-filled, persistent, disposable."), gauge="up"),
    _r("wait", "measure", "Average wait", (67, 24, 10, 28), dict(
        novice="How long somebody waits for an answer, on average over the 100. If all of them came from a disk, the bar would be full, at 5 milliseconds.",
        standard="Drawn here, not a part: the average wait for one read. A full bar is 5 ms, when every read goes to a disk. For films it isn't counted, because the disks read ahead.",
        expert="Mean read latency, scale 0 to 5 ms."), gauge="up"),
    _r("disks", "archive", "Down the corridor: the disks", (83, 2, 15, 50), dict(
        novice="The hard disks hold everything. But going there is slow, because a disk has to move an arm to the right place each time. For a long row it moves only once, and then it is quick.",
        standard="The hard disks, where all data lies. A scattered read takes 1 to 10 ms, and this story counts 5. Long rows are read ahead and are no trouble.",
        expert="HDD tier, 1 to 10 ms random, good at streaming.")),
]

ANATOMY = IdeaAnatomy(
    id="onefs-smartflash", name="OneFS SmartFlash", tagline="Flash in a storage node that keeps what its memory has just dropped",
    height=54, left_caption="What people ask for", right_caption="Where everything lies",
    kind_labels={"count": "a count, not a part", "table": "memory", "rule": "a rule in the software", "basket": "flash drives", "measure": "a measurement", "archive": "hard disks"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A storage machine keeps everything on slow disks and a little of it in a fast memory. When the memory is full, something has to go, and it was simply forgotten until now. SmartFlash catches it on flash drives, which are almost as quick as the "
               "memory. So the second and the third time somebody asks for a thing, it comes fast. But the flash can hold only what has been through the memory. On its first day it is empty, and nothing is any faster. It pays off after some days, "
               "and most of all after a restart, when the memory is empty and the flash isn't.",
        plain="A storage machine's memory forgets what it has no room for. SmartFlash catches it on flash drives, so that it can be had again quickly. New, it is empty and changes nothing. After some days of work it makes repeated reading fast.",
        standard="SmartFlash is a cache on flash drives inside a PowerScale node, filled with what the node's memory drops. In this example it takes the average wait from 4.02 to 1.14 ms once it is full, and changes nothing in its first 100 reads. Long rows, "
                 "such as films, aren't kept. After a restart the memory is empty and the flash is not.",
        technical="OneFS L3 cache takes L2 evictions through a filter that prefers metadata, always admits random blocks and rejects runs of 16 or more blocks. Contents persist over reboots, and there is no flush of L2 into L3. Loss of a drive costs hit rate "
                  "only. L2 and L3 together should be at least 150% of the working set.",
        expert="Victim cache behind L2, persistent, no prefill. Judge it warm, size it at 1.5 times the working set, skip it for streaming and all-flash."),
    stats=[Stat(label="Filled with", value="what the node's memory drops"), Stat(label="From memory", value="about 0.1 ms"), Stat(label="From the flash", value="about 0.2 ms"), Stat(label="From a disk", value="1 to 10 ms"),
           Stat(label="Long rows", value="16 blocks or more aren't kept"), Stat(label="Size", value="with memory, 1.5 times what is in daily use"), Stat(label="Nodes with flash only", value="don't need it")],
)
