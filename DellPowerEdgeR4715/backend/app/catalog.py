"""What there is to choose around an R4715, and what each choice does to the idea."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("processor", "Processor", "The choice this twin is about.", "One socket, and 32 cores at most", ["processor", "cores-1", "cores-2", "cores-3", "cores-4", "cache"],
             option("epyc-9015", "EPYC 9015, 8 cores", "42% of the 32-core's work.", "125 W, 64 MB of cache. In the test its result stopped rising early as users were added."),
             option("epyc-9135", "EPYC 9135, 16 cores", "65%.", "200 W, 64 MB of cache."),
             option("epyc-9255", "EPYC 9255, 24 cores", "90%, or 81% with the data on the drives.", "200 W, and twice the cache."),
             option("epyc-9335", "EPYC 9335, 32 cores", "The most this server takes.", "210 W, 128 MB of cache. If this is too small, the next step is another server.")),
    category("memory", "Memory", "Decides which of the two tests is yours.", "24 slots, 1.5 TB at most", ["memory-1", "memory-2"],
             option("as-tested", "384 GB", "What the test machine had.", "Enough if the part of the data in daily use fits."),
             option("full-memory", "Up to 1.5 TB", "Keeps a larger database off the drives.", "Can be the better use of the money that the last eight cores would cost.")),
    category("bays", "Drive bays", "What the front looks like.", "Chosen when the server is ordered", ["drives"],
             option("nvme-8", "Eight NVMe drives", "The quickest, and what was tested.", "The figures on this page hold only for these."),
             option("sas-8", "Eight 2.5-inch SAS or SATA drives", "For ordinary work.", "Not tested here."),
             option("lff-4", "Four 3.5-inch drives", "For much data and few reads.", "Not a front for a busy database.")),
    category("cards", "Card slots and network", "What goes in at the rear.", "Up to three card slots, and no graphics cards", ["riser", "network"],
             option("no-riser", "Network card only", "Enough for one database.", "The view in Dell's picture."),
             option("with-risers", "With card slots", "For quicker networks or a link to outside storage.", "Two layouts of slots are in Dell's manual.")),
    category("boot-drive", "Where it starts from", "Kept apart from the data.", "The front bays stay free for data", ["boot"],
             option("boss", "BOSS-N1 module", "Two small mirrored drives.", "What the test machine started from."),
             option("front-boot", "A drive at the front", "One part less to buy.", "Takes a bay that the data could use.")),
    category("supplies", "Power supplies", "Two, so that one may fail.", "800 or 1,100 W", ["psu-1", "psu-2"],
             option("w800", "Two of 800 W", "The smaller size.", "Dell's configurator says whether a given build fits."),
             option("w1100", "Two of 1,100 W", "For full drives, memory and slots.", "Same size, more in hand.")),
]
