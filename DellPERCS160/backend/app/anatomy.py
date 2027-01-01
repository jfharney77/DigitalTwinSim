"""An open server with two drives and an empty place where a RAID card would sit."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("program", "software", "The program that writes", (1, 1, 18, 17.5), dict(
        novice="The program whose data are being saved, a shop's order book for example. It ticks off a write when it hears \"done\", and then forgets about it.",
        standard="Any program that saves data. After \"done\" it keeps no copy of its own, so that word had better be true.", expert="The application; drops its buffer on ack.")),
    _r("done-rule", "rule", "\"Done\" is said", (1, 23.5, 18, 17.5), dict(
        novice="A setting with two positions. The S160 can say \"done\" when the drives have a write, or already when it lies in memory. It comes set to the first.",
        standard="The write setting. After the drives is how it is delivered, and Dell calls it Write Through. After the memory is faster, and Dell calls it Write Back.",
        expert="Write-through (default) or write-back.")),
    _r("mains", "socket", "Power from the wall", (1, 46.5, 18, 10.5), dict(
        novice="The outlet. It feeds the whole server, the memory included.", standard="The mains, on which the server and its memory depend.", expert="Mains.")),
    _r("processor", "processor", "Processor, running the S160", (28, 1, 23, 17.5), dict(
        novice="The server's own brain. Besides its normal work it runs the S160, which sends every write out twice.",
        standard="The server's processor. The S160 is a program on it, so the doubled writes are its work. Dell gives no figure for how much that takes.", expert="Host CPU running the S160 driver.")),
    _r("new-writes", "memory", "The S160's corner of the server's memory", (28, 23.5, 23, 17.5), dict(
        novice="A part of the server's working memory that the S160 borrows. New writes can wait here before they go to the drives. All of this memory is empty as soon as the power is gone.",
        standard="The part of the server's ordinary memory that the S160 uses for writes on their way. The server needs at least 16 GB in all. It forgets without power.",
        expert="S160 cache in volatile system DRAM.")),
    _r("battery-supply", "pack", "Battery supply for the server", (28, 46.5, 23, 10.5), dict(
        novice="A big battery beside the server that takes over when the outlet goes dead. It isn't a part of the S160 and has to be bought.",
        standard="A UPS for the whole server, bought separately. Dell recommends one when \"done\" is said early.", expert="UPS, recommended for write-back.")),
    _r("drive-1", "drive", "Drive 1: the last 100 writes", (61, 1, 23, 17.5), dict(
        novice="The first of the two drives. Each small cell is one write, and the last hundred of a thousand are drawn. Yellow is on both drives, blue is only here, and orange isn't "
               "here: still on its way, or lost in a power cut.",
        standard="The first drive, whose version the check takes to be right. Yellow: on both drives. Blue: only here. Orange: not here, still on its way or lost in a power cut.",
        expert="Primary member. Yellow: mirrored. Blue: this member only. Orange: missing, pending or lost."), grid=[20, 5]),
    _r("drive-2", "drive", "Drive 2: the same 100 writes", (61, 23.5, 23, 17.5), dict(
        novice="The second drive. It should hold exactly what the first one holds.", standard="The second half of the mirror, in the same colours as the first.", expert="Second member."), grid=[20, 5]),
    _r("check", "tool", "The check", (61, 46.5, 38, 10.5), dict(
        novice="A program that compares the two drives and makes them equal. Someone has to start it.", standard="The consistency check. It has to be started with Dell's management program, or by a schedule there.",
        expert="Consistency check, admin-initiated.")),
    _r("card-slot", "slot", "Place for a RAID card", (88, 1, 11, 17.5), dict(
        novice="Where a card for this job would sit. It stays empty, and that is the money saved.", standard="Empty. With the S160 no RAID card is fitted.", expert="No controller fitted.")),
    _r("real-card", "card", "A real card, to compare", (88, 23.5, 11, 17.5), dict(
        novice="A RAID card has a memory of its own that keeps what it holds when the power fails. So it may say \"done\" early. Drawn here only for comparison.",
        standard="Drawn for comparison, and not in this server: a RAID card with memory that survives a power cut.", expert="Hardware PERC with protected cache. Not fitted.")),
]

ANATOMY = IdeaAnatomy(
    id="perc-s160", name="PERC S160", tagline="A RAID controller that is a program, and runs on the server's own processor",
    height=58, left_caption="Who writes, and the power", right_caption="The drives, and the card that isn't there",
    kind_labels={"software": "the program that writes", "rule": "a setting", "socket": "wall outlet", "processor": "processor", "memory": "memory", "pack": "battery supply", "drive": "drives",
                 "tool": "check", "slot": "an empty place", "card": "a card, to compare"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Keeping everything on two drives is the simplest insurance against a broken one. Most servers use a special card for it. The PERC S160 is a program that does the same on the server's "
               "own processor, so there is no card to buy. What it lacks is a memory that keeps its contents when the power fails. So it waits until the drives have a write before it "
               "says \"done\". You can tell it to say so earlier. Then you need a battery for the whole server.",
        plain="A program that writes everything to two drives, with no extra card. It has no memory that survives a power cut, so it says \"done\" only when the drives have the data. Telling it to "
              "say so earlier makes it faster, and then a power cut can lose data.",
        standard="The PERC S160 is software RAID for Dell servers. It mirrors two drives on the server's own processor and uses a part of the server's memory. That memory forgets when the power fails, so by "
                 "default a write is only called done when the drives have it. The setting can be changed for SATA drives, and Dell then recommends a battery supply for the whole server.",
        technical="Software RAID on host CPU and host DRAM, SATA and NVMe, up to 30 drives. Default is no read ahead, write-through. Write-back is possible except on NVMe, with a UPS recommended.",
        expert="Software RAID with a volatile cache: write-through by default, write-back only with a UPS, not on NVMe."),
    stats=[Stat(label="What it is", value="a program, no card"), Stat(label="Most drives", value="30"), Stat(label="Memory it needs", value="16 GB in the server"), Stat(label="Mirror", value="2 drives"),
           Stat(label="\"Done\" is said", value="after the drives, unless changed"), Stat(label="Early \"done\"", value="not for NVMe drives")],
)
