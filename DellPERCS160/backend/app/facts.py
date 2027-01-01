"""What the PERC S160 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The story's writes. Illustrative.
WRITES = 1000
#: Writes on their way to the drives when the power fails, with "done" said late.
UNDER_WAY = 4
#: Writes that lie only in memory when the power fails, with "done" said early.
WAITING = 50
#: The end of the thousand that the map draws, one cell for each write.
SHOWN = 100
#: Dell's limits.
MIN_MEMORY_GB = 16
MAX_DRIVES = 30

_READ = "2026-12-30"
_CACHE = ("Dell PERC S160 User's Guide, Virtual disk cache policies",
          "https://www.dell.com/support/manuals/en-us/poweredge-r660/perc_s160_ug1/virtual-disk-cache-policies?guid=guid-c07b48f8-51a7-466d-963c-6977e1201a3f&lang=en-us")
_GUIDE = ("Dell PERC S160 User's Guide, April 2024, copy at Multitronic",
          "https://cdn.multitronic.fi/media/f/6/mmo_120553572_1715427132_865_2430223.pdf")
_OVERVIEW = ("Dell PERC S160 User's Guide, overview, copy at ManualOwl",
             "https://www.manualowl.com/m/Dell/PowerEdge-R760/Manual/696981?page=6")
_RACK = ("Dell PowerEdge rack series spec sheet, June 2025",
         "https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-rack-series-spec-sheet.pdf")
_LIST = ("Dell article SLN292279, list of PERC types", "https://www.dell.com/support/article/SLN292279")
_PERC10 = ("Dell PERC 10 User's Guide", "https://dl.dell.com/topicspdf/perc10_ug_en-us.pdf")

FACTS = [
    from_other("The S160 is \"a Software RAID solution for the Dell PowerEdge systems\". It takes up to 30 drives, SATA and NVMe counted together.", *_OVERVIEW, _READ),
    from_dell("\"The PERC S160 uses part of system memory for cache.\" As delivered it writes straight through to the drives.", *_CACHE, _READ),
    from_dell("\"To enable Write Back (WB), a UPS is recommended.\" Write Back is the early \"done\", and a UPS is a battery supply for the whole server.", *_CACHE, _READ),
    from_dell("For NVMe drives these settings can't be chosen at all.", *_CACHE, _READ),
    from_other("Two drives make a mirror, called RAID 1. Three to eight make a RAID 5 and four to eight a RAID 10. The server needs at least 16 GB of memory.", *_GUIDE, _READ),
    from_other("A check compares the two halves of a mirror. If they differ, \"the data on the primary physical disk in a mirror set is assumed to be the correct data\". "
               "Dell recommends running it regularly.", *_GUIDE, _READ),
    from_other("The check has to be started by someone, with Dell's management program or by a schedule there. The setup screens of the server can't start it.", *_GUIDE, _READ),
    from_other("Under Linux the server can start only from a mirror. Other kinds are made with Linux's own tools.", *_GUIDE, "2026-12-29"),
    from_other("The guide lists servers such as the R660, R760, R6615, R7625 and C6620.", *_GUIDE, _READ),
    from_dell("The sheet for the newer rack servers lists only cards and the BOSS boot module as storage controllers, and no software RAID.", *_RACK, _READ),
    from_dell("The PERC H965i, a card, has 8 GB of memory of its own, listed as flash backed cache.", *_LIST, "2026-12-31"),
    from_dell("The guide for an earlier card, the PERC 10, says how that works. A battery powers the move of the waiting writes into flash, where they can stay \"indefinitely\". With the early \"done\" the card reports "
              "as soon as its memory holds the writes.", *_PERC10, "2026-12-31"),
    worked_out("1,000 writes on two drives are 2,000 writes for the server's processor. After the first power cut 996 lie on both drives and 4 on one, which is 1,996 of the 2,000."),
    illustrative("The 1,000 writes, the 4 and the 50 that are under way when the power fails, and the two customers. No figure from Dell was found for either, nor for what the doubled "
                 "work costs the processor."),
]

#: What was built differently from product_specs/DellPERCS160.md, and why.
CHANGES = [
    "The question on the tour is about what the program believes after the first power cut, and not about the battery supply. The answer to a question must be the signature step, "
    "and that step is the power cut with the late \"done\".",
    "A sixth step was added, the same cut with a battery supply, since that is what Dell recommends.",
    "The spec asks whether the check starts by itself after a power cut. The guide says only how to start it, so in the third step a person does it.",
    "The spec asks which newer servers offer the S160. Dell's sheet for the 2025 rack servers doesn't list it, and the options say so.",
    "The guide's two copies are on sites that aren't Dell's, so facts read there are marked as from elsewhere.",
]
