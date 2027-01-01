"""Two drives with their lids off, 64 squares of flash in each, and what is written to them."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, FLASH_GB
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("read", "ssd", "Read Intensive", (1, 1, 39, 38), dict(
        novice="A flash drive for a server. Its name means that it is made for data that is read often and changed seldom.",
        standard="Read Intensive, the larger label of the pair. Its maker allows one full write a day for five years.", expert="CM7-R class, 1 DWPD.")),
    _r("read-label", "label", "On the label", (3, 5, 11, 15), dict(
        novice="What is printed on the drive and what the server sees: 3,840 gigabytes.", standard="The size that the drive shows to the server, 3,840 GB.", expert="Addressable capacity."), parent="read"),
    _r("read-hidden", "spare", "Kept hidden", (3, 22, 11, 15), dict(
        novice="Flash that the drive doesn't tell you about. It needs some empty places to tidy up. This drive has few of them.",
        standard="The difference between the flash and the label. 256 GB, if there are 4,096 inside, which is worked out and not said by the maker.", expert="Over-provisioning, 256 GB inferred."), parent="read"),
    _r("read-flash", "cells", "Flash, 64 GB a square", (17, 5, 21, 32), dict(
        novice="The chips that hold the data. Yellow is filled, green is free for you, and blue is what the drive keeps for itself.",
        standard="The flash of the left drive. Yellow: filled with data. Green: free. Blue: hidden, and used by the drive to move data about.", expert="Raw NAND, 64 GB a cell. Yellow used, green free, blue spare."),
       parent="read", grid=[8, 8]),
    _r("mixed", "ssd", "Mixed Use", (60, 1, 39, 38), dict(
        novice="A flash drive from the same family. Its name means that the data on it is read and changed in about equal parts.",
        standard="Mixed Use, the smaller label of the pair. Its maker allows three full writes a day for five years.", expert="CM7-V class, 3 DWPD.")),
    _r("mixed-flash", "cells", "Flash, 64 GB a square", (62, 5, 21, 32), dict(
        novice="The same amount of flash as in the other drive. More of it is blue, which means that you can't use it and the drive can.",
        standard="The flash of the right drive, taken to be as much as on the left. The colours mean the same.", expert="Raw NAND, same colours."), parent="mixed", grid=[8, 8]),
    _r("mixed-label", "label", "On the label", (86, 5, 11, 15), dict(
        novice="What the server sees: 3,200 gigabytes. When these are full the drive is full, whatever else is inside.", standard="The size that the drive shows to the server, 3,200 GB.",
        expert="Addressable capacity, 3.2 TB."), parent="mixed"),
    _r("mixed-hidden", "spare", "Kept hidden", (86, 22, 11, 15), dict(
        novice="Many empty places for tidying up. That is what makes this drive last longer.", standard="896 GB that aren't on the label, if there are 4,096 inside. It is three and a half times as much as on the left.",
        expert="Over-provisioning, 896 GB inferred."), parent="mixed"),
    _r("database", "work", "Database, always changing", (44, 5, 12, 15), dict(
        novice="The records of a shop. They aren't very large, but something in them changes every second.", standard="A database that writes 8 TB a day, more than twice its own size. The figures are assumed.",
        expert="Write-heavy OLTP, 8 TB a day.")),
    _r("archive", "work", "Photo archive", (44, 22, 12, 15), dict(
        novice="Many old photographs. They are looked at now and then, and hardly ever changed.", standard="An archive that is read and hardly written, 0.1 TB a day. The figures are assumed.", expert="Read-mostly, 0.1 TB a day.")),
    _r("read-years", "count", "Years until the allowed writes are used up", (1, 43, 39, 11), dict(
        novice="Not a part. It shows how long the drive may be written at this pace until its maker's limit is reached. A full bar is six years or more.",
        standard="Drawn here, not a part: 7,008 TB, which is what the maker allows, divided by the writing a day. A full bar is six years or more.", expert="TBW over TB a day. Full bar: six years."), gauge="right"),
    _r("server-life", "clock", "The server is kept for", (44, 43, 12, 11), dict(
        novice="How long the server is meant to run, five years here. A drive should last at least as long.", standard="How long the server is meant to be used. Five years are assumed.", expert="Server service life.")),
    _r("mixed-years", "count", "Years until the allowed writes are used up", (60, 43, 39, 11), dict(
        novice="The same for the right drive. Its limit is two and a half times as high.", standard="Drawn here, not a part: 17,520 TB divided by the writing a day. A full bar is six years or more.",
        expert="17,520 TBW over TB a day."), gauge="right"),
]

ANATOMY = IdeaAnatomy(
    id="mixed-use-drive", name="PowerEdge Mixed Use SSD", tagline="A server drive that shows less than it holds and lasts longer for it",
    height=55, left_caption="More room", right_caption="More years",
    kind_labels={"ssd": "drives", "label": "what the label says", "spare": "hidden room", "cells": "flash", "work": "data to store", "count": "a count, not a part", "clock": "the server's life"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Servers keep their data on flash drives, which wear out from being written to. Dell sells them in two kinds. A Read Intensive drive shows 3.84 terabytes. Its sister, called Mixed Use, shows only 3.2 and "
               "usually costs more. The missing part is still inside. The drive keeps it as empty room to tidy up in, and that makes it wear more slowly. If your data changes all day, you are buying years. If it "
               "hardly changes, you are paying more for less room.",
        plain="Two server drives with, as far as can be worked out, the same flash inside. One shows more room. The other keeps more hidden and may be written two and a half times as much. Which is better depends on "
              "how much you write each day.",
        standard="A Mixed Use drive shows 3.2 TB where its Read Intensive sister shows 3.84. The rest is kept hidden, and the drive uses it to move data about with less wear. The maker allows 17,520 TB of writing in "
                 "place of 7,008. With a database that writes 8 TB a day, that is six years and not two and a half. The price is room: when 3,200 GB are full, nothing more goes in. That both hold the same 4,096 GB of "
                 "flash is worked out for this drive, and not stated by its maker.",
        technical="KIOXIA CM7 for Dell, 3,840 GB at 1 DWPD (7,008 TBW) against 3,200 GB at 3 DWPD (17,520 TBW). Raw flash is inferred at 4,096 GB for both, so the spare area is 256 against 896 GB.",
        expert="Over-provisioning as a product: 1 against 3 DWPD on what is inferred to be the same raw NAND. Break-even for five years at 3.84 TB a day."),
    stats=[Stat(label="Shown", value="3,200 GB, against 3,840"), Stat(label="May be written with", value="17,520 TB, against 7,008"), Stat(label="Full writes a day, for five years", value="3, against 1"),
           Stat(label="Flash inside", value=f"{FLASH_GB:,} GB each, worked out"), Stat(label="Price", value="typically higher, says the maker"), Stat(label="Speed", value="about the same, says the maker")],
)
