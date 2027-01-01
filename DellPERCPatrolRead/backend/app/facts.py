"""What the Patrol Read twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The story: eight disks, three years, twelve bad spots that come evenly. Illustrative, and the twelve are many on purpose.
DISKS = 8
YEARS = 3
DAYS = YEARS * 365
SPOTS = 12
#: Rows of cells drawn on each disk, and how many of them at the top are in daily use. Illustrative.
ROWS = 16
BUSY_ROWS = 3
#: Dell's default.
WALK_EVERY_DAYS = 7

_READ = "2026-12-30"
_KB = ("Dell article SLN292303, Patrol Read on PERC controllers", "https://www.dell.com/support/article/SLN292303")
_PERC10 = ("Dell PERC 10 User's Guide", "https://dl.dell.com/topicspdf/perc10_ug_en-us.pdf")
_PERC11 = ("Dell PERC 11 User's Guide, in German", "https://dl.dell.com/topicspdf/perc11_ug_de-de.pdf")
_DOUBLE = ("Dell article 000139251, double faults and punctures in RAID arrays, changed 1 May 2026",
           "https://www.dell.com/support/kbdoc/en-hk/000139251/poweredge-como-corrigir-falhas-duplas-e-perfura%C3%A7%C3%B5es-em-arrays-raid?lang=en")
_LEVELS = ("Dell article 000128635, the different RAID levels", "https://www.dell.com/support/kbdoc/en-us/000128635")
_IBM = ("IBM support, Patrol Read and a medium error on a mirror", "https://www.ibm.com/support/pages/854688")
_OLD = ("Dell PERC H310 User's Guide, page 21 (copy at manualslib.com)", "https://www.manualslib.com/manual/692159/Dell-H310.html?page=21")

FACTS = [
    from_dell("\"By default, patrol read automatically runs every seven days on configured SAS and SATA hard drives.\" It \"scans and resolves potential problems\".", *_PERC10, _READ),
    from_dell("The guide for the next generation, PERC 11, says the same.", *_PERC11, _READ),
    from_dell("It reads disks that belong to an array, and their spare disks. Others it leaves out.", *_PERC10, _READ),
    from_dell("If the server has much to do, the walk takes less for itself, so that the work comes first.", *_KB, _READ),
    from_dell("It can run by itself, only when somebody starts it, or not at all.", *_KB, _READ),
    from_dell("It doesn't run on a disk that is being rebuilt or checked in another way.", *_KB, _READ),
    from_other("\"Patrol Read is not necessary on SSD and is disabled by default.\"", *_OLD, _READ),
    from_dell("If the same row can't be read on more than one disk, what was in that row is lost. A PERC can still finish the rebuild and mark such a place. Dell calls it a puncture, or \"rebuild with errors\".",
              *_DOUBLE, _READ),
    from_dell("In RAID 5 every row holds enough to work out what one failed disk held, and in RAID 6 enough for two.", *_LEVELS, "2026-12-31"),
    from_other("Patrol Read mends a bad spot by writing what should stand there once more: on a mirror it takes it from the other disk, and in RAID 5 and 6 it is worked out from the rest of the row. Written by "
               "IBM about controllers of its own.", *_IBM, "2026-12-31"),
    worked_out("Twelve spots in three years are one every three months. If the disks are read every seven days, a spot is three and a half days old on average when it is found. Without the walk it would be a year and a half."),
    worked_out("With the walk, at most the spots of the last seven days are unknown. In a week taken at random that is usually none. The story takes a week in which one had just come."),
    illustrative("Eight disks, twelve bad spots, where they lie, and the two customers. The disk that dies is the one without a spot, since a spot on it would be worked out with the rest."),
]

#: What was built differently from product_specs/DellPERCPatrolRead.md, and why.
CHANGES = [
    "The signature step is the walk while every disk is well, and not the dead disk after it. The step's name says exactly that, and it is the answer to the question. The dead disk with one spot lost comes "
    "right after it, as the proof and the limit.",
    "All twelve spots lie on the seven disks that stay. A spot on the dead disk would be worked out with the rest of it, so it could never be lost.",
    "Each spot has a row to itself. Two in the same row would be lost in RAID 5 even with every disk alive.",
    "The spec asks whether the newest controllers still do this by default. The guides for PERC 10 and 11 say so. In the guide for PERC 12 and 13 nothing about it could be opened. The PERC 13 in the "
    "neighbouring twin takes only NVMe drives, which aren't hard disks, so this twin speaks of controllers with hard disks.",
    "How long a walk takes over very large disks was not found. The options say what follows if it doesn't get done in a week.",
    "Whether the controller reports what it has mended was not found either, and the twin doesn't say that it does.",
]
