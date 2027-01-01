"""What the SmartFlash twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Milliseconds to answer one read, by where it is found. The disk is the middle of Dell's 1 to 10.
MEMORY_MS = 0.1
FLASH_MS = 0.2
DISK_MS = 5
#: The story: of 100 reads, so many find their block still in memory, and so many of the rest have been asked for before. Illustrative.
READS = 100
IN_MEMORY = 20
ASKED_BEFORE = 60
#: Blocks in a row from which on nothing is kept, and the size of one in KB.
ROW_BLOCKS = 16
BLOCK_KB = 8

_PAPER = ("Dell paper h13249, OneFS SmartFlash", "https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h13249-wp-powerscale-onefs-smartflash.pdf")
_ARTICLE = ("Dell article 000321641, PowerScale: understanding L3 cache and metadata strategies",
            "https://www.dell.com/support/kbdoc/en-bg/000321641/powerscale-understanding-l3-cache-and-metadata-strategies")
_FORUM = ("Dell Community, Isilon, enabling L3 cache and populating it", "https://www.dell.com/community/Isilon/Enabling-L3-Cache-and-populating-it/m-p/7073824")

FACTS = [
    from_dell("SmartFlash is a cache on flash drives inside a storage node. A cache keeps copies of what was read, so that it needn't be fetched again. It is filled from the node's memory: \"Blocks evicted from L2 cache are candidates for "
              "inclusion in L3 cache\". L2 is Dell's name for the memory here, and L3 for the flash.", *_PAPER, "2027-01-01"),
    from_dell("What goes out of memory first is what has gone unused for longest.", *_PAPER, "2027-01-01"),
    from_dell("A filter decides what is kept. Notes about files come before the files themselves. A block that was read all by itself is always kept. A short row is kept if it has been read at least twice. A row \"of 16 or more blocks "
              "(128 KB)\" isn't kept, since a disk is good at reading in a row.", *_PAPER, "2027-01-01"),
    from_dell("A read takes about 100 microseconds from memory, about 200 from the flash and 1 to 10 milliseconds from a disk.", *_PAPER, "2027-01-01"),
    from_dell("The flash \"is highly durable and persists across node reboots\". What was in memory at that moment isn't moved over: \"there is no automatic flushing of L2 cache blocks to L3 cache\".", *_PAPER, "2027-01-01"),
    from_dell("If one of its drives dies, nothing has to be rebuilt, since the originals are on the disks. After the drive is replaced it takes \"some time\" to fill again.", *_PAPER, "2027-01-01"),
    from_dell("\"All-flash nodes do not need an L3 cache because all data and metadata blocks already reside on SSDs.\"", *_PAPER, "2027-01-01"),
    from_dell("Memory and flash together should hold at least 150% of what is in daily use. On archive nodes the flash can keep notes about files only. If SmartFlash is turned on later, whatever already lies on the flash drives has to be "
              "moved to the disks first. The article was last changed on May 16, 2025.", *_ARTICLE, "2027-01-01"),
    from_dell("The other way to use the flash in a node is to keep the notes about files on it, which Dell calls metadata read acceleration. Dell advises it where mostly such notes are read, and SmartFlash where there are many scattered reads.",
              *_ARTICLE, "2027-01-01"),
    from_dell("A program that walks through all files fills it too. If it is small, that pushes out what people need. A customer wrote it.", *_FORUM, "2026-12-30"),
    worked_out("20 reads from memory and 80 from a disk take 4.02 ms on average. With 20, 60 and 20 it is 1.14 ms, three and a half times as fast. The 20 from a disk still make 1.00 of the 1.14."),
    illustrative("100 reads, 20 of them found in memory, 60 more asked for before, and a disk that takes 5 ms. How long the flash takes to fill depends on the work, and no page gives a figure, so \"some days later\" is an assumption. "
                 "The two customers are made up."),
]

#: What was built differently from product_specs/DellOneFSSmartFlash.md, and why.
CHANGES = [
    "The spec asked whether OneFS offers this on nodes with flash only. Dell's paper settles it: such nodes don't need it, because everything lies on flash already. The twin says so.",
    "The first step with the flash counts the first 100 reads after it was switched on and not its first hour. In an hour a little would already have landed in it.",
    "How long it takes to warm up is still open. Dell's paper says that it takes some time. The panel lets the reader choose how full it is and not after how many days.",
    "What comes from a disk passes through the memory on its way to whoever asked. The map draws it like that, because it is how things get into the memory and later into the flash.",
]
