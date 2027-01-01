"""What the R4715 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The four processors Dell fits: cores, watts and megabytes of cache.
CPUS = {8: ("EPYC 9015", 125, 64), 16: ("EPYC 9135", 200, 64), 24: ("EPYC 9255", 200, 128), 32: ("EPYC 9335", 210, 128)}
BLOCK = 8
MOST_CORES = 32
#: New orders a minute (NOPM) in the report, by cores: the data mostly in memory, and mostly on the drives.
IN_MEMORY = {8: 480_818, 16: 737_445, 24: 1_017_429, 32: 1_133_714}
ON_DRIVES = {8: 296_105, 16: 493_093, 24: 740_574, 32: 910_321}

_REPORT = ("From database and virtualized workloads to backup, Dell InfoHub",
           "https://www.dell.com/en-us/infohub/articles/from-database-and-virtualized-workloads-to-backup-dell-poweredge-r4715-and-r5715-for-smb-realities")
_INSIDE = ("Dell PowerEdge R4715 Installation and Service Manual, Inside the system",
           "https://www.dell.com/support/manuals/en-us/poweredge-r4715/r4715_ism/inside-the-system?guid=guid-fff3b41f-fdb8-4981-9d57-25ad3353da81&lang=en-us")
_REVIEW = ("StorageReview, Dell PowerEdge R4715 review",
           "https://www.storagereview.com/review/dell-poweredge-r4715-review-1u-amd-epyc-built-for-the-midmarket")
_SHOP = ("Dell's New Zealand shop, PowerEdge R4715", "https://www.dell.com/en-nz/shop/ipovw/poweredge-r4715")

FACTS = [
    from_dell("New orders a minute in the test that leans on the processor: 480,818 with 8 cores, 737,445 with 16, 1,017,429 with 24 and 1,133,714 with 32.", *_REPORT, "2026-12-30"),
    from_dell("The same database in the test that leans on the drives: 296,105, 493,093, 740,574 and 910,321.", *_REPORT, "2026-12-30"),
    from_dell("The test machine: MariaDB, 384 GB of memory and eight NVMe drives. The report does not say how large the database was.", *_REPORT, "2026-12-30"),
    from_dell("The processors: EPYC 9015 with 8 cores, 125 W and 64 MB of cache; 9135 with 16, 200 W and 64 MB; 9255 with 24, 200 W and 128 MB; 9335 with 32, 210 W and 128 MB.",
              *_REPORT, "2026-12-30"),
    from_dell("Inside, front to rear: drives, backplane, cooling fans, memory on both sides of one processor, boot module, network card, management card and two supplies.", *_INSIDE, "2026-12-30"),
    from_other("One socket in 1U and 32 cores at most. 24 memory slots, 1.5 TB at most. Eight fan modules, air cooling only, supplies of 800 or 1,100 W.", *_REVIEW, "2026-12-30"),
    from_dell("On sale, with eight 2.5-inch or four 3.5-inch drive bays.", *_SHOP, "2026-12-27"),
    worked_out("Shares of the 32-core's result, and what each eight cores added, are divided and subtracted from those eight figures. Nothing between them is filled in."),
    worked_out("The cache doubles from 16 cores to 24, and that step gains the most. That the one causes the other is this twin's reading. The report does not say so."),
    illustrative("The two buyers on the use-case page, and the numbers of orders to choose from under the map."),
]

#: What was built differently from product_specs/DellPowerEdgeR4715.md, and why.
CHANGES = [
    "The act has a sixth step, the 32-core with the data on the drives, so that what the last eight cores add there can be compared with what they add when the data is in memory.",
    "The report was read again on 2026-12-30. It names the two tests and does not say how large the database was, so the twin says 'mostly in memory' and 'mostly on the drives' as "
    "its own plain words for them.",
    "It is still one test by one reviewer. No second set of figures for the same four processors in this server was found.",
]
